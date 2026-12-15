<?php

require_once "db.php";

if (is_logged_in()) {
    header("Location: profile.php");
    exit;
}

$errors = [];

$first_name = trim($_POST["first_name"] ?? "");
$last_name = trim($_POST["last_name"] ?? "");
$email = trim($_POST["email"] ?? "");
$ur_id = trim($_POST["ur_id"] ?? "");
$class_year = trim($_POST["class_year"] ?? "");
$pronouns = trim($_POST["pronouns"] ?? "");

if ($_SERVER["REQUEST_METHOD"] === "POST") {
    $password = $_POST["password"] ?? "";
    $confirm = $_POST["confirm_password"] ?? "";

    if ($first_name === "" || $last_name === "") {
        $errors[] = "First and last name are required.";
    }

    if (!filter_var($email, FILTER_VALIDATE_EMAIL)) {
        $errors[] = "Please enter a valid email address.";
    }

    if (!preg_match("/^[0-9]{8}$/", $ur_id)) {
        $errors[] = "University ID must be exactly 8 digits.";
    }

    if ($class_year !== "" && !preg_match("/^[0-9]{4}$/", $class_year)) {
        $errors[] = "Class year must be 4 digits.";
    }

    if (strlen($password) < 8) {
        $errors[] = "Password must be at least 8 characters.";
    }

    if ($password !== $confirm) {
        $errors[] = "Passwords do not match.";
    }

    if (!$errors) {
        // email and university ID must be unused
        $stmt = $pdo->prepare("SELECT 1 FROM attendee WHERE email = :email");
        $stmt->execute(["email" => $email]);

        if ($stmt->fetch()) {
            $errors[] = "An account or RSVP already uses that email.";
        }

        $stmt = $pdo->prepare("SELECT 1 FROM ur_user WHERE ur_id = :ur_id");
        $stmt->execute(["ur_id" => $ur_id]);

        if ($stmt->fetch()) {
            $errors[] = "That University ID is already registered.";
        }
    }

    if (!$errors) {
        try {
            $pdo->beginTransaction();

            $new_id = (int) $pdo->query(
                "SELECT COALESCE(MAX(attendee_id), 0) + 1 FROM attendee"
            )->fetchColumn();

            // 1) the superclass row
            $stmt = $pdo->prepare(
                "INSERT INTO attendee (attendee_id, email) VALUES (:id, :email)"
            );
            $stmt->execute(["id" => $new_id, "email" => $email]);

            // 2) the UR_USER subclass row
            $stmt = $pdo->prepare(
                "INSERT INTO ur_user
                    (attendee_id, ur_id, first_name, last_name, password, class_year, pronouns)
                 VALUES
                    (:id, :ur_id, :first, :last, :password, :class_year, :pronouns)"
            );
            $stmt->execute([
                "id" => $new_id,
                "ur_id" => $ur_id,
                "first" => $first_name,
                "last" => $last_name,
                "password" => password_hash($password, PASSWORD_DEFAULT),
                "class_year" => $class_year !== "" ? $class_year : null,
                "pronouns" => $pronouns !== "" ? $pronouns : null
            ]);

            $pdo->commit();

            session_regenerate_id(true);
            $_SESSION["attendee_id"] = $new_id;
            flash("ok", "Account created. Welcome to URinvited!");
            header("Location: profile.php");
            exit;
        } catch (PDOException $e) {
            if ($pdo->inTransaction()) {
                $pdo->rollBack();
            }
            error_log($e->getMessage());
            $errors[] = "Could not create your account. Please try again.";
        }
    }
}

?>
<!DOCTYPE html>
<html lang="en">
    <head>
        <meta charset="UTF-8">
        <link rel="stylesheet" href="css/style.css">
        <title>Sign Up | URinvited</title>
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
                <h2>Sign Up</h2>

                <p>Create your University of Rochester account.</p>

                <?php foreach ($errors as $error): ?>
                    <p class="flash-error"><?= h($error) ?></p>
                <?php endforeach; ?>

                <form action="signup.php" method="post">

                    <p>
                        <label for="first_name">First Name:</label>
                        <br>
                        <input type="text" id="first_name" name="first_name"
                               maxlength="40" value="<?= h($first_name) ?>" required>
                    </p>

                    <p>
                        <label for="last_name">Last Name:</label>
                        <br>
                        <input type="text" id="last_name" name="last_name"
                               maxlength="40" value="<?= h($last_name) ?>" required>
                    </p>

                    <p>
                        <label for="email">University Email:</label>
                        <br>
                        <input type="email" id="email" name="email"
                               maxlength="100" value="<?= h($email) ?>" required>
                    </p>

                    <p>
                        <label for="ur_id">University ID:</label>
                        <br>
                        <input type="text" id="ur_id" name="ur_id"
                               minlength="8" maxlength="8"
                               value="<?= h($ur_id) ?>" required>
                    </p>

                    <p>
                        <label for="class_year">Class Year:</label>
                        <br>
                        <input type="text" id="class_year" name="class_year"
                               pattern="[0-9]{4}" maxlength="4"
                               value="<?= h($class_year) ?>">
                    </p>

                    <p>
                        <label for="pronouns">Pronouns:</label>
                        <br>
                        <input type="text" id="pronouns" name="pronouns"
                               maxlength="20" value="<?= h($pronouns) ?>">
                    </p>

                    <p>
                        <label for="password">Password:</label>
                        <br>
                        <input type="password" id="password" name="password"
                               minlength="8" autocomplete="new-password" required>
                    </p>

                    <p>
                        <label for="confirm_password">Confirm Password:</label>
                        <br>
                        <input type="password" id="confirm_password"
                               name="confirm_password" minlength="8"
                               autocomplete="new-password" required>
                    </p>

                    <button type="submit">Sign Up</button>
                    <button type="reset">Clear Form</button>

                </form>

                <hr>

                <p>
                    Already have an account?
                    <a href="login.php">Log In</a>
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