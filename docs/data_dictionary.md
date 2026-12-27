# P64 Data Dictionary (SAMPLE)

## data/raw/users_SAMPLE.csv
| Column | Meaning |
|---|---|
| user_id | SAMPLE user label, U00001-style |
| signup_time_utc | Signup timestamp, UTC ISO-8601 (…Z) |
| acquisition_channel | organic / referral / paid_search / social |
| country | SAMPLE country label |

## data/raw/events_SAMPLE.csv
| Column | Meaning |
|---|---|
| event_id | Event label, E0000001-style; duplicates are a planted defect |
| user_id | Owner of the event; blank is a planted defect |
| event_time_utc | When the event happened, UTC ISO-8601 |
| ingested_at_utc | When the pipeline received it, UTC; >48h after event_time = late/out-of-order arrival |
| event_name | signup / profile_completed / workspace_created / first_task_created / teammate_invited / subscribed / app_opened / feature_used |
| feature | Only for feature_used: tasks / calendar / mobile_sync / automations / reports / integrations; blank otherwise |
| platform | web / android / ios |

## Derived (clean events, SQLite `clean_events`)
| Column | Meaning |
|---|---|
| event_date_pk | Asia/Karachi (UTC+05:00) calendar date of event_time_utc; all day metrics use this |
| quarantine_reason | Why a raw row was excluded (see docs/method.md priority order) |

## Outputs
Daily active users (date_pk, dau, wau_7d, mau_30d,
stickiness_dau_mau_pct, signups); activation funnel (stage, users,
pct_of_signups, conversion_from_previous_pct,
drop_off_from_previous); feature adoption (feature,
activated_users, adopters, adoption_pct_of_activated,
repeat_users_3plus_days, repeat_pct_of_adopters,
median_uses_per_adopter, total_uses_all_users); cohort retention
(cohort_week_monday_pk, cohort_users, week_offset, retained_users,
retention_pct, week_complete); power segments (segment, users,
pct_of_eligible, total_active_days, l28_activity_events,
pct_of_l28_activity_events); channel quality; data quality;
quarantine rows with reasons; summary JSON with every headline.
