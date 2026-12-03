"""Static charts for the README / report (matplotlib, PNG)."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker as mticker  # noqa: E402

from . import analysis  # noqa: E402

# colours
BLUE, ORANGE, AQUA, YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"

plt.rcParams.update({
    "figure.dpi": 150, "savefig.dpi": 150, "font.size": 9.5,
    "axes.edgecolor": GRID, "axes.labelcolor": TEXT2, "axes.titleweight": "bold",
    "axes.titlesize": 11.5, "axes.titlelocation": "left", "axes.titlecolor": TEXT,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
    "xtick.color": TEXT2, "ytick.color": TEXT2, "legend.frameon": False,
})

THOUSANDS = mticker.FuncFormatter(lambda v, _: (f"{v/1000:,.1f}".rstrip("0").rstrip(".") + "k") if v >= 1000 else f"{v:,.0f}")


def _note(fig, text="Source: Dept of Home Affairs, SkillSelect EOI dashboard. Month-end snapshots; counts are EOIs, not people."):
    fig.text(0.01, 0.01, text, fontsize=7.5, color=TEXT2)


def _save(fig, out: Path):
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out


def pool_trend(out: Path):
    t = analysis.status_trend()
    x = t.index.to_timestamp()
    fig, ax = plt.subplots(figsize=(8, 3.8))
    ax.plot(x, t["SUBMITTED"], color=BLUE, lw=2)
    ax.yaxis.set_major_formatter(THOUSANDS)
    ax.set_ylim(0, None)
    last = t["SUBMITTED"].iloc[-1]
    ax.annotate(f"{last:,.0f}", (x[-1], last), xytext=(6, 0), textcoords="offset points",
                va="center", color=TEXT, fontweight="bold")
    ax.set_title("Subclass 190: EOIs waiting in the pool (SUBMITTED status)")
    _note(fig)
    fig.subplots_adjust(bottom=0.16)
    return _save(fig, out)


def invited_lodged_trend(out: Path):
    t = analysis.status_trend()
    x = t.index.to_timestamp()
    fig, ax = plt.subplots(figsize=(8, 3.8))
    for col, color, label in (("INVITED", ORANGE, "Invited (not yet lodged)"), ("LODGED", AQUA, "Lodged")):
        ax.plot(x, t[col], color=color, lw=2, label=label)
        ax.annotate(label.split(" (")[0], (x[-1], t[col].iloc[-1]), xytext=(6, 0),
                    textcoords="offset points", va="center", color=TEXT)
    ax.yaxis.set_major_formatter(THOUSANDS)
    ax.set_ylim(0, None)
    ax.legend(loc="upper left")
    ax.set_title("Subclass 190: EOIs in INVITED and LODGED status at month end")
    _note(fig)
    fig.subplots_adjust(bottom=0.16)
    return _save(fig, out)


def points_share(out: Path):
    p = analysis.points_distribution()
    p = p.loc[(p.index >= 55) & (p.index <= 110)]
    share = 100 * p[["SUBMITTED", "INVITED"]] / p[["SUBMITTED", "INVITED"]].sum()
    fig, ax = plt.subplots(figsize=(8, 3.8))
    w = 2.0
    ax.bar(share.index - w / 2 - 0.1, share["SUBMITTED"], width=w, color=BLUE, label="Pool (SUBMITTED)")
    ax.bar(share.index + w / 2 + 0.1, share["INVITED"], width=w, color=ORANGE, label="INVITED")
    ax.set_xticks(share.index)
    ax.yaxis.set_major_formatter(mticker.PercentFormatter(decimals=0))
    ax.set_xlabel("Points score")
    ax.legend(loc="upper right")
    ax.grid(axis="x", visible=False)
    month = analysis.load_table("eoi_by_points")["as_at_month"].max().strftime("%b %Y")
    ax.set_title(f"Points profile, {month}: share of EOIs at each score")
    _note(fig)
    fig.subplots_adjust(bottom=0.2)
    return _save(fig, out)


def state_min_points(out: Path):
    m = analysis.min_invited_points_by_state().sort_values(["min_points", "median_points_approx"], ascending=False)
    fig, ax = plt.subplots(figsize=(7, 3.8))
    y = range(len(m))
    ax.hlines(y, m["min_points"], m["median_points_approx"], color=GRID, lw=2)
    ax.scatter(m["min_points"], y, s=55, color=BLUE, label="Lowest score invited", zorder=3,
               edgecolor="white", linewidth=1.5)
    ax.scatter(m["median_points_approx"], y, s=55, color=ORANGE, label="Median score invited", zorder=3,
               edgecolor="white", linewidth=1.5)
    ax.set_yticks(list(y), m.index)
    ax.set_xlabel("Points score")
    ax.grid(axis="y", visible=False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=2)
    ax.set_title("Points of EOIs in INVITED status, by nominated state (latest month)")
    _note(fig)
    fig.subplots_adjust(bottom=0.28)
    return _save(fig, out)


def top_occupations(out: Path, n: int = 15):
    o = analysis.occupation_snapshot(top=n).iloc[::-1]
    labels = [f"{occ} ({code})" for code, occ in o.index]
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.barh(labels, o["SUBMITTED"], color=BLUE, height=0.7)
    ax.xaxis.set_major_formatter(THOUSANDS)
    ax.grid(axis="y", visible=False)
    for i, v in enumerate(o["SUBMITTED"]):
        ax.text(v, i, f" {v:,.0f}", va="center", color=TEXT, fontsize=8)
    ax.set_title(f"Top {n} occupations in the 190 pool (SUBMITTED EOIs, latest month)")
    _note(fig)
    fig.subplots_adjust(bottom=0.12)
    return _save(fig, out)


ALL = {
    "pool_trend.png": pool_trend,
    "invited_lodged_trend.png": invited_lodged_trend,
    "points_share.png": points_share,
    "state_min_points.png": state_min_points,
    "top_occupations.png": top_occupations,
}
