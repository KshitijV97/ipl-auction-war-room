# 1. System overview

The big picture: what goes in, what the three built layers do, and what is still to come. Start here.

## Context: inputs, layers and outputs

```mermaid
flowchart LR
  subgraph SRC["Public sources (downloaded with approval, kept in data/raw)"]
    IPL["iplt20.com feeds<br/>sold, unsold, teams"]
    WIKI["Wikipedia personnel changes<br/>capped-status cross-check"]
    CRIC["Cricsheet ball-by-ball<br/>11 T20 competitions"]
  end

  subgraph ENG["Layers built so far (src/auction)"]
    RULES["Rules engine and replay<br/>rules.py, checks.py, replay.py"]
    VAL["Stage 1: player valuation<br/>valuation/"]
    MKT["Market model<br/>market/"]
    BT["Backtest on 2026<br/>backtest/"]
  end

  subgraph NEXT["Not built yet"]
    ALLOC["Stage 2: bid ceilings<br/>integer program, first and second choices"]
  end

  subgraph OUT["Committed outputs"]
    REP["reports/*.md"]
    VERD["data/valuation/verdict.json"]
    REC["data/backtest/2026.json"]
  end

  IPL --> RULES
  IPL --> MKT
  IPL --> VAL
  WIKI --> MKT
  CRIC --> VAL
  RULES --> REP
  VAL --> VERD
  VAL --> REP
  MKT --> REP
  VAL --> BT
  MKT --> BT
  BT --> REC
  BT --> REP
  RULES -.->|legality checks| ALLOC
  VAL -.->|value per player| ALLOC
  MKT -.->|price and buyer odds| ALLOC
  ALLOC -.-> CEIL["Bid ceiling per player<br/>2027 Mini Auction, 16 Dec 2026"]
```

Solid arrows exist today. Dashed arrows are the planned hand-off to the allocation engine.

## The four questions the project answers

```mermaid
flowchart TB
  Q0(["For any player in the auction pool"]) --> Q1["Will the player sell?<br/>market.sold"]
  Q0 --> Q2["What price band?<br/>market.price: q10, q50, q90"]
  Q0 --> Q3["Who is likely to buy?<br/>market.buyer"]
  Q0 --> Q4["What is the player worth?<br/>valuation: season points and FMV in lakh"]
  Q1 --> Q5{{"Highest bid a team should make<br/>(Stage 2, built)"}}
  Q2 --> Q5
  Q3 --> Q5
  Q4 --> Q5
  RULE["Every answer must be legal:<br/>purse, squad 18 to 25, 8 overseas,<br/>reserve for empty slots, bid ladder"] --> Q5
```

## Milestone progress

```mermaid
flowchart LR
  M1["M1 Rules engine<br/>and 2026 replay"]:::done --> M3["M3 Market model<br/>baseline"]:::done
  M1 --> M2["M2 Stage 1<br/>valuation"]:::done
  M2 --> M4["M4 One-shot<br/>2026 backtest"]:::done
  M3 --> M4
  M4 --> M5["M5 Allocation engine<br/>bid ceilings"]:::done
  M5 --> M6["M6 2027 refit<br/>and ceilings sheet"]:::done

  classDef done fill:#d8f0dc,stroke:#2e7d32,color:#000
  classDef todo fill:#f3f3f3,stroke:#888,stroke-dasharray: 4 3,color:#000
```

Requirements for each built milestone are in the [plans](../plans/). See the [README](../../README.md#documentation-index) for the full index.
