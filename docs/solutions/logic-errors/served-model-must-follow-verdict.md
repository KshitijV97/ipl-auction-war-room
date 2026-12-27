---
title: The predictor an interface serves must follow its committed verdict
date: 2026-12-07
category: logic-errors
module: market model
problem_type: logic_error
component: prediction interface
symptoms:
  - "reports/market-model-baseline.md said the price quantile model was not usable beyond its baseline"
  - "market.predict served the linear price model anyway"
  - "The 2026 backtest's pre-registered price headline was therefore 'model', and it lost to the baseline on 2026"
root_cause: logic_error
resolution_type: code_fix
severity: high
tags: [market, verdict, backtest, pre-registration]
---

# The predictor an interface serves must follow its committed verdict

## Problem

M3 wrote a verdict for each market model and the report named the predictor
M5 should use. `market.predict.predict()` never read that verdict: it always
built `PriceModel`. The market report said the price model did not beat the
base-price-band baseline in both verdict folds (2023: 0.192 against 0.169
pinball), but the interface served it.

M4 took each check's headline from "what `market.predict` serves", so the
pre-registered price headline was "model". On 2026 it lost to the baseline
(0.242 against 0.213 pinball).

## How it was found, and the timeline

The mismatch was noticed after the 2026 backtest was recorded, while reading
its report.

- 06:21 UTC: the backtest ran once at `m4-freeze` and the record was written.
- 06:22: PR #8 committed the record and report.
- 06:31: PR #10 merged. It made `predict()` pick the price predictor from the
  verdict folds, and added a hurdle model.

The fix rests only on 2023 and 2024 evidence: the committed verdict already
said "not usable" before 2026 was scored. Still, a 2026 result prompted it, and
the commit did not say so. That is the kind of change the M4 plan's R15 warns
about. The recorded backtest was not edited and is not re-run. It describes the
pipeline as frozen, bug included.

## The hurdle model (failed approach)

PR #10 also added a two-part price model: a logistic fit of the chance a player
sells at exactly base price, then the above-base ratios within the player's
band. It was scored once on the 2023 and 2024 folds against a rule fixed
beforehand, and tied or trailed the baseline (0.172 against 0.169, and 0.272
against 0.272 pinball). It was never served, and was removed in remediation F3.
The point mass at base price is real (about 60% of sold players), but a
band-level empirical quantile already captures it.

## Solution

- `chosen_price()` and `chosen_sold()` in `src/auction/market/predict.py`
  rescore the verdict folds and serve the model only when it beats its
  baseline in both. P(sold) was given the same rule before it became
  evaluable (remediation F5), so the bug could not recur there.
- `tests/test_market_predict.py::test_served_predictors_match_the_committed_report`
  reads the committed report's "used by M5" and P(sold) lines and fails if the
  interface serves anything else.

## Prevention

- Any interface that serves "model or baseline" reads the decision from the
  same code that writes the verdict, and a test ties the two together.
- A pre-registration step that names "whatever the interface serves" must
  check that this matches the written verdict before the run, not after.
- A fix prompted by a held-out result says so in its commit message, even when
  the fix rests on earlier data alone.
