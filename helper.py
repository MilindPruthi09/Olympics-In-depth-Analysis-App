"""Aggregation logic behind every table and chart in the Olympics app.

Counting conventions (also documented in the README):

* Athletes are identified by the ``ID`` column, never by name -- 564 names
  in the dataset belong to more than one athlete.
* Team-event medals count once per team result, not once per squad
  member: medal rows are deduplicated on ``TEAM_MEDAL_KEY`` before any
  country-level tally.
* Participation counts use athlete-editions: one row per (Year, ID).
* Region totals aggregate historical teams via ``noc_regions.csv``
  (e.g. "Russia" = USSR + Unified Team + Russia). This is disclosed in
  the app UI and README; totals are not official IOC country tables.
"""

import numpy as np
import pandas as pd

MEDAL_COLUMNS = ["Gold", "Silver", "Bronze"]

# One row per team result: collapses a winning squad to a single medal.
TEAM_MEDAL_KEY = ["Team", "NOC", "Games", "Year", "City", "Sport", "Event", "Medal"]

_MEDAL_RANK = {"Gold": 0, "Silver": 1, "Bronze": 2}


def _team_medal_results(data: pd.DataFrame) -> pd.DataFrame:
    """Medal rows with team results collapsed to one row each."""
    medals = data.dropna(subset=["Medal"])
    return medals.drop_duplicates(subset=TEAM_MEDAL_KEY)


def _finalise_tally(frame: pd.DataFrame) -> pd.DataFrame:
    """Add Total column and force medal columns to int."""
    frame = frame.copy()
    for column in MEDAL_COLUMNS:
        frame[column] = frame[column].fillna(0).astype(int)
    frame["Total"] = frame[MEDAL_COLUMNS].sum(axis=1).astype(int)
    return frame


def country_year_list(data: pd.DataFrame):
    """Sorted year/country options (with "Overall") for the dropdowns."""
    years = sorted(data["Year"].dropna().unique().tolist())
    years.insert(0, "Overall")

    countries = sorted(data["region"].dropna().unique().tolist())
    countries.insert(0, "Overall")

    return years, countries


def fetch_medal_tally(data: pd.DataFrame, year, country) -> pd.DataFrame:
    """Medal table for any year/country combination.

    * Overall year + Overall country: all-time tally per region,
      zero-medal regions hidden, sorted Gold -> Silver -> Bronze.
    * Specific year + Overall country: that edition's tally, same rules.
    * Overall year + specific country: that country's tally per edition,
      reindexed to *all* editions so medal-less years show as zeros.
    * Specific year + specific country: a single row (zeros if the
      country won nothing that year).
    """
    results = _team_medal_results(data)
    all_years = sorted(data["Year"].dropna().unique().tolist())

    if country != "Overall" and year == "Overall":
        country_results = results[results["region"] == country]
        tally = (
            country_results.groupby("Year")[MEDAL_COLUMNS]
            .sum()
            .reindex(all_years, fill_value=0)
            .rename_axis("Year")
            .reset_index()
        )
        return _finalise_tally(tally)

    if country != "Overall" and year != "Overall":
        selected = results[
            (results["region"] == country) & (results["Year"] == int(year))
        ]
        row = {"region": country, "Year": int(year)}
        for column in MEDAL_COLUMNS:
            row[column] = int(selected[column].sum()) if len(selected) else 0
        return _finalise_tally(pd.DataFrame([row]))

    selected = results if year == "Overall" else results[results["Year"] == int(year)]
    tally = (
        selected.groupby("region")[MEDAL_COLUMNS]
        .sum()
        .reset_index()
    )
    tally = _finalise_tally(tally)
    tally = tally[tally["Total"] > 0]  # hide zero-medal regions
    tally = tally.sort_values(
        by=["Gold", "Silver", "Bronze", "region"],
        ascending=[False, False, False, True],
    ).reset_index(drop=True)
    return tally


