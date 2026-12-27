# P64 Data (SAMPLE)

Everything here is SAMPLE data for the fictional TaskNest product.
Never real product or user data.

- `raw/users_SAMPLE.csv` — 3,200 SAMPLE users who signed up
  28 Sep–26 Dec 2026 (Asia/Karachi dates), with signup timestamp
  (UTC), acquisition channel and country. User IDs are U00001-style
  labels, not people.
- `raw/events_SAMPLE.csv` — 104,590 SAMPLE raw events in ingestion
  order (not event order): signup, onboarding steps
  (profile_completed, workspace_created, first_task_created),
  teammate_invited, subscribed, app_opened and feature_used across
  six features. Includes 240 planted defective rows and late /
  out-of-order ingestion; see the ledger and `docs/method.md`.
- `raw/planted_defects_SAMPLE.csv` — SAMPLE-only ground-truth ledger
  of planted defect counts the quarantine is scored against.
- `processed/tasknest_SAMPLE.db` — SQLite database rebuilt by
  `python src/run_all.py` from `sql/00_schema.sql`; rebuildable and
  not shipped.

Generation is deterministic: `src/generate_data.py`, seed 64, with
planted patterns stated in the project README (referral activates
best, paid_search worst; power segment drives activity; tasks/
calendar/mobile_sync adopted most, integrations least; cohort
retention decays after signup week).
