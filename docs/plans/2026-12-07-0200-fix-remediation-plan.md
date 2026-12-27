---
title: Remediation of the six M1 to M4 findings - Plan
type: fix
date: 2026-12-07
topic: remediation
execution: code
---

# Remediation of the six M1 to M4 findings - Plan

## Goal

Fix the six problems found in the post-M4 review before M5 starts, so that the
2027 ceilings rest on linked player history, a fair-value curve that can price
stars, and a P(sold) estimate. The 2027 Mini Auction is on Dec 16, 2026; this
plan should take about a day.

## Ground rules

- **The 2026 backtest record is not re-run or edited.** `data/backtest/2026.json`
  and `reports/backtest-2026.md` describe the frozen `m4-freeze` pipeline. Every
  change below is judged on the 2023 to 2025 folds, as before. Since the record
  exists, 2026 may now be used for fitting, but still never as a test fold
  (M4 R13).
- **Each new candidate gets a success rule written down before it is scored**,
  and is scored once. A candidate that fails stays out. The rules are below.
- **Existing verdict rules do not change.** Only their inputs change (better
  identity links), and the verdicts are recomputed.

## The six fixes

### F1. Player identity linking (critical)

**Problem.** Cricsheet's `people.csv` holds scorecard names only (`C Green`).
The surname-plus-initial fallback treats `Cameron Green` as ambiguous because
`C Green` and `CJ Green` are both active. As a result the 2026 pool is 42% linked
and stars like Green, Steve Smith, Hasaranga and Finn Allen are valued from the
no-history prior.

**Fix.**
1. Add Cricsheet's register of alternate names, `names.csv`
   (https://cricsheet.org/register/names.csv, about 160 KB, same source and
   licence as `people.csv`), to `scripts/build_valuation_data.py`. Commit a
   subset limited to the ids in the committed `people.csv`, as
   `data/valuation/names.csv`.
2. In `identity.match_players`, add a tier after the exact scorecard-name match:
   an exact normalised full name against any alternate name, unique among
   people active in the two years before the auction. The pool-level uniqueness
   rule (one Cricsheet id per pool) still applies to every tier.
3. Hand-check any sold player priced at 2 Cr or more who is still unlinked, and
   add confirmed links to `data/valuation/id_overrides.csv`.

**Acceptance.**
- Cameron Green, Steve Smith, Wanindu Hasaranga and Finn Allen are linked in the
  2026 pool to the right person (checked against `key_cricinfo`).
- No Cricsheet id is shared by two players in any pool (existing test).
- The valuation report shows a higher match rate in every year, and lists the
  remaining unlinked players.

### F2. Fair value undervalues stars

**Problem.** FMV is one flat rate (1.102 lakh per point), so it scales linearly
with points. Real prices rise faster than linearly at the top, and the rate was
fitted on the smaller 2023 and 2024 purses. In the backtest, every one of the
largest overpays was a star.

**Candidates.**
- A (current): median price per point.
- B: power law, `log price = a + b log points`, fitted by median (0.5 quantile)
  regression on sold players with history.
- C: B, with price first divided by the auction's liquidity (sum of team
  starting purses divided by sum of open squad slots), then multiplied by the
  target auction's liquidity.

**Metric and rule (fixed before scoring).** Two folds: test on 2023 fitting on
2024, and test on 2024 fitting on 2023. The metric is the median absolute error
of `log(price / FMV q50)` on the test auction's sold players with history.
Take C if it beats A in both folds. Otherwise take B if it beats A in both
folds. Otherwise keep A. The 2025 mega auction is reported as a diagnostic only.
The served fit for later pools uses 2023, 2024 and 2026 (the mini auctions).

**Acceptance.** The chosen form, the fold numbers and the rule are in the
valuation report, and `value_pool` serves the chosen form.

### F3. The price model was served against its own verdict

**Problem.** `market.predict` served the linear price model although the market
report said it does not beat its baseline. So the backtest's pre-registered
price headline was "model". This was noticed only after the 2026 run, and the
fix (PR #10) merged 10 minutes after the record, without saying how the bug was
found. The hurdle model added in the same PR lost its pre-set test and is unused.

**Fix.**
1. Write `docs/solutions/logic-errors/served-model-must-follow-verdict.md`:
   what happened, the timeline, why the fix rests on 2023 and 2024 data alone,
   and that the record was left unchanged.
2. Remove `HurdlePrice` and its report section. Its result goes in the
   solutions note as a failed approach.
3. Add a test that each predictor `market.predict` serves matches the verdict
   line in the committed market report.

### F4. The stage-1 valuation model never beat its baseline

**Fix.** Re-run the M2 folds after F1 under the unchanged verdict rule (the model
must beat the baseline's Spearman in every one of 2023, 2024 and 2025), and
recommit `data/valuation/verdict.json`.

If it is still not usable, score one hybrid candidate, fixed here: the baseline's
per-match rate times the model's expected matches. (The model's matches part
beat the baseline in all three folds; its per-match part is the weak one.) Serve
the hybrid only if it beats the baseline's Spearman in all three folds.
Otherwise keep serving the baseline and say so.

### F5. P(sold) cannot be estimated

**Problem.** P(sold) needed a list of the players brought to the floor, which no
year has. But each year's feed pool (sold plus unsold) matches the published
shortlist in size: 402 against about 405 in 2023, 332 against 333 in 2024, and
575 against about 577 in 2025. The 2027 inputs will also be a shortlist.

**Fix.** Change the target to **P(sold | shortlisted)**. This reverses the M3
decision not to use the pool as a stand-in, so it needs your approval. It is a
different question from "sold once brought to the floor": a shortlisted player
who never comes up counts as unsold, which is what a bidder planning for
Dec 16 needs to know.
- Mark each year's pool as its shortlist in `meta.json`. Fit the logistic model
  and the base-price-band baseline on every pool row.
- Verdict folds 2023 and 2024 (2025 mega is a diagnostic). Score by log loss and
  Brier score. Serve the model only if it beats the baseline on log loss in both
  folds.
- Fits for 2027 may add 2026.

### F6. Process gaps

- Write `STRATEGY.md` with the goal, validation, metrics and non-goals from the
  roadmap, plus the current state.
- Record lessons in `docs/solutions/` for F1, F2 and F5 (F3 is covered above),
  and add terms to `CONCEPTS.md` (shortlist, liquidity, alternate name).

## Order

F1 first, because F2 and F4 depend on the links. Then F2, F4, F5, F3 and F6.
Everything goes on one branch with a commit per fix. Tests, lint and the
committed-report CI checks must pass at each commit.

## Out of scope

- M5 and M6, including sourcing the 2027 pool and team purses.
- Re-running or editing the 2026 backtest.
- Any model change beyond the candidates named above.
