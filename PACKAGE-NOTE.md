# P64 — Package Note (Fiverr-ready)

**Gig title:** I will build your product analytics pack — DAU/WAU/MAU
and stickiness, activation funnel, feature adoption, cohort
retention and power-user segments from your event data, verified
three ways

**What the client gets:** from their product event export (user_id,
event name, timestamp, feature/properties) and user/signup table:
daily/weekly/monthly active users with stickiness in the client's
timezone, an activation funnel with a stated window and drop-off at
each step, feature adoption and repeat-use rates, cohort retention
by signup week with censored cells handled honestly, L28 power-user
segments, channel-quality cuts where acquisition data exists, and a
data-quality quarantine (duplicates, missing user_id, future and
pre-signup events, late ingestion) — as a live-formula Excel
workbook, a PDF report, tidy CSVs, SQL that recomputes every
headline, and a rerunnable pipeline with a verification suite.

**Honest note (in the repo, stated plainly):** this is a sample
delivery on synthetic data — TaskNest, a fictional SaaS
task-management product, 3,200 users and 104,590 raw events over 90
days (seed 64), planted patterns and defects stated openly. The
skill and method are real, the product is not. The sample proves the
method works: 240 defective rows quarantined, last-day DAU 756 /
MAU 2,837 / stickiness 26.65%, 53.82% activation within 14 days
with the invite step the biggest leak, tasks adopted by 79.71% of
activated users vs integrations 58.05%, W4 cohort retention 59.86%,
and 9.27% power users producing 25.09% of L28 activity events.

## Tiers (Hashir's band)

| Tier | Price | Delivery | Includes |
|---|---|---|---|
| Basic | $20 | 2 days | Active-user report from the client's event export: DAU/WAU/MAU + stickiness in their timezone, activation funnel with drop-off, tidy CSVs, definitions sheet, reconciliation check |
| Standard | $65 | 4 days | Everything in Basic + feature adoption/repeat use, cohort retention by signup week, channel-quality cuts, live-formula Excel workbook, PDF report + charts, SQL recomputation of headlines |
| Premium | $140 | 6 days | Everything in Standard + L28 power-user segmentation, data-quality quarantine rules as code, rerunnable pipeline + verification suite for refresh, and 1 revision round |

**What's NOT included:** instrumentation/SDK implementation in the
client's app; access to production analytics accounts or credential
handling — work runs on exports the client provides; experiment
design or causal claims from observational cuts; revenue/billing
analytics unless billing events are in the export and agreed in the
definitions.

**Delivery time note:** counts from the day the client shares the
event/user extracts and confirms the definitions that decide the
numbers — timezone, what counts as "active", activation event and
funnel window, feature list — not from order placement.

**Proof this service works:** this repo's SAMPLE — raw = clean +
quarantine reconciles exactly, headlines recomputed independently by
dict-loop, SQL and pandas, every daily/cohort/feature/segment/
channel row checked, hand-computed variant inputs (zero
denominators, band boundaries, stickiness) checked, workbook
formulas live, headline numbers in the docs machine-checked against
the computed summary, data-quality rules as code over every raw row.
