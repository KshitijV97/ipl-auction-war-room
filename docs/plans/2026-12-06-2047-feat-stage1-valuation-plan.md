---
title: IPL Stage 1 Player Valuation - Plan
type: feat
date: 2026-12-06
topic: stage1-valuation
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-brainstorm
execution: code
---

# IPL Stage 1 Player Valuation - Plan

## Goal Capsule

- **Objective:** Before the 2027 Mini Auction (Dec 16, 2026), every player in an auction pool has an estimate of what he will contribute next IPL season and what that is worth in lakh, with intervals and an honest verdict on whether the estimate beats a naive one.
- **Product authority:** The repo owner (the user running the auction analysis). This plan covers milestone M2 only. The 2026 backtest (M4), the bid-ceiling allocation engine (M5) and the 2027 ceilings sheet (M6) are separate work and not active scope.
- **Means:** Expected fantasy points per season built from ball-by-ball T20 data, converted to lakh by a market rate (KTD1, KTD4, KTD5, KTD13).
- **Execution profile:** About four working days (R21). Ships as one PR on branch `feat/stage1-valuation-requirements` (PR #5), units in order U1 to U8. Units U2 and U5 are test-first. U1 and U3 start with a short data check whose result decides a detail before code depends on it.
- **Stop conditions:**
  - Stop and ask the user before each web download (R4). That covers every Cricsheet zip and the register.
  - Stop if any step reads the 2026 IPL season as a target, or the 2026 auction's prices, before M4 is recorded (R6).
  - Stop and ask if the U3 identifier check finds neither register key lines up with the feed's player ids and the name fallback matches under 80% of any year's sold players.
  - Stop and ask if the derived match table (KTD10) compresses to more than 25 MB.
- **Who finishes:** An external coding agent (OpenCode) builds U1 to U8 from this plan on the branch above. The user approves each download, reviews `reports/valuation-baseline.md`, and merges.
- **Open blockers:** None.
- **Product Contract preservation:** restructured, no scope change. Outstanding Questions were answered in place by KTD11, KTD12, KTD13, KTD14, KTD16 and KTD17, and the section now holds only implementation-time unknowns. R11 and the Summary now say the FMV rate is fitted on "earlier auctions" rather than "2023 to 2025", matching the confirmed choice to keep the 2025 mega auction out of the rate (KTD13). All other Requirements, AEs and Key Decisions KTD1 to KTD8 are unchanged. Planning decisions are numbered from KTD9 so they don't collide with the Key Decisions.

---

## Product Contract

### Summary

A Stage 1 valuation that predicts each auction-pool player's next IPL season in fantasy points: expected points per match times expected matches played, with intervals. It learns from IPL, men's T20Is, the Syed Mushtaq Ali Trophy and the major overseas T20 leagues, using only matches played before each auction's date. A points-to-lakh rate fitted on earlier auctions turns points into a Fair Market Value (FMV).

### Problem Frame

M5's allocation engine maximises the summed value of a squad and turns that into a bid ceiling per player, and M4 is meant to report the FMV delta (price paid minus FMV). Both need a value per player that is independent of what the market paid. The repo has none. M3's market model predicts price, buyer and P(sold) from market-visible facts only, and its price model did not beat a base-price-band baseline (`reports/market-model-baseline.md`).

Mini-auction pools are dominated by uncapped Indians and overseas players, many with little or no IPL history. A valuation built on IPL matches alone would leave much of the pool unvalued, so the data has to reach domestic and overseas T20 cricket. The deadline is tight: M4, M5 and M6 still follow this work before Dec 16.

### Key Decisions

- KTD1. **Impact is fantasy points, not WAR or runs above average.** A fixed public scoring table is computable from ball-by-ball data and comparable across batters, bowlers and all-rounders without a replacement-level model. Governs R7, R8. (session-settled: user-approved — chosen over WAR and phase-adjusted runs above average: concrete, role-comparable and buildable inside the time box)
- KTD2. **Data covers IPL, T20Is, SMAT and the major overseas leagues.** Mini-auction pools need domestic and overseas history to be valued at all. Governs R1, R3. (session-settled: user-approved — chosen over IPL + T20Is + SMAT and IPL only: coverage of the pool outweighs the extra ingest and matching)
- KTD3. **The bar is beating a last-season baseline in every held-out season.** Mirrors M3's verdict rule, so M5 knows whether to trust the model or fall back. Governs R13, R14, R15. (session-settled: user-approved — chosen over a fixed Spearman threshold and report-only)
- KTD4. **FMV lives in M2.** M4 should freeze and score, not design a conversion, and M5 should read a lakh figure directly. Governs R11, R12. (session-settled: user-approved — chosen over deferring the conversion to M4 or M5)
- KTD5. **Value is per season, not per match.** A player who rarely gets picked is worth less than a regular of the same per-match quality. Governs R8, R13. (session-settled: user-approved — chosen over per-match points with selection left to M5)
- KTD6. **Players with no usable history get a flagged role prior.** Every pool player gets a value, so M5 can still bid on uncapped unknowns, and the flag shows the value is a prior. Governs R10. (session-settled: user-approved — chosen over excluding them and a hand-maintained match list)
- KTD7. **About four days, cutting leagues before anything else.** Leaves roughly six days for M4, M5 and M6. Governs R21. (session-settled: user-approved — chosen over a three-day baseline-grade build and a six-day full-scope build)
- KTD8. **The model family is planning's choice.** The spec's gradient-boosted models are a suggestion, not a requirement. A simpler model that clears R14 is acceptable.

### Requirements

**Data and player identity**

- R1. Ingest ball-by-ball data for the IPL, men's T20Is, the Syed Mushtaq Ali Trophy and the major overseas T20 leagues (BBL, PSL, CPL, SA20, ILT20, The Hundred, Vitality Blast, MLC).
- R2. Every auction-pool player in 2023, 2024, 2025, 2026 and the 2027 pool when it exists is linked to his ball-by-ball identity where one exists. The match rate per year is reported, and every unmatched player is listed.
- R3. Performances from different competitions are put on a common scale with a per-competition strength adjustment, estimated from data rather than set by hand.
- R4. Every data source records where it came from, and each web download is approved by the user before it runs.

**Leakage**

- R5. A valuation made for an auction uses only matches completed before that auction's date.
- R6. The 2026 IPL season is never used as a training or evaluation target, and the 2026 auction's prices are never used to fit the FMV rate, until M4's single test has been run and recorded. After that, the valuation used for 2027 is refit once with 2026 included, and no 2026 result changes any earlier choice.

**Impact target**

- R7. Fantasy points are computed with one fixed public T20 scoring table, recorded in the repo and applied unchanged to every season and competition.
- R8. A player's season value is expected points per match times expected matches played in the next IPL season. Each component is predicted separately and can be reported on its own.

**Predictions**

- R9. For each player in an auction pool, M2 gives expected matches, expected points per match, and expected season points with 0.1, 0.5 and 0.9 quantiles.
- R10. A player with no usable ball-by-ball history, or whose identity cannot be matched, gets the average season points of comparable past newcomers (same role, Indian or overseas, same base-price band) with wide intervals, and his row is flagged as having no history.
- R11. For each player in an auction pool, M2 gives an FMV in lakh with an interval, from a points-to-lakh rate fitted on earlier auctions' sold players' prices against M2's own pre-auction predictions for them.
- R12. M5 and M4 can obtain all of R9 to R11 for any auction pool, including the 2027 pool, through one interface.

**Evaluation**

- R13. The model is scored on the 2023, 2024 and 2025 IPL seasons, each with features cut at that season's auction date. The scored players are everyone in an IPL squad that season. A squad player who plays no match counts as zero season points. Players in no squad are not scored.
- R14. The metric is Spearman rank correlation between predicted and realised season points. The model is usable by M5 only if it beats the baseline in every one of the three held-out seasons.
- R15. The baseline is last IPL season's points, else the player's career average across competitions after strength adjustment, else the role prior of R10.
- R16. Each component of R8 is also reported against its own naive counterpart, so a failure can be traced to per-match quality or to playing time.
- R17. The report states row counts per season and the share of scored players valued from a prior (R10), and it reproduces byte for byte from a fresh run, as M3's report does.
- R18. If the model does not clear R14, M2 still ships, and its interface (R12) serves the baseline instead, with the verdict recorded.

**Integration with M3**

- R19. M2's season points can fill the impact place M3 reserved (M3 plan R7) without changing M3's data build.
- R20. M2 does not change any M3 verdict.

**Delivery**

- R21. The first complete M2, meaning R1 to R20 with a reduced league set if needed, ships in about four working days. If it runs late, the smaller overseas leagues are dropped first (keeping IPL, T20Is, SMAT, BBL, PSL and SA20), and any tuning loop is skipped. The verdict of R14 still decides what M5 uses.

### Acceptance Examples

- AE1. **Covers R5.** Given the 2024 auction was held on Dec 19, 2023, when valuing a player for it, then a SMAT match he played in January 2024 is not in his features.
- AE2. **Covers R13.** Given a player bought in the 2024 auction who sat on the bench all season, when the 2024 season is scored, then he is scored with zero season points. A registered player who went unsold and joined no squad is not scored.
- AE3. **Covers R10.** Given an uncapped Indian all-rounder at a 30 lakh base with no matched ball-by-ball history, then his season points are the average for past uncapped Indian all-rounder newcomers in that base-price band, his intervals are wider than those of matched players, and his row is flagged.
- AE4. **Covers R6.** Given M4 has not recorded its result, when any step asks for the 2026 IPL season as a target or for 2026 auction prices, then it refuses and names R6.
- AE5. **Covers R14, R18.** Given the model beats the baseline on 2023 and 2025 but not on 2024, then the verdict is not usable and the interface serves the baseline.

### Scope Boundaries

- The 2026 backtest, FMV delta report and calibration (M4) are out of scope. M2 supplies the FMV that M4 scores.
- Bid ceilings, the ILP and Monte Carlo rollouts (M5) are out of scope.
- Phase-of-play adjustment (powerplay, middle, death), WAR and runs above average are deferred.
- Injury history, international availability windows and news-driven adjustments are deferred.
- Women's cricket, first-class and List A data are out of scope.
- Changing M3's models or features is out of scope (R20).
- Sourcing retention lists is out of scope (KTD16).
- Considered and not built: a tuning loop over model settings (`/ce-optimize`). The time box rules it out (R21). Revisit after M5 if the verdict is close.
- Considered and not built: gradient-boosted models. Three target seasons are too few rows to justify them over the shrinkage model (KTD12). Revisit if the simple model loses to the baseline by a wide margin.

### Dependencies / Assumptions

- Cricsheet publishes men's ball-by-ball JSON for every competition in R1, as `<code>_male_json.zip` (IPL `ipl`, T20Is `t20s`, SMAT `sma`, BBL `bbl`, PSL `psl`, CPL `cpl`, SA20 `sat`, ILT20 `ilt`, The Hundred `hnd`, T20 Blast `ntb`, MLC `mlc`). Each match carries dates, a per-name registry id, the players list and fielders on dismissals. The data is licensed ODC-By 1.0, which needs attribution.
- Cricsheet's `people.csv` maps each registry id to external keys including `key_bcci`, `key_pulse` and `key_cricinfo`. It hasn't been checked yet whether either of the first two equals the iplt20 feed's `player_id` (U3 checks this first).
- M3's datasets (`data/2023` to `data/2026`) supply the auction pools, base prices, roles, origin and sold prices.

### Outstanding Questions

**Deferred to Implementation**

- Which register key, if any, equals the feed's `player_id`. U3 finds out, and the name fallback covers the rest.
- The recency half-life and shrinkage strength (KTD12). Use the stated defaults unless a value is plainly broken on the 2023 fold, and record any change in the report.

### Sources / Research

- `ipl_auction_system_specification.md` sections 3, 5, 7 and 8.1 (FMV delta, phase-of-play note, the Stage 1 valuation engine).
- `docs/plans/2026-12-06-1837-feat-market-model-baseline-plan.md` (M3: verdict rule, 2026 guard, reserved impact place).
- `reports/market-model-baseline.md` (M3 results: price model not usable, buyer usable, P(sold) not evaluable).
- `src/auction/market/features.py` (pre-auction inputs; `TeamRow.impact_score` placeholder).
- https://cricsheet.org/downloads/, https://cricsheet.org/register/, https://cricsheet.org/format/json/, https://cricsheet.org/licensing/ (competition codes, registry ids, JSON keys, ODC-By licence).
- Auction dates: 2023 auction Dec 23, 2022 (Kochi); 2024 auction Dec 19, 2023 (Dubai); 2025 mega auction Nov 24 to 25, 2024 (Jeddah); 2026 auction Dec 16, 2025 (Abu Dhabi); 2027 auction Dec 16, 2026. The 2024 to 2026 dates were confirmed in press reports (ESPNcricinfo, Gulf News). The 2023 date still needs a source recorded in U4.

---

## Planning Contract

### Key Technical Decisions

- KTD9. **A new `auction.valuation` package sits beside `auction.market` and reuses the `model` extra (numpy, scipy, scikit-learn).** No new runtime dependency. The CLI imports it lazily, the same way `market-report` does. Spearman comes from `scipy.stats.spearmanr`.
- KTD10. **Raw Cricsheet downloads are git-ignored. The repo commits a compact derived table plus its source record.** Per player per match, it holds raw counting stats (not points) for every R1 competition from 2020-01-01 on, in `data/valuation/player_matches.csv.gz`. Next to it, `data/valuation/sources.json` lists each zip's URL, download date, match count and SHA-256. CI and the report then run offline. Rebuilding needs the downloads again. Points are computed at load time from the stats, so changing the scoring table needs no rebuild. (session-settled: user-approved — chosen over committing the raw zips: keeps the repo small and CI offline)
- KTD11. **Identity matching tries the register's keys first, then names, then a hand-checked override file.** Order:
  1. A feed `player_id` equal to `key_bcci` or `key_pulse`, whichever U3 shows lines up.
  2. A normalised full name (the M3 builder's `norm`), unique among people who played a T20 in the two years before the auction. A name shared by two people is not matched by name.
  3. `data/valuation/id_overrides.csv`, with columns `player_id`, `cricsheet_id` and a note, used only for leftovers someone has checked by hand.

  A committed subset of `people.csv` (only ids that appear in the match table) keeps U3 offline. (session-settled: user-approved — chosen over name-only matching: register keys are exact when they line up)
- KTD12. **The valuation is a shrinkage model, not gradient boosting.** It has four parts:
  1. Per-match points are a recency-weighted mean over the player's T20 matches before the cutoff, with a half-life of 365 days. Each match is scaled by its competition's strength factor (KTD14).
  2. That mean is shrunk toward the role prior of R10 with weight `n / (n + k)`, where `n` is the weighted match count and `k` = 8.
  3. Expected matches comes from a small linear model, clipped to the range 0 to 16. Its inputs are last IPL season's appearance share (0 if absent), weighted T20 matches in the last 365 days, overseas flag and role. It is fitted on the other target seasons. Base price is left out because scored players who were retained rather than bought have none.
  4. Quantiles of season points come from the 0.1, 0.5 and 0.9 quantiles of the ratio realised / predicted on the training seasons, with predicted points floored at 1 so benched players (0 points) give a ratio of 0 rather than an error. The quantiles multiply the point estimate, and q10 is clipped at 0. Players with no history (R10) take the empirical quantiles of their prior group.

  Role and overseas come from `data/<Y>/sales.csv` for pool players. For a scored player outside the pool (a retained player who appeared), they are inferred from history before the cutoff:
  - Role: Wicketkeeper if he has any stumping. Otherwise Bowler if he averages 12 or more legal balls bowled per match and under 10 balls faced. All-Rounder if he averages 12 or more balls bowled and 10 or more faced. Batter otherwise.
  - Overseas: Indian if he has any SMAT appearance or any T20I for India, and overseas otherwise.

  Each fold fits only on the other target seasons, the same leave-one-season-out rule M3 used. (session-settled: user-approved — chosen over gradient boosting: three target seasons are too few rows)
- KTD13. **The FMV rate is a single lakh-per-point ratio fitted on mini auctions only.** The rate is the median of `price / predicted season points` over sold players with history in the 2023 and 2024 mini auctions. FMV = rate × season points, and its interval uses the 0.1 and 0.9 point quantiles. The 2025 mega auction is shown in the report as a diagnostic ratio and is not used in the rate. 2026 is refused for the rate (R6). After M4, the rate is refit with 2026 added. A median ratio is robust to the few marquee prices that would dominate a mean or a least-squares fit. (session-settled: user-approved — chosen over pooling the mega auction: matches M3's treatment of 2025)
- KTD14. **Competition strength is estimated from players who appear in both a competition and the IPL.** For each competition, the factor is the median of `IPL points per match / competition points per match` over players with at least 5 matches in each within the 3 years before the cutoff. The IPL is fixed at 1.0. A competition with fewer than 15 such players takes the median of the other non-IPL factors. Factors are recomputed per cutoff date, so a fold never sees later matches.
- KTD15. **The scoring table is the project's own, modelled on the Dream11 T20 classic values, and pinned in `rules/fantasy_points.json` with its source and date.** Published Dream11 values disagree across sources. Ranking players only needs the table to be fixed, not to match Dream11 exactly. Values are in U2. (session-settled: user-approved — chosen over chasing the live Dream11 page: consistency is what ranking needs)
- KTD16. **A season's squad is everyone who appeared in it, plus that season's auction buys who never appeared (scored zero).** Appearance means the player is named in the Cricsheet players list for an IPL match of that season, which includes impact substitutes. Retained players who never played are not scored. Neither are auction buys that U3 could not link to a Cricsheet id, because their realised points can't be computed. The report counts both. This is an accepted gap, not a sourcing task. (session-settled: user-approved — chosen over sourcing retention lists: saves a data task inside the time box)
- KTD17. **History runs from 2020-01-01. Targets are only the 2023, 2024 and 2025 seasons.** Training on the Impact Player era alone avoids learning pre-2023 playing patterns. Recency weighting makes older history count for less. Season year Y means the IPL season played in Y, valued at the auction held before it. (session-settled: user-approved — chosen over pre-2023 targets: Impact Player rule changed who plays)
- KTD18. **The 2026 guard copies M3's: a `HoldoutError` that names R6.** It is raised by the target loader for season 2026, by the FMV fit for auction 2026 prices, and by any fold builder handed 2026. Valuing the 2026 pool itself is allowed, because M4 needs it and it reads only pre-auction history.
- KTD19. **Verdict and fallback mirror `auction.market.evaluate`.** The model is usable when it beats the baseline on Spearman in all three seasons. The interface reads a committed verdict computed by the report run, not a fresh evaluation on every call, and serves baseline values when the verdict is not usable (R18). This stays cheap for M5 and can't drift between calls. The baseline is a full substitute: it gets its own quantiles (KTD12 part 4's ratio method applied to baseline predictions) and its own FMV rate (KTD13's median ratio fitted on baseline predictions). That way, serving it never mixes the model's interval or rate with baseline points.
- KTD20. **Values for a past pool never see that pool's own season.** For a year in 2023 to 2025, the interface fits on the other two target seasons, exactly as that year's evaluation fold does. For 2026 and later it fits on all three. M4 and any later use of past-year values then can't leak realised outcomes.

### High-Level Technical Design

The pipeline has five stages, and each one cuts history at the auction date before using it.

```mermaid
flowchart TB
  Z[Cricsheet zips, git-ignored] --> B[U1 build: player_matches.csv.gz + sources.json]
  P[people.csv subset + id_overrides.csv] --> I[U3 identity: feed player_id to cricsheet id]
  B --> H[U4 history before auction date]
  S[rules/fantasy_points.json] --> F[U2 scoring: points per row]
  F --> H
  I --> H
  D[data/YEAR sales.csv: pool, base, role, origin, price] --> I
  H --> M[U5 model and baseline: per-match x matches, quantiles, prior]
  M --> E[U6 evaluation: Spearman per season, components]
  M --> V[U6 FMV rate from 2023 + 2024 prices]
  E --> R[U7 report + committed verdict]
  V --> R
  R --> X[U7 interface: value pool YEAR, model or baseline]
```

Fold logic for target season Y in {2023, 2024, 2025}, as directional pseudo-code:

```text
cutoff = auction_date(Y)
history = matches with date < cutoff            # R5, KTD14 strength uses the same cutoff
fit matches-model and error quantiles on target seasons {2023,2024,2025} - {Y}
predict every scored player of season Y (KTD16 squad)
score Spearman(model) vs Spearman(baseline) on season-Y realised points
```

### Output Structure

```text
src/auction/valuation/
  __init__.py
  holdout.py        # auction dates, HoldoutError, guards (U4)
  scoring.py        # fantasy points from counting stats (U2)
  identity.py       # player_id -> cricsheet id (U3)
  history.py        # load table, cutoff, strength factors, season targets (U4)
  model.py          # shrinkage model, matches model, quantiles, prior (U5)
  baseline.py       # R15 baseline (U5)
  evaluate.py       # folds, Spearman, component scores, verdict (U6)
  fmv.py            # rate fit and FMV (U6)
  predict.py        # one interface for M4/M5 (U7)
  report.py         # Markdown report (U7)
scripts/
  build_valuation_data.py
  check_valuation_data.py
data/valuation/
  player_matches.csv.gz
  people.csv
  id_overrides.csv
  sources.json
  auction_dates.json
  verdict.json
rules/fantasy_points.json
reports/valuation-baseline.md
tests/test_valuation_*.py, tests/valuation_helpers.py
```

### Assumptions

- The Cricsheet JSON players list for an IPL match names the XI plus any impact substitute (format pages list `players`, `supersubs` and `replacements`). If impact substitutes turn out to sit only under `replacements`, U1 adds them to appearances.
- IPL squads are about 14 matches per team per season in 2023 to 2025, so clipping expected matches at 16 never binds for a real player.

### Sequencing

U1 and U2 have no dependency on each other. U3 needs U1's people subset. U4 needs U1 to U3. U5 needs U4. U6 needs U5. U7 needs U6. U8 (CI) comes last. If the time box slips, the R21 league cut is made in U1 by removing competition codes from the build list, and nothing downstream changes.

---

## Implementation Units

### U1. Cricsheet ingest and derived match table

**Goal:** Turn the approved Cricsheet zips into the committed per-player per-match table and its source record.

**Requirements:** R1, R4, KTD2, KTD10, KTD17.

**Dependencies:** None.

**Files:** `scripts/build_valuation_data.py`, `data/valuation/player_matches.csv.gz`, `data/valuation/sources.json`, `data/valuation/people.csv`, `.gitignore` (add `data/raw/cricsheet/`), `tests/test_valuation_build.py`.

**Approach:**
1. Ask the user to approve each download, naming file, URL and approximate size. Download into `data/raw/cricsheet/`. Files are `<code>_male_json.zip` for the codes in Dependencies, plus `people.csv` from the register.
2. Parse each match JSON with the standard library only (`zipfile`, `json`, `gzip`). Keep matches dated on or after 2020-01-01.
3. Write one row per player per match: competition code, match id, date, season, Cricsheet id, team, and these counting stats:
   - Batting: runs, balls faced, fours, sixes, dismissed.
   - Bowling: legal balls bowled, runs conceded (excluding byes and leg byes), wickets (excluding run outs), bowled-or-lbw wickets, maidens.
   - Fielding: catches, stumpings, direct run outs, indirect run outs.

   Every player in the players list gets a row, including ones who did nothing.
4. Sort rows by date, match id and Cricsheet id, and gzip them with a fixed mtime of 0 so the bytes are reproducible.
5. Write `sources.json` (URL, download date, match count, SHA-256 per zip, licence ODC-By 1.0 with attribution text). Write the `people.csv` subset holding only ids present in the table.
6. Before the full build, print the compressed size of one competition and project the total. Apply the 25 MB stop condition from the Goal Capsule.

**Patterns to follow:** `scripts/build_market_datasets.py` (raw-to-committed builder, sources recorded in metadata).

**Test scenarios:** (on two or three hand-written match JSON fixtures in `tests/fixtures/cricsheet/`)
- A batter with 4 runs off 2 balls including one four, caught by fielder X, gets runs 4, balls 2, fours 1, dismissed true. X gets catches 1.
- A wide adds to the bowler's runs conceded but not to legal balls. A bye adds to neither.
- A run out with two fielders credits the first as indirect and the second as indirect. A run out with one fielder credits that fielder as direct.
- A player named in the players list who neither bats nor bowls still gets a row of zeros.
- A match dated 2019-12-31 is dropped and one dated 2020-01-01 is kept.
- Building the same fixtures twice gives byte-identical gzip output.
- A maiden is six legal balls in an over with zero runs conceded off the bat and no wides or no-balls.

**Verification:** The table loads, row counts per competition match `sources.json`, and the build is byte-reproducible.

### U2. Fantasy points scoring

**Goal:** Compute fantasy points for any row of the match table from the pinned table.

**Requirements:** R7, KTD1, KTD15.

**Dependencies:** None.

**Files:** `rules/fantasy_points.json`, `src/auction/valuation/scoring.py`, `tests/test_valuation_scoring.py`.

**Approach:** `rules/fantasy_points.json` holds these values, a `source` naming the Dream11 T20 classic system as the model, and the date pinned:
- Appearance: +4 for every player in the players list.
- Batting: run +1, four bonus +1, six bonus +2, 30 runs +4, 50 runs +8, 100 runs +16. The milestones don't stack: 100 earns 16, not 4 + 8 + 16. Dismissed for 0 is −2.
- Bowling: wicket (excluding run out) +25, bowled or lbw bonus +8, 3 wickets +4, 4 wickets +8, 5 wickets +16 (not stacking), maiden +12.
- Fielding: catch +8, 3 or more catches bonus +4 once, stumping +12, direct run out +12, indirect run out +6.
- Economy, for 2 or more overs bowled: under 5 is +6, 5 to 5.99 is +4, 6 to 7 is +2, 10 to 11 is −2, 11.01 to 12 is −4, above 12 is −6.
- Strike rate, for 10 or more balls faced: above 170 is +6, 150.01 to 170 is +4, 130 to 150 is +2, 60 to 70 is −2, 50 to 59.99 is −4, below 50 is −6.
- Simplifications recorded in the file: the duck penalty and strike-rate points apply to every player regardless of role, and The Hundred is scored with the same table.

**Execution note:** Write these tests first; the table is the contract every later number rests on.

**Patterns to follow:** `rules/*.json` loading with sources in `src/auction/rules.py`.

**Test scenarios:**
- 52 runs off 30 balls with 5 fours and 2 sixes scores 4 + 52 + 5 + 4 + 8 + 6 (strike rate 173) = 79.
- 0 off 3 balls, dismissed, scores 4 − 2 = 2. No strike-rate points, because fewer than 10 balls were faced.
- 4 overs, 3 wickets (one bowled), 24 conceded scores 4 + 75 + 8 + 4 + 2 (economy 6.0) = 93.
- 1 over bowled for 20 gets no economy points.
- 3 catches score 4 + 24 + 4 = 32.
- Loading a table file missing a key raises an error naming the key.

**Verification:** Every worked example above holds, and the table file carries source and date.

### U3. Player identity

**Goal:** Link every auction-pool player to a Cricsheet id where one exists, and report the match rate.

**Requirements:** R2, KTD11.

**Dependencies:** U1 (people subset and table).

**Files:** `src/auction/valuation/identity.py`, `data/valuation/id_overrides.csv`, `tests/test_valuation_identity.py`.

**Approach:**
1. First, a one-off check: count how many 2024 sold players' `player_id` equal `key_bcci`, and how many equal `key_pulse`. Record the result in the module docstring and use the key that lines up, if either does.
2. Then apply KTD11's order. The output is a mapping from `(year, player_id)` to a Cricsheet id or none, plus a per-year match rate and an unmatched list. The report consumes both.
3. The 2-year activity window for the name step is relative to that year's auction date (U4's table). For that reason the name step takes the date as an input rather than importing U4.

**Patterns to follow:** `norm()` in `scripts/build_market_datasets.py`.

**Test scenarios:**
- A player whose feed id equals the chosen register key matches on it even when his name is spelled differently.
- A unique normalised name with an accent (for example "Rachin Ravindra" vs "Rachín Ravindra") matches.
- Two Cricsheet people with the same normalised name and both active in the window leave the player unmatched and listed.
- An override row wins over a name match.
- A player with no T20 match in the window and no key match is unmatched.

**Verification:** Match rates for 2023 to 2026 print, and every unmatched player is listed with year and name.

### U4. Auction dates, history cutoff, strength and targets

**Goal:** Give later units leakage-safe history, strength factors and realised season targets, with the 2026 guard.

**Requirements:** R3, R5, R6, R13, AE1, AE2, AE4, KTD14, KTD16, KTD17, KTD18.

**Dependencies:** U1, U2, U3.

**Files:** `data/valuation/auction_dates.json`, `src/auction/valuation/holdout.py`, `src/auction/valuation/history.py`, `tests/test_valuation_history.py`, `tests/valuation_helpers.py`.

**Approach:**
1. `auction_dates.json` lists 2023 to 2027 with a source URL each, from Sources. For the 2025 mega auction, the first day (2024-11-24) is the cutoff.
2. History for auction year Y is every row with `date < auction_date(Y)`, strictly before.
3. Strength factors follow KTD14 on that same history.
4. Season target for year Y is IPL rows from season Y summed per player. The scored set is per KTD16, with buyers taken from `data/<Y>/sales.csv` mapped through U3. Unmatched buyers are excluded and counted.
5. The target loader refuses Y = 2026 with `HoldoutError` naming R6.

**Execution note:** Start with the cutoff and guard tests; they are the leakage proof the code review checks.

**Patterns to follow:** `HELD_OUT_YEAR`, `HoldoutError` and `check_years` in `src/auction/market/evaluate.py`.

**Test scenarios:**
- Covers AE1. With the 2024 cutoff of 2023-12-19, a fixture SMAT match on 2024-01-10 is absent from history and one on 2023-12-18 is present.
- A match dated exactly on the auction date is excluded.
- Covers AE2. A 2024 buyer with no 2024 IPL appearance is in the scored set with 0 points. An unsold registered player with no appearance is not in it.
- A 2024 buyer with no Cricsheet id is left out of the scored set and counted in the excluded total.
- Covers AE4. Requesting season 2026 targets raises `HoldoutError` and the message contains "R6".
- A competition with 20 overlap players whose points per match are double their IPL rate gets a factor of 0.5. A competition with 10 overlap players gets the median of the other factors.
- Strength factors for the 2024 cutoff do not change when a fixture match dated after the cutoff is added.

**Verification:** All cutoff, guard and strength tests pass on fixtures. On real data, the share of 2024 buyers in the scored set is printed.

### U5. Valuation model and baseline

**Goal:** Predict per-match points, expected matches, season points with quantiles, and the no-history prior. Also predict the R15 baseline.

**Requirements:** R8, R9, R10, R15, AE3, KTD5, KTD6, KTD8, KTD12, KTD19.

**Dependencies:** U4.

**Files:** `src/auction/valuation/model.py`, `src/auction/valuation/baseline.py`, `tests/test_valuation_model.py`, `tests/test_valuation_baseline.py`.

**Approach:**
1. Build KTD12's four parts against U4 history for a given cutoff.
2. Build the role prior of R10 from "newcomers": players whose first IPL season in the training target seasons had no IPL history before it. Group them by role, origin and M3's base-price band (`BAND_EDGES` in `src/auction/market/price.py`). An empty group falls back to role and origin, then role only.
3. A pool player is flagged no-history when he is unmatched or has fewer than 3 T20 matches in the 3 years before the cutoff.
4. The baseline has three tiers: last IPL season's total points if he appeared, else strength-adjusted career points per match times the matches model's mean for his role, else the role prior. Its quantiles come from the same ratio method applied to baseline predictions (KTD19).
5. Fitting functions refuse a training-season set that contains 2026 (KTD18).

**Execution note:** Implement test-first against `tests/valuation_helpers.py` fixtures.

**Patterns to follow:** `PriceModel` and `PriceBaseline` in `src/auction/market/price.py` (fit on training years, predict for a list of players).

**Test scenarios:**
- A player with 40 recent matches at 50 points per match and a prior of 25 gets an estimate near 50 × 40/48 + 25 × 8/48 ≈ 45.8.
- A player with 2 matches is flagged no-history and gets the prior.
- Of two otherwise identical players, the one whose matches are two years older gets a lower weighted match count and sits closer to the prior.
- Expected matches is clipped at 0 for a model output of −1 and at 16 for 20.
- Covers AE3. An unmatched uncapped Indian all-rounder at 30 lakh base gets his group's prior mean. His q10-to-q90 width exceeds that of a matched player with the same q50, and his flag is set.
- Quantiles come out ordered and finite: q10 ≤ q50 ≤ q90 for every player, both model and baseline. That holds even when the training seasons include benched players with 0 realised points, whose ratio is 0.
- A retained player outside the pool, with stumpings in his history, is inferred as Wicketkeeper. A player with SMAT appearances is inferred as Indian.
- Baseline tier one: a player who scored 300 in last season's IPL gets 300.
- Baseline tier two: a player absent from last season's IPL but with SMAT history gets strength-adjusted rate × role matches mean.
- Passing training seasons (2024, 2026) raises `HoldoutError`.

**Verification:** Model and baseline produce a full row for every 2024 pool player, with no NaN.

### U6. Evaluation and FMV

**Goal:** Score model and baseline on the three seasons with components, decide the verdict, and fit the FMV rate.

**Requirements:** R11, R13, R14, R16, R18, R20, AE5, KTD3, KTD4, KTD13, KTD19.

**Dependencies:** U5.

**Files:** `src/auction/valuation/evaluate.py`, `src/auction/valuation/fmv.py`, `tests/test_valuation_evaluate.py`, `tests/test_valuation_fmv.py`.

**Approach:**
1. For each Y in 2023, 2024 and 2025, fit on the other two seasons with history cut at `auction_date(Y)`. Predict every scored player of Y (KTD16), and compute Spearman for model and baseline.
2. Compute component scores (R16) on the same players:
   - Per-match: Spearman of predicted vs realised points per match, on players who appeared.
   - Matches: mean absolute error of predicted vs realised appearances, against last-season appearances as the naive counterpart.
3. The verdict is "usable" only if the model's Spearman beats the baseline's in all three seasons (KTD19).
4. For the FMV, use each player's pre-auction prediction from the fold where his auction year is the cutoff. Fit KTD13's median ratio on 2023 and 2024 sold players with history. Report 2025's ratio as a diagnostic. Refuse 2026 prices. Fit a second rate the same way on baseline predictions (KTD19).

**Patterns to follow:** `run_folds` and `beats_baseline` in `src/auction/market/evaluate.py`.

**Test scenarios:**
- Covers AE5. Fold Spearmans of model (0.5, 0.3, 0.6) against baseline (0.4, 0.35, 0.5) give "not usable".
- Model wins in all three seasons give "usable".
- A tie in one season counts as not beating it.
- The FMV ratio of sold players at prices (100, 200, 900) with predicted points (100, 100, 300) is the median of (1, 2, 3) = 2 lakh per point.
- A sold player flagged no-history is excluded from the rate fit.
- Asking for the rate with 2026 included raises `HoldoutError` naming R6.
- Component scores are present for every season, and the per-match score excludes players with zero appearances.

**Verification:** Real-data fold results and the rate print without error. The rate is positive and finite.

### U7. Interface, report and committed verdict

**Goal:** Give M4 and M5 one call that values a pool, and publish a reproducible report with the verdict.

**Requirements:** R2, R9, R10, R11, R12, R17, R18, R19, R20, KTD19, KTD20.

**Dependencies:** U6.

**Files:** `src/auction/valuation/predict.py`, `src/auction/valuation/report.py`, `src/auction/valuation/__init__.py`, `src/auction/__main__.py` (add `valuation-report`), `data/valuation/verdict.json`, `reports/valuation-baseline.md`, `tests/test_valuation_predict.py`, `tests/test_valuation_report.py`.

**Approach:**
1. `value_pool(year, players=None)` returns one row per pool player. Each row carries `player_id`, Cricsheet id or none, expected matches, points per match, season points (q10, q50, q90), FMV in lakh (q10, q50, q90), no-history flag, and `source`, which is "model" or "baseline".
2. It fits per KTD20 and cuts history at `auction_date(year)`. It reads `verdict.json` to choose model or baseline (R18), and uses the matching FMV rate.
3. For 2027 it needs only the pool list and the date, so a caller can pass players directly before `data/2027` exists.
4. `valuation-report` writes `reports/valuation-baseline.md` and `data/valuation/verdict.json` (the verdict, fold Spearmans and FMV rate). Report sections:
   - Data: competitions and match counts from `sources.json`, match rate per year, and the unmatched count with the list in an appendix.
   - Strength factors at the 2025 cutoff.
   - Per-season scores: rows, share valued from a prior, model and baseline Spearman.
   - Component scores.
   - Verdict.
   - FMV rate and the 2025 diagnostic.
   - A "Reading the numbers" note.
5. Round to 3 decimals, as the market report does.
6. M3's `TeamRow.impact_score` is a team-level slot. M2 does not write into it. R19 is met by `value_pool` returning per-player season points, which M5 can sum over a squad. That keeps M3's data build untouched (R20).

**Patterns to follow:** `src/auction/market/report.py` and `src/auction/market/predict.py`, and the lazy import in `src/auction/__main__.py`.

**Test scenarios:**
- On fixture data with `verdict.json` set to "not usable", every row's `source` is "baseline" and its season points equal the baseline's.
- Every row has q10 ≤ q50 ≤ q90 for both points and FMV, and FMV q50 = rate × points q50.
- Passing an explicit player list with a 2027 date returns rows without reading `data/2027`.
- `value_pool(2024)` gives the same season points as the 2024 evaluation fold, which proves season 2024 was not used to fit it.
- With the verdict "not usable", FMV q50 = baseline rate × baseline points q50.
- Rendering the report twice on fixtures gives identical text.
- The report contains every unmatched player's name.

**Verification:** `python -m auction valuation-report` regenerates the committed report and verdict byte for byte on Python 3.12.

### U8. CI and data checks

**Goal:** Keep the valuation data and report from drifting.

**Requirements:** R4, R17.

**Dependencies:** U7.

**Files:** `scripts/check_valuation_data.py`, `.github/workflows/ci.yml`.

**Approach:** The check script verifies three things. Every competition in `sources.json` has rows in the table. No row is dated before 2020-01-01. Every SHA-256 is present. CI adds two steps to the `checks` job, mirroring the market-report step: run the check script, then regenerate the valuation report with `--python 3.12 --extra model` and diff it. The existing test job already runs the new tests.

**Patterns to follow:** The "Committed market report is current" step in `.github/workflows/ci.yml`, and `scripts/check_market_datasets.py`.

**Test expectation:** none -- CI configuration and a check script that CI itself exercises.

**Verification:** CI passes on the PR with both new steps green.

---

## Verification Contract

| Gate | Command | Applies to |
|---|---|---|
| Tests | `uv run --extra model pytest -q` | All units |
| Lint | `uvx ruff check src tests scripts` | All units |
| Format | `uvx ruff format --check src tests scripts` | All units |
| Valuation data check | `uv run python scripts/check_valuation_data.py` | U1, U8 |
| Valuation report current | `uv run --python 3.12 --extra model python -m auction valuation-report --out /tmp/v.md` then diff against `reports/valuation-baseline.md` | U7, U8 |
| M3 unchanged | the existing market dataset check and market report diff in CI still pass | R20 |

Leakage review: run `/ce-code-review` (or an equivalent review) focused on temporal leakage before merge. It should check every place that reads the match table for the `date < cutoff` rule, every fit for the 2026 guard, and that strength factors and the FMV rate use only pre-cutoff data.

---

## Definition of Done

- U1 to U8 are complete and every test scenario above has a test.
- All Verification Contract gates pass locally and in CI on PR #5.
- `reports/valuation-baseline.md` and `data/valuation/verdict.json` are committed and reproduce byte for byte.
- The report states the verdict, the FMV rate, the match rate per year and the unmatched list.
- The derived table is under 25 MB, and `sources.json` records every downloaded file.
- No raw Cricsheet zip, and not `compound_engineering_plan.md`, is committed.
- Any dropped league (R21) is named in the report's Data section.
- Code from abandoned approaches is removed, not left in the diff.
