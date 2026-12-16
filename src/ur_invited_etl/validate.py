"""Validate stage: constraints and business rules, checked *before* loading.

Three families of checks:

* column rules from the schema (NOT NULL, length, pattern, allowed values, minimum);
* key rules (primary key, UNIQUE, foreign keys) evaluated the way the database
  would, including its case- and accent-insensitive default collation;
* business rules taken from the Milestone 2 design document (ISA is total and
  disjoint, ``is_eboard`` is derived from MANAGES, every event has a host, guests
  may only RSVP to public events, members-only events need club membership) plus
  plausibility warnings.

``error`` findings block the load (or quarantine the row in lenient mode);
``warning`` findings are reported but never block.
"""

from __future__ import annotations

import logging
import re
import unicodedata
from collections import defaultdict
from datetime import datetime

import pandas as pd

from .issues import Issue, IssueLog
from .schema import TABLES, Table

log = logging.getLogger(__name__)

PNG_SIGNATURE = bytes.fromhex("89504e470d0a1a0a")
MEDIUMBLOB_MAX = 16_777_215
MAX_QUARANTINE_PASSES = 10
UR_EMAIL_DOMAIN = "@u.rochester.edu"


def ckey(value):
    """Comparison key mirroring MariaDB's default ``utf8mb4_general_ci`` collation."""
    if isinstance(value, str):
        decomposed = unicodedata.normalize("NFKD", value)
        stripped = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
        return stripped.casefold().rstrip()
    return value


def _describe(table: Table, df: pd.DataFrame, row: int) -> str:
    return ", ".join(f"{c}={df.at[row, c]!r}" for c in table.primary_key)


def _check_columns(table: Table, df: pd.DataFrame, issues: IssueLog, parse_failed: set) -> None:
    for col in table.columns:
        pattern = re.compile(col.pattern) if col.pattern else None
        for row, v in df[col.name].items():
            if v is None:
                if not col.nullable and (table.name, row, col.name) not in parse_failed:
                    issues.error(table.name, "not_null", f"row {row}: {col.name} is required", row, col.name)
                continue
            where = f"row {row} ({_describe(table, df, row)})"
            if col.max_len is not None and len(v) > col.max_len:
                issues.error(
                    table.name,
                    "max_length",
                    f"{where}: {col.name} has {len(v)} chars, limit {col.max_len}",
                    row,
                    col.name,
                )
            if pattern is not None and not pattern.fullmatch(v):
                issues.error(
                    table.name, "pattern", f"{where}: {col.name}={v!r} must match {col.pattern}", row, col.name
                )
            if col.choices is not None and v not in col.choices:
                issues.error(
                    table.name, "allowed_values", f"{where}: {col.name}={v!r} not in {list(col.choices)}", row, col.name
                )
            if col.min_value is not None and v < col.min_value:
                issues.error(table.name, "min_value", f"{where}: {col.name}={v} < {col.min_value}", row, col.name)
            if col.kind == "hex_blob":
                if len(v) > MEDIUMBLOB_MAX:
                    issues.error(table.name, "blob_size", f"{where}: {col.name} exceeds MEDIUMBLOB", row, col.name)
                elif not v.startswith(PNG_SIGNATURE):
                    issues.warn(table.name, "poster_not_png", f"{where}: {col.name} is not a PNG image", row, col.name)


def _check_duplicates(table: Table, df: pd.DataFrame, issues: IssueLog) -> None:
    for kind, keys in [("primary_key", [table.primary_key])] + [("unique", list(table.unique))]:
        for cols in keys:
            seen: dict[tuple, int] = {}
            for row, rec in zip(df.index, df[list(cols)].itertuples(index=False, name=None)):
                if any(v is None for v in rec):
                    continue
                key = tuple(ckey(v) for v in rec)
                if key in seen:
                    issues.error(
                        table.name,
                        kind,
                        f"row {row}: duplicate {'/'.join(cols)}={rec if len(cols) > 1 else rec[0]!r} "
                        f"(first seen in row {seen[key]})",
                        row,
                        ",".join(cols),
                    )
                else:
                    seen[key] = row


def _check_foreign_keys(table: Table, frames: dict[str, pd.DataFrame], issues: IssueLog) -> None:
    df = frames[table.name]
    for fk in table.foreign_keys:
        parent = frames[fk.ref_table]
        parent_keys = {
            tuple(ckey(v) for v in rec) for rec in parent[list(fk.ref_columns)].itertuples(index=False, name=None)
        }
        for row, rec in zip(df.index, df[list(fk.columns)].itertuples(index=False, name=None)):
            if all(v is None for v in rec):
                continue
            if any(v is None for v in rec):
                issues.error(
                    table.name,
                    "foreign_key",
                    f"row {row}: {fk.columns} partially NULL ({rec}) but must reference "
                    f"{fk.ref_table} completely or not at all",
                    row,
                    ",".join(fk.columns),
                )
            elif tuple(ckey(v) for v in rec) not in parent_keys:
                issues.error(
                    table.name,
                    "foreign_key",
                    f"row {row}: {fk.columns}={rec} has no matching row in {fk.ref_table}",
                    row,
                    ",".join(fk.columns),
                )


