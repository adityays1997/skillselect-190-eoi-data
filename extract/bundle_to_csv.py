"""Split the JSON bundle downloaded by extract_skillselect.js into data/raw/*.csv.

    python extract/bundle_to_csv.py ~/Downloads/skillselect_190_eoi_data.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"


def main(path: str) -> None:
    bundle = json.loads(Path(path).read_text(encoding="utf-8"))
    RAW.mkdir(parents=True, exist_ok=True)
    meta = {k: v for k, v in bundle.items() if k != "tables"}
    meta["tables"] = {}
    for name, csv_text in bundle["tables"].items():
        (RAW / f"{name}.csv").write_text(csv_text.rstrip("\n") + "\n", encoding="utf-8")
        meta["tables"][name] = csv_text.count("\n")
        print(f"{name:32s} {meta['tables'][name]:>8,} rows")
    (RAW / "_metadata.json").write_text(json.dumps(meta, indent=2))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
