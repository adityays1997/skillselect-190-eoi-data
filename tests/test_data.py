import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from eoi190 import analysis  # noqa: E402
from eoi190.load import list_tables, load_table  # noqa: E402


def test_all_tables_load():
    names = list_tables()
    assert len(names) >= 15
    for name in names:
        df = load_table(name)
        assert not df.empty
        assert {"eoi_count", "masked", "eoi_count_lo", "eoi_count_hi"} <= set(df.columns)
        assert (df["eoi_count_lo"] <= df["eoi_count_hi"]).all()


def test_masking_parsed():
    df = load_table("latest_occ_state_points")
    assert df["masked"].any()
    assert df.loc[df["masked"], "eoi_count"].isna().all()


def test_status_trend_has_24_months_and_5_statuses():
    t = analysis.status_trend()
    assert len(t) == 24
    assert list(t.columns) == ["SUBMITTED", "INVITED", "LODGED", "HOLD", "CLOSED"]


@pytest.mark.parametrize("table,tolerance", [("eoi_by_points", 0.0), ("eoi_by_english_test_score", 0.02)])
def test_single_dimension_tables_reconcile_with_status_totals(table, tolerance):
    """Each EOI has one points score, so totals must match the status table.

    The English-test breakdown is known to differ slightly (<2%) from the
    status totals in the source dashboard, so it gets a small tolerance."""
    totals = load_table("eoi_by_status").set_index(["as_at_month", "eoi_status"])["eoi_count"]
    df = load_table(table)
    lo = df.groupby(["as_at_month", "eoi_status"], observed=True)["eoi_count_lo"].sum()
    hi = df.groupby(["as_at_month", "eoi_status"], observed=True)["eoi_count_hi"].sum()
    joined = totals.to_frame("total").join(lo.rename("lo")).join(hi.rename("hi")).dropna()
    slack = joined["total"] * tolerance
    assert ((joined["lo"] <= joined["total"] + slack) & (joined["total"] - slack <= joined["hi"])).all()


def test_occupation_code_split():
    df = load_table("eoi_by_occupation")
    assert df["anzsco"].str.fullmatch(r"\d{6}").all()
