"""Integration tests against a real MariaDB/MySQL server.

Skipped unless a server is reachable with the DB_* environment variables (or
.env). They only touch the database ``ur_invited_test`` and recreate its tables.
"""

import pymysql
import pytest

from conftest import ROOT
from ur_invited_etl import pipeline
from ur_invited_etl.load import LoadError, connect, load, verify

pytestmark = pytest.mark.db


@pytest.fixture
def db_cfg(cfg):
    try:
        pymysql.connect(
            host=cfg.database.host, port=cfg.database.port, user=cfg.database.user, password=cfg.database.password
        ).close()
    except pymysql.err.Error as exc:  # pragma: no cover - environment dependent
        pytest.skip(f"no database available: {exc}")
    return cfg


def query(cfg, sql):
    with connect(cfg.database) as conn, conn.cursor() as cur:
        cur.execute(sql)
        return cur.fetchall()


def test_end_to_end_load_of_sample(db_cfg):
    report = pipeline.run_all(db_cfg)
    counts = report["database"]["row_counts"]
    assert counts["event"] == 4 and counts["rsvp"] == 5
    assert query(db_cfg, "SELECT event_date FROM event WHERE event_id = 1")[0][0].isoformat() == "2026-08-27"
    assert query(db_cfg, "SELECT description FROM event WHERE event_id = 1")[0][0].count("\n") == 1
    assert query(db_cfg, "SELECT HEX(LEFT(poster, 4)) FROM event WHERE event_id = 1")[0][0] == "89504E47"
    assert query(db_cfg, "SELECT building_name FROM building WHERE building_id = 2")[0][0] == "Piñata Pavilion"
    assert query(db_cfg, "SELECT LEFT(password, 4) FROM ur_user LIMIT 1")[0][0] == "$2y$"
    assert (db_cfg.paths.report_dir / "run_report.json").is_file()


def test_rerun_is_idempotent(db_cfg):
    pipeline.run_all(db_cfg)
    pipeline.run_all(db_cfg)
    assert query(db_cfg, "SELECT COUNT(*) FROM event")[0][0] == 4


def test_failed_load_rolls_back(db_cfg):
    clean, _, _ = pipeline.prepare(db_cfg)
    clean["hosts"] = clean["hosts"].copy()
    clean["hosts"].loc[len(clean["hosts"])] = [99, 1]  # bypasses validation on purpose
    with pytest.raises(pymysql.err.IntegrityError):
        load(clean, db_cfg.database, ROOT / "create.sql")
    assert query(db_cfg, "SELECT COUNT(*) FROM attendee")[0][0] == 0


def test_verify_detects_count_mismatch(db_cfg):
    clean, _, _ = pipeline.prepare(db_cfg)
    counts = load(clean, db_cfg.database, ROOT / "create.sql")
    counts["event"] += 1
    with pytest.raises(LoadError):
        verify(db_cfg.database, counts)
