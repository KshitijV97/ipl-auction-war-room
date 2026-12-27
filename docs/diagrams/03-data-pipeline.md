# 3. Data pipeline

Where every committed dataset comes from. Downloads are approved by a person before they run, and each raw file is kept so the build scripts are reproducible. Scripts live in [`scripts/`](../../scripts).

## From raw sources to model inputs

```mermaid
flowchart TB
  subgraph RAW["data/raw (as downloaded)"]
    R1["iplt20_api_sold / unsold / teams .json<br/>2023 to 2026"]
    R2["wikipedia_personnel_changes.html"]
    R3["wisden / iplt20 html pages (2026)"]
    R4["Cricsheet zips<br/>git-ignored, data/raw/cricsheet"]
  end

  subgraph BUILD["Build scripts (optional ingest extra)"]
    B1["build_2026_dataset.py"]
    B2["build_market_datasets.py"]
    B3["build_valuation_data.py"]
  end

  subgraph DATA["Committed datasets"]
    D1["data/2023 to 2026<br/>meta.json, teams.csv, sales.csv,<br/>team_aliases.csv, findings.md"]
    D2["data/valuation/player_matches.csv.gz<br/>raw counting stats per player-match"]
    D3["data/valuation/people.csv<br/>id_overrides.csv, sources.json,<br/>auction_dates.json"]
    D4["rules/YEAR.json<br/>sourced rule values"]
  end

  subgraph CHECK["Cross-check scripts (run in CI)"]
    C1["check_2026_dataset.py"]
    C2["check_market_datasets.py"]
    C3["check_valuation_data.py"]
  end

  R1 --> B1 & B2
  R3 --> B1
  R2 --> B2
  R4 --> B3
  B1 --> D1
  B2 --> D1
  B3 --> D2
  B3 --> D3
  D1 --> C1 & C2
  D2 & D3 --> C3

  D1 -->|replay| USE1["Rules replay"]
  D4 --> USE1
  D1 --> USE2["Market model"]
  D1 --> USE3["Valuation: pool and prices"]
  D2 --> USE3
  D3 --> USE3
```

## Replay input schema (one folder per auction year)

```mermaid
erDiagram
  META ||--|{ TEAMS : describes
  TEAMS ||--o{ SALES : buys
  TEAMS ||--o{ TEAM_ALIASES : "known as"
  META {
    int year
    string auction_type "mini or mega"
    int purse_lakh
  }
  TEAMS {
    string team
    int starting_purse
    string retained_squad
  }
  SALES {
    int seq "order of sale"
    string player_id
    string name
    string origin "Indian or Overseas"
    string role
    string cap_status
    int base_price
    string buyer "blank when unsold"
    int price "blank when unsold"
  }
  TEAM_ALIASES {
    string alias
    string team
  }
```

## Why the raw table holds counting stats, not fantasy points

`player_matches.csv.gz` stores runs, balls, wickets and similar raw counts. Fantasy points are computed at load time from [`rules/fantasy_points.json`](../../rules/fantasy_points.json), so the scoring table can change without rebuilding the 2020-onwards history.
