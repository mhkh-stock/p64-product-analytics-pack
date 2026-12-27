"""Generate deterministic SAMPLE data for TaskNest (seed 64).

Planted patterns, stated openly: referral signups activate/subscribe
best and paid worst; a small power segment drives a large share of
activity; tasks/calendar/mobile_sync are the most-adopted features
while integrations/reports lag; retention decays by signup cohort.
Planted defects (ledger in data/raw/planted_defects_SAMPLE.csv):
duplicate event_ids, missing user_id, future timestamps, an invalid
feature value, events before signup, plus late/out-of-order ingestion
(ingested_at well after event_time) which is reordered, not dropped.
"""
from datetime import datetime, time, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from product_model import (END, FEATURES, PK, SEED, START)

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
N_USERS = 3200
CHANNELS = ["organic", "referral", "paid_search", "social"]
CHANNEL_P = [0.38, 0.22, 0.25, 0.15]
# Per-channel multipliers on activation-step and subscribe chances.
CHANNEL_QUALITY = {"organic": 1.0, "referral": 1.12,
                   "paid_search": 0.88, "social": 0.94}
COUNTRIES = ["Pakistan", "India", "UAE", "United States", "United Kingdom"]
COUNTRY_P = [0.42, 0.24, 0.12, 0.13, 0.09]
FEATURE_P = [0.34, 0.18, 0.18, 0.12, 0.10, 0.08]  # FEATURES order
SEGMENTS = [("dormant", 0.25, 0.02), ("casual", 0.45, 0.12),
            ("regular", 0.22, 0.35), ("power", 0.08, 0.75)]


def _utc(dt_pk):
    return dt_pk.astimezone(timezone.utc)


