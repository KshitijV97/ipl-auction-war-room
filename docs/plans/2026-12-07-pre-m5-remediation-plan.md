# Pre-M5 remediation gate

## Decision

Do not turn the current outputs into 2027 bid ceilings until the P0 checks below pass. M5 may be designed in parallel, but its inputs and claims need a stable contract first. This plan reviews the code and documentation at `cad12cb` plus the two pre-existing documentation edits in the working tree. It does not replace or rerun the frozen 2026 backtest.

## Evidence boundary

The recorded 2026 test belongs to the `m4-freeze` pipeline: price **model** 0.242 pinball versus baseline 0.213; buyer model 2.237 log loss versus uniform 2.303; baseline season-points Spearman 0.545 versus model 0.583; no P(sold) score. Later merges changed the served price predictor to the baseline, added P(sold | shortlisted), and changed the FMV curve. The old record cannot measure those later decisions or a complete M5 ceiling. The 2023 and 2024 mini-auction folds are the current evidence for the revised market components; 2025 mega is diagnostic. Describe any 2026 analysis of revised code as retrospective, never as a new untouched holdout.

## P0: input and claim integrity

### 1. Establish what the sale probability is conditional on

**Risk.** `pool_is_shortlist` is asserted in each year's metadata. The 2026 metadata explicitly says its 369-player count was not checked against a published shortlist. Registered, shortlisted and called-to-floor are different populations. Labelling registered players who never entered the shortlist as unsold would bias P(sold | shortlisted).

**Work.** For 2023, 2024, 2025 and 2026, preserve a dated source and an auditable player-id reconciliation between the official shortlist and the committed sold/unsold feed. Report missing, extra and ambiguous rows separately. If a trustworthy shortlist is unavailable, rename the target to the actual feed population, re-evaluate it, and withhold a shortlist probability. Do not infer shortlist membership from a similar total alone.

**Exit check.** Every training year has a reconciled population or an explicit `unknown` scope. A dataset check fails when a year marked `pool_is_shortlist` lacks reconciliation. The report, API field and site all use the same conditional label. Recompute verdicts using only validated rows; retain the old frozen record.

**Status (7 Dec 2026): done.** The official auction-list PDFs for 2023 to 2026 are committed in `data/raw/<year>/iplt20_auction_list.pdf`, with their URL, announcement page, retrieval date and SHA-256 recorded in each `meta.json` under `shortlist_source`. `scripts/build_shortlist_reconciliation.py` matches list and feed players on name, nationality, reserve and date of birth; hand decisions carry written reasons. Results: 2023 has 401 matched, 4 missing from the feed and 1 extra in the feed; 2024 has 328 matched, 3 missing, 2 extra and 2 excluded (the two Shashank Singhs); 2025 has 575 matched and 2 missing; 2026 has 369 matched. Every year is `shortlist_scope: "reconciled"`, and P(sold | shortlisted) is fitted and scored on matched rows only. `auction.market.population` fails the dataset checks if a year claims the shortlist without a reconciliation and its pinned source. Predictions carry `p_sold_scope`. The verdict is unchanged (model beats the baseline in both verdict folds; log loss moved by at most 0.004).

### 2. Pin the serving recipe for 2027

**Risk.** `market.predict.DEFAULT_TRAIN_YEARS` and `valuation.predict.train_years_for(2027)` use 2023–25, although `STRATEGY.md` says the 2027 serving fit will add 2026. The served FMV curve already uses 2026. This produces components trained on different year sets without saying so.

**Work.** Define one versioned serving manifest: target auction, cutoff date, input dataset hashes, training years and auction types for each component, predictor class, verdict source, FMV curve, and code commit. Pass the manifest into both prediction calls. Make 2027's choice of including 2026 deliberate, and keep historical fold evaluation separate from the final fit.

**Exit check.** A 2027 dry run reports the exact training years for price, buyer, P(sold), points and FMV. A test fails if the documented recipe and executed years differ. Missing 2027 inputs fail clearly rather than silently falling back.

**Status (7 Dec 2026): done.** `data/serving/2027.json` records the recipe. 2026 is included for price, buyer, P(sold) and points; FMV keeps its fitted mini-auction years, 2023, 2024 and 2026. `python -m auction serving-dry-run 2027` prints each component's years and predictor, and it exits non-zero while `data/2027` is missing. `auction.serving.check` compares the manifest with the served predictors, the verdict's FMV curve and years, the P(sold) population and the pinned input hashes; CI runs it. `market.predict(manifest=)` and `valuation.value_pool(manifest=)` fit each component on its manifest years, and `train_years_for(2027)` now refuses to guess. Re-pin with `python -m auction serving-pin 2027` only after a deliberate data change.

