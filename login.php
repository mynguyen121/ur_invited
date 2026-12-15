<?php

require_once "db.php";

// already logged in -> go straight to the profile page
if (is_logged_in()) {
    header("Location: profile.php");
    exit;
}

$error = "";

if ($_SERVER["REQUEST_METHOD"] === "POST") {
    $email = trim($_POST["email"] ?? "");
    $password = $_POST["password"] ?? "";

    // look the user up by email (prepared statement)
    $stmt = $pdo->prepare(
        "SELECT a.attendee_id, u.password
         FROM attendee a
         JOIN ur_user u ON u.attendee_id = a.attendee_id
         WHERE a.email = :email"
    );
    $stmt->execute(["email" => $email]);
    $user = $stmt->fetch();

    $ok = false;

    if ($user) {
        $stored = $user["password"];

        if (strpos($stored, '$2y$') === 0) {
            // passwords created by the sign-up page are hashed
            $ok = password_verify($password, $stored);
        } else {
            // the sample data from Task C has plain-text passwords
            $ok = hash_equals($stored, $password);
        }
    }

    if ($ok) {
        session_regenerate_id(true);
        $_SESSION["attendee_id"] = (int) $user["attendee_id"];
        header("Location: profile.php");
        exit;
    }

    $error = "Incorrect email or password.";
}

?>
<!DOCTYPE html>
<html lang="en">
    <head>
        <meta charset="UTF-8">
        <link rel="stylesheet" href="css/style.css">
        <title>Log In | URinvited</title>
    </head>

    <body>
        <header>
            <a href="index.php">
            <img src="images/logo.png"
             alt="URinvited Home"
             style="width: 200px; height: auto;">
            </a>

            <nav aria-label="Main navigation">
                <a href="index.php">Home</a> |
                <a href="search.php">Browse Events</a>
            </nav>
        </header>

        <hr>

        <main>
            <section class="auth-container">
                <h2>Log In</h2>

                <p>Log in to your University of Rochester account.</p>

                <?php show_flash(); ?>

                <?php if ($error !== ""): ?>
                    <p class="flash-error"><?= h($error) ?></p>
                <?php endif; ?>

                <form action="login.php" method="post">

                    <p>
                        <label for="email">Email:</label>
                        <br>
                        <input type="email"
                               id="email"
                               name="email"
                               value="<?= h($_POST["email"] ?? "") ?>"
                               autocomplete="username"
                               required>
                    </p>

                    <p>
                        <label for="password">Password:</label>
                        <br>
                        <input type="password"
                               id="password"
                               name="password"
                               autocomplete="current-password"
                               required>
                    </p>

                    <button type="submit">Log In</button>

                </form>

                <hr>

                <p>
                    Don't have an account?
                    <a href="signup.php">Sign Up</a>
                </p>

                <p>
                    <a href="search.php">Continue as Guest</a>
                </p>
            </section>
        </main>

        <hr>

        <footer>
            <small>URinvited © 2026</small>
        </footer>
    </body>
</html>