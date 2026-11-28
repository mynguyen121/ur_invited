from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from ur_invited_etl.config import Config, load_config
from ur_invited_etl.extract import extract
from ur_invited_etl.transform import transform
from ur_invited_etl.validate import validate

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = Path(__file__).parent / "fixtures" / "sample"


@pytest.fixture
def cfg(tmp_path) -> Config:
    """Config pointing at the synthetic sample, writing everything under tmp_path."""
    c = load_config()
    c.paths.raw_dir = tmp_path / "raw"
    c.paths.processed_dir = tmp_path / "processed"
    c.paths.rejects_dir = tmp_path / "rejects"
    c.paths.report_dir = tmp_path / "reports"
    c.transform.bcrypt_rounds = 4
    c.database.name = "ur_invited_test"
    shutil.copytree(SAMPLE, c.paths.raw_dir)
    return c


@pytest.fixture
def edit_csv(cfg):
    """Rewrite a raw CSV: ``edit_csv('event', lambda text: text.replace(...))``."""

    def _edit(table: str, fn) -> None:
        path = cfg.paths.raw_dir / f"{table}.csv"
        path.write_text(fn(path.read_text(encoding="utf-8")), encoding="utf-8", newline="")

    return _edit


@pytest.fixture
def run_validation(cfg):
    def _run(strict: bool = True):
        typed, parse_issues = transform(extract(cfg.paths.raw_dir), cfg.transform)
        return validate(typed, parse_issues, strict=strict)

    return _run


def checks(issues, severity: str | None = None) -> set[tuple[str, str]]:
    return {(i.table, i.check) for i in issues.issues if severity is None or i.severity == severity}
