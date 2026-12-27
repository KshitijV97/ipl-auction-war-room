---
title: IPL Auction Legality Engine and Replay Checker - Plan
type: feat
date: 2026-12-05
topic: auction-legality-engine
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-brainstorm
execution: code
---

# IPL Auction Legality Engine and Replay Checker - Plan

## Goal Capsule

- **Objective:** Before the 2027 Mini Auction (Dec 16, 2026), any squad state or purchase can be checked against the IPL squad and purse rules, and the 2026 Mini Auction can be replayed to show where the encoded rules and the real outcomes disagree.
- **Product authority:** The repo owner (the user running the auction analysis). This plan covers milestone M1 only. Valuation models, market models, and bid-ceiling optimization are separate work and not active scope.
- **Means:** A dependency-light Python package of pure rule checks driven by sourced, per-year rule files, plus a replay over CSV inputs built from public 2026 data (KTD1, KTD4, KTD6).
- **Execution profile:** Greenfield, tests first (R14). Ships as one PR.
- **Stop conditions:** Stop and ask before each web download (R13). Stop if a rule value has no source of type `official`, `secondary` or `spec`, because R15 forbids an unsourced value.
- **Who finishes:** `ce-work` builds U1-U7. The user approves each download in U7 and reviews the replay findings.
- **Open blockers:** None.

---

## Product Contract

### Summary

A legality engine and a replay checker. The engine is a set of rule checks (purse, squad size, overseas caps, minimum reserve, bid increments, sold or unsold) that later code, such as the M5 optimizer, can call directly. The replay checker runs a recorded auction, the 2026 Mini Auction sourced from public web data, through those checks and reports every violation without stopping. Tests are written first, on hand-built auctions that include illegal cases.

### Problem Frame

Every later milestone produces bid ceilings or squads that are only useful if they are legal. Nothing in the repo checks legality today, and the spec's rule values (purse, increments, the minimum-reserve rule) have never been compared with how a real auction went. A rule wrong by a small margin would silently distort the optimizer, so M1 settles the rules against real data before anything depends on them.

### Key Decisions

- **Legality engine plus replay, not a full simulator.** Rival bidding policies are guesses until the market model exists, so the auction loop with bidder agents waits for M5. Governs R1-R8.
- **Replay flags violations and continues.** A rule may be wrong, the data may be wrong, or the real auction may have had an exception, and only a full report lets you tell which. Governs R10.
- **Real 2026 data is sourced from the web inside M1**, chosen over hand-made fixtures alone. Each download still needs the user's approval. Governs R13.
- **The 4-overseas Playing XI cap needs no separate check.** Any squad of 18 or more that passes R3 has at least 10 Indian players, so a legal XI always exists.

### Requirements

**Rule checks**

- R1. A team's total spend never exceeds the auction purse for that auction year (₹125 Cr for 2026, ₹130 Cr for 2027), counted from the purse remaining after retentions.
- R2. A squad never exceeds 25 players and must reach at least 18 by the end of the auction.
- R3. A squad never holds more than 8 overseas players.
- R4. After any purchase, the remaining purse covers the minimum base price for every slot still needed to reach 18 players.
- R5. The opening bid equals the player's base price, and each raise equals the increment for the current price tier. In replay, where only the final price is known, the final price must be reachable from base price on the increment ladder.
- R6. A player with at least one valid bid goes to the highest bidder at a price at or above base price; a player with none is unsold. A sale updates the buyer's purse and squad. In replay, the price must be at or above base price and an unsold player must have no buyer.
- R7. Each failed check names the rule, the team, the player and the figures involved.

**Callable use**

- R8. Given a team's current squad and purse and a candidate purchase, the engine returns legal or illegal with reasons, without needing a replay.

**Replay**