def _check_business_rules(frames: dict[str, pd.DataFrame], issues: IssueLog) -> None:
    attendee, ur_user, guest = frames["attendee"], frames["ur_user"], frames["guest"]
    event, rsvp, hosts = frames["event"], frames["rsvp"], frames["hosts"]
    manages, member_of, venue = frames["manages"], frames["member_of"], frames["venue"]

    users = set(ur_user["attendee_id"].dropna())
    guests = set(guest["attendee_id"].dropna())

    # Milestone 2, Step 8: ISA specialisation is total and disjoint.
    for row, aid in attendee["attendee_id"].items():
        n = (aid in users) + (aid in guests)
        if n == 0:
            issues.error("attendee", "isa_total", f"row {row}: attendee {aid} is neither a ur_user nor a guest", row)
        elif n == 2:
            issues.error("attendee", "isa_disjoint", f"row {row}: attendee {aid} is both a ur_user and a guest", row)

    # Milestone 2, assumption 2: is_eboard is TRUE iff the user manages >= 1 club.
    managers = set(manages["user_id"].dropna())
    for row, (aid, flag) in enumerate(zip(ur_user["attendee_id"], ur_user["is_eboard"])):
        row = ur_user.index[row]
        if flag is not None and bool(flag) != (aid in managers):
            issues.error(
                "ur_user",
                "eboard_derived",
                f"row {row}: attendee {aid} has is_eboard={int(flag)} but "
                f"{'manages' if aid in managers else 'does not manage'} a club",
                row,
                "is_eboard",
            )

    # Milestone 2, Step 5: every event is hosted by at least one club.
    hosted = set(hosts["event_id"].dropna())
    for row, eid in event["event_id"].items():
        if eid not in hosted:
            issues.error("event", "event_has_host", f"row {row}: event {eid} has no row in hosts", row)

    events = event.drop_duplicates("event_id").set_index("event_id").to_dict("index")
    club_hosts: dict[int, set[int]] = defaultdict(set)
    for club, eid in hosts[["club_id", "event_id"]].itertuples(index=False, name=None):
        club_hosts[eid].add(club)
    belongs = set(member_of[["user_id", "club_id"]].itertuples(index=False, name=None)) | set(
        manages[["user_id", "club_id"]].itertuples(index=False, name=None)
    )

    rsvp_per_event: dict[int, int] = defaultdict(int)
    rsvp_any_per_event: dict[int, int] = defaultdict(int)
    for row, (aid, eid, status, ts) in zip(
        rsvp.index,
        rsvp[["attendee_id", "event_id", "rsvp_status", "rsvp_timestamp"]].itertuples(index=False, name=None),
    ):
        e = events.get(eid)
        if e is None:
            continue  # reported by the foreign-key check
        access = e["access_level"]
        if aid in guests and access is not None and access != "Public":
            issues.error("rsvp", "guest_public_only", f"row {row}: guest {aid} RSVPed to {access!r} event {eid}", row)
        if access == "Members" and aid in users and not any((aid, c) in belongs for c in club_hosts[eid]):
            issues.error(
                "rsvp",
                "member_only_access",
                f"row {row}: user {aid} is not a member/manager of any club hosting members-only event {eid}",
                row,
            )
        rsvp_any_per_event[eid] += 1
        if status:
            rsvp_per_event[eid] += 1
        ev_date = e["event_date"]
        if isinstance(ts, datetime) and ev_date is not None and ts.date() > ev_date:
            issues.warn(
                "rsvp",
                "rsvp_after_event",
                f"row {row}: RSVP at {ts} is after the event date {ev_date} (event {eid})",
                row,
                "rsvp_timestamp",
            )

    venue_cap = {
        (ckey(b), ckey(n)): cap
        for b, n, cap in venue[["building_id", "venue_name", "venue_cap"]].itertuples(index=False, name=None)
    }
    seen_events: dict[tuple, int] = {}
    for row, e in event.iterrows():
        eid = e["event_id"]
        if e["start_time"] is not None and e["end_time"] is not None and e["end_time"] <= e["start_time"]:
            issues.warn(
                "event",
                "end_not_after_start",
                f"row {row}: event {eid} ends {e['end_time']} <= starts {e['start_time']} (overnight?)",
                row,
            )
        cap = venue_cap.get((ckey(e["building_id"]), ckey(e["venue_name"])))
        if cap is not None and e["max_capacity"] is not None and e["max_capacity"] > cap:
            issues.warn(
                "event",
                "capacity_exceeds_venue",
                f"row {row}: event {eid} max_capacity {e['max_capacity']} > venue_cap {cap}",
                row,
            )
        if e["max_capacity"] is not None and rsvp_per_event.get(eid, 0) > e["max_capacity"]:
            issues.warn(
                "event",
                "rsvp_over_capacity",
                f"row {row}: event {eid} has {rsvp_per_event[eid]} RSVPs for capacity {e['max_capacity']}",
                row,
            )
        if e["rsvp_required"] is False and rsvp_any_per_event.get(eid):
            issues.warn(
                "event",
                "rsvp_on_optional_event",
                f"row {row}: event {eid} has rsvp_required=0 but {rsvp_any_per_event[eid]} RSVP rows",
                row,
            )
        key = (ckey(e["event_name"]), e["event_date"], e["start_time"])
        if key in seen_events:
            issues.warn(
                "event",
                "possible_duplicate_event",
                f"row {row}: event {eid} repeats name/date/start of row {seen_events[key]}",
                row,
            )
        else:
            seen_events[key] = row
    if "Members" not in set(event["access_level"].dropna()):
        issues.warn(
            "event",
            "access_level_unused",
            "no event uses access_level 'Members'; member_of is not exercised by any access rule",
        )

    for row, email in attendee["email"].items():
        aid = attendee.at[row, "attendee_id"]
        if email is None:
            continue
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            issues.error("attendee", "email_format", f"row {row}: invalid email {email!r}", row, "email")
        elif aid in users and not email.endswith(UR_EMAIL_DOMAIN):
            issues.warn(
                "attendee",
                "ur_user_email_domain",
                f"row {row}: ur_user email {email!r} is not {UR_EMAIL_DOMAIN}",
                row,
                "email",
            )
        elif aid in guests and email.endswith(UR_EMAIL_DOMAIN):
            issues.warn("attendee", "guest_with_ur_email", f"row {row}: guest uses UR email {email!r}", row, "email")
    for row, email in frames["club"]["contact_email"].items():
        if email is not None and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            issues.error("club", "email_format", f"row {row}: invalid email {email!r}", row, "contact_email")


