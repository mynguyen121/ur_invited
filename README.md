# UR Invited

**UR Invited** is a relational database project for discovering University of Rochester events and managing club memberships, events, and RSVPs.

The project focuses on relational database design, data integration, data preparation, integrity constraints, bulk data loading, and SQL-based operations. It uses real university event data from CCC (https://ccc.rochester.edu/home_login) and supplements unavailable information with synthesized data to create a dataset for database operations and testing.

> **Project Status:** Database design and database implementation are completed. Web application is currently under development.


## Problem Statement

University events involve information distributed across different organizations, event schedules, locations, categories, and participation requirements. Managing this information requires a consistent structure for connecting events with their organizers, locations, attendees, and participation records.

UR Invited explores how a relational database can support these relationships while maintaining data consistency and supporting meaningful queries.

The project addresses three main challenges:

- **Relational data modeling:** Representing events, clubs, attendees, locations, memberships, and RSVP relationships while minimizing redundant data.
- **Data integrity:** Enforcing relationships between records through primary keys, foreign keys, and database constraints.

## Database Design

The database consists of 12 relations: attendees, university users, guests, clubs, events, locations, categories, memberships, management relationships, hosting relationships, and RSVPs.


### Entity-Relationship Diagram

<img width="1472" height="797" alt="Screenshot 2026-11-26 153340" src="https://github.com/user-attachments/assets/462772d0-5787-4ca0-93a8-d4d1adb04299" />


### Schema

| Relation | Description |
|---|---|
| `attendee` | Attendee basic information |
| `ur_user` | University of Rochester users information |
| `guest` | Non-UR attendees information |
| `club` | Student organizations information |
| `event` | Event details, dates, and associated information |
| `event_category` | Event classification |
| `building` | Campus and event buildings |
| `venue` | Locations within buildings |
| `rsvp` | Attendee responses to events |
| `hosts` | Club-event hosting relationships |
| `member_of` | Club membership relationships |
| `manages` | Club management relationships |

### Design Considerations

- **Shared attendee model:** `attendee` serves as the common entity for `ur_user` and `guest`, allowing both to be referenced through a shared 'attendee' identity rather than maintaining separate participation structures.
- **Associative relations:** separate tables represent RSVP responses, club memberships, club management roles, and event hosting, keeping these relationships independent of the core entity records.
- **Composite keys:** Used to uniquely identify records in relationships or entities where a single attribute is insufficient.
- **Location modeling:** `building` and `venue` distinguish campus buildings from specific locations within them, allowing events to reference more precise locations.

## Data Preparation

### Source Data

A portion of the event dataset is from University of Rochester CCC (https://ccc.rochester.edu/home_login). Source records were organized into the database structure, with unavailable information was synthesized.

### Data Supplementation

Synthetic data includes:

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

Loading order follows the database dependencies to ensure referenced records exist before dependent records are imported.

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
- **Language:** SQL
- **Data format:** CSV
- **Data preparation:** Excel
- **Version control:** Git / GitHub

## Project Structure

<!-- Update this to match the final repository -->

```text
UR-Invited/
├── README.md
├── create.sql
├── load.sql
├── queries.sql
└── data/
    ├── attendee.csv
    ├── ur_user.csv
    ├── guest.csv
    ├── club.csv
    ├── building.csv
    ├── venue.csv
    ├── event_category.csv
    ├── event.csv
    ├── rsvp.csv
    ├── hosts.csv
    ├── manages.csv
    └── member_of.csv
```

## Setup

### Requirements

- MariaDB or compatible MySQL database
- SQL client supporting `LOAD DATA LOCAL INFILE`

### 1. Create a database

```sql
CREATE DATABASE ur_invited;
USE ur_invited;
```

### 2. Create the schema

```sql
SOURCE create.sql;
```

### 3. Load the data

```sql
SOURCE load.sql;
```

Ensure the CSV files are located in the paths referenced by `load.sql` and that `LOCAL INFILE` is enabled if required by your SQL client.

## Future Development

- Build a web interface for event finding.
- Implement filtering by date, category, club, and location.
- Add authentication and access control for public, and student-only events.
- Implement event RSVP workflows.
- Develop analytics for event distribution, RSVP patterns, and club activity.

---
