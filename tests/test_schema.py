import re

from conftest import ROOT
from ur_invited_etl.schema import TABLE_BY_NAME, TABLES, check_against_ddl, load_order, parse_create_sql

DDL = (ROOT / "create.sql").read_text(encoding="utf-8")
LOAD_SQL = (ROOT / "load.sql").read_text(encoding="utf-8")


def test_spec_matches_create_sql():
    assert check_against_ddl(DDL) == []


def test_drift_is_detected():
    broken = DDL.replace("venue_cap INT NULL", "venue_cap INT NOT NULL").replace("VARCHAR(100)", "VARCHAR(90)")
    problems = check_against_ddl(broken)
    assert any("venue.venue_cap" in p and "nullability" in p for p in problems)
    assert any("length differs" in p for p in problems)


def test_last_create_wins_for_duplicate_club_definition():
    club = parse_create_sql(DDL)["club"]
    assert club["max_len"]["club_name"] == 80  # second CREATE TABLE club in create.sql


def test_load_order_matches_load_sql():
    in_load_sql = re.findall(r"INTO TABLE (\w+)", LOAD_SQL)
    assert load_order() == in_load_sql


def test_column_lists_match_load_sql():
    blocks = re.findall(r"INTO TABLE (\w+).*?IGNORE 1 LINES\s*\((.*?)\)", LOAD_SQL, re.DOTALL)
    assert len(blocks) == len(TABLES)
    for name, cols in blocks:
        listed = [c.strip().lstrip("@") for c in cols.split(",")]
        assert listed == TABLE_BY_NAME[name].source_columns, name


def test_every_foreign_key_parent_is_loaded_first():
    seen: set[str] = set()
    for name in load_order():
        assert {fk.ref_table for fk in TABLE_BY_NAME[name].foreign_keys} <= seen
        seen.add(name)
