"""Declarative description of the UR Invited relational schema.

``create.sql`` remains the source of truth for the database. This module mirrors
it in Python so that the pipeline can validate data *before* touching the
database, derive a safe load order from the foreign keys, and detect drift
between the DDL and the pipeline (see :func:`check_against_ddl`).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Column:
    name: str
    kind: str  # int | str | text | bool | date | time | timestamp | hex_blob
    nullable: bool = False
    max_len: int | None = None
    min_value: int | None = None
    choices: tuple[str, ...] | None = None
    pattern: str | None = None
    lower: bool = False
    default: object | None = None
    csv_name: str | None = None

    @property
    def source_name(self) -> str:
        return self.csv_name or self.name


@dataclass(frozen=True)
class ForeignKey:
    columns: tuple[str, ...]
    ref_table: str
    ref_columns: tuple[str, ...]


@dataclass(frozen=True)
class Table:
    name: str
    columns: tuple[Column, ...]
    primary_key: tuple[str, ...]
    unique: tuple[tuple[str, ...], ...] = ()
    foreign_keys: tuple[ForeignKey, ...] = ()
    description: str = field(default="", compare=False)

    @property
    def column_names(self) -> list[str]:
        return [c.name for c in self.columns]

    @property
    def source_columns(self) -> list[str]:
        return [c.source_name for c in self.columns]

    def column(self, name: str) -> Column:
        for c in self.columns:
            if c.name == name:
                return c
        raise KeyError(f"{self.name}.{name}")


ACCESS_LEVELS = ("Members", "Students", "Public")

TABLES: tuple[Table, ...] = (
    Table(
        "attendee",
        (Column("attendee_id", "int"), Column("email", "str", max_len=100, lower=True)),
        primary_key=("attendee_id",),
        unique=(("email",),),
    ),
    Table(
        "ur_user",
        (
            Column("attendee_id", "int"),
            Column("ur_id", "str", max_len=8, pattern=r"\d{8}"),
            Column("first_name", "str", max_len=40),
            Column("last_name", "str", max_len=40),
            Column("password", "str", max_len=255),
            Column("class_year", "str", nullable=True, max_len=4, pattern=r"\d{4}"),
            Column("pronouns", "str", nullable=True, max_len=20),
            Column("is_eboard", "bool", default=False),
        ),
        primary_key=("attendee_id",),
        unique=(("ur_id",),),
        foreign_keys=(ForeignKey(("attendee_id",), "attendee", ("attendee_id",)),),
    ),
    Table(
        "guest",
        (Column("attendee_id", "int"),),
        primary_key=("attendee_id",),
        foreign_keys=(ForeignKey(("attendee_id",), "attendee", ("attendee_id",)),),
    ),
    Table(
        "club",
        (
            Column("club_id", "int"),
            Column("club_name", "str", max_len=80),
            Column("contact_email", "str", max_len=100, lower=True),
        ),
        primary_key=("club_id",),
        unique=(("club_name",), ("contact_email",)),
    ),
    Table(
        "building",
        (Column("building_id", "int"), Column("building_name", "str", max_len=80)),
        primary_key=("building_id",),
        unique=(("building_name",),),
    ),
    Table(
        "event_category",
        (Column("category_id", "int"), Column("category_name", "str", max_len=40)),
        primary_key=("category_id",),
        unique=(("category_name",),),
    ),
    Table(
        "venue",
        (
            Column("building_id", "int"),
            Column("venue_name", "str", max_len=80),
            Column("venue_cap", "int", nullable=True, min_value=1),
        ),
        primary_key=("building_id", "venue_name"),
        foreign_keys=(ForeignKey(("building_id",), "building", ("building_id",)),),
    ),
    Table(
        "event",
        (
            Column("event_id", "int"),
            Column("event_name", "str", max_len=200),
            Column("description", "text", nullable=True),
            Column("event_date", "date", nullable=True),
            Column("start_time", "time", nullable=True),
            Column("end_time", "time", nullable=True),
            Column("access_level", "str", max_len=10, choices=ACCESS_LEVELS, default="Public"),
            Column("rsvp_required", "bool", default=True),
            Column("max_capacity", "int", min_value=1),
            Column("building_id", "int", nullable=True),
            Column("venue_name", "str", nullable=True, max_len=80),
            Column("category_id", "int", nullable=True),
            Column("poster", "hex_blob", nullable=True, csv_name="poster_hex"),
        ),
        primary_key=("event_id",),
        foreign_keys=(
            ForeignKey(("building_id", "venue_name"), "venue", ("building_id", "venue_name")),
            ForeignKey(("category_id",), "event_category", ("category_id",)),
        ),
    ),
    Table(
        "rsvp",
        (
            Column("attendee_id", "int"),
            Column("event_id", "int"),
            Column("rsvp_status", "bool", default=True),
            Column("rsvp_timestamp", "timestamp"),
        ),
        primary_key=("attendee_id", "event_id"),
        foreign_keys=(
            ForeignKey(("attendee_id",), "attendee", ("attendee_id",)),
            ForeignKey(("event_id",), "event", ("event_id",)),
        ),
    ),
    Table(
        "hosts",
        (Column("club_id", "int"), Column("event_id", "int")),
        primary_key=("club_id", "event_id"),
        foreign_keys=(
            ForeignKey(("club_id",), "club", ("club_id",)),
            ForeignKey(("event_id",), "event", ("event_id",)),
        ),
    ),
    Table(
        "manages",
        (Column("user_id", "int"), Column("club_id", "int")),
        primary_key=("user_id", "club_id"),
        foreign_keys=(
            ForeignKey(("user_id",), "ur_user", ("attendee_id",)),
            ForeignKey(("club_id",), "club", ("club_id",)),
        ),
    ),
    Table(
        "member_of",
        (Column("user_id", "int"), Column("club_id", "int")),
        primary_key=("user_id", "club_id"),
        foreign_keys=(
            ForeignKey(("user_id",), "ur_user", ("attendee_id",)),
            ForeignKey(("club_id",), "club", ("club_id",)),
        ),
    ),
)

TABLE_BY_NAME = {t.name: t for t in TABLES}


def load_order() -> list[str]:
    """Table names ordered so every parent precedes its children.

    Declaration order is preserved wherever the foreign keys allow it.
    """
    deps = {t.name: {fk.ref_table for fk in t.foreign_keys} for t in TABLES}
    ordered: list[str] = []
    pending = [t.name for t in TABLES]
    while pending:
        ready = next(n for n in pending if deps[n] <= set(ordered))
        ordered.append(ready)
        pending.remove(ready)
    return ordered


# --------------------------------------------------------------------------
# DDL drift detection
# --------------------------------------------------------------------------

_CREATE_RE = re.compile(r"CREATE\s+TABLE\s+`?(\w+)`?\s*\((.*?)\)\s*;", re.IGNORECASE | re.DOTALL)


def _strip_sql_comments(sql: str) -> str:
    return re.sub(r"--[^\n]*", "", sql)


def _split_top_level(body: str) -> list[str]:
    parts, depth, buf = [], 0, []
    for ch in body:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "," and depth == 0:
            parts.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
    if "".join(buf).strip():
        parts.append("".join(buf).strip())
    return parts


def _cols(text: str) -> tuple[str, ...]:
    return tuple(c.strip().strip("`") for c in text.split(","))


def parse_create_sql(sql: str) -> dict[str, dict]:
    """Parse the subset of MariaDB DDL used by ``create.sql``.

    If a table is created more than once the last definition wins, which mirrors
    how the script behaves when executed.
    """
    tables: dict[str, dict] = {}
    for name, body in _CREATE_RE.findall(_strip_sql_comments(sql)):
        info = {"columns": [], "not_null": set(), "max_len": {}, "pk": (), "unique": set(), "fks": set()}
        for item in _split_top_level(body):
            flat = " ".join(item.split())
            upper = flat.upper()
            if upper.startswith("PRIMARY KEY"):
                info["pk"] = _cols(re.search(r"\((.*)\)", flat).group(1))
            elif upper.startswith("UNIQUE"):
                info["unique"].add(_cols(re.search(r"\((.*)\)", flat).group(1)))
            elif upper.startswith("CONSTRAINT") and "FOREIGN KEY" in upper:
                m = re.search(r"FOREIGN KEY\s*\((.*?)\)\s*REFERENCES\s+`?(\w+)`?\s*\((.*?)\)", flat, re.IGNORECASE)
                info["fks"].add((_cols(m.group(1)), m.group(2), _cols(m.group(3))))
            elif upper.startswith(("KEY", "CONSTRAINT", "INDEX", "CHECK")):
                continue
            else:
                col = flat.split()[0].strip("`")
                info["columns"].append(col)
                if "NOT NULL" in upper:
                    info["not_null"].add(col)
                m = re.search(r"\b(?:VAR)?CHAR\s*\((\d+)\)", flat, re.IGNORECASE)
                if m:
                    info["max_len"][col] = int(m.group(1))
        tables[name] = info
    return tables


def check_against_ddl(sql: str) -> list[str]:
    """Return human-readable differences between the Python spec and ``create.sql``."""
    ddl = parse_create_sql(sql)
    problems: list[str] = []
    for t in TABLES:
        d = ddl.get(t.name)
        if d is None:
            problems.append(f"{t.name}: table missing from DDL")
            continue
        if sorted(d["columns"]) != sorted(t.column_names):
            problems.append(f"{t.name}: columns differ (ddl={sorted(d['columns'])}, spec={sorted(t.column_names)})")
            continue
        if d["pk"] != t.primary_key:
            problems.append(f"{t.name}: primary key differs (ddl={d['pk']}, spec={t.primary_key})")
        if d["unique"] != set(t.unique):
            problems.append(f"{t.name}: unique constraints differ (ddl={d['unique']}, spec={set(t.unique)})")
        spec_fks = {(fk.columns, fk.ref_table, fk.ref_columns) for fk in t.foreign_keys}
        if d["fks"] != spec_fks:
            problems.append(f"{t.name}: foreign keys differ (ddl={d['fks']}, spec={spec_fks})")
        for c in t.columns:
            ddl_not_null = c.name in d["not_null"] or c.name in t.primary_key
            if ddl_not_null == c.nullable:
                problems.append(f"{t.name}.{c.name}: nullability differs (ddl not-null={ddl_not_null})")
            if c.max_len is not None and d["max_len"].get(c.name) != c.max_len:
                problems.append(f"{t.name}.{c.name}: length differs (ddl={d['max_len'].get(c.name)}, spec={c.max_len})")
    return problems
