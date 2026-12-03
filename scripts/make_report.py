"""Regenerate every chart in reports/figures and the tables in reports/summary.md.

    python scripts/make_report.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from eoi190 import analysis, plots  # noqa: E402
from eoi190.load import load_table  # noqa: E402

FIG = ROOT / "reports" / "figures"


def md(df, **kw) -> str:
    return df.to_markdown(**kw)


def main() -> None:
    for name, fn in plots.ALL.items():
        print("figure", fn(FIG / name).relative_to(ROOT))

    trend = analysis.status_trend()
    latest = trend.index.max()
    month = latest.strftime("%B %Y")
    first = trend.index.min().strftime("%B %Y")
    lines = [
        "# Subclass 190 EOI summary",
        "",
        f"Snapshot: **{month}** (history from {first}).",
        "",
        "Counts are EOIs, not people. One EOI can nominate several states, so state rows add up to "
        "more than the national total. Cells under 20 are suppressed by SkillSelect; in the tables "
        "below a suppressed cell is counted as 1 (a lower bound).",
        "",
        "## EOIs by status, month end",
        "",
        md(trend.rename(index=lambda p: p.strftime("%Y-%m"))),
        "",
        f"## By nominated state ({month})",
        "",
        md(analysis.state_snapshot()),
        "",
        f"## Points of INVITED EOIs by state ({month})",
        "",
        md(analysis.min_invited_points_by_state()),
        "",
        f"## Points distribution ({month})",
        "",
        md(analysis.points_distribution()),
        "",
        f"## Top 25 occupations in the pool ({month})",
        "",
        md(analysis.occupation_snapshot(top=25).reset_index()),
        "",
    ]
    out = ROOT / "reports" / "summary.md"
    out.write_text("\n".join(lines))
    print("report", out.relative_to(ROOT))

    # Tidy, analysis-ready copies of every raw table
    processed = ROOT / "data" / "processed"
    processed.mkdir(parents=True, exist_ok=True)
    from eoi190.load import list_tables

    for name in list_tables():
        df = load_table(name)
        for col in df.columns:
            if str(df[col].dtype).startswith("period"):
                df[col] = df[col].astype(str)
        df.to_csv(processed / f"{name}.csv.gz", index=False)
    print("processed", len(list_tables()), "tables ->", processed.relative_to(ROOT))


if __name__ == "__main__":
    main()
