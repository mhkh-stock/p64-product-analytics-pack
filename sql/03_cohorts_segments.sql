-- Cohort retention: signup week (Monday, PK) x weeks since signup.
-- Retained in week k = >=1 qualifying activity event in that
-- calendar week. Future (censored) cells are absent, never zero.
WITH RECURSIVE offsets(k) AS (
  SELECT 0 UNION ALL SELECT k + 1 FROM offsets WHERE k < 12
),
cohort AS (
  SELECT user_id,
    date(signup_date_pk,
         printf('-%d days',
                (CAST(strftime('%w', signup_date_pk) AS INTEGER) + 6) % 7))
      AS cohort_week
  FROM users
),
activity AS (
  SELECT DISTINCT user_id, event_date_pk AS d FROM clean_events
  WHERE event_name <> 'signup'
)
SELECT c.cohort_week, o.k AS week_offset,
  COUNT(DISTINCT c.user_id) AS cohort_users,
  COUNT(DISTINCT a.user_id) AS retained_users
FROM cohort c CROSS JOIN offsets o
LEFT JOIN activity a ON a.user_id = c.user_id
  AND a.d BETWEEN date(c.cohort_week, printf('+%d days', o.k * 7))
              AND date(c.cohort_week, printf('+%d days', o.k * 7 + 6))
  AND a.d <= '2026-12-26'
WHERE date(c.cohort_week, printf('+%d days', o.k * 7)) <= '2026-12-26'
GROUP BY c.cohort_week, o.k
ORDER BY c.cohort_week, o.k;

-- Power-user segments: L28 (2026-11-29..2026-12-26) active days,
-- users signed up on/before 2026-11-28 (full L28 exposure).
WITH eligible AS (
  SELECT user_id FROM users WHERE signup_date_pk <= '2026-11-28'
),
days AS (
  SELECT e.user_id, COUNT(DISTINCT c.event_date_pk) AS active_days
  FROM eligible e LEFT JOIN clean_events c
    ON c.user_id = e.user_id AND c.event_name <> 'signup'
    AND c.event_date_pk BETWEEN '2026-11-29' AND '2026-12-26'
  GROUP BY e.user_id
)
SELECT CASE
    WHEN active_days = 0 THEN 'Dormant (0 days)'
    WHEN active_days <= 3 THEN 'Casual (1-3 days)'
    WHEN active_days <= 7 THEN 'Regular (4-7 days)'
    WHEN active_days <= 14 THEN 'Engaged (8-14 days)'
    WHEN active_days <= 21 THEN 'Power (15-21 days)'
    ELSE 'Superpower (22-28 days)' END AS segment,
  COUNT(*) AS users, SUM(active_days) AS total_active_days
FROM days GROUP BY segment;