### 3. Fix the installed-package contract

**Risk.** `rules.py` resolves `rules/<year>.json` relative to the source tree, but the wheel packages only `src/auction`. Running an installed wheel outside this checkout can fail before replay or prediction.

**Work.** Move versioned rule JSON into package resources, or explicitly package and locate them as distribution data. Keep an override path for tests and research. Audit other `__file__.parents[...]` data lookups and decide which inputs must be supplied by the caller versus bundled.

**Exit check.** Build a wheel, install it in a fresh environment outside the repo, and run `load_rules(2027)` plus a small replay. Add that smoke check to CI.

**Status (7 Dec 2026): done.** The wheel now ships the repository's `rules/` as `auction/_rules` (`[tool.hatch.build.targets.wheel.force-include]` in `pyproject.toml`). `auction.rules.RULES_DIR` uses that bundled copy when it exists and the checkout's `rules/` otherwise, so both read the same files; the `rules_dir` argument stays the override for tests and research. The fantasy-points table reads from the same directory. A missing rules directory now fails with its path rather than "unsupported year". `scripts/wheel_smoke.sh` builds the wheel, installs it with the `model` extra in a fresh environment outside the checkout, loads the rules for 2023 to 2027 and the scoring table from the installed package, and replays `data/2026` against the committed replay report; CI runs it. Without the bundled rules the check fails. The other `__file__` lookups (`serving.py`, `market/features.py`, `backtest/record.py`, `valuation/history.py`, `identity.py`, `holdout.py`) point at `data/`: auction datasets, history, verdicts and serving manifests are research inputs read from a checkout and are not bundled. The replay dataset is likewise passed in by the caller.

### 4. Separate the frozen result from current claims

**Risk.** The public site can be read as saying the current price baseline, shortlist sale model and FMV curve all passed the one-shot 2026 test. They did not. The current price baseline was measured as the comparator, but its selection and the other later components were not frozen as the headline pipeline.

**Work.** Show a compact evidence table in README, learning page and site: frozen M4 result, later fold verdict, and untested M5 output. Use “baseline band” wherever the displayed bands come from `PriceBaseline`. Avoid “the model expected” for those bands. Keep the recorded report and JSON immutable.

**Exit check.** A content check or review finds no claim that the current full pipeline had an independent 2026 test. Site `results.json` states the served band method and its training years. The 2026 backtest files retain their hashes.

**Status (7 Dec 2026): done.** The README ("What has been tested"), the learning page (under "Read the dates as model versions") and the site's project page carry one evidence table: for each component, the frozen `m4-freeze` result, the 2023 and 2024 fold verdict, and what is served for 2027, with M5 marked untested. Each says that no part of the current pipeline has an independent 2026 test. `results.json` now carries `band_method` (the served band's method, named "baseline band" when it is `PriceBaseline`) and, per auction, `band_trained_on`; the export test checks both. A review of the README, learning page and site found no claim that the current pipeline passed the 2026 test; the site's results page already calls its band the baseline band. `data/backtest/2026.json` and `reports/backtest-2026.md` are unchanged.

## P1: uncertainty and decision readiness

### 5. Audit missing history before using FMV as a ceiling input

The 2026 pool's linked-history rate is 46.3%; 37 of 77 sold players have no-history FMV in the backtest. Review high-price unmatched players and distinguish genuinely new players from name-link failures. Publish coverage and error by history status, role and base-price band. An M5 input row must carry `no_history`, the provenance of its link or prior, and a wider or explicitly uncalibrated uncertainty label when appropriate. Do not present the FMV interval as a calibrated auction-price interval: it is derived from season-points quantiles through a loosely fitting curve.

**Exit check.** A 2027 example with history and one without it visibly show different provenance and confidence. No-history players cannot disappear inside an unqualified median FMV.

**Decision (12 Dec 2026): adopted, not yet done.** Carry earlier-year links forward, hand-check the high-price link failures, give each M5 input row `history_status`, `link_source` and `fmv_calibrated`, and give uncalibrated rows a band-only ceiling. Evidence: [P1-5 and P1-6 decisions](2026-12-12-p1-5-p1-6-decisions.md).

