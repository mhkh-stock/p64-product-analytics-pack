"""Compute every P64 headline from clean events (SAMPLE) and build
the SQLite DB from sql/00_schema.sql. Definitions: docs/method.md."""
import json
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

import data_quality
from product_model import (ACTIVITY_EVENTS, END, FEATURES,
                           FUNNEL_ELIGIBLE_THROUGH, FUNNEL_STAGES,
                           FUNNEL_WINDOW_DAYS, L28_START, POWER_BANDS,
                           START, pct, power_band)

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
DB = ROOT / "data" / "processed" / "tasknest_SAMPLE.db"


def load():
    users = pd.read_csv(ROOT / "data/raw/users_SAMPLE.csv", dtype=str)
    raw = pd.read_csv(ROOT / "data/raw/events_SAMPLE.csv", dtype=str,
                      keep_default_na=False)
    users["signup_dt"] = pd.to_datetime(users["signup_time_utc"],
                                        utc=True)
    users["signup_date_pk"] = users["signup_dt"].dt.tz_convert(
        "Asia/Karachi").dt.date
    clean, quarantine = data_quality.classify(users, raw)
    return users, raw, clean, quarantine


def build_db(users, raw, clean, quarantine):
    DB.parent.mkdir(parents=True, exist_ok=True)
    if DB.exists():
        DB.unlink()
    con = sqlite3.connect(DB)
    con.executescript((ROOT / "sql/00_schema.sql").read_text())
    u = users.copy()
    u["signup_date_pk"] = u["signup_date_pk"].astype(str)
    u[["user_id", "signup_time_utc", "signup_date_pk",
       "acquisition_channel", "country"]].to_sql(
        "users", con, if_exists="append", index=False)
    raw.to_sql("raw_events", con, if_exists="append", index=False)
    clean[["event_id", "user_id", "event_time_utc", "ingested_at_utc",
           "event_date_pk", "event_name", "feature", "platform"]].to_sql(
        "clean_events", con, if_exists="append", index=False)
    quarantine[["event_id", "user_id", "event_time_utc", "event_name",
                "feature", "quarantine_reason"]].to_sql(
        "quarantine_events", con, if_exists="append", index=False)
    con.commit()
    con.close()


