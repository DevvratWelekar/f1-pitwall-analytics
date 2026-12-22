"""Refresh the 2025 Formula 1 season in MySQL from OpenF1."""

import json
import time
from pathlib import Path

import pymysql
import requests

from pitwall.config import get_mysql_config

ROOT = Path(__file__).resolve().parents[1]
BASE_URL = "https://api.openf1.org/v1"
RAW_DIR = ROOT / "data" / "raw"

MYSQL_CONFIG = get_mysql_config()


def get_data(endpoint: str, **params):
    try:
        response = requests.get(
            f"{BASE_URL}/{endpoint}", params=params, timeout=30
        )
        response.raise_for_status()
        time.sleep(2.1)
        data = response.json()
        RAW_DIR.mkdir(parents=True, exist_ok=True)
        suffix = "_".join(
            f"{key}-{value}" for key, value in sorted(params.items())
        )
        filename = f"{endpoint}_{suffix}.json" if suffix else f"{endpoint}.json"
        (RAW_DIR / filename).write_text(
            json.dumps(data, indent=2),
            encoding="utf-8",
        )
        return data
    except requests.exceptions.RequestException as exc:
        print(f"Failed: {endpoint} {params} -> {exc}")
        time.sleep(2.1)
        return []


def deduplicate(rows, key):
    seen = set()
    unique = []
    for row in rows:
        value = tuple(row.get(field) for field in key)
        if value not in seen:
            seen.add(value)
            unique.append(row)
    return unique


def classify_circuit(row):
    permanent_circuits = {
        "suzuka",
        "imola",
        "silverstone",
        "red bull ring",
        "spa",
        "hungaroring",
        "monza",
        "catalunya",
        "interlagos",
        "lusail",
        "yas marina",
        "shanghai",
    }
    street_circuits = {
        "monaco",
        "monte carlo",
        "baku",
        "las vegas",
        "singapore",
        "jeddah",
        "melbourne",
        "miami",
        "montreal",
    }
    text = (
        f"{row.get('location', '')} "
        f"{row.get('circuit_short_name', '')}"
    ).lower()
    if any(name in text for name in street_circuits):
        return "Street"
    if any(name in text for name in permanent_circuits):
        return "Permanent"
    return "Road"


def setup_database():
    server = pymysql.connect(
        host=MYSQL_CONFIG["host"],
        port=MYSQL_CONFIG["port"],
        user=MYSQL_CONFIG["user"],
        password=MYSQL_CONFIG["password"],
        charset=MYSQL_CONFIG["charset"],
    )
    server.autocommit(True)
    with server.cursor() as cursor:
        cursor.execute(
            "CREATE DATABASE IF NOT EXISTS f1_pit_wall "
            "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
        )
    server.close()

    conn = pymysql.connect(**MYSQL_CONFIG)
    schema = (ROOT / "sql" / "schema.sql").read_text(encoding="utf-8")
    with conn.cursor() as cursor:
        for statement in schema.split(";"):
            statement = statement.strip()
            if not statement or statement.startswith("CREATE DATABASE"):
                continue
            if statement.startswith("USE "):
                continue
            if statement.startswith("CREATE INDEX"):
                try:
                    cursor.execute(statement)
                except pymysql.MySQLError as exc:
                    if exc.args[0] != 1061:
                        raise
                continue
            cursor.execute(statement)
    conn.commit()
    return conn


def truncate(conn):
    tables = [
        "race_weather", "stints", "pit_stops", "race_results",
        "drivers", "teams", "sessions", "meetings",
    ]
    with conn.cursor() as cursor:
        cursor.execute("SET FOREIGN_KEY_CHECKS=0")
        for table in tables:
            cursor.execute(f"TRUNCATE TABLE {table}")
        cursor.execute("SET FOREIGN_KEY_CHECKS=1")
    conn.commit()


