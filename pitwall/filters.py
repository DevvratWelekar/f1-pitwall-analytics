"""Helpers for reading the shared dashboard filters."""

import streamlit as st


def selected_filter(key: str, all_label: str):
    value = st.session_state.get(key, all_label)
    return None if value == all_label else value
