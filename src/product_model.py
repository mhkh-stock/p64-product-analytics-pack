"""Shared constants/definitions for P64 Product Analytics Pack (SAMPLE).

TaskNest is a fictional SaaS task-management product. All timestamps in
raw files are UTC; every calendar-day metric uses Asia/Karachi
(UTC+05:00, no DST) dates derived from the UTC timestamp.
"""
from datetime import date, datetime, time, timedelta, timezone

SEED = 64
PRODUCT = "TaskNest"
START = date(2026, 9, 28)          # first SAMPLE day (Asia/Karachi)
END = date(2026, 12, 26)           # as-of day, inclusive (90 days)
PK = timezone(timedelta(hours=5), "Asia/Karachi")
AS_OF_END_PK = datetime.combine(END, time(23, 59, 59), PK)
FUNNEL_WINDOW_DAYS = 14
# Last signup date with a full 14-day funnel window inside the period.
FUNNEL_ELIGIBLE_THROUGH = END - timedelta(days=FUNNEL_WINDOW_DAYS)
L28_START = END - timedelta(days=27)   # 2026-11-29
FEATURES = ["tasks", "calendar", "mobile_sync", "automations",
            "reports", "integrations"]
FUNNEL_STAGES = ["signup", "profile_completed", "workspace_created",
                 "first_task_created", "teammate_invited", "subscribed"]
ACTIVITY_EVENTS = {"app_opened", "feature_used", "profile_completed",
                   "workspace_created", "first_task_created",
                   "teammate_invited", "subscribed"}
VALID_EVENTS = ACTIVITY_EVENTS | {"signup"}
# L28 active-day bands for power-user segmentation (inclusive bounds).
POWER_BANDS = [("Dormant (0 days)", 0, 0), ("Casual (1-3 days)", 1, 3),
               ("Regular (4-7 days)", 4, 7), ("Engaged (8-14 days)", 8, 14),
               ("Power (15-21 days)", 15, 21),
               ("Superpower (22-28 days)", 22, 28)]


def power_band(active_days):
    for name, lo, hi in POWER_BANDS:
        if lo <= active_days <= hi:
            return name
    raise ValueError(active_days)


def pct(numer, denom):
    return round(100.0 * numer / denom, 2) if denom else 0.0
