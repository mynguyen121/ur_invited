<?php

require_once "db.php";

if ($_SERVER["REQUEST_METHOD"] !== "POST") {
    header("Location: search.php");
    exit;
}

$event_id = filter_input(INPUT_POST, "event_id", FILTER_VALIDATE_INT);

// come back to the page the user clicked from
$back = (($_POST["from"] ?? "") === "my-events")
    ? "my-events.php"
    : "event.php?event_id=" . (int) $event_id;

try {
    if (!$event_id) {
        throw new RuntimeException("Invalid event.");
    }

    $attendee_id = current_user_id();

    if ($attendee_id === null) {
        $attendee_id = guest_attendee_id(trim($_POST["email"] ?? ""), false);
    }

    $stmt = $pdo->prepare(
        "DELETE FROM rsvp WHERE attendee_id = :id AND event_id = :event_id"
    );
    $stmt->execute(["id" => $attendee_id, "event_id" => $event_id]);

    if ($stmt->rowCount() > 0) {
        flash("ok", "Your RSVP was cancelled.");
    } else {
        flash("error", "You had no RSVP for that event.");
    }
} catch (RuntimeException $e) {
    flash("error", $e->getMessage());
} catch (PDOException $e) {
    error_log($e->getMessage());
    flash("error", "Could not cancel your RSVP. Please try again.");
}

header("Location: " . $back);
exit;