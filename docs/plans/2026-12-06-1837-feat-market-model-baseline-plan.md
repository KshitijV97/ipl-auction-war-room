---
title: IPL Auction Market Model Baseline - Plan
type: feat
date: 2026-12-06
topic: market-model-baseline
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-brainstorm
execution: code
---

# IPL Auction Market Model Baseline - Plan

## Goal Capsule

- **Objective:** Before the 2027 Mini Auction (Dec 16, 2026), the repo can say, for any player on the floor, how likely he is to sell, what he is likely to sell for, and which team is likely to buy him, with an honest account of how much those predictions can be trusted.
- **Product authority:** The repo owner (the user running the auction analysis). This plan covers milestone M3 only. Player valuation (M2), the 2026 backtest (M4) and bid-ceiling optimization (M5) are separate work and not active scope.
- **Means:** Small interpretable models behind one prediction interface, trained and scored per auction (KTD1, KTD2, KTD7).
- **Execution profile:** Data build first, then the evaluation harness, then the three models in delivery order (R16). Tests first for the dataset checks and the 2026 guard. Ships as one PR.
- **Stop conditions:** Stop and ask before each web download, as in M1. Stop if any dataset field has no recorded source. Stop if any step reads 2026 rows for fitting, tuning or model selection before M4 is recorded (R3).
- **Who finishes:** `ce-work` builds U1-U7. The user approves each download in U1 and reviews the evaluation report from U7.
- **Open blockers:** None.

---

## Product Contract

### Summary

A market model trained on the 2023 and 2024 mini auctions plus the 2025 mega auction, with a mega-versus-mini flag. For each player on the floor it predicts P(sold), price quantiles at 0.1, 0.5 and 0.9, and a probability for each of the ten teams to be the buyer. Inputs are market-visible facts only. Every result is scored by leaving one auction out at a time and reported against a baseline, with sample sizes stated.

### Problem Frame

M5 cannot turn predicted player value into bid ceilings without a view of how the market behaves: whether a player sells, roughly at what price, and which franchise is most likely to want him. Nothing in the repo models that. The only auction on hand is 2026, which is reserved as the M4 test, so any model must learn from earlier auctions that the repo does not yet hold.

The earlier data is thin. A mini auction has roughly 70 to 80 sold players, so three auctions give a few hundred rows at most. The model has to be built, and its claims limited, with that in mind.

### Requirements

**Data**

- R1. Build a dataset for each of 2023, 2024 and 2025 in the same shape as the 2026 dataset (sales, unsold, per-team starting purse and retained squad), tagged mini or mega.
- R2. Source each year's list of players actually brought to the floor, and cross-check it against the official sold list. A year whose floor list cannot be sourced is excluded from P(sold) only and the exclusion is recorded. If fewer than two of the three years have a sourced floor list, P(sold) is reported as not evaluable and the registered pool is not used in its place.
- R3. Rows from the 2026 auction are never used to fit, tune or choose between models until M4's single test has been run and recorded. After that, the model used for 2027 is refit once with 2026 included, and no 2026 result changes any earlier choice.
- R4. Every dataset field records its source, and each web download is approved by the user before it runs.

**Inputs**

- R5. A player's inputs are limited to base price, role, overseas or Indian, capped status and the mega-versus-mini flag. A team's inputs are its squad gaps (open roster slots) and purse going into the auction.
- R6. Nothing that became known after the auction date is used as an input.
- R7. The model leaves a named place for an impact score from M2. It is unused in M3 and adding it later requires no change to the data build.

**Predictions**

- R8. For each player on the floor, predict P(sold), defined as the probability of selling given the player is brought to the floor. M3 gives no P(sold) for a player not yet confirmed on the floor, and M5 handles that case itself.
- R9. For each player on the floor, predict price at the 0.1, 0.5 and 0.9 quantiles, conditional on the player selling.
- R10. For each player on the floor, predict a probability for each of the ten teams to be the buyer, conditional on the player selling, from squad gaps and purse going in.
- R11. M5 can obtain all three predictions for any list of players and any pre-auction team state, including the 2027 pool when it exists. The price and buyer predictions are conditional on sale and are returned for every player in the list, so no cutoff on P(sold) is needed.

**Evaluation**

