import altair as alt
import pandas as pd
import streamlit as st

from pitwall.database import query
from pitwall.filters import selected_filter

st.header("Team comparison", icon=":material/groups:")
team_stats = query(
    """
    SELECT t.team_name, t.team_colour,
           SUM(CASE WHEN rr.position BETWEEN 1 AND 3 THEN 1 ELSE 0 END) AS podiums,
           SUM(CASE WHEN rr.position BETWEEN 1 AND 10 THEN 1 ELSE 0 END) AS points_finishes,
           SUM(CASE WHEN rr.dnf=1 THEN 1 ELSE 0 END) AS dnfs,
           AVG(pit.average_stop) AS average_pit_seconds
    FROM teams t
    JOIN race_results rr ON rr.team_name=t.team_name
    JOIN sessions s ON s.session_key=rr.session_key AND s.session_name='Race'
    LEFT JOIN (
        SELECT session_key, driver_number, AVG(stop_duration) AS average_stop
        FROM pit_stops
        WHERE stop_duration IS NOT NULL
        GROUP BY session_key, driver_number
    ) pit ON pit.session_key=rr.session_key AND pit.driver_number=rr.driver_number
    GROUP BY t.team_name, t.team_colour
    ORDER BY podiums DESC, points_finishes DESC
    """
)
team_name = selected_filter("selected_team", "All teams")
if team_name:
    team_stats = team_stats[team_stats["team_name"] == team_name]

st.dataframe(
    team_stats,
    hide_index=True,
    alt="Team podium, points-finishing, DNF, and average pit-stop comparison",
    column_config={
        "average_pit_seconds": st.column_config.NumberColumn(
            "Average pit stop (s)", format="%.3f"
        )
    },
)

if not team_stats.empty:
    chart_data = team_stats.melt(
        id_vars=["team_name", "team_colour"],
        value_vars=["podiums", "points_finishes", "dnfs"],
        var_name="Metric",
        value_name="Count",
    )
    team_colours = {
        row["team_name"]: f"#{row['team_colour']}"
        if pd.notna(row["team_colour"]) and str(row["team_colour"]).strip()
        else "#A0A0A0"
        for _, row in team_stats.iterrows()
    }
    team_scale = alt.Scale(
        domain=list(team_colours),
        range=list(team_colours.values()),
    )
    chart = alt.Chart(chart_data).mark_bar().encode(
        x=alt.X("team_name:N", title="Team"),
        y=alt.Y("Count:Q"),
        color=alt.Color("team_name:N", title="Team", scale=team_scale),
        column=alt.Column("Metric:N", header=alt.Header(title=None)),
        tooltip=["team_name", "Metric", "Count"],
    )
    st.altair_chart(chart, alt="Podium, points, and DNF counts by team")