def validate_frames(frames: dict[str, pd.DataFrame], parse_issues: IssueLog | None = None) -> IssueLog:
    """Run every check once and return the findings (including ``parse_issues``)."""
    issues = IssueLog()
    if parse_issues is not None:
        issues.extend(parse_issues)
    parse_failed = parse_issues.failed_cells("parse") if parse_issues else set()
    for table in TABLES:
        df = frames[table.name]
        _check_columns(table, df, issues, parse_failed)
        _check_duplicates(table, df, issues)
    for table in TABLES:
        _check_foreign_keys(table, frames, issues)
    _check_business_rules(frames, issues)
    return issues


def validate(
    frames: dict[str, pd.DataFrame], parse_issues: IssueLog | None = None, strict: bool = True
) -> tuple[dict[str, pd.DataFrame], dict[str, pd.DataFrame], IssueLog]:
    """Validate, and in lenient mode quarantine bad rows.

    Returns ``(clean_frames, rejected_frames, issues)``. In strict mode nothing is
    removed: ``clean_frames`` is the input and the caller decides what to do with
    errors. In lenient mode rows with error-level findings are moved to
    ``rejected_frames`` (with a ``reject_reason`` column) and validation is
    repeated, so that rows depending on a rejected row (e.g. RSVPs of a rejected
    event) are quarantined too.
    """
    current = {name: df for name, df in frames.items()}
    all_issues: dict[Issue, None] = {}
    reasons: dict[str, dict[int, list[str]]] = defaultdict(lambda: defaultdict(list))
    rejected: dict[str, pd.DataFrame] = {}

    for _ in range(MAX_QUARANTINE_PASSES):
        live_parse = None
        if parse_issues is not None:
            live_parse = IssueLog()
            for i in parse_issues.issues:
                if i.row is None or i.row in current[i.table].index:
                    live_parse.issues.append(i)
        found = validate_frames(current, live_parse)
        for i in found.issues:
            all_issues.setdefault(i, None)
        errors = found.errors
        if strict or not errors:
            break
        if any(i.row is None for i in errors):
            break
        for i in errors:
            reasons[i.table][i.row].append(f"{i.check}: {i.message}")
        for table, rows in reasons.items():
            bad = [r for r in rows if r in current[table].index]
            if bad:
                piece = current[table].loc[bad].copy()
                piece["reject_reason"] = [" | ".join(rows[r]) for r in bad]
                rejected[table] = pd.concat([rejected[table], piece]) if table in rejected else piece
                current[table] = current[table].drop(index=bad)
    final = IssueLog()
    final.issues = list(all_issues)
    return current, rejected, final
