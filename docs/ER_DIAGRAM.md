# F1 Pit Wall Analytics data model

```mermaid
erDiagram
    MEETINGS ||--o{ SESSIONS : contains
    SESSIONS ||--o{ RACE_RESULTS : produces
    SESSIONS ||--o{ PIT_STOPS : has
    SESSIONS ||--o{ STINTS : has
    SESSIONS ||--o| RACE_WEATHER : summarizes
    DRIVERS ||--o{ RACE_RESULTS : finishes
    DRIVERS ||--o{ PIT_STOPS : makes
    DRIVERS ||--o{ STINTS : completes
    TEAMS ||--o{ RACE_RESULTS : fields

    MEETINGS {
        int meeting_key PK
        varchar meeting_name
        varchar country_name
        char country_code
        varchar location
        varchar circuit_short_name
        varchar circuit_type
        datetime date_start
        int year
    }

    SESSIONS {
        int session_key PK
        int meeting_key FK
        varchar session_name
        varchar session_type
        datetime date_start
        datetime date_end
        boolean is_cancelled
    }

    TEAMS {
        varchar team_name PK
        char team_colour
    }

    DRIVERS {
        int driver_number PK
        varchar full_name
        varchar first_name
        varchar last_name
        char name_acronym
    }

    RACE_RESULTS {
        int result_id PK
        int session_key FK
        int driver_number FK
        varchar team_name FK
        int position
        int number_of_laps
        varchar gap_to_leader
        boolean dnf
        boolean dns
        boolean dsq
        real points
    }

    PIT_STOPS {
        int pit_id PK
        int session_key FK
        int driver_number FK
        int lap_number
        decimal pit_duration
        decimal stop_duration
    }

    STINTS {
        int stint_id PK
        int session_key FK
        int driver_number FK
        int stint_number
        varchar compound
        int lap_start
        int lap_end
        int tyre_age_at_start
    }

    RACE_WEATHER {
        int session_key PK_FK
        decimal avg_air_temp
        decimal avg_track_temp
        decimal max_track_temp
        decimal avg_humidity
        boolean had_rain
    }
```
