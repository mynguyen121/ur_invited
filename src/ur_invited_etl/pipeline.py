"""Orchestration of the extract -> transform -> validate -> load stages."""

from __future__ import annotations

import json
import logging
import time
from datetime import datetime, timezone

import pandas as pd

from . import load as load_stage
from .config import Config
from .csvio import write_frame, write_table
from .extract import extract
from .issues import IssueLog
from .schema import TABLE_BY_NAME, TABLES
from .transform import transform
from .validate import validate

log = logging.getLogger(__name__)


class ValidationFailed(RuntimeError):
    def __init__(self, issues: IssueLog) -> None:
        self.issues = issues
        super().__init__(f"{len(issues.errors)} data error(s) found; nothing was loaded")


def log_issues(issues: IssueLog) -> None:
    for g in issues.grouped():
        level = logging.ERROR if g["severity"] == "error" else logging.WARNING
        log.log(
            level,
            "%-7s %-10s %-28s x%d  e.g. %s",
            g["severity"],
            g["table"],
            g["check"],
            g["count"],
            g["examples"][0] if g["examples"] else "",
        )


def prepare(cfg: Config, source=None) -> tuple[dict[str, pd.DataFrame], dict[str, pd.DataFrame], IssueLog]:
    """Extract, transform and validate. Returns ``(clean, rejected, issues)``.

    Raises :class:`ValidationFailed` in strict mode when errors are found.
    """
    raw = extract(source or cfg.paths.raw_dir)
    typed, parse_issues = transform(raw, cfg.transform)
    clean, rejected, issues = validate(typed, parse_issues, strict=cfg.validation.strict)
    log_issues(issues)
    if issues.has_errors():
        if cfg.validation.strict:
            raise ValidationFailed(issues)
        for name, df in rejected.items():
            columns = TABLE_BY_NAME[name].column_names + ["reject_reason"]
            header = TABLE_BY_NAME[name].source_columns + ["reject_reason"]
            write_frame(df, cfg.paths.rejects_dir / f"{name}.csv", columns, header)
            log.warning("quarantined %d %s row(s) -> %s", len(df), name, cfg.paths.rejects_dir / f"{name}.csv")
    return clean, rejected, issues


def write_processed(cfg: Config, clean: dict[str, pd.DataFrame]) -> None:
    for table in TABLES:
        write_table(clean[table.name], cfg.paths.processed_dir / f"{table.name}.csv", table)
    log.info("wrote %d cleaned CSVs to %s", len(TABLES), cfg.paths.processed_dir)


def write_report(cfg: Config, report: dict) -> None:
    cfg.paths.report_dir.mkdir(parents=True, exist_ok=True)
    path = cfg.paths.report_dir / "run_report.json"
    path.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    log.info("run report written to %s", path)


def build_report(clean, rejected, issues: IssueLog, started: float, database: dict | None) -> dict:
    return {
        "finished_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "duration_seconds": round(time.time() - started, 2),
        "rows": {name: len(df) for name, df in clean.items()},
        "rejected_rows": {name: len(df) for name, df in rejected.items()},
        "errors": sum(1 for _ in issues.errors),
        "warnings": sum(1 for _ in issues.warnings),
        "findings": issues.grouped(),
        "database": database,
    }


def run_all(cfg: Config, skip_load: bool = False) -> dict:
    """The whole pipeline. Returns the run report (also written to ``report_dir``)."""
    started = time.time()
    clean, rejected, issues = prepare(cfg)
    write_processed(cfg, clean)
    database = None
    if not skip_load:
        counts = load_stage.load(clean, cfg.database, cfg.paths.ddl)
        database = load_stage.verify(cfg.database, counts, cfg.paths.queries)
    report = build_report(clean, rejected, issues, started, database)
    write_report(cfg, report)
    return report


def load_processed(cfg: Config) -> dict:
    """Load previously written cleaned CSVs (``etl load``), re-validating them first."""
    started = time.time()
    clean, rejected, issues = prepare(cfg, source=cfg.paths.processed_dir)
    counts = load_stage.load(clean, cfg.database, cfg.paths.ddl)
    database = load_stage.verify(cfg.database, counts, cfg.paths.queries)
    report = build_report(clean, rejected, issues, started, database)
    write_report(cfg, report)
    return report
