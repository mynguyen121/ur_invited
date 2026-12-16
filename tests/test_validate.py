from conftest import checks


def test_sample_data_has_no_errors(run_validation):
    _, _, issues = run_validation()
    assert not issues.has_errors()
    assert ("event", "end_not_after_start") in checks(issues, "warning")  # the overnight event


def test_accent_and_case_insensitive_uniqueness_like_the_database(run_validation, edit_csv):
    edit_csv("building", lambda t: t.replace("Piñata Pavilion", "PINATA PAVILION\n3,Pinata Pavilion"))
    _, _, issues = run_validation()
    assert ("building", "unique") in checks(issues, "error")


def test_duplicate_email_ignoring_case(run_validation, edit_csv):
    edit_csv("attendee", lambda t: t.replace("guest.two@example.com", "GUEST.ONE@example.com"))
    _, _, issues = run_validation()
    assert ("attendee", "unique") in checks(issues, "error")


def test_duplicate_primary_key(run_validation, edit_csv):
    edit_csv("rsvp", lambda t: t + "1,1,1,2026-08-09 10:00:00\n")
    _, _, issues = run_validation()
    assert ("rsvp", "primary_key") in checks(issues, "error")


def test_foreign_key_orphans(run_validation, edit_csv):
    edit_csv("hosts", lambda t: t + "99,1\n")
    edit_csv("event", lambda t: t.replace(",1,Room 101,1,", ",1,Room 999,1,"))
    _, _, issues = run_validation()
    assert {("hosts", "foreign_key"), ("event", "foreign_key")} <= checks(issues, "error")


def test_partial_null_venue_is_an_error(run_validation, edit_csv):
    edit_csv("event", lambda t: t.replace(",2,Atrium,2,", ",\\N,Atrium,2,"))
    _, _, issues = run_validation()
    assert ("event", "foreign_key") in checks(issues, "error")


def test_column_rules(run_validation, edit_csv):
    edit_csv("ur_user", lambda t: t.replace("10000001", "1234").replace("2028", "28"))
    edit_csv("event", lambda t: t.replace(",Public,1,50,", ",Secret,1,0,", 1))
    edit_csv("venue", lambda t: t.replace(",30\n", ",-5\n"))
    _, _, issues = run_validation()
    found = checks(issues, "error")
    assert {
        ("ur_user", "pattern"),
        ("event", "allowed_values"),
        ("event", "min_value"),
        ("venue", "min_value"),
    } <= found


def test_max_length(run_validation, edit_csv):
    edit_csv("ur_user", lambda t: t.replace("Ana,Sample", "A" * 41 + ",Sample"))
    _, _, issues = run_validation()
    assert ("ur_user", "max_length") in checks(issues, "error")


def test_isa_must_be_total_and_disjoint(run_validation, edit_csv):
    edit_csv("attendee", lambda t: t + "6,nobody@example.com\n")
    edit_csv("guest", lambda t: t + "1\n")
    _, _, issues = run_validation()
    assert {("attendee", "isa_total"), ("attendee", "isa_disjoint")} <= checks(issues, "error")


def test_eboard_flag_must_match_manages(run_validation, edit_csv):
    edit_csv("manages", lambda t: t + "2,2\n")
    _, _, issues = run_validation()
    assert ("ur_user", "eboard_derived") in checks(issues, "error")


def test_every_event_needs_a_host(run_validation, edit_csv):
    edit_csv("hosts", lambda t: t.replace("2,4\n", ""))
    _, _, issues = run_validation()
    assert ("event", "event_has_host") in checks(issues, "error")


def test_guests_may_only_rsvp_to_public_events(run_validation, edit_csv):
    edit_csv("rsvp", lambda t: t + "5,2,1,2026-08-10 10:00:00\n")
    _, _, issues = run_validation()
    assert ("rsvp", "guest_public_only") in checks(issues, "error")


def test_members_only_events_need_membership(run_validation, edit_csv):
    edit_csv("rsvp", lambda t: t + "3,3,1,2026-08-10 10:00:00\n")  # Cara belongs to no club
    _, _, issues = run_validation()
    assert ("rsvp", "member_only_access") in checks(issues, "error")


def test_lenient_mode_quarantines_rows_and_their_dependents(run_validation, edit_csv):
    edit_csv("event", lambda t: t.replace("4,Virtual Talk,\\N,9/03/2026", "4,Virtual Talk,\\N,not-a-date"))
    edit_csv("rsvp", lambda t: t + "1,4,1,2026-08-10 10:00:00\n")
    clean, rejected, issues = run_validation(strict=False)
    assert 4 not in set(clean["event"]["event_id"])
    assert set(rejected["event"]["event_id"]) == {4}
    assert "parse" in rejected["event"]["reject_reason"].iloc[0]
    assert set(rejected["rsvp"]["event_id"]) == {4}  # cascaded through the foreign key
    assert set(rejected["hosts"]["event_id"]) == {4}
    assert len(clean["event"]) == 3 and len(clean["rsvp"]) == 5


def test_strict_mode_never_drops_rows(run_validation, edit_csv):
    edit_csv("hosts", lambda t: t + "99,1\n")
    clean, rejected, issues = run_validation(strict=True)
    assert issues.has_errors() and not rejected and len(clean["hosts"]) == 5
