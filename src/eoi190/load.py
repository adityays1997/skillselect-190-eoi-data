"""Load the raw SkillSelect CSV extracts into tidy pandas DataFrames.

Every raw table has the same shape: one or more dimension columns plus
``eoi_count``. SkillSelect suppresses small cells, so ``eoi_count`` is either a
whole number or the string ``"<20"``. On load we keep both views:

* ``eoi_count``  - numeric count, ``NaN`` where the cell was masked
* ``masked``     - ``True`` where the source showed ``"<20"``
* ``eoi_count_lo`` / ``eoi_count_hi`` - bounds you can sum safely
  (masked cells contribute 1 and 19 respectively)
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA_RAW = ROOT / "data" / "raw"

STATUS_ORDER = ["SUBMITTED", "INVITED", "LODGED", "HOLD", "CLOSED"]
MASK_TOKEN = "<20"


def list_tables() -> list[str]:
    """Names of the raw tables available in ``data/raw``."""
    return sorted(p.stem for p in DATA_RAW.glob("*.csv"))


def _clean(df: pd.DataFrame) -> pd.DataFrame:
    raw = df["eoi_count"].astype(str).str.strip()
    df["masked"] = raw.eq(MASK_TOKEN)
    df["eoi_count"] = pd.to_numeric(raw.where(~df["masked"]), errors="coerce")
    df["eoi_count_lo"] = df["eoi_count"].fillna(1).where(df["masked"], df["eoi_count"])
    df["eoi_count_hi"] = df["eoi_count"].fillna(19).where(df["masked"], df["eoi_count"])

    if "as_at_month" in df:
        df["as_at_month"] = pd.to_datetime(df["as_at_month"], format="%m/%Y").dt.to_period("M")
    if "month_submitted" in df:
        df["month_submitted"] = pd.to_datetime(df["month_submitted"], format="%d/%m/%Y").dt.to_period("M")
    if "eoi_status" in df:
        df["eoi_status"] = pd.Categorical(df["eoi_status"], categories=STATUS_ORDER, ordered=True)
    for col in ("points", "english_test_score", "partner_skills"):
        if col in df:
            df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int64")
    for col, code_name in (("occupation", "anzsco"), ("occupation_group", "anzsco_unit_group")):
        if col in df:
            parts = df[col].str.split(" ", n=1, expand=True)
            df.insert(df.columns.get_loc(col), code_name, parts[0])
            df[col] = parts[1]
    return df


def load_table(name: str) -> pd.DataFrame:
    """Load one raw table by name, e.g. ``load_table("eoi_by_state")``."""
    path = DATA_RAW / f"{name}.csv"
    if not path.exists():
        raise FileNotFoundError(f"{path} not found. Available: {', '.join(list_tables())}")
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    return _clean(df)


def latest_month(df: pd.DataFrame) -> pd.Period:
    return df["as_at_month"].max()
