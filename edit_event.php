<?php

require_once "db.php";
require_eboard();

$event_id = filter_input(INPUT_GET, "event_id", FILTER_VALIDATE_INT);

if (!$event_id || !manages_event($event_id)) {
    flash("error", "You can only edit events hosted by your clubs.");
    header("Location: dashboard.php");
    exit;
}

$stmt = $pdo->prepare(
    "SELECT event_name, description, event_date, start_time, end_time,
            access_level, rsvp_required, max_capacity,
            building_id, venue_name, category_id
     FROM event
     WHERE event_id = :id"
);
$stmt->execute(["id" => $event_id]);
$ev = $stmt->fetch();

$isEdit = true;

?>
<!DOCTYPE html>
<html lang="en">
    <head>
        <meta charset="UTF-8">
        <link rel="stylesheet" href="css/style.css">
        <title>Edit Event | URinvited</title>
    </head>

    <body>
        <header>
            <a href="index.php">
            <img src="images/logo.png"
             alt="URinvited Home"
             style="width: 200px; height: auto;">
            </a>

            <h1>Edit Event</h1>

            <nav aria-label="Main navigation">
                <a href="dashboard.php">Dashboard</a> |
                <a href="profile.php">Profile</a>
            </nav>
        </header>

        <hr>

        <main>
            <?php show_flash(); ?>

            <section>
                <form action="save_event.php" method="post">
                    <input type="hidden" name="event_id" value="<?= h($event_id) ?>">

                    <?php include "event_fields.php"; ?>

                    <button type="submit">Save Changes</button>
                    <a href="dashboard.php">Cancel</a>
                </form>
            </section>
        </main>

        <hr>

        <footer>
            <small>URinvited © 2026</small>
        </footer>
    </body>
</html>