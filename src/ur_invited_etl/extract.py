"""Extract stage: read the source CSVs into DataFrames of raw strings."""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

from .csvio import read_table
from .schema import TABLES

log = logging.getLogger(__name__)


def extract(raw_dir: Path) -> dict[str, pd.DataFrame]:
    """Read every table's CSV from ``raw_dir``.

    Structural problems (missing file, missing column, ragged record) raise
    :class:`~ur_invited_etl.csvio.ExtractError`; content problems are handled by
    the transform and validate stages.
    """
    frames: dict[str, pd.DataFrame] = {}
    for table in TABLES:
        path = raw_dir / f"{table.name}.csv"
        frames[table.name] = read_table(path, table)
        log.info("extract  %-15s %6d rows  <- %s", table.name, len(frames[table.name]), path)
    return frames
