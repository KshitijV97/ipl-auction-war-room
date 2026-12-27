# 7. The 2026 backtest and hold-out guard

The 2026 auction was kept out of every fit and fold so it could be one clean test. This page shows how that is enforced and how the single run works. Code is in [`src/auction/backtest`](../../src/auction/backtest). Requirements are in the [backtest plan](../plans/2026-12-06-2327-feat-backtest-2026-plan.md).

> **Why a mini auction is the right test.** "2026" is the auction held in December 2025, and it is a mini auction, not a mega. The only mega auction in the data is "2025" (November 2024). The models are fitted and judged on the 2023 and 2024 minis, so the 2026 test compares like with like. The 2025 mega is reported as a diagnostic only, because it is a different mechanism (more players, retentions and Right to Match cards).

## The guard has three states

```mermaid
stateDiagram-v2
  [*] --> HeldOut
  HeldOut: Held out (no record)
  HeldOut: every fit and fold refuses 2026
  Scoring: Scoring (runner only)
  Scoring: preflight passed, permission issued
  Scoring: reads 2026 realised points
  Recorded: Recorded
  Recorded: fits may use 2026
  Recorded: folds still refuse 2026 as a test year
  Recorded: runner refuses to start again
  HeldOut --> Scoring: preflight passes
  Scoring --> HeldOut: run fails, nothing written
  Scoring --> Recorded: report and record written
  Recorded --> [*]
```

`data/backtest/2026.json` is the only thing that moves the guard. It counts only if it parses and names the frozen commit.

## The run, from preflight to written files

```mermaid
flowchart TB
  A["Preflight:<br/>no record yet, clean working tree,<br/>HEAD equals the freeze tag's commit"] -->|fails| X["Refuse before reading any 2026 outcome"]
  A -->|passes| B["Hash every input file<br/>fix headline choices from the committed verdicts"]
  B --> C["Market: fit 2023 to 2025,<br/>score price and buyer on 2026 sold players"]
  B --> D["Valuation: value the 2026 pool,<br/>score against the real 2026 season"]
  D --> E["FMV delta for each sold 2026 player<br/>split by the no-history flag"]
  C --> F["Assemble every metric in memory"]
  E --> F
  F --> G["Write report, then record by atomic rename"]
```

No 2026 metric is shown or written until the whole run has finished.

## Sequence

```mermaid
sequenceDiagram
  actor U as Owner
  participant CLI as auction backtest
  participant PF as preflight
  participant RC as record.py
  participant SC as score_all
  participant FS as Files
  U->>CLI: python -m auction backtest
  CLI->>PF: preflight(record, tag, git state)
  PF->>RC: is_recorded?
  RC-->>PF: no
  PF-->>CLI: clean tree, HEAD equals freeze tag
  CLI->>RC: issue_permission()
  RC-->>CLI: ScoringPermission
  CLI->>SC: score_all(verdict, permission)
  SC-->>CLI: price, buyer, season and FMV-delta metrics
  CLI->>FS: write reports/backtest-2026.md
  CLI->>FS: write data/backtest/2026.json (atomic)
  Note over FS: from now on 2026 may be used for fitting
```

## What the backtest scores

```mermaid
flowchart LR
  REC["2026 record"] --> P["Price quantiles<br/>band coverage, pinball loss"]
  REC --> BY["Buyer probabilities<br/>log loss, top-3 hit rate"]
  REC --> SO["P(sold)<br/>recorded as not evaluable"]
  REC --> SP["Season points<br/>Spearman, interval coverage"]
  REC --> FM["FMV delta = price minus FMV<br/>median, share inside interval,<br/>most over and underpaid"]
```

Result: [`reports/backtest-2026.md`](../../reports/backtest-2026.md) and the machine-readable [`data/backtest/2026.json`](../../data/backtest/2026.json).