- R9. Replay reads a recorded auction in a defined tabular schema, with each team's starting purse and squad, then the sales in order (player, origin, role, capped or uncapped status, base price, buyer, price, or unsold), and applies R1-R6 to each sale.
- R10. Replay records violations and continues to the end instead of aborting.
- R11. A sale with a missing field is reported as a data problem; the engine does not guess the value.
- R12. The replay report lists every violation and gives each team's final purse, squad size and overseas count, and shows the tightest margin each team came to each rule, such as smallest purse headroom and smallest reserve slack.

**Data and tests**

- R13. M1 obtains public 2026 Mini Auction results and pre-auction squads and purses, converts them to the replay schema, and records the source. Each download is approved by the user first.
- R14. Tests are written before the rule code, using small hand-built auctions that cover a passing and a failing case for each of R1-R6.
- R15. Every rule value (purse by year, squad bounds, overseas cap, minimum base price, increment ladder) cites its published source rather than resting on a clean replay alone.

### Acceptance Examples

- AE1. **Covers R4.** Illustrative minimum base price ₹0.3 Cr. A team with 14 players and ₹1 Cr left bids ₹0.2 Cr for a 15th. That leaves ₹0.8 Cr against ₹0.9 Cr needed for 3 more slots, so the purchase is illegal.
- AE2. **Covers R3, R8.** A team already holds 8 overseas players. A candidate overseas purchase is illegal; an Indian player at the same price is legal if the other rules pass.
- AE3. **Covers R1, R10, R12.** A recorded sale pushes a team past its purse. Replay flags it with the team, player and amounts, processes every later sale, and lists it in the report.
- AE4. **Covers R11.** A sale has no origin value. Replay reports a data problem for that sale, and the team's overseas count is marked incomplete rather than assumed.

### Success Criteria

- The 2026 replay runs to completion and every flagged violation can be classified as a rule error, a data error or a real exception, with the rules corrected where the rule was wrong, and every rule value has a cited source per R15.

### Scope Boundaries

**Deferred for later**

- Bidding policies for the 10 franchises and Monte Carlo rollouts (M5).
- Valuation and market models (M2, M3).
- Retentions, Right to Match and Mega Auction rules.
- Salary cap, match fees and performance pay.
- A separate Playing XI check; R2 and R3 already guarantee a legal XI.
- Considered and not built: a machine-readable JSON report. Nothing consumes it yet, since M5 calls the checks directly; build it when a consumer appears.
- Set ordering and accelerated-round logic; unsold re-entries are treated as ordinary sales in replay.

### Dependencies / Assumptions

- No official rulebook was reachable, so the minimum base price, increment ladder and other rule values come from published secondary sources (KTD4, KTD10).
- Public 2026 data may be incomplete; R11 covers gaps.
- Spec rule values (purse, squad bounds, overseas cap) are taken as correct until replay shows otherwise.

---

## Planning Contract

**Product Contract preservation:** changed: Outstanding Questions removed because planning resolved them, and the Dependencies note on rule sources updated to match research. No requirement changed.

### Key Technical Decisions

