"""Rebuild everything deterministically, then verify (P64 SAMPLE).
Order: data -> metrics -> DQ -> charts -> workbook -> report ->
checks -> record check count -> rebuild workbook/report -> checks.
First pass tolerates only the check-count/docs-count checks (the
count is recorded from that pass); final pass must be fully green.
"""
import json
from pathlib import Path

import build_report
import build_workbook
import charts
import checks
import data_quality
import generate_data
import metrics

ROOT = Path(__file__).resolve().parent.parent
COUNT_CHECKS = ("summary verification_checks", "readme check count")


def main():
    print("data:", generate_data.generate(), flush=True)
    metrics.build()
    users, raw, clean, quarantine = metrics.load()
    dq = data_quality.run(users, raw, clean, quarantine)
    print(f"data quality: {(dq['status'] == 'PASS').sum()} PASS, "
          f"{(dq['status'] == 'FAIL').sum()} FAIL", flush=True)
    if (dq["status"] == "FAIL").any():
        raise SystemExit(1)
    print("charts:", charts.build(), flush=True)
    print("workbook:", build_workbook.build().name, flush=True)
    print("report:", build_report.build().name, flush=True)
    passed, total, failures = checks.run_checks()
    print(f"checks: {passed}/{total}")
    real = [f for f in failures
            if not f.startswith(COUNT_CHECKS)]
    for f in failures:
        print("FAIL:", f)
    if real:
        raise SystemExit(1)
    sp = ROOT / "outputs/product_summary_SAMPLE.json"
    summary = json.loads(sp.read_text())
    summary["verification_checks"] = total
    sp.write_text(json.dumps(summary, indent=2) + "\n")
    build_workbook.build()
    build_report.build()
    passed, total, failures = checks.run_checks()
    print(f"final checks: {passed}/{total}")
    for f in failures:
        print("FAIL:", f)
    if failures:
        raise SystemExit(1)
    s = summary
    print(f"PASS {passed}/{total} checks | users {s['users']} "
          f"DAU {s['dau_last_day']} MAU {s['mau_30d_last_day']} "
          f"stickiness {s['stickiness_last_day_pct']:.2f}% "
          f"activation {s['activation_14d_pct']:.2f}%")


if __name__ == "__main__":
    main()
