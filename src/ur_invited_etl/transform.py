"""Transform stage: type conversion and cleaning.

Every source value is a string (or ``None`` for ``\\N``). This stage converts
values to the Python types the database expects and applies cosmetic cleaning
(whitespace, unicode normalisation, case of e-mails, date/time formats,
password hashing). Anything that cannot be converted is recorded as a ``parse``
error in the :class:`IssueLog`; judging the *meaning* of the data (keys, foreign
keys, business rules) is the job of :mod:`ur_invited_etl.validate`.

The transform is idempotent: running it on its own output changes nothing
(dates are already ISO, passwords are already hashed).
"""

from __future__ import annotations

import logging
import re
import unicodedata
from datetime import datetime

import bcrypt
import pandas as pd

from .config import TransformConfig
from .issues import IssueLog
from .schema import TABLES, Column, Table

log = logging.getLogger(__name__)

_TRUE = {"1", "true", "t", "yes", "y"}
_FALSE = {"0", "false", "f", "no", "n"}
_BCRYPT_RE = re.compile(r"^\$2[aby]\$\d{2}\$[./A-Za-z0-9]{53}$")
_WS_RE = re.compile(r"\s+")
_MISSING = object()


def _clean_text(value: str, multiline: bool) -> str:
    value = unicodedata.normalize("NFC", value).replace("\r\n", "\n").replace("\r", "\n")
    if multiline:
        return "\n".join(line.rstrip() for line in value.strip().split("\n"))
    return _WS_RE.sub(" ", value).strip()


def _parse_with(value: str, formats: list[str]) -> datetime:
    for fmt in formats:
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    raise ValueError(f"does not match any of {formats}")


def _to_int(value: str) -> int:
    try:
        return int(value)
    except ValueError:
        as_float = float(value)  # tolerate spreadsheet exports such as "12.0"
        if as_float != int(as_float):
            raise
        return int(as_float)


def convert_value(col: Column, raw: str | None, cfg: TransformConfig):
    """Convert one raw value. Returns ``None`` for NULL; raises ``ValueError`` if unparseable."""
    if raw is None:
        return None
    if col.kind == "text":
        text = _clean_text(raw, multiline=True)
        return text or None
    text = _clean_text(raw, multiline=False)
    if text == "":
        return None
    if col.kind == "int":
        return _to_int(text)
    if col.kind == "bool":
        low = text.lower()
        if low in _TRUE:
            return True
        if low in _FALSE:
            return False
        raise ValueError("not a boolean (expected 0/1)")
    if col.kind == "date":
        return _parse_with(text, cfg.date_formats).date()
    if col.kind == "time":
        return _parse_with(text, cfg.time_formats).time()
    if col.kind == "timestamp":
        return _parse_with(text, cfg.timestamp_formats)
    if col.kind == "hex_blob":
        return bytes.fromhex(text)
    if col.kind == "str":
        if col.choices:
            by_lower = {c.lower(): c for c in col.choices}
            return by_lower.get(text.lower(), text)
        return text.lower() if col.lower else text
    raise AssertionError(f"unknown column kind {col.kind}")


def _hash_password(plain: str, rounds: int) -> str:
    encoded = plain.encode("utf-8")
    if len(encoded) > 72:
        raise ValueError("password longer than 72 bytes (bcrypt limit)")
    hashed = bcrypt.hashpw(encoded, bcrypt.gensalt(rounds)).decode("ascii")
    return "$2y$" + hashed[4:]  # PHP's password_verify() canonical prefix


def transform_table(table: Table, df: pd.DataFrame, cfg: TransformConfig, log_: IssueLog) -> pd.DataFrame:
    out = pd.DataFrame(index=df.index, columns=table.column_names, dtype=object)
    defaults_applied: dict[str, int] = {}
    for col in table.columns:
        values = []
        for row, raw in zip(df.index, df[col.name]):
            try:
                value = convert_value(col, raw, cfg)
            except (ValueError, OverflowError) as exc:
                shown = raw if col.kind != "hex_blob" else f"{str(raw)[:20]}..."
                log_.error(table.name, "parse", f"row {row}: {col.name}={shown!r}: {exc}", row, col.name)
                value = None
            if value is None and col.default is not None and (raw is None or str(raw).strip() == ""):
                value = col.default
                defaults_applied[col.name] = defaults_applied.get(col.name, 0) + 1
            values.append(value)
        out[col.name] = pd.Series(values, index=df.index, dtype=object)
    for name, n in defaults_applied.items():
        log_.warn(
            table.name, "default_applied", f"{n} blank {name} value(s) replaced by the schema default", None, name
        )
    return out


def _hash_passwords(df: pd.DataFrame, cfg: TransformConfig, log_: IssueLog) -> pd.DataFrame:
    hashed_count = 0
    values = []
    for row, pw in zip(df.index, df["password"]):
        if pw is None or _BCRYPT_RE.match(pw):
            values.append(pw)
            continue
        try:
            values.append(_hash_password(pw, cfg.bcrypt_rounds))
            hashed_count += 1
        except ValueError as exc:
            log_.error("ur_user", "password", f"row {row}: {exc}", row, "password")
            values.append(None)
    df = df.copy()
    df["password"] = pd.Series(values, index=df.index, dtype=object)
    if hashed_count:
        log_.warn(
            "ur_user",
            "plaintext_password",
            f"{hashed_count} plain-text password(s) found in the source and bcrypt-hashed",
            None,
            "password",
        )
    return df


def transform(frames: dict[str, pd.DataFrame], cfg: TransformConfig) -> tuple[dict[str, pd.DataFrame], IssueLog]:
    issues = IssueLog()
    out: dict[str, pd.DataFrame] = {}
    for table in TABLES:
        out[table.name] = transform_table(table, frames[table.name], cfg, issues)
        if table.name == "ur_user" and cfg.hash_passwords:
            out[table.name] = _hash_passwords(out[table.name], cfg, issues)
        log.info("transform %-15s %6d rows", table.name, len(out[table.name]))
    return out, issues
