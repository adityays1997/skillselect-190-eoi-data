"""Look up one occupation in the latest 190 snapshot.

    python scripts/lookup.py 261313            # Software Engineer, all states
    python scripts/lookup.py 233211 --state VIC
    python scripts/lookup.py "civil engineer"  # search by name
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from eoi190 import analysis  # noqa: E402
from eoi190.load import load_table  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("occupation", help="6-digit ANZSCO code or part of the occupation name")
    ap.add_argument("--state", help="Nominated state, e.g. NSW, VIC, WA, ANY")
    args = ap.parse_args()

    code = args.occupation
    if not code.isdigit():
        occ = load_table("eoi_by_occupation")[["anzsco", "occupation"]].drop_duplicates()
        hits = occ[occ["occupation"].str.contains(code, case=False)]
        if hits.empty:
            sys.exit(f"No occupation matching '{code}'")
        if len(hits) > 1:
            print(hits.to_string(index=False))
            sys.exit("\nSeveral matches - rerun with the ANZSCO code.")
        code = hits.iloc[0]["anzsco"]

    print(f"\nANZSCO {code}  state={args.state or 'all'}  (latest snapshot; "<20" cells counted as 1)\n")
    print(analysis.lookup(code, args.state).to_string())
    print("\nTrend (all states; <NA> = suppressed under 20, or none):\n")
    print(analysis.occupation_trend(code).to_string())


if __name__ == "__main__":
    main()
