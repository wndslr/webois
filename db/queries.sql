SELECT
    c.name,
    COUNT(e.id) FILTER (WHERE e.status = 'published') AS published
FROM clubs c
LEFT JOIN events e ON e.club_id = c.id
GROUP BY c.id, c.name
ORDER BY published DESC, c.name;

SELECT
    u.full_name,
    string_agg(c.name, ', ' ORDER BY c.name) AS clubs
FROM club_organizers co
JOIN users u ON u.id = co.user_id
JOIN clubs c ON c.id = co.club_id
GROUP BY u.id, u.full_name
ORDER BY u.full_name;

SELECT
    u.full_name,
    COUNT(*) AS count
FROM registrations r
JOIN users u ON u.id = r.user_id
WHERE r.status = 'active'
GROUP BY u.id, u.full_name
HAVING COUNT(*) >= 2
ORDER BY count DESC, u.full_name;

SELECT
    r.name,
    ROUND(
        COALESCE(
            SUM(EXTRACT(EPOCH FROM (e.ends_at - e.starts_at)) / 3600.0) FILTER (
                WHERE e.status IN ('pending', 'published')
                  AND e.starts_at >= timestamptz '2026-11-01 00:00+07'
                  AND e.starts_at <  timestamptz '2026-12-01 00:00+07'
            ),
        0),
    2) AS hours
FROM rooms r
LEFT JOIN events e ON e.room_id = r.id
GROUP BY r.id, r.name
ORDER BY hours DESC, r.name;

SELECT
    e.title,
    e.starts_at
FROM events e
JOIN event_tags et ON et.event_id = e.id
JOIN tags t ON t.id = et.tag_id
WHERE t.name = 'IT'
ORDER BY e.starts_at;