- KTD1. **Python 3.12+ managed with `uv`; the engine uses only the standard library.** The later ML milestones are Python, and a dependency-free engine is easy for M5 to import. Tests use `pytest`. `pandas` and `lxml` sit in an optional `ingest` dependency group used only by the U7 conversion script.
- KTD2. **All money is integer lakh.** Sources mix "₹75 L" and "₹0.75 Cr", and floats break equality at increment-tier boundaries. Parsing normalises to lakh at the edge; a value that cannot be parsed is a data problem under R11.
- KTD3. **Every rule check returns PASS, FAIL or UNKNOWN with reasons, never a boolean.** R11 and AE4 need a third state. A result also carries a `follow_on` flag (KTD6). Checks are pure functions of a team state, a candidate and a rule set. Two entry points serve R8 and M5: a purchase check (R1, the 25-player cap in R2, R3, R4, R5, R6) and a final-squad check (the 18-player minimum in R2).
- KTD4. **Rule values live in per-year data files, and each value carries its source.** Each entry records value, source and source type (`official`, `secondary`, `spec` or `assumption`). The source is a URL, or for `spec` and `assumption` entries a document location such as the spec file and section. The loader refuses an entry with no source, which enforces R15 mechanically. Files: `rules/2026.json`, `rules/2027.json`.
- KTD5. **The increment ladder uses half-open tiers, and reachability walks forward from the base price.** The step is the one for the tier containing the current price, with tiers `[lower, upper)`. A price is reachable when repeated steps from the base price land on it exactly, and the base price itself counts as reachable. Ladder values: +5L below ₹1 Cr, +10L from ₹1 Cr to ₹2 Cr, +20L from ₹2 Cr to ₹5 Cr, +25L from ₹5 Cr up (secondary, see Sources). A price below base fails R6 only, and R5 is not also reported for it.
- KTD6. **Replay applies every sale to team state, even an illegal one.** The recorded outcome is what is being audited. After a team's first FAIL on R1, R2, R3 or R4, later failures of the same rule for that team are tagged as follow-ons to the first breach, so the report separates root causes from cascades. Purse headroom may go negative. Implements R10.
- KTD7. **A missing field makes only the rules that read it UNKNOWN.** A missing origin makes R3 UNKNOWN. That becomes FAIL once the known overseas count alone exceeds 8. A missing price makes R1 and R4 UNKNOWN for every later sale to that buyer, and R5 and R6 UNKNOWN for that sale. A missing base price affects R5 and R6 for that sale only. A missing role or capped status affects no rule. A sold row with no buyer, or an unknown buyer name, is a data problem and the sale is not applied. An UNSOLD row that names a known team as buyer, or carries a price, is an R6 FAIL and is not applied. Implements R6 and R11.
- KTD8. **The replay input is three CSV files plus a metadata file.**
  - `meta.json` holds the auction year, a flag saying whether row order is the real lot order, and the source list.
  - `teams.csv` holds, per team, starting purse, retained count, retained overseas count and an optional published final purse.
  - `sales.csv` holds `seq`, `player_id`, `player_name`, `status` (SOLD or UNSOLD), `buyer`, `price_lakh`, `base_price_lakh`, `origin`, `role` and `capped`.
  - `team_aliases.csv` maps name variants to team codes.

  Retained squads are counts, because public sources give counts, not names. `seq` is required, and `player_id` lets an unsold player sell later while a second sale of a sold player becomes a data problem. Implements R9.
- KTD9. **Purse is debited the full winning bid, and replay compares the computed final purse with the published one.** Media report a ₹18 Cr fee cap for overseas players in mini-auctions, with the excess going to the BCCI. Whether the purse is charged the full bid is unconfirmed. A mismatch against the iplt20.com post-auction purse is reported as a rule-or-data question, not a violation. Serves R12 and R15.
- KTD10. **The minimum base price is ₹30 L, and the reserve rule is recorded as `spec`-sourced.** ₹30 L is the lowest 2026 base price (secondary). No published source states the minimum-reserve rule beyond the spec's §4, so it carries source type `spec`. The R12 margin report will show whether the rule ever bound. Serves R4 and R15.
- KTD11. **When the source has no real lot order, `seq` follows the source table and order-dependent results are labeled estimates.** That covers margins, every R4 failure and every mid-auction failure of the 25-player cap. The `meta.json` flag drives the label in the report, and no rule is corrected on the strength of an order-estimated violation alone.

### High-Level Technical Design

Components and data flow:

```mermaid
flowchart TB
  RAW[Raw public sources, downloaded with approval] --> CONV[U7 conversion script]
  CONV --> CSV[meta.json, teams.csv, sales.csv, team_aliases.csv]
  RULES[rules/YEAR.json with sources] --> LOAD[Rule set loader]
  LOAD --> CHECKS[Rule checks: purchase check, final-squad check]
  CSV --> INGEST[Replay input loader]
  INGEST --> REPLAY[Replay engine]
  CHECKS --> REPLAY
  REPLAY --> REPORT[Markdown report]
  M5[M5 optimizer, later] -.-> CHECKS
```

