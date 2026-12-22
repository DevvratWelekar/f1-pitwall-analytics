-- 2025 Grand Prix calendar
SELECT meeting_name, country_name, circuit_short_name, date_start
FROM meetings
WHERE year = 2025
ORDER BY date_start;

-- Count race weekends by circuit type
SELECT circuit_type, COUNT(*) AS race_weekends
FROM meetings
WHERE year = 2025
GROUP BY circuit_type;

-- Sprint weekends
SELECT DISTINCT m.meeting_name
FROM meetings m
JOIN sessions s ON s.meeting_key = m.meeting_key
WHERE s.session_name = 'Sprint';

-- Sessions for a specific meeting
SELECT s.session_name, s.session_type, s.date_start, s.date_end, s.is_cancelled
FROM sessions s
JOIN meetings m ON m.meeting_key = s.meeting_key
WHERE m.meeting_name = 'Monaco Grand Prix'
ORDER BY s.date_start;

-- Countries that hosted more than one Grand Prix
SELECT country_name, COUNT(*) AS race_count
FROM meetings
WHERE year = 2025
GROUP BY country_name
HAVING COUNT(*) > 1;

-- Longest race session
SELECT m.meeting_name,
       TIMESTAMPDIFF(MINUTE, s.date_start, s.date_end) AS duration_minutes
FROM sessions s
JOIN meetings m ON m.meeting_key = s.meeting_key
WHERE s.session_name = 'Race'
ORDER BY duration_minutes DESC
LIMIT 1;

-- Days since the previous race
SELECT meeting_name, date_start,
       DATEDIFF(date_start, LAG(date_start) OVER (ORDER BY date_start)) AS days_since_previous
FROM meetings
WHERE year = 2025
ORDER BY date_start;

-- Winner of every race
SELECT m.meeting_name, d.full_name AS driver, rr.team_name
FROM race_results rr
JOIN sessions s ON s.session_key = rr.session_key
JOIN meetings m ON m.meeting_key = s.meeting_key
JOIN drivers d ON d.driver_number = rr.driver_number
WHERE s.session_name = 'Race' AND rr.position = 1
ORDER BY m.date_start;

-- Wins per driver
SELECT d.full_name, COUNT(*) AS wins
FROM race_results rr
JOIN sessions s ON s.session_key = rr.session_key
JOIN drivers d ON d.driver_number = rr.driver_number
WHERE s.session_name = 'Race' AND rr.position = 1
GROUP BY d.full_name
ORDER BY wins DESC;

-- Podiums per team
SELECT team_name, COUNT(*) AS podiums
FROM race_results rr
JOIN sessions s ON s.session_key = rr.session_key
WHERE s.session_name = 'Race' AND rr.position BETWEEN 1 AND 3
GROUP BY team_name
ORDER BY podiums DESC;

-- DNFs
SELECT m.meeting_name, d.full_name, rr.team_name
FROM race_results rr
JOIN sessions s ON s.session_key = rr.session_key
JOIN meetings m ON m.meeting_key = s.meeting_key
JOIN drivers d ON d.driver_number = rr.driver_number
WHERE rr.dnf = TRUE;

-- DNF counts by team
SELECT team_name, COUNT(*) AS dnfs
FROM race_results
WHERE dnf = TRUE
GROUP BY team_name
ORDER BY dnfs DESC;

-- Drivers who raced for multiple teams
SELECT d.full_name, COUNT(DISTINCT rr.team_name) AS team_count
FROM race_results rr
JOIN drivers d ON d.driver_number = rr.driver_number
JOIN sessions s ON s.session_key = rr.session_key
WHERE s.session_name = 'Race'
GROUP BY d.full_name
HAVING COUNT(DISTINCT rr.team_name) > 1;

-- Average finish for drivers with at least 10 classified races
SELECT d.full_name, AVG(rr.position) AS average_position
FROM race_results rr
JOIN drivers d ON d.driver_number = rr.driver_number
WHERE rr.position IS NOT NULL
GROUP BY d.full_name
HAVING COUNT(*) >= 10
ORDER BY average_position;

-- Ten fastest pit stops
SELECT d.full_name, rr.team_name, m.meeting_name, p.stop_duration
FROM pit_stops p
JOIN sessions s ON s.session_key = p.session_key
JOIN meetings m ON m.meeting_key = s.meeting_key
JOIN drivers d ON d.driver_number = p.driver_number
LEFT JOIN race_results rr
  ON rr.session_key = p.session_key AND rr.driver_number = p.driver_number
WHERE p.stop_duration IS NOT NULL
ORDER BY p.stop_duration
LIMIT 10;

-- Average pit stop by team
SELECT rr.team_name, AVG(p.stop_duration) AS average_seconds
FROM pit_stops p
JOIN race_results rr
  ON rr.session_key = p.session_key AND rr.driver_number = p.driver_number
WHERE p.stop_duration IS NOT NULL
GROUP BY rr.team_name
ORDER BY average_seconds;

-- Pit stop count per race
SELECT m.meeting_name, COUNT(p.pit_id) AS pit_stops
FROM meetings m
JOIN sessions s ON s.meeting_key = m.meeting_key
LEFT JOIN pit_stops p ON p.session_key = s.session_key
WHERE s.session_name = 'Race'
GROUP BY m.meeting_name
ORDER BY pit_stops DESC;

-- Most used compound in each race
SELECT meeting_name, compound, stint_count
FROM (
    SELECT m.meeting_name, st.compound, COUNT(*) AS stint_count,
           ROW_NUMBER() OVER (
               PARTITION BY m.meeting_name
               ORDER BY COUNT(*) DESC
           ) AS race_rank
    FROM stints st
    JOIN sessions s ON s.session_key = st.session_key
    JOIN meetings m ON m.meeting_key = s.meeting_key
    WHERE st.compound IS NOT NULL
    GROUP BY m.meeting_name, st.compound
) ranked
WHERE race_rank = 1;

