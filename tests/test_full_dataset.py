"""Runs the DB-free stages on the real project data in ``data/``."""

import pytest

from conftest import ROOT, checks
from ur_invited_etl.config import load_config
from ur_invited_etl.extract import extract
from ur_invited_etl.transform import transform
from ur_invited_etl.validate import validate

pytestmark = pytest.mark.skipif(not (ROOT / "data" / "event.csv").exists(), reason="project data not present")


@pytest.fixture(scope="module")
def result():
    cfg = load_config()
    cfg.transform.hash_passwords = False
    typed, parse_issues = transform(extract(cfg.paths.raw_dir), cfg.transform)
    return validate(typed, parse_issues)


def test_project_data_passes_all_error_level_checks(result):
    _, _, issues = result
    assert [i.message for i in issues.errors] == []


def test_expected_row_counts(result):
    clean, _, _ = result
    counts = {k: len(v) for k, v in clean.items()}
    assert counts == {
        "attendee": 340,
        "ur_user": 300,
        "guest": 40,
        "club": 233,
        "building": 39,
        "event_category": 13,
        "venue": 73,
        "event": 1541,
        "rsvp": 6177,
        "hosts": 1541,
        "manages": 254,
        "member_of": 729,
    }


def test_all_us_style_dates_were_converted(result):
    clean, _, _ = result
    dates = clean["event"]["event_date"]
    assert dates.notna().all()
    assert min(dates).isoformat() == "2026-08-27" and max(dates).isoformat() == "2027-05-06"


def test_known_data_observations_are_reported(result):
    _, _, issues = result
    assert {("event", "end_not_after_start"), ("event", "access_level_unused")} <= checks(issues, "warning")
