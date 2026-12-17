# Olympics In-Depth Analysis

An interactive Streamlit dashboard for exploring Summer Olympic history from **Athens 1896 to Rio 2016**. The app turns the Kaggle *120 Years of Olympic History: Athletes and Results* dataset into four linked views: a filterable medal tally, overall participation trends, country-wise performance, and athlete demographics.

The analysis was developed first in a Jupyter notebook and then refactored into a small three-module Streamlit application: `app.py` for the interface, `preprocessor.py` for data preparation, and `helper.py` for the aggregation logic behind every table and chart. Counting is identity-correct throughout: athletes are tracked by ID, participation is counted per athlete-edition, and team medals count once per team.

![Medal tally view](https://github.com/user-attachments/assets/e59bb1ab-8b01-48fc-93a6-781db9c69bec)

<!-- TODO: add live demo link once deployed (e.g. Streamlit Community Cloud) -->

## Key findings from the data

These figures were computed from the dataset using the Summer-only filtering, region patching, and team-medal deduplication described in the methodology section below.

- **Scale of the dataset:** 271,116 athlete-event rows across both seasons; after keeping Summer Games only, merging region names, and removing 1,385 exact duplicate rows, the app works with **221,167 rows**, covering **29 editions** (including the 1906 Intercalated Games), **23 host cities**, **52 sports**, **651 distinct event names**, and **116,776 distinct athlete IDs**.
- **The Games grew enormously:** participating regions rose from **12 in 1896 to over 200 in 2016**, events from **43 to 306**, and athletes from **176 to 11,179** (distinct athlete IDs per edition).
- **Women's participation transformed:** women were **1.9%** of athletes in 1900 (23 of 1,224), **9.6%** in 1928, **21.4%** in 1980, and **45.0%** in 2016 (5,034 of 11,179). There were no women competitors in 1896.
- **All-time medal table (by mapped region):** the USA leads with **1,035 gold, 802 silver, 708 bronze (2,545 total)**, followed by Russia (592/498/487) and Germany (444/457/491). These region totals aggregate historical teams — for example, "Russia" combines the USSR, Unified Team, and Russia, and "Germany" combines East Germany, West Germany, Saar, and unified Germany — so they are not directly comparable to official IOC country tables.
- **India's record in this dataset:** **9 gold, 7 silver, 12 bronze (28 total)** through Rio 2016, with field hockey contributing 11 of the 28 medals. India's best single edition here is London 2012 with 6 medals.
- **Singapore's medals are included:** the source mapping file is missing the modern `SGP` code, which silently dropped Singapore's 5 medal results (including its Rio 2016 swimming gold); the preprocessor patches this and other missing codes.
- **Where the USA wins:** athletics (816 deduplicated medals) and swimming (550) together account for more than half of all US medals in the dataset.
- **Most decorated athlete:** Michael Phelps with **28 medals**, ahead of Larisa Latynina (18) and Nikolai Andrianov (15).
- **Medallists are slightly older than the average competitor:** across athlete-event rows, median age is **25 for gold, silver, and bronze medallists** versus **24 for non-medallists**.
- **Age profiles differ sharply by sport:** gold medallists' mean age is lowest in rhythmic gymnastics (about 18) and swimming (about 21), and highest in the discontinued art competitions (about 41), sailing (about 32), and shooting (about 33).
- **Body profiles differ by sport:** median height/weight for basketball players is 195 cm / 90 kg (men) and 183 cm / 73 kg (women), versus 168 cm / 63.5 kg (men) and 157 cm / 48 kg (women) in gymnastics.
- **The programme expanded from 9 sports and 43 events in 1896 to 34 sports and 306 events in 2016**, with athletics (47 events) and swimming (34) the largest programmes in Rio.

## The four views

### 1. Medal Tally

Two sidebar dropdowns — **year** (Overall or a specific edition) and **country** (Overall or a specific region) — produce four table types:

- Overall + Overall: all-time tally for every medal-winning region, sorted by gold, then silver, then bronze.
- Year + Overall: tally for that edition.
- Overall + country: that country's tally broken down by year, including editions where it won nothing (shown as zeros).
- Year + country: that country's tally in that edition.

Each table shows gold, silver, bronze, and total. Team-event medals are counted **once per team**, not once per squad member (see methodology). A caption under the table discloses the historical-region aggregation.

![USA performance over time](https://github.com/user-attachments/assets/d48c8b85-a1e3-4be7-b03b-5b2849323dba)

### 2. Overall Analysis

- Six headline counters with precise labels: editions (including 1906), host cities, sports and events across all history, nations/regions, and athletes by distinct ID.
- Three Plotly line charts showing participating nations, number of events, and number of athletes per edition.
- A sport × edition Seaborn heatmap of how many events each sport had at each Games — useful for spotting discontinued sports (tug-of-war, art competitions, polo) and late additions (triathlon, rugby sevens, beach volleyball).
- **Most successful athletes:** top 15 by total medal count, filterable by sport, identified by athlete ID so same-named athletes are never merged.

![Participating nations over the years](https://github.com/user-attachments/assets/0b5407e5-365f-4829-b527-289aa330ee35)

![Events per sport over time heatmap](https://github.com/user-attachments/assets/612b8d61-77f0-4a5f-b80a-7fae26dd8826)

### 3. Country-wise Analysis

Pick a country in the sidebar to see:

- A line chart of its total medals per edition, with every edition shown — medal-less years and boycotts appear as zeros rather than gaps.
- A sport × year heatmap of where its medals came from, spanning all editions — for example, India's heatmap is dominated by hockey golds from 1928–1980.
- Its top 10 most decorated athletes.

![Country medal tally over the years](https://github.com/user-attachments/assets/4ce215dc-1c56-44c7-912a-3f98baf69815)

### 4. Athlete-wise Analysis

- **Age distribution:** overlaid density histograms comparing all athletes with gold, silver, and bronze medallists, based on one record per athlete per Games attended.
- **Gold medallists' age by sport:** box plots for every sport with at least 30 gold-medallist records with known age (derived from the data, not a hardcoded list), ordered by median age.
- **Height vs weight:** Seaborn scatter plot coloured by best medal and shaped by sex, filterable by sport, one point per athlete per sport.
- **Men vs women participation:** line chart of distinct male and female athletes per edition; repeat Olympians count in every Games they attended.

![Age distribution of medallists](https://github.com/user-attachments/assets/8c935e8e-8c7a-4084-b4a4-dbf03bf12255)

![Men vs women participation over the years](https://github.com/user-attachments/assets/f4889086-d39f-4f22-8c2e-6fae6a87f2ac)

## Dataset

Source: [120 Years of Olympic History: Athletes and Results](https://www.kaggle.com/datasets/heesoo37/120-years-of-olympic-history-athletes-and-results) on Kaggle. The dataset is included in this repository so the app runs from a fresh clone: `Dataset/noc_regions.csv` is committed directly, while the athlete-events table is committed compressed as `Dataset/athlete_events.zip` (the raw CSV is ~40 MB, above GitHub's 25 MB web-upload limit). pandas reads the compressed file directly, so there is nothing to extract. The app also accepts `athlete_events.csv.gz` or a raw `athlete_events.csv` in `Dataset/` for local use. `scripts/download_data.py` checks the setup and explains how to restore the files from Kaggle if they are ever missing.

**`athlete_events.csv`** (stored compressed as `athlete_events.zip`) — 271,116 rows × 15 columns. Each row is one athlete competing in one event:

| Column | Meaning |
|---|---|
| `ID` | Athlete identifier |
| `Name`, `Sex` | Athlete name and sex (M/F) |
| `Age`, `Height`, `Weight` | Age (years), height (cm), weight (kg); frequently missing in early editions |
| `Team`, `NOC` | Team name and National Olympic Committee code |
| `Games`, `Year`, `Season`, `City` | Edition, year, Summer/Winter, host city |
| `Sport`, `Event` | Sport and specific event |
| `Medal` | Gold, Silver, Bronze, or empty |

**`noc_regions.csv`** — mapping of NOC codes to region names used for country-level aggregation.

## Methodology

`preprocessor.preprocess()` prepares the data in four steps:

1. **Summer only:** rows with `Season == 'Summer'` are kept (222,552 of 271,116 rows).
2. **Region merge with patching:** `noc_regions.csv` is left-joined on `NOC` to add a `region` column. Four codes present in the athlete data are missing from the mapping file — `SGP` (Singapore), `ROT` (Refugee Olympic Team), `TUV` (Tuvalu), and `UNK` (Unknown) — and are patched in code. Without this, 370 rows (including Singapore's five medal results) would silently vanish from country tallies.
3. **Exact deduplication:** 1,385 fully duplicated rows are dropped, leaving 221,167 rows.
4. **Medal one-hot encoding:** `Gold`, `Silver`, and `Bronze` integer indicator columns are added so tallies are simple group-by sums.

**Counting team medals once.** In the raw data every squad member of a winning team has a medal row — summing them directly gives the USA 2,472 golds, roughly double the real figure. The helper functions therefore drop duplicates on `(Team, NOC, Games, Year, City, Sport, Event, Medal)` before aggregating, collapsing each team result to a single medal. This reduces 34,077 athlete-level medal rows to 16,074 team/event-level medal results, all of which are accounted for in the overall tally. The approach was validated against India's known tally (28 medals).

**Athlete identity by ID.** Athletes are identified by the `ID` column everywhere — 564 names in the dataset belong to more than one athlete, so name-based deduplication both merges different people and counts repeat Olympians only once. Participation and demographic views use athlete-editions (one row per athlete per Games).

**Known counting caveats:**

- Region aggregation merges historical teams (USSR/Unified Team/Russia; East/West Germany; Bohemia/Czechoslovakia/Czech Republic; Yugoslavia/Serbia and Montenegro/Serbia), so all-time totals differ from official IOC tables. This is disclosed in the app UI.
- The team-medal deduplication key also collapses rare same-team ties in individual events (two athletes from one country sharing a medal in one event count once).
- Mixed-nationality teams from the early Games are credited to the single region their NOC maps to.
- Missing data is heavily era-dependent: height is missing for 88% of 1896 rows but only about 1% of 2016 rows, so demographic comparisons across eras reflect recording practices as well as athletes. The app footnotes this on the demographic charts.

## Repository structure

```text
Olympics-In-depth-Analysis-App/
├── app.py                  # Streamlit entry point: sidebar navigation + 4 views
├── preprocessor.py         # preprocess(): Summer filter, region merge + patch, dedup, medal indicators
├── helper.py               # Aggregation logic for every table and chart
├── requirements.txt        # Pinned-compatible dependencies
├── Dataset/                # Included dataset (athlete table compressed)
│   ├── athlete_events.zip  # Contains athlete_events.csv; pandas reads it directly
│   └── noc_regions.csv
├── scripts/
│   ├── download_data.py    # Checks dataset setup / restoration guidance
│   └── verify.py           # Checks logic against known-correct dataset values
└── tests/
    └── test_helper.py      # Unit tests on synthetic edge-case data
```

### `helper.py` functions

| Function | What it computes |
|---|---|
| `country_year_list` | Sorted year and country options (with "Overall") for the medal-tally dropdowns |
| `fetch_medal_tally` | Medal table for any year/country combination, team-deduplicated, gold/silver/bronze sorted |
| `data_overtime` | Distinct count of a column (regions, events, athlete IDs) per edition |
| `most_successful_ath` | Top 15 athletes by medal count, overall or within a sport, by athlete ID |
| `year_wise_medal_tally` | One country's total medals per edition, all editions incl. zeros |
| `country_event_heatmap` | Sport × year medal-count pivot for one country, all editions |
| `most_successful_countrywise` | One country's top 10 athletes by medal count |
| `weight_v_height` | One row per athlete per sport for the height/weight scatter |
| `men_vs_women` | Distinct male/female athletes per edition |
| `age_by_medal` | Age arrays overall and by medal class (athlete-editions) |
| `gold_age_by_sport` | Gold medallists' ages by sport, minimum-n guarded |
| `summary_stats` | Headline counters with precise definitions |

## Setup and running

Requirements: Python 3.10+.

```bash
git clone https://github.com/MilindPruthi09/Olympics-In-depth-Analysis-App.git
cd Olympics-In-depth-Analysis-App
pip install -r requirements.txt
python scripts/download_data.py   # confirms Dataset/ is complete
streamlit run app.py
```

Data paths are resolved relative to `app.py`, so the app runs from any working directory. Loading and preprocessing are cached with `st.cache_data`, so filtering stays fast after the first load.

Verify the counting logic against the real dataset:

```bash
python scripts/verify.py        # asserts known values, e.g. India = 28, 2016 women = 5,034
python tests/test_helper.py     # synthetic unit tests, no dataset needed
```

## Limitations

- Data ends at Rio 2016; Tokyo 2020 and Paris 2024 are not included.
- The athlete-events table is stored compressed (`athlete_events.zip`) because the raw CSV is ~40 MB; pandas reads it directly, so no extraction step is needed.
- Demographic fields (age, height, weight) are far more complete in recent editions, which biases long-run comparisons; the app footnotes this.
- Region totals aggregate historical teams and are not official IOC country tables.

## Future work

- Add Tokyo 2020 and Paris 2024 data and a Winter Games toggle.
- Per-capita and per-GDP medal efficiency views, and host-nation advantage analysis.
- Deploy a public demo on Streamlit Community Cloud.

## Author

Milind Pruthi — [GitHub](https://github.com/MilindPruthi09) · [LinkedIn](https://www.linkedin.com/in/milind-pruthi-5a0944216/)
