-- Event by club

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

-- RSVP Counts
SELECT
    e.event_id,
    e.event_name,
    COUNT(r.attendee_id) AS rsvp_count
FROM event e
LEFT JOIN rsvp r
    ON e.event_id = r.event_id
GROUP BY e.event_id, e.event_name
ORDER BY rsvp_count DESC;

-- Events Without RSVPs
SELECT
    e.event_id,
    e.event_name,
    e.event_date
FROM event e
LEFT JOIN rsvp r
    ON e.event_id = r.event_id
WHERE r.event_id IS NULL;