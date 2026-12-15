<?php

require_once "db.php";

// search filters
$search = trim($_GET["search"] ?? "");
$category = $_GET["category_id"] ?? "";
$start_date = $_GET["start_date"] ?? "";
$end_date = $_GET["end_date"] ?? "";
$access_level = $_GET["access_level"] ?? "";
$club = $_GET["club_id"] ?? "";
$upcoming = isset($_GET["upcoming"]);

// dropdown choices
$categories = $pdo->query(
    "SELECT category_id, category_name
     FROM event_category
     ORDER BY category_name"
)->fetchAll();

$clubs = $pdo->query(
    "SELECT club_id, club_name
     FROM club
     ORDER BY club_name"
)->fetchAll();

// guests can only see Public events, so only offer what they can see
$levels = is_logged_in() ? ["Public", "Students", "Members"] : ["Public"];

// event query: only events this visitor is allowed to see
$params = [];

$sql = "
    SELECT
        e.*,
        b.building_name,
        ec.category_name
    FROM event e
    LEFT JOIN building b
        ON e.building_id = b.building_id
    LEFT JOIN event_category ec
        ON e.category_id = ec.category_id
    WHERE " . visibility_sql($params);

if ($upcoming) {
    $sql .= " AND e.event_date >= CURDATE()";
}

if ($search !== "") {
    $sql .= " AND e.event_name LIKE :search_name";
    $params["search_name"] = "%$search%";
}

if ($category !== "") {
    $sql .= " AND e.category_id = :category_id";
    $params["category_id"] = $category;
}

if ($club !== "") {
    $sql .= " AND EXISTS (
        SELECT 1
        FROM hosts h
        WHERE h.event_id = e.event_id
        AND h.club_id = :club_id
    )";
    $params["club_id"] = $club;
}

if ($start_date !== "") {
    $sql .= " AND e.event_date >= :start_date";
    $params["start_date"] = $start_date;
}

if ($end_date !== "") {
    $sql .= " AND e.event_date <= :end_date";
    $params["end_date"] = $end_date;
}

if (in_array($access_level, $levels, true)) {
    $sql .= " AND e.access_level = :access_level";
    $params["access_level"] = $access_level;
}

$sql .= " ORDER BY e.event_date, e.start_time LIMIT 100";

$stmt = $pdo->prepare($sql);
$stmt->execute($params);

$events = $stmt->fetchAll();

?>
<!DOCTYPE html>
<html lang="en">
    <head>
        <meta charset="UTF-8">
        <link rel="stylesheet" href="css/style.css">
        <title>Event Search | URinvited</title>
    </head>
<body>
    <header>
        <a href="index.php">
        <img src="images/logo.png"
             alt="URinvited Home"
             style="width: 200px; height: auto;">
            </a>
        <h1>Events</h1>
        <nav>
            <?php if (is_logged_in()): ?>
                <a href="profile.php">Profile</a> |
                <a href="my-events.php">My Events</a>
            <?php else: ?>
                <a href="login.php">Log-in</a> |
                <a href="signup.php">Sign up</a>
            <?php endif; ?>
        </nav>
    </header>

    <hr>

    <main>
        <?php show_flash(); ?>

        <section>
            <form action="search.php" method="get">

                <label for="search">Search:</label>
                <input type="search" id="search" name="search"
                       placeholder="Search events"
                       value="<?= h($search) ?>">

                <label for="category_id">Category:</label>
                <select id="category_id" name="category_id">
                    <option value="">All categories</option>
                    <?php foreach ($categories as $cat): ?>
                        <option value="<?= h($cat["category_id"]) ?>"
                            <?= $category == $cat["category_id"] ? "selected" : "" ?>>
                            <?= h($cat["category_name"]) ?>
                        </option>
                    <?php endforeach; ?>
                </select>

                <label for="club_id">Club:</label>
                <select id="club_id" name="club_id">
                    <option value="">All clubs</option>
                    <?php foreach ($clubs as $clu): ?>
                        <option value="<?= h($clu["club_id"]) ?>"
                            <?= $club == $clu["club_id"] ? "selected" : "" ?>>
                            <?= h($clu["club_name"]) ?>
                        </option>
                    <?php endforeach; ?>
                </select>

                <label for="start_date">From:</label>
                <input type="date" id="start_date" name="start_date"
                       value="<?= h($start_date) ?>">

                <label for="end_date">To:</label>
                <input type="date" id="end_date" name="end_date"
                       value="<?= h($end_date) ?>">

                <label for="access_level">Access:</label>
                <select id="access_level" name="access_level">
                    <option value="">All events</option>
                    <?php foreach ($levels as $level): ?>
                        <option value="<?= h($level) ?>"
                            <?= $access_level === $level ? "selected" : "" ?>>
                            <?= h($level) ?>
                        </option>
                    <?php endforeach; ?>
                </select>

                <label>
                    <input type="checkbox" name="upcoming" value="1"
                        <?= $upcoming ? "checked" : "" ?>>
                    Upcoming only
                </label>

                <button type="submit">Search</button>

                <a href="search.php">Clear filters</a>

            </form>
        </section>

        <hr>

        <section>
            <p>
                <?= count($events) ?> event(s) shown
                <?= count($events) === 100 ? "(first 100, narrow your search to see others)" : "" ?>
            </p>

            <?php if (empty($events)): ?>

                <p>No events found.</p>

            <?php else: ?>

                <div class="event-grid">

                    <?php foreach ($events as $event): ?>

                        <article>

                            <h3><?= h($event["event_name"]) ?></h3>

                            <p>
                                <strong>Date:</strong>
                                <?= h($event["event_date"]) ?>
                            </p>

                            <p>
                                <strong>Time:</strong>
                                <?= h(substr($event["start_time"], 0, 5)) ?>
                                -
                                <?= h(substr($event["end_time"], 0, 5)) ?>
                            </p>

                            <p>
                                <strong>Location:</strong>
                                <?= h($event["building_name"]) ?>
                                <?= h($event["venue_name"]) ?>
                            </p>

                            <p>
                                <strong>Category:</strong>
                                <?= h($event["category_name"]) ?>
                            </p>

                            <p>
                                <strong>Access:</strong>
                                <?= h($event["access_level"]) ?>
                            </p>

                            <a class="button"
                               href="event.php?event_id=<?= h($event["event_id"]) ?>">
                                View Event
                            </a>

                        </article>

                    <?php endforeach; ?>

                </div>

            <?php endif; ?>
        </section>
    </main>

    <hr>

    <footer>
        <small>URinvited © 2026</small>
    </footer>
</body>
</html>