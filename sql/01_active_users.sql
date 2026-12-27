-- Active users. Active = >=1 qualifying event that PK day
-- (app_opened/feature_used/activation steps/invite/subscribe,
-- signup alone does not count). WAU/MAU are trailing 7/30-day
-- distinct users ending on the row date, stickiness = DAU/MAU.
WITH RECURSIVE dates(d) AS (
  SELECT '2026-09-28'
  UNION ALL SELECT date(d, '+1 day') FROM dates WHERE d < '2026-12-26'
),
activity AS (
  SELECT DISTINCT user_id, event_date_pk AS d FROM clean_events
  WHERE event_name <> 'signup'
)
SELECT
  dates.d AS date_pk,
  (SELECT COUNT(*) FROM activity a WHERE a.d = dates.d) AS dau,
  (SELECT COUNT(DISTINCT user_id) FROM activity a
    WHERE a.d BETWEEN date(dates.d, '-6 days') AND dates.d) AS wau_7d,
  (SELECT COUNT(DISTINCT user_id) FROM activity a
    WHERE a.d BETWEEN date(dates.d, '-29 days') AND dates.d) AS mau_30d,
  ROUND(100.0 * (SELECT COUNT(*) FROM activity a WHERE a.d = dates.d) /
    NULLIF((SELECT COUNT(DISTINCT user_id) FROM activity a
      WHERE a.d BETWEEN date(dates.d, '-29 days') AND dates.d), 0), 2)
    AS stickiness_dau_mau_pct
FROM dates ORDER BY dates.d;
