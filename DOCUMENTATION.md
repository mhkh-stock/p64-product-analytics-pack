# P64 Documentation (SAMPLE)

## What this pack is
A product-analytics analysis for a fictional SaaS task-management
product (TaskNest): 3,200 users, 104,590 raw events, 90 days
(28 Sep–26 Dec 2026), synthetic data (seed 64). It demonstrates the
method a client would receive on their own event export.

## Pipeline
`python src/run_all.py` runs, in order: generate_data (seeded SAMPLE
CSVs + planted-defect ledger) → metrics (quarantine, SQLite DB from
sql/00_schema.sql, active users, funnel, adoption, cohorts,
segments, channel quality, summary JSON + CSVs) → data_quality
(quarantine + integrity rules as code) → charts (4 PNG) →
build_workbook (live-formula xlsx) → build_report (PDF) → checks
(independent verification; count recorded in the summary,
workbook/report rebuilt, checks re-run).

## Key outputs
- outputs/product_summary_SAMPLE.json — headline numbers
- outputs/daily_active_users_SAMPLE.csv,
  activation_funnel_SAMPLE.csv, feature_adoption_SAMPLE.csv,
  cohort_retention_SAMPLE.csv, power_segments_SAMPLE.csv,
  channel_quality_SAMPLE.csv, data_quality_SAMPLE.csv,
  quarantine_SAMPLE.csv
- outputs/product_workbook_SAMPLE.xlsx — ReadMe, Dashboard (live
  formulas), Daily_Active, Funnel (live conversion formulas),
  Features, Cohorts, Segments, Channels, Data_Quality
- outputs/product_report_SAMPLE.pdf + 4 chart PNGs (active users,
  activation funnel, feature adoption, cohort retention heatmap)

## Definitions
See docs/method.md (active/DAU/WAU/MAU/stickiness, funnel window,
adoption/repeat, cohort weeks, L28 segments, quarantine priority,
timezone) and docs/data_dictionary.md (every raw column). Package
tiers: PACKAGE-NOTE.md. Data provenance: data/README.md.

## Honesty
SAMPLE synthetic data, fictional product, planted patterns and
defects stated in README.md. Never real client work. Channel cuts
are descriptive, not causal.