def data_overtime(df: pd.DataFrame, col: str) -> pd.DataFrame:
    """Distinct count of ``col`` per edition (NaN values excluded).

    Pass ``col="ID"`` for athletes, ``col="region"`` for nations and
    ``col="Event"`` for events. Returns columns ``Edition`` and ``col``.
    """
    distinct = df.dropna(subset=[col]).drop_duplicates(["Year", col])
    counts = (
        distinct.groupby("Year")[col]
        .nunique()
        .rename_axis("Edition")
        .reset_index(name=col)
        .sort_values("Edition")
        .reset_index(drop=True)
    )
    return counts


def _most_successful(data: pd.DataFrame, top_n: int) -> pd.DataFrame:
    """Top athletes by medal count, identified by ID (not name).

    Team medals count per athlete here -- correct for individual honours.
    Ties are broken alphabetically so the cutoff is deterministic.
    """
    medals = data.dropna(subset=["Medal"]).copy()
    counts = (
        medals.groupby("ID")
        .size()
        .rename("Medals")
        .reset_index()
    )
    # One representative row per athlete for name/region/sport display.
    # Prefer medal rows so Sport reflects a sport they actually medalled in.
    medals["_rank"] = medals["Medal"].map(_MEDAL_RANK)
    representative = (
        medals.sort_values(["ID", "_rank", "Year"])
        .drop_duplicates("ID")[["ID", "Name", "Sport", "region"]]
    )
    table = counts.merge(representative, on="ID", how="left")
    table = table.sort_values(
        by=["Medals", "Name"], ascending=[False, True]
    ).head(top_n)
    table = table[["Name", "Medals", "Sport", "region"]].reset_index(drop=True)
    table.index = table.index + 1  # 1-based rank
    table.index.name = "Rank"
    return table


def most_successful_ath(data: pd.DataFrame, sport: str) -> pd.DataFrame:
    """Top 15 athletes by medal count, overall or within one sport."""
    if sport == "Overall":
        return _most_successful(data, top_n=15)
    return _most_successful(data[data["Sport"] == sport], top_n=15)


def most_successful_countrywise(data: pd.DataFrame, country: str) -> pd.DataFrame:
    """Top 10 athletes of one country by medal count."""
    return _most_successful(data[data["region"] == country], top_n=10)


def year_wise_medal_tally(data: pd.DataFrame, country: str) -> pd.DataFrame:
    """One country's total medals per edition, zeros included.

    Reindexed to every edition in the dataset so gaps (boycotts, years
    the country did not compete or won nothing) are visible as zeros
    instead of the line jumping across missing years.
    """
    results = _team_medal_results(data)
    all_years = sorted(data["Year"].dropna().unique().tolist())
    country_results = results[results["region"] == country]
    tally = (
        country_results.groupby("Year")["Medal"]
        .count()
        .reindex(all_years, fill_value=0)
        .rename_axis("Year")
        .reset_index(name="Medal")
    )
    tally["Medal"] = tally["Medal"].astype(int)
    return tally


def country_event_heatmap(df: pd.DataFrame, country: str) -> pd.DataFrame:
    """Sport x year medal-count pivot for one country.

    Columns cover *all* editions (zero-filled); rows are the sports the
    country has medalled in, ordered by total medals descending.
    """
    results = _team_medal_results(df)
    all_years = sorted(df["Year"].dropna().unique().tolist())
    country_results = results[results["region"] == country]
    if country_results.empty:
        return pd.DataFrame(columns=all_years)
    pivot = country_results.pivot_table(
        index="Sport", columns="Year", values="Medal", aggfunc="count"
    ).fillna(0)
    pivot = pivot.reindex(columns=all_years, fill_value=0).astype(int)
    pivot = pivot.loc[pivot.sum(axis=1).sort_values(ascending=False).index]
    return pivot


def weight_v_height(df: pd.DataFrame, sport: str) -> pd.DataFrame:
    """One row per athlete per sport for the height/weight scatter.

    Rows with recorded height and weight are preferred, and each
    athlete's best medal in that sport is kept for colouring. The input
    dataframe is not mutated.
    """
    data = df.copy()
    if sport != "Overall":
        data = data[data["Sport"] == sport]
    data["_has_measurements"] = data["Height"].notna() & data["Weight"].notna()
    data["_rank"] = data["Medal"].map(_MEDAL_RANK).fillna(3)
    data = data.sort_values(
        ["ID", "Sport", "_has_measurements", "_rank"],
        ascending=[True, True, False, True],
    )
    athletes = data.drop_duplicates(subset=["ID", "Sport"]).copy()
    athletes["Medal"] = athletes["Medal"].fillna("No Medal")
    return athletes.drop(columns=["_has_measurements", "_rank"])


