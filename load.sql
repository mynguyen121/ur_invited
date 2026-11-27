-- ============================================================
-- UR Invited | Team 4 | Task C: load.sql
-- ============================================================
-- Replace the file path below with the location of the csv file on your computer.

LOAD DATA LOCAL INFILE 'E:/2. UROC/CSC261/milestone3/attendee.csv' INTO TABLE attendee
  CHARACTER SET utf8mb4
  FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\n'
  IGNORE 1 LINES (attendee_id, email);

LOAD DATA LOCAL INFILE 'E:/2. UROC/CSC261/milestone3/ur_user.csv' INTO TABLE ur_user
  CHARACTER SET utf8mb4
  FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\n'
  IGNORE 1 LINES (attendee_id, ur_id, first_name, last_name, password, class_year, pronouns, is_eboard);

LOAD DATA LOCAL INFILE 'E:/2. UROC/CSC261/milestone3/guest.csv' INTO TABLE guest
  CHARACTER SET utf8mb4
  FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\n'
  IGNORE 1 LINES (attendee_id);

LOAD DATA LOCAL INFILE 'E:/2. UROC/CSC261/milestone3/club.csv' INTO TABLE club
  CHARACTER SET utf8mb4
  FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\n'
  IGNORE 1 LINES (club_id, club_name, contact_email);

LOAD DATA LOCAL INFILE 'E:/2. UROC/CSC261/milestone3/building.csv' INTO TABLE building
  CHARACTER SET utf8mb4
  FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\n'
  IGNORE 1 LINES (building_id, building_name);

LOAD DATA LOCAL INFILE 'E:/2. UROC/CSC261/milestone3/event_category.csv' INTO TABLE event_category
  CHARACTER SET utf8mb4
  FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\n'
  IGNORE 1 LINES (category_id, category_name);

LOAD DATA LOCAL INFILE 'E:/2. UROC/CSC261/milestone3/venue.csv' INTO TABLE venue
  CHARACTER SET utf8mb4
  FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\n'
  IGNORE 1 LINES (building_id, venue_name, venue_cap);

-- poster is a PNG image stored in the BLOB column; the CSV holds it as hex text and UNHEX() decodes it.
LOAD DATA LOCAL INFILE 'E:/2. UROC/CSC261/milestone3/event.csv' INTO TABLE event
  CHARACTER SET utf8mb4
  FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\n'
  IGNORE 1 LINES (event_id, event_name, description, event_date, start_time, end_time,
                  access_level, rsvp_required, max_capacity, building_id, venue_name, category_id,
                  @poster_hex)
  SET poster = UNHEX(@poster_hex);

LOAD DATA LOCAL INFILE 'E:/2. UROC/CSC261/milestone3/rsvp.csv' INTO TABLE rsvp
  CHARACTER SET utf8mb4
  FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\n'
  IGNORE 1 LINES (attendee_id, event_id, rsvp_status, rsvp_timestamp);

LOAD DATA LOCAL INFILE 'E:/2. UROC/CSC261/milestone3/hosts.csv' INTO TABLE hosts
  CHARACTER SET utf8mb4
  FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\n'
  IGNORE 1 LINES (club_id, event_id);

LOAD DATA LOCAL INFILE 'E:/2. UROC/CSC261/milestone3/manages.csv' INTO TABLE manages
  CHARACTER SET utf8mb4
  FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\n'
  IGNORE 1 LINES (user_id, club_id);

LOAD DATA LOCAL INFILE 'E:/2. UROC/CSC261/milestone3/member_of.csv' INTO TABLE member_of
  CHARACTER SET utf8mb4
  FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\n'
  IGNORE 1 LINES (user_id, club_id);