- R12. Score every prediction type by leaving one auction out at a time across 2023, 2024 and 2025, reporting each held-out auction separately. P(sold) is scored only on years R2 does not exclude, and the report names the years behind each P(sold) score. The 2025 fold is reported as a diagnostic of how the model extrapolates to a mega auction, because no mega rows remain in training for that fold.
- R13. Report the same scores for a variant trained without the 2025 mega auction, scored on the 2023 and 2024 folds only, so the value of adding it is visible.
- R14. Compare each prediction type against a baseline that uses base price only, or for the team prediction a baseline that ignores player and squad detail.
- R15. Report the number of rows behind every score and, for the quantiles, how often held-out prices fell inside the predicted range.

**Delivery order**

- R16. If time runs short before the 2027 Mini Auction, the predictions are delivered in this order: price quantiles, then P(sold), then the team prediction.

### Acceptance Examples

- AE1. **Covers R2.** The 2024 floor list cannot be found. 2024 is dropped from P(sold) training and scoring, stays in the price and team parts, and the report says so.
- AE2. **Covers R3.** A cross-validation run is set up that would include 2026 as a fold before M4 is recorded. It is refused. After M4 is recorded, one refit including 2026 is allowed for the 2027 model.
- AE3. **Covers R12, R15.** Held out, the 2023 auction has about 70 priced sales. The 0.9 quantile coverage is reported with that count, so a reader can see how little a single auction can confirm.

### Success Criteria

- On the 2023 and 2024 held-out folds, each prediction type either beats its baseline or the report states plainly that it does not. The 2025 fold is a diagnostic and does not decide the verdict. A negative result on this little data is a valid outcome, not a failure to hide.
- The 2026 rows are untouched until M4 has run, so M4 gets a clean test.
- M5 can call the predictions without knowing how they were built.

### Key Decisions

- **Train on the 2023 and 2024 mini auctions, plus the 2025 mega with a mega-versus-mini flag.** Minis match 2026 and 2027 in rules and price behaviour, but two auctions are too few to train on alone. (session-settled: user-directed — chosen over minis only: a third auction matters at 70 to 80 rows each, and R13 shows what it adds.) Governs R1, R5, R13.
- **Score P(sold) on players brought to the floor, not everyone registered.** (session-settled: user-directed — chosen over using the full registered pool with a shortlist proxy, and over dropping P(sold): the registered pool mostly measures who got shortlisted.) Governs R2, R8.
- **Use market-visible inputs only, with an open slot for M2.** (session-settled: user-directed — chosen over adding recent-form stats now, and over base price only: avoids a leakage surface before M2 sets the leakage rules, and still lets the team prediction use squad gaps.) Governs R5, R6, R7.
- **The beat-the-baseline verdict rests on the 2023 and 2024 folds, and the 2025 fold is a diagnostic.** With one mega auction the mega flag cannot be learned when 2025 is held out. (session-settled: user-directed — chosen over judging all three folds equally.) Governs R12, R13.
- **P(sold) means P(sold given on the floor), and M5 uses it only for confirmed floor players.** (session-settled: user-directed — chosen over returning it for everyone with a caveat.) Governs R8.
- **Refit once with 2026 after M4 has run, for the 2027 model.** 2026 is the closest auction to 2027 in rules and purse. (session-settled: user-directed — chosen over keeping the 2023 to 2025 model for 2027.) Governs R3.
- **Price quantiles ship first, then P(sold), then the team prediction.** (session-settled: user-directed — chosen over P(sold) first, and over no ordering: M5 needs a price view most, and the team prediction needs the most sourcing.) Governs R16.
- **The team prediction uses each team's state going into the auction, not how purses drain during it.** No lot order is expected to exist for the earlier years, as with 2026. Governs R10.

### Scope Boundaries

**Deferred for later**

- Recent-form stats as inputs.
- Tracking auction state lot by lot, and the set-order inflation factor from spec section 7.5.
- Sourcing the 2026 floor list. It blocks scoring P(sold) in M4 and is needed before then.
- Using M2's impact score as an input.

**Outside this work**

- Any use of 2026 rows for fitting, tuning or model selection before M4 is recorded.
- Bid ceilings or squad selection (M5).

### Dependencies / Assumptions