**Status (14 Dec 2026): built, except the readiness-note table.** Links were fixed in PR #25. Every M5 input row (`auction.ceiling.inputs.CeilingInput`) carries `history_status`, `link_source` and `fmv_calibrated`. An uncalibrated row is left out of the squad plan and gets the band-only ceiling (band q90, or the legal maximum if lower). Coverage and error by history status still go in the readiness note. Details: [M5 plan](2026-12-14-m5-ilp-ceilings-plan.md).

**Status (14 Dec 2026): done.** The table is in [the 2027 readiness note](../../reports/readiness-2027.md), by history status, role and base-price band on the 2023 and 2024 folds. In the sheet, Ghazanfar is `linked`/`override` with an FMV-backed ceiling, and every `no_record` row has a band-only one (the band median, after the 14 Dec market-cap change).

### 6. Define how the buyer prior changes during an auction

The buyer model uses pre-auction purse and slots for every historical sale. Its two verdict-fold log-loss gains are small (about 0.018), though its 2026 frozen result is better. Before M5 consumes its probabilities as competition weights, decide whether they are only a pre-auction prior or are recomputed from a legal state after each purchase. A static prior should be labelled and should not be described as a live bidder forecast.

**Exit check.** One worked sequence shows how team eligibility and probabilities change after a purchase, or the M5 contract explicitly freezes probabilities at the opening snapshot and stress-tests that assumption.

**Decision (12 Dec 2026): adopted, not yet done.** Recompute buyer probabilities from the live legal state after each purchase, with rules-engine eligibility and a uniform-weights stress test. The worked sequence is in [P1-5 and P1-6 decisions](2026-12-12-p1-5-p1-6-decisions.md).

**Status (14 Dec 2026): built; the stress run lands with the M5 Monte Carlo.** `auction.market.live` recomputes buyer probabilities from the legal state after each purchase, with `purchase_check` eligibility and the label "pre-auction model, updated for legal state". The worked sequence passes as a test, and the market report scores the live prior on the verdict folds (1.982 and 1.940 against uniform's 1.997 and 1.994). M5 still has to run uniform weights alongside the model and report where ceilings differ. Details: [P1-5 and P1-6 decisions](2026-12-12-p1-5-p1-6-decisions.md), Progress.

**Status (14 Dec 2026): closed without the stress run, with the Monte Carlo dropped by the user.** The ILP ceilings never consume buyer probabilities, so model and uniform weights give identical ceilings; the stress test only mattered for the Monte Carlo, which was dropped. The readiness note says so, and the live prior stays a labelled forecast.

### 7. Preserve what the replay can and cannot establish

The 2026 replay matches every published final purse, but its rows are not true lot order. Final totals are strong checks; reserve and squad-margin paths are estimates. Keep the inferred bid ladder marked as an assumption pending a stronger rule source.

**Exit check.** Reports and site say “final purses reconciled” and mark order-dependent findings as estimates. The ceiling engine tests its own rule edge cases independently of the historical replay.

**Status (14 Dec 2026): the ceiling-engine half is done; the reports-and-site wording was not rechecked here.** `tests/test_ceiling.py` checks the ceiling engine's rule edge cases on hand-solved examples: the reserve, a full squad, full overseas slots, a team that must still buy, the bid ladder, the indifference price and the band-only cap. The 2026 ceiling replay (`reports/ceiling-replay-2026.md`) states that row order is not lot order.

## Order of work

1. Reconcile the sale-probability population. This can change the target and its verdict.
2. Pin the 2027 serving manifest and package/runtime contract.
3. Refresh all public claims from the frozen/current evidence table. Re-export and inspect the static site before any publication.
4. Audit history coverage and define the buyer prior's role in M5.
5. Start M5 implementation only after P0 exit checks pass; carry P1 uncertainty fields into its input contract.

## Verification before M5

- Run the 299 existing tests, lint and formatting checks, dataset checks and report regeneration checks.
- Add only focused tests for the reconciliation gate, serving manifest and installed-wheel smoke path.
- Inspect the generated learning page and results page for links, equations, terminology, and the frozen/current distinction.
- Record the resulting input hashes, model choices and unresolved assumptions in a short readiness note. Do not modify `data/backtest/2026.json` or `reports/backtest-2026.md`.
