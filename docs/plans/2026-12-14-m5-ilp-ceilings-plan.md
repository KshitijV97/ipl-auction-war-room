---
title: M5 Stage 2 allocation engine - ILP bid ceilings - Plan
type: feat
date: 2026-12-14
topic: m5-ilp-ceilings
execution: code
---

# M5: ILP bid ceilings - Plan

## Goal Capsule

- **Objective:** For every player in a pool and every one of the ten teams, a bid ceiling: the highest price at which buying the player still leaves the team's best squad plan at least as good as passing. Every ceiling carries the P1-5 provenance fields and a calibration label.
- **Decisions (14 Dec 2026, user):** ceilings for all ten teams, not one franchise. Build the ILP and the 2026 replay check first. Add a light Monte Carlo over lot order and rival buyers afterwards, if time allows, run with the buyer model and with uniform weights (the P1-6 stress test).
- **Out of scope here:** the 2027 ceiling sheet itself (M6), the readiness note, and changes to `data/backtest/2026.json` or `reports/backtest-2026.md` (frozen).

## Definitions

**Value.** A player's value is his expected season points, the median of the served season-points interval (`value_pool`). Unspent purse is worth nothing after the auction, so the objective counts points only.

**Market price.** The served price band's median (`PriceBaseline`), or the FMV median if higher. The band only knows base price, so on its own it prices a 350-point player like any other at his base; FMV prices the points. An uncalibrated row's FMV is a role prior and is not used.

**Expected cost.** `p_sold * market price + (1 - p_sold) * base`, with P(sold | shortlisted). A player who does not sell can be had at base price.

**Best plan.** For team *t* with purse *B*, open slots *s* and open overseas slots *o*, the integer program

- maximise the sum of `value_i * x_i`,
- subject to: the sum of `cost_i * x_i` plus `b_min * f` is at most *B*; the sum of `x_i` plus *f* is at most *s* and at least `max(0, squad_min - squad_size)`; the sum of `overseas_i * x_i` is at most *o*,
- with each `x_i` binary and *f* (filler) a non-negative integer.

Filler stands for a replacement player bought at the lowest base price, `b_min` (₹30 L in 2027), with no points. It makes the minimum-remaining-budget reserve part of the program, so a plan is always feasible when the team can legally fill its squad. The overseas cap in the playing XI (4) constrains team selection, not squad building, and is not modelled.

**Ceiling.** `V_without` is the best plan's value with the player excluded. `V_with(p)` is the player's value plus the best plan for the rest after paying *p*, with one slot (and one overseas slot, if overseas) used. `V_with` does not increase as *p* rises. The ceiling is the lowest of three prices, each rounded down to the bid ladder, and records which one set it (`bound`):

- `plan`: the largest price with `V_with(p) >= V_without`;
- `market`: the larger of the band's 90th percentile and the FMV median (changed 14 Dec 2026 from both 90th percentiles; see M6 below);
- `legal`: the largest price for which `purchase_check` finds no failing rule (the reserve included).

If even base price fails the plan test, the team should not bid: ceiling `None`. On a tie the harder limit names the bound (legal, then market, then plan).

Why the market cap: points are the objective and money left after the auction buys nothing, so when a team's purse does not bind, the plan price runs up to its whole legal maximum. On the 2027 pool the first run (plan only) gave CSK a ₹25 Cr ceiling for a ₹75 L player. The market cap keeps the ceiling inside what the market pays; the plan still binds for teams whose purse or slots are tight (GT, PBKS, RCB in 2027).

**Provenance (P1-5).** Every input row carries:

- `history_status`: `linked` (linked, enough recent matches), `thin_history` (linked, fewer than three matches in three years) or `no_record` (no link);
- `link_source`: the identity tier, as `Link.source` records it (`exact`, `alias`, `initial`, `override`, `carried` or `none`);
- `fmv_calibrated`: false for every `no_history` row.

**Band-only ceiling (P1-5).** For a row with `fmv_calibrated = false` the season-points value is a role prior, and role priors come from small cells (in 2026, overseas ₹30 L batters were valued at 449 points from one training row). Such a row is left out of the plan, as a buy and as an alternative. Its ceiling is the band's q90 or the legal maximum, whichever is lower (briefly the band's median on 14 Dec 2026, reverted with the market cap) (`bound = band_only` or `legal`). The role-prior FMV median is never used.

## Units

### U1. Input contract (`auction.ceiling.inputs`)

`CeilingInput` rows joining the pool, `value_pool` and `market.predict`. `ValueRow` gains `link_source`. A builder for the 2027 target pool (through the serving manifest) and one for a recorded year (for the replay).

Tests: provenance mapping for each history status; expected cost formula; a no-history row is uncalibrated.

### U2. ILP and ceilings (`auction.ceiling.ilp`)

`best_plan` with `scipy.optimize.milp` (HiGHS, already a dependency of the model extra). `ceiling(...)` by binary search over the bid ladder. `team_ceilings(...)` for a whole pool, which solves `V_without` once per player only for players in the opening best plan (for others it equals the opening optimum).

Tests, independent of the historical replay (P1-7 exit check):

- the reserve: a team at 10 players with ₹300 L cannot bid past `300 - 7 * 30` for any player;
- squad full or overseas slots full gives `None`;
- a ceiling lies on the bid ladder;
- the indifference price on a hand-solved two-player example;
- a team that must buy players is never planned into an infeasible squad;
- the band-only ceiling, and the plan ignoring uncalibrated rows;
- the market cap, and a slack purse running the plan price up to the legal maximum.