Replay loop for each sale, in `seq` order:

```mermaid
flowchart TB
  S0[Check starting state of each team] --> NEXT{Next sale row?}
  NEXT -- no --> FINAL[Final-squad check per team; purse cross-check] --> OUT[Build report]
  NEXT -- yes --> VALID{Buyer known and player not already sold?}
  VALID -- no --> DP[Record data problem; do not apply] --> NEXT
  VALID -- yes --> UNS{UNSOLD row with buyer or price?}
  UNS -- yes --> R6F[Record R6 FAIL; do not apply] --> NEXT
  UNS -- no --> EVAL[Run purchase check: PASS / FAIL / UNKNOWN per rule]
  EVAL --> TAG[Tag follow-on failures per KTD6]
  TAG --> APPLY[Apply sale to team state]
  APPLY --> MARGIN[Update tightest margins] --> NEXT
```

### Assumptions

- Rule values from secondary sources (media and team sites) match the regulations actually used in 2026. The replay is the check on this.
- The 2025 mega-auction increment ladder also applied to the 2026 Mini Auction.
- The Wikipedia auction tables list all 77 sales with base prices and origin. If origin is broadly missing, R3 is UNKNOWN for most sales and the overseas cap goes untested against real data.

### Sources

- Rules: Wisden IPL 2026 explainer (squad bounds, overseas cap, no RTM); mumbaiindians.com 2026 purse explainer (base-price slabs, ₹30 L minimum); mykhel 2025 auction-rules explainer (increment ladder); Wikipedia "List of 2026 Indian Premier League personnel changes" (₹125 Cr purse); mykhel 2027 purse list (₹130 Cr purse, 2027 starting purses).
- 2026 results: Wikipedia auction tables (sales with role, base price and price), iplt20.com `/auction/2026/sold`, `/unsold` and `/teams` (official; tables load by JavaScript, so a backing data request may be needed), Wisden sold list (partial, for cross-checking).
- Pre-auction 2026 purses and slots: the Wisden explainer, totalling ₹237.55 Cr across teams. Published post-auction purses: iplt20.com.
- Known data conflict: the iplt20.com sold page shows two different total-spend figures.

### Risks

- **Every rule value is secondary.** No official BCCI or IPL rulebook was reachable. Mitigation: source types are visible in the report, and the replay plus the purse cross-check (KTD9) test the values against real outcomes.
- **The increment ladder may be wrong for mini-auctions.** Under the shipped ladder, Cameron Green's ₹25.2 Cr price is unreachable, while an older variant (+20 L above ₹2 Cr) reaches it. U7 resolves this from the replay finding and records the corrected source.
- **The official results tables load by JavaScript.** If no backing data request is found, U7 falls back to the Wikipedia tables and records the gap in `meta.json`.

---

## Output Structure

```text
pyproject.toml
rules/
  2026.json
  2027.json
src/auction/
  __init__.py
  __main__.py
  money.py
  rules.py
  checks.py
  replay_input.py
  replay.py
  report.py
scripts/
  build_2026_dataset.py
data/
  raw/2026/            (downloaded sources, kept as fetched)
  2026/                (meta.json, teams.csv, sales.csv, team_aliases.csv)
reports/
  2026-mini-auction-replay.md
tests/
  fixtures/
  test_money.py
  test_rules.py
  test_checks.py
  test_replay_input.py
  test_replay.py
  test_report.py
```

---

## Implementation Units

### U1. Project scaffold and money units

