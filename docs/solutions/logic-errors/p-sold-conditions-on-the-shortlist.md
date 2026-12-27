---
title: P(sold | shortlisted) needs a player-by-player reconciliation, not a matching count
date: 2026-12-07
last_updated: 2026-12-07
category: logic-errors
module: market model
problem_type: logic_error
component: p_sold
symptoms:
  - "Every year's meta.json claimed pool_is_shortlist: true on the strength of similar totals alone"
  - "The 2026 metadata said its 369-player pool's size was not even cross-checked against a published count"
  - "In 2023 and 2024, totals one to three apart hid five and seven players who were on only one side"
root_cause: data_integrity
resolution_type: code_fix
severity: high
tags: [market, p_sold, shortlist, reconciliation, population]
---

# P(sold | shortlisted) needs a player-by-player reconciliation, not a matching count

## Problem

M3 defined P(sold) as P(sold | brought to the floor), but no year has a floor
list, so P(sold) could not be estimated. Remediation F5 (PR #12) took the
feed's pool (sold players plus the feed's unsold list) as the published auction
shortlist and fitted P(sold | shortlisted) on it. The only evidence was that
the totals were close. The dataset builders wrote `pool_is_shortlist: true`
into every year's `meta.json`.

The pre-M5 gate (`docs/plans/2026-12-07-pre-m5-remediation-plan.md`, P0-1)
rejected this. Registered, shortlisted and called-to-the-floor players are
different populations. If registered players who never made the shortlist are
labelled unsold, P(sold | shortlisted) is biased, and a matching total cannot
show which players are in the pool.

## Symptoms

- The flag was a claim nobody had checked. The 2026 `meta.json` said the size
  of its 369-player pool was not cross-checked against a published count.
- The totals looked close but hid real differences. Reconciling against the
  official lists gave:

  | Year | List rows | Feed rows | Matched | On one side only |
  |---|---|---|---|---|
  | 2023 | 405 | 402 | 401 | 4 missing from the feed, 1 feed player on no list row |
  | 2024 | 333 | 332 | 328 | 3 missing, 2 extra in the feed, 2 excluded |
  | 2025 | 577 | 575 | 575 | 2 missing |
  | 2026 | 369 | 369 | 369 | none |

- The old note gave the 2025 shortlist as 574, with 577 including late
  additions. The official PDF has 577 rows, so even the reference total
  depends on which version of the list you count.

## What Didn't Work

- **Matching totals.** In 2024 a one-row difference hid seven players who were
  on only one side. The list PDFs also include late additions, so a list's
  length is not a stable reference.
- **Matching on name alone.** The feed keeps only one player per repeated name.
  In 2023 and 2025 (for example Akash Singh and Prince Yadav), the second list
  row with that name shows as missing, even though its namesake took the feed
  record (session history). This is the same weakness as
  [pool-unique-name-matching](pool-unique-name-matching.md): matching people
  across sources by name is fragile.
- **Keeping the shortlist label until the data was ready.** The session that
  fixed this first relabelled every year `shortlist_scope: "unknown"`, so the
  target read P(sold | feed pool). Only after a year passed reconciliation did
  it get the shortlist label back. The repo never claimed a population it could
  not prove (session history).

## Solution

PR #15 settled it:

- **Pinned sources.** The official auction-list PDFs are committed as
  `data/raw/<year>/iplt20_auction_list.pdf`. Each `meta.json` records the URL,
  announcement page, retrieval date and SHA-256 under `shortlist_source`.
- **Player-by-player matching.** `scripts/build_shortlist_reconciliation.py`
  makes an automatic match only when name, nationality and reserve price agree
  and the list's date of birth gives the feed's age, within one year, on the
  date the feed was fetched. Every hand decision sits in `DECISIONS` with a written
  reason. Both 2024 Shashank Singhs are excluded: the feed's sold id carries
  the younger player's age, but the purchase was widely reported as the
  1991-born player, so neither outcome is attributed. The output is
  `data/<year>/shortlist_reconciliation.csv`, with statuses `matched`,
  `missing_from_feed`, `extra_in_feed`, `excluded` and `ambiguous`
  (`src/auction/market/population.py:28`).
- **An enforced gate.** `population.problems()` rejects a year that claims the
  shortlist without `shortlist_scope: "reconciled"`, a pinned source whose hash
  matches, and a reconciliation whose feed rows equal `sales.csv`. It also
  rejects any unresolved `ambiguous` row (`src/auction/market/population.py:72`).
  `scripts/check_market_datasets.py` and `scripts/check_2026_dataset.py` run it
  in CI. `population.load()` raises instead of falling back
  (`src/auction/market/population.py:145`).
- **Matched rows only.** `MarketYear.p_sold_rows()` returns floor rows if a
  floor list exists, else only matched shortlist rows, else the whole feed pool
  under the `feed_pool` scope (`src/auction/market/features.py:80`). Each
  `Prediction` carries `p_sold_scope` (`src/auction/market/predict.py:58`), and
  the report, site and docs all use the label from `population.LABELS`.
- **Verdict unchanged.** On matched rows the model still beats the
  base-price-band sale-rate baseline in both verdict folds: log loss 0.468
  against 0.487 (2023) and 0.475 against 0.490 (2024), in
  `reports/market-model-baseline.md`. That is within 0.004 of the figures
  before reconciliation.

The reconciliation script needs `pdfplumber` (`uv run --with pdfplumber ...`)
and does not run in CI. CI checks the committed CSV and the pinned hashes.

## Why This Works

A conditional probability is only as good as its denominator. Matching each
player separately turns "this is the shortlist" from a belief into a file that
can be checked. The gate makes the label depend on that file, so a builder or a
new year cannot set the flag and silently restore the old assumption.
`population.carry_reconciliation()` keeps the reconciled fields when a builder
rewrites `meta.json`.

## Prevention

- `tests/test_market_population.py` covers the rule. A claimed shortlist
  without a reconciliation or scope fails, and an ambiguous, unlisted or
  tampered reconciliation fails. Every committed year must be reconciled, and
  only matched rows are scored. Don't weaken these tests to load a new year:
  reconcile that year, or mark it `shortlist_scope: "unknown"`.
- A new historical year gets its official list PDF committed and reconciled
  before it joins a P(sold) fit. Years with different scopes are never mixed in
  one fit (`usable_years` in `src/auction/market/sold.py:29`).
- When two sources describe the same population, compare them player by
  player, with missing, extra and ambiguous rows reported separately. A total
  can only flag a problem; it can't show the populations match.
- When calling `market.predict`, pass `on_floor=True` for every shortlisted
  player you want a P(sold) for. If a floor list is ever found for a year, it
  takes precedence.
