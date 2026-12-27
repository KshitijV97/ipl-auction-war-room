---
title: A fair-value curve fitted on predicted points comes out flatter than the market
date: 2026-12-07
category: logic-errors
module: stage-1 valuation
problem_type: modelling
component: fmv
symptoms:
  - "The biggest 2026 FMV overpays were all stars (Pathirana +1429 lakh, Livingstone +1056 lakh)"
  - "A power-law FMV fit gave an exponent of 0.80, not above 1"
root_cause: modelling
resolution_type: documented_limit
severity: medium
tags: [valuation, fmv, ceilings]
---

# A fair-value curve fitted on predicted points comes out flatter than the market

## Problem

FMV was one rate (lakh per predicted season point), so it scaled linearly with
points, and stars came out far below their prices. The expected fix was a curve
that rises faster than linearly.

## What was tried

Remediation F2 scored three forms on the 2023 and 2024 folds, with the choice
rule fixed beforehand: the flat rate, a power law in points, and a power law on
price per unit of auction liquidity (lakh per open squad slot across the
league). `power_liquidity` won both folds (1.055 against 1.181, and 1.387
against 1.390 median absolute log error) and is served. The 2024 margin is
noise.

The fitted exponent is 0.80. Price per point falls as points rise, so the curve
does not price stars above the flat rate.

## Why

The predictor is predicted points, which carry large errors (season Spearman
around 0.5 to 0.6). Regressing price on a noisy predictor pulls the slope
toward zero (regression dilution). Many players with decent predictions also
sell at base price because nobody bids, while stars sell high through scarcity
and competition, which points do not measure. The median error is about a
factor of 2.7 either way.

## How to apply

- Do not expect FMV alone to produce a usable ceiling for a star. In M5, take
  the market side from the price quantiles (calibrated: 2026 coverage 0.92) and
  P(sold), and use season points as the value side.
- Liquidity is an input for every pool. For 2027 it needs the team purses and
  retentions (`data/2027/teams.csv`), or `value_pool(..., liquidity=...)`.
