---
title: A fallback baseline must carry the primary model's no-history flag
date: 2026-12-06
category: logic-errors
module: stage-1 valuation
problem_type: logic_error
component: data_model
symptoms:
  - "`value_pool` returned no row flagged `no_history` when the committed verdict served the baseline"
  - "The baseline FMV rate was fitted with prior-only sold players still in the sample"
  - "The committed baseline rate was 0.998 instead of 1.102 lakh per point"
root_cause: logic_error
resolution_type: code_fix
severity: high
tags: [valuation, baseline, no-history, fmv]
---

# A fallback baseline must carry the primary model's no-history flag

## Problem

When the R14 verdict is not usable, `value_pool` serves the R15 baseline instead of the model. The baseline built every `Prediction` with `no_history=False`, so the interface never flagged prior-only players and the baseline FMV rate was fitted with them included. The committed baseline rate was 0.998 lakh per point; the correct fit is 1.102.

## Symptoms

- `value_pool(2024)` returned 0 flagged rows out of 332, even though 151 rows meet the model's own no-history rule (136 unmatched pool players plus 15 matched players with too little recent history).
- `auction_rate(kind="baseline")` passed an all-false flag list to `fit_rate`, so a prior-only sold player's price was divided by a role-prior prediction and entered the median.
- Refitting after the fix moved the committed baseline rate by about 10% (0.998 to 1.102) and the 2025 diagnostic from 1.697 to 1.714.

## What Didn't Work

- Checking only the baseline's points and quantiles. The baseline tests compared season points and interval ordering; none inspected `Prediction.no_history`, so a hardcoded `False` passed every assertion.
- Reading the baseline's scoring path. The flag lives on `Prediction`, not in `_points` or `_fit_ratios`, so the scoring code looked correct. Only tracing `flags.append(prediction.no_history)` in `auction_rate` into `fit_rate` showed the bad sample.
- Assuming the model's rate was wrong too. The model already computed `_no_history(rows, player.cricsheet_id, cutoff)` at `src/auction/valuation/model.py:320`, so only the served baseline path was affected.

Session history shows the same class of mistake twice before: an early M2 requirements draft treated a squad player with no games as a literal zero season points, and the user rejected it because a no-history player is a distinct population, not a zero-valued one (session history). M3 also shipped a report variant that fitted on an empty training set and produced a plausible number instead of an error (session history).

## Solution

Baseline `predict` now computes the flag with the model's own rule instead of hardcoding it (`src/auction/valuation/baseline.py:122`):

```python
Prediction(
    player.cricsheet_id,
    matches,
    rate,
    (q10, q50, q90),
    _no_history(rows, player.cricsheet_id, cutoff),
    player.role,
    player.overseas,
)
```

`_no_history` is the single definition: no Cricsheet id, or fewer than three matches in the three years before the auction, with the window ending strictly before the cutoff (`src/auction/valuation/model.py:198`). `fit_rate` already excluded flagged rows (`src/auction/valuation/fmv.py:25`); the baseline simply never set the flag. Tests now assert a prior-only baseline player is flagged and a matched one is not (`tests/test_valuation_baseline.py:57`, `:72`), and that value rows carry the flag through `value_entries`, which `value_pool` delegates to (`tests/test_valuation_predict.py:81`).

## Why This Works

`Prediction` is the contract shared by `ValuationModel`, `BaselineModel`, `value_pool` and `auction_rate`. KTD19 makes the baseline a full substitute, with its own quantiles and its own FMV rate, so it must answer every field the model answers. Reusing `_no_history` keeps one source of truth and stops the baseline's definition drifting from the model's. The flag reaches the rate fit because `auction_rate` reads it from each prediction, and `fit_rate` drops flagged rows before taking the median.

This is also why the bug changed a shipped number rather than failing a test: the verdict was "not usable", so the baseline was the production path. A wrong flag produced a plausible rate, not an error.

## Prevention

- Test a fallback or substitute model against the primary model's full output contract, not just its headline number. For this pipeline: assert `no_history` on both a matched and an unmatched player, as `tests/test_valuation_baseline.py` now does.
- When a downstream fit filters on a contract field, cover the wiring, not only the filter. `tests/test_valuation_fmv.py:17` proves `fit_rate` drops flagged rows; the baseline test proves the baseline produces them.
- Treat a verdict that serves the baseline as production code. If the committed verdict is "not usable", every baseline field is the value callers receive, so review it with the same care as the model.
- Keep one owner for a per-player attribute. The model owns `_no_history`; callers, including a baseline, consume that rule rather than re-deciding or defaulting it (session history).

## Related Issues

- Originating plan: `docs/plans/2026-12-06-2047-feat-stage1-valuation-plan.md` (R10, KTD13, KTD19).
- The fix is on PR #5, open as of this writing.
- The committed report now carries the corrected rate: `reports/valuation-baseline.md`.
