<?php

require_once "db.php";
require_login();

$stmt = $pdo->prepare(
    "SELECT u.first_name, u.last_name, u.class_year, u.pronouns, u.ur_id, a.email
     FROM ur_user u
     JOIN attendee a ON a.attendee_id = u.attendee_id
     WHERE u.attendee_id = :id"
);
$stmt->execute(["id" => current_user_id()]);
$user = $stmt->fetch();

// session points at a user that no longer exists
if (!$user) {
    $_SESSION = [];
    header("Location: login.php");
    exit;
}

// getting the user's 
$stmt = $pdo->prepare(
    "SELECT c.club_id, c.club_name,
            (m.club_id IS NOT NULL) AS is_eboard
     FROM member_of mo
     JOIN club c ON c.club_id = mo.club_id
     LEFT JOIN manages m
        ON m.club_id = mo.club_id
        AND m.user_id = mo.user_id
     WHERE mo.user_id = :id
     ORDER BY c.club_name"
);

$stmt->execute(["id" => current_user_id()]);
$my_clubs = $stmt->fetchAll();

// get the clubs that user has NOT joined (so they can add them)
$stmt = $pdo->prepare(
    "SELECT club_id, club_name
     FROM club
     WHERE club_id NOT IN (
         SELECT club_id
         FROM member_of
         WHERE user_id = :id
     )
     ORDER BY club_name"
);

$stmt->execute(["id" => current_user_id()]);
$available_clubs = $stmt->fetchAll();

// get managed club names for club management
$stmt = $pdo->prepare(
    "SELECT c.club_name
     FROM manages m
     JOIN club c ON c.club_id = m.club_id
     WHERE m.user_id = :id
     ORDER BY c.club_name"
);

$stmt->execute(["id" => current_user_id()]);
$clubs = $stmt->fetchAll(PDO::FETCH_COLUMN);

?>
<!DOCTYPE html>
<html lang="en">
    <head>
        <meta charset="UTF-8">
        <link rel="stylesheet" href="css/style.css">
        <title>My Profile | URinvited</title>
    </head>

    <body>
        <header>
            <a href="index.php">
            <img src="images/logo.png"
             alt="URinvited Home"
             style="width: 200px; height: auto;">
            </a>
            <h1>My Profile</h1>

            <nav aria-label="Main navigation">
                <a href="search.php">Browse Events</a>
            </nav>
        </header>

        <hr>

        <main>
            <?php show_flash(); ?>

            <section>
                <h2>
                    <?= h($user["first_name"]) ?>
                    <?= h($user["last_name"]) ?>
                </h2>

                <h3>Personal Information</h3>

                <dl>
                    <dt>First Name:</dt>
                    <dd><?= h($user["first_name"]) ?></dd>

                    <dt>Last Name:</dt>
                    <dd><?= h($user["last_name"]) ?></dd>

                    <dt>Email:</dt>
                    <dd><?= h($user["email"]) ?></dd>

                    <dt>Class Year:</dt>
                    <dd><?= h($user["class_year"] ?: "Not provided") ?></dd>

                    <dt>Pronouns:</dt>
                    <dd><?= h($user["pronouns"] ?: "Not provided") ?></dd>

                    <dt>University ID:</dt>
                    <dd><?= h($user["ur_id"]) ?></dd>
                </dl>
            </section>

            <hr>

            <section>
                <h2>My Clubs</h2>

                <table>
                    <thead>
                        <tr>
                            <th>Club Name</th>
                            <th>E-board</th>
                            <th>Actions</th>
                        </tr>
                    </thead>

                    <tbody>
                        <?php foreach ($my_clubs as $club): ?>

                            <tr>
                                <td><?= h($club["club_name"]) ?></td>

                                <td>
                                    <form action="save_clubs.php" method="post">

                                        <input type="hidden" name="csrf_token"
                                            value="<?= h($_SESSION["clubs_csrf"]) ?>">

                                        <input type="hidden" name="club_id"
                                            value="<?= h($club["club_id"]) ?>">

                                        <input type="hidden" name="action"
                                            value="update">

                                        <input type="checkbox" name="is_eboard"
                                            value="1"
                                            <?= $club["is_eboard"] ? "checked" : "" ?>>

                                        <button type="submit">Save</button>

                                    </form>
                                </td>

                                <td>
                                    <form action="save_clubs.php" method="post">

                                        <input type="hidden" name="csrf_token"
                                            value="<?= h($_SESSION["clubs_csrf"]) ?>">

                                        <input type="hidden" name="club_id"
                                            value="<?= h($club["club_id"]) ?>">

                                        <input type="hidden" name="action"
                                            value="remove">

                                        <button type="submit">Remove</button>

                                    </form>
                                </td>
                            </tr>

                        <?php endforeach; ?>

                        <?php if (empty($my_clubs)): ?>
                            <tr>
                                <td colspan="3">
                                    You haven't joined any clubs yet.
                                </td>
                            </tr>
                        <?php endif; ?>
                    </tbody>
                </table>

                <br>

                <details>
                    <summary> Add Club</summary>

                    <form action="save_clubs.php" method="post">

                        <input type="hidden" name="csrf_token"
                            value="<?= h($_SESSION["clubs_csrf"]) ?>">

                        <input type="hidden" name="action" value="add">

                        <label for="club_id">Select a club:</label>

                        <select name="club_id" id="club_id" required>

                            <option value="">Choose a club</option>

                            <?php foreach ($available_clubs as $club): ?>

                                <option value="<?= h($club["club_id"]) ?>">
                                    <?= h($club["club_name"]) ?>
                                </option>

                            <?php endforeach; ?>

                        </select>

                        <button type="submit">Submit</button>

                    </form>
                </details>

            </section>

            <hr>

            <section>
                <h2>My Events</h2>

                <p>View and manage your event registrations.</p>

                <form action="my-events.php" method="get">
                    <button type="submit">View My RSVPs</button>
                </form>
            </section>

            <?php if (!empty($clubs)): ?>

            <section>
                <h2>Club Management</h2>

                <p>
                    You manage: <?= h(implode(", ", $clubs)) ?>
                </p>

                <p>
                    Create events and manage your club's RSVPs.
                </p>

                <form action="dashboard.php" method="get">
                    <button type="submit">Dashboard</button>
                </form>
            </section>

            <?php endif; ?>

            <hr>

            <form action="logout.php" method="post">
                <button type="submit">Log-Out</button>
            </form>
        </main>

        <hr>

        <footer>
            <small>URinvited © 2026</small>
        </footer>
    </body>
</html>