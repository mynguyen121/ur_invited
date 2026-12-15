<?php

require_once "db.php";
require_eboard();

// clubs this user manages
$stmt = $pdo->prepare(
    "SELECT c.club_name
     FROM manages m
     JOIN club c ON c.club_id = m.club_id
     WHERE m.user_id = :id
     ORDER BY c.club_name"
);
$stmt->execute(["id" => current_user_id()]);
$club_names = $stmt->fetchAll(PDO::FETCH_COLUMN);

// events hosted by those clubs, with confirmed RSVP counts
$stmt = $pdo->prepare(
    "SELECT e.event_id, e.event_name, e.event_date, e.max_capacity,
            COUNT(DISTINCT r.attendee_id) AS going
     FROM manages m
     JOIN hosts h ON h.club_id = m.club_id
     JOIN event e ON e.event_id = h.event_id
     LEFT JOIN rsvp r ON r.event_id = e.event_id AND r.rsvp_status = 1
     WHERE m.user_id = :id
     GROUP BY e.event_id, e.event_name, e.event_date, e.max_capacity
     ORDER BY e.event_date DESC
     LIMIT 200"
);
$stmt->execute(["id" => current_user_id()]);
$events = $stmt->fetchAll();

// blank values for the create form
$isEdit = false;
$ev = [
    "event_name" => "", "description" => "", "event_date" => "",
    "start_time" => "", "end_time" => "", "access_level" => "Public",
    "rsvp_required" => 1, "max_capacity" => "",
    "building_id" => "", "venue_name" => "", "category_id" => ""
];

?>
<!DOCTYPE html>
<html lang="en">
    <head>
        <meta charset="UTF-8">
        <link rel="stylesheet" href="css/style.css">
        <title>Club Dashboard | URinvited</title>
    </head>

    <body>
        <header>
            <a href="index.php">
            <img src="images/logo.png"
             alt="URinvited Home"
             style="width: 200px; height: auto;">
            </a>

            <h1>Club Dashboard</h1>

            <p>
                <strong><?= h(implode(", ", $club_names)) ?></strong>
            </p>

            <nav aria-label="Main navigation">
                <a href="search.php">Browse events</a> |
                <a href="profile.php">Profile</a>
            </nav>
        </header>

        <hr>

        <main>
            <?php show_flash(); ?>

            <details>
                <summary>
                    <strong> Create New Event</strong>
                </summary>

                <h2>Create Event</h2>

                <form action="save_event.php" method="post">
                    <?php include "event_fields.php"; ?>

                    <button type="submit">Save Event</button>
                    <button type="reset">Clear Form</button>
                </form>
            </details>

            <hr>

            <section>
                <h2>Your Club's Events - RSVP Overview</h2>

                <?php if (empty($events)): ?>

                    <p>Your club has no events yet.</p>

                <?php else: ?>

                <table>
                    <caption>Events hosted by your club</caption>

                    <thead>
                        <tr>
                            <th scope="col">Event</th>
                            <th scope="col">Date</th>
                            <th scope="col">Going</th>
                            <th scope="col">Actions</th>
                        </tr>
                    </thead>

                    <tbody>
                        <?php foreach ($events as $e): ?>
                        <tr>
                            <td><?= h($e["event_name"]) ?></td>
                            <td><?= h($e["event_date"]) ?></td>
                            <td><?= h($e["going"]) ?> / <?= h($e["max_capacity"]) ?></td>
                            <td>
                                <a href="edit_event.php?event_id=<?= h($e["event_id"]) ?>">Edit</a>
                                |
                                <a href="event.php?event_id=<?= h($e["event_id"]) ?>">View</a>

                                <form action="delete_event.php" method="post"
                                      onsubmit="return confirm('Delete this event?')">
                                    <input type="hidden" name="event_id"
                                           value="<?= h($e["event_id"]) ?>">
                                    <button type="submit">Delete</button>
                                </form>
                            </td>
                        </tr>
                        <?php endforeach; ?>
                    </tbody>
                </table>

                <?php endif; ?>
            </section>
        </main>

        <hr>

        <footer>
            <small>URinvited © 2026</small>
        </footer>
    </body>
</html>