-- Longest stint
SELECT d.full_name, st.compound, m.meeting_name,
       st.lap_end - st.lap_start + 1 AS stint_laps
FROM stints st
JOIN drivers d ON d.driver_number = st.driver_number
JOIN sessions s ON s.session_key = st.session_key
JOIN meetings m ON m.meeting_key = s.meeting_key
ORDER BY stint_laps DESC
LIMIT 1;

-- Strategy stop count compared with finishing position
WITH stop_counts AS (
    SELECT session_key, driver_number, COUNT(*) AS stop_count
    FROM pit_stops
    GROUP BY session_key, driver_number
),
classified AS (
    SELECT sc.stop_count,
           CASE
               WHEN sc.stop_count = 1 THEN '1-stop'
               WHEN sc.stop_count = 2 THEN '2-stop'
               ELSE '3+-stop'
           END AS strategy,
           rr.position
    FROM stop_counts sc
    JOIN race_results rr
      ON rr.session_key = sc.session_key AND rr.driver_number = sc.driver_number
    WHERE rr.position IS NOT NULL
)
SELECT strategy, AVG(position) AS average_position
FROM classified
GROUP BY strategy;

-- Winner's starting compound
SELECT m.meeting_name, d.full_name, st.compound
FROM race_results rr
JOIN sessions s ON s.session_key = rr.session_key
JOIN meetings m ON m.meeting_key = s.meeting_key
JOIN drivers d ON d.driver_number = rr.driver_number
JOIN stints st
  ON st.session_key = rr.session_key
 AND st.driver_number = rr.driver_number
 AND st.stint_number = 1
WHERE rr.position = 1;

-- Five hottest races
SELECT m.meeting_name, w.avg_track_temp
FROM race_weather w
JOIN sessions s ON s.session_key = w.session_key
JOIN meetings m ON m.meeting_key = s.meeting_key
ORDER BY w.avg_track_temp DESC
LIMIT 5;

-- Rain races and pit-stop counts
SELECT m.meeting_name, COUNT(p.pit_id) AS pit_stops
FROM race_weather w
JOIN sessions s ON s.session_key = w.session_key
JOIN meetings m ON m.meeting_key = s.meeting_key
LEFT JOIN pit_stops p ON p.session_key = s.session_key
WHERE w.had_rain = TRUE
GROUP BY m.meeting_name
ORDER BY pit_stops DESC;

-- Average pit stops in wet and dry races
SELECT CASE WHEN w.had_rain THEN 'Wet' ELSE 'Dry' END AS conditions,
       AVG(stop_counts.stop_count) AS average_pit_stops
FROM race_weather w
JOIN (
    SELECT s.session_key, COUNT(p.pit_id) AS stop_count
    FROM sessions s
    LEFT JOIN pit_stops p ON p.session_key = s.session_key
    WHERE s.session_name = 'Race'
    GROUP BY s.session_key
) stop_counts ON stop_counts.session_key = w.session_key
GROUP BY w.had_rain;

-- Track-temperature bands
SELECT
    CASE
        WHEN w.avg_track_temp < 30 THEN 'Below 30C'
        WHEN w.avg_track_temp <= 40 THEN '30-40C'
        ELSE 'Above 40C'
    END AS temperature_band,
    AVG(stop_counts.stop_count) AS average_pit_stops
FROM race_weather w
JOIN (
    SELECT s.session_key, COUNT(p.pit_id) AS stop_count
    FROM sessions s
    LEFT JOIN pit_stops p ON p.session_key = s.session_key
    WHERE s.session_name = 'Race'
    GROUP BY s.session_key
) stop_counts ON stop_counts.session_key = w.session_key
GROUP BY temperature_band;

-- Race results for a specific driver
SELECT m.meeting_name, rr.position, rr.number_of_laps,
       rr.gap_to_leader, rr.team_name, rr.points, rr.dnf, rr.dns, rr.dsq
FROM race_results rr
JOIN sessions s ON s.session_key = rr.session_key
JOIN meetings m ON m.meeting_key = s.meeting_key
JOIN drivers d ON d.driver_number = rr.driver_number
WHERE d.full_name = 'Nico Hulkenberg'
ORDER BY m.date_start;

-- Top-10 (points-scoring) finishes per team
SELECT rr.team_name, COUNT(*) AS top_ten_finishes
FROM race_results rr
JOIN sessions s ON s.session_key = rr.session_key
WHERE s.session_name = 'Race' AND rr.position BETWEEN 1 AND 10
GROUP BY rr.team_name
ORDER BY top_ten_finishes DESC;

-- Pit stops and average finishing position for 1-stop, 2-stop and 3+-stop strategies
WITH stop_counts AS (
    SELECT session_key, driver_number, COUNT(*) AS stop_count
    FROM pit_stops
    GROUP BY session_key, driver_number
),
strategy_results AS (
    SELECT
        CASE
            WHEN sc.stop_count = 1 THEN '1-stop'
            WHEN sc.stop_count = 2 THEN '2-stop'
            ELSE '3+-stop'
        END AS strategy,
        rr.position
    FROM stop_counts sc
    JOIN race_results rr
      ON rr.session_key = sc.session_key
     AND rr.driver_number = sc.driver_number
    WHERE rr.position IS NOT NULL
)
SELECT strategy, COUNT(*) AS drivers, AVG(position) AS average_position
FROM strategy_results
GROUP BY strategy
ORDER BY FIELD(strategy, '1-stop', '2-stop', '3+-stop');
