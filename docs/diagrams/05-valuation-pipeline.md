# 5. Stage 1: player valuation

Turns ball-by-ball T20 history into expected season points per player, with a 10th, 50th and 90th percentile, then into a fair market value (FMV) in lakh. Code is in [`src/auction/valuation`](../../src/auction/valuation). Requirements and decisions are in the [valuation plan](../plans/2026-12-06-2047-feat-stage1-valuation-plan.md).

## Pipeline

```mermaid
flowchart TB
  Z["Cricsheet zips<br/>(git-ignored)"] --> B["build_valuation_data.py<br/>player_matches.csv.gz + sources.json"]
  P["people.csv + id_overrides.csv"] --> I["identity.py<br/>auction player to Cricsheet id"]
  S["rules/fantasy_points.json<br/>one fixed scoring table"] --> F["scoring.py<br/>points per player-match"]
  B --> F
  F --> H["history.py<br/>keep only matches before the auction date<br/>strength factor per competition"]
  I --> H
  D["data/YEAR/sales.csv<br/>pool, base price, role, origin"] --> I
  H --> M["model.py: shrinkage model<br/>points per match x expected matches"]
  H --> BL["baseline.py<br/>last season, then career rate, then role prior"]
  M --> E["evaluate.py<br/>Spearman per held-out season 2023, 2024, 2025"]
  BL --> E
  E --> V{"Model beats baseline<br/>in every season?"}
  M --> R["fmv.py<br/>median lakh per point, sold players with history,<br/>earlier auctions only"]
  V --> VJ["data/valuation/verdict.json<br/>usable or not usable, plus the FMV curve"]
  R --> VJ
  VJ --> PRED["predict.value_pool(year)<br/>serves model if usable, else baseline"]
```

## What `value_pool` returns for each player

```mermaid
classDiagram
  class ValueRow {
    player_id
    name
    cricsheet_id
    expected_matches
    points_per_match
    season_points: q10, q50, q90
    fmv_lakh: q10, q50, q90
    no_history: bool
    source: model or baseline
  }
  class Entry {
    player_id
    name
    cricsheet_id
    role
    overseas
    base_price
  }
  Entry --> ValueRow : value_entries
```

## Baseline tiers and the no-history prior

```mermaid
flowchart TB
  START(["Player in the pool"]) --> LINK{"Linked to a<br/>Cricsheet id?"}
  LINK -- no --> PRIOR
  LINK -- yes --> HIST{"Usable ball-by-ball<br/>history before the auction?"}
  HIST -- no --> PRIOR["Role prior: average season points of past newcomers<br/>with same role, origin and base-price band<br/>row flagged no_history, wide interval"]
  HIST -- yes --> SHRINK["Shrinkage estimate:<br/>recency-weighted points per match<br/>pulled toward the prior"]
  START --> BASE{"Baseline path"}
  BASE --> T1{"Played IPL last season?"}
  T1 -- yes --> B1["Last IPL season's points"]
  T1 -- no --> T2{"Has history?"}
  T2 -- yes --> B2["Strength-adjusted career rate<br/>x expected matches"]
  T2 -- no --> PRIOR
```

## How the verdict is decided

```mermaid
flowchart LR
  F23["2023 season fold<br/>cutoff: 2023 auction date"] --> C
  F24["2024 season fold"] --> C
  F25["2025 season fold"] --> C
  C{"Model Spearman greater than<br/>baseline Spearman,<br/>in all three folds?"}
  C -- yes --> U["verdict: usable<br/>interface serves the model"]
  C -- "no (a tie counts as no)" --> N["verdict: not usable<br/>interface serves the baseline"]
```

The committed verdict is currently **not usable**: the model wins in 2023 and 2025 and loses in 2024, so the baseline is served. See [`reports/valuation-baseline.md`](../../reports/valuation-baseline.md).

## Leakage rules

```mermaid
flowchart LR
  A["Auction date for year Y"] --> CUT["Features use only matches before this date"]
  CUT --> FIT["Fit uses other target seasons,<br/>never the held-out one"]
  G["2026 is refused as target or FMV price source<br/>until the backtest record exists"] --> FIT
```
