"""Reusable analyses of the Subclass 190 EOI pool.

Reminder when reading results: SkillSelect reports a *snapshot* of EOI
statuses at the end of each month. ``INVITED`` is the number of EOIs sitting in
invited status on that date (invited but not yet lodged / expired), not the
number of invitations issued during the month.
"""

from __future__ import annotations

import pandas as pd

from .load import load_table, latest_month

ACTIVE = ["SUBMITTED", "INVITED", "LODGED", "HOLD"]


def status_trend() -> pd.DataFrame:
    """Months x status matrix of EOI counts."""
    df = load_table("eoi_by_status")
    return (
        df.pivot_table(index="as_at_month", columns="eoi_status", values="eoi_count", aggfunc="sum", observed=False)
        .sort_index()
    )


def state_snapshot(month: pd.Period | None = None) -> pd.DataFrame:
    """Per nominated state: counts by status for one month (default latest)."""
    df = load_table("eoi_by_state")
    month = month or latest_month(df)
    snap = df[df["as_at_month"] == month]
    out = snap.pivot_table(index="nominated_state", columns="eoi_status", values="eoi_count_lo",
                           aggfunc="sum", observed=False).fillna(0).astype(int)
    out["invited_share_%"] = (100 * out["INVITED"] / (out["INVITED"] + out["SUBMITTED"]).where(lambda s: s > 0)).round(1)
    return out.sort_values("SUBMITTED", ascending=False)


def points_distribution(month: pd.Period | None = None) -> pd.DataFrame:
    """Points x status for one month (default latest)."""
    df = load_table("eoi_by_points")
    month = month or latest_month(df)
    snap = df[df["as_at_month"] == month]
    return snap.pivot_table(index="points", columns="eoi_status", values="eoi_count_lo",
                            aggfunc="sum", observed=False).fillna(0).astype(int).sort_index()


def min_invited_points_by_state(month: pd.Period | None = None) -> pd.DataFrame:
    """Lowest and median points among EOIs in INVITED status, per state.

    A masked ("<20") cell still proves at least one EOI exists at that score,
    so the minimum is reliable even when counts are suppressed.
    """
    df = load_table("eoi_by_state_points")
    month = month or latest_month(df)
    inv = df[(df["as_at_month"] == month) & (df["eoi_status"] == "INVITED")]
    rows = []
    for state, g in inv.groupby("nominated_state"):
        g = g.sort_values("points")
        weights = g["eoi_count_lo"].astype(int)
        expanded = g["points"].repeat(weights)
        rows.append({
            "nominated_state": state,
            "min_points": int(g["points"].min()),
            "median_points_approx": float(expanded.median()),
            "max_points": int(g["points"].max()),
            "invited_eois_lower_bound": int(weights.sum()),
        })
    return pd.DataFrame(rows).set_index("nominated_state").sort_values("min_points")


def occupation_snapshot(month: pd.Period | None = None, top: int | None = 25) -> pd.DataFrame:
    """Per occupation: pool size, invited count and invited share for one month."""
    df = load_table("eoi_by_occupation")
    month = month or latest_month(df)
    snap = df[df["as_at_month"] == month]
    out = snap.pivot_table(index=["anzsco", "occupation"], columns="eoi_status", values="eoi_count_lo",
                           aggfunc="sum", observed=False).fillna(0).astype(int)
    denom = (out["INVITED"] + out["SUBMITTED"]).where(lambda s: s > 0)
    out["invited_share_%"] = (100 * out["INVITED"] / denom).round(1)
    out = out.sort_values("SUBMITTED", ascending=False)
    return out.head(top) if top else out


def occupation_trend(anzsco: str) -> pd.DataFrame:
    """Months x status for a single ANZSCO code, e.g. ``"261313"``."""
    df = load_table("eoi_by_occupation")
    g = df[df["anzsco"] == str(anzsco)]
    if g.empty:
        raise ValueError(f"No rows for ANZSCO {anzsco}")
    # One row per month x status here, so "first" keeps masked cells as <NA>
    out = g.pivot_table(index="as_at_month", columns="eoi_status", values="eoi_count",
                        aggfunc="first", dropna=False, observed=False).sort_index()
    return out.astype("Int64")


def lookup(anzsco: str, state: str | None = None) -> pd.DataFrame:
    """Latest-month points profile for one occupation (optionally one state).

    Uses the most detailed table (occupation x state x points x status).
    """
    df = load_table("latest_occ_state_points")
    g = df[df["anzsco"] == str(anzsco)]
    if state:
        g = g[g["nominated_state"] == state.upper()]
    if g.empty:
        raise ValueError("No matching rows")
    return g.pivot_table(index="points", columns="eoi_status", values="eoi_count_lo",
                         aggfunc="sum", observed=False).fillna(0).astype(int).sort_index()
