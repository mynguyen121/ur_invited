<?php

$venues = $pdo->query(
    "SELECT v.building_id, v.venue_name, b.building_name
     FROM venue v
     JOIN building b ON b.building_id = v.building_id
     ORDER BY b.building_name, v.venue_name"
)->fetchAll();

$cats = $pdo->query(
    "SELECT category_id, category_name
     FROM event_category
     ORDER BY category_name"
)->fetchAll();

$stmt = $pdo->prepare(
    "SELECT c.club_id, c.club_name
     FROM manages m
     JOIN club c ON c.club_id = m.club_id
     WHERE m.user_id = :id
     ORDER BY c.club_name"
);
$stmt->execute(["id" => current_user_id()]);
$my_clubs = $stmt->fetchAll();

$current_venue = $ev["building_id"] . "|" . $ev["venue_name"];

?>
<p>
    <label for="event_name">Title:</label>
    <input type="text" id="event_name" name="event_name" maxlength="200"
           value="<?= h($ev["event_name"]) ?>" required>
</p>

<p>
    <label for="description">Description:</label>
    <br>
    <textarea id="description" name="description" rows="5" cols="50"
              required><?= h($ev["description"]) ?></textarea>
</p>

<p>
    <label for="event_date">Date:</label>
    <input type="date" id="event_date" name="event_date"
           value="<?= h($ev["event_date"]) ?>" required>
</p>

<p>
    <label for="start_time">Start time:</label>
    <input type="time" id="start_time" name="start_time"
           value="<?= h(substr($ev["start_time"], 0, 5)) ?>" required>

    <label for="end_time">End time:</label>
    <input type="time" id="end_time" name="end_time"
           value="<?= h(substr($ev["end_time"], 0, 5)) ?>" required>
</p>

<p>
    <label for="venue">Building and venue:</label>
    <select id="venue" name="venue" required>
        <option value="">Select a venue</option>
        <?php foreach ($venues as $v): ?>
            <?php $key = $v["building_id"] . "|" . $v["venue_name"]; ?>
            <option value="<?= h($key) ?>"
                <?= $key === $current_venue ? "selected" : "" ?>>
                <?= h($v["building_name"] . " - " . $v["venue_name"]) ?>
            </option>
        <?php endforeach; ?>
    </select>
</p>

<p>
    <label for="category_id">Category:</label>
    <select id="category_id" name="category_id" required>
        <option value="">Select a category</option>
        <?php foreach ($cats as $c): ?>
            <option value="<?= h($c["category_id"]) ?>"
                <?= (string) $ev["category_id"] === (string) $c["category_id"] ? "selected" : "" ?>>
                <?= h($c["category_name"]) ?>
            </option>
        <?php endforeach; ?>
    </select>
</p>

<fieldset>
    <legend>Event access</legend>

    <input type="radio" id="level_public" name="access_level"
           value="Public" <?= $ev["access_level"] === "Public" ? "checked" : "" ?> required>
    <label for="level_public">Public (anyone, including guests)</label>
    <br>

    <input type="radio" id="level_students" name="access_level"
           value="Students" <?= $ev["access_level"] === "Students" ? "checked" : "" ?>>
    <label for="level_students">Students (logged-in UR users)</label>
    <br>

    <input type="radio" id="level_members" name="access_level"
           value="Members" <?= $ev["access_level"] === "Members" ? "checked" : "" ?>>
    <label for="level_members">Members (members of the hosting club)</label>
</fieldset>

<fieldset>
    <legend>RSVP required?</legend>

    <input type="radio" id="rsvp_yes" name="rsvp_required" value="1"
           <?= (int) $ev["rsvp_required"] === 1 ? "checked" : "" ?> required>
    <label for="rsvp_yes">Yes</label>

    <input type="radio" id="rsvp_no" name="rsvp_required" value="0"
           <?= (int) $ev["rsvp_required"] === 0 ? "checked" : "" ?>>
    <label for="rsvp_no">No</label>
</fieldset>

<p>
    <label for="max_capacity">Maximum capacity:</label>
    <input type="number" id="max_capacity" name="max_capacity" min="1"
           value="<?= h($ev["max_capacity"]) ?>" required>
</p>

<?php if (!$isEdit): ?>
<p>
    <label for="club_id">Hosting club:</label>
    <select id="club_id" name="club_id" required>
        <?php foreach ($my_clubs as $c): ?>
            <option value="<?= h($c["club_id"]) ?>"><?= h($c["club_name"]) ?></option>
        <?php endforeach; ?>
    </select>
</p>
<?php endif; ?>