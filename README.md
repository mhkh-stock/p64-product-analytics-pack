# P64 — Product Analytics Pack: are users activating, sticking, and adopting the features that matter?

**Client (SAMPLE):** TaskNest — fictional SaaS task-management
product · **Data:** 3,200 users, 104,590 raw events, 90 days
(28 Sep–26 Dec 2026), as of 26 Dec 2026 · **Status: SAMPLE delivery
on DEMO data**
**Tools:** Python (pandas) · SQLite SQL · Excel live formulas ·
reportlab · matplotlib
**Deliverable:** DAU/WAU/MAU + stickiness, a 14-day activation funnel
with drop-off, feature adoption + repeat use, cohort retention by
signup week, L28 power-user segments, channel quality, and a
data-quality quarantine — as CSVs + summary JSON +
`outputs/product_workbook_SAMPLE.xlsx` (live-formula dashboard) +
`outputs/product_report_SAMPLE.pdf` + 4 charts + rerunnable pipeline
with an independent verification suite (799 checks)

> ⚠️ **What this is and is not.** TaskNest is a fictional product and
> every number comes from synthetic event-level data (seed 64) with
> openly planted patterns: referral signups activate best and
> paid_search worst, a small power segment drives a large share of
> activity, tasks/calendar/mobile_sync are adopted most while
> integrations/reports lag, and cohort retention decays after the
> signup week. Planted defects (duplicates, missing user_id, future
> timestamps, an invalid feature, pre-signup events, late ingestion)
> are quarantined or reordered openly. This is never claimed as real
> client work and no real user is described.

Every headline is computed three ways — pandas, the SQL in `sql/`
run against the SQLite database, and a plain dict-loop recomputation
in `src/checks.py` — plus hand-computed variant inputs (zero
denominators, power-band boundaries, stickiness arithmetic).

## Business question it answers

> "How many users are actually active, how sticky are they, where
> does activation leak, which features earn repeat use, how fast do
> cohorts decay, and who are our power users?"

## Findings (computed from the SAMPLE data)

- **Scale & data quality:** 3,200 users signed up over 90 days;
  104,590 raw events → **104,350 clean** after quarantining **240**
  defective rows (120 duplicate event_ids, 45 missing user_id, 30
  future timestamps, 20 invalid feature values, 25 pre-signup
  events). Another 2,009 clean events arrived >48h late
  (out-of-order ingestion) and were kept, reordered by event time.
- **Active users & stickiness:** last day (26 Dec 2026) **DAU 756**,
  WAU (trailing 7d) 2,046, **MAU (trailing 30d) 2,837**,
  **stickiness DAU/MAU 26.65%**. Average DAU over the last 28 days
  is 605.89 and average stickiness 26.41%; peak DAU is 756 on
  26 Dec 2026.
- **Activation funnel (14-day window, 2,536 eligible signups):**
  signup 2,536 → profile completed 2,134 (84.15%) → workspace
  created 1,662 (65.54%) → **first task created 1,365 (53.82%
  activation)** → teammate invited 622 (24.53%) → subscribed 187
  (7.37%). Median time to activate is 44.53 hours. The biggest
  single drop is into teammate_invited (−743 users, 45.57%
  conversion from activated) — the invite step, not onboarding
  basics, is where the funnel leaks most.
- **Feature adoption (of 1,676 ever-activated users):** tasks
  **79.71%** adopted (68.49% of adopters repeat on 3+ days, median
  6 uses), calendar 72.49%, mobile_sync 71.96%, automations 65.75%,
  reports 62.47%, integrations **58.05%** (only 40.39% repeat,
  median 2 uses). Core task features earn habit; integrations are
  tried and dropped.
- **Cohort retention (pooled, fully-observed weeks only):** W0
  signup week 87.18%, W1 69.52%, W2 61.99%, **W4 59.86%**, W8
  55.12%. Most decay happens in the first two weeks; the curve then
  flattens — the users who survive W2 mostly stay.
- **Power users (L28 active days, 1,941 users with full exposure):**
  Power (15–21 days) + Superpower (22–28 days) = **180 users,
  9.27% of eligible**, producing **25.09% of all L28 activity
  events**. Dormant (0 days) is 303 users (15.61%); Casual (1–3
  days) is the largest band at 624 (32.15%).
- **Channel quality (14-day activation):** referral **76.40%**
  (450/589) vs organic 54.22%, social 47.58%, paid_search
  **36.05%** (230/638). Paid signups activate at under half the
  referral rate — descriptive, not causal (channel mix is planted).

## Definitions that decide the numbers

Timezone: raw timestamps are UTC; every calendar-day metric uses
**Asia/Karachi (UTC+05:00, no DST)** dates. Active on a day = at
least one qualifying event that day (app_opened, feature_used,
profile_completed, workspace_created, first_task_created,
teammate_invited, subscribed); signup alone does not count.
DAU = distinct active users that day; WAU/MAU = distinct active
users in the trailing 7/30 days ending that day; stickiness =
DAU ÷ MAU. Funnel: only signups through 12 Dec 2026 (full 14-day
window inside the period); a stage counts only if first reached
within 14 days of signup. Activated = first_task_created.
Feature adoption denominator = ever-activated users (1,676);
repeat use = feature used on 3+ distinct Asia/Karachi days.
Cohort week = Monday-start Asia/Karachi week of signup; retained in
week k = at least one qualifying event in that calendar week;
incomplete weeks are flagged and censored cells are absent, never
zero. Power segments: active days in L28 (29 Nov–26 Dec 2026) among
users signed up before 29 Nov, so everyone had full exposure;
event-share denominator is all L28 activity events (including users
who signed up inside L28, so segment shares sum to under 100%).
Quarantine priority: missing user_id → duplicate event_id → future
timestamp → invalid event/feature → pre-signup event; each bad row
is counted once. Full definitions: `docs/method.md`.

## Structure

```
data/raw/       SAMPLE users + events + planted-defect ledger CSVs
data/processed/ SQLite DB (rebuildable, not shipped)
sql/            00 schema, 01 active users, 02 funnel/adoption,
                03 cohorts/segments
src/            product_model, generate_data, metrics, data_quality,
                charts, build_workbook, build_report, checks, run_all
outputs/        summary JSON, CSVs, workbook, PDF report, 4 charts
docs/           data_dictionary.md, method.md
```

## How to rebuild

```bash
python src/run_all.py
```

Generates the SAMPLE data (seed 64), quarantines defects, builds the
SQLite database from `sql/00_schema.sql`, computes active users,
funnel, adoption, cohorts, segments and channel quality, runs
data-quality rules, writes CSVs/JSON/charts/workbook/report, then
runs the verification suite.

## Honesty notes

- SAMPLE synthetic data, fictional product; never real client work.
- Early-period MAU is truncated by the 90-day window (no pre-period
  history), so stickiness before day 30 is overstated; last-28-day
  averages are the honest headline.
- W0 cohort retention includes activation-step events in the signup
  week, so it is not comparable to a pure "returned later" measure.
- Feature adoption over a 90-day window favours early signups, who
  had longer to try features; no exposure adjustment is applied.
- Channel differences are descriptive associations in planted data,
  not causal effects; no experiment, revenue, session-duration,
  identity-resolution (anonymous→known stitching) or churn-event
  data is modelled.
- Planted patterns are stated openly; finding them proves the method
  detects them, not that any real product has them.