- The official site serves sold, unsold and teams data for 2023, 2024 and 2025 in the same format as 2026. All three years returned data in a check on 2026-12-06; the field layout was not inspected.
- 2025 was a mega auction (November 2024). The 2023 and 2024 mini auctions are the only minis before 2026. Years follow the repo's convention, where "2026" is the auction held in December 2025.
- **Why the market data starts at 2023.** The repo does not record a reason. The valuation side starts its targets at 2023 on purpose, because the Impact Player rule changed who plays (stage-1 plan, KTD17). For the market side the likely reasons, unconfirmed, are: the auction before 2023 was the February 2022 mega, which has the same mega-versus-mini problem as 2025; each year needs hand-built sales, purse, squad and floor data; and starting at 2023 keeps both models on one era. The cost is a small sample, which is why the verdicts need a win in both folds.
- The official floor list is not confirmed available for any earlier year. The official auction-list PDF returned 403 for 2026, and the unsold feed holds the whole registered pool, not the floor.
- Each mini auction has roughly 70 to 80 sold players. This is unverified until the datasets are built.
- No lot order exists for the earlier years. This is unverified, and is assumed from the 2026 gap recorded in `data/2026/meta.json`.
- Each team's retained squad and purse going into 2023, 2024 and 2025 can be found from published sources. This is a second sourcing job per year.

### Outstanding Questions

**Deferred to Planning**

- Which published sources give the floor lists and the pre-auction squads, and whether any year lacks one. This can only be answered at execution, with the user's approval of each download (U1).
- Whether the official feed's capped status reflects the auction date or today for earlier years (U1 records the finding; U2 drops the field for any year where it reflects today).
- How the 2026 guard learns that M4 has been recorded. Until M4 defines its results file, the guard refuses 2026 without exception (U3).

### Sources / Research

- `ipl_auction_system_specification.md` section 7, targets 1, 2 and 4.
- `compound_engineering_plan.md`, M3 and M4.
- `data/2026/findings.md`, for the unsold-list and lot-order gaps.
- `data/2026/meta.json` and `scripts/build_2026_dataset.py`, for the dataset shape and sources to reproduce.
- `docs/plans/2026-12-05-1712-feat-auction-legality-engine-plan.md`, for the M1 conventions on sourcing and download approval that R4 carries forward.

---

## Planning Contract

Product Contract unchanged, apart from two requirement-level edits that carry planning answers: the open questions on team baseline, price scaling, method and minimum sample are now resolved in KTD2 to KTD5 and removed from Outstanding Questions. KTD5 also states when P(sold) gets a verdict, which applies R2 and the 2023 and 2024 verdict decision without changing either.

### Key Technical Decisions

- KTD1. **Model code lives in a new `auction.market` package, and its libraries are an optional `model` extra.** The extra is added under `[project.optional-dependencies]` beside `ingest`. The rules package from M1 stays dependency-free. The extra holds numpy, scipy and scikit-learn, and CI runs the tests and the report step with it installed. Writing quantile regression and a buyer-choice fit by hand was rejected as more code than the models themselves. Governs R8, R9, R10.
- KTD2. **Each prediction is a small regularized model with a plain baseline beside it.** P(sold) is an L2 logistic regression. Price is quantile regression at 0.1, 0.5 and 0.9, one fit per quantile. The buyer is a conditional logit over eligible teams, fitted with scipy. Gradient-boosted trees were rejected because a few hundred rows cannot support them, and a conditional logit exposes which team facts matter. A fit needs at least 30 sold rows (or 30 floor rows for P(sold)), which one mini auction of about 70 clears, so the without-2025 variant can run. Governs R8, R9, R10, R13, R14.
- KTD3. **Price is modelled as `log(price / base price)`, then converted back to lakh.** This scales away rising purses and keeps one coefficient set across auctions. The price baseline is the empirical quantiles of that ratio within base-price bands. The report states the scaling used. Governs R9, R14, R15.
- KTD4. **The buyer baseline is uniform over teams that could legally buy the player at his base price.** Eligible means purse at least the base price, a free squad slot, and an overseas slot when the player is overseas, using the M1 rule values. It must not use the final price, which is unknown at prediction time. Governs R10, R14.
- KTD5. **The buyer prediction counts as usable by M5 only if it beats its baseline on both the 2023 and 2024 folds.** The report states the verdict for each prediction type in one line. P(sold) gets a verdict only when both 2023 and 2024 have floor lists. With two usable years that are not both 2023 and 2024, P(sold) is reported as a diagnostic with no verdict and no without-2025 variant. Governs R2, R13, R14, R15.
- KTD6. **A prediction takes a pre-auction snapshot as input.** The snapshot holds each team's purse, open squad slots and open overseas slots, and each player's market-visible facts. Nothing in it depends on lot order. The same snapshot serves training rows and the 2027 pool. Governs R5, R6, R7, R11.
- KTD7. **Each earlier year gets a dataset in the M1 shape plus a floor list.** A `floor.csv` per year lists the players brought to the floor, and `meta.json` carries the auction type (mini or mega) and whether a floor list was found. Each year also needs a rule file, because the M1 loader refuses a year with none. Rule values keep their source types, and the increment ladder is recorded as an assumption where no source is found, since M3 uses purse, squad and overseas rules only. Governs R1, R2, R4.
- KTD8. **The 2026 hold-out is enforced by the evaluation code.** The splitter refuses any fold set that includes 2026 and names R3 in its error. There is no override until M4 defines how it records its result. Governs R3.
- KTD9. **Fits are rebuilt from the committed datasets on each run, not stored.** The data is a few hundred rows, so a fit takes seconds, and no fitted file can drift from the data. The post-M4 refit for 2027 is the same call with 2026 added to the training years, once KTD8 allows it. Governs R3, R11.
- KTD10. **The committed report is made reproducible by rounding and a pinned interpreter.** Every reported number is rounded to a fixed number of decimals, the solvers start from fixed values, and the CI step that regenerates the report runs on one pinned Python version. Governs R15.

### Assumptions

- The official feed's player fields for 2023 to 2025 match the 2026 fields closely enough for one build script with per-year differences. This is unverified until U1 reads the raw files.
- A few hundred rows are enough for a regularized model to be compared against a baseline, though not enough to detect small differences. R15's row counts make that visible.

### Risks and Dependencies

- **Floor lists may be unavailable.** If fewer than two of the three years have one, P(sold) is reported as not evaluable (R2) and U5 delivers the baseline and the interface only. If two do but not both 2023 and 2024, P(sold) is a diagnostic with no verdict (KTD5).
- **Capped status may reflect today.** Using it for earlier years would leak later information. U1 records the finding and U2 drops the field for affected years.
- **Sourcing time.** Three years of data, a second sourcing job for squads and purses, and per-download approval make U1 the schedule risk. R16 sets the cut order.
- **Thin data.** Quantile coverage and the buyer model are noisy at about 70 sales per auction. The report states row counts and does not claim precision beyond them.

---

## Implementation Units

### U1. Earlier-year datasets and rule files

- **Goal:** Datasets for 2023, 2024 and 2025 in the M1 shape, with a floor list, auction type and sourced rule values for each.
- **Requirements:** R1, R2, R4. Covers AE1.
- **Dependencies:** None.
- **Files:** `scripts/build_market_datasets.py`, `scripts/check_market_datasets.py`, `rules/2023.json`, `rules/2024.json`, `rules/2025.json`, `data/<year>/` (`meta.json`, `sales.csv`, `teams.csv`, `team_aliases.csv`, `floor.csv`) and `data/raw/<year>/` for each year, `tests/test_market_datasets.py`.
- **Approach:**
  - Reuse the shape and the source pattern of `scripts/build_2026_dataset.py`: official feed for sold, unsold and team lists, plus a published page for pre-auction purses and squads.
  - Ask the user before each download, state the source and the size, and save the raw file under `data/raw/<year>/`.
  - Source each year's floor list and cross-check it against the official sold list. Set `floor_available` to false in `meta.json` for a year that has none.
  - Record whether the feed's capped status reflects the auction date or today, in a findings file beside each dataset.
  - Write each rule file with a source and source type per value, following `rules/2026.json`.
- **Execution note:** Write the dataset checks first, so each downloaded year is validated as it lands.
- **Patterns to follow:** `scripts/build_2026_dataset.py`, `scripts/check_2026_dataset.py`, `rules/2026.json`, `data/2026/findings.md`.
- **Test scenarios:**
  - Each built dataset loads through `auction.replay_input.load_auction` with no data problems.
  - Every sold player in a year with a floor list appears in that year's `floor.csv`.
  - A team's starting purse minus its spend equals its published final purse, for each team where one is published.
  - Covers AE1. A year with no floor list loads, carries `floor_available: false`, and is skipped by floor-dependent checks without failing the others.
  - A rule value with no source is refused by the loader.
- **Verification:** The dataset checks pass for every year with data, and each dataset's findings file states what was cross-checked and what was not.

### U2. Feature table and leakage guard

- **Goal:** Turn a loaded auction into training rows and, later, prediction inputs, using only facts known before the auction.
- **Requirements:** R5, R6, R7.
- **Dependencies:** U1.
- **Files:** `src/auction/market/__init__.py`, `src/auction/market/features.py`, `tests/test_market_features.py`.
- **Approach:**
  - Build one player row from base price, role, origin, capped status and auction type, and one team row from purse, open slots and open overseas slots (KTD6).
  - Take team rows from each year's `teams.csv`, the state going into the auction.
  - Leave a named, unused column for M2's impact score.
  - Drop capped status for any year where U1 found it reflects today.