**Goal:** A runnable Python package with a test harness and exact money handling.
**Requirements:** R14; enables R5 boundary exactness (KTD2).
**Dependencies:** None.
**Files:** `pyproject.toml`, `src/auction/__init__.py`, `src/auction/money.py`, `tests/test_money.py`.
**Approach:**
1. Create the `uv` project with the `pytest` dev group and the optional `ingest` group (KTD1).
2. Add parsing from "₹75 L", "75 lakh", "0.75 Cr" and "₹1.25 Cr" forms into integer lakh, and formatting back to Cr for reports.
**Execution note:** Write the tests first.
**Test scenarios:**
- "₹75 L" parses to 75; "0.75 Cr" parses to 75; "₹25.2 Cr" parses to 2520.
- "1.25 Cr" parses to 125 exactly; no float rounding.
- "₹18.3 Cr" formats back to "₹18.30 Cr".
- An empty string, "TBD" or "₹1.234 Cr" (finer than a lakh) raises a parse error that callers turn into a data problem.
**Verification:** The test suite runs from a clean checkout with one `uv` command, and all money tests pass.

### U2. Sourced rule sets per year

**Goal:** Rule values for 2026 and 2027 loaded from data files that cannot hold an unsourced value.
**Requirements:** R1, R2, R3, R4, R5, R15 (KTD4, KTD5, KTD10).
**Dependencies:** U1.
**Files:** `rules/2026.json`, `rules/2027.json`, `src/auction/rules.py`, `tests/test_rules.py`.
**Approach:**
1. Each file holds the purse, squad minimum and maximum, overseas cap, minimum base price, the increment-tier list and the reserve rule. Each entry has value, source URL and source type.
2. The loader validates the shape and the presence of a source, and that increment tiers are contiguous and ascending. It returns an immutable rule set.
3. An unsupported year is an error, not a default.
**Test scenarios:**
- Loading 2026 gives a purse of 12500 lakh, and loading 2027 gives 13000.
- An entry without a source fails to load, naming the field.
- A `spec` entry citing a spec file and section loads without a URL.
- A tier list with a gap or overlap fails to load.
- Year 2028 fails with an unsupported-year error.
- Every shipped value has a source type, and the reserve rule's is `spec`.
**Verification:** Both shipped rule files load, and every value cites a source.

### U3. Rule checks: purchase check and final-squad check

**Goal:** Pure checks returning PASS, FAIL or UNKNOWN with reasons for a candidate purchase and for a finished squad.
**Requirements:** R1-R8 (KTD3, KTD5, KTD7); covers AE1, AE2.
**Dependencies:** U2.
**Files:** `src/auction/checks.py`, `tests/test_checks.py`.
**Approach:**
1. A team state holds purse remaining (possibly unknown), squad size, overseas count and an unknown-origin count.
2. A candidate holds origin, base price and price, any of which may be missing.
3. The purchase check evaluates R1, the 25-player cap in R2, R3, R4, R5 and R6 against the post-purchase state. It returns every failing rule, not only the first, each with rule, figures and reason (R7).
4. The final-squad check evaluates the 18-player minimum.
5. Reachability walks from the base price per KTD5.
6. Ladder tests use a fixture ladder, so a corrected shipped ladder in U7 does not break them.
**Execution note:** Write the tests first, one pass and one fail case per rule before any logic.
**Test scenarios:**
- Covers AE1. With a ₹30 L minimum, a team with 14 players and ₹1 Cr left bidding ₹0.2 Cr for its 15th fails R4: ₹0.8 Cr left against ₹0.9 Cr needed.
- Covers AE2. A team with 8 overseas players fails R3 on an overseas candidate and passes on an Indian candidate at the same price.
- A price that takes total spend past the purse fails R1.
- The 25th purchase passes the squad cap; the 26th fails it.
- A squad of 18 or more needs no reserve, so R4 slots never go negative.
- Final-squad check: 17 players fails, 18 passes.
- Increment ladder (R5):
  - sold at base passes;
  - ₹1.00 Cr from a ₹30 L base passes;
  - ₹1.05 Cr fails, because steps above ₹1 Cr are 10 L;
  - ₹1.10 Cr passes;
  - ₹2.20 Cr passes;
  - ₹5.25 Cr passes;
  - ₹25.20 Cr from a ₹2 Cr base fails under the shipped ladder.
