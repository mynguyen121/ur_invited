# UR Invited

**UR Invited** is a relational database project for discovering University of Rochester events and managing club memberships, event hosting, and RSVPs.

The project focuses on relational database design, data integration, data preparation, integrity constraints, bulk data loading, and SQL-based operations. It uses real university event data from CCC (https://ccc.rochester.edu/home_login) and supplements unavailable information with synthesized data to create a connected dataset for database operations and testing.

> **Project Status:** Database design and database implementation are completed. Web application is currently under development.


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
- Improve data preparation, reproducibility, and validation automation.

---

*UR Invited is a portfolio project, not an official University of Rochester event platform.*
