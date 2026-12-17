"""Verify the fixed logic against the real dataset's known-correct values.

Usage (with the dataset files in Dataset/):
    python scripts/verify.py

Exits non-zero if any assertion fails. Expected values were validated
independently against the dataset (see README methodology section).
"""

import sys
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

import helper
import preprocessor

DATASET_DIR = BASE_DIR / "Dataset"
ATHLETE_EVENTS_CANDIDATES = (
    DATASET_DIR / "athlete_events.csv.gz",
    DATASET_DIR / "athlete_events.zip",
    DATASET_DIR / "athlete_events.csv",
)
NOC_REGIONS = DATASET_DIR / "noc_regions.csv"


def main() -> int:
    athlete_events = next(
        (path for path in ATHLETE_EVENTS_CANDIDATES if path.exists()), None
    )
    if athlete_events is None or not NOC_REGIONS.exists():
        print(
            "Dataset files not found in Dataset/. Expected noc_regions.csv "
            "plus athlete_events.zip (or .csv.gz / .csv). "
            "Run scripts/download_data.py for setup guidance."
        )
        return 2

    print(f"Using athlete data: {athlete_events.name}")
    df = preprocessor.preprocess(
        pd.read_csv(athlete_events), pd.read_csv(NOC_REGIONS)
    )
    failures = []

    def check(label, actual, expected):
        status = "PASS" if actual == expected else "FAIL"
        print(f"{status} {label}: got {actual}, expected {expected}")
        if actual != expected:
            failures.append(label)

    stats = helper.summary_stats(df)
    check("athletes (distinct IDs)", stats["athletes"], 116776)
    check("editions (incl. 1906)", stats["editions"], 29)
    check("host cities", stats["host_cities"], 23)
    check("sports (all history)", stats["sports"], 52)
    check("events (all history)", stats["events"], 651)
    print(f"INFO nations/regions (NaN excluded): {stats['nations']}")

    tally = helper.fetch_medal_tally(df, "Overall", "Overall")
    usa = tally[tally["region"] == "USA"].iloc[0]
    check("USA gold", int(usa["Gold"]), 1035)
    check("USA silver", int(usa["Silver"]), 802)
    check("USA bronze", int(usa["Bronze"]), 708)

    india = tally[tally["region"] == "India"].iloc[0]
    check("India gold", int(india["Gold"]), 9)
    check("India silver", int(india["Silver"]), 7)
    check("India bronze", int(india["Bronze"]), 12)
    check("India total", int(india["Total"]), 28)

    singapore = tally[tally["region"] == "Singapore"]
    check("Singapore present in tally", len(singapore), 1)
    if len(singapore):
        check("Singapore total medals", int(singapore.iloc[0]["Total"]), 5)

    check("zero-medal regions hidden", int((tally["Total"] == 0).sum()), 0)
    check("all medal results accounted for", int(tally["Total"].sum()), 16074)

    participation = helper.men_vs_women(df)
    rio = participation[participation["Year"] == 2016].iloc[0]
    check("2016 women (distinct IDs)", int(rio["Female"]), 5034)
    check("2016 men (distinct IDs)", int(rio["Male"]), 6145)

    athletes = helper.data_overtime(df, "ID")
    check("2016 athletes", int(athletes[athletes["Edition"] == 2016]["ID"].iloc[0]),
          11179)

    top = helper.most_successful_ath(df, "Overall")
    check("most decorated athlete is Phelps",
          "Phelps" in str(top.iloc[0]["Name"]), True)
    check("Phelps medals", int(top.iloc[0]["Medals"]), 28)

    india_years = helper.year_wise_medal_tally(df, "India")
    check("India year rows = all editions", len(india_years), 29)
    check("India best edition medals (2012)",
          int(india_years[india_years["Year"] == 2012]["Medal"].iloc[0]), 6)

    if failures:
        print(f"\n{len(failures)} check(s) FAILED: {failures}")
        return 1
    print("\nAll verification checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