def extract():
    meetings = [
        row for row in get_data("meetings", year=2025)
        if "Testing" not in str(row.get("meeting_name", ""))
    ]
    meetings = deduplicate(meetings, ["meeting_key"])
    session_rows = deduplicate(get_data("sessions", year=2025), ["session_key"])
    if not meetings:
        raise RuntimeError("OpenF1 returned no 2025 meetings; database was not changed.")
    if not session_rows:
        raise RuntimeError("OpenF1 returned no 2025 sessions; database was not changed.")

    conn = setup_database()
    truncate(conn)

    meeting_keys = {row["meeting_key"] for row in meetings}
    session_rows = [row for row in session_rows if row["meeting_key"] in meeting_keys]

    with conn.cursor() as cursor:
        cursor.executemany(
            """
            INSERT INTO meetings
            (meeting_key, meeting_name, country_name, country_code, location,
             circuit_short_name, circuit_type, date_start, year)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            [
                (
                    row["meeting_key"], row["meeting_name"], row["country_name"],
                    row["country_code"], row["location"], row["circuit_short_name"],
                    classify_circuit(row),
                    row["date_start"], 2025,
                )
                for row in meetings
            ],
        )
        cursor.executemany(
            """
            INSERT INTO sessions
            (session_key, meeting_key, session_name, session_type,
             date_start, date_end, is_cancelled)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            [
                (
                    row["session_key"], row["meeting_key"], row["session_name"],
                    row["session_type"], row["date_start"], row["date_end"],
                    bool(row.get("is_cancelled", False)),
                )
                for row in session_rows
            ],
        )
    conn.commit()

    races = [
        row for row in session_rows
        if row["session_name"] == "Race" and not row.get("is_cancelled", False)
    ]
    for index, race in enumerate(races, 1):
        session_key = race["session_key"]
        print(f"[{index}/{len(races)}] session {session_key}")

        driver_rows = deduplicate(
            get_data("drivers", session_key=session_key),
            ["session_key", "driver_number"],
        )
        driver_team_map = {}
        team_rows = []
        seen_team_names = set()
        seen_driver_numbers = set()

        for row in driver_rows:
            driver_number = row["driver_number"]
            if driver_number not in seen_driver_numbers:
                seen_driver_numbers.add(driver_number)
                with conn.cursor() as cursor:
                    cursor.execute(
                        """
                        INSERT IGNORE INTO drivers
                        (driver_number, full_name, first_name, last_name, name_acronym)
                        VALUES (%s, %s, %s, %s, %s)
                        """,
                        (
                            driver_number, row["full_name"], row["first_name"],
                            row["last_name"], row["name_acronym"],
                        ),
                    )
            team_name = row["team_name"]
            driver_team_map[driver_number] = team_name
            if team_name not in seen_team_names:
                seen_team_names.add(team_name)
                team_rows.append((team_name, row.get("team_colour")))

        with conn.cursor() as cursor:
            cursor.executemany(
                "INSERT IGNORE INTO teams (team_name, team_colour) VALUES (%s, %s)",
                team_rows,
            )

            results = get_data("session_result", session_key=session_key)
            cursor.executemany(
                """
                INSERT IGNORE INTO race_results
                (session_key, driver_number, team_name, position, number_of_laps,
                 gap_to_leader, dnf, dns, dsq, points)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                [
                    (
                        session_key, row["driver_number"],
                        row.get("team_name") or driver_team_map.get(row["driver_number"]),
                        row.get("position"), row.get("number_of_laps"),
                        str(row["gap_to_leader"]) if row.get("gap_to_leader") is not None else None,
                        bool(row.get("dnf", False)), bool(row.get("dns", False)),
                        bool(row.get("dsq", False)), row.get("points"),
                    )
                    for row in results
                ],
            )

            pits = get_data("pit", session_key=session_key)
            cursor.executemany(
                """
                INSERT IGNORE INTO pit_stops
                (session_key, driver_number, lap_number, pit_duration, stop_duration)
                VALUES (%s, %s, %s, %s, %s)
                """,
                [
                    (
                        session_key, row["driver_number"], row["lap_number"],
                        row.get("pit_duration"), row.get("stop_duration"),
                    )
                    for row in pits
                ],
            )

            stints = get_data("stints", session_key=session_key)
            cursor.executemany(
                """
                INSERT IGNORE INTO stints
                (session_key, driver_number, stint_number, compound,
                 lap_start, lap_end, tyre_age_at_start)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                [
                    (
                        session_key, row["driver_number"], row["stint_number"],
                        row.get("compound"), row.get("lap_start"), row.get("lap_end"),
                        row.get("tyre_age_at_start"),
                    )
                    for row in stints
                ],
            )

        weather = get_data("weather", session_key=session_key)
        if weather:
            air = [row["air_temperature"] for row in weather if row.get("air_temperature") is not None]
            track = [row["track_temperature"] for row in weather if row.get("track_temperature") is not None]
            humidity = [row["humidity"] for row in weather if row.get("humidity") is not None]
            rainfall = any(row.get("rainfall", 0) > 0 for row in weather)
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO race_weather
                    (session_key, avg_air_temp, avg_track_temp, max_track_temp,
                     avg_humidity, had_rain)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                      avg_air_temp=VALUES(avg_air_temp),
                      avg_track_temp=VALUES(avg_track_temp),
                      max_track_temp=VALUES(max_track_temp),
                      avg_humidity=VALUES(avg_humidity),
                      had_rain=VALUES(had_rain)
                    """,
                    (
                        session_key,
                        round(sum(air) / len(air), 1) if air else 0,
                        round(sum(track) / len(track), 1) if track else 0,
                        round(max(track), 1) if track else 0,
                        round(sum(humidity) / len(humidity), 1) if humidity else 0,
                        rainfall,
                    ),
                )
        conn.commit()

    conn.close()
    print("MySQL season refresh completed.")


if __name__ == "__main__":
    extract()
