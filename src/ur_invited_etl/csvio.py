"""Reading and writing CSVs in the dialect used by ``load.sql``.

``load.sql`` uses ``FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'`` with
MariaDB's default escape character, so ``\\N`` means NULL and ``\\\\`` is a
literal backslash. The reader and writer follow the same rules, which means the
cleaned CSVs this pipeline writes can also be loaded by ``load.sql`` unchanged.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import pandas as pd

from .schema import Table

NULL_TOKEN = "\\N"

csv.field_size_limit(min(sys.maxsize, 2**31 - 1))


class ExtractError(RuntimeError):
    """The source files are structurally unusable (missing file/columns, ragged rows)."""


def _decode(field: str) -> str | None:
    if field == NULL_TOKEN:
        return None
    return field.replace("\\\\", "\\") if "\\\\" in field else field


def read_table(path: Path, table: Table) -> pd.DataFrame:
    if not path.is_file():
        raise ExtractError(f"{table.name}: source file not found: {path}")
    with path.open(newline="", encoding="utf-8-sig") as fh:
        reader = csv.reader(fh)
        try:
            header = [h.strip() for h in next(reader)]
        except StopIteration:
            raise ExtractError(f"{table.name}: {path.name} is empty") from None
        missing = [c for c in table.source_columns if c not in header]
        if missing:
            raise ExtractError(f"{table.name}: {path.name} is missing columns {missing}; found {header}")
        idx = [header.index(c) for c in table.source_columns]
        rows = []
        for line_no, rec in enumerate(reader, start=2):
            if not rec:
                continue
            if len(rec) != len(header):
                raise ExtractError(
                    f"{table.name}: {path.name} record ending at line {reader.line_num} has "
                    f"{len(rec)} fields, expected {len(header)} (line {line_no} onward)"
                )
            rows.append([_decode(rec[i]) for i in idx])
    return pd.DataFrame(rows, columns=table.column_names, dtype=object)


def _encode(value: object) -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return NULL_TOKEN
    if isinstance(value, bytes):
        return value.hex()
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, str):
        return value.replace("\\", "\\\\")
    return str(value)


def write_frame(df: pd.DataFrame, path: Path, columns: list[str], header: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh, lineterminator="\n", quoting=csv.QUOTE_MINIMAL)
        writer.writerow(header)
        for rec in df[columns].itertuples(index=False, name=None):
            writer.writerow([_encode(v) for v in rec])


def write_table(df: pd.DataFrame, path: Path, table: Table) -> None:
    write_frame(df, path, table.column_names, table.source_columns)
