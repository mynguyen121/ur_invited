<?php

require_once "db.php";
require_login();

if ($_SERVER["REQUEST_METHOD"] !== "POST") {
    exit("Invalid request.");
}

$user_id = current_user_id();
$club_id = filter_input(INPUT_POST, "club_id", FILTER_VALIDATE_INT);
$action = $_POST["action"] ?? "";

if (!$club_id || $club_id < 1 ||
    !in_array($action, ["add", "remove", "update"], true)) {
    exit("Invalid request.");
}

try {
    $pdo->beginTransaction();

    // insert: adding a club to the list of clubs the user is apart of
    if ($action === "add") {

        $stmt = $pdo->prepare(
            "INSERT IGNORE INTO member_of (user_id, club_id)
             VALUES (?, ?)"
        );

        $stmt->execute([$user_id, $club_id]);
    }

    // delete a club from the list of clubs tthe user is aapartt of
    elseif ($action === "remove") {

        // first we make sure to remove the user from the eboard role of the club (in case they are ebaord)
        $stmt = $pdo->prepare(
            "DELETE FROM manages
             WHERE user_id = ? AND club_id = ?"
        );

        $stmt->execute([$user_id, $club_id]);

        // then we remove so the user is no longer a member of the club
        $stmt = $pdo->prepare(
            "DELETE FROM member_of
             WHERE user_id = ? AND club_id = ?"
        );

        $stmt->execute([$user_id, $club_id]);
    }

    // upddate: updating whether or not the user is an eboard member or not
    elseif ($action === "update") {

        if (isset($_POST["is_eboard"])) {

            $stmt = $pdo->prepare(
                "INSERT IGNORE INTO manages (user_id, club_id)
                 SELECT user_id, club_id
                 FROM member_of
                 WHERE user_id = ? AND club_id = ?"
            );

            $stmt->execute([$user_id, $club_id]);

        } else {

            $stmt = $pdo->prepare(
                "DELETE FROM manages
                 WHERE user_id = ? AND club_id = ?"
            );

            $stmt->execute([$user_id, $club_id]);
        }
    }

    // checking if the user mamanges any clubs
    $stmt = $pdo->prepare(
        "SELECT COUNT(*)
         FROM manages
         WHERE user_id = ?"
    );

    $stmt->execute([$user_id]);

    $is_eboard = $stmt->fetchColumn() > 0 ? 1 : 0;

    // updating the user's general eboard status (if they're eboard for at least one club)
    $stmt = $pdo->prepare(
        "UPDATE ur_user
         SET is_eboard = ?
         WHERE attendee_id = ?"
    );

    $stmt->execute([$is_eboard, $user_id]);

    $pdo->commit();

    $_SESSION["is_eboard"] = $is_eboard;

    header("Location: profile.php");
    exit;

} catch (PDOException $e) {

    if ($pdo->inTransaction()) {
        $pdo->rollBack();
    }

    error_log($e->getMessage());
    exit("Unable to update club information.");
}