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
.
├── app_pages/
│   ├── driver_profile.py       Driver stats and finishing-position trend
│   ├── pit_wall.py             Pit-stop and tyre-stint leaderboards
│   ├── race_explorer.py        Race results, weather, and tyre strategy
│   ├── season_overview.py      Season KPIs, winners, and race summaries
│   └── team_comparison.py      Team performance and pit-stop comparison
├── data/
│   └── raw/                    OpenF1 JSON backups (generated, Git-ignored)
├── docs/
│   └── ER_DIAGRAM.md           Database relationship diagram
├── pitwall/
│   ├── config.py               MySQL configuration loader
│   ├── database.py             Shared SQLAlchemy engine and query helper
│   └── filters.py              Shared dashboard filter helper
├── scripts/
│   └── extract_openf1.py       Fetch, transform, and load 2025 season data
├── sql/
│   ├── analysis_queries.sql    Reusable analysis queries
│   └── schema.sql              MySQL schema, constraints, and indexes
├── .streamlit/
│   ├── config.toml             Theme and visual settings
│   ├── secrets.toml.example    MySQL credentials template
│   └── secrets.toml            Local credentials (not committed)
├── README.md
├── requirements.txt
└── streamlit_app.py            App entry point and shared navigation/filters
```

## Dashboard structure

The app uses Streamlit's multipage navigation. Global Grand Prix, team, and
tyre-compound filters live in the sidebar and are shared across pages.

| Page | Purpose |
| --- | --- |
| Season overview | Season KPIs, race winners, fastest pit stops, and hottest races |
| Race explorer | Finishing results, pit stops, weather, and compound-colored stints |
| Driver profile | Wins, podiums, DNFs, average position, and race-by-race trend |
| Team comparison | Podiums, top-10 finishes, DNFs, and team-colored comparisons |
| Pit wall leaderboards | Fastest stops, average crew time, longest stints, and race stop counts |

## Data flow

```text
OpenF1 API
    │ scripts/extract_openf1.py
    ├── raw JSON backups ──> data/raw/
    └── normalized season data ──> MySQL (f1_pit_wall)
                                      │ pitwall/database.py
                                      └── Streamlit pages in app_pages/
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

For Streamlit Community Cloud, add the same `[mysql]` values under the app's
**Settings > Secrets** instead of uploading `secrets.toml`. The database host
must be reachable from the public Streamlit Cloud runtime; `localhost` refers
to the app container, not your personal computer.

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
