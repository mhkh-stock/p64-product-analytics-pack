"""Data-quality quarantine for P64 (SAMPLE).

Every raw event gets exactly one disposition. Priority order matters
(a row is counted once, under the first rule it breaks):
missing_user_id -> duplicate_event_id -> future_event_time ->
invalid_event_or_feature -> event_before_signup -> clean.
Late/out-of-order ingestion (ingested >48h after event) is NOT
quarantined: event_time is authoritative, rows are reordered by it.
"""
from pathlib import Path

import pandas as pd

from product_model import AS_OF_END_PK, FEATURES, VALID_EVENTS

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
QUARANTINE_REASONS = ["missing_user_id", "duplicate_event_id",
                      "future_event_time", "invalid_event_or_feature",
                      "event_before_signup"]


def classify(users, raw):
    """Return (clean, quarantine) DataFrames with PK dates added."""
    ev = raw.copy()
    ev["user_id"] = ev["user_id"].fillna("")
    ev["feature"] = ev["feature"].fillna("")
    ev["event_dt"] = pd.to_datetime(ev["event_time_utc"], utc=True,
                                    errors="coerce")
    ev["ingested_dt"] = pd.to_datetime(ev["ingested_at_utc"], utc=True,
                                       errors="coerce")
    signup = dict(zip(users["user_id"],
                      pd.to_datetime(users["signup_time_utc"], utc=True)))
    as_of_utc = pd.Timestamp(AS_OF_END_PK).tz_convert("UTC")
    reason = pd.Series("", index=ev.index)
    reason[ev["user_id"].eq("")] = "missing_user_id"
    dup = ev.duplicated("event_id", keep="first") & reason.eq("")
    reason[dup] = "duplicate_event_id"
    reason[reason.eq("") & (ev["event_dt"].isna() |
                            (ev["event_dt"] > as_of_utc))] = \
        "future_event_time"
    invalid = (~ev["event_name"].isin(VALID_EVENTS)) | \
        ((ev["event_name"] == "feature_used") &
         (~ev["feature"].isin(FEATURES))) | \
        ((ev["event_name"] != "feature_used") & ev["feature"].ne(""))
    reason[reason.eq("") & invalid] = "invalid_event_or_feature"
    before = ev.apply(
        lambda r: r["user_id"] in signup and
        pd.notna(r["event_dt"]) and r["event_dt"] < signup[r["user_id"]],
        axis=1)
    reason[reason.eq("") & before] = "event_before_signup"
    unknown = reason.eq("") & ~ev["user_id"].isin(signup)
    reason[unknown] = "event_before_signup"  # unknown user: cannot trust
    ev["quarantine_reason"] = reason
    ev["event_date_pk"] = ev["event_dt"].dt.tz_convert(
        "Asia/Karachi").dt.date.astype(str)
    ev["ingestion_lag_hours"] = (
        ev["ingested_dt"] - ev["event_dt"]).dt.total_seconds() / 3600
    clean = ev[reason.eq("")].sort_values(
        ["event_dt", "event_id"]).reset_index(drop=True)
    quarantine = ev[reason.ne("")].sort_values(
        ["quarantine_reason", "event_id"]).reset_index(drop=True)
    return clean, quarantine


def run(users=None, raw=None, clean=None, quarantine=None):
    if clean is None:
        users = pd.read_csv(ROOT / "data/raw/users_SAMPLE.csv",
                            dtype=str)
        raw = pd.read_csv(ROOT / "data/raw/events_SAMPLE.csv",
                          dtype=str, keep_default_na=False)
        clean, quarantine = classify(users, raw)
    planted = pd.read_csv(ROOT / "data/raw/planted_defects_SAMPLE.csv")
    planted_map = dict(zip(planted["defect"], planted["planted_rows"]))
    # invalid_feature planted rows surface as invalid_event_or_feature.
    planted_map["invalid_event_or_feature"] = planted_map.pop(
        "invalid_feature", 0)
    rows = []
    for reason_name in QUARANTINE_REASONS:
        failed = int((quarantine["quarantine_reason"] ==
                      reason_name).sum())
        rows.append({
            "check": f"quarantine:{reason_name}", "severity": "quarantine",
            "rows_checked": len(clean) + len(quarantine),
            "rows_failed": failed,
            "expected_planted": int(planted_map.get(reason_name, 0)),
            "status": "PASS" if failed == planted_map.get(
                reason_name, 0) else "FAIL",
            "action": "row quarantined, excluded from every metric"})
    late = int((clean["ingestion_lag_hours"] > 48).sum())
    rows.append({
        "check": "late_or_out_of_order_ingestion_gt_48h",
        "severity": "info", "rows_checked": len(clean),
        "rows_failed": late, "expected_planted": "",
        "status": "INFO",
        "action": "kept; reordered by event_time_utc"})
    integrity = [
        ("clean_signup_events_equal_users",
         int((clean["event_name"] == "signup").sum()) == len(users)),
        ("clean_event_ids_unique", clean["event_id"].is_unique),
        ("clean_user_ids_all_present", clean["user_id"].ne("").all()),
        ("clean_no_future_events",
         bool((clean["event_dt"] <=
               pd.Timestamp(AS_OF_END_PK).tz_convert("UTC")).all())),
        ("raw_equals_clean_plus_quarantine",
         len(clean) + len(quarantine) ==
         len(pd.read_csv(ROOT / "data/raw/events_SAMPLE.csv",
                         usecols=["event_id"]))),
    ]
    for name, ok in integrity:
        rows.append({"check": name, "severity": "integrity",
                     "rows_checked": len(clean),
                     "rows_failed": 0 if ok else 1,
                     "expected_planted": 0,
                     "status": "PASS" if ok else "FAIL",
                     "action": "pipeline must not publish if FAIL"})
    report = pd.DataFrame(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    report.to_csv(OUT / "data_quality_SAMPLE.csv", index=False)
    quarantine[["event_id", "user_id", "event_time_utc",
                "ingested_at_utc", "event_name", "feature", "platform",
                "quarantine_reason"]].to_csv(
        OUT / "quarantine_SAMPLE.csv", index=False)
    return report
