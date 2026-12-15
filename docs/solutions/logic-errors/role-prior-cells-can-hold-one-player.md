---
title: A role prior can come from a single training player, so never price or plan on it
date: 2026-12-14
category: logic-errors
module: stage-1 valuation
problem_type: logic_error
component: data_model
symptoms:
  - "The first M5 plans bought overseas ₹30 L batters with no usable history ahead of proven players"
  - "Their predicted season points (449) came from one newcomer in the training seasons"
  - "Role-prior FMV intervals turned that into bid ceilings far above what such players sell for"
root_cause: missing_validation
resolution_type: code_fix
severity: high
tags: [valuation, prior, no-history, ceilings, small-samples]
---

# A role prior can come from a single training player, so never price or plan on it

## Problem

A player with no usable ball-by-ball history (`thin_history` or `no_record`) gets his season points from the R10 role prior, `Prior` in `src/auction/valuation/model.py`: the mean of newcomers in the training seasons with the same role, origin and base-price band.

`Prior.lookup` uses that exact cell whenever it exists, however few players it holds. It only falls back to role and origin, then role, then everyone, when the cell is empty. So a cell with one newcomer who had a big season sets the prediction for every player like him. The M5 plan records the case that exposed it: overseas ₹30 L batters were valued at 449 points from one training row. The squad plan, which maximises predicted points, then bought them first.

## Fix

The fix is in the ceilings, not in the prior:

- A row is `fmv_calibrated = False` when its value is only a prior (`src/auction/ceiling/inputs.py`). Such rows are left out of every squad plan, as a buy and as an alternative (`best_plan` in `src/auction/ceiling/ilp.py`).
- They get a band-only ceiling: the price band's 90th percentile, capped by the legal limit. The band depends only on base price and comes from real sale prices. The role-prior FMV is never used.
- The 2026 ceiling replay never buys an uncalibrated player either.
- `test_the_plan_ignores_uncalibrated_rows` and `test_fmv_prices_the_points_of_a_calibrated_row_only` in `tests/test_ceiling.py` pin both rules.

In the published 2027 sheet, this covers 100 of the 282 players.

## Prevention

- **Treat a no-history player's season points as a rough range, never a point value.** Any new consumer of `value_pool` output must check `fmv_calibrated` (or `history_status`) and keep prior-only rows out of anything that ranks, buys or prices by points. Examples: team-specific values, a new replay strategy, or scoring the 2027 sheet. The ceilings are the only place guarded today.
- **The prior itself is not fixed.** A minimum cell size, falling back to role and origin below it, would make the prior less noisy. It was not built before the 2027 auction because it changes the published points ranges and needs its own evaluation on the 2023 to 2025 folds. `PriorStats.n` already records each cell's size.
- **The readiness note** (`reports/readiness-2027.md`, "The no_record rows look good but are not") shows why coverage figures for these rows flatter them.

## Related

- [The served FMV curve holds 2026 prices](served-fmv-curve-holds-2026-prices.md): another case where a served artifact is fit for one use and not another.
- [Scorecard names need alternate names](scorecard-names-need-alternate-names.md): unlinked players fall back to the role prior, so a missed link also lands here.
