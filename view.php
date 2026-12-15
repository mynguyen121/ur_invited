<?php

require_once "db.php";

$tables = [
    "attendee", "ur_user", "guest", "club", "building", "event_category",
    "venue", "event", "rsvp", "hosts", "manages", "member_of"
];

$table = $_GET["table"] ?? "";
$columns = [];
$rows = [];
$total = 0;

// table names come only from the whitelist above, never from user text
if (in_array($table, $tables, true)) {
    $stmt = $pdo->prepare(
        "SELECT COLUMN_NAME AS col
         FROM information_schema.COLUMNS
         WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = :t
         ORDER BY ORDINAL_POSITION"
    );
    $stmt->execute(["t" => $table]);

    foreach ($stmt->fetchAll() as $row) {
        // never display password data
        if ($row["col"] !== "password") {
            $columns[] = $row["col"];
        }
    }

    $quoted = array_map(function ($c) {
        return "`" . $c . "`";
    }, $columns);

    $total = (int) $pdo->query("SELECT COUNT(*) FROM `" . $table . "`")->fetchColumn();

    $rows = $pdo->query(
        "SELECT " . implode(", ", $quoted) . " FROM `" . $table . "` LIMIT 200"
    )->fetchAll();
}

?>
<!DOCTYPE html>
<html lang="en">
    <head>
        <meta charset="UTF-8">
        <link rel="stylesheet" href="css/style.css">
        <title>Database Tables | URinvited</title>
    </head>

    <body>
        <header>
            <a href="index.php">
            <img src="images/logo.png"
             alt="URinvited Home"
             style="width: 200px; height: auto;">
            </a>
            <h1>Database Tables</h1>

            <nav aria-label="Main navigation">
                <a href="index.php">Home</a> |
                <a href="search.php">Browse Events</a>
            </nav>
        </header>

        <hr>

        <main>
            <section>
                <h2>View a relation</h2>

                <p>
                    <?php foreach ($tables as $name): ?>
                        <a href="view.php?table=<?= h($name) ?>"><?= h($name) ?></a> &nbsp;
                    <?php endforeach; ?>
                </p>
            </section>

            <?php if ($columns): ?>

            <section>
                <h2><?= h($table) ?></h2>

                <p>
                    Showing <?= count($rows) ?> of <?= h($total) ?> row(s).
                </p>

                <table>
                    <thead>
                        <tr>
                            <?php foreach ($columns as $c): ?>
                                <th scope="col"><?= h($c) ?></th>
                            <?php endforeach; ?>
                        </tr>
                    </thead>

                    <tbody>
                        <?php foreach ($rows as $r): ?>
                        <tr>
                            <?php foreach ($columns as $c): ?>
                                <td><?= h($r[$c]) ?></td>
                            <?php endforeach; ?>
                        </tr>
                        <?php endforeach; ?>
                    </tbody>
                </table>
            </section>

            <?php endif; ?>
        </main>

        <hr>

        <footer>
            <small>URinvited © 2026</small>
        </footer>
    </body>
</html>