- A price below base fails R6 only; R5 is not reported for it.
- A candidate with no origin gives R3 UNKNOWN while 7 overseas are known, and FAIL once 9 are known.
- A candidate with no price gives R1, R4, R5 and R6 UNKNOWN and still evaluates R2 and R3.
- An overseas candidate that is the 9th overseas player and over the purse fails R1, R3 and R4 together.
**Verification:** Each of R1-R6 has a passing and a failing test (R14), and AE1 and AE2 are enforced by named tests.

### U4. Replay input loader

**Goal:** Load and validate a recorded auction into typed starting state and ordered sales, turning every data gap into a recorded data problem.
**Requirements:** R9, R11 (KTD7, KTD8, KTD11); covers AE4's input side.
**Dependencies:** U1.
**Files:** `src/auction/replay_input.py`, `tests/test_replay_input.py`, `tests/fixtures/` (small hand-built auctions).
**Approach:**
1. Read `meta.json`, `teams.csv`, `team_aliases.csv` and `sales.csv`.
2. Resolve buyer names through the alias table.
3. Parse money through U1.
4. Sort by `seq`; a missing or duplicate `seq` is a load error, because order drives R4 and margins.
5. A missing or unsupported year is a load error.
6. Field-level gaps become data problems attached to the row rather than errors.
**Test scenarios:**
- A clean fixture loads 10 teams and N ordered sales.
- "RCB" and "Royal Challengers Bengaluru" both resolve to the same team.
- An unknown buyer name is a data problem on that row.
- A duplicate `seq` fails the load with the row numbers.
- A row with no origin loads with a data problem and origin unknown.
- A price written as "₹0.75 Cr" and one written as "75" lakh load to the same value.
**Verification:** Every hand-built fixture loads, and every malformed one either fails with a clear message or carries the expected data problems.

### U5. Replay engine

**Goal:** Run a loaded auction through the checks in order, apply every sale, and produce violations, data problems, final state and margins.
**Requirements:** R2, R9, R10, R11, R12 (KTD6, KTD7, KTD9); covers AE3, AE4.
**Dependencies:** U3, U4.
**Files:** `src/auction/replay.py`, `tests/test_replay.py`.
**Approach:**
1. Check each team's starting state before the first sale and record any breach as a starting-state violation.
2. For each sale, apply the player transitions:
   - unsold, then unsold: allowed;
   - unsold, then sold: allowed, using that row's base price;
   - sold, then any later row: a data problem, and the later row is not applied.
3. Run the purchase check, tag follow-ons (KTD6), apply the sale and update margins. Margins are purse headroom, reserve slack, overseas slack and squad slack, and may be negative or n/a when inputs are unknown.
4. After the last sale, run the final-squad check per team. Annotate a short squad with that team's data-problem count.
5. Compare the computed final purse with the published final purse when one is given (KTD9).
**Execution note:** Write the tests first against hand-built fixtures.
**Test scenarios:**
- Covers AE3. An over-purse sale is flagged with team, player and amounts; every later sale is still processed; the violation appears in the result.
- A team already over its purse that buys again gets R1 and R4 failures tagged as follow-ons to the first breach.
- Covers AE4. A sale with no origin is applied, reported as a data problem, and the team's overseas count is marked incomplete.
- An unsold player sold later in the file is accepted; a sold player sold again is a data problem and not applied.
- A sale to an unknown buyer is not applied, so purses are unchanged.
- An UNSOLD row naming a known team as buyer is an R6 FAIL and is not applied.
- A team at 9 overseas that buys an Indian player gets an R3 failure tagged as a follow-on.
- A team with no starting purse gets R1 and R4 UNKNOWN for the whole replay and n/a purse margins.
- A starting state above 25 players is reported before any sale.
- A team ending with 17 players gets one final-squad violation.
- Computed final purse ₹0.45 Cr against a published ₹0.45 Cr gives no question; against a published ₹7.65 Cr it gives a purse-mismatch question.
- With row order flagged as not lot order, margins, R4 failures and mid-auction squad-cap failures are marked as estimates.
**Verification:** All replay fixtures give the expected violations, data problems, final states and margins. AE3 and AE4 pass by named tests.

