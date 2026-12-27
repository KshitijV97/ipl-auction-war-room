# 8. CI and testing

What runs on every pull request and every push to `main` ([`.github/workflows/ci.yml`](../../.github/workflows/ci.yml)).

## CI jobs

```mermaid
flowchart TB
  TRIG(["pull_request or push to main"]) --> T["Job: Tests<br/>Python 3.12 and 3.13<br/>pytest with the model extra"]
  TRIG --> C["Job: Lint, rules, replay report, dataset"]
  C --> C1["ruff check and ruff format --check"]
  C --> C2["Every rules/YEAR.json loads with sources<br/>2023 to 2027"]
  C --> C2b["Installed wheel, outside the checkout:<br/>bundled rules load, 2026 replay matches"]
  C --> C3["Dataset cross-checks<br/>2026, market years, valuation data"]
  C --> C4["Regenerate and diff committed reports:<br/>replay, market, valuation, verdict.json"]
```

Committed reports are regenerated in CI and diffed, so a report that disagrees with the code fails the build. The backtest report is not regenerated: the run happens once.

## Test map

```mermaid
flowchart LR
  subgraph RULES["Rules and replay"]
    t1["test_money, test_rules, test_checks"]
    t2["test_replay_input, test_replay, test_report"]
  end
  subgraph MARKET["Market"]
    t3["test_market_datasets, _features"]
    t4["test_market_price, _sold, _buyer"]
    t5["test_market_evaluate, _predict, _report"]
  end
  subgraph VAL["Valuation"]
    t6["test_valuation_scoring, _history, _identity"]
    t7["test_valuation_model, _baseline, _fmv"]
    t8["test_valuation_evaluate, _predict, _report, _build"]
  end
  subgraph BT["Backtest and guards"]
    t9["test_backtest_record, _run, _score, _report"]
    t10["test_backtest_leakage, test_holdout_handoff"]
  end
  FIX["tests/fixtures<br/>small auction, cricsheet samples"] --> RULES & VAL
```

Tests for the rules were written before the rule code, one passing and one failing case per rule.