### U3. The 2026 replay check (`auction.ceiling.replay`)

Retrospective, not a holdout: the frozen record stays as it is, and the report says so. Inputs use the 2026 cutoff and the pre-2026 training years (market 2023 to 2025; valuation as `value_pool(2026)` serves it).

The served FMV curve was fitted on 2023, 2024 and 2026 prices, so the replay refits it, in the served form, on 2023 and 2024 only.

For each team on its own, walk the sold lots of `sales.csv` in row order (not true lot order, so results are estimates). At each lot, if the team can legally buy at the real price *p*, buy if *p* is within the market cap and `V_with(p) >= V_without`, with the players still to come as the alternatives. Unsold players are left out: nobody signed them, so they have no realised season and would score zero.

Other teams are not re-simulated. At the end, missing mandatory slots are filled with filler at `b_min`. Compare with two naive strategies, "pay up to the band median" and "pay up to the FMV median", and with the team's real 2026 buys. Score by realised 2026 IPL season points of the players acquired (linked players only; unlinked buys count zero and are counted separately), and check every final squad with `final_squad_check`.

Exit check (roadmap M5): every replayed squad is legal, and the report states for how many teams the ceilings beat the naive strategy.

### U4. Report and CLI

`python -m auction ceiling-replay --out reports/ceiling-replay-2026.md`. Section on assumptions (filler, row order, single-team counterfactual, value = median points).

### U5 (if time allows). Light Monte Carlo

Rollouts over lot order and rival buyers, using `live.probabilities` with the buyer model and with `UniformBuyer`; report where ceilings differ materially. Separate PR.

## Progress (14 Dec 2026)

- U1 to U4 built on branch `feat/m5-ilp-ceilings`. `auction.ceiling.inputs`, `auction.ceiling.ilp`, `auction.ceiling.replay` and `auction.ceiling.report`; `python -m auction ceiling-replay`; a CI step diffs `reports/ceiling-replay-2026.md`.
- Replay result: all 40 squads legal (ceilings, two naive strategies and the real buys, for ten teams). The ceilings beat the band-median strategy for 5 of 10 teams and the FMV-median strategy for 9 of 10; league totals 9678, 8614 and 6310 realised points (real buys 7106). One season and a single-team counterfactual, so a sanity check, not evidence of accuracy.
- 2027 run (not committed; M6 publishes the sheet): about 4 seconds per team. Each team gets a ceiling only for the players in its best plan, as many as its open slots, plus band-only ceilings for uncalibrated rows. Backups get none until the Monte Carlo (U5) models losing targets to rivals.
- Open: U5 (Monte Carlo with the buyer model and uniform weights), the readiness note, M6.

## M6 (14 Dec 2026)

- `python -m auction ceiling-sheet 2027` publishes `reports/ceilings-2027.md` and `.csv`; CI regenerates both and fails on a difference.
- The first run showed the ten opening plans overlap almost completely (10 distinct first-choice players across the league), so each team gets **three tiers**: tier 1 is the opening plan, and tiers 2 and 3 drop every earlier tier's targets, as if rivals had bought them, and plan again from the same state (`ilp.backup_tiers`; the user chose three tiers). `python -m auction replan` re-solves one team from its live state.
- **Market cap changed to the medians** (user decision, 14 Dec 2026): the larger of the band median and the FMV median, and the band median for an uncalibrated row. With the 90th percentiles, FMV q90 ran about 3x its median because the season-points range starts at 0, giving Atharva Taide (base ₹30 L) an ₹11.40 Cr ceiling; the gate had warned against reading the FMV interval as an auction-price interval. The 2026 replay was rerun with the new cap: the ceilings now beat the band-median strategy for 3 of 10 teams (was 5) and the FMV-median one for 6 of 10 (was 9); league totals 6699 against band median 8614 and real buys 7106 (was 9678).
- **Market cap revised again** (user decision, 14 Dec 2026): the larger of the **band's 90th percentile** and the FMV median, and the band's 90th percentile for an uncalibrated row. The flaw was only the FMV's 90th percentile; the band is a distribution of real sale prices and its top is a fair limit. The median cap held players like Ghazanfar (₹4.60 Cr) and Deepak Chahar (₹5.60 Cr) to the typical price; they are now ₹12.00 Cr and ₹17.40 Cr, while Taide stays at ₹3.60 Cr. The cap was chosen on what a ceiling should mean, not on the replay, which cannot pick between caps because 2026 has been seen. Replay with this cap: 5 of 10 against band median, 9 of 10 against FMV median, league total 9678, identical to the M5 cap. A cap that lands a hair under a ladder price (band prices are base times exp of a log ratio, so ₹12.00 Cr came out as 1199.999… lakh) is rounded with a 1e-6 lakh slack so it keeps that step.
- **U5 dropped** (user decision, 14 Dec 2026: build it only if needed). Its value was backups when rivals take targets, which the tiers and `replan` give deterministically, and the buyer-model-against-uniform stress test, which does not apply because buyer probabilities do not enter any ceiling. Nothing could show a simulated ceiling to be better: no independent test exists.
- Readiness note: `reports/readiness-2027.md`, with coverage and error by history status, role and base-price band from `scripts/readiness_coverage.py`.

## Verification

- `uvx ruff check` and `uvx ruff format --check` on `src tests scripts`; `uv run --extra model pytest`.
- Manifest check and `serving-dry-run 2027` still pass.
- `data/backtest/2026.json` and `reports/backtest-2026.md` unchanged.
