<?php

require_once "db.php";

if ($_SERVER["REQUEST_METHOD"] !== "POST") {
    header("Location: search.php");
    exit;
}

$event_id = filter_input(INPUT_POST, "event_id", FILTER_VALIDATE_INT);
$back = "event.php?event_id=" . (int) $event_id;

try {
    if (!$event_id || !can_view_event($event_id)) {
        throw new RuntimeException("You do not have access to that event.");
    }

    $stmt = $pdo->prepare(
        "SELECT rsvp_required, max_capacity FROM event WHERE event_id = :id"
    );
    $stmt->execute(["id" => $event_id]);
    $event = $stmt->fetch();

    if (!$event["rsvp_required"]) {
        throw new RuntimeException("This event does not need an RSVP.");
    }

    $pdo->beginTransaction();

    // logged-in users RSVP as themselves; guests RSVP with just an email
    $attendee_id = current_user_id();

    if ($attendee_id === null) {
        $attendee_id = guest_attendee_id(trim($_POST["email"] ?? ""), true);
    }

    // is the event full (not counting this person)?
    $stmt = $pdo->prepare(
        "SELECT COUNT(*) FROM rsvp
         WHERE event_id = :event_id AND rsvp_status = 1 AND attendee_id <> :id"
    );
    $stmt->execute(["event_id" => $event_id, "id" => $attendee_id]);

    if ((int) $stmt->fetchColumn() >= (int) $event["max_capacity"]) {
        throw new RuntimeException("Sorry, this event is full.");
    }

    // changing a response updates the row instead of creating a duplicate
    $stmt = $pdo->prepare(
        "SELECT 1 FROM rsvp WHERE attendee_id = :id AND event_id = :event_id"
    );
    $stmt->execute(["id" => $attendee_id, "event_id" => $event_id]);

    if ($stmt->fetch()) {
        $stmt = $pdo->prepare(
            "UPDATE rsvp
             SET rsvp_status = 1, rsvp_timestamp = NOW()
             WHERE attendee_id = :id AND event_id = :event_id"
        );
    } else {
        $stmt = $pdo->prepare(
            "INSERT INTO rsvp (attendee_id, event_id, rsvp_status, rsvp_timestamp)
             VALUES (:id, :event_id, 1, NOW())"
        );
    }

    $stmt->execute(["id" => $attendee_id, "event_id" => $event_id]);

    $pdo->commit();
    flash("ok", "You are registered. See you there!");
} catch (RuntimeException $e) {
    if ($pdo->inTransaction()) {
        $pdo->rollBack();
    }
    flash("error", $e->getMessage());
} catch (PDOException $e) {
    if ($pdo->inTransaction()) {
        $pdo->rollBack();
    }
    error_log($e->getMessage());
    flash("error", "Could not save your RSVP. Please try again.");
}

header("Location: " . $back);
exit;