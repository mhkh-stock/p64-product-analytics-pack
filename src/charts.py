"""Four SAMPLE charts for P64 (matplotlib, no seaborn)."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
TEAL, AMBER, GREY = "#0f766e", "#d97706", "#64748b"


def _save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / name, dpi=150)
    plt.close(fig)
    return name


def build():
    daily = pd.read_csv(OUT / "daily_active_users_SAMPLE.csv",
                        parse_dates=["date_pk"])
    funnel = pd.read_csv(OUT / "activation_funnel_SAMPLE.csv")
    features = pd.read_csv(OUT / "feature_adoption_SAMPLE.csv")
    cohorts = pd.read_csv(OUT / "cohort_retention_SAMPLE.csv")
    names = []

    fig, ax = plt.subplots(figsize=(10, 4.2))
    ax.plot(daily["date_pk"], daily["dau"], color=TEAL, label="DAU")
    ax.plot(daily["date_pk"], daily["wau_7d"], color=AMBER,
            label="WAU (trailing 7d)")
    ax.plot(daily["date_pk"], daily["mau_30d"], color=GREY,
            label="MAU (trailing 30d)")
    ax.set_title("TaskNest SAMPLE — active users (Asia/Karachi days)")
    ax.set_ylabel("distinct users"); ax.legend(); ax.grid(alpha=.25)
    names.append(_save(fig, "active_users_SAMPLE.png"))

    fig, ax = plt.subplots(figsize=(9, 4.2))
    labels = [s.replace("_", "\n") for s in funnel["stage"]]
    ax.barh(labels[::-1], funnel["users"][::-1], color=TEAL)
    for i, (u, p) in enumerate(zip(funnel["users"][::-1],
                                   funnel["pct_of_signups"][::-1])):
        ax.text(u + 40, i, f"{u:,} ({p:.2f}%)", va="center")
    ax.set_xlim(0, funnel["users"].max() * 1.22)
    ax.set_title("Activation funnel, 14-day window (eligible signups)")
    ax.set_xlabel("users"); ax.grid(axis="x", alpha=.25)
    names.append(_save(fig, "activation_funnel_SAMPLE.png"))

    fig, ax = plt.subplots(figsize=(9, 4.2))
    f = features.sort_values("adoption_pct_of_activated")
    ax.barh(f["feature"], f["adoption_pct_of_activated"], color=TEAL,
            label="adopted (ever)")
    ax.barh(f["feature"],
            f["adoption_pct_of_activated"] *
            f["repeat_pct_of_adopters"] / 100, color=AMBER,
            label="repeat (3+ days, share of activated)")
    ax.set_xlabel("% of activated users"); ax.legend()
    ax.set_title("Feature adoption and repeat use (SAMPLE)")
    ax.grid(axis="x", alpha=.25)
    names.append(_save(fig, "feature_adoption_SAMPLE.png"))

    pivot = cohorts.pivot(index="cohort_week_monday_pk",
                          columns="week_offset",
                          values="retention_pct")
    fig, ax = plt.subplots(figsize=(10, 4.6))
    im = ax.imshow(pivot.values, aspect="auto", cmap="YlGnBu",
                   vmin=0, vmax=100)
    ax.set_xticks(range(len(pivot.columns)),
                  [f"W{int(c)}" for c in pivot.columns])
    ax.set_yticks(range(len(pivot.index)), pivot.index)
    for i in range(pivot.shape[0]):
        for j in range(pivot.shape[1]):
            v = pivot.values[i, j]
            if pd.notna(v):
                ax.text(j, i, f"{v:.0f}", ha="center", va="center",
                        fontsize=7)
    ax.set_title("Cohort retention % by signup week (blank = censored)")
    ax.set_xlabel("weeks since signup week")
    fig.colorbar(im, ax=ax, label="retention %")
    names.append(_save(fig, "cohort_retention_SAMPLE.png"))
    return names


if __name__ == "__main__":
    print(build())
