import altair as alt
import streamlit as st

from pitwall.database import query
from pitwall.filters import selected_filter

st.header("Race explorer", icon=":material/flag:")
race_name = selected_filter("selected_race", "All races")
if race_name is None:
    races = query(
        """
        SELECT m.meeting_name
        FROM meetings m JOIN sessions s ON s.meeting_key=m.meeting_key
        WHERE s.session_name='Race' AND s.is_cancelled=0
        GROUP BY m.meeting_key, m.meeting_name, m.date_start
        ORDER BY m.date_start
        """
    )["meeting_name"].tolist()
    race_name = races[0] if races else None

if race_name is None:
    st.info("No race data is available.")
    st.stop()

race_data = query(
    """
    SELECT rr.position, d.full_name, rr.team_name, rr.number_of_laps,
           rr.gap_to_leader, rr.dnf, rr.dns, rr.dsq, rr.points,
           s.session_key
    FROM race_results rr
    JOIN sessions s ON s.session_key=rr.session_key
    JOIN meetings m ON m.meeting_key=s.meeting_key
    JOIN drivers d ON d.driver_number=rr.driver_number
    WHERE s.session_name='Race' AND m.meeting_name=:meeting_name
    ORDER BY rr.position IS NULL, rr.position
    """,
    {"meeting_name": race_name},
)

if race_data.empty:
    st.info("No race result data is available for this Grand Prix.")
    st.stop()

session_key = int(race_data["session_key"].iloc[0])
weather = query(
    "SELECT * FROM race_weather WHERE session_key=:session_key",
    {"session_key": session_key},
)
if not weather.empty:
    row = weather.iloc[0]
    with st.container(horizontal=True):
        st.metric("Air", f"{row['avg_air_temp']:.1f} °C", border=True)
        st.metric("Track", f"{row['avg_track_temp']:.1f} °C", border=True)
        st.metric("Humidity", f"{row['avg_humidity']:.1f}%", border=True)
        st.metric("Rain", "Yes" if bool(row["had_rain"]) else "No", border=True)

st.subheader("Race results")
st.dataframe(
    race_data.drop(columns="session_key"),
    hide_index=True,
    alt=f"Full finishing results for the {race_name}",
)

st.subheader("Pit stops")
pit_stops = query(
    """
    SELECT d.full_name, p.lap_number, p.pit_duration, p.stop_duration
    FROM pit_stops p JOIN drivers d ON d.driver_number=p.driver_number
    WHERE p.session_key=:session_key
    ORDER BY p.lap_number, d.full_name
    """,
    {"session_key": session_key},
)
st.dataframe(pit_stops, hide_index=True, alt=f"Pit stops during the {race_name}")

st.subheader("Tyre strategy")
stints = query(
    """
    SELECT d.full_name, d.name_acronym, st.stint_number,
           st.compound, st.lap_start, st.lap_end
    FROM stints st JOIN drivers d ON d.driver_number=st.driver_number
    WHERE st.session_key=:session_key AND st.compound IS NOT NULL
    """,
    {"session_key": session_key},
)
if stints.empty:
    st.caption("No stint data available.")
else:
    stints["lap_end"] = stints["lap_end"].fillna(stints["lap_start"])
    colors = alt.Scale(
        domain=["SOFT", "MEDIUM", "HARD", "INTERMEDIATE", "WET"],
        range=["#E10600", "#FFD700", "#D0D3D4", "#00A650", "#0066CC"],
    )
    chart = alt.Chart(stints).mark_bar().encode(
        x=alt.X("lap_start:Q", title="Lap"),
        x2="lap_end:Q",
        y=alt.Y("name_acronym:N", title="Driver", sort=None),
        color=alt.Color("compound:N", scale=colors, legend=alt.Legend(title="Tyre")),
        tooltip=["full_name", "stint_number", "compound", "lap_start", "lap_end"],
    )
    st.altair_chart(chart, alt=f"Tyre stint chart for the {race_name}")
