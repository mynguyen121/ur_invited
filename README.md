# UR Invited

**UR Invited** is a relational database project for discovering University of Rochester events and managing club memberships, event hosting, and RSVPs.

The project focuses on relational database design, data integration, data preparation, integrity constraints, bulk data loading, and SQL-based operations. It uses real university event data from CCC (https://ccc.rochester.edu/home_login) and supplements unavailable information with synthesized data to create a connected dataset for database operations and testing.

> **Project Status:** Database design, database implementation, and the ETL pipeline are completed. Web application is currently under development.


## Problem Statement

University events involve information distributed across different organizations, event schedules, locations, categories, and participation requirements. Managing this information requires a consistent structure for connecting events with their organizers, locations, attendees, and participation records.

UR Invited explores how a relational database can support these relationships while maintaining data consistency and supporting meaningful queries.

The project addresses three main challenges:

- **Relational data modeling:** Representing events, clubs, attendees, locations, memberships, and RSVP relationships without duplicating data.
- **Data availability:** Preparing a sufficiently connected dataset when source information is incomplete or unavailable.
- **Data integrity:** Maintaining relationships between entities through keys, constraints, and structured database operations.

## Database Design

The database consists of 12 relations covering attendees, university users, guests, clubs, events, locations, categories, memberships, management relationships, hosting relationships, and RSVPs.


### Entity-Relationship Diagram

<img width="1472" height="797" alt="Screenshot 2026-11-26 153340" src="https://github.com/user-attachments/assets/462772d0-5787-4ca0-93a8-d4d1adb04299" />


### Schema

| Relation | Description |
|---|---|
| `attendee` | Common attendee information |
| `ur_user` | University of Rochester users |
| `guest` | Non-UR attendees |
| `club` | Student organizations |
| `event` | Event details, dates, and associated information |
| `event_category` | Event classification |
| `building` | Campus and event buildings |
| `venue` | Locations within buildings |
| `rsvp` | Attendee responses to events |
| `hosts` | Club-event hosting relationships |
| `member_of` | Club membership relationships |
| `manages` | Club management relationships |

### Design Considerations

- **Supertype/subtype modeling:** `attendee` provides a shared identity for `ur_user` and `guest`, allowing participation relationships to reference a common entity.
- **Associative relations:** `rsvp`, `hosts`, `member_of`, and `manages` represent relationships between entities while supporting relational integrity.
- **Composite keys:** Used where multiple attributes collectively identify a record or relationship.
- **Location modeling:** `building` and `venue` separate building-level information from individual event locations.

## Data Preparation

### Source Data

A portion of the event dataset originates from University of Rochester event information. Source records were organized into the database structure, with unavailable information supplemented using synthetic data.

### Data Supplementation

Synthetic data was created to populate the database and support interconnected queries and operations, including:

- User and guest records
- Club membership and management relationships
- RSVP records
- Supplementary event information

Excel functions such as `RANDBETWEEN()` and `RANDARRAY()` were used to generate numerical data, while randomly generated names were used for synthetic individuals.

Synthetic records do not represent actual students, club membership, RSVPs, or event attendance.

### Data Loading

Prepared data is stored in CSV files and imported into MariaDB using `LOAD DATA LOCAL INFILE`.

The database is populated through separate SQL scripts:

- `create.sql` — creates the database tables and constraints
- `load.sql` — bulk-loads the prepared data

Loading order follows the database dependencies to ensure referenced records exist before dependent records are imported. The [ETL pipeline](#etl-pipeline) automates cleaning, validating and loading these files.

## SQL Implementation

The project supports relational queries and database operations across interconnected tables, including:

- Multi-table joins
- Filtering and sorting
- Aggregation and grouping
- Insert, update, and delete operations
- Referential integrity through primary and foreign keys
- Bulk data loading

### Example: Events by Club

```sql
SELECT
    c.club_name,
    e.event_name,
    e.event_date
FROM club c
JOIN hosts h
    ON c.club_id = h.club_id
JOIN event e
    ON h.event_id = e.event_id
ORDER BY c.club_name, e.event_date;
```

### Example: RSVP Counts

```sql
SELECT
    e.event_id,
    e.event_name,
    COUNT(r.attendee_id) AS rsvp_count
FROM event e
LEFT JOIN rsvp r
    ON e.event_id = r.event_id
GROUP BY e.event_id, e.event_name
ORDER BY rsvp_count DESC;
```

### Example: Events Without RSVPs

```sql
SELECT
    e.event_id,
    e.event_name,
    e.event_date
FROM event e
LEFT JOIN rsvp r
    ON e.event_id = r.event_id
WHERE r.event_id IS NULL;
```

These queries demonstrate how the relational structure can be used to retrieve information across entities and identify records based on their relationships.

## Technology

- **Database:** MariaDB
- **Language:** SQL, Python 3.10+ (pandas, PyMySQL, bcrypt, PyYAML)
- **Data format:** CSV
- **Data preparation:** Excel (source CSVs), Python ETL pipeline (cleaning, validation, loading)
- **Testing / tooling:** pytest, ruff, Make, GitHub Actions, optional Docker Compose
- **Version control:** Git / GitHub

## Project Structure

```text
ur_invited/
├── README.md
├── Makefile                  # single entry point: make run
├── pyproject.toml            # package + dependencies (pip install -e ".[dev]")
├── create.sql                # schema (source of truth, unchanged)
├── load.sql                  # original bulk-load script (unchanged)
├── queries.sql               # example queries (unchanged; run as a smoke test after loading)
├── config/pipeline.yaml      # paths, transform and validation settings
├── .env.example              # database connection settings (copy to .env)
├── docker-compose.yml        # optional throw-away MariaDB
├── data/                     # 12 source CSVs
│   ├── processed/            # (generated) cleaned CSVs, git-ignored
│   └── rejects/              # (generated) quarantined rows in --lenient mode, git-ignored
├── src/ur_invited_etl/       # the pipeline
│   ├── extract.py  transform.py  validate.py  load.py
│   ├── schema.py             # Python mirror of create.sql + drift check
│   └── cli.py  pipeline.py  config.py  csvio.py  sqlutil.py  issues.py
├── tests/                    # pytest suite + small synthetic sample in tests/fixtures/sample
└── .github/workflows/ci.yml  # lint + tests + full run against MariaDB
```

## ETL Pipeline

The pipeline turns the source CSVs in `data/` into a validated, loaded MariaDB database. It reuses `create.sql` and
`queries.sql` as they are and writes cleaned CSVs in exactly the format `load.sql` expects.

```text
data/*.csv ──extract──▶ transform ──▶ validate ──▶ data/processed/*.csv ──load──▶ MariaDB ──verify──▶ reports/run_report.json
 (12 files)   read      types, dates,   keys, FKs,   (cleaned, load.sql-        create.sql +   row counts,
              strings   hashing         business     compatible)                 INSERTs in     queries.sql
                                        rules                                    1 transaction  smoke test
```

| Stage | What it does |
|---|---|
| **Extract** | Reads the 12 CSVs (`load.sql` dialect: `\N` = NULL, quoted multi-line fields). Fails fast on missing files, missing columns or ragged rows. |
| **Transform** | Converts to proper types; normalises dates (`M/D/YYYY` → ISO), times, booleans, whitespace and unicode; lower-cases e-mails; applies schema defaults to blanks; decodes the hex poster to bytes; bcrypt-hashes plain-text passwords (`$2y$`, verifiable with PHP `password_verify`). Idempotent. |
| **Validate** | Runs **before** touching the database: NOT NULL, lengths, patterns, allowed values, primary/unique keys (case- and accent-insensitive, like MariaDB's collation), foreign keys, and the business rules from Milestone 2 (see below). Errors block the load; warnings are reported. |
| **Load** | Checks that the Python schema still matches `create.sql`, creates the database (utf8mb4) if needed, runs `create.sql`, inserts all tables in foreign-key order inside **one transaction** (rolled back on any error). |
| **Verify** | Compares database row counts with the cleaned data and executes every statement in `queries.sql` as a smoke test. |

### Quick start

```bash
cp .env.example .env          # set DB_USER / DB_PASSWORD (and DB_HOST / DB_PORT / DB_NAME if needed)
make db-up                    # optional: start MariaDB in Docker using the .env settings
make run                      # create .venv, transform, validate, load, verify
```

`make run` is equivalent to `python -m ur_invited_etl run` (also installed as the `ur-etl` command). Without a
database you can still run the first stages:

| Command | Needs DB | Effect |
|---|---|---|
| `make validate` | no | extract + transform + validate, prints findings |
| `make transform` | no | the above, plus writes cleaned CSVs to `data/processed/` |
| `make load` | yes | loads `data/processed/` (re-validated first) into the database |
| `make run` | yes | everything, plus the run report in `reports/run_report.json` |
| `make run-lenient` | yes | like `run`, but invalid rows (and rows depending on them) are written to `data/rejects/` and the rest is loaded |
| `make test` / `make lint` | optional | pytest (DB integration tests run only if a database is reachable) / ruff |

Useful flags: `--source DIR` (read CSVs from another folder), `--config FILE`, `--no-hash`, `--skip-load`, `-v`.
Exit codes: `0` ok, `2` data validation failed, `3` source files unusable, `4` database/load error.

Re-running is safe: with the default `recreate_schema: true` the tables are dropped and rebuilt, so the database always
mirrors the source files. Settings live in `config/pipeline.yaml`; credentials come only from the environment or `.env`.

### Validation rules

*Errors (block the load)* — column rules and keys from `create.sql`, plus rules from the Milestone 2 design:

- every attendee is **exactly one** of `ur_user` / `guest` (ISA is total and disjoint);
- `ur_user.is_eboard` is TRUE **iff** the user has at least one `manages` row (derived attribute);
- every event has at least one `hosts` row;
- guests may only RSVP to `Public` events; `Members` events require the RSVPing user to belong to / manage a hosting club;
- e-mail format; `ur_id` is 8 digits; `class_year` is 4 digits; poster size fits `MEDIUMBLOB`.

*Warnings (reported, never block)* — events ending before they start (overnight events), event capacity larger than venue
capacity, more confirmed RSVPs than capacity, RSVPs on events with `rsvp_required = 0`, possible duplicate events
(same name, date and start time), UR users without a `@u.rochester.edu` address, non-PNG posters, plain-text passwords
found and hashed, unused `Members` access level.

### Findings on the current data and SQL files

Running the pipeline on the project data (12 tables, 1,541 events, 6,177 RSVPs) passes with **0 errors**. Things worth
knowing:

1. **`load.sql` cannot load the dates in `event.csv` as they are.** The dates are `M/D/YYYY` (e.g. `8/27/2026`); loading
   them with `LOAD DATA` into a `DATE` column silently stores `0000-00-00` for all 1,541 events (verified on MariaDB 10.11).
   The pipeline writes ISO dates to `data/processed/`, which load through the original `load.sql` correctly.
2. **`create.sql` cannot be re-run on a populated database**: it drops parent tables (`attendee`, `club`, ...) before
   their children, which MariaDB rejects while foreign keys exist. The pipeline runs it with `FOREIGN_KEY_CHECKS=0`.
3. `create.sql` defines `club` twice; the first definition (`VARCHAR(100)`, one combined UNIQUE) is discarded by the second
   (`VARCHAR(80)`, two separate UNIQUEs). Harmless, but the first block can be deleted.
4. `create.sql` sets no character set; names such as `Piñata` need `utf8mb4`. The pipeline creates the database as utf8mb4.
5. All 300 synthetic users share the plain-text password `abcdef123`; the pipeline hashes them with bcrypt.
6. `load.sql` hard-codes a local Windows path and needs `LOCAL INFILE`; the pipeline needs neither.
7. Data observations (warnings): 10 overnight events (end time after midnight), 10 events without a venue, 47 possible
   duplicate events, 49 events with `rsvp_required = 0` that still have RSVPs (Milestone 2 assumes RSVP is required for every
   event), and **no event uses the `Members` access level**, so `member_of` does not yet influence any access decision.

Run `make validate` to see the live list. Each finding includes the offending row numbers and keys.

### Tests

`make test` runs 43 tests: schema drift against `create.sql` and `load.sql` (table order and column lists), CSV
round-trips, every transform rule, every validation rule (including lenient quarantine cascades), CLI exit codes, the
full real dataset, and (with a database) an end-to-end load, idempotent re-run, transaction rollback and count verification.
Unit tests use a small **synthetic sample** in `tests/fixtures/sample/` (5 attendees, 4 events); the real data is only used
by `tests/test_full_dataset.py`. Database tests use a separate `ur_invited_test` database.

### Notes for the web front end (PHP)

- The pipeline and the website only share the database: point PHP at the same `DB_*` settings; nothing else is coupled.
- Use a **separate, least-privilege database account** for the website (the pipeline needs `CREATE/DROP/INSERT`; the site
  usually needs `SELECT` plus `INSERT/UPDATE/DELETE` on `rsvp` and `event`).
- `ur_user.password` holds a bcrypt hash with the `$2y$` prefix: use `password_verify($input, $hash)`.
- Posters are PNG bytes in `event.poster`; serve them with `Content-Type: image/png`.
- Set the connection charset to `utf8mb4`.
- A full reload (`make run`) replaces all data, including RSVPs created through the website; run it only to (re)build
  the dataset, not against a live site.

## Setup (manual, without the pipeline)

### Requirements

- MariaDB or compatible MySQL database
- SQL client supporting `LOAD DATA LOCAL INFILE`

### 1. Create a database

```sql
CREATE DATABASE ur_invited CHARACTER SET utf8mb4;
USE ur_invited;
```

### 2. Create the schema

```sql
SOURCE create.sql;
```

### 3. Load the data

Run `make transform` first, then edit the paths in `load.sql` to point at `data/processed/` (the raw files in `data/`
have `M/D/YYYY` dates that `load.sql` cannot parse), then:

```sql
SOURCE load.sql;
```

Ensure `LOCAL INFILE` is enabled if required by your SQL client.

## Limitations

- Some event information was unavailable and supplemented with synthetic data; supplemented attributes are not verified event information.
- Users, guests, memberships, management relationships, and RSVP records are synthetic.
- Event categories and access classifications may rely on assumptions or keyword-based rules.
- RSVP records represent simulated responses, not actual attendance.
- Application-level authorization is not implemented.
- The database has not been benchmarked for production-scale workloads.

## Future Development

- Build a web interface for event discovery.
- Implement filtering by date, category, club, and location.
- Add authentication and access control for public, student, and club-member events.
- Implement event RSVP workflows.
- Develop analytics for event distribution, RSVP patterns, and club activity.
- Make the synthetic-data generation (currently done in Excel) reproducible with a seeded Python script.

---

*UR Invited is a portfolio project, not an official University of Rochester event platform.*