- **Patterns to follow:** The frozen dataclasses in `src/auction/replay_input.py` and `src/auction/checks.py`.
- **Test scenarios:**
  - A player's row contains none of the sale outcome fields (price, buyer, status).
  - A team's row for 2024 is built from 2024's pre-auction purse and slots, not from the published final purse.
  - A year flagged as having an unreliable capped status produces rows with that field absent.
  - The impact-score column is present and empty, and adding a value does not change any other column.
- **Verification:** Feature rows build for every dataset from U1, with no outcome field reachable from an input row.

### U3. Evaluation harness and 2026 guard

- **Goal:** Leave-one-auction-out scoring that cannot touch 2026 and reports sample sizes.
- **Requirements:** R3, R12, R13, R15. Covers AE2, AE3.
- **Dependencies:** U2.
- **Files:** `src/auction/market/evaluate.py`, `tests/test_market_evaluate.py`.
- **Approach:**
  - Build folds over 2023, 2024 and 2025, each holding out one auction.
  - Refuse any fold set containing 2026 and name R3 in the error (KTD8).
  - Score each prediction type per fold: log loss and Brier for P(sold), pinball loss and interval coverage for price, log loss and top-three hit rate for the buyer.
  - Return row counts with every score.
  - Run each model and its baseline on identical folds, and produce the without-2025 variant on the 2023 and 2024 folds.
  - Mark the 2025 fold as a diagnostic in the output.
- **Execution note:** Write the 2026 refusal test first.
- **Test scenarios:**
  - Covers AE2. Requesting folds that include 2026 raises an error naming R3.
  - Folds for 2023, 2024 and 2025 each train only on the other two years.
  - A year with `floor_available: false` is absent from the P(sold) folds and present in the price and buyer folds.
  - Covers AE3. A fold's result carries its row count, and coverage on a 70-row fold is reported with that count.
  - The without-2025 variant produces results for the 2023 and 2024 folds only.
- **Verification:** A trivial model and baseline run end to end through every fold and produce a result table.

### U4. Price quantile model and baseline

- **Goal:** Price quantiles at 0.1, 0.5 and 0.9 for each floor player, conditional on sale, with a base-price-only baseline.
- **Requirements:** R9, R14, R16.
- **Dependencies:** U2, U3.
- **Files:** `src/auction/market/price.py`, `tests/test_market_price.py`, `pyproject.toml`, `uv.lock`.
- **Approach:**
  - Add the `model` extra (KTD1).
  - Fit `log(price / base price)` on sold players, one quantile regression per tau (KTD2, KTD3).
  - Build the baseline from empirical ratio quantiles within base-price bands.
  - Keep predicted quantiles ordered, and convert back to lakh at the end.
- **Patterns to follow:** The pure-function style of `src/auction/checks.py`.
- **Test scenarios:**
  - On a hand-built sample with a known multiplier, the 0.5 quantile recovers it within a stated tolerance.
  - The three predicted quantiles are non-decreasing for every player.
  - A prediction is never below the player's base price.
  - The baseline gives the same quantiles to two players in the same base-price band.
  - A fit on fewer than 30 sold rows fails with a clear message, and a fit on one auction of about 70 sold rows succeeds.
- **Verification:** The harness reports price scores and coverage against the baseline for the 2023, 2024 and 2025 folds.

### U5. P(sold) model and baseline

- **Goal:** P(sold) given the player is on the floor, with a base-price-only baseline.
- **Requirements:** R8, R2, R14, R16.
- **Dependencies:** U2, U3.
- **Files:** `src/auction/market/sold.py`, `tests/test_market_sold.py`.
- **Approach:**
  - Fit an L2 logistic regression on floor players from years with a floor list (KTD2).
  - Build the baseline as the sale rate within base-price bands.
  - Report P(sold) as not evaluable when fewer than two years have a floor list (R2).
  - Emit a P(sold) verdict only when both 2023 and 2024 have floor lists, and otherwise report diagnostics without a verdict or a without-2025 variant (KTD5).
- **Test scenarios:**
  - On a hand-built sample where higher base price lowers P(sold), the fitted probability is lower for the higher base price.
  - Probabilities are between 0 and 1 for every player.
  - A player not marked as on the floor gets no probability from the model.
  - With one usable floor list, the run reports P(sold) as not evaluable and does not fall back to the registered pool.
  - With floor lists for 2024 and 2025 only, P(sold) is scored as a diagnostic and no verdict line or without-2025 variant is produced.
