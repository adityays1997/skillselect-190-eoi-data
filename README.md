# SkillSelect Subclass 190 EOI tracker

An open dataset and analysis toolkit for **Expressions of Interest (EOIs) for Australia's Subclass 190 Skilled Nominated visa**, extracted from the Department of Home Affairs' public [SkillSelect EOI dashboard](https://immi.homeaffairs.gov.au/visas/working-in-australia/skillselect).

The dashboard only lets you look at one filter combination at a time and has no bulk download. This repo pulls **every monthly snapshot from December 2024 to November 2026** into plain CSVs, broken down by status, nominated state, points, occupation and each points-test factor, and adds Python tools to analyse them.

> The dashboard showed a notice that its 2 December 2026 refresh would be its **last data update**, so this archive may be one of the few complete copies of the series.

![EOIs waiting in the 190 pool](reports/figures/pool_trend.png)

## Headline numbers (snapshot at 30 November 2026)

| Status | EOIs | Meaning |
|---|---:|---|
| SUBMITTED | 402,752 | In the pool, waiting for a state nomination / invitation |
| INVITED | 6,080 | Invited, application not yet lodged |
| LODGED | 11,875 | Visa application lodged |
| HOLD | 5,033 | On hold |
| CLOSED | 468,212 | Expired, withdrawn or finished |

* **Points of invited EOIs:** the most common score among INVITED EOIs is 80 (about 28%). The median is 80 in every state.
* **Lowest score in INVITED status:** 55 in WA, 60 in SA, 65 everywhere else.
* **Biggest occupations in the pool:** Software Engineer (19.9k), Early Childhood Teacher (15.8k), Civil Engineer (15.4k), Mechanical Engineer (14.7k), Developer Programmer (13.7k).

| | |
|---|---|
| ![Invited and lodged](reports/figures/invited_lodged_trend.png) | ![Points profile](reports/figures/points_share.png) |
| ![Points by state](reports/figures/state_min_points.png) | ![Top occupations](reports/figures/top_occupations.png) |

Full tables are in [`reports/summary.md`](reports/summary.md).

## Read this before using the numbers

* **These are EOIs, not people.** One person can lodge several EOIs.
* **State rows add up to more than the total.** An EOI can nominate several states (or `ANY`), so the state breakdown double-counts.
* **Small cells are suppressed.** Any count under 20 is published as `<20`. The loader keeps that as a `masked` flag with lower/upper bounds (1 and 19) so sums stay honest.
* **Month-end snapshots, not flows.** `INVITED` is how many EOIs were sitting in invited status on the last day of the month, not how many invitations were sent that month. A dip to near zero (Aug–Sep 2026) means few EOIs were waiting in that status at month end.
* **Early months.** The series starts in December 2024 with a small pool, which then grows quickly. Part of that rise probably reflects when this dashboard's data series begins, so be careful reading it as pure demand growth.
* The English-test breakdown differs from the status totals by under 2% in the source itself.

## What's in the repo

```
data/
  raw/            15 CSVs exactly as published (counts as text, "<20" kept)
    _metadata.json  source, extraction time, row counts
  processed/      same tables, typed, with masked / lo / hi columns (.csv.gz)
src/eoi190/       Python package: load.py, analysis.py, plots.py
scripts/
  make_report.py  rebuilds figures, reports/summary.md and data/processed
  lookup.py       command-line lookup for one occupation
extract/
  extract_skillselect.js   browser-console script that re-extracts the data
  bundle_to_csv.py         turns the downloaded bundle into data/raw/*.csv
reports/          generated charts and summary tables
tests/            data-integrity tests (pytest)
```

### Tables

All tables cover visa 190 and include `as_at_month`, `eoi_status` and `eoi_count`.

| Table | Extra columns | Months | Rows |
|---|---|---|---:|
| `eoi_by_status` | – | all 24 | 120 |
| `eoi_by_state` | nominated_state | all 24 | 1,080 |
| `eoi_by_points` | points | all 24 | 2,018 |
| `eoi_by_state_points` | nominated_state, points | all 24 | 14,581 |
| `eoi_by_occupation` | occupation (6-digit ANZSCO) | all 24 | 35,644 |
| `eoi_by_occupation_group` | occupation_group (4-digit unit group) | all 24 | 17,738 |
| `eoi_by_english_test_score` | english_test_score (0 / 10 / 20) | all 24 | 360 |
| `eoi_by_partner_skills` | partner_skills (0 / 5 / 10) | all 24 | 360 |
| `eoi_by_australian_study` | australian_study (Y/N) | all 24 | 240 |
| `eoi_by_professional_year` | professional_year (Y/N) | all 24 | 240 |
| `eoi_by_specialist_education` | specialist_education (Y/N) | all 24 | 238 |
| `eoi_by_regional_study` | regional_study (Y/N) | all 24 | 240 |
| `eoi_by_community_language` | community_language (Y/N) | all 24 | 240 |
| `latest_occ_state_points` | occupation, nominated_state, points | Nov 2026 | 54,117 |
| `latest_by_month_submitted` | month_submitted | Nov 2026 | 219 |

## Quick start

```bash
git clone https://github.com/adityays1997/skillselect-190-eoi-data.git
cd skillselect-190-eoi-data
pip install -r requirements.txt

python scripts/make_report.py                 # rebuild charts + summary
python scripts/lookup.py 261313               # Software Engineer
python scripts/lookup.py 233211 --state VIC   # Civil Engineer, Victoria
python scripts/lookup.py "nurse"              # search by name
pytest -q                                     # integrity checks
```

From Python:

```python
import sys; sys.path.insert(0, "src")
from eoi190 import load_table, analysis

df = load_table("eoi_by_state_points")           # tidy DataFrame
analysis.status_trend()                           # months x status
analysis.state_snapshot()                         # latest month by state
analysis.min_invited_points_by_state()            # lowest / median invited score
analysis.occupation_snapshot(top=20)              # biggest occupations in the pool
analysis.lookup("254499", state="WA")             # points profile for one occupation
```

## Refreshing or extracting another visa

1. Open the SkillSelect EOI dashboard in Chrome or Firefox and let it finish loading.
2. Open DevTools → Console, paste [`extract/extract_skillselect.js`](extract/extract_skillselect.js) and press Enter. Change the `VISA` constant at the top to extract 189 or 491 instead.
3. Run `python extract/bundle_to_csv.py ~/Downloads/skillselect_190_eoi_data.json`, then `python scripts/make_report.py`.

The script asks the dashboard's own Qlik engine for the published **Count EOIs** measure, so the department's `<20` suppression is preserved exactly.

## Source and licence

**Data:** Source: Australian Government Department of Home Affairs, SkillSelect EOI data (data current to 30/11/2026, extracted 3 December 2026). Licensed under [Creative Commons Attribution 3.0 Australia (CC BY 3.0 AU)](https://creativecommons.org/licenses/by/3.0/au/), as set out in the Department's [copyright and disclaimer](https://www.homeaffairs.gov.au/access-and-accountability/using-our-website/copyright-and-disclaimer) page.

Changes made to the published data: tables were exported from the dashboard and split into CSVs, and the `data/processed` copies add typed columns plus `masked` / lower / upper bound columns. Counts are otherwise unchanged, and small counts stay suppressed as `<20`, exactly as the Department publishes them.

If you reuse the data, please keep the same attribution.

This project is not affiliated with or endorsed by the Department of Home Affairs. Nothing here is migration advice. Check the official SkillSelect pages before making decisions.

**Code:** MIT License (see `LICENSE`). The MIT licence covers the code only, not the data.
