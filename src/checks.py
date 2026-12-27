"""P64 verification suite (SAMPLE). Independent paths:
1. plain csv/dict-loop recomputation from raw CSVs (own quarantine,
   DAU/WAU/MAU, funnel, adoption, cohort, segment code — pipeline
   modules are NOT imported for headline maths);
2. SQL files in sql/ executed against the SQLite DB;
3. output CSVs reconciled row by row;
4. hand-computed variant inputs (zero denominators, band edges,
   stickiness, funnel conversion);
5. workbook live formulas, PDF/charts, docs-vs-summary, LICENSE, DQ.
Prints pass count; exits nonzero on any failure.
"""
import csv
import hashlib
import json
import sqlite3
import statistics
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
START, END = date(2026, 9, 28), date(2026, 12, 26)
PK = timezone(timedelta(hours=5))
FEATURES = ["tasks", "calendar", "mobile_sync", "automations",
            "reports", "integrations"]
STAGES = ["signup", "profile_completed", "workspace_created",
          "first_task_created", "teammate_invited", "subscribed"]
ACTIVITY = {"app_opened", "feature_used", "profile_completed",
            "workspace_created", "first_task_created",
            "teammate_invited", "subscribed"}
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), str(detail)))


def close(a, b, tol=0.011):
    return abs(float(a) - float(b)) <= tol


def pct(n, d):
    return round(100.0 * n / d, 2) if d else 0.0


def parse(ts):
    return datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ").replace(
        tzinfo=timezone.utc)


def band(days):
    return ("Dormant (0 days)" if days == 0 else
            "Casual (1-3 days)" if days <= 3 else
            "Regular (4-7 days)" if days <= 7 else
            "Engaged (8-14 days)" if days <= 14 else
            "Power (15-21 days)" if days <= 21 else
            "Superpower (22-28 days)")


def read_csv(path):
    with open(path) as f:
        return list(csv.DictReader(f))


