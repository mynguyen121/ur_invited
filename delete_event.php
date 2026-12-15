<?php

require_once "db.php";
require_eboard();

if ($_SERVER["REQUEST_METHOD"] !== "POST") {
    header("Location: dashboard.php");
    exit;
}

$event_id = filter_input(INPUT_POST, "event_id", FILTER_VALIDATE_INT);

try {
    if (!$event_id || !manages_event($event_id)) {
        throw new RuntimeException("You can only delete events hosted by your clubs.");
    }

    $pdo->beginTransaction();

    // remove dependent rows first so this works with any foreign key settings
    $stmt = $pdo->prepare("DELETE FROM rsvp WHERE event_id = :id");
    $stmt->execute(["id" => $event_id]);

    $stmt = $pdo->prepare("DELETE FROM hosts WHERE event_id = :id");
    $stmt->execute(["id" => $event_id]);

    $stmt = $pdo->prepare("DELETE FROM event WHERE event_id = :id");
    $stmt->execute(["id" => $event_id]);

    $pdo->commit();
    flash("ok", "Event deleted.");
} catch (RuntimeException $e) {
    flash("error", $e->getMessage());
} catch (PDOException $e) {
    if ($pdo->inTransaction()) {
        $pdo->rollBack();
    }
    error_log($e->getMessage());
    flash("error", "Could not delete the event. Please try again.");
}

header("Location: dashboard.php");
exit;