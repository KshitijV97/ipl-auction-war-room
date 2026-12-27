# 2026 retrospective with current market code

Run on 7 December 2026 from the current `fix/remediation` checkout. This is a **retrospective diagnostic**, not a second one-shot backtest or an independent holdout. The frozen `m4-freeze` record remains in `data/backtest/2026.json` and `reports/backtest-2026.md`.

The market fits below use 2023, 2024 and 2025 as training auctions and score 2026. The current verdict selectors choose `PriceBaseline` and `SoldModel` from the 2023 and 2024 folds. No 2026 row was used to fit these market predictors. These are results inspected after the original backtest and after later code changes, so they must not be used to select another model.

| Check | Rows | Current predictor | Comparator | Reading |
|---|---:|---:|---:|---|
| Price given sale, pinball (lower better) | 77 | 0.2133 served base-price lookup | 0.242 frozen linear-model headline | The baseline was already measured as the comparator in the frozen record; this is its current serving value. |
| Price given sale, 10th–90th coverage | 77 | 0.9221 served lookup | 0.935 frozen linear model | Both bands are wider than an 80% nominal target on this auction. |
| P(sold \| shortlisted), log loss (lower better) | 369 | 0.4833 logistic model | 0.4869 base-price-band sale rate | A small retrospective gain. Recomputed after the pools were reconciled with the official lists: all 369 rows of 2026 matched, and training used matched 2023 to 2025 rows only (first run on the unreconciled feed pool: 0.4844 / 0.4870). |
| P(sold \| shortlisted), Brier (lower better) | 369 | 0.1537 logistic model | 0.1548 sale-rate baseline | The difference is also small on squared-probability error (first run: 0.1541 / 0.1549). |
| Buyer given sale, log loss (lower better) | 77 | 2.2366 conditional logit | 2.3026 uniform | Reproduces the frozen buyer comparison to rounding. |
| Buyer given sale, top-three hit | 77 | 0.4545 conditional logit | 0.2857 uniform | Uses pre-auction team states, not a live sequence of purses. |

The deterministic 2026 replay was also regenerated with `python -m auction replay data/2026`; it was byte-for-byte identical to `reports/2026-mini-auction-replay.md`.

The current FMV curve is **not scored here**: its served parameters were fitted with 2026 sale prices after the frozen record. Scoring it on those same prices would be in-sample evidence. The complete current pipeline and any M5 bid ceiling still lack a fresh prospective test. The [pre-M5 remediation gate](../docs/plans/2026-12-07-pre-m5-remediation-plan.md) lists what must be settled before using these outputs for ceilings.
