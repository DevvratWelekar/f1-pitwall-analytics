CREATE DATABASE IF NOT EXISTS f1_pit_wall
CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE f1_pit_wall;

CREATE TABLE IF NOT EXISTS meetings (
    meeting_key INT PRIMARY KEY,
    meeting_name VARCHAR(100) NOT NULL,
    country_name VARCHAR(100) NOT NULL,
    country_code CHAR(3) NOT NULL,
    location VARCHAR(100) NOT NULL,
    circuit_short_name VARCHAR(100) NOT NULL,
    circuit_type VARCHAR(50),
    date_start DATETIME NOT NULL,
    year INT NOT NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS sessions (
    session_key INT PRIMARY KEY,
    meeting_key INT NOT NULL,
    session_name VARCHAR(50) NOT NULL,
    session_type VARCHAR(50) NOT NULL,
    date_start DATETIME NOT NULL,
    date_end DATETIME NOT NULL,
    is_cancelled BOOLEAN NOT NULL DEFAULT FALSE,
    FOREIGN KEY (meeting_key) REFERENCES meetings(meeting_key)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS teams (
    team_name VARCHAR(100) PRIMARY KEY,
    team_colour CHAR(6)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS drivers (
    driver_number INT PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    name_acronym CHAR(3) NOT NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS race_results (
    result_id INT PRIMARY KEY AUTO_INCREMENT,
    session_key INT NOT NULL,
    driver_number INT NOT NULL,
    team_name VARCHAR(100) NOT NULL,
    position INT,
    number_of_laps INT,
    gap_to_leader VARCHAR(20),
    dnf BOOLEAN NOT NULL DEFAULT FALSE,
    dns BOOLEAN NOT NULL DEFAULT FALSE,
    dsq BOOLEAN NOT NULL DEFAULT FALSE,
    points FLOAT,
    UNIQUE(session_key, driver_number),
    FOREIGN KEY (session_key) REFERENCES sessions(session_key),
    FOREIGN KEY (driver_number) REFERENCES drivers(driver_number),
    FOREIGN KEY (team_name) REFERENCES teams(team_name)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS pit_stops (
    pit_id INT PRIMARY KEY AUTO_INCREMENT,
    session_key INT NOT NULL,
    driver_number INT NOT NULL,
    lap_number INT NOT NULL,
    pit_duration DECIMAL(6,3),
    stop_duration DECIMAL(5,2),
    UNIQUE(session_key, driver_number, lap_number),
    FOREIGN KEY (session_key) REFERENCES sessions(session_key),
    FOREIGN KEY (driver_number) REFERENCES drivers(driver_number)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS stints (
    stint_id INT PRIMARY KEY AUTO_INCREMENT,
    session_key INT NOT NULL,
    driver_number INT NOT NULL,
    stint_number INT NOT NULL,
    compound VARCHAR(20),
    lap_start INT,
    lap_end INT,
    tyre_age_at_start INT,
    UNIQUE(session_key, driver_number, stint_number),
    FOREIGN KEY (session_key) REFERENCES sessions(session_key),
    FOREIGN KEY (driver_number) REFERENCES drivers(driver_number)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS race_weather (
    session_key INT PRIMARY KEY,
    avg_air_temp DECIMAL(4,1) NOT NULL,
    avg_track_temp DECIMAL(4,1) NOT NULL,
    max_track_temp DECIMAL(4,1) NOT NULL,
    avg_humidity DECIMAL(4,1) NOT NULL,
    had_rain BOOLEAN NOT NULL DEFAULT FALSE,
    FOREIGN KEY (session_key) REFERENCES sessions(session_key)
) ENGINE=InnoDB;

CREATE INDEX idx_sessions_meeting ON sessions(meeting_key);
CREATE INDEX idx_results_session ON race_results(session_key);
CREATE INDEX idx_results_driver ON race_results(driver_number);
CREATE INDEX idx_results_team ON race_results(team_name);
CREATE INDEX idx_pits_session ON pit_stops(session_key);
CREATE INDEX idx_pits_driver ON pit_stops(driver_number);
CREATE INDEX idx_stints_session ON stints(session_key);
CREATE INDEX idx_stints_driver ON stints(driver_number);
