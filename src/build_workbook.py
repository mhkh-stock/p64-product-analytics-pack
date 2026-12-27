"""Live-formula Excel workbook for P64 (SAMPLE, openpyxl)."""
import json
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
HEAD = PatternFill("solid", fgColor="0F766E")
HEAD_FONT = Font(color="FFFFFF", bold=True)
TITLE = Font(size=16, bold=True)


def _sheet(wb, title, df, widths=None):
    ws = wb.create_sheet(title)
    for j, col in enumerate(df.columns, 1):
        c = ws.cell(row=1, column=j, value=str(col))
        c.fill, c.font = HEAD, HEAD_FONT
        ws.column_dimensions[get_column_letter(j)].width = \
            (widths or {}).get(col, 20)
    for i, row in enumerate(df.itertuples(index=False), 2):
        for j, v in enumerate(row, 1):
            ws.cell(row=i, column=j,
                    value=v.item() if hasattr(v, "item") else v)
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    return ws


def build():
    s = json.loads((OUT / "product_summary_SAMPLE.json").read_text())
    daily = pd.read_csv(OUT / "daily_active_users_SAMPLE.csv")
    funnel = pd.read_csv(OUT / "activation_funnel_SAMPLE.csv")
    features = pd.read_csv(OUT / "feature_adoption_SAMPLE.csv")
    cohorts = pd.read_csv(OUT / "cohort_retention_SAMPLE.csv")
    segments = pd.read_csv(OUT / "power_segments_SAMPLE.csv")
    channels = pd.read_csv(OUT / "channel_quality_SAMPLE.csv")
    dq = pd.read_csv(OUT / "data_quality_SAMPLE.csv").fillna("")

    wb = Workbook()
    ws = wb.active
    ws.title = "ReadMe"
    ws.column_dimensions["A"].width = 110
    lines = [
        "P64 — Product Analytics Pack (TaskNest SAMPLE, fictional)",
        "SAMPLE delivery on synthetic data — never real client work.",
        f"Period {s['period_start_pk']} to {s['period_end_pk']} "
        f"({s['period_days']} days), timezone {s['timezone']}.",
        "Dashboard cells are LIVE formulas over the data sheets — "
        "change a data cell and the headline moves.",
        "Definitions: docs/method.md. Active = qualifying event that "
        "Asia/Karachi day (signup alone does not count).",
        f"Verification checks: {s['verification_checks']} "
        "(src/checks.py, independent recomputation).",
    ]
    for i, line in enumerate(lines, 1):
        c = ws.cell(row=i, column=1, value=line)
        c.font = TITLE if i == 1 else Font(size=11)
        c.alignment = Alignment(wrap_text=True, vertical="top")

    dash = wb.create_sheet("Dashboard")
    dash.column_dimensions["A"].width = 46
    dash.column_dimensions["B"].width = 22
    dash.column_dimensions["C"].width = 52
    dash["A1"] = "TaskNest SAMPLE — product dashboard (live formulas)"
    dash["A1"].font = TITLE
    n = len(daily) + 1            # last Daily_Active row
    f_last = len(funnel) + 1
    rows = [
        ("Users (signups in period)", s["users"], "summary JSON"),
        ("Clean events", s["clean_events"], "after quarantine"),
        ("Quarantined events", s["quarantined_events"],
         "see Data_Quality sheet"),
        ("DAU, last day", f"='Daily_Active'!B{n}", "live formula"),
        ("WAU (7d), last day", f"='Daily_Active'!C{n}", "live formula"),
        ("MAU (30d), last day", f"='Daily_Active'!D{n}", "live formula"),
        ("Stickiness DAU/MAU %, last day",
         f"='Daily_Active'!E{n}", "live formula"),
        ("Avg DAU, last 28 days",
         f"=ROUND(AVERAGE('Daily_Active'!B{n-27}:B{n}),2)",
         "live formula"),
        ("Avg stickiness %, last 28 days",
         f"=ROUND(AVERAGE('Daily_Active'!E{n-27}:E{n}),2)",
         "live formula"),
        ("Peak DAU", f"=MAX('Daily_Active'!B2:B{n})", "live formula"),
        ("Funnel-eligible signups", f"='Funnel'!B2", "live formula"),
        ("Activated within 14d", f"='Funnel'!B5", "live formula"),
        ("Activation % (14d)",
         "=ROUND(100*B13/B12,2)", "live formula"),
        ("Subscribed within 14d", f"='Funnel'!B{f_last}",
         "live formula"),
        ("Top feature adoption %",
         "=MAX('Features'!D2:D7)", "live formula"),
        ("Power+Superpower users (L28)",
         "=SUM('Segments'!B6:B7)", "live formula"),
        ("Verification checks", s["verification_checks"],
         "src/checks.py"),
    ]
    # Dashboard data starts row 3; fix the activation formula refs.
    for i, (label, value, note) in enumerate(rows, 3):
        dash.cell(row=i, column=1, value=label).font = Font(bold=True)
        dash.cell(row=i, column=2, value=value)
        dash.cell(row=i, column=3, value=note)
    # Row map: eligible=13, activated=14 -> activation row 15.
    dash["B15"] = "=ROUND(100*B14/B13,2)"

    _sheet(wb, "Daily_Active", daily)
    fws = _sheet(wb, "Funnel", funnel)
    for i in range(2, len(funnel) + 2):   # live conversion columns
        fws.cell(row=i, column=3, value=f"=ROUND(100*B{i}/$B$2,2)")
        fws.cell(row=i, column=4,
                 value=100 if i == 2 else
                 f"=ROUND(100*B{i}/B{i-1},2)")
        fws.cell(row=i, column=5,
                 value=0 if i == 2 else f"=B{i-1}-B{i}")
    _sheet(wb, "Features", features)
    _sheet(wb, "Cohorts", cohorts)
    _sheet(wb, "Segments", segments)
    _sheet(wb, "Channels", channels)
    _sheet(wb, "Data_Quality", dq)
    path = OUT / "product_workbook_SAMPLE.xlsx"
    wb.save(path)
    return path


if __name__ == "__main__":
    print(build())
