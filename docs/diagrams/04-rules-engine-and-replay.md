# 4. Rules engine and replay

The legality engine ([`rules.py`](../../src/auction/rules.py), [`checks.py`](../../src/auction/checks.py)) checks any purchase or final squad against the rules for an auction year. The replay ([`replay.py`](../../src/auction/replay.py)) runs a recorded auction through it and reports every disagreement instead of stopping at the first one.

## Components and data flow

```mermaid
flowchart TB
  RAWSRC["Raw public sources<br/>(approved downloads)"] --> CONV["scripts/build_2026_dataset.py"]
  CONV --> CSV["data/2026<br/>meta.json, teams.csv, sales.csv, team_aliases.csv"]
  RULEJSON["rules/YEAR.json<br/>each value with a source and source type"] --> LOAD["rules.load_rules"]
  LOAD --> CHECKS["checks.py<br/>purchase_check, final_squad_check"]
  CSV --> INGEST["replay_input.load_auction"]
  INGEST --> REPLAY["replay.replay"]
  CHECKS --> REPLAY
  REPLAY --> RENDER["report.render_report"]
  NOTES["data/YEAR/findings.md"] --> RENDER
  RENDER --> MD["reports/2026-mini-auction-replay.md"]
  OPT["Future allocation engine"] -.->|"calls directly"| CHECKS
```

## What the checks cover

```mermaid
flowchart LR
  P["purchase_check<br/>(team state + candidate sale)"] --> PU["purse<br/>spend within purse remaining"]
  P --> SM["squad_max<br/>at most 25 players"]
  P --> OV["overseas<br/>at most 8 overseas"]
  P --> RS["reserve<br/>purse left covers min base price<br/>for every slot short of 18"]
  P --> IN["increment<br/>price reachable on the bid ladder"]
  P --> SP["sale_price<br/>price at or above base price"]
  F["final_squad_check<br/>(end of auction)"] --> SMIN["squad_min<br/>at least 18 players"]
  PU & SM & OV & RS & IN & SP & SMIN --> RES{{"PASS, FAIL or UNKNOWN<br/>with team, player and figures"}}
```

A missing field gives `UNKNOWN` rather than a guess.

## Replay loop, per sale in order

```mermaid
flowchart TB
  S0["Check each team's starting state"] --> NEXT{"Next sale row?"}
  NEXT -- no --> FINAL["Final-squad check per team<br/>and purse cross-check"] --> OUT["Build report"]
  NEXT -- yes --> VALID{"Buyer known and<br/>player not already sold?"}
  VALID -- no --> DP["Record data problem,<br/>do not apply"] --> NEXT
  VALID -- yes --> UNS{"UNSOLD row with a<br/>buyer or price?"}
  UNS -- yes --> UF["Record sale_price FAIL,<br/>do not apply"] --> NEXT
  UNS -- no --> EVAL["Run purchase check"]
  EVAL --> TAG["Tag follow-on failures<br/>as cascades of the first"]
  TAG --> APPLY["Apply sale to team state"]
  APPLY --> MARGIN["Update tightest margins"] --> NEXT
```

## Sequence: replaying the 2026 auction from the command line

```mermaid
sequenceDiagram
  actor U as User or CI
  participant CLI as auction replay
  participant LD as load_auction
  participant RL as load_rules
  participant RP as replay
  participant RN as render_report
  U->>CLI: python -m auction replay data/2026 --out report.md
  CLI->>LD: read meta, teams, sales
  LD-->>CLI: Auction or LoadError
  CLI->>RL: load_rules(year)
  RL-->>CLI: RuleSet with sources
  CLI->>RP: replay(auction, rules)
  RP-->>CLI: ReplayResult: findings, data problems, margins, team finals
  CLI->>RN: render_report(auction, result, rules, findings.md)
  RN-->>U: Markdown report
```

CI regenerates this report and diffs it against the committed copy, so the committed report cannot go stale.