### U6. Report and command line

**Goal:** A readable Markdown report from one command.
**Requirements:** R7, R12.
**Dependencies:** U5.
**Files:** `src/auction/report.py`, `src/auction/__main__.py`, `tests/test_report.py`.
**Approach:**
1. Running `python -m auction replay <dataset-dir>` writes the Markdown report to a chosen output path.
2. Markdown sections, in order:
   - summary counts;
   - root-cause violations, then follow-ons;
   - data problems;
   - per-team final state;
   - tightest margins per team and rule;
   - purse cross-check questions;
   - the rule values used, with their sources.
3. The process exits zero whether or not violations exist, because findings are output, not failure. A load error exits non-zero.
**Test scenarios:**
- A small fixture's Markdown report matches a stored expected file.
- The report lists every violation with rule, team, player, figures and follow-on flag.
- A dataset with a load error exits non-zero with the message; one with violations exits zero.
- The rule-sources section lists every rule value with its source type.
**Verification:** One command turns any fixture directory into the report.

### U7. 2026 dataset and replay findings

**Goal:** A real 2026 Mini Auction dataset in the replay schema, a replay report, and each finding classified.
**Requirements:** R13, R15, and the Success Criteria.
**Dependencies:** U6.
**Files:** `scripts/build_2026_dataset.py`, `data/raw/2026/`, `data/2026/meta.json`, `data/2026/teams.csv`, `data/2026/sales.csv`, `data/2026/team_aliases.csv`, `reports/2026-mini-auction-replay.md`, `rules/2026.json`, `rules/2027.json`.
**Approach:**
1. Ask the user before each download, naming file, source and size. Store raw files unchanged under `data/raw/2026/`.
2. Build `sales.csv` from the Wikipedia auction tables, including the 79 unsold players. Fill gaps from iplt20.com where reachable, and record each field's source in `meta.json`.
3. Build `teams.csv` from the Wisden pre-auction purses and slots and the iplt20.com post-auction purses.
4. Run the replay. Classify each violation and purse question as a rule error, a data error, a real exception or an order artifact, in a findings section of the report.
5. Where a rule was wrong, correct it in both `rules/2026.json` and `rules/2027.json` with a new source, unless a cited source shows the rule changed between years. Rerun.
**Execution note:** Data work, so checks are counts and cross-checks rather than unit tests.
**Test expectation:** none -- one-off conversion; its correctness is verified by the cross-checks below.
**Verification:**
- The dataset has 77 sold and 79 unsold rows.
- Starting purses total ₹237.55 Cr.
- Each team ends with 25 players, matching iplt20.com.
- The report has a classification for every finding.

---

## Verification Contract

| Check | Command or signal | Applies to |
|---|---|---|
| Unit and fixture tests | `uv run pytest` | U1-U6 |
| Replay on 2026 data | `uv run python -m auction replay data/2026` produces `reports/2026-mini-auction-replay.md` | U7 |
| Rule sourcing | Every entry in `rules/2026.json` and `rules/2027.json` loads with a source | U2, R15 |
| Dataset cross-checks | 77 sold, 79 unsold, starting purses ₹237.55 Cr, final squads of 25 | U7 |

---

## Definition of Done

- `uv run pytest` passes from a clean checkout, with a passing and a failing test for each of R1-R6 and named tests for AE1-AE4.
- Both rule files load, and every value shows its source and source type.
- The 2026 replay runs to completion, and every violation and purse question in the report is classified.
- Any rule corrected because of the replay cites its new source.
- No dead-end or experimental code from abandoned approaches remains in the diff.