def run_checks():
    RESULTS.clear()
    users = read_csv(ROOT / "data/raw/users_SAMPLE.csv")
    raw = read_csv(ROOT / "data/raw/events_SAMPLE.csv")
    s = json.loads((OUT / "product_summary_SAMPLE.json").read_text())
    signup_dt = {u["user_id"]: parse(u["signup_time_utc"])
                 for u in users}
    signup_date = {u: dt.astimezone(PK).date()
                   for u, dt in signup_dt.items()}
    as_of = datetime(2026, 12, 26, 23, 59, 59, tzinfo=PK)

    # ---- independent quarantine ------------------------------------
    seen, clean, quarantine = set(), [], []
    for r in raw:
        reason = ""
        if not r["user_id"]:
            reason = "missing_user_id"
        elif r["event_id"] in seen:
            reason = "duplicate_event_id"
        seen.add(r["event_id"])
        if not reason:
            dt = parse(r["event_time_utc"])
            if dt > as_of:
                reason = "future_event_time"
            elif r["event_name"] not in ACTIVITY | {"signup"} or \
                    (r["event_name"] == "feature_used" and
                     r["feature"] not in FEATURES) or \
                    (r["event_name"] != "feature_used" and r["feature"]):
                reason = "invalid_event_or_feature"
            elif r["user_id"] not in signup_dt or \
                    dt < signup_dt[r["user_id"]]:
                reason = "event_before_signup"
        (quarantine if reason else clean).append((r, reason))
    clean = [r for r, _ in clean]
    for r in clean:
        r["_dt"] = parse(r["event_time_utc"])
        r["_date"] = r["_dt"].astimezone(PK).date()
    check("users", s["users"] == len(users), len(users))
    check("raw events", s["raw_events"] == len(raw), len(raw))
    check("clean events", s["clean_events"] == len(clean), len(clean))
    check("quarantined", s["quarantined_events"] == len(quarantine),
          len(quarantine))
    planted = {r["defect"]: int(r["planted_rows"]) for r in
               read_csv(ROOT / "data/raw/planted_defects_SAMPLE.csv")}
    planted["invalid_event_or_feature"] = planted.pop("invalid_feature")
    for reason, n in planted.items():
        got = sum(1 for _, q in quarantine if q == reason)
        check(f"quarantine {reason}", got == n, f"{got} vs {n}")
    late = sum(1 for r in clean
               if (parse(r["ingested_at_utc"]) - r["_dt"]
                   ).total_seconds() > 48 * 3600)
    check("late ingestion", s["late_ingestion_gt_48h_clean"] == late,
          late)
    q_out = read_csv(OUT / "quarantine_SAMPLE.csv")
    check("quarantine csv rows", len(q_out) == len(quarantine))
    check("quarantine csv reasons",
          sorted(r["quarantine_reason"] for r in q_out) ==
          sorted(q for _, q in quarantine))

    # ---- daily active users, row by row ----------------------------
    user_days = defaultdict(set)
    for r in clean:
        if r["event_name"] in ACTIVITY:
            user_days[r["_date"]].add(r["user_id"])
    daily_out = read_csv(OUT / "daily_active_users_SAMPLE.csv")
    check("daily rows = 90", len(daily_out) == 90, len(daily_out))
    for i, row in enumerate(daily_out):
        d = START + timedelta(days=i)
        dau = len(user_days.get(d, set()))
        wau = len(set().union(*[user_days.get(
            d - timedelta(days=k), set()) for k in range(7)]))
        mau = len(set().union(*[user_days.get(
            d - timedelta(days=k), set()) for k in range(30)]))
        check(f"daily {d} date/dau", row["date_pk"] == str(d) and
              int(row["dau"]) == dau, f"{row['dau']} vs {dau}")
        check(f"daily {d} wau/mau", int(row["wau_7d"]) == wau and
              int(row["mau_30d"]) == mau)
        check(f"daily {d} stickiness",
              close(row["stickiness_dau_mau_pct"], pct(dau, mau)))
    check("dau last", s["dau_last_day"] == int(daily_out[-1]["dau"]))
    check("wau last", s["wau_7d_last_day"] ==
          int(daily_out[-1]["wau_7d"]))
    check("mau last", s["mau_30d_last_day"] ==
          int(daily_out[-1]["mau_30d"]))
    check("avg dau 28", close(s["avg_dau_last_28d"], round(
        statistics.mean(int(r["dau"]) for r in daily_out[-28:]), 2)))
    check("peak dau", s["peak_dau"] ==
          max(int(r["dau"]) for r in daily_out))

    # ---- funnel ------------------------------------------------------
    eligible = {u for u, d in signup_date.items()
                if d <= date(2026, 12, 12)}
    first = {}
    for r in clean:
        if r["event_name"] in STAGES:
            key = (r["user_id"], r["event_name"])
            if key not in first or r["_dt"] < first[key]:
                first[key] = r["_dt"]
    funnel_out = read_csv(OUT / "activation_funnel_SAMPLE.csv")
    prev = None
    for row, stage in zip(funnel_out, STAGES):
        if stage == "signup":
            reached = eligible
        else:
            reached = {u for (u, e), dt in first.items()
                       if e == stage and u in eligible and
                       dt <= signup_dt[u] + timedelta(days=14)}
        check(f"funnel {stage} users", int(row["users"]) ==
              len(reached), f"{row['users']} vs {len(reached)}")
        check(f"funnel {stage} pct", close(
            row["pct_of_signups"], pct(len(reached), len(eligible))))
        if prev is not None:
            check(f"funnel {stage} conv/drop", close(
                row["conversion_from_previous_pct"],
                pct(len(reached), prev)) and
                int(row["drop_off_from_previous"]) ==
                prev - len(reached))
        check(f"summary funnel {stage}",
              s["funnel"][stage] == len(reached))
        prev = len(reached)
    tta = [(first[(u, "first_task_created")] - signup_dt[u]
            ).total_seconds() / 3600
           for u in eligible
           if (u, "first_task_created") in first and
           first[(u, "first_task_created")] <=
           signup_dt[u] + timedelta(days=14)]
    check("median hours to activate", close(
        s["median_hours_to_activate"],
        round(statistics.median(tta), 2), 0.02),
        s["median_hours_to_activate"])

    # ---- feature adoption --------------------------------------------
    activated = {u for (u, e) in first if e == "first_task_created"}
    subscribed = {u for (u, e) in first if e == "subscribed"}
    check("activated ever", s["activated_users_ever"] == len(activated))
    check("subscribed ever",
          s["subscribed_users_ever"] == len(subscribed))
    feat_out = {r["feature"]: r for r in
                read_csv(OUT / "feature_adoption_SAMPLE.csv")}
    check("feature rows", set(feat_out) == set(FEATURES))
    for f in FEATURES:
        uses, days = defaultdict(int), defaultdict(set)
        total = 0
        for r in clean:
            if r["event_name"] == "feature_used" and r["feature"] == f:
                total += 1
                uses[r["user_id"]] += 1
                days[r["user_id"]].add(r["_date"])
        adopters = [u for u in uses if u in activated]
        repeat = sum(1 for u in adopters if len(days[u]) >= 3)
        row = feat_out[f]
        check(f"feature {f} adopters", int(row["adopters"]) ==
              len(adopters) and int(row["activated_users"]) ==
              len(activated))
        check(f"feature {f} adoption/repeat pct", close(
            row["adoption_pct_of_activated"],
            pct(len(adopters), len(activated))) and close(
            row["repeat_pct_of_adopters"],
            pct(repeat, len(adopters))))
        check(f"feature {f} repeat/median/total",
              int(row["repeat_users_3plus_days"]) == repeat and
              close(row["median_uses_per_adopter"],
                    statistics.median([uses[u] for u in adopters])) and
              int(row["total_uses_all_users"]) == total)

    # ---- cohorts -------------------------------------------------------
    cohort_of = {u: d - timedelta(days=d.weekday())
                 for u, d in signup_date.items()}
    cohort_users = defaultdict(set)
    for u, cw in cohort_of.items():
        cohort_users[cw].add(u)
    retained = defaultdict(set)
    for r in clean:
        if r["event_name"] in ACTIVITY:
            cw = cohort_of[r["user_id"]]
            retained[(cw, (r["_date"] - cw).days // 7)].add(
                r["user_id"])
    cohort_out = read_csv(OUT / "cohort_retention_SAMPLE.csv")
    for row in cohort_out:
        cw = date.fromisoformat(row["cohort_week_monday_pk"])
        k = int(row["week_offset"])
        exp_ret = len(retained.get((cw, k), set()))
        check(f"cohort {cw} W{k} users/retained",
              int(row["cohort_users"]) == len(cohort_users[cw]) and
              int(row["retained_users"]) == exp_ret,
              f"{row['retained_users']} vs {exp_ret}")
        check(f"cohort {cw} W{k} pct/complete", close(
            row["retention_pct"],
            pct(exp_ret, len(cohort_users[cw]))) and
            (row["week_complete"] == "True") ==
            (cw + timedelta(days=7 * k + 6) <= END))
    for k in range(9):
        num = den = 0
        for cw, members in cohort_users.items():
            if cw + timedelta(days=7 * k + 6) <= END:
                den += len(members)
                num += len(retained.get((cw, k), set()))
        check(f"pooled retention W{k}", close(
            s["pooled_retention_pct_by_week"][str(k)], pct(num, den)),
            f"{s['pooled_retention_pct_by_week'][str(k)]} vs "
            f"{pct(num, den)}")

    # ---- power segments -------------------------------------------------
    l28_start = END - timedelta(days=27)
    l28_eligible = {u for u, d in signup_date.items() if d < l28_start}
    active_days = defaultdict(set)
    total_l28_events = 0
    for r in clean:
        if r["event_name"] in ACTIVITY and \
                l28_start <= r["_date"] <= END:
            active_days[r["user_id"]].add(r["_date"])
            total_l28_events += 1
    band_members = defaultdict(list)
    for u in l28_eligible:
        band_members[band(len(active_days.get(u, set())))].append(u)
    band_events = defaultdict(int)
    for r in clean:
        if r["event_name"] in ACTIVITY and \
                l28_start <= r["_date"] <= END and \
                r["user_id"] in l28_eligible:
            band_events[band(len(active_days.get(
                r["user_id"], set())))] += 1
    seg_out = read_csv(OUT / "power_segments_SAMPLE.csv")
    check("segment users sum to eligible",
          sum(int(r["users"]) for r in seg_out) == len(l28_eligible))
    for row in seg_out:
        members = band_members.get(row["segment"], [])
        check(f"segment {row['segment']} users/days",
              int(row["users"]) == len(members) and
              int(row["total_active_days"]) == sum(
                  len(active_days.get(u, set())) for u in members))
        # Event share denominator: ALL L28 activity events (incl.
        # users who signed up inside L28) — pinned openly.
        check(f"segment {row['segment']} events/share",
              int(row["l28_activity_events"]) ==
              band_events.get(row["segment"], 0) and close(
                  row["pct_of_l28_activity_events"],
                  pct(band_events.get(row["segment"], 0),
                      total_l28_events)))
    check("l28 eligible", s["l28_eligible_users"] == len(l28_eligible))

    # ---- channels ---------------------------------------------------------
    chan_out = {r["acquisition_channel"]: r for r in
                read_csv(OUT / "channel_quality_SAMPLE.csv")}
    for ch, row in chan_out.items():
        ids = {u["user_id"] for u in users
               if u["acquisition_channel"] == ch}
        elig = ids & eligible
        act14 = {u for u in elig
                 if (u, "first_task_created") in first and
                 first[(u, "first_task_created")] <=
                 signup_dt[u] + timedelta(days=14)}
        check(f"channel {ch} signups/activated",
              int(row["signups"]) == len(ids) and
              int(row["activated_ever"]) == len(ids & activated) and
              int(row["subscribed_ever"]) == len(ids & subscribed))
        check(f"channel {ch} activation14", close(
            row["activation_14d_pct"], pct(len(act14), len(elig))) and
            int(row["activated_within_14d"]) == len(act14))

    # ---- SQL files vs outputs ---------------------------------------------
    con = sqlite3.connect(ROOT / "data/processed/tasknest_SAMPLE.db")
    def sql_statements(name):
        text = (ROOT / "sql" / name).read_text()
        return [q.strip() for q in text.split(";")
                if q.strip() and "SELECT" in q.upper()]
    sql_daily = con.execute(sql_statements(
        "01_active_users.sql")[0]).fetchall()
    check("sql daily rows", len(sql_daily) == 90)
    for row, sql_row in zip(daily_out, sql_daily):
        check(f"sql daily {row['date_pk']}",
              row["date_pk"] == sql_row[0] and
              int(row["dau"]) == sql_row[1] and
              int(row["wau_7d"]) == sql_row[2] and
              int(row["mau_30d"]) == sql_row[3] and
              close(row["stickiness_dau_mau_pct"], sql_row[4]))
    funnel_q, adoption_q = sql_statements("02_funnel_adoption.sql")
    sql_funnel = dict(con.execute(funnel_q).fetchall())
    for stage in STAGES:
        check(f"sql funnel {stage}",
              sql_funnel.get(stage) == s["funnel"][stage],
              f"{sql_funnel.get(stage)} vs {s['funnel'][stage]}")
    for feat, act_n, adopters, repeat, total in con.execute(adoption_q):
        row = feat_out[feat]
        check(f"sql adoption {feat}", act_n == len(activated) and
              adopters == int(row["adopters"]) and
              repeat == int(row["repeat_users_3plus_days"]) and
              total == int(row["total_uses_all_users"]))
    cohort_q, segment_q = sql_statements("03_cohorts_segments.sql")
    sql_cohorts = {(r[0], r[1]): (r[2], r[3])
                   for r in con.execute(cohort_q)}
    check("sql cohort rows", len(sql_cohorts) == len(cohort_out),
          f"{len(sql_cohorts)} vs {len(cohort_out)}")
    for row in cohort_out:
        key = (row["cohort_week_monday_pk"], int(row["week_offset"]))
        check(f"sql cohort {key}", sql_cohorts.get(key) ==
              (int(row["cohort_users"]), int(row["retained_users"])))
    sql_segments = {r[0]: (r[1], r[2]) for r in con.execute(segment_q)}
    for row in seg_out:
        check(f"sql segment {row['segment']}",
              sql_segments.get(row["segment"]) ==
              (int(row["users"]), int(row["total_active_days"])))
    for table, expected in [("users", len(users)),
                            ("raw_events", len(raw)),
                            ("clean_events", len(clean)),
                            ("quarantine_events", len(quarantine))]:
        got = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        check(f"db {table} count", got == expected, got)
    con.close()

    # ---- DQ report ---------------------------------------------------------
    dq = read_csv(OUT / "data_quality_SAMPLE.csv")
    check("dq no FAIL", all(r["status"] != "FAIL" for r in dq),
          [r["check"] for r in dq if r["status"] == "FAIL"])
    check("dq quarantine rows present",
          sum(1 for r in dq if r["severity"] == "quarantine") == 5)

    # ---- hand-computed variants ---------------------------------------------
    check("variant pct zero denom", pct(5, 0) == 0.0)
    check("variant pct zero numer", pct(0, 10) == 0.0)
    check("variant stickiness", pct(25, 100) == 25.0 and
          pct(1, 3) == 33.33)
    for days, expected in [(0, "Dormant"), (1, "Casual"), (3, "Casual"),
                           (4, "Regular"), (7, "Regular"),
                           (8, "Engaged"), (14, "Engaged"),
                           (15, "Power"), (21, "Power"),
                           (22, "Superpower"), (28, "Superpower")]:
        check(f"variant band {days}", band(days).startswith(expected),
              band(days))
    check("variant monday cohort",
          date(2026, 10, 4) - timedelta(
              days=date(2026, 10, 4).weekday()) == date(2026, 9, 28))
    check("variant funnel window edge",
          (datetime(2026, 10, 1, tzinfo=timezone.utc) +
           timedelta(days=14)).date() == date(2026, 10, 15))

    # ---- workbook / PDF / charts ---------------------------------------------
    wb = load_workbook(OUT / "product_workbook_SAMPLE.xlsx")
    check("workbook sheets", wb.sheetnames == [
        "ReadMe", "Dashboard", "Daily_Active", "Funnel", "Features",
        "Cohorts", "Segments", "Channels", "Data_Quality"],
        wb.sheetnames)
    dash = wb["Dashboard"]
    formulas = [c.value for row in dash.iter_rows() for c in row
                if isinstance(c.value, str) and
                c.value.startswith("=")]
    check("dashboard live formulas >=8", len(formulas) >= 8, formulas)
    check("dashboard dau formula", dash["B6"].value ==
          "='Daily_Active'!B91", dash["B6"].value)
    check("dashboard activation formula", dash["B15"].value ==
          "=ROUND(100*B14/B13,2)", dash["B15"].value)
    check("funnel sheet live formulas",
          str(wb["Funnel"]["C2"].value).startswith("=") and
          str(wb["Funnel"]["D3"].value).startswith("="))
    check("workbook daily rows", wb["Daily_Active"].max_row == 91)
    pdf = (OUT / "product_report_SAMPLE.pdf").read_bytes()
    check("pdf header/size", pdf.startswith(b"%PDF") and
          len(pdf) > 20000, len(pdf))
    for name in ["active_users_SAMPLE.png",
                 "activation_funnel_SAMPLE.png",
                 "feature_adoption_SAMPLE.png",
                 "cohort_retention_SAMPLE.png"]:
        data = (OUT / name).read_bytes()
        check(f"chart {name}", data[:8] == b"\x89PNG\r\n\x1a\n" and
              len(data) > 10000, len(data))

    # ---- docs vs summary + LICENSE ---------------------------------------------
    readme = (ROOT / "README.md").read_text()
    package = (ROOT / "PACKAGE-NOTE.md").read_text()
    for label, token in [
            ("users", f"{s['users']:,}"),
            ("clean events", f"{s['clean_events']:,}"),
            ("quarantined", f"{s['quarantined_events']:,}"),
            ("dau", f"{s['dau_last_day']:,}"),
            ("mau", f"{s['mau_30d_last_day']:,}"),
            ("stickiness", f"{s['stickiness_last_day_pct']:.2f}%"),
            ("activation", f"{s['activation_14d_pct']:.2f}%"),
            ("top feature pct",
             f"{s['top_feature_adoption_pct']:.2f}%"),
            ("median hours", f"{s['median_hours_to_activate']:.2f}"),
            ("retention w4",
             f"{s['pooled_retention_pct_by_week']['4']:.2f}%"),
            ("sample label", "SAMPLE"),
            ("timezone", "Asia/Karachi")]:
        check(f"readme has {label}", token in readme, token)
    for price in ["$20", "$65", "$140"]:
        check(f"package tier {price}", price in package)
    lic = (ROOT / "LICENSE").read_bytes()
    # Canonical proprietary LICENSE: 270 bytes, blob SHA c21c637a.
    check("license 270 bytes", len(lic) == 270, len(lic))
    check("license sha256 pinned",
          hashlib.sha256(lic).hexdigest() ==
          "a9558a36a46a778cbe40c70efaaddab24a02b3160e84227e4c5f5bdcd4a52893")
    # Count-check: summary must record this suite's total (incl. this).
    check("summary verification_checks",
          s["verification_checks"] == len(RESULTS) + 2,
          f"{s['verification_checks']} vs {len(RESULTS) + 2}")
    check("readme check count",
          f"{len(RESULTS) + 1} checks" in readme,
          f"{len(RESULTS) + 1} checks")
    failures = [f"{n}: {d}" for n, ok, d in RESULTS if not ok]
    return sum(1 for _, ok, _ in RESULTS if ok), len(RESULTS), failures


if __name__ == "__main__":
    passed, total, failures = run_checks()
    print(f"checks: {passed}/{total}")
    for f in failures:
        print("FAIL:", f)
    raise SystemExit(1 if failures else 0)
