# 2. Package architecture

How the Python package `auction` (in [`src/auction`](../../src/auction)) is organised and which module depends on which. The package has no runtime dependencies for the rules engine. The `model` extra (numpy, scipy, scikit-learn) is needed for `market`, `valuation` and `backtest`.

## Module dependencies

```mermaid
flowchart TB
  CLI["__main__.py<br/>CLI: replay, market-report,<br/>valuation-report, backtest"]

  subgraph CORE["Rules core (standard library only)"]
    MONEY["money.py<br/>lakh and crore parsing"]
    RULESM["rules.py<br/>RuleSet loader, sourced JSON"]
    CHECKS["checks.py<br/>purchase_check, final_squad_check"]
    RIN["replay_input.py<br/>CSV loader"]
    REPLAY["replay.py<br/>replay engine"]
    REPORT["report.py<br/>Markdown report"]
  end

  subgraph MARKET["market/ (model extra)"]
    MFEAT["features.py<br/>MarketYear, leakage guard"]
    MPRICE["price.py"]
    MSOLD["sold.py"]
    MBUY["buyer.py"]
    MEVAL["evaluate.py<br/>leave-one-auction-out"]
    MPRED["predict.py<br/>one call for M5"]
    MREP["report.py"]
  end

  subgraph VALUATION["valuation/ (model extra)"]
    VSCORE["scoring.py<br/>fantasy points table"]
    VHIST["history.py<br/>cut at auction date"]
    VID["identity.py<br/>pool to Cricsheet id"]
    VMODEL["model.py<br/>shrinkage model"]
    VBASE["baseline.py"]
    VFMV["fmv.py<br/>lakh per point"]
    VEVAL["evaluate.py<br/>Spearman per season"]
    VHOLD["holdout.py<br/>2026 guard"]
    VPRED["predict.py<br/>value_pool"]
    VREP["report.py<br/>verdict.json"]
  end

  subgraph BACKTEST["backtest/ (model extra)"]
    BREC["record.py<br/>2026 record, ScoringPermission"]
    BSCORE["score.py"]
    BRUN["run.py<br/>preflight, run once"]
    BREP["report.py"]
  end

  CLI --> REPLAY
  CLI --> MREP
  CLI --> VREP
  CLI --> BRUN
  RIN --> REPLAY
  RULESM --> CHECKS --> REPLAY --> REPORT
  MONEY --> RIN
  MONEY --> RULESM

  MFEAT --> MPRICE & MSOLD & MBUY
  MPRICE & MSOLD & MBUY --> MEVAL --> MREP
  MPRICE & MSOLD & MBUY --> MPRED

  VSCORE --> VHIST --> VMODEL
  VID --> VMODEL
  VMODEL --> VEVAL
  VBASE --> VEVAL
  VMODEL --> VPRED
  VBASE --> VPRED
  VFMV --> VPRED
  VEVAL --> VREP
  VHOLD --> VHIST

  BREC --> VHOLD
  BREC --> MEVAL
  BRUN --> BSCORE
  BSCORE --> MPRICE & MBUY
  BSCORE --> VPRED
  BRUN --> BREC
  BRUN --> BREP
```

## Design rules worth knowing

- **Guards, not conventions.** Both `market/evaluate.py` and `valuation/holdout.py` raise `HoldoutError` if code tries to fit on, tune on or test on 2026 before the backtest record exists. See [diagram 7](07-backtest-and-holdout-guard.md).
- **One interface per layer.** `market.predict.predict` and `valuation.predict.value_pool` are the calls the allocation engine will use.
- **Rules are data.** Purse, squad bounds, overseas cap and bid ladder live in [`rules/<year>.json`](../../rules), each value with a recorded source.
