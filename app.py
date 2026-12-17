"""Olympics In-Depth Analysis -- Streamlit entry point.

Four views over the Kaggle "120 Years of Olympic History" dataset
(Summer Games, Athens 1896 to Rio 2016):

1. Medal Tally        -- filterable by year and/or country
2. Overall Analysis   -- headline counters, participation trends, heatmap
3. Country-wise       -- one country's medals over time and by sport
4. Athlete-wise       -- age, height/weight, men vs women participation

Run from the repository root:

    streamlit run app.py

Data files are resolved relative to this file (``Dataset/`` next to
``app.py``), so the working directory does not matter.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import plotly.express as px
import seaborn as sns
import streamlit as st

import helper
import preprocessor

BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "Dataset"
# The committed copy is compressed because the raw CSV is ~40 MB, above
# GitHub's 25 MB web-upload limit. pandas reads .csv.gz and .zip directly,
# so no manual extraction is needed. A raw CSV is also accepted locally.
ATHLETE_EVENTS_CANDIDATES = (
    DATASET_DIR / "athlete_events.csv.gz",
    DATASET_DIR / "athlete_events.zip",
    DATASET_DIR / "athlete_events.csv",
)
NOC_REGIONS = DATASET_DIR / "noc_regions.csv"


def find_athlete_events() -> Path | None:
    """Return the first available athlete-events file, if any."""
    return next((path for path in ATHLETE_EVENTS_CANDIDATES if path.exists()), None)

REGION_NOTE = (
    "Region totals aggregate historical teams via the dataset's NOC mapping "
    "(e.g. Russia = USSR + Unified Team + Russia; Germany = East + West + "
    "unified Germany), so they differ from official IOC country tables. "
    "Team-event medals count once per team, not once per squad member."
)

MISSINGNESS_NOTE = (
    "Note: age, height and weight are far more complete in recent editions "
    "(height is missing for ~88% of 1896 rows vs ~1% in 2016), so long-run "
    "demographic comparisons partly reflect recording practices."
)


@st.cache_data(show_spinner="Loading Olympic history...")
def load_data(athlete_events_path: str) -> pd.DataFrame:
    athlete_data = pd.read_csv(athlete_events_path)
    region_data = pd.read_csv(NOC_REGIONS)
    return preprocessor.preprocess(athlete_data, region_data)


def require_dataset() -> pd.DataFrame:
    athlete_events = find_athlete_events()
    missing = []
    if athlete_events is None:
        missing.append(
            "one of athlete_events.csv.gz / athlete_events.zip / "
            "athlete_events.csv"
        )
    if not NOC_REGIONS.exists():
        missing.append(NOC_REGIONS.name)

    if missing:
        st.error(
            "Dataset files not found: "
            + ", ".join(missing)
            + f"\n\nExpected them in `{DATASET_DIR}`. The repository should "
            "contain `Dataset/noc_regions.csv` plus a compressed "
            "`Dataset/athlete_events.zip` (or `.csv.gz`). If you downloaded "
            "the raw files from the Kaggle dataset '120 Years of Olympic "
            "History: Athletes and Results' "
            "(https://www.kaggle.com/datasets/heesoo37/"
            "120-years-of-olympic-history-athletes-and-results), place them "
            "in the `Dataset/` folder next to `app.py` and rerun. "
            "See `scripts/download_data.py` for guided setup."
        )
        st.stop()
    return load_data(str(athlete_events))


df = require_dataset()

st.sidebar.title("Olympics Analysis")
st.sidebar.caption("Summer Games, Athens 1896 - Rio 2016")
user_menu = st.sidebar.radio(
    "Select an option",
    ("Medal Tally", "Overall Analysis", "Country-wise Analysis",
     "Athlete-wise Analysis"),
)

# ---------------------------------------------------------------- Medal Tally
if user_menu == "Medal Tally":
    st.sidebar.header("Medal Tally")
    st.header("Medal Tally")

    years, countries = helper.country_year_list(df)
    selected_year = st.sidebar.selectbox("Select Year", years)
    selected_country = st.sidebar.selectbox("Select Country", countries)

    medal_tally = helper.fetch_medal_tally(df, selected_year, selected_country)

    if selected_year == "Overall" and selected_country == "Overall":
        st.title("Overall Tally")
    elif selected_year != "Overall" and selected_country == "Overall":
        st.title(f"Medal Tally in {selected_year} Olympics")
    elif selected_year == "Overall" and selected_country != "Overall":
        st.title(f"{selected_country} overall performance")
    else:
        st.title(f"{selected_country} performance in {selected_year} Olympics")

    st.table(medal_tally)
    st.caption(REGION_NOTE)

# ------------------------------------------------------------- Overall Analysis
elif user_menu == "Overall Analysis":
    stats = helper.summary_stats(df)

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Editions (incl. 1906 Intercalated)", stats["editions"])
    with col2:
        st.metric("Host cities", stats["host_cities"])
    with col3:
        st.metric("Sports (all history)", stats["sports"])

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Events (all history)", stats["events"])
    with col2:
        st.metric("Nations / regions", stats["nations"])
    with col3:
        st.metric("Athletes (distinct IDs)", f"{stats['athletes']:,}")

    st.caption(
        "Sports and events count distinct names across 1896-2016; a single "
        "recent Games has far fewer (Rio 2016: 34 sports, 306 events)."
    )

    nations_overtime = helper.data_overtime(df, "region")
    fig = px.line(nations_overtime, x="Edition", y="region",
                  labels={"region": "Participating nations"})
    st.title("Participating nations over the years")
    st.plotly_chart(fig)

    events_overtime = helper.data_overtime(df, "Event")
    fig = px.line(events_overtime, x="Edition", y="Event",
                  labels={"Event": "Events"})
    st.title("Events over the years")
    st.plotly_chart(fig)

    athletes_overtime = helper.data_overtime(df, "ID")
    fig = px.line(athletes_overtime, x="Edition", y="ID",
                  labels={"ID": "Athletes"})
    st.title("Athletes over the years")
    st.plotly_chart(fig)

    st.title("Number of events over time (every sport)")
    events_by_sport = (
        df.drop_duplicates(["Year", "Sport", "Event"])
        .pivot_table(index="Sport", columns="Year", values="Event",
                     aggfunc="count")
        .fillna(0)
        .astype(int)
    )
    fig, ax = plt.subplots(figsize=(16, 12))
    sns.heatmap(events_by_sport, annot=True, fmt="d", ax=ax)
    st.pyplot(fig)
    plt.close(fig)

    st.title("Most successful athletes")
    sport_list = ["Overall"] + sorted(df["Sport"].unique().tolist())
    selected_sport = st.selectbox("Select a sport", sport_list)
    st.table(helper.most_successful_ath(df, selected_sport))
    st.caption("Ranked by total medals (team medals count per athlete).")

# ---------------------------------------------------------- Country-wise Analysis
elif user_menu == "Country-wise Analysis":
    st.sidebar.title("Country-wise Analysis")

    country_list = sorted(df["region"].dropna().unique().tolist())
    selected_country = st.sidebar.selectbox("Select a country", country_list)

    country_df = helper.year_wise_medal_tally(df, selected_country)
    fig = px.line(country_df, x="Year", y="Medal",
                  labels={"Medal": "Total medals"})
    st.title(f"{selected_country} medal tally over the years")
    st.plotly_chart(fig)
    st.caption(
        "Every edition is shown; zero means no medals (or no participation) "
        "that year. " + REGION_NOTE
    )

    st.title(f"{selected_country} excels in the following sports")
    pt = helper.country_event_heatmap(df, selected_country)
    if pt.empty or pt.to_numpy().sum() == 0:
        st.info(f"{selected_country} has no medals in this dataset.")
    else:
        fig, ax = plt.subplots(figsize=(16, max(4, 0.45 * len(pt))))
        sns.heatmap(pt, annot=True, fmt="d", ax=ax)
        st.pyplot(fig)
        plt.close(fig)

    st.title(f"Top 10 athletes of {selected_country}")
    st.table(helper.most_successful_countrywise(df, selected_country))

# ---------------------------------------------------------- Athlete-wise Analysis
elif user_menu == "Athlete-wise Analysis":
    st.title("Distribution of age")
    ages = helper.age_by_medal(df)
    age_frame = pd.concat(
        [series.rename("Age").to_frame().assign(Group=label)
         for label, series in ages.items()],
        ignore_index=True,
    )
    fig = px.histogram(
        age_frame, x="Age", color="Group", histnorm="probability density",
        barmode="overlay", opacity=0.55, nbins=60,
        labels={"Age": "Age (years)"},
    )
    fig.update_layout(width=1000, height=600)
    st.plotly_chart(fig)
    st.caption(
        "One record per athlete per Games attended. " + MISSINGNESS_NOTE
    )

    st.title("Gold medallists' age by sport")
    gold_ages = helper.gold_age_by_sport(df, min_n=30)
    fig = px.box(
        gold_ages, x="Age", y="Sport", points=False,
        labels={"Age": "Age of gold medallists (years)"},
    )
    fig.update_layout(width=1000, height=max(500, 22 * gold_ages["Sport"].nunique()))
    st.plotly_chart(fig)
    st.caption(
        "Only sports with at least 30 gold-medallist records with known age "
        "are shown, ordered by median age."
    )

    sport_list = ["Overall"] + sorted(df["Sport"].unique().tolist())
    st.title("Height vs weight")
    selected_sport = st.selectbox("Select a sport", sport_list)
    temp_df = helper.weight_v_height(df, selected_sport)
    plot_df = temp_df.dropna(subset=["Height", "Weight"])
    if len(plot_df) > 15000:
        plot_df = plot_df.sample(15000, random_state=42)
        st.caption("Showing a random sample of 15,000 athletes for readability.")
    fig, ax = plt.subplots(figsize=(10, 7))
    sns.scatterplot(
        data=plot_df, x="Height", y="Weight",
        hue="Medal", style="Sex", s=35, alpha=0.6, ax=ax,
    )
    ax.set_xlabel("Height (cm)")
    ax.set_ylabel("Weight (kg)")
    st.pyplot(fig)
    plt.close(fig)
    st.caption(MISSINGNESS_NOTE)

    st.title("Men vs women participation over the years")
    final = helper.men_vs_women(df)
    fig = px.line(final, x="Year", y=["Male", "Female"],
                  labels={"value": "Athletes", "variable": "Sex"})
    fig.update_layout(width=1000, height=600)
    st.plotly_chart(fig)
    st.caption(
        "Distinct athletes per edition; repeat Olympians count in every "
        "Games they attended."
    )
