"""Command line interface: ``python -m ur_invited_etl <command>`` (or ``ur-etl``)."""

from __future__ import annotations

import argparse
import logging
import sys

import pymysql

from . import pipeline
from .config import load_config
from .csvio import ExtractError
from .load import LoadError
from .logging_setup import setup_logging

log = logging.getLogger("ur_invited_etl")

COMMANDS = {
    "validate": "extract + transform + validate only; no files written, no database needed",
    "transform": "extract + transform + validate, then write cleaned CSVs to the processed dir",
    "load": "load the cleaned CSVs from the processed dir into the database",
    "run": "run everything: transform, write cleaned CSVs, load, verify",
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ur-etl", description="UR Invited ETL pipeline")
    parser.add_argument("command", choices=COMMANDS, help="; ".join(f"{k}: {v}" for k, v in COMMANDS.items()))
    parser.add_argument("-c", "--config", default=None, help="path to the YAML config (default: config/pipeline.yaml)")
    parser.add_argument("--source", default=None, help="override the raw CSV directory")
    parser.add_argument(
        "--lenient", action="store_true", help="quarantine invalid rows in data/rejects instead of aborting"
    )
    parser.add_argument("--no-hash", action="store_true", help="do not bcrypt-hash plain-text passwords")
    parser.add_argument("--skip-load", action="store_true", help="with `run`: stop after writing cleaned CSVs")
    parser.add_argument("-v", "--verbose", action="store_true", help="debug logging")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    cfg = load_config(args.config)
    if args.source:
        from pathlib import Path

        cfg.paths.raw_dir = Path(args.source).resolve()
    if args.lenient:
        cfg.validation.strict = False
    if args.no_hash:
        cfg.transform.hash_passwords = False
    setup_logging("DEBUG" if args.verbose else cfg.logging.level, cfg.logging.file)

    try:
        if args.command == "validate":
            clean, _, issues = pipeline.prepare(cfg)
            log.info("validation passed: %d warning(s), 0 blocking error(s)", len(issues.warnings))
        elif args.command == "transform":
            clean, rejected, issues = pipeline.prepare(cfg)
            pipeline.write_processed(cfg, clean)
        elif args.command == "load":
            pipeline.load_processed(cfg)
        else:
            pipeline.run_all(cfg, skip_load=args.skip_load)
    except pipeline.ValidationFailed as exc:
        log.error("%s. See the findings above; fix the source data or re-run with --lenient.", exc)
        return 2
    except ExtractError as exc:
        log.error("extract failed: %s", exc)
        return 3
    except (LoadError, pymysql.err.MySQLError) as exc:
        log.error("load failed: %s", exc)
        return 4
    log.info("done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
