DROP TABLE IF EXISTS club; 

CREATE TABLE club (
club_id INT AUTO_INCREMENT KEY,
club_name VARCHAR(100) NOT NULL,
contact_email VARCHAR(100) NOT NULL,
UNIQUE(club_name, contact_email)
);

DROP TABLE IF EXISTS attendee; 

CREATE TABLE attendee (
attendee_id INT NOT NULL AUTO_INCREMENT,
email VARCHAR(100) NOT NULL,
PRIMARY KEY (attendee_id),
UNIQUE (email)
);

DROP TABLE IF EXISTS ur_user;

CREATE TABLE ur_user (
attendee_id INT NOT NULL,
ur_id CHAR(8) NOT NULL,
first_name VARCHAR(40) NOT NULL,
last_name VARCHAR(40) NOT NULL,
password VARCHAR(255) NOT NULL,
class_year CHAR(4) NULL,
pronouns VARCHAR(20) NULL,
is_eboard BOOLEAN NOT NULL DEFAULT FALSE,
PRIMARY KEY (attendee_id),
UNIQUE KEY uq_ur_user_urid (ur_id),
CONSTRAINT fk_ur_user_attendee FOREIGN KEY (attendee_id)
REFERENCES attendee (attendee_id) ON DELETE CASCADE
);

DROP TABLE IF EXISTS guest;

CREATE TABLE guest (
attendee_id INT NOT NULL,
PRIMARY KEY (attendee_id),
CONSTRAINT fk_guest_attendee FOREIGN KEY (attendee_id)
REFERENCES attendee (attendee_id) ON DELETE CASCADE
);

DROP TABLE IF EXISTS club;

CREATE TABLE club (
club_id INT NOT NULL AUTO_INCREMENT,
club_name VARCHAR(80) NOT NULL,
contact_email VARCHAR(100) NOT NULL,
PRIMARY KEY (club_id),
UNIQUE KEY uq_club_name (club_name),
UNIQUE KEY uq_club_email (contact_email)
);

DROP TABLE IF EXISTS building;

CREATE TABLE building (
building_id INT NOT NULL AUTO_INCREMENT,
building_name VARCHAR(80) NOT NULL,
PRIMARY KEY (building_id),
UNIQUE KEY uq_building_name (building_name)
);

DROP TABLE IF EXISTS event_category;

CREATE TABLE event_category (
category_id INT NOT NULL AUTO_INCREMENT,
category_name VARCHAR(40) NOT NULL,
PRIMARY KEY (category_id),
UNIQUE KEY uq_category_name (category_name)
);

DROP TABLE IF EXISTS venue;

CREATE TABLE venue (
building_id INT NOT NULL,
venue_name VARCHAR(80) NOT NULL,
venue_cap INT NULL,
PRIMARY KEY (building_id, venue_name),
CONSTRAINT chk_venue_cap CHECK (venue_cap IS NULL OR venue_cap > 0),
CONSTRAINT fk_venue_building FOREIGN KEY (building_id)
REFERENCES building (building_id) ON DELETE CASCADE
);

DROP TABLE IF EXISTS event;

CREATE TABLE event (
event_id INT NOT NULL AUTO_INCREMENT,
event_name VARCHAR(200) NOT NULL,
description TEXT NULL,
event_date DATE NULL,
start_time TIME NULL,
end_time TIME NULL,
access_level VARCHAR(10) NOT NULL DEFAULT 'Public',
rsvp_required BOOLEAN NOT NULL DEFAULT TRUE,
max_capacity INT NOT NULL,
poster MEDIUMBLOB NULL,
building_id INT NULL,
venue_name VARCHAR(80) NULL,
category_id INT NULL,
PRIMARY KEY (event_id),
KEY idx_event_date (event_date),
KEY idx_event_category (category_id),
KEY idx_event_venue (building_id, venue_name),
CONSTRAINT chk_event_access CHECK (access_level IN ('Members', 'Students', 'Public')),
CONSTRAINT chk_event_capacity CHECK (max_capacity > 0),
CONSTRAINT fk_event_venue FOREIGN KEY (building_id, venue_name)
REFERENCES venue (building_id, venue_name)
ON UPDATE CASCADE ON DELETE SET NULL,
CONSTRAINT fk_event_category FOREIGN KEY (category_id)
REFERENCES event_category (category_id)
ON DELETE SET NULL
);

DROP TABLE IF EXISTS rsvp;

CREATE TABLE rsvp (
attendee_id INT NOT NULL,
event_id INT NOT NULL,
rsvp_status BOOLEAN NOT NULL DEFAULT TRUE,
rsvp_timestamp TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
PRIMARY KEY (attendee_id, event_id),
KEY idx_rsvp_event (event_id),
CONSTRAINT fk_rsvp_attendee FOREIGN KEY (attendee_id)
REFERENCES attendee (attendee_id) ON DELETE CASCADE,
CONSTRAINT fk_rsvp_event FOREIGN KEY (event_id)
REFERENCES event (event_id) ON DELETE CASCADE
);

DROP TABLE IF EXISTS hosts;

CREATE TABLE hosts (
club_id INT NOT NULL,
event_id INT NOT NULL,
PRIMARY KEY (club_id, event_id),
KEY idx_hosts_event (event_id),
CONSTRAINT fk_hosts_club FOREIGN KEY (club_id)
REFERENCES club (club_id) ON DELETE CASCADE,
CONSTRAINT fk_hosts_event FOREIGN KEY (event_id)
REFERENCES event (event_id) ON DELETE CASCADE
);

DROP TABLE IF EXISTS manages;

CREATE TABLE manages (
user_id INT NOT NULL,
club_id INT NOT NULL,
PRIMARY KEY (user_id, club_id),
KEY idx_manages_club (club_id),
CONSTRAINT fk_manages_user FOREIGN KEY (user_id)
REFERENCES ur_user (attendee_id) ON DELETE CASCADE,
CONSTRAINT fk_manages_club FOREIGN KEY (club_id)
REFERENCES club (club_id) ON DELETE CASCADE
);

DROP TABLE IF EXISTS member_of;

CREATE TABLE member_of (
user_id INT NOT NULL,
club_id INT NOT NULL,
PRIMARY KEY (user_id, club_id),
KEY idx_member_club (club_id),
CONSTRAINT fk_member_user FOREIGN KEY (user_id)
REFERENCES ur_user (attendee_id) ON DELETE CASCADE,
CONSTRAINT fk_member_club FOREIGN KEY (club_id)
REFERENCES club (club_id) ON DELETE CASCADE
);

