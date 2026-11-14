-- SQLite queries used by the Django views.

-- 1-2. Lists
SELECT id, title, content, tags, is_pinned, updated_at
FROM notes ORDER BY is_pinned DESC, updated_at DESC;

SELECT id, title, description, due_date, due_time, priority, is_completed
FROM reminders ORDER BY is_completed, due_date, due_time IS NULL, due_time;

-- 3-4. WHERE filtering
SELECT id, title, content FROM notes
WHERE category_id = ? ORDER BY updated_at DESC;

SELECT id, title, description, due_date, due_time, priority
FROM reminders WHERE due_date = ? ORDER BY due_time IS NULL, due_time;

-- 5-6. JOIN
SELECT r.id, r.title, r.due_date, r.priority, n.title AS note_title
FROM reminders AS r LEFT JOIN notes AS n ON n.id = r.note_id
ORDER BY r.due_date, r.due_time IS NULL, r.due_time;

SELECT n.id, n.title, c.name AS category_name
FROM notes AS n JOIN categories AS c ON c.id = n.category_id
ORDER BY n.updated_at DESC;

-- 7-8. COUNT aggregation
SELECT COUNT(*) AS total_notes FROM notes;

SELECT COUNT(*) AS completed_reminders
FROM reminders WHERE is_completed = 1;

-- 9-10. GROUP BY
SELECT category_id, COUNT(*) AS notes_count
FROM notes GROUP BY category_id ORDER BY notes_count DESC;

SELECT priority, COUNT(*) AS reminders_count
FROM reminders GROUP BY priority ORDER BY reminders_count DESC;

-- 11. Optional HAVING
SELECT category_id, COUNT(*) AS notes_count
FROM notes GROUP BY category_id HAVING COUNT(*) > ?;
