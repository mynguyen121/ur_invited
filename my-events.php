<?php

require_once "db.php";
require_login();

$stmt = $pdo->prepare(
    "SELECT e.event_id, e.event_name, e.event_date, e.start_time, e.end_time,
            e.venue_name, b.building_name, r.rsvp_status, r.rsvp_timestamp
     FROM rsvp r
     JOIN event e ON e.event_id = r.event_id
     LEFT JOIN building b ON b.building_id = e.building_id
     WHERE r.attendee_id = :id
     ORDER BY e.event_date DESC
     LIMIT 200"
);
$stmt->execute(["id" => current_user_id()]);
$rsvps = $stmt->fetchAll();

?>
<!DOCTYPE html>
<html lang="en">
    <head>
        <meta charset="UTF-8">
        <link rel="stylesheet" href="css/style.css">
        <title>My Events | URinvited</title>
    </head>

    <body>
        <header>
            <a href="index.php">
            <img src="images/logo.png"
             alt="URinvited Home"
             style="width: 200px; height: auto;">
            </a>
            <h1>My Events</h1>

            <nav aria-label="Main navigation">
                <a href="search.php">Browse Events</a> |
                <a href="profile.php">My Profile</a>
            </nav>
        </header>

        <hr>

        <main>
            <?php show_flash(); ?>

            <section>
                <h2>My RSVPs</h2>

                <p>
                    View the events you have registered for
                    and manage your RSVPs.
                </p>

                <?php if (empty($rsvps)): ?>

                    <p>You have not RSVPed to any events yet.</p>

                <?php else: ?>

                <table>
                    <caption>Your event registrations</caption>

                    <thead>
                        <tr>
                            <th scope="col">Event</th>
                            <th scope="col">Date</th>
                            <th scope="col">Time</th>
                            <th scope="col">Location</th>
                            <th scope="col">RSVP Status</th>
                            <th scope="col">Registered On</th>
                            <th scope="col">Actions</th>
                        </tr>
                    </thead>

                    <tbody>
                        <?php foreach ($rsvps as $r): ?>
                        <tr>
                            <td><?= h($r["event_name"]) ?></td>
                            <td><?= h($r["event_date"]) ?></td>
                            <td>
                                <?= h(substr($r["start_time"], 0, 5)) ?>
                                -
                                <?= h(substr($r["end_time"], 0, 5)) ?>
                            </td>
                            <td>
                                <?= h($r["building_name"]) ?>
                                <?= h($r["venue_name"]) ?>
                            </td>
                            <td><?= (int) $r["rsvp_status"] === 1 ? "Going" : "Not going" ?></td>
                            <td><?= h($r["rsvp_timestamp"]) ?></td>
                            <td>
                                <a href="event.php?event_id=<?= h($r["event_id"]) ?>">View Event</a>

                                <form action="cancel_rsvp.php" method="post">
                                    <input type="hidden" name="event_id"
                                           value="<?= h($r["event_id"]) ?>">
                                    <input type="hidden" name="from" value="my-events">
                                    <button type="submit">Cancel RSVP</button>
                                </form>
                            </td>
                        </tr>
                        <?php endforeach; ?>
                    </tbody>
                </table>

                <?php endif; ?>
            </section>

            <p>
                <a href="search.php">Find More Events</a>
            </p>
        </main>

        <hr>

        <footer>
            <small>URinvited © 2026</small>
        </footer>
    </body>
</html>