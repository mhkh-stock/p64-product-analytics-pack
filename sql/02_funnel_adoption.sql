-- Activation funnel: signups through 2026-12-12 (full 14-day
-- window), each stage counted only if reached within 14 days of
-- signup, in stage order (generator guarantees order, MIN time used).
WITH eligible AS (
  SELECT user_id, signup_time_utc FROM users
  WHERE signup_date_pk <= '2026-12-12'
),
stage AS (
  SELECT e.user_id, c.event_name,
         MIN(c.event_time_utc) AS first_at
  FROM eligible e JOIN clean_events c ON c.user_id = e.user_id
  WHERE c.event_name IN ('signup','profile_completed',
    'workspace_created','first_task_created','teammate_invited',
    'subscribed')
    AND c.event_time_utc <= strftime('%Y-%m-%dT%H:%M:%SZ',
          e.signup_time_utc, '+14 days')
  GROUP BY e.user_id, c.event_name
)
SELECT event_name AS stage, COUNT(DISTINCT user_id) AS users
FROM stage GROUP BY event_name;

-- Feature adoption among activated users (ever first_task_created).
WITH activated AS (
  SELECT DISTINCT user_id FROM clean_events
  WHERE event_name = 'first_task_created'
),
feat AS (
  SELECT feature, user_id, COUNT(*) AS uses,
         COUNT(DISTINCT event_date_pk) AS active_days
  FROM clean_events WHERE event_name = 'feature_used'
  GROUP BY feature, user_id
)
SELECT f.feature,
  (SELECT COUNT(*) FROM activated) AS activated_users,
  COUNT(DISTINCT CASE WHEN f.user_id IN (SELECT user_id FROM activated)
        THEN f.user_id END) AS adopters,
  SUM(CASE WHEN f.active_days >= 3 AND
        f.user_id IN (SELECT user_id FROM activated)
        THEN 1 ELSE 0 END) AS repeat_users_3plus_days,
  SUM(f.uses) AS total_uses_all_users
FROM feat f GROUP BY f.feature ORDER BY adopters DESC;
