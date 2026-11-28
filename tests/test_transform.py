from datetime import date, datetime, time

import bcrypt

from conftest import checks
from ur_invited_etl.extract import extract
from ur_invited_etl.transform import transform


def run(cfg):
    return transform(extract(cfg.paths.raw_dir), cfg.transform)


def test_types_and_formats(cfg):
    frames, issues = run(cfg)
    assert not issues.has_errors()
    ev = frames["event"].set_index("event_id")
    assert ev.at[1, "event_date"] == date(2026, 8, 27)  # M/D/YYYY
    assert ev.at[3, "event_date"] == date(2026, 9, 2)  # ISO
    assert ev.at[4, "event_date"] == date(2026, 9, 3)  # zero-padded day
    assert ev.at[2, "start_time"] == time(21, 0)
    assert ev.at[1, "rsvp_required"] is True and ev.at[4, "rsvp_required"] is False
    assert ev.at[1, "poster"].startswith(b"\x89PNG")
    assert ev.at[4, "building_id"] is None
    assert frames["rsvp"].at[0, "rsvp_timestamp"] == datetime(2026, 8, 1, 10, 0)
    assert "\n" in ev.at[1, "description"]


def test_email_lowercased_and_text_cleaned(cfg, edit_csv):
    edit_csv("club", lambda t: t.replace("Sample Chess Club", "  Sample   Chess\tClub "))
    frames, _ = run(cfg)
    assert frames["attendee"].at[0, "email"] == "ana.sample@u.rochester.edu"
    assert frames["club"].at[0, "club_name"] == "Sample Chess Club"


def test_passwords_are_hashed_in_php_compatible_format(cfg):
    frames, issues = run(cfg)
    stored = frames["ur_user"].at[0, "password"]
    assert stored.startswith("$2y$04$") and len(stored) == 60
    assert bcrypt.checkpw(b"pw-one", ("$2b$" + stored[4:]).encode())
    assert ("ur_user", "plaintext_password") in checks(issues, "warning")


def test_hashing_can_be_disabled(cfg):
    cfg.transform.hash_passwords = False
    frames, _ = run(cfg)
    assert frames["ur_user"].at[0, "password"] == "pw-one"


def test_transform_is_idempotent(cfg):
    from ur_invited_etl.pipeline import prepare, write_processed

    clean, _, _ = prepare(cfg)
    write_processed(cfg, clean)
    again, issues = transform(extract(cfg.paths.processed_dir), cfg.transform)
    for name, df in clean.items():
        assert df.equals(again[name]), name
    assert ("ur_user", "plaintext_password") not in checks(issues)


def test_defaults_applied_for_blank_values(cfg, edit_csv):
    edit_csv("event", lambda t: t.replace(",Public,1,50,", ",,,50,"))
    frames, issues = run(cfg)
    assert frames["event"].at[0, "access_level"] == "Public"
    assert frames["event"].at[0, "rsvp_required"] is True
    assert ("event", "default_applied") in checks(issues, "warning")


def test_unparseable_values_become_parse_errors(cfg, edit_csv):
    edit_csv("event", lambda t: t.replace("8/27/2026", "27.13.2026").replace(",50,1,Main", ",fifty,1,Main"))
    frames, issues = run(cfg)
    assert {c for t, c in checks(issues, "error")} == {"parse"}
    assert frames["event"].at[0, "event_date"] is None
