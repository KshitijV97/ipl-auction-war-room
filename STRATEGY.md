# Strategy

## Goal

Produce a bid ceiling for each player in the 2027 IPL Mini Auction (Dec 16,
2026, ₹130 Cr purse), with the uncertainty behind it, from a pipeline whose
every part has been tested against earlier auctions.

## How we know it works

- **Validation split:** the 2026 Mini Auction (₹125 Cr purse, 77 sold). It was
  scored once, by the frozen M4 pipeline, in `reports/backtest-2026.md`. That
  record is never re-run or edited. Later changes are judged on the 2023 to
  2025 folds, and 2026 may be used for fitting but never as a test fold.
- **Metrics:** the spec's section 7 targets, each against a simple baseline:
  P(sold) by log loss, price quantiles by pinball loss and 80% coverage, buyer
  by log loss, season points by rank correlation, and the FMV delta. Not raw
  MSE on price, which the spec's section 5 shows fails.
- **Rule for using a model:** it must beat its baseline in every verdict fold,
  under a rule written down before scoring. Otherwise the baseline is served,
  and the interface reads that decision rather than assuming it.

## Non-goals

- A live bidding bot, or anything that acts during the auction.
- Monte Carlo rollouts of set order and rival purses. Dropped for 2027 (14 Dec
  2026): the buyer probabilities do not enter the ceilings, and three tiers of
  targets plus `replan` cover backups deterministically.
- Tuning anything on the 2026 backtest result.

## Current state (2026-12-07)

| Part | Status | Served |
|---|---|---|
| Legality engine (M1) | done; replays 2026 cleanly | — |
| Price quantiles (M3) | model does not beat baseline | base-price-band baseline |
| Buyer (M3) | model beats baseline (2026: top-3 hit 0.455 vs 0.286) | conditional logit |
| P(sold \| shortlisted) (M3, F5; reconciled pools) | model beats baseline in both folds | logistic model |
| Season points (M2) | model and F4 hybrid do not beat baseline | baseline |
| FMV (M2, F2) | power_liquidity curve, chosen by pre-set rule; loose fit (about 2.7x median error), exponent 0.80 | power_liquidity curve |
| 2026 backtest (M4) | recorded once | — |

## What the pipeline cannot do well

- **Value stars from points.** Price depends on scarcity and bidding, and the
  FMV curve's exponent is below 1. Ceilings must combine FMV with the market
  price quantiles and P(sold), not use FMV alone.
- **Value players with no linked history.** About half of a mini-auction pool
  has no ball-by-ball history in the two years before the auction. Most of
  them are genuinely new; they get the role prior and are flagged.

## Next

Before M5 implementation, work through the [pre-M5 remediation gate](docs/plans/2026-12-07-pre-m5-remediation-plan.md). Its P0 checks cover the sale-probability population, the 2027 serving recipe, installed-package rules, and claims about the frozen backtest.

- **M5:** ILP ceilings under the section 4 constraints, using season points
  for value, the market quantiles and P(sold) for cost, and the buyer model for
  competition. Decide whether ceilings are for one franchise or all ten.
- **M6:** source the 2027 shortlist, team purses and retentions
  (`data/2027/`), refit with 2026 included per `data/serving/2027.json`, and
  publish the ceiling sheet. Done 14 Dec 2026: `reports/ceilings-2027.md`, with
  `reports/readiness-2027.md`.
