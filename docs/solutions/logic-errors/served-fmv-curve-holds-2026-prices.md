---
title: The served FMV curve holds 2026 prices, so a 2026 check must refit it
date: 2026-12-14
category: logic-errors
module: stage-1 valuation
problem_type: logic_error
component: data_model
symptoms:
  - "The M5 ceiling replay on 2026 was about to read FMV intervals, and so its market cap and expected costs, from the served curve"
  - "That curve was fitted on 2023, 2024 and 2026 sale prices, so the replay would have scored 2026 decisions with 2026 prices"
  - "No guard would have refused it: the 2026 record exists, so check_price_years admits 2026"
root_cause: data_integrity
resolution_type: code_fix
severity: high
tags: [valuation, fmv, leakage, holdout, backtest]
---

# The served FMV curve holds 2026 prices, so a 2026 check must refit it

## Problem

The served FMV curve in `data/valuation/verdict.json` is fitted on `FMV_SERVED_YEARS` (`src/auction/valuation/evaluate.py`): the 2023, 2024 and 2026 mini auctions. That is correct for serving 2027. But `value_pool(2026)` with the committed verdict applies that same curve to the 2026 pool, so every FMV interval it returns already knows what 2026 buyers paid.

The M5 ceiling replay builds its 2026 inputs through `value_pool`, and the FMV interval feeds both a player's expected cost and the market cap on his ceiling. Built with the committed verdict, the replay's ceilings would have been partly fitted on the prices they were then tested against. This was caught while writing the replay, before it ran on the served curve, by reading which years `FMV_SERVED_YEARS` names.

## Why nothing caught it

The holdout guards in `src/auction/valuation/holdout.py` are about *fitting*, not about which artifact a check reads. Once the frozen 2026 record exists, `check_price_years` lets 2026 prices fit the curve (that is how the served curve was built), and `check_fold_years` refuses 2026 only as an evaluation fold. A retrospective 2026 check is not a fold, so it passes both guards. `value_pool` reads the committed verdict silently when no `verdict=` is passed.

## Fix

`auction.ceiling.replay.replay_verdict` refits the FMV curve, in the served form, on 2023 and 2024 only (`FMV_YEARS`). It keeps the committed points source, and `run` passes that verdict to `recorded_inputs`. `test_the_replay_fmv_curve_never_sees_the_replayed_prices` in `tests/test_ceiling_replay.py` fails if 2026 enters the refit, if the served curve is returned instead, or if `run` hands the served verdict to its inputs. The [2026 retrospective](../../../reports/2026-retrospective-current.md) avoids the same leak by not scoring the FMV curve at all.

## Prevention

- Any new check on 2026 that calls `value_pool(2026)` must pass a `verdict=` whose `fmv_curve` was fitted without 2026, as the replay does. The same holds for any served artifact whose manifest training years include 2026 (`data/serving/2027.json` lists them per component).
- The test above protects only the replay. A general guard would have to live in product code: for example, `value_pool(year)` refusing a verdict whose FMV curve was fitted on `year`'s prices. That would mean recording the fit years with the curve in `verdict.json`. It is not built.
- The frozen backtest (`auction.backtest.score.score_all`) is not affected: it passes the `m4-freeze` verdict, which predates any 2026 price.

## Related

- [Served model must follow its verdict](served-model-must-follow-verdict.md): the interface must serve what the verdict chose; this record is the other side, that what is served is not always fit to evaluate with.
- PR #28 (M5 ceiling engine and replay check).
