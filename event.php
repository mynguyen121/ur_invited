<?php

require_once "db.php";

$event_id = filter_input(INPUT_GET, "event_id", FILTER_VALIDATE_INT);

if (!$event_id || $event_id < 1) {
    http_response_code(400);
    exit("Invalid event ID.");
}

// get the event plus its building and category
$stmt = $pdo->prepare(
    "SELECT e.*, b.building_name, ec.category_name
     FROM event e
     LEFT JOIN building b ON e.building_id = b.building_id
     LEFT JOIN event_category ec ON e.category_id = ec.category_id
     WHERE e.event_id = :event_id"
);
$stmt->execute(["event_id" => $event_id]);
$event = $stmt->fetch();

if (!$event) {
    http_response_code(404);
    exit("Event not found.");
}

// access control: members-only and student events are hidden from visitors who cannot see them
if (!can_view_event($event_id)) {
    http_response_code(403);
    exit("You do not have access to this event. Try logging in.");
}

// clubs hosting the event
$stmt = $pdo->prepare(
    "SELECT c.club_name
     FROM club c
     JOIN hosts h ON c.club_id = h.club_id
     WHERE h.event_id = :event_id
     ORDER BY c.club_name"
);
$stmt->execute(["event_id" => $event_id]);
$clubs = $stmt->fetchAll(PDO::FETCH_COLUMN);

// how many people are going
$stmt = $pdo->prepare(
    "SELECT COUNT(*) FROM rsvp WHERE event_id = :event_id AND rsvp_status = 1"
);
$stmt->execute(["event_id" => $event_id]);
$going = (int) $stmt->fetchColumn();

// is the logged-in user already going?
$already_going = false;

if (is_logged_in()) {
    $stmt = $pdo->prepare(
        "SELECT rsvp_status FROM rsvp
         WHERE attendee_id = :id AND event_id = :event_id"
    );
    $stmt->execute(["id" => current_user_id(), "event_id" => $event_id]);
    $mine = $stmt->fetch();
    $already_going = $mine && (int) $mine["rsvp_status"] === 1;
}

?>
<!DOCTYPE html>
<html lang="en">
    <head>
        <meta charset="UTF-8">
        <link rel="stylesheet" href="css/style.css">
        <title>Event Details | URinvited</title>
    </head>

    <body>
        <header>
            <a href="index.php">
            <img src="images/logo.png"
             alt="URinvited Home"
             style="width: 200px; height: auto;">
            </a>
            <h1>URinvited | Events</h1>

            <nav aria-label="Main navigation">
                <a href="search.php">Browse events</a> |
                <?php if (is_logged_in()): ?>
                    <a href="profile.php">Profile</a>
                <?php else: ?>
                    <a href="login.php">Log in</a>
                <?php endif; ?>
            </nav>
        </header>

        <hr>

        <main>
            <?php show_flash(); ?>

            <article>
                <header>
                    <h2><?= h($event["event_name"]) ?></h2>

                    <p>
                        Hosted by
                        <?= h($clubs ? implode(", ", $clubs) : "Not specified") ?>
                    </p>
                </header>

                <section>
                    <h3>Event information</h3>

                    <p>
                        🕒
                        <?= h($event["event_date"]) ?>
                        <br>
                        <?= h(substr($event["start_time"], 0, 5)) ?>
                        -
                        <?= h(substr($event["end_time"], 0, 5)) ?>
                    </p>

                    <p>
                        📍
                        <?= h($event["building_name"]) ?>
                        <?= h($event["venue_name"]) ?>
                    </p>

                    <p><strong><?= h($event["access_level"]) ?></strong></p>

                    <p>Category: <?= h($event["category_name"]) ?></p>

                    <p>
                        Going: <?= h($going) ?>
                        / <?= h($event["max_capacity"]) ?>
                    </p>

                    <?php if ($event["rsvp_required"]): ?>

                        <p>RSVP required</p>

                        <?php if (is_logged_in()): ?>

                            <?php if ($already_going): ?>

                                <p>You are registered for this event.</p>

                                <form action="cancel_rsvp.php" method="post">
                                    <input type="hidden" name="event_id"
                                           value="<?= h($event["event_id"]) ?>">
                                    <button type="submit">Cancel RSVP</button>
                                </form>

                            <?php else: ?>

                                <form action="rsvp.php" method="post">
                                    <input type="hidden" name="event_id"
                                           value="<?= h($event["event_id"]) ?>">
                                    <button type="submit">Register</button>
                                </form>

                            <?php endif; ?>

                        <?php else: ?>

                            <form action="rsvp.php" method="post">
                                <input type="hidden" name="event_id"
                                       value="<?= h($event["event_id"]) ?>">

                                <p>
                                    <label for="email">Your email (guest RSVP):</label>
                                    <br>
                                    <input type="email" id="email" name="email" required>
                                </p>

                                <button type="submit">Register</button>
                                <button type="submit" formaction="cancel_rsvp.php">
                                    Cancel RSVP
                                </button>
                            </form>

                        <?php endif; ?>

                    <?php else: ?>

                        <p>RSVP not required</p>

                    <?php endif; ?>

                    <?php if (manages_event($event["event_id"])): ?>
                        <p>
                            <a class="button"
                               href="edit_event.php?event_id=<?= h($event["event_id"]) ?>">
                                Edit this event
                            </a>
                        </p>
                    <?php endif; ?>
                </section>

                <section>
                    <h3>Details</h3>

                    <p><?= nl2br(h($event["description"])) ?></p>
                </section>
            </article>
        </main>

        <hr>

        <footer>
            <small>URinvited © 2026</small>
        </footer>
    </body>
</html>