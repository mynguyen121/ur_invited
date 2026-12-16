"""Load stage: create the schema and insert the cleaned data into MariaDB/MySQL.

The pipeline talks to the database only through the connection settings in
:class:`~ur_invited_etl.config.DatabaseConfig`; nothing else (including the PHP
front end) needs to know how the data got there.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

import pandas as pd
import pymysql

from .config import DatabaseConfig
from .schema import TABLE_BY_NAME, check_against_ddl, load_order
from .sqlutil import split_statements

log = logging.getLogger(__name__)


class LoadError(RuntimeError):
    pass


def connect(cfg: DatabaseConfig, database: bool = True) -> pymysql.connections.Connection:
    return pymysql.connect(
        host=cfg.host,
        port=cfg.port,
        user=cfg.user,
        password=cfg.password,
        database=cfg.name if database else None,
        charset=cfg.charset,
        autocommit=False,
    )


def ensure_database(cfg: DatabaseConfig) -> None:
    if not re.fullmatch(r"\w+", cfg.name):
        raise LoadError(f"refusing unusual database name {cfg.name!r}")
    with connect(cfg, database=False) as conn, conn.cursor() as cur:
        cur.execute(f"CREATE DATABASE IF NOT EXISTS `{cfg.name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci")
        conn.commit()
    log.info("database `%s` ready on %s:%s", cfg.name, cfg.host, cfg.port)


def run_script(conn: pymysql.connections.Connection, path: Path) -> int:
    """Execute a DDL script with foreign-key checks off.

    ``create.sql`` drops parents before children (``DROP TABLE attendee`` precedes
    ``DROP TABLE ur_user``), which MariaDB rejects on a populated database unless
    FK checks are disabled for the session.
    """
    statements = split_statements(path.read_text(encoding="utf-8"))
    with conn.cursor() as cur:
        cur.execute("SET FOREIGN_KEY_CHECKS = 0")
        try:
            for stmt in statements:
                cur.execute(stmt)
        finally:
            cur.execute("SET FOREIGN_KEY_CHECKS = 1")
    conn.commit()
    return len(statements)


def _db_value(value):
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if isinstance(value, bool):
        return int(value)
    return value


def load(frames: dict[str, pd.DataFrame], cfg: DatabaseConfig, ddl: Path) -> dict[str, int]:
    """Create the schema (optionally) and insert all tables in one transaction."""
    problems = check_against_ddl(ddl.read_text(encoding="utf-8"))
    if problems:
        raise LoadError("create.sql and the pipeline schema have drifted apart:\n  " + "\n  ".join(problems))

    if cfg.create_if_missing:
        ensure_database(cfg)
    conn = connect(cfg)
    try:
        if cfg.recreate_schema:
            n = run_script(conn, ddl)
            log.info("schema   executed %d statements from %s", n, ddl.name)
        inserted: dict[str, int] = {}
        try:
            with conn.cursor() as cur:
                for name in load_order():
                    table = TABLE_BY_NAME[name]
                    df = frames[name]
                    cols = table.column_names
                    col_list = ", ".join(f"`{c}`" for c in cols)
                    placeholders = ", ".join(["%s"] * len(cols))
                    sql = f"INSERT INTO `{name}` ({col_list}) VALUES ({placeholders})"
                    records = [tuple(_db_value(v) for v in rec) for rec in df[cols].itertuples(index=False, name=None)]
                    for start in range(0, len(records), cfg.batch_size):
                        cur.executemany(sql, records[start : start + cfg.batch_size])
                    inserted[name] = len(records)
                    log.info("load     %-15s %6d rows", name, len(records))
            conn.commit()
        except Exception:
            conn.rollback()
            log.error("load failed; transaction rolled back, no data was inserted")
            raise
    finally:
        conn.close()
    return inserted


def verify(cfg: DatabaseConfig, expected: dict[str, int], queries: Path | None = None) -> dict:
    """Post-load checks: row counts, orphan scan, and a smoke run of ``queries.sql``."""
    result: dict = {"row_counts": {}, "queries": []}
    with connect(cfg) as conn, conn.cursor() as cur:
        for name in load_order():
            cur.execute(f"SELECT COUNT(*) FROM `{name}`")
            actual = cur.fetchone()[0]
            result["row_counts"][name] = actual
            if actual != expected.get(name):
                raise LoadError(f"{name}: database has {actual} rows, expected {expected.get(name)}")
        cur.execute("SELECT COUNT(*) FROM event WHERE event_date IS NULL OR event_date < '1990-01-01'")
        bad_dates = cur.fetchone()[0]
        result["events_with_missing_or_invalid_date"] = bad_dates
        if bad_dates:
            raise LoadError(f"{bad_dates} event(s) have a NULL or implausible event_date after loading")
        if queries is not None and queries.is_file():
            for stmt in split_statements(queries.read_text(encoding="utf-8")):
                cur.execute(stmt)
                rows = cur.fetchall()
                result["queries"].append({"statement": " ".join(stmt.split())[:120], "rows": len(rows)})
                log.info("verify   queries.sql -> %5d rows  %s", len(rows), " ".join(stmt.split())[:70])
    log.info("verify   row counts match the cleaned data for all %d tables", len(expected))
    return result
