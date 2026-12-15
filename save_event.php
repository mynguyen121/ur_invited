<?php

require_once "db.php";
require_eboard();

if ($_SERVER["REQUEST_METHOD"] !== "POST") {
    header("Location: dashboard.php");
    exit;
}

$event_id = (int) ($_POST["event_id"] ?? 0);
$name = trim($_POST["event_name"] ?? "");
$description = trim($_POST["description"] ?? "");
$date = $_POST["event_date"] ?? "";
$start = $_POST["start_time"] ?? "";
$end = $_POST["end_time"] ?? "";
$access = $_POST["access_level"] ?? "";
$rsvp_required = (($_POST["rsvp_required"] ?? "") === "1") ? 1 : 0;
$capacity = (int) ($_POST["max_capacity"] ?? 0);
$category_id = (int) ($_POST["category_id"] ?? 0);
$club_id = (int) ($_POST["club_id"] ?? 0);
$venue_parts = explode("|", $_POST["venue"] ?? "", 2);

$back = $event_id ? "edit_event.php?event_id=" . $event_id : "dashboard.php";

try {
    if ($name === "" || strlen($name) > 200) {
        throw new RuntimeException("Event name is required (max 200 characters).");
    }

    if ($description === "") {
        throw new RuntimeException("Please add a description.");
    }

    $d = DateTime::createFromFormat("Y-m-d", $date);

    if (!$d || $d->format("Y-m-d") !== $date) {
        throw new RuntimeException("Please enter a valid date.");
    }

    if ($start === "" || $end === "" || $end <= $start) {
        throw new RuntimeException("End time must be after the start time.");
    }

    if (!in_array($access, ["Public", "Students", "Members"], true)) {
        throw new RuntimeException("Please choose who can see the event.");
    }

    if ($capacity < 1) {
        throw new RuntimeException("Maximum capacity must be at least 1.");
    }

    if (count($venue_parts) !== 2 || $venue_parts[0] === "" || $venue_parts[1] === "") {
        throw new RuntimeException("Please choose a venue.");
    }

    if ($category_id < 1) {
        throw new RuntimeException("Please choose a category.");
    }

    $pdo->beginTransaction();

    if ($event_id) {
        // update: only events hosted by a club this user manages
        if (!manages_event($event_id)) {
            throw new RuntimeException("You can only edit events hosted by your clubs.");
        }

        $stmt = $pdo->prepare(
            "UPDATE event SET
                event_name = :name, description = :description,
                event_date = :date, start_time = :start, end_time = :end,
                access_level = :access, rsvp_required = :rsvp,
                max_capacity = :capacity, building_id = :building,
                venue_name = :venue, category_id = :category
             WHERE event_id = :id"
        );
        $stmt->execute([
            "name" => $name, "description" => $description,
            "date" => $date, "start" => $start, "end" => $end,
            "access" => $access, "rsvp" => $rsvp_required,
            "capacity" => $capacity, "building" => (int) $venue_parts[0],
            "venue" => $venue_parts[1], "category" => $category_id,
            "id" => $event_id
        ]);

        $message = "Event updated.";
    } else {
        // insert: the hosting club must be one this user manages
        $stmt = $pdo->prepare(
            "SELECT 1 FROM manages WHERE user_id = :uid AND club_id = :club"
        );
        $stmt->execute(["uid" => current_user_id(), "club" => $club_id]);

        if (!$stmt->fetch()) {
            throw new RuntimeException("You can only create events for clubs you manage.");
        }

        $stmt = $pdo->prepare(
            "INSERT INTO event
                (event_name, description, event_date, start_time, end_time,
                 access_level, rsvp_required, max_capacity,
                 building_id, venue_name, category_id)
             VALUES
                (:name, :description, :date, :start, :end,
                 :access, :rsvp, :capacity,
                 :building, :venue, :category)"
        );
        $stmt->execute([
            "name" => $name, "description" => $description,
            "date" => $date, "start" => $start, "end" => $end,
            "access" => $access, "rsvp" => $rsvp_required,
            "capacity" => $capacity, "building" => (int) $venue_parts[0],
            "venue" => $venue_parts[1], "category" => $category_id
        ]);

        $new_id = (int) $pdo->lastInsertId();

        // link the event to its hosting club
        $stmt = $pdo->prepare(
            "INSERT INTO hosts (club_id, event_id) VALUES (:club, :event)"
        );
        $stmt->execute(["club" => $club_id, "event" => $new_id]);

        $message = "Event created.";
    }

    $pdo->commit();
    flash("ok", $message);
    header("Location: dashboard.php");
    exit;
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
    flash("error", "Could not save the event. Please check your entries and try again.");
}

header("Location: " . $back);
exit;