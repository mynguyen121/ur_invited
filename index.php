<?php

require_once "db.php";

?>
<!DOCTYPE html>
<html lang="en">
    <head>
        <meta charset="UTF-8">
        <link rel="stylesheet" href="css/style.css">
        <title>Welcome | URinvited</title>
    </head>
    <body>
        <header>
            <img src="images/logo.png"
             alt="URinvited Home"
             style="width: 200px; height: auto;">

            <h1>✩.･*:｡───── ⋆♡⋆ ─────.•*:｡✩</h1>
            <p></p>

            <h1>💌 URinvited 💌</h1>

            <p></p>
            <h1>✩.･*:｡───── ⋆♡⋆ ─────.•*:｡✩</h1>
        </header>

        <hr>

        <main class="auth-container">
            <h2>Welcome to URinvited!</h2>

            <?php show_flash(); ?>

            <?php if (is_logged_in()): ?>

                <p>You are logged in.</p>

                <fieldset>
                    <legend>Your account</legend>

                    <p>
                        <strong><a href="profile.php">My profile</a></strong>
                    </p>

                    <p>
                        <strong><a href="search.php">Browse events</a></strong>
                    </p>

                    <form action="logout.php" method="post">
                        <button type="submit">Log out</button>
                    </form>
                </fieldset>

            <?php else: ?>

                <p>Please choose how you would like to continue.</p>

                <fieldset>
                    <legend>Account access</legend>

                    <nav aria-label="Account access">
                        <p>
                            <strong><a href="login.php">Log-in</a></strong>
                            <br>
                            <small>Already have an account?</small>
                        </p>

                        <p>
                            <strong><a href="signup.php">Sign-up</a></strong>
                            <br>
                            <small>New to URinvited? Join us!</small>
                        </p>

                        <hr>

                        <p>
                            <a href="search.php">Continue as guest</a>
                            <br>
                            <small>Explore public events without an account.</small>
                        </p>
                    </nav>
                </fieldset>

            <?php endif; ?>

            <hr>

            <p><a href="view.php">Browse the database tables</a></p>
        </main>

        <footer>
            <p>URinvited © 2026</p>
        </footer>
    </body>
</html>