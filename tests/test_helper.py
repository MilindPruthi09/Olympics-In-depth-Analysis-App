"""Unit tests for helper.py / preprocessor.py on a small synthetic dataset.

Run with either:
    python -m pytest tests/test_helper.py -v
    python tests/test_helper.py          (plain asserts, no pytest needed)

The synthetic data deliberately includes the edge cases that broke the
original app: two athletes sharing one name, a repeat Olympian, an
unmapped SGP (Singapore) medal, a team medal with several squad rows,
and a country with zero medals.
"""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import helper
import preprocessor


def make_raw():
    rows = [
        # id, name, sex, age, h, w, team, noc, games, year, season, city, sport, event, medal
        (1, "Alex Smith", "M", 25, 180, 75, "USA", "USA", "2012 Summer", 2012, "Summer", "London", "Swimming", "100m", "Gold"),
        (1, "Alex Smith", "M", 29, 180, 76, "USA", "USA", "2016 Summer", 2016, "Summer", "Rio", "Swimming", "100m", "Silver"),
        (2, "Alex Smith", "F", 22, 165, 55, "USA", "USA", "2016 Summer", 2016, "Summer", "Rio", "Athletics", "100m", "Gold"),
        (3, "Team Player A", "M", 27, 190, 90, "USA", "USA", "2016 Summer", 2016, "Summer", "Rio", "Basketball", "Basketball", "Gold"),
        (4, "Team Player B", "M", 28, 195, 95, "USA", "USA", "2016 Summer", 2016, "Summer", "Rio", "Basketball", "Basketball", "Gold"),
        (5, "SG Swimmer", "M", 21, 184, 74, "Singapore", "SGP", "2016 Summer", 2016, "Summer", "Rio", "Swimming", "100m Butterfly", "Gold"),
        (6, "No Medal Athlete", "F", 24, 170, 60, "France", "FRA", "2016 Summer", 2016, "Summer", "Rio", "Judo", "Judo", None),
        (7, "Winter Athlete", "M", 26, 175, 70, "USA", "USA", "2014 Winter", 2014, "Winter", "Sochi", "Skiing", "Downhill", "Gold"),
    ]
    columns = ["ID", "Name", "Sex", "Age", "Height", "Weight", "Team", "NOC",
               "Games", "Year", "Season", "City", "Sport", "Event", "Medal"]
    athletes = pd.DataFrame(rows, columns=columns)
    regions = pd.DataFrame(
        [("USA", "USA", ""), ("FRA", "France", "")],
        columns=["NOC", "region", "notes"],
    )  # note: SGP deliberately absent, as in the real noc_regions.csv
    return athletes, regions


def make_df():
    athletes, regions = make_raw()
    return preprocessor.preprocess(athletes, regions)


def test_preprocess_summer_only_and_sgp_patch():
    df = make_df()
    assert (df["Season"] == "Summer").all()
    sg = df[df["NOC"] == "SGP"]
    assert sg["region"].iloc[0] == "Singapore"  # patched, not NaN
    assert df["Gold"].dtype.kind == "i"  # int indicators, not bool


def test_medal_tally_team_counted_once_and_singapore_present():
    df = make_df()
    tally = helper.fetch_medal_tally(df, "Overall", "Overall")
    usa = tally[tally["region"] == "USA"].iloc[0]
    # Golds: Alex(2012) + Alex F(2016) + basketball team once = 3, not 4.
    assert usa["Gold"] == 3 and usa["Silver"] == 1 and usa["Total"] == 4
    singapore = tally[tally["region"] == "Singapore"].iloc[0]
    assert singapore["Gold"] == 1
    # Zero-medal France hidden from the overall table.
    assert "France" not in set(tally["region"])
    # Sorted gold-first.
    assert tally.iloc[0]["region"] == "USA"


def test_medal_tally_country_by_year_includes_zero_years():
    df = make_df()
    tally = helper.fetch_medal_tally(df, "Overall", "Singapore")
    assert list(tally["Year"]) == [2012, 2016]  # all editions present
    assert tally.loc[tally["Year"] == 2012, "Total"].iloc[0] == 0
    assert tally.loc[tally["Year"] == 2016, "Gold"].iloc[0] == 1


def test_medal_tally_single_year_country_zero_row():
    df = make_df()
    tally = helper.fetch_medal_tally(df, 2012, "France")
    assert len(tally) == 1 and tally.iloc[0]["Total"] == 0


def test_data_overtime_counts_distinct_ids():
    df = make_df()
    athletes = helper.data_overtime(df, "ID")
    row_2016 = athletes[athletes["Edition"] == 2016].iloc[0]
    assert row_2016["ID"] == 6  # IDs 1, 2, 3, 4, 5, 6 competed in 2016
    nations = helper.data_overtime(df, "region")
    assert nations[nations["Edition"] == 2016].iloc[0]["region"] == 3


def test_men_vs_women_counts_repeat_olympians_each_edition():
    df = make_df()
    final = helper.men_vs_women(df)
    row_2012 = final[final["Year"] == 2012].iloc[0]
    row_2016 = final[final["Year"] == 2016].iloc[0]
    assert (row_2012["Male"], row_2012["Female"]) == (1, 0)
    # Alex Smith (ID 1) counted again in 2016; women: IDs 2 and 6.
    assert (row_2016["Male"], row_2016["Female"]) == (4, 2)


def test_most_successful_separates_same_named_athletes():
    df = make_df()
    table = helper.most_successful_ath(df, "Overall")
    alex_rows = table[table["Name"] == "Alex Smith"]
    # ID 1 has 2 medals, ID 2 has 1 -- they must not be merged into 3.
    assert sorted(alex_rows["Medals"].tolist()) == [1, 2]
    assert table.iloc[0]["Medals"] == 2
    assert list(table.index) == list(range(1, len(table) + 1))


def test_year_wise_and_heatmap_reindexed_to_all_editions():
    df = make_df()
    yearly = helper.year_wise_medal_tally(df, "Singapore")
    assert list(yearly["Year"]) == [2012, 2016]
    assert list(yearly["Medal"]) == [0, 1]
    heatmap = helper.country_event_heatmap(df, "USA")
    assert list(heatmap.columns) == [2012, 2016]
    assert heatmap.loc["Basketball", 2016] == 1  # team counted once


def test_weight_v_height_one_row_per_athlete_sport_no_mutation():
    df = make_df()
    before = df["Medal"].isna().sum()
    result = helper.weight_v_height(df, "Overall")
    assert df["Medal"].isna().sum() == before  # input untouched
    assert not result.duplicated(subset=["ID", "Sport"]).any()
    assert "No Medal" in set(result["Medal"])


def test_summary_stats_uses_ids_and_excludes_nan_nations():
    df = make_df()
    stats = helper.summary_stats(df)
    assert stats["athletes"] == 6
    assert stats["nations"] == 3  # USA, Singapore, France
    assert stats["editions"] == 2


def test_gold_age_by_sport_min_n_guard():
    df = make_df()
    result = helper.gold_age_by_sport(df, min_n=30)
    assert result.empty  # no sport reaches 30 in synthetic data
    result = helper.gold_age_by_sport(df, min_n=1)
    assert set(result["Sport"].astype(str)) >= {"Swimming", "Athletics"}


if __name__ == "__main__":
    tests = [(name, fn) for name, fn in sorted(globals().items())
             if name.startswith("test_") and callable(fn)]
    for name, fn in tests:
        fn()
        print(f"PASS {name}")
    print(f"\n{len(tests)} tests passed.")