- **Verification:** The harness reports P(sold) scores against the baseline for each usable fold, naming the years behind each score.

### U6. Buyer model and baseline

- **Goal:** A probability for each team to be the buyer, conditional on sale, with a baseline that is uniform over legally eligible teams.
- **Requirements:** R10, R14, R16.
- **Dependencies:** U2, U3.
- **Files:** `src/auction/market/buyer.py`, `tests/test_market_buyer.py`.
- **Approach:**
  - Mark teams eligible by purse, open slot and overseas slot at the player's base price, using M1's rule values (KTD4).
  - Fit a conditional logit over the eligible teams with features from the team row and the player row (KTD2).
  - Report the usable-or-not verdict from KTD5.
- **Test scenarios:**
  - A team without enough purse for the base price has probability zero.
  - A team with no free overseas slot has probability zero for an overseas player.
  - Team probabilities sum to 1 for every player.
  - The baseline gives equal probability to every eligible team.
  - When no team is eligible, the prediction reports that and does not divide by zero.
- **Verification:** The harness reports buyer scores against the baseline for each fold, and the report states the KTD5 verdict.

### U7. Prediction interface, evaluation report and CI

- **Goal:** One call that returns all three predictions for M5, plus a committed evaluation report that CI keeps current.
- **Requirements:** R11, R12, R13, R15, R16.
- **Dependencies:** U4, U5, U6.
- **Files:** `src/auction/market/predict.py`, `src/auction/market/report.py`, `src/auction/__main__.py`, `reports/market-model-baseline.md`, `.github/workflows/ci.yml`, `tests/test_market_predict.py`, `tests/test_market_report.py`.
- **Approach:**
  - Expose a function taking a player list and a pre-auction snapshot and returning price quantiles, P(sold) and buyer probabilities. Return P(sold) only for players confirmed on the floor (R8).
  - Fit from the committed datasets on each call, so the interface takes the training years as an argument (KTD9).
  - Add a `market-report` command to `src/auction/__main__.py` that writes the markdown report: fold tables, row counts, coverage, the without-2025 variant, the 2025 diagnostic, and one verdict line per prediction type. Import `auction.market` only inside that command, so `replay` runs without the `model` extra.
  - Round every reported number to fixed decimals and start the solvers from fixed values (KTD10).
  - Commit the report and add a CI step that regenerates it and diffs it, as the replay report does, on one pinned Python version.
  - Run the CI test job and the report step with the `model` extra.
- **Patterns to follow:** `src/auction/report.py`, `tests/test_report.py`, the replay-report step in `.github/workflows/ci.yml`.
- **Test scenarios:**
  - A call with three players and a snapshot returns all three predictions for each, with price and buyer conditional on sale.
  - A player not confirmed on the floor gets price and buyer predictions and no P(sold).
  - The same snapshot built from a 2027 pool shape is accepted without any 2023-2025 specific input.
  - The generated report contains the 2025 fold labelled as a diagnostic and a verdict line per prediction type.
  - Regenerating the report from the committed datasets reproduces the committed file byte for byte.
  - The `replay` command still runs when numpy, scipy and scikit-learn are not importable.
  - Calling the interface with 2026 among the training years is refused (KTD8).
- **Verification:** CI passes with the report step, and the report's verdict lines match the fold tables.

---

## Verification Contract

| Check | Command | Applies to |
|---|---|---|
| Tests | `uv run --extra model pytest -q` | All units |
| Lint | `uvx ruff check src tests scripts` | All units |
| Format | `uvx ruff format --check src tests scripts` | All units |
| Rule files load with sources | The CI rule-loading step, extended to 2023 to 2025 | U1 |
| Dataset cross-checks | `uv run python scripts/check_market_datasets.py` | U1 |
| Report is current | `uv run --extra model python -m auction market-report --out <path>` diffed against `reports/market-model-baseline.md` | U7 |

## Definition of Done

- Every requirement R1 to R16 is met or, where a year's data does not exist, the shortfall is recorded in the report and in the dataset findings.
- Each unit's tests pass in CI, and U1's dataset checks pass for every year with data.
- No code path reads 2026 rows for fitting, tuning or model selection, and the guard's test exists (AE2).
- The report states row counts, the 2025 diagnostic, and a verdict line per prediction type.
- Abandoned-attempt code, scratch scripts and unused download helpers are removed from the diff.
