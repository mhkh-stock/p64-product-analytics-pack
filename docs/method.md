# P64 Method (SAMPLE)

## Timezone and "active"
Raw timestamps are UTC. Every calendar-day metric converts to
Asia/Karachi (UTC+05:00, no daylight saving) first — a 20:00 UTC
event is 01:00 next day in Karachi and counts on the Karachi date.
Active on a day = at least one qualifying event that Karachi day:
app_opened, feature_used, profile_completed, workspace_created,
first_task_created, teammate_invited or subscribed. Signup alone
does not make a user active (otherwise every signup day inflates
DAU). DAU = distinct active users that day. WAU = distinct active
users in the trailing 7 days ending that day; MAU = trailing 30
days. Stickiness = DAU ÷ MAU × 100. Because the SAMPLE window is
90 days with no pre-period history, MAU (and therefore stickiness)
is truncated for the first 29 days; headline stickiness uses the
last day and last-28-day average, where the 30-day window is full.

## Activation funnel
Stages: signup → profile_completed → workspace_created →
first_task_created (= activated) → teammate_invited → subscribed.
Only signups through 12 Dec 2026 are eligible, so every eligible
user had a full 14-day window inside the period; a stage counts
only if first reached within 14 days of signup. This avoids the
classic bias where recent signups look worse merely because they
have not had time yet. Median time-to-activate uses the same
eligible, in-window activations.

## Feature adoption and repeat use
Denominator = ever-activated users (first_task_created at any time
in the period). Adopted = at least one feature_used event for that
feature. Repeat = used on 3+ distinct Karachi days (a habit signal,
not just clicking around in one session). Median uses per adopter
and total uses (all users, including non-activated) are reported
alongside. Limit: early signups had more exposure time; no
exposure adjustment is applied.

## Cohort retention
Cohort = Monday-start Karachi week of signup. Retained in week k =
at least one qualifying event in that calendar week (W0 is the
signup week itself, so it includes onboarding activity). Weeks not
fully inside the period are flagged week_complete = False; future
weeks are absent from the table, never shown as 0%. Pooled
retention by week offset sums only cohorts whose that week is
fully observed.

## Power-user segments
L28 = last 28 days (29 Nov–26 Dec 2026). Only users signed up
before 29 Nov are segmented, so all of them had the full 28 days
of exposure. Bands by active days in L28: Dormant 0, Casual 1–3,
Regular 4–7, Engaged 8–14, Power 15–21, Superpower 22–28.
Event-share denominator is all L28 activity events including users
who signed up inside L28, so segment shares sum to under 100% —
the remainder is new-user activity, stated openly.

## Data-quality quarantine
Each raw row gets one disposition, first matching rule wins:
(1) missing user_id, (2) duplicate event_id (first copy kept),
(3) future event_time (after 26 Dec 2026 23:59:59 Karachi),
(4) invalid event name or feature value, (5) event before the
user's signup (or unknown user). Quarantined rows are excluded
from every metric and listed in outputs/quarantine_SAMPLE.csv.
Late/out-of-order ingestion (ingested_at >48h after event_time) is
not quarantined: event_time is authoritative and clean events are
reordered by it. Integrity rules (clean signups = users, unique
clean event_ids, raw = clean + quarantine) must pass or the
pipeline refuses to publish.

## Verification
src/checks.py recomputes everything with plain dict loops from the
raw CSVs (no pipeline imports), executes the SQL files against the
SQLite DB, reconciles every output row, checks hand-computed
variants, workbook live formulas, PDF/charts, docs-vs-summary
numbers and the LICENSE. See README for the check count.
