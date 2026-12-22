"""Shared SQLAlchemy connection and cached query helper."""

from urllib.parse import quote_plus

import pandas as pd
import streamlit as st
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from pitwall.config import get_mysql_config


@st.cache_resource
def get_engine() -> Engine:
    config = get_mysql_config()
    password = quote_plus(config["password"])
    return create_engine(
        f"mysql+pymysql://{config['user']}:{password}"
        f"@{config['host']}:{config['port']}/{config['database']}",
        pool_pre_ping=True,
    )


@st.cache_data(ttl=300)
def query(sql: str, params: dict | None = None) -> pd.DataFrame:
    return pd.read_sql(text(sql), get_engine(), params=params or {})