def men_vs_women(df: pd.DataFrame) -> pd.DataFrame:
    """Male/female athlete counts per edition (distinct athlete IDs).

    Uses athlete-editions -- one row per (Year, ID) -- so repeat
    Olympians are counted in every Games they attended. (The original
    name-based deduplication counted each athlete only once, badly
    undercounting later editions: 2016 showed 3,209 women instead of
    the correct 5,034.)
    """
    athlete_editions = df.drop_duplicates(subset=["Year", "ID"])
    counts = (
        athlete_editions.groupby(["Year", "Sex"])["ID"]
        .nunique()
        .unstack(fill_value=0)
        .rename(columns={"M": "Male", "F": "Female"})
        .reset_index()
    )
    for column in ["Male", "Female"]:
        if column not in counts.columns:
            counts[column] = 0
    counts["Male"] = counts["Male"].astype(int)
    counts["Female"] = counts["Female"].astype(int)
    return counts[["Year", "Male", "Female"]].sort_values("Year").reset_index(drop=True)


def age_by_medal(df: pd.DataFrame) -> dict:
    """Age arrays for all athletes and for each medal class.

    Based on athlete-editions (one row per Year+ID, keeping the best
    medal won that edition) so multi-Games athletes contribute one age
    per Games attended. Ages are heavily missing in early editions;
    callers should footnote that.
    """
    data = df.copy()
    data["_rank"] = data["Medal"].map(_MEDAL_RANK).fillna(3)
    editions = (
        data.sort_values(["Year", "ID", "_rank"])
        .drop_duplicates(subset=["Year", "ID"])
    )
    return {
        "Overall Age": editions["Age"].dropna(),
        "Gold Medalist": editions.loc[editions["Medal"] == "Gold", "Age"].dropna(),
        "Silver Medalist": editions.loc[editions["Medal"] == "Silver", "Age"].dropna(),
        "Bronze Medalist": editions.loc[editions["Medal"] == "Bronze", "Age"].dropna(),
    }


def gold_age_by_sport(df: pd.DataFrame, min_n: int = 30) -> pd.DataFrame:
    """Gold medallists' ages by sport, only for sports with enough data.

    Returns a tidy frame (Sport, Age) covering every sport with at
    least ``min_n`` gold-medallist athlete-editions with recorded age.
    Small-n sports are excluded rather than drawn as meaningless
    density curves. The sport list is derived from the data, not
    hardcoded.
    """
    data = df[df["Medal"] == "Gold"].dropna(subset=["Age"]).copy()
    editions = data.drop_duplicates(subset=["Year", "ID", "Sport"])
    counts = editions.groupby("Sport")["Age"].count()
    qualifying = counts[counts >= min_n].index
    result = editions[editions["Sport"].isin(qualifying)][["Sport", "Age"]].copy()
    order = (
        result.groupby("Sport")["Age"].median().sort_values().index.tolist()
    )
    result["Sport"] = pd.Categorical(result["Sport"], categories=order, ordered=True)
    return result.sort_values("Sport").reset_index(drop=True)


def summary_stats(df: pd.DataFrame) -> dict:
    """Headline counters for the Overall Analysis view.

    Labels matter: editions include the 1906 Intercalated Games, hosts
    are distinct cities, and sports/events are distinct names across
    the whole 1896-2016 history (not a single Games programme).
    """
    return {
        "editions": int(df["Year"].nunique()),
        "host_cities": int(df["City"].nunique()),
        "sports": int(df["Sport"].nunique()),
        "events": int(df["Event"].nunique()),
        "nations": int(df["region"].nunique(dropna=True)),
        "athletes": int(df["ID"].nunique()),
    }
