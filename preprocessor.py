"""Data preparation for the Olympics analysis app.

``preprocess()`` takes the two raw Kaggle dataframes and returns the
analysis-ready dataframe used by every view:

1. Summer Games only.
2. Region names merged in from ``noc_regions.csv`` on ``NOC``, with a small
   patch table for NOC codes that are missing from that file (notably
   ``SGP`` -> Singapore, whose five medal results were previously dropped
   silently because their region was NaN).
3. Exact duplicate rows removed.
4. ``Gold`` / ``Silver`` / ``Bronze`` indicator columns added as integers
   so medal tallies are simple group-by sums.
"""

import pandas as pd

# NOC codes present in athlete_events.csv but missing from noc_regions.csv.
# Without this patch those rows get region=NaN and vanish from every
# country-level aggregation (groupby drops NaN keys).
EXTRA_NOC_REGIONS = {
    "SGP": "Singapore",                # current code; file only has old "SIN"
    "ROT": "Refugee Olympic Team",     # Rio 2016 refugee team
    "TUV": "Tuvalu",
    "UNK": "Unknown",
}

MEDAL_COLUMNS = ["Gold", "Silver", "Bronze"]


def preprocess(athlete_data: pd.DataFrame, region_data: pd.DataFrame) -> pd.DataFrame:
    """Return the cleaned, Summer-only dataframe with region + medal columns."""
    # Work on copies so callers' dataframes are never mutated.
    athletes = athlete_data.copy()
    regions = region_data.copy()

    # 1. Summer Games only.
    athletes = athletes[athletes["Season"] == "Summer"].copy()

    # 2. Merge region names on NOC, then patch codes missing from the file.
    #    (pandas also reads the literal string "NA" in noc_regions.csv as
    #    NaN, which affects ROT/TUV/UNK; the patch covers those too.)
    data = athletes.merge(regions, on="NOC", how="left")
    missing_region = data["region"].isna()
    if missing_region.any():
        data.loc[missing_region, "region"] = data.loc[missing_region, "NOC"].map(
            EXTRA_NOC_REGIONS
        )

    # 3. Drop exact duplicate rows.
    data = data.drop_duplicates().reset_index(drop=True)

    # 4. Medal indicator columns as plain ints (get_dummies returns bool
    #    on modern pandas; ints keep group-by sums and display predictable).
    dummies = pd.get_dummies(data["Medal"]).astype(int)
    for column in MEDAL_COLUMNS:
        if column not in dummies.columns:
            dummies[column] = 0
    data = pd.concat([data, dummies[MEDAL_COLUMNS]], axis=1)

    return data
