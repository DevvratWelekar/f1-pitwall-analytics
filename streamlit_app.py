import streamlit as st
from sqlalchemy.exc import SQLAlchemyError

from pitwall.database import query

st.set_page_config(
    page_title="F1 Pit Wall Analytics",
    page_icon=":material/speed:",
    layout="wide",
)

st.title(
    "F1 Pit Wall Analytics",
    icon=":material/speed:",
)
st.caption("2025 season  /  OpenF1 data  /  Race strategy")

try:
    query("SELECT 1")
    races = query(
        """
        SELECT DISTINCT m.meeting_name
        FROM meetings m
        JOIN sessions s ON s.meeting_key = m.meeting_key
        WHERE s.session_name = 'Race' AND s.is_cancelled = 0
        ORDER BY m.meeting_name
        """
    )["meeting_name"].tolist()
    teams = query("SELECT team_name FROM teams ORDER BY team_name")[
        "team_name"
    ].tolist()
    compounds = query(
        """
        SELECT DISTINCT compound FROM stints
        WHERE compound IS NOT NULL
        ORDER BY compound
        """
    )["compound"].tolist()
except (SQLAlchemyError, KeyError, RuntimeError) as error:
    st.error(
        "Could not load the MySQL database. Check the configured host, "
        "network access, and Streamlit secrets."
    )
    if isinstance(error, RuntimeError):
        st.caption(str(error))
    else:
        st.caption(f"Details: {type(error).__name__}")
    st.stop()

with st.sidebar:
    st.header("Filters", icon=":material/tune:")
    st.caption("Refine every dashboard")
    if st.button(
        "Reset filters",
        icon=":material/restart_alt:",
        width="stretch",
    ):
        for key in ("selected_race", "selected_team", "selected_compound"):
            st.session_state.pop(key, None)
        st.rerun()

    st.selectbox("Grand Prix", ["All races", *races], key="selected_race")
    st.selectbox("Team", ["All teams", *teams], key="selected_team")
    st.selectbox(
        "Tyre compound",
        ["All compounds", *compounds],
        key="selected_compound",
    )

page = st.navigation(
    [
        st.Page(
            "app_pages/season_overview.py",
            title="Season overview",
            icon=":material/dashboard:",
        ),
        st.Page(
            "app_pages/race_explorer.py",
            title="Race explorer",
            icon=":material/flag:",
        ),
        st.Page(
            "app_pages/driver_profile.py",
            title="Driver profile",
            icon=":material/person:",
        ),
        st.Page(
            "app_pages/team_comparison.py",
            title="Team comparison",
            icon=":material/groups:",
        ),
        st.Page(
            "app_pages/pit_wall.py",
            title="Pit wall",
            icon=":material/tire_repair:",
        ),
    ],
    position="top",
)
page.run()
