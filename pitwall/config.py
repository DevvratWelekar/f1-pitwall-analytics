"""Load MySQL configuration from environment variables or Streamlit secrets."""

import os
import tomllib
from pathlib import Path

import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError

ROOT = Path(__file__).resolve().parents[1]


def get_mysql_config() -> dict:
    secrets_path = ROOT / ".streamlit" / "secrets.toml"
    file_secrets = {}
    if secrets_path.exists():
        with secrets_path.open("rb") as secrets_file:
            file_secrets = tomllib.load(secrets_file).get("mysql", {})

    try:
        streamlit_secrets = st.secrets.get("mysql", {})
    except StreamlitSecretNotFoundError:
        streamlit_secrets = {}

    secrets = {**file_secrets, **streamlit_secrets}

    config = {
        "host": os.getenv("MYSQL_HOST", secrets.get("host", "localhost")),
        "port": int(os.getenv("MYSQL_PORT", secrets.get("port", 3306))),
        "database": os.getenv(
            "MYSQL_DATABASE", secrets.get("database", "f1_pit_wall")
        ),
        "user": os.getenv("MYSQL_USERNAME", secrets.get("username", "")),
        "password": os.getenv("MYSQL_PASSWORD", secrets.get("password", "")),
        "charset": "utf8mb4",
    }
    if not config["user"] or not config["password"]:
        raise RuntimeError(
            "Set MYSQL_USERNAME and MYSQL_PASSWORD environment variables, or add "
            "a [mysql] section to Streamlit secrets. For Streamlit Community "
            "Cloud, configure it in the app's Settings > Secrets."
        )
    return config