def build():
    users, raw, clean, quarantine = load()
    OUT.mkdir(parents=True, exist_ok=True)
    build_db(users, raw, clean, quarantine)
    act = clean[clean["event_name"].isin(ACTIVITY_EVENTS)].copy()
    act["date"] = pd.to_datetime(act["event_date_pk"]).dt.date
    user_days = act[["user_id", "date"]].drop_duplicates()
    days = pd.date_range(START, END, freq="D").date
    by_day = {d: set(g["user_id"]) for d, g in user_days.groupby("date")}

    # ---- daily active users ---------------------------------------
    rows = []
    for d in days:
        dau = len(by_day.get(d, set()))
        wau = len(set().union(*[by_day.get(d - pd.Timedelta(days=k),
                                           set())
                                for k in range(7)])) if True else 0
        mau = len(set().union(*[by_day.get(d - pd.Timedelta(days=k),
                                           set())
                                for k in range(30)]))
        rows.append({"date_pk": str(d), "dau": dau, "wau_7d": wau,
                     "mau_30d": mau,
                     "stickiness_dau_mau_pct": pct(dau, mau),
                     "signups": int((users["signup_date_pk"] == d).sum())})
    daily = pd.DataFrame(rows)
    daily.to_csv(OUT / "daily_active_users_SAMPLE.csv", index=False)
    last28 = daily.tail(28)

    # ---- activation funnel (14-day window, eligible signups) ------
    eligible = users[users["signup_date_pk"] <=
                     FUNNEL_ELIGIBLE_THROUGH].copy()
    first = (clean[clean["event_name"].isin(FUNNEL_STAGES)]
             .groupby(["user_id", "event_name"])["event_dt"].min()
             .unstack())
    signup_dt = users.set_index("user_id")["signup_dt"]
    funnel_rows, prev = [], None
    stage_users = {}
    for stage in FUNNEL_STAGES:
        if stage == "signup":
            reached = set(eligible["user_id"])
        else:
            col = first[stage] if stage in first else pd.Series(
                dtype="datetime64[ns, UTC]")
            ok = col.dropna()
            ok = ok[ok <= signup_dt.reindex(ok.index) +
                    pd.Timedelta(days=FUNNEL_WINDOW_DAYS)]
            reached = set(ok.index) & set(eligible["user_id"])
        stage_users[stage] = reached
        funnel_rows.append({
            "stage": stage, "users": len(reached),
            "pct_of_signups": pct(len(reached), len(eligible)),
            "conversion_from_previous_pct":
                100.0 if prev is None else pct(len(reached), prev),
            "drop_off_from_previous":
                0 if prev is None else prev - len(reached)})
        prev = len(reached)
    funnel = pd.DataFrame(funnel_rows)
    funnel.to_csv(OUT / "activation_funnel_SAMPLE.csv", index=False)
    ft = first["first_task_created"].dropna()
    ft = ft[ft.index.isin(eligible["user_id"])]
    act_times = ft - signup_dt.reindex(ft.index)
    act_times = act_times[act_times <= pd.Timedelta(
        days=FUNNEL_WINDOW_DAYS)]
    median_tta_h = round(float(act_times.dt.total_seconds().median()
                               / 3600), 2)

    # ---- feature adoption -----------------------------------------
    activated = set(clean.loc[clean["event_name"] ==
                              "first_task_created", "user_id"])
    feat = clean[clean["event_name"] == "feature_used"]
    feat_rows = []
    for f in FEATURES:
        sub = feat[feat["feature"] == f]
        per_user = sub.groupby("user_id").agg(
            uses=("event_id", "count"),
            active_days=("event_date_pk", "nunique"))
        adopters = per_user.index.intersection(list(activated))
        repeat = int((per_user.loc[adopters, "active_days"] >= 3).sum()) \
            if len(adopters) else 0
        feat_rows.append({
            "feature": f, "activated_users": len(activated),
            "adopters": len(adopters),
            "adoption_pct_of_activated": pct(len(adopters),
                                             len(activated)),
            "repeat_users_3plus_days": repeat,
            "repeat_pct_of_adopters": pct(repeat, len(adopters)),
            "median_uses_per_adopter": round(float(
                per_user.loc[adopters, "uses"].median()), 2)
            if len(adopters) else 0.0,
            "total_uses_all_users": int(len(sub))})
    features = pd.DataFrame(feat_rows).sort_values(
        "adoption_pct_of_activated", ascending=False)
    features.to_csv(OUT / "feature_adoption_SAMPLE.csv", index=False)

    # ---- cohort retention by signup week (Monday) ------------------
    users["cohort_week"] = users["signup_date_pk"].apply(
        lambda d: d - pd.Timedelta(days=d.weekday()))
    cohort_of = dict(zip(users["user_id"], users["cohort_week"]))
    act["cohort_week"] = act["user_id"].map(cohort_of)
    act["week_offset"] = ((pd.to_datetime(act["date"]) -
                           pd.to_datetime(act["cohort_week"]))
                          .dt.days // 7)
    cohort_rows = []
    for cw, grp in users.groupby("cohort_week"):
        max_k = int((END - cw).days // 7)
        for k in range(max_k + 1):
            retained = act[(act["cohort_week"] == cw) &
                           (act["week_offset"] == k)]["user_id"].nunique()
            cohort_rows.append({
                "cohort_week_monday_pk": str(cw),
                "cohort_users": len(grp), "week_offset": k,
                "retained_users": int(retained),
                "retention_pct": pct(int(retained), len(grp)),
                "week_complete": bool(
                    cw + pd.Timedelta(days=7 * k + 6) <= END)})
    cohorts = pd.DataFrame(cohort_rows)
    cohorts.to_csv(OUT / "cohort_retention_SAMPLE.csv", index=False)
    # Pooled retention: cohorts with that week fully observed.
    pooled = {}
    for k in range(0, 9):
        sub = cohorts[(cohorts["week_offset"] == k) &
                      (cohorts["week_complete"])]
        pooled[k] = pct(int(sub["retained_users"].sum()),
                        int(sub["cohort_users"].sum())) \
            if len(sub) else None

    # ---- power-user segments (L28) ---------------------------------
    l28_eligible = users[users["signup_date_pk"] < L28_START]
    l28_days = (user_days[(user_days["date"] >= L28_START) &
                          (user_days["date"] <= END)]
                .groupby("user_id")["date"].nunique())
    seg_rows = []
    l28_events = act[(act["date"] >= L28_START) & (act["date"] <= END)]
    band_of = {u: power_band(int(l28_days.get(u, 0)))
               for u in l28_eligible["user_id"]}
    for name, lo, hi in POWER_BANDS:
        members = [u for u, b in band_of.items() if b == name]
        ev = int(l28_events["user_id"].isin(members).sum())
        seg_rows.append({
            "segment": name, "users": len(members),
            "pct_of_eligible": pct(len(members), len(l28_eligible)),
            "total_active_days": int(sum(int(l28_days.get(u, 0))
                                         for u in members)),
            "l28_activity_events": ev,
            "pct_of_l28_activity_events": pct(ev, len(l28_events))})
    segments = pd.DataFrame(seg_rows)
    segments.to_csv(OUT / "power_segments_SAMPLE.csv", index=False)

    # ---- channel quality -------------------------------------------
    subscribed = set(clean.loc[clean["event_name"] == "subscribed",
                               "user_id"])
    chan_rows = []
    for ch, grp in users.groupby("acquisition_channel"):
        ids = set(grp["user_id"])
        elig = grp[grp["signup_date_pk"] <= FUNNEL_ELIGIBLE_THROUGH]
        chan_rows.append({
            "acquisition_channel": ch, "signups": len(grp),
            "activated_ever": len(ids & activated),
            "activation_pct_ever": pct(len(ids & activated), len(grp)),
            "subscribed_ever": len(ids & subscribed),
            "subscribe_pct_ever": pct(len(ids & subscribed), len(grp)),
            "funnel_eligible_signups": len(elig),
            "activated_within_14d": len(
                set(elig["user_id"]) &
                stage_users["first_task_created"]),
            "activation_14d_pct": pct(
                len(set(elig["user_id"]) &
                    stage_users["first_task_created"]), len(elig))})
    channels = pd.DataFrame(chan_rows).sort_values(
        "activation_14d_pct", ascending=False)
    channels.to_csv(OUT / "channel_quality_SAMPLE.csv", index=False)

    summary = {
        "product": "TaskNest SAMPLE (fictional)",
        "period_start_pk": str(START), "period_end_pk": str(END),
        "period_days": len(days), "timezone": "Asia/Karachi (UTC+05:00)",
        "users": int(len(users)), "raw_events": int(len(raw)),
        "clean_events": int(len(clean)),
        "quarantined_events": int(len(quarantine)),
        "late_ingestion_gt_48h_clean": int(
            (clean["ingestion_lag_hours"] > 48).sum()),
        "activated_users_ever": int(len(activated)),
        "subscribed_users_ever": int(len(subscribed)),
        "dau_last_day": int(daily.iloc[-1]["dau"]),
        "wau_7d_last_day": int(daily.iloc[-1]["wau_7d"]),
        "mau_30d_last_day": int(daily.iloc[-1]["mau_30d"]),
        "stickiness_last_day_pct": float(
            daily.iloc[-1]["stickiness_dau_mau_pct"]),
        "avg_dau_last_28d": round(float(last28["dau"].mean()), 2),
        "avg_stickiness_last_28d_pct": round(float(
            last28["stickiness_dau_mau_pct"].mean()), 2),
        "peak_dau": int(daily["dau"].max()),
        "peak_dau_date_pk": str(daily.loc[daily["dau"].idxmax(),
                                          "date_pk"]),
        "funnel_eligible_signups": int(len(eligible)),
        "funnel": {r["stage"]: int(r["users"]) for r in funnel_rows},
        "activation_14d_pct": funnel_rows[3]["pct_of_signups"],
        "subscribe_14d_pct_of_signups": funnel_rows[5]["pct_of_signups"],
        "biggest_funnel_drop_stage": str(
            funnel.iloc[1:].loc[funnel.iloc[1:]
                                ["drop_off_from_previous"].idxmax(),
                                "stage"]),
        "median_hours_to_activate": median_tta_h,
        "top_feature": str(features.iloc[0]["feature"]),
        "top_feature_adoption_pct": float(
            features.iloc[0]["adoption_pct_of_activated"]),
        "lowest_feature": str(features.iloc[-1]["feature"]),
        "lowest_feature_adoption_pct": float(
            features.iloc[-1]["adoption_pct_of_activated"]),
        "pooled_retention_pct_by_week": {str(k): v for k, v in
                                         pooled.items()},
        "l28_eligible_users": int(len(l28_eligible)),
        "power_plus_superpower_users": int(
            segments.iloc[4]["users"] + segments.iloc[5]["users"]),
        "power_plus_superpower_pct_of_eligible": pct(
            int(segments.iloc[4]["users"] + segments.iloc[5]["users"]),
            len(l28_eligible)),
        "power_plus_superpower_pct_of_l28_events": round(float(
            segments.iloc[4]["pct_of_l28_activity_events"] +
            segments.iloc[5]["pct_of_l28_activity_events"]), 2),
        "best_channel_activation_14d": str(
            channels.iloc[0]["acquisition_channel"]),
        "best_channel_activation_14d_pct": float(
            channels.iloc[0]["activation_14d_pct"]),
        "worst_channel_activation_14d": str(
            channels.iloc[-1]["acquisition_channel"]),
        "worst_channel_activation_14d_pct": float(
            channels.iloc[-1]["activation_14d_pct"]),
        "verification_checks": 0,
    }
    (OUT / "product_summary_SAMPLE.json").write_text(
        json.dumps(summary, indent=2) + "\n")
    return summary


if __name__ == "__main__":
    print(json.dumps(build(), indent=2))
