# F1 Pit Wall Analytics

An end-to-end 2025 Formula 1 race strategy dashboard built with Python, MySQL,
OpenF1, Pandas, and Streamlit.

## Features

- Season KPIs, race winners, and pit-stop leaders
- Race-by-race results and weather summaries
- Compound-colored tyre stint charts
- Driver finishing trends and career-season metrics
- Team podium, points, DNF, and pit-crew comparisons

## Project structure

```text
app_pages/                 Streamlit views
pitwall/                   Shared database, configuration, and filter helpers
scripts/                   Data extraction and maintenance commands
sql/                       MySQL schema and analysis queries
docs/                      ER diagram and project documentation
data/raw/                  Raw OpenF1 JSON backup (created by extractor)
.streamlit/                Streamlit theme and local secrets
streamlit_app.py           Streamlit entry point
```

## Setup

Use Python 3.11 or newer.

```powershell
py -3 -m pip install -r requirements.txt
py -3 -m streamlit run streamlit_app.py
```

Set the connection values in `.streamlit/secrets.toml` using
`.streamlit/secrets.toml.example` as a template. Keep the actual secrets file
local; it is ignored by Git.

To collect or refresh the 2025 season data, run:

```powershell
py -3 -m scripts.extract_openf1
```

The script writes directly to MySQL and waits 2.1 seconds between OpenF1
requests to stay below the documented free-tier limit. A full refresh may take
several minutes.

It also saves a raw JSON response for each API request under `data/raw/`.
The raw backup directory is ignored by Git.

## SQL

`sql/schema.sql` contains the normalized MySQL schema and indexes.
`sql/analysis_queries.sql` contains repeatable analysis queries.
`docs/ER_DIAGRAM.md` documents the relationships between meetings, sessions,
drivers, teams, results, pit stops, stints, and weather.

## Database fallback

The dashboard reports a clear setup message if MySQL or the `f1_pit_wall`
database is unavailable. It never calls the OpenF1 API at runtime.
