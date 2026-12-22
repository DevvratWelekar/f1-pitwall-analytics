import altair as alt
import pandas as pd
import streamlit as st

from pitwall.database import query

st.header("Season overview", icon=":material/dashboard:")
st.caption("Headline performance indicators and race winners")

season = query(
    """
    SELECT
        (SELECT COUNT(*) FROM sessions WHERE session_name='Race'
         AND is_cancelled=0) AS races,
        (SELECT COUNT(DISTINCT rr.driver_number)
         FROM race_results rr JOIN sessions s ON s.session_key=rr.session_key
         WHERE s.session_name='Race' AND rr.position=1) AS winners,
        (SELECT COUNT(*) FROM pit_stops) AS pit_stops,
        (SELECT MIN(stop_duration) FROM pit_stops
         WHERE stop_duration IS NOT NULL) AS fastest
    """
).iloc[0]

metric_row = st.columns(4)
metrics = [
    ("Races", int(season["races"]), ":material/flag:", "Completed race sessions"),
    ("Race winners", int(season["winners"]), ":material/emoji_events:", "Unique winners"),
    ("Pit stops", int(season["pit_stops"]), ":material/tire_repair:", "Recorded stops"),
    (
        "Fastest stop",
        f"{float(season['fastest']):.3f}s" if pd.notna(season["fastest"]) else "N/A",
        ":material/speed:",
        "Season benchmark",
    ),
]
for column, (label, value, icon, description) in zip(metric_row, metrics):
    with column:
        with st.container(border=True, height="stretch"):
            st.markdown(f"{icon} **{label}**")
            st.metric(label=" ", value=value, label_visibility="collapsed")
            st.caption(description)

winners = query(
    """
    SELECT m.date_start AS date, m.meeting_name AS Grand_Prix,
           d.full_name AS Driver, rr.team_name AS Team
    FROM race_results rr
    JOIN sessions s ON s.session_key=rr.session_key
    JOIN meetings m ON m.meeting_key=s.meeting_key
    JOIN drivers d ON d.driver_number=rr.driver_number
    WHERE s.session_name='Race' AND rr.position=1
    ORDER BY m.date_start
    """
)

left, right = st.columns([1.35, 1])
with left:
    with st.container(border=True):
        st.subheader("Race winners", icon=":material/emoji_events:")
        winner_table = winners.copy()
        st.dataframe(
            winner_table,
            hide_index=True,
            column_config={
                "date": st.column_config.DatetimeColumn(
                    "Race date", format="MMM D"
                ),
                "Grand_Prix": st.column_config.TextColumn("Grand Prix"),
                "Team": st.column_config.TextColumn("Constructor"),
            },
            alt="2025 Formula 1 race winners in calendar order",
        )

with right:
    with st.container(border=True):
        st.subheader("Wins by driver", icon=":material/bar_chart:")
        win_counts = (
            winners.groupby("Driver", as_index=False)
            .size()
            .rename(columns={"size": "Wins"})
            .sort_values(["Wins", "Driver"], ascending=[False, True])
        )
        chart = alt.Chart(win_counts).mark_bar().encode(
            x=alt.X("Wins:Q"),
            y=alt.Y("Driver:N", sort="-x"),
            color=alt.value("#E10600"),
            tooltip=["Driver", "Wins"],
        )
        st.altair_chart(chart, alt="Race wins by driver")

st.space("small")

bottom_left, bottom_right = st.columns(2)
with bottom_left:
    with st.container(border=True):
        st.subheader("Fastest pit stops", icon=":material/timer:")
        fastest_stops = query(
            """
            SELECT d.full_name AS Driver, rr.team_name AS Team,
                   m.meeting_name AS Grand_Prix, p.stop_duration AS Seconds
            FROM pit_stops p
            JOIN sessions s ON s.session_key=p.session_key
            JOIN meetings m ON m.meeting_key=s.meeting_key
            JOIN drivers d ON d.driver_number=p.driver_number
            LEFT JOIN race_results rr
              ON rr.session_key=p.session_key
             AND rr.driver_number=p.driver_number
            WHERE p.stop_duration IS NOT NULL
            ORDER BY p.stop_duration
            LIMIT 5
            """
        )
        st.dataframe(
            fastest_stops,
            hide_index=True,
            column_config={
                "Seconds": st.column_config.NumberColumn(
                    "Seconds", format="%.3f"
                )
            },
            alt="Five fastest pit stops of the 2025 season",
        )

with bottom_right:
    with st.container(border=True):
        st.subheader("Hottest races", icon=":material/device_thermostat:")
        hottest_races = query(
            """
            SELECT m.meeting_name AS Grand_Prix,
                   w.avg_track_temp AS Average_track_C,
                   w.max_track_temp AS Maximum_track_C
            FROM race_weather w
            JOIN sessions s ON s.session_key=w.session_key
            JOIN meetings m ON m.meeting_key=s.meeting_key
            ORDER BY w.avg_track_temp DESC
            LIMIT 5
            """
        )
        st.dataframe(
            hottest_races,
            hide_index=True,
            column_config={
                "Average_track_C": st.column_config.NumberColumn(
                    "Average °C", format="%.1f"
                ),
                "Maximum_track_C": st.column_config.NumberColumn(
                    "Maximum °C", format="%.1f"
                ),
            },
            alt="Five hottest races by average track temperature",
        )