def generate():
    rng = np.random.default_rng(SEED)
    days = (END - START).days + 1
    # Growing signup volume across the 90 days.
    weights = np.linspace(0.65, 1.45, days)
    weights /= weights.sum()
    signup_day = rng.choice(days, size=N_USERS, p=weights)
    channels = rng.choice(CHANNELS, size=N_USERS, p=CHANNEL_P)
    countries = rng.choice(COUNTRIES, size=N_USERS, p=COUNTRY_P)
    seg_idx = rng.choice(len(SEGMENTS), size=N_USERS,
                         p=[s[1] for s in SEGMENTS])

    users, events = [], []

    def add(uid, when_pk, event, feature=""):
        if when_pk.date() > END:
            return None
        lag_h = float(rng.exponential(1.5))
        if rng.random() < 0.02:            # late / out-of-order arrival
            lag_h += float(rng.uniform(49, 120))
        ingested = when_pk + timedelta(hours=lag_h)
        events.append({
            "event_id": "", "user_id": uid,
            "event_time_utc": _utc(when_pk).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "ingested_at_utc": _utc(ingested).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "event_name": event, "feature": feature,
            "platform": rng.choice(["web", "android", "ios"],
                                   p=[0.55, 0.30, 0.15]),
        })
        return when_pk

    for i in range(N_USERS):
        uid = f"U{i + 1:05d}"
        sday = START + timedelta(days=int(signup_day[i]))
        signup = datetime.combine(
            sday, time(int(rng.integers(0, 24)), int(rng.integers(0, 60)),
                       int(rng.integers(0, 60))), PK)
        channel = str(channels[i])
        q = CHANNEL_QUALITY[channel]
        users.append({"user_id": uid,
                      "signup_time_utc": _utc(signup).strftime(
                          "%Y-%m-%dT%H:%M:%SZ"),
                      "acquisition_channel": channel,
                      "country": str(countries[i])})
        add(uid, signup, "signup")
        # Activation steps, each conditional on the previous one.
        t, activated = signup, False
        for event, base, max_gap_h in [
                ("profile_completed", 0.84, 30),
                ("workspace_created", 0.79, 48),
                ("first_task_created", 0.81, 72)]:
            if rng.random() >= min(0.97, base * q):
                break
            t = t + timedelta(hours=float(rng.exponential(max_gap_h / 3)))
            if add(uid, t, event) is None:
                break
            activated = event == "first_task_created"
        invited = False
        if activated and rng.random() < min(0.9, 0.46 * q):
            t2 = t + timedelta(hours=float(rng.exponential(36)))
            invited = add(uid, t2, "teammate_invited") is not None
        sub_p = (0.20 if invited else 0.13) * q if activated else 0.008
        if rng.random() < min(0.6, sub_p):
            t3 = (t if activated else signup) + timedelta(
                hours=float(rng.exponential(120)))
            add(uid, t3, "subscribed")
        # Daily activity from signup day to END.
        p_active = SEGMENTS[int(seg_idx[i])][2]
        if activated:
            p_active = min(0.92, p_active * 1.4)
        for offset in range((END - sday).days + 1):
            day = sday + timedelta(days=offset)
            # Mild novelty decay for non-power users.
            p = p_active if SEGMENTS[int(seg_idx[i])][0] == "power" \
                else p_active * (0.75 + 0.25 * np.exp(-offset / 30))
            if rng.random() >= p:
                continue
            base = datetime.combine(
                day, time(int(rng.integers(6, 23)),
                          int(rng.integers(0, 60))), PK)
            if base < signup:
                base = signup + timedelta(minutes=5)
            add(uid, base, "app_opened")
            for _ in range(int(rng.integers(1, 5))):
                feat = str(rng.choice(FEATURES, p=FEATURE_P))
                add(uid, base + timedelta(
                    minutes=int(rng.integers(1, 180))),
                    "feature_used", feat)

    ev = pd.DataFrame(events)
    ev = ev.sort_values("event_time_utc").reset_index(drop=True)
    ev["event_id"] = [f"E{i + 1:07d}" for i in range(len(ev))]
    clean_n = len(ev)

    # ---- planted defects -------------------------------------------
    defects = []
    dup = ev.sample(120, random_state=SEED).copy()
    defects.append(("duplicate_event_id", len(dup)))
    nxt = clean_n
    planted = [dup]
    specs = [("missing_user_id", 45), ("future_event_time", 30),
             ("invalid_feature", 20), ("event_before_signup", 25)]
    signup_map = {u["user_id"]: u["signup_time_utc"] for u in users}
    for kind, n in specs:
        rows = ev.sample(n, random_state=SEED + n).copy()
        rows["event_id"] = [f"E{nxt + j + 1:07d}" for j in range(n)]
        nxt += n
        if kind == "missing_user_id":
            rows["user_id"] = ""
        elif kind == "future_event_time":
            rows["event_time_utc"] = "2027-01-15T10:00:00Z"
            rows["event_name"], rows["feature"] = "app_opened", ""
        elif kind == "invalid_feature":
            rows["event_name"], rows["feature"] = "feature_used", "ai_magic"
        elif kind == "event_before_signup":
            rows["event_name"], rows["feature"] = "app_opened", ""
            rows["event_time_utc"] = [
                (pd.Timestamp(signup_map[u]) - pd.Timedelta(days=2)
                 ).strftime("%Y-%m-%dT%H:%M:%SZ") for u in rows["user_id"]]
        planted.append(rows)
        defects.append((kind, n))
    raw = pd.concat([ev] + planted, ignore_index=True)
    # Raw file arrives out of order (ingestion order, not event order).
    raw = raw.sort_values("ingested_at_utc").reset_index(drop=True)

    RAW.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(users).to_csv(RAW / "users_SAMPLE.csv", index=False)
    raw.to_csv(RAW / "events_SAMPLE.csv", index=False)
    pd.DataFrame(defects, columns=["defect", "planted_rows"]).to_csv(
        RAW / "planted_defects_SAMPLE.csv", index=False)
    return {"users": N_USERS, "clean_events_generated": clean_n,
            "raw_events": len(raw)}


if __name__ == "__main__":
    print(generate())
