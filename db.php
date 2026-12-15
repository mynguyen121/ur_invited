<?php

require_once __DIR__ . "/config.php";

ini_set("display_errors", "0");
session_start();

try {
    $pdo = new PDO(
        "mysql:host=" . DB_HOST . ";dbname=" . DB_NAME . ";charset=utf8mb4",
        DB_USER,
        DB_PASS,
        [
            PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
            PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
            PDO::ATTR_EMULATE_PREPARES => false
        ]
    );
} catch (PDOException $e) {
    error_log($e->getMessage());
    exit("Database connection failed. Please try again later.");
}

// Any uncaught error shows a friendly message instead of raw database text
set_exception_handler(function ($e) {
    error_log($e->getMessage());
    echo "<p>Something went wrong. Please try again.</p>";
});

// escape text before printing it in HTML
function h($value) {
    return htmlspecialchars((string) $value, ENT_QUOTES, "UTF-8");
}

// one-time success/error messages shown after a redirect
function flash($type, $message) {
    $_SESSION["flash"] = [$type, $message];
}

function show_flash() {
    if (!empty($_SESSION["flash"])) {
        list($type, $message) = $_SESSION["flash"];
        unset($_SESSION["flash"]);
        echo "<p class=\"flash-" . h($type) . "\">" . h($message) . "</p>";
    }
}

// a logged-in user has attendee_id in the session; no session means guest
function is_logged_in() {
    return isset($_SESSION["attendee_id"]);
}

function current_user_id() {
    return is_logged_in() ? (int) $_SESSION["attendee_id"] : null;
}

// E-board is derived from MANAGES (Task A: is_eboard is a derived attribute)
function is_eboard() {
    global $pdo;
    static $cached = null;

    if ($cached === null) {
        $cached = false;

        if (is_logged_in()) {
            $stmt = $pdo->prepare(
                "SELECT 1 FROM manages WHERE user_id = ? LIMIT 1"
            );
            $stmt->execute([current_user_id()]);
            $cached = (bool) $stmt->fetch();
        }
    }

    return $cached;
}

// redirect to login if the page needs an account
function require_login() {
    if (!is_logged_in()) {
        flash("error", "Please log in first.");
        header("Location: login.php");
        exit;
    }
}

// redirect away if the page is for e-board members only
function require_eboard() {
    require_login();

    if (!is_eboard()) {
        flash("error", "That page is for club E-board members.");
        header("Location: profile.php");
        exit;
    }
}
// ---------- access rules ----------

// WHERE fragment (alias e = event): guests see Public events only;
// logged-in users also see Students events and Members events of their clubs
function visibility_sql(&$params) {
    $uid = current_user_id();
    $params["v_pub"] = "Public";

    if ($uid === null) {
        return "e.access_level = :v_pub";
    }

    $params["v_stu"] = "Students";
    $params["v_mem"] = "Members";
    $params["v_uid1"] = $uid;
    $params["v_uid2"] = $uid;

    return "(e.access_level = :v_pub
        OR e.access_level = :v_stu
        OR (e.access_level = :v_mem AND EXISTS (
            SELECT 1 FROM hosts hx
            WHERE hx.event_id = e.event_id
            AND (hx.club_id IN (SELECT club_id FROM member_of WHERE user_id = :v_uid1)
              OR hx.club_id IN (SELECT club_id FROM manages WHERE user_id = :v_uid2))
        )))";
}

// can the current visitor see this event?
function can_view_event($event_id) {
    global $pdo;

    $params = ["event_id" => $event_id];
    $visible = visibility_sql($params);

    $stmt = $pdo->prepare(
        "SELECT 1 FROM event e WHERE e.event_id = :event_id AND " . $visible
    );
    $stmt->execute($params);

    return (bool) $stmt->fetch();
}

// does the current E-board member manage a club that hosts this event?
function manages_event($event_id) {
    global $pdo;

    $uid = current_user_id();

    if ($uid === null) {
        return false;
    }

    $stmt = $pdo->prepare(
        "SELECT 1
         FROM hosts h
         JOIN manages m ON m.club_id = h.club_id
         WHERE h.event_id = :event_id AND m.user_id = :uid
         LIMIT 1"
    );
    $stmt->execute(["event_id" => $event_id, "uid" => $uid]);

    return (bool) $stmt->fetch();
}

// find a guest by email, or create one (call inside a transaction when creating)
function guest_attendee_id($email, $create) {
    global $pdo;

    if (!filter_var($email, FILTER_VALIDATE_EMAIL)) {
        throw new RuntimeException("Please enter a valid email address.");
    }

    $stmt = $pdo->prepare("SELECT attendee_id FROM attendee WHERE email = :email");
    $stmt->execute(["email" => $email]);
    $row = $stmt->fetch();

    if ($row) {
        $id = (int) $row["attendee_id"];

        $stmt = $pdo->prepare("SELECT 1 FROM guest WHERE attendee_id = :id");
        $stmt->execute(["id" => $id]);

        if (!$stmt->fetch()) {
            throw new RuntimeException(
                "That email belongs to a registered account. Please log in instead."
            );
        }

        return $id;
    }

    if (!$create) {
        throw new RuntimeException("No RSVP found for that email.");
    }

    $id = (int) $pdo->query(
        "SELECT COALESCE(MAX(attendee_id), 0) + 1 FROM attendee"
    )->fetchColumn();

    $stmt = $pdo->prepare("INSERT INTO attendee (attendee_id, email) VALUES (:id, :email)");
    $stmt->execute(["id" => $id, "email" => $email]);

    $stmt = $pdo->prepare("INSERT INTO guest (attendee_id) VALUES (:id)");
    $stmt->execute(["id" => $id]);

    return $id;
}