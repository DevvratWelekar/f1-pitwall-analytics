import altair as alt
import pandas as pd
import streamlit as st

from pitwall.database import query

st.header("Driver profile", icon=":material/person:")
drivers = query("SELECT full_name FROM drivers ORDER BY full_name")
driver_options = drivers["full_name"].tolist()
if not driver_options:
    st.info("No driver data is available.")
    st.stop()

driver_name = st.selectbox("Driver", driver_options)
metrics = query(
    """
    SELECT
        SUM(CASE WHEN rr.position=1 THEN 1 ELSE 0 END) AS wins,
        SUM(CASE WHEN rr.position BETWEEN 1 AND 3 THEN 1 ELSE 0 END) AS podiums,
        SUM(CASE WHEN rr.dnf=1 THEN 1 ELSE 0 END) AS dnfs,
        AVG(CASE WHEN rr.position IS NOT NULL THEN rr.position END) AS avg_position
    FROM race_results rr
    JOIN drivers d ON d.driver_number=rr.driver_number
    JOIN sessions s ON s.session_key=rr.session_key
    WHERE d.full_name=:full_name AND s.session_name='Race'
    """,
    {"full_name": driver_name},
).iloc[0]

with st.container(horizontal=True):
    st.metric("Wins", int(metrics["wins"] or 0), border=True)
    st.metric("Podiums", int(metrics["podiums"] or 0), border=True)
    st.metric("DNFs", int(metrics["dnfs"] or 0), border=True)
    st.metric(
        "Average position",
        f"{metrics['avg_position']:.1f}"
        if pd.notna(metrics["avg_position"])
        else "N/A",
        border=True,
    )

trend = query(
    """
    SELECT m.date_start AS date, m.meeting_name, rr.position
    FROM race_results rr
    JOIN sessions s ON s.session_key=rr.session_key
    JOIN meetings m ON m.meeting_key=s.meeting_key
    JOIN drivers d ON d.driver_number=rr.driver_number
    WHERE d.full_name=:full_name AND s.session_name='Race'
    ORDER BY m.date_start
    """,
    {"full_name": driver_name},
)
chart = alt.Chart(trend).mark_line(point=True).encode(
    x=alt.X("meeting_name:N", title="Grand Prix", sort=trend["meeting_name"].tolist()),
    y=alt.Y("position:Q", title="Finishing position", scale=alt.Scale(reverse=True)),
    tooltip=["meeting_name", "position"],
)
st.altair_chart(chart, alt=f"Finishing position trend for {driver_name}")
