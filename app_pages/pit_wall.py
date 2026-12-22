import streamlit as st

from pitwall.database import query
from pitwall.filters import selected_filter

st.header("Pit wall leaderboards", icon=":material/tire_repair:")
team_name = selected_filter("selected_team", "All teams")
race_name = selected_filter("selected_race", "All races")
compound = selected_filter("selected_compound", "All compounds")

fastest = query(
    """
    SELECT d.full_name AS Driver, rr.team_name AS Team,
           m.meeting_name AS Grand_Prix, p.stop_duration AS Seconds
    FROM pit_stops p
    JOIN sessions s ON s.session_key=p.session_key
    JOIN meetings m ON m.meeting_key=s.meeting_key
    JOIN drivers d ON d.driver_number=p.driver_number
    LEFT JOIN race_results rr
      ON rr.session_key=p.session_key AND rr.driver_number=p.driver_number
    WHERE p.stop_duration IS NOT NULL
    ORDER BY p.stop_duration
    LIMIT 100
    """
)
if team_name:
    fastest = fastest[fastest["Team"] == team_name]
if race_name:
    fastest = fastest[fastest["Grand_Prix"] == race_name]

longest_stints = query(
    """
    SELECT d.full_name AS Driver, st.compound, m.meeting_name AS Grand_Prix,
           st.lap_end - st.lap_start + 1 AS Stint_laps
    FROM stints st
    JOIN drivers d ON d.driver_number=st.driver_number
    JOIN sessions s ON s.session_key=st.session_key
    JOIN meetings m ON m.meeting_key=s.meeting_key
    WHERE st.lap_start IS NOT NULL AND st.lap_end IS NOT NULL
    ORDER BY Stint_laps DESC
    LIMIT 100
    """
)
if team_name:
    team_drivers = query(
        """
        SELECT DISTINCT driver_number FROM race_results
        WHERE team_name=:team_name
        """,
        {"team_name": team_name},
    )["driver_number"].tolist()
    driver_numbers = query(
        "SELECT driver_number, full_name FROM drivers"
    )
    allowed_names = driver_numbers[
        driver_numbers["driver_number"].isin(team_drivers)
    ]["full_name"].tolist()
    longest_stints = longest_stints[
        longest_stints["Driver"].isin(allowed_names)
    ]
if race_name:
    longest_stints = longest_stints[longest_stints["Grand_Prix"] == race_name]
if compound:
    longest_stints = longest_stints[longest_stints["compound"] == compound]

left, right = st.columns(2)
with left:
    with st.container(border=True):
        st.subheader("Fastest pit stops")
        st.dataframe(
            fastest.head(10),
            hide_index=True,
            alt="Ten fastest pit stops matching the selected filters",
            column_config={
                "Seconds": st.column_config.NumberColumn(format="%.3f")
            },
        )

with right:
    crew = query(
        """
        SELECT rr.team_name AS Team, AVG(p.stop_duration) AS Average_seconds,
               COUNT(*) AS Stops
        FROM pit_stops p
        JOIN race_results rr
          ON rr.session_key=p.session_key AND rr.driver_number=p.driver_number
        WHERE p.stop_duration IS NOT NULL
        GROUP BY rr.team_name
        ORDER BY Average_seconds
        """
    )
    if team_name:
        crew = crew[crew["Team"] == team_name]
    with st.container(border=True):
        st.subheader("Average crew time")
        st.dataframe(
            crew,
            hide_index=True,
            alt="Average pit crew stop time by team",
            column_config={
                "Average_seconds": st.column_config.NumberColumn(
                    "Average seconds", format="%.3f"
                )
            },
        )

st.subheader("Longest stints")
st.dataframe(
    longest_stints.head(10),
    hide_index=True,
    alt="Ten longest tyre stints matching the selected filters",
)

st.subheader("Pit stops by race")
pit_counts = query(
    """
    SELECT m.meeting_name AS Grand_Prix, COUNT(p.pit_id) AS Pit_stops
    FROM meetings m
    JOIN sessions s ON s.meeting_key=m.meeting_key AND s.session_name='Race'
    LEFT JOIN pit_stops p ON p.session_key=s.session_key
    GROUP BY m.meeting_name, m.date_start
    ORDER BY Pit_stops DESC
    """
)
if race_name:
    pit_counts = pit_counts[pit_counts["Grand_Prix"] == race_name]
st.dataframe(
    pit_counts,
    hide_index=True,
    alt="Pit stop totals by Grand Prix",
)
