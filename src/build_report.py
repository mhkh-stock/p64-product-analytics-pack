"""PDF report for P64 (SAMPLE, reportlab)."""
import json
from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (Image, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"


def _table(df, widths=None):
    data = [[str(c) for c in df.columns]] + \
        [[f"{v:,}" if isinstance(v, int) else str(v) for v in row]
         for row in df.itertuples(index=False)]
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f766e")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.HexColor("#f1f5f9")]),
    ]))
    return t


def build():
    s = json.loads((OUT / "product_summary_SAMPLE.json").read_text())
    funnel = pd.read_csv(OUT / "activation_funnel_SAMPLE.csv")
    features = pd.read_csv(OUT / "feature_adoption_SAMPLE.csv")
    segments = pd.read_csv(OUT / "power_segments_SAMPLE.csv")
    channels = pd.read_csv(OUT / "channel_quality_SAMPLE.csv")
    dq = pd.read_csv(OUT / "data_quality_SAMPLE.csv").fillna("")
    styles = getSampleStyleSheet()
    h1, h2, body = styles["Title"], styles["Heading2"], styles["BodyText"]
    story = [
        Paragraph("P64 — Product Analytics Pack", h1),
        Paragraph(
            f"TaskNest SAMPLE (fictional SaaS product) · "
            f"{s['period_start_pk']} to {s['period_end_pk']} "
            f"({s['period_days']} days) · timezone {s['timezone']} · "
            f"SAMPLE delivery on synthetic data — never real client "
            f"work. Verification: {s['verification_checks']} checks "
            f"(src/checks.py).", body),
        Spacer(1, 4 * mm),
        Paragraph("Headlines", h2),
        Paragraph(
            f"{s['users']:,} users, {s['raw_events']:,} raw events, "
            f"{s['clean_events']:,} clean after quarantining "
            f"{s['quarantined_events']:,} defective rows. Last day: "
            f"DAU {s['dau_last_day']:,}, WAU(7d) "
            f"{s['wau_7d_last_day']:,}, MAU(30d) "
            f"{s['mau_30d_last_day']:,}, stickiness "
            f"{s['stickiness_last_day_pct']:.2f}%. Average DAU over "
            f"the last 28 days {s['avg_dau_last_28d']:.2f}, average "
            f"stickiness {s['avg_stickiness_last_28d_pct']:.2f}%. "
            f"Activation within 14 days "
            f"{s['activation_14d_pct']:.2f}% of "
            f"{s['funnel_eligible_signups']:,} eligible signups "
            f"(median {s['median_hours_to_activate']:.2f} hours to "
            f"first task); subscribed within 14 days "
            f"{s['subscribe_14d_pct_of_signups']:.2f}%. Biggest "
            f"funnel drop is into {s['biggest_funnel_drop_stage']}. "
            f"Top feature {s['top_feature']} adopted by "
            f"{s['top_feature_adoption_pct']:.2f}% of activated "
            f"users; lowest {s['lowest_feature']} at "
            f"{s['lowest_feature_adoption_pct']:.2f}%. Pooled cohort "
            f"retention W1 {s['pooled_retention_pct_by_week']['1']:.2f}%"
            f", W4 {s['pooled_retention_pct_by_week']['4']:.2f}%, W8 "
            f"{s['pooled_retention_pct_by_week']['8']:.2f}%. Power + "
            f"Superpower users are "
            f"{s['power_plus_superpower_users']:,} "
            f"({s['power_plus_superpower_pct_of_eligible']:.2f}% of "
            f"L28-eligible) and produce "
            f"{s['power_plus_superpower_pct_of_l28_events']:.2f}% of "
            f"L28 activity events. Best channel "
            f"{s['best_channel_activation_14d']} "
            f"({s['best_channel_activation_14d_pct']:.2f}% activation) "
            f"vs worst {s['worst_channel_activation_14d']} "
            f"({s['worst_channel_activation_14d_pct']:.2f}%).", body),
        Spacer(1, 3 * mm),
        Image(str(OUT / "active_users_SAMPLE.png"),
              width=170 * mm, height=71 * mm),
        Paragraph("Activation funnel (14-day window)", h2),
        _table(funnel),
        Spacer(1, 3 * mm),
        Image(str(OUT / "activation_funnel_SAMPLE.png"),
              width=160 * mm, height=75 * mm),
        Paragraph("Feature adoption (of activated users)", h2),
        _table(features),
        Spacer(1, 3 * mm),
        Image(str(OUT / "feature_adoption_SAMPLE.png"),
              width=160 * mm, height=75 * mm),
        Paragraph("Cohort retention by signup week", h2),
        Image(str(OUT / "cohort_retention_SAMPLE.png"),
              width=170 * mm, height=78 * mm),
        Paragraph("Power-user segments (L28 active days)", h2),
        _table(segments),
        Paragraph("Channel quality", h2),
        _table(channels),
        Paragraph("Data quality", h2),
        _table(dq[["check", "rows_failed", "status", "action"]]),
        Paragraph("Definitions and limits", h2),
        Paragraph(
            "Active = at least one qualifying event (app_opened, "
            "feature_used, activation steps, invite, subscribe) on "
            "that Asia/Karachi calendar day; signup alone does not "
            "count. DAU/WAU/MAU are distinct users that day / "
            "trailing 7 / trailing 30 days; stickiness = DAU/MAU. "
            "Early-period MAU is truncated by the 90-day window, so "
            "stickiness before day 30 is overstated. Funnel counts "
            "only signups with a full 14-day window. Feature "
            "adoption denominator is ever-activated users; repeat = "
            "3+ distinct active days. Cohort weeks are Monday-start "
            "Asia/Karachi weeks; incomplete weeks are flagged, "
            "censored cells absent, never zero. L28 segments use "
            "users signed up before the L28 window so everyone had "
            "full exposure. SAMPLE synthetic data with planted "
            "patterns and defects stated in the README; no revenue, "
            "session-duration, identity-resolution or experiment "
            "data is modelled, and channel differences are "
            "descriptive, not causal.", body),
    ]
    path = OUT / "product_report_SAMPLE.pdf"
    SimpleDocTemplate(str(path), pagesize=A4,
                      title="P64 Product Analytics Pack (SAMPLE)",
                      author="TaskNest SAMPLE").build(story)
    return path


if __name__ == "__main__":
    print(build())
