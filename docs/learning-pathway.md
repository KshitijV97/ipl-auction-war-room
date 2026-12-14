# How this was built

## The mathematics of an IPL auction model, from the first rule to the last backtest

## Preface

This is the long version of the project. It explains every model in Auction War Room, the mathematics under each one, the numbers the project actually produced, and the places where an idea that looked right in theory lost to something simpler.

It assumes no background in machine learning, statistics, or Python. Every symbol is defined where it first appears. Every formula is followed by a plain-language reading. Where a model makes a choice, the chapter says what the choice was, what it cost, and what the evidence was.

It is written as a record of how the work was done, not as a course. The project had a deadline, a small amount of data, and a real auction to prepare for. Most of the interesting decisions came from those constraints, not from a textbook.

### The four questions

The project exists to answer four practical questions about any player in an IPL auction pool:

1. Will this player be sold at all?
2. If he sells, roughly what price band will the bidding reach?
3. What is he worth to a team next season, in expected on-field contribution?
4. Given a team's remaining purse and the gaps in its squad, what is the highest bid it should make?

The first three are prediction problems. The fourth is an optimisation problem that consumes the first three. The project has built the rules engine, the valuation model, the market model, a one-time backtest of those models on the 2026 auction, and the bid-ceiling engine, which produced the published 2027 ceiling sheet. The live target is the 2027 Mini Auction on 16 December 2026.

A fifth question sits underneath all of them: are the answers any good? That question turned out to be harder, and more useful, than any single model.

### Units and conventions

Money is stored as a whole number of **lakh**. One crore is one hundred lakh, so

$$
1\text{ Cr} = 100\text{ lakh}.
$$

A price of ₹25.20 Cr is 2,520 lakh. A base price of ₹30 L is 30 lakh. The project never stores money as a decimal number of crore, because repeated addition and subtraction of decimal fractions accumulates small errors, and an auction is nothing but repeated addition and subtraction. The replay has to reproduce every team's published final purse to the lakh. Integers make that check exact.

The word **season** means the IPL season played in a calendar year. A valuation made for the auction before the 2026 season uses only matches played before that auction's date. The 2026 auction and the 2026 IPL season are different events: the auction happened in December 2025, the season in 2026.

**Lakh** is written `L` in the data. **Crore** is written `Cr` in prose. A table that says `1800.000` is in lakh, so it means ₹18.00 Cr.

### A few symbols

The formulas are kept small, but a few symbols appear often. They are shorthand, not a separate language.

| Symbol | Reading |
|---|---|
| $\sum_i x_i$ | Add up the values $x_i$ over every row $i$. |
| $\ln x$ | The natural logarithm of $x$: the power to which $e \approx 2.718$ must be raised to get $x$. |
| $e^x$ | The exponential function, the inverse of $\ln$. |
| $\Pr(A \mid B)$ | The probability of $A$ given that $B$ is true. |
| $x \in \{0,1\}$ | $x$ is either 0 or 1. |
| $\le$, $\ge$ | Less than or equal to, greater than or equal to. |
| $\max(0, x)$ | The larger of 0 and $x$; it clips negative values to zero. |
| $\operatorname{median}(x)$ | Sort the values and take the middle one (the average of the two middle values if there is an even count). |

A logarithm turns a ratio into a difference: $\ln(a/b) = \ln a - \ln b$. That is why the price models work with $\ln(\text{price}/\text{base})$: a price doubling is the same additive step whether the player costs ₹30 L or ₹3 Cr.

### How the document is arranged

Part I is the room: the auction rules, the bid ladder, and the replay that checks reality against the rulebook. Part II turns cricket matches into numbers. Part III converts those numbers into a value in lakh. Part IV models the market: sale, price, and buyer. Part V reports what happened when the frozen models met the 2026 auction, and what the project learned.

Each chapter ends with a short **Where this lives** line naming the file or report that holds the implementation or the number. Those lines are for readers who want to check the claim, not a requirement for following the argument.

### A note on the numbers

The project commits its data and its reports. The numbers quoted here come from those committed files:

- `reports/2026-mini-auction-replay.md`
- `reports/market-model-baseline.md`
- `reports/valuation-baseline.md`
- `reports/backtest-2026.md`
- `data/valuation/verdict.json`
- `data/backtest/2026.json`

The 2026 backtest was run once on a frozen commit. It is not re-run. Some numbers in the repository were produced after that record, by fixes that could not change it. Where that matters, the text says so.

**Read the dates as model versions, not just auction years.** The frozen 2026 run scored the price *model* and had no sale-probability score. Later code serves the price *baseline*, estimates P(sold | shortlisted) on player-by-player reconciled pools, and uses a new FMV curve. Think of the backtest as a photograph of the earlier pipeline: changing the pipeline does not update the photograph. The current components have 2023 and 2024 fold evidence, but the complete current pipeline and the future bid ceiling have no independent 2026 test. The pre-M5 remediation gate in `docs/plans/2026-12-07-pre-m5-remediation-plan.md` lists the checks that were made before the ceilings were published.

| Component | Frozen 2026 test (`m4-freeze`, scored once) | Current verdict (2023 and 2024 folds) | Served for 2027 |
|---|---|---|---|
| Price band | Model 0.242 pinball against baseline 0.213: the model lost | The model does not beat the baseline in both folds | Baseline band (percentiles within the base-price band), the comparator in the 2026 test, not its headline |
| Winning team | Model 2.237 log loss against uniform 2.303: the model won | The model beats uniform in both folds (2.285 against 2.303) | Buyer model, as a pre-auction prior |
| P(sold \| shortlisted) | Not scored: the model did not exist yet | The model beats the band sale rate in both folds (0.468 against 0.487, 0.475 against 0.490) | Sale model |
| Season points | Baseline 0.545 Spearman (headline) against model 0.583 | The model does not beat the baseline in every season | Baseline |
| FMV | Flat-rate baseline only | The power-liquidity curve beats the flat rate in both folds (1.083 against 1.115, 1.354 against 1.396) | Power-liquidity curve, added after the test |
| Bid ceilings (M5) | Not built | No fold verdict. A retrospective 2026 replay keeps every squad legal; the ceilings beat a band-median strategy for 5 of 10 teams (not used to choose the cap: 2026 has been seen) | Served as an untested walk-away guide: the 2027 sheet |

---

## Contents

- [Part I. The room](#part-i-the-room)
- [Part II. What a player did](#part-ii-what-a-player-did)
- [Part III. What a player is worth](#part-iii-what-a-player-is-worth)
- [Part IV. The market](#part-iv-the-market)
- [Part V. The test and the lessons](#part-v-the-test-and-the-lessons)
- [Appendix A. Notation](#appendix-a-notation)
- [Appendix B. The formulas in one place](#appendix-b-the-formulas-in-one-place)
- [Appendix C. Glossary](#appendix-c-glossary)
- [Appendix D. Reading list](#appendix-d-reading-list)
- [Appendix E. Reproducing the results](#appendix-e-reproducing-the-results)

---

## Part I. The room

### 1. An auction is a sequence, not a spreadsheet

The obvious way to model an IPL auction is to collect a table of players and their statistics, add a column for the price each one fetched, and fit a model that predicts the price. Public attempts do exactly that. They usually end with a model that explains very little, because the price is not a property of the player alone.

The same player can fetch very different prices in different auctions. The price depends on how much money the ten teams have left, how many squad slots they still need, how many overseas slots remain, which players came up earlier, and which players are still to come. A batter who is the last good batter in the room attracts bids that a batter of the same quality would not attract in a room full of batters. The auction is a sequential game under hard rules, and the sequence is part of the data-generating process.

A concrete example from 2026: Cameron Green sold for ₹25.20 Cr against a base price of ₹2.00 Cr. That is a ratio of 12.6. No static table of career statistics predicts a ratio of 12.6 without knowing something about the room. The same auction had 77 sales and 292 unsold players. The unsold players were not all worse than the sold ones. Some were never brought to the floor; others were brought up at the wrong time, or in a role that no team still needed.

The project therefore separates the problem into layers:

1. **The rules engine.** It answers a question that has nothing to do with prediction: given a team's purse, squad, and overseas count, is this purchase legal? This layer is deterministic. It can be tested against a real auction.
2. **The valuation model.** It estimates what a player will contribute next season, independent of what the market pays. This is the "intrinsic" part.
3. **The market model.** It estimates whether a player sells, what price band the room reaches, and which team is most likely to buy. This is the "room" part.
4. **The allocation engine.** It combines value, price, and rules to choose a squad and a maximum bid. This is the part not yet built.

The separation matters because the layers fail in different ways. A valuation model can be wrong about a player and still be useful for ranking. A market model can be right about the average price and useless for a particular player. A rules engine cannot be "roughly right": a purchase is legal or it is not.

The 2026 auction is the project's replay case. It has 77 sold players, 292 unsold rows, ten teams, a ₹125 Cr purse, and a published final purse for every team. The replay runs all 369 rows through the rules and checks the final state. The reconciled purse totals are firm checks. The order-sensitive margins are estimates because the true lot order is not in the dataset.

> **What this changed.** The project stopped trying to predict price from player statistics alone. Price became a market output, with its own model, its own baseline, and its own evaluation. The player's value became a separate quantity, measured in expected season points.

*Where this lives: `src/auction/replay.py`, `src/auction/checks.py`, `reports/2026-mini-auction-replay.md`.*

### 2. Money as integers, and why that is a modelling decision

The first line of defence against a silent error is the unit. The project stores every price, base price, purse, and reserve as an integer number of lakh. The parser accepts strings such as `₹75 L`, `75 lakh`, `0.75 Cr`, and `75` (bare numbers are lakh). It refuses anything finer than one lakh.

The reason is not fussiness. The replay subtracts 77 prices from ten purses and compares each final purse with a published figure. If the prices were stored as floating-point numbers in crore, the arithmetic would still look right to two decimal places, but the equality check would fail on values like `2.4000000000000004`. More importantly, a price that is "₹2.4 Cr" in one source and "₹2.40 Cr" in another can hide a real discrepancy of a few lakh. Integers force the question: is it exactly 240 lakh?

There is a second, subtler reason. The auction rules are written in lakh: the minimum base price is ₹30 L, the bid steps are ₹5 L, ₹10 L, and ₹20 L. A purse of ₹125 Cr is 12,500 lakh. If the model works in crore with decimals, every rule check needs a conversion, and every conversion is a place where a factor of 100 can go missing. One unit, one representation, one place to be wrong.

The project also has a `format_cr` function that turns 2,520 lakh back into `₹25.20 Cr` for reports. Formatting is a display concern; storage is not.

> **Worked example.** A team starts with ₹23.00 Cr, which is 2,300 lakh. It buys a player for ₹2.40 Cr (240 lakh) and another for ₹75 L (75 lakh). The remaining purse is $2300 - 240 - 75 = 1985$ lakh, or ₹19.85 Cr. If the same arithmetic were done in crore with decimals, the intermediate values would be 23.00, 2.40, and 0.75; the result is 19.85, but the binary representation of 0.75 and 2.40 is not exact. The error is tiny, but the replay's equality check is not.

> **What this changed.** The rules engine has no floating-point money. The replay can assert exact equality with the published final purse, and the 2026 replay does: every team's computed final purse equals the published purse.

*Where this lives: `src/auction/money.py`, `src/auction/rules.py`.*

### 3. The rules as inequalities

An IPL auction has a short list of hard constraints. For the 2026 and 2027 auctions the project uses these values:

| Rule | 2026 | 2027 | What it means |
|---|---:|---:|---|
| Auction purse | ₹125 Cr | ₹130 Cr | The most a team can spend on auction buys, after retentions. |
| Squad size | 18 to 25 | 18 to 25 | A team must reach 18 players and can never hold more than 25. |
| Overseas players | at most 8 | at most 8 | The full squad cap, not the playing XI cap of 4. |
| Lowest base price | ₹30 L | ₹30 L | The minimum price at which a player can be listed. |
| Bid steps | +5 L, +10 L, +20 L | +5 L, +10 L, +20 L | Below ₹1 Cr, ₹1 Cr to ₹2 Cr, and ₹2 Cr upward. |

Source values live in `rules/<year>.json`. Each value carries a source and a source type: `official`, `secondary`, `spec`, or `assumption`. The type is part of the data, because a rule inferred from the prices is weaker evidence than a rule published by the league. The 2026 bid ladder is an `assumption`, and Chapter 4 explains why.

At any moment a team has a state:

- $P$: purse remaining, in lakh;
- $s$: squad size, including retained players;
- $o$: known overseas players;
- $u$: players whose origin is unknown.

A purchase of a player with base price $b$ at price $p$ is checked against the state *after* the purchase. The checks are inequalities:

$$
\begin{aligned}
P - p &\ge 0 && \text{(purse)} \\
s + 1 &\le 25 && \text{(squad maximum)} \\
o + \mathbf{1}[\text{overseas}] &\le 8 && \text{(overseas cap)} \\
P - p &\ge \max(0,\,18 - (s+1)) \cdot 30 && \text{(reserve)} \\
p &\ge b && \text{(price at or above base)}
\end{aligned}
$$

The reserve deserves attention because it is the least obvious rule. A team must finish with at least 18 players. If it has $s$ players after a purchase, it still needs $18 - (s+1)$ players to reach the minimum, and each of those will cost at least the lowest base price, ₹30 L. So it must keep back

$$
\text{reserve}(s) = \max(0,\,18 - s) \cdot 30 \text{ lakh}.
$$

If $s \ge 18$, the reserve is zero. If $s = 15$, the reserve is $3 \cdot 30 = 90$ lakh. The rule is a necessary condition, not a guarantee: a team can satisfy the reserve and still fail to fill its squad if the remaining players are all too expensive or if it runs out of eligible players. But without the reserve, a team can spend itself into an illegal final state, and the auction does not allow that.

> **Worked example.** A team has 15 players and ₹1.00 Cr (100 lakh) left. It bids ₹30 L for a player. After the purchase it has 16 players and 70 lakh. The reserve for 16 players is $(18-16) \cdot 30 = 60$ lakh. Since $70 \ge 60$, the purchase passes the reserve check. If the bid were ₹50 L, the remaining purse would be 50 lakh, below the 60 lakh reserve, and the purchase would fail even though the team could still pay for the player.

The checks return one of three values: `PASS`, `FAIL`, or `UNKNOWN`. The third value is not a cop-out. If a player's origin is missing, the overseas check cannot be proved either way. Returning `UNKNOWN` is more honest than returning `PASS` and later discovering that the team had nine overseas players. The same three-valued logic appears in the final squad check: a team below 18 fails, a team at or above 18 passes.

There is also a final check that the squad reaches the minimum of 18. The replay applies it after all sales.

> **What this changed.** Every rule became a pure function of the state and the candidate purchase. That made the rules testable without an auction, and it let the replay distinguish a real violation from a data problem. The rules file is also the single place where a year's values live, so a rule change does not hide inside model code.

*Where this lives: `src/auction/checks.py`, `src/auction/rules.py`, `rules/2026.json`, `rules/2027.json`.*

### 4. The bid ladder is a path, not a price list

The bid ladder is the rule that turned out to be wrong in the published sources, and the replay is what caught it.

An open ascending auction does not allow arbitrary prices. The auctioneer starts at the base price and raises by a fixed step that depends on the current price. In 2026 the project uses:

$$
\text{step}(p) =
\begin{cases}
5 & 0 \le p < 100,\\
10 & 100 \le p < 200,\\
20 & p \ge 200,
\end{cases}
$$

with $p$ in lakh. Starting from a base price $b$, the reachable prices are the values produced by repeatedly adding the step at the current price:

$$
p_0 = b, \qquad p_{k+1} = p_k + \text{step}(p_k).
$$

A recorded price is legal only if it appears in that sequence. This is a reachability question on a directed graph whose vertices are integer prices and whose edges go from $p$ to $p + \text{step}(p)$. The graph is a set of paths, not the whole number line.

> **Worked example.** Take a base price of ₹2.00 Cr, or 200 lakh, and a final price of ₹25.20 Cr, or 2,520 lakh. At 200 the step is 20. The number of steps is $(2520 - 200)/20 = 116$, an integer, so the price is reachable: start at 200 and add 20 one hundred and sixteen times.

> **Worked example.** Take a base price of ₹30 L and a final price of ₹14.20 Cr, or 1,420 lakh. From 30 to 100 the step is 5, so 14 steps take the price to 100. From 100 to 200 the step is 10, so 10 steps take it to 200. From 200 to 1,420 the step is 20, so $(1420-200)/20 = 61$ steps. The total path is $14 + 10 + 61 = 85$ increments, and every one lands on an integer price. The price is reachable.

Now use the ladder the project first shipped, which had a +25 L step above ₹5 Cr (500 lakh). From 200 to 500 the step is 20, and 500 is reachable in 15 steps. Above 500 the step is 25, so a price $p > 500$ is reachable only if $p - 500$ is a multiple of 25. For ₹25.20 Cr, $2520 - 500 = 2020$, and $2020/25 = 80.8$, not an integer. The price is not reachable. The same problem appeared on eight other sales.

The first replay run reported nine violations, all on the increment ladder. The players were Cameron Green (₹25.20 Cr), Ravi Bishnoi (₹7.20 Cr), Rahul Chahar (₹5.20 Cr), Auqib Dar (₹8.40 Cr), Prashant Veer (₹14.20 Cr), Kartik Sharma (₹14.20 Cr), Josh Inglis (₹8.60 Cr), Mustafizur Rahman (₹9.20 Cr), and Mangesh Yadav (₹5.20 Cr). Every one is reachable under a +20 L step from ₹2 Cr upward, and none under +25 L above ₹5 Cr. The prices matched the official sold list and Wikipedia, and the nine sales were spread across six teams, so the most likely explanation was not a data error or a one-off exception. It was the rule.

The ladder was corrected in `rules/2026.json` and `rules/2027.json` to +20 L above ₹2 Cr. The source type is `assumption`, because no official rulebook was reachable. The evidence is the 77 official prices. After the fix the replay reports zero violations.

This is a small piece of mathematics with a large consequence. If the ladder is wrong, then a bid-ceiling engine that respects it will refuse legal bids or allow illegal ones. Every downstream ceiling inherits the error. The replay found it because it asked a question the published rulebook did not: can the recorded prices be generated by the stated steps?

> **The general lesson.** A rule is a hypothesis. A recorded auction is a test. When the test fails, the first question is not "which data point is wrong?" but "which assumption is wrong?" The nine prices were not nine errors; they were one error, repeated.

*Where this lives: `src/auction/checks.py` (`reachable`), `reports/2026-mini-auction-replay.md`, `rules/2026.json`.*

### 5. Replaying 77 sales

The replay is the project's ground-truth machine. It takes a recorded auction, starts every team at its pre-auction state, and walks the sales in order. For each sale it runs the purchase checks, records any finding, then updates the team's state. At the end it checks the squad minimum and compares each computed final purse with the published one.

The state transition is simple:

$$
(P, s, o, u) \;\longrightarrow\; (P - p,\; s + 1,\; o + \mathbf{1}[\text{overseas}],\; u + \mathbf{1}[\text{origin unknown}]).
$$

If the price is missing, the purse becomes unknown rather than guessed. If the origin is missing, the overseas count is left uncertain. The replay does not fill gaps with plausible values; it records them as data problems.

Two design choices make the output readable.

**Cascade suppression.** Suppose a team's purse is already negative because of an earlier bad row. Every later purchase by that team will also fail the purse check, and possibly the reserve check. Reporting each one as an independent violation would bury the root cause. The replay records the first failure of a rule for a team as the root cause and marks later failures of the same rule as follow-ons. In 2026 there were zero root-cause violations and zero follow-ons after the ladder fix.

**Order dependence.** Some checks depend on the order of sales. The reserve check depends on how many players a team has when a player comes up. The squad maximum depends on how many players it already holds. If the recorded row order is the true lot order, the margins are exact. If it is only a feed order, the margins are estimates. The 2026 data's row order is the auction-list serial number, not the true lot order; accelerated rounds and re-entries are not captured. The replay therefore labels order-dependent results as estimates. It still validates the final totals, which do not depend on order.

The replay also computes **margins**: how close each team came to each limit. For every team it tracks the minimum purse headroom, the minimum reserve slack, the minimum overseas slack, and the minimum squad slack over the auction. These are the numbers a bid-ceiling engine will care about, because they say when a team is close to a hard wall.

The 2026 output is clean:

- 369 sales replayed: 77 sold, 292 unsold.
- 0 root-cause violations, 0 follow-ons, 0 data problems, 0 unknown checks.
- 0 purse cross-check questions: every computed final purse equals the published purse.
- Every team ends at 25 players.
- Overseas counts end at 7 or 8; no team exceeds 8.

The tightest margins are informative. CSK finished with ₹2.40 Cr, DC with ₹0.35 Cr, RCB with ₹0.25 Cr. Several teams hit an overseas slack of 0, meaning they filled all eight overseas slots. Squad slack reaches 0 for every team, because every team ends at 25. The reserve rule never binds in the recorded data: every team finishes above the 18-player minimum, so the reserve is only relevant mid-auction, and the row order is not exact enough to test it precisely. That is an honest limit, not a pass.

> **What the replay did not test.** The reserve rule is `spec`-sourced and unconfirmed. The overseas cap was reached but not exceeded. The unsold list contains players never brought to the floor, so it cannot isolate the 79 who were. The lot order is not exact. These are written down in the report rather than hidden behind a green checkmark.

> **What this bought.** A rules engine that can be pointed at any year's auction, a set of rule values with sources, and a replay that found a real error in the published ladder. The engine is also the component the future bid-ceiling optimiser will call to keep its suggestions legal.

*Where this lives: `src/auction/replay.py`, `src/auction/replay_input.py`, `reports/2026-mini-auction-replay.md`.*

---

## Part II. What a player did

### 6. One row per player per match

The valuation model does not start with season totals. It starts with a single row for each player in each match. A row says: this player, in this competition, on this date, for this team, scored these counting stats. The season total is then a sum over rows.

That shape is worth explaining because it decides what questions the data can answer. A season-total table can tell you a player scored 400 points. It cannot tell you whether those points came in April or October, in the IPL or in the Vitality Blast, against a strong attack or a weak one, or in six matches or sixteen. The model needs those distinctions, so the row is the match, not the season.

The committed table has these columns:

| Column | Meaning |
|---|---|
| `competition` | League code: `ipl`, `t20s`, `sma`, `bbl`, `psl`, `cpl`, `sat`, `ilt`, `hnd`, `ntb`, `mlc`. |
| `match_id` | The match the row belongs to. |
| `date` | The match date. |
| `season` | The competition's season label. |
| `cricsheet_id` | The player's identifier in Cricsheet. |
| `team` | The team the player appeared for. |
| `runs`, `balls_faced`, `fours`, `sixes` | Batting. |
| `dismissed` | Whether the player was out. |
| `balls_bowled`, `runs_conceded`, `wickets`, `bowled_lbw`, `maidens` | Bowling. |
| `catches`, `stumpings`, `run_outs_direct`, `run_outs_indirect` | Fielding. |
| `points` | Fantasy points, computed at load time from the fixed table. |

The table covers eleven T20 competitions from 2020 onward. The committed dataset has about 133,000 player-match rows. The IPL portion is 487 matches and 11,277 rows. Men's T20 internationals are the largest source: 2,843 matches and 62,553 rows. The domestic and overseas leagues add the rest.

The target is different from the history. For a valuation made before the 2026 auction, the history is every row strictly before the auction date. The target is the player's realised points in the 2026 IPL season. The model never sees a match played after the auction date, including matches in the same IPL season it is trying to predict. That cut is the most important defence against leakage, and Chapter 26 returns to it.

> **Worked example.** A player appears in 12 IPL matches in 2025 and scores 40, 12, 0, 55, 8, 21, 30, 4, 66, 18, 0, and 27 points. His 2025 season total is the sum: 281 points. His per-match rate is $281/12 = 23.4$. The row-level table also says how many of those matches were recent, which competition they were in, and how much he bowled. A season-total table would collapse all of that into one number.

> **What this bought.** The model can weight recent matches more than old ones, adjust for competition strength, and separate "how good was he per match" from "how often did he play". Those are three different questions, and the row-level table keeps them separate.

*Where this lives: `data/valuation/player_matches.csv.gz`, `src/auction/valuation/history.py`.*

### 7. The points table: one number for every role

A valuation needs a common currency. Runs and wickets are not comparable: a batter's 50 runs and a bowler's 3 wickets both help a team, but not in the same units. The project converts every player-match into **fantasy points** using one fixed table, modelled on the Dream11 T20 classic scoring system.

The table is in `rules/fantasy_points.json`. The main values:

| Action | Points |
|---|---:|
| Appearance | 4 |
| Run | 1 |
| Four | 1 |
| Six | 2 |
| 30 runs | +4 |
| 50 runs | +8 |
| 100 runs | +16 |
| Duck (out for 0) | −2 |
| Wicket | 25 |
| Bowled or LBW wicket | +8 |
| 3 wickets | +4 |
| 4 wickets | +8 |
| 5 wickets | +16 |
| Maiden over | 12 |
| Catch | 8 |
| 3 catches | +4 |
| Stumping | 12 |
| Direct run-out | 12 |
| Indirect run-out | 6 |

There are also economy-rate and strike-rate bonuses, applied only above a minimum number of balls. The economy rule reads, in order: below 5 runs per over +6; below 6 +4; at most 7 +2; below 10 0; at most 11 −2; at most 12 −4; above 12 −6. The strike-rate rule reads: above 170 +6; above 150 +4; at least 130 +2; at least 60 −2; at least 50 −4; below 50 −6. The first matching rule wins, which is why the order matters at the boundaries.

The milestone and multi-wicket bonuses do not stack. A batter who reaches 100 gets the +16 bonus, not +16 +8 +4. A bowler who takes 5 wickets gets +16, not +16 +8 +4. The table lists the thresholds separately because they are separate branches, not cumulative rewards.

> **Worked example: a batter.** He scores 45 runs off 29 balls, with 5 fours and 2 sixes, and is not out. He takes one catch. His strike rate is $45 \cdot 100 / 29 = 155.2$. The points are: appearance 4, runs 45, fours 5, sixes 4, 30-run milestone 4, strike-rate bonus for 155.2 (+4), catch 8. The total is $4 + 45 + 5 + 4 + 4 + 4 + 8 = 74$. If he had faced one more ball, his strike rate would be 150.0, and the rule would fall to the "at least 130" branch, giving +2 instead of +4. A single ball can change the score by two points.

> **Worked example: a bowler.** He bowls 4 overs, concedes 24 runs, takes 3 wickets (two bowled or LBW), and bowls 2 maidens. His economy is $24 \cdot 6 / 24 = 6.0$ runs per over. The points are: appearance 4, wickets $3 \cdot 25 = 75$, bowled/LBW $2 \cdot 8 = 16$, three-wicket bonus 4, maidens $2 \cdot 12 = 24$, economy bonus at 6.0: the "below 5" and "below 6" rules do not match, the "at most 7" rule gives +2. The total is $4 + 75 + 16 + 4 + 24 + 2 = 125$.

The table is a choice, not a law of cricket. Published Dream11 values disagree across sources, and the project pinned its own version with a source note and a date. The reason is that ranking players only needs the table to be fixed, not to match a live app exactly. If the table changed between seasons, a player's 2024 points and 2025 points would not be comparable, and the model would learn a scoring change as if it were a change in ability.

The table also has simplifications. The duck penalty and the strike-rate points apply to every player regardless of role. The Hundred is scored with the same table even though its format is different. These are recorded in the JSON file rather than hidden. They make the number less precise as a measure of cricketing value, but they make it consistent across roles and competitions, which is what the ranking model needs.

> **Why not WAR?** Wins Above Replacement is a better-known measure in some sports, but it needs a replacement level: what would a freely available player have produced in the same role? Cricket's replacement level is not observed cleanly, and building one would add a second model with its own assumptions. Fantasy points are computable directly from the ball-by-ball record and are comparable across batters, bowlers, and all-rounders. The project chose the concrete, role-comparable measure and accepted its crudeness. The choice is recorded as KTD1 in the valuation plan.

> **What this bought.** One number per player-match, comparable across roles and competitions, with no hidden role-specific scaling. The model can then ask whether a player's rate is high or low without first solving the replacement-level problem.

*Where this lives: `rules/fantasy_points.json`, `src/auction/valuation/scoring.py`.*

### 8. Putting eleven competitions on one scale

A point in the Big Bash is not the same as a point in the IPL. The bowling is different, the pitches are different, the pressure is different, and the travel is different. If the model pooled every competition without adjustment, a player who scored heavily in a weaker league would look better than he is.

The project estimates a **strength factor** for each competition from players who appear in both that competition and the IPL. The idea is a paired comparison: the same person, in two environments, gives an exchange rate.

For a competition $c$ and a player $i$, let $r_{i,c}$ be the player's points per match in competition $c$ within the three years before the auction date, and $r_{i,\text{IPL}}$ the same in the IPL. Only players with at least 5 matches in each are used. The ratio

$$
s_i = \frac{r_{i,\text{IPL}}}{r_{i,c}}
$$

says how many IPL points one point in competition $c$ was worth for that player. The competition's factor is the median of those ratios:

$$
f_c = \operatorname{median}_i(s_i).
$$

The IPL factor is fixed at 1. A competition with fewer than 15 overlapping players takes the median of the other non-IPL factors, so a thin league does not get an unstable estimate of its own.

> **Worked example.** Three players appear in both the BBL and the IPL. Player A scores 30 per match in the BBL and 36 in the IPL, ratio 1.20. Player B scores 20 and 15, ratio 0.75. Player C scores 40 and 36, ratio 0.90. The median of 1.20, 0.75, and 0.90 is 0.90. A BBL point is therefore treated as 0.90 IPL points. A 50-point BBL match becomes 45 IPL-scaled points.

The actual factors at the 2025 cutoff are in `reports/valuation-baseline.md`. The IPL is 1.000. The Big Bash is 0.888, the Caribbean Premier League 0.894, the Pakistan Super League 0.836, the Vitality Blast 0.809, the Syed Mushtaq Ali Trophy 0.673, and men's T20 internationals 0.958. The domestic Indian tournament is the largest discount, which matches the intuition that a 50 in the SMAT is easier than a 50 in the IPL. The T20 international factor is close to 1, which is also plausible: international cricket is a similar standard, though the mix of teams varies.

Why the median rather than the mean? Ratios have a long right tail. One player who had a freak IPL season after a modest BBL season can produce a ratio of 3 or 4, and a mean would let that one player move the league factor. The median is the value in the middle of the sorted ratios, so a handful of extremes cannot drag it. This is a general pattern in the project: when the data are few and skewed, prefer a median or a rank-based summary over a mean.

The factor is recomputed at each cutoff date. A valuation for the 2023 auction uses only matches before that auction's date, so a later IPL season cannot influence an earlier factor. The three-year window keeps the estimate current without making it so short that the overlap sample disappears.

> **What the factor is not.** It is not a measure of team strength or league quality in the abstract. It is an exchange rate for fantasy points, estimated from the players who moved between competitions. If the set of overlapping players is unrepresentative, the factor inherits that bias. The project reports the factors and the overlap requirements rather than pretending the estimate is exact.

> **What this bought.** A single points scale across eleven competitions. Without it, the model would either ignore domestic and overseas cricket, leaving most of a mini-auction pool unvalued, or pool everything and let league difficulty masquerade as player quality.

*Where this lives: `src/auction/valuation/history.py` (`strength_factors`), `reports/valuation-baseline.md`.*

### 9. Memory with a half-life

A match played last month says more about a player's current ability than a match played three years ago. The model encodes that with an exponential decay weight:

$$
w(d) = 0.5^{\,d/H},
$$

where $d$ is the number of days between the match and the auction date, and $H$ is the half-life. The project uses $H = 365$ days. At $d = 0$ the weight is 1. At $d = 365$ the weight is 0.5. At $d = 730$ it is 0.25. At $d = 1,095$ it is 0.125.

The same function can be written as $w(d) = e^{-\lambda d}$ with $\lambda = \ln 2 / H$. That form makes the decay rate explicit: about 0.0019 per day, or 0.69 per year in log terms. The half-life form is easier to reason about because "half in a year" is a concrete statement.

| Age of match | Weight |
|---|---:|
| 0 days | 1.000 |
| 6 months | 0.707 |
| 1 year | 0.500 |
| 18 months | 0.354 |
| 2 years | 0.250 |
| 3 years | 0.125 |

The weighted mean of a player's points is

$$
\bar{p} = \frac{\sum_j w(d_j) \, f_{c_j} \, p_j}{\sum_j w(d_j)},
$$

where $p_j$ is the points in match $j$, $f_{c_j}$ is the strength factor of that match's competition, and the sum runs over matches before the cutoff. The denominator is the **weighted match count** $n = \sum_j w(d_j)$. It is not the number of matches. Ten matches from two years ago count as 2.5 matches at full weight.

> **Worked example.** A player has three matches: 60 points 10 days ago, 30 points 200 days ago, and 10 points 800 days ago. The weights are $0.5^{10/365} = 0.981$, $0.5^{200/365} = 0.684$, and $0.5^{800/365} = 0.219$. The weighted mean is
> $$
> \frac{0.981 \cdot 60 + 0.684 \cdot 30 + 0.219 \cdot 10}{0.981 + 0.684 + 0.219}
> = \frac{58.9 + 20.5 + 2.2}{1.884}
> = 43.3.
> $$
> The simple mean of 60, 30, and 10 is 33.3. The recency-weighted mean is higher because the best match is the most recent.

The **effective sample size** is a useful check. For weights $w_j$, it is

$$
n_{\text{eff}} = \frac{(\sum_j w_j)^2}{\sum_j w_j^2}.
$$

For the three weights above, $n_{\text{eff}} = 1.884^2 / (0.981^2 + 0.684^2 + 0.219^2) = 3.55 / 1.478 = 2.40$. Three matches behave like about two and a half recent matches. This matters for the next chapter, because shrinkage uses the weighted count, not the raw count.

Why a one-year half-life? It is a judgment, not a fitted parameter. A shorter half-life reacts faster to a player's current form but is noisier, because it throws away evidence. A longer half-life is more stable but slower to notice decline or a genuine improvement. One year matches the rhythm of a cricket season and the auction cycle. The project used the stated default and did not tune it, because tuning it on three seasons would risk overfitting a small sample.

> **What this bought.** A player's recent form counts more, without an arbitrary "last 12 months only" cutoff that would discard a match by one day. The decay is smooth, so no single match has a cliff edge at the boundary.

*Where this lives: `src/auction/valuation/model.py` (`recency_weight`, `weighted_mean_points`, `weighted_match_count`).*

### 10. Borrowing strength: why a hot two-match spell is not a 50-point player

The hardest small-sample problem in the valuation is the player with almost no history. Suppose a player has two matches at 50 points each. His raw average is 50. Is he a 50-point player? Maybe, but two matches is not enough evidence. A veteran with 50 matches at 50 points is a different case: the same average, much more evidence.

The model handles this with **shrinkage**. It pulls each player's observed rate toward a prior rate, and the pull is stronger when the player has less evidence:

$$
\hat{p} = \frac{n \bar{p} + k \, \mu}{n + k}.
$$

Here $\bar{p}$ is the player's weighted mean points per match from Chapter 9, $n$ is the weighted match count, $\mu$ is the prior mean for comparable players, and $k$ is the shrinkage strength. The project uses $k = 8$.

The formula is a weighted average of the player's own rate and the prior. The weight on the player's data is

$$
\frac{n}{n+k},
$$

and the weight on the prior is $k/(n+k)$. With $k=8$, a player with 2 effective matches gets $2/10 = 20\%$ weight on his own rate and $80\%$ on the prior. A player with 32 effective matches gets $32/40 = 80\%$ on his own rate.

| Effective matches $n$ | Weight on own rate | Estimate if $\bar p = 50$, $\mu = 20$ |
|---:|---:|---:|
| 0 | 0.00 | 20.0 |
| 1 | 0.11 | 23.3 |
| 2 | 0.20 | 26.0 |
| 4 | 0.33 | 30.0 |
| 8 | 0.50 | 35.0 |
| 16 | 0.67 | 40.0 |
| 32 | 0.80 | 44.0 |
| 64 | 0.89 | 46.7 |

The prior mean $\mu$ is not a hand-set number. It is estimated from data: the average season points of comparable **newcomers** in the training seasons. "Newcomer" means a player with no IPL match before that season's cutoff. The comparisons are grouped by role, Indian or overseas, and base-price band. If a group is too thin, the lookup falls back to role and origin, then role, then the overall average. The prior also carries its own 10th and 90th percentiles, so a no-history player gets an interval from the group's spread rather than from the ratio method.

> **Worked example.** An uncapped Indian all-rounder has two effective matches at 50 points per match. The prior group for his role, origin, and base-price band has a mean of 20 points per match. The shrunk estimate is
> $$
> \frac{2 \cdot 50 + 8 \cdot 20}{2 + 8} = \frac{100 + 160}{10} = 26.
> $$
> A player with the same raw average but 32 effective matches gets
> $$
> \frac{32 \cdot 50 + 8 \cdot 20}{32 + 8} = \frac{1600 + 160}{40} = 44.
> $$
> The first player is treated as promising but unproven; the second is treated as close to his observed rate.

This is an example of **empirical Bayes**. In the Bayesian view, the prior is a distribution of plausible rates for similar players, and the data update it. The formula above is the posterior mean when the prior has mean $\mu$ and the data have $n$ observations with the same variance structure; $k$ controls how many observations the prior is worth. The "empirical" part is that $\mu$ and the spread are estimated from the data rather than chosen by hand. The same idea appears in the James–Stein estimator, where a group of noisy means is pulled toward the group mean. The project does not need the full Bayesian machinery; it needs the pull.

Why $k=8$? It is a default chosen before the evaluation, not a parameter tuned to win a fold. Eight effective matches is a reasonable amount of evidence for a T20 player: enough to see a role, not enough to be certain. A larger $k$ would make the model more conservative and pull more players toward the prior; a smaller $k$ would let short spells dominate. The project reports the choice and does not tune it, because with three target seasons a tuned $k$ would be fitted to the same seasons used to judge it.

> **What this cost.** Shrinkage biases genuine breakouts toward the prior. A player who has truly become a 50-point player after two matches will be underrated until he accumulates evidence. That is the price of not overreacting to noise, and it is the right price when the alternative is a model that chases every hot streak.

> **What this bought.** A stable per-match estimate for every player, including those with very little history, with the amount of borrowing controlled by evidence rather than by a hard cutoff.

*Where this lives: `src/auction/valuation/model.py` (`per_match_estimate`, `Prior`), KTD12 in the valuation plan.*

### 11. How many matches will he play?

A player's season contribution is not just his rate. It is his rate multiplied by the number of matches he plays. A brilliant player who sits on the bench contributes nothing. The project predicts the two parts separately:

$$
\text{season points} = \text{points per match} \times \text{expected matches}.
$$

The matches model is a small linear regression. Its inputs are:

- the player's appearance share in the previous IPL season, defined as his appearances divided by his team's matches (0 if he did not appear);
- his recency-weighted T20 match count in the last 365 days;
- whether he is overseas;
- his role, as indicator variables for batter, bowler, all-rounder, and wicketkeeper.

A linear regression fits an equation of the form

$$
\hat{y} = \beta_0 + \beta_1 x_1 + \beta_2 x_2 + \cdots + \beta_m x_m,
$$

where the $x_j$ are the inputs and the $\beta_j$ are fitted weights. The fit chooses the weights that minimise the sum of squared errors on the training seasons:

$$
\sum_i (y_i - \hat{y}_i)^2.
$$

This is **ordinary least squares**. It is the oldest and simplest regression method, and it has a closed-form solution: the weights are determined by the data's covariance structure. The project uses it because the training set is small (about 680 player-seasons across three seasons), the relationship is not expected to be wildly nonlinear, and an interpretable model is easier to check than a black box.

The prediction is clipped to the range 0 to 16 matches. The upper clip reflects the length of an IPL season; the lower clip prevents a negative prediction, which a linear model can produce at the edge of its input range. The clip is a modelling choice, not a data fact.

> **Worked example (illustrative, not the fitted coefficients).** Suppose the fitted equation gives a player 13.2 expected matches. If his shrunk rate is 24 points per match, his expected season points are $13.2 \cdot 24 = 316.8$. A player with the same rate but 6 expected matches gets 144. The matches model is doing real work: the difference between a starter and a bench player is larger than the difference between a good and a great rate for many players.

The model is evaluated on its own, separately from the points rate. The metric is **mean absolute error**: the average of $|\text{predicted} - \text{actual}|$ over the scored players. The report compares it with a naive baseline that uses last season's appearances. In 2023 the model's matches MAE is 3.585 against the baseline's 4.158; in 2024 it is 3.586 against 4.126; in 2025 it is 3.573 against 3.586. The model is better in all three, though the 2025 gap is small. That is why the project reports the components: a failure in the final season-points score can be traced to the rate or to the matches.

> **What this bought.** A way to separate "how good is he" from "will he play". The separation matters for the auction: a talented player in a crowded squad may be cheap because his playing time is uncertain, and a modest player with a secure role may be worth more than his rate suggests.

*Where this lives: `src/auction/valuation/model.py` (`fit_matches_model`, `_features`), `reports/valuation-baseline.md`.*

### 12. From a point estimate to a range

A single number is a fragile thing to put in front of a decision. The project therefore reports three quantiles of season points: the 10th, 50th, and 90th percentiles. The 50th is the median, the central estimate; the 10th and 90th bound an 80% interval.

The quantiles are not produced by assuming a normal distribution. They are produced empirically from the training seasons. For each training season and each player with history, the model computes a prediction and compares it with the realised season points. The ratio

$$
r = \frac{\text{realised points}}{\max(\text{predicted points}, 1)}
$$

is collected across players. The 10th, 50th, and 90th percentiles of those ratios are then applied to a new prediction:

$$
q_{10} = \hat{y} \cdot r_{0.1}, \qquad
q_{50} = \hat{y} \cdot r_{0.5}, \qquad
q_{90} = \hat{y} \cdot r_{0.9}.
$$

The predicted points are floored at 1 so that a benched player with zero realised points produces a ratio of 0 rather than a division error. The quantiles are sorted and the lower one is clipped at 0.

> **Worked example.** A player's predicted season points are 300. The training ratios have 10th, 50th, and 90th percentiles of 0.4, 0.9, and 2.0. The interval is $300 \cdot 0.4 = 120$, $300 \cdot 0.9 = 270$, and $300 \cdot 2.0 = 600$. The model is saying: the middle guess is 270, and across similar players the truth has fallen between 120 and 600 about 80% of the time.

The ratio method assumes that the error scales with the size of the prediction. That is a reasonable first approximation for season points: a 600-point player's absolute error is likely larger than a 100-point player's, but the ratio may be similar. It is not a full probabilistic model. It does not say that the errors are symmetric, and it does not guarantee that a particular player's interval contains the truth. It is a calibrated range in the aggregate, and the project checks it in the aggregate.

The check is **coverage**: the share of scored players whose realised points fall inside the 10th-to-90th interval. If the interval is honest, coverage should be close to 0.8. In the 2023 to 2025 folds the model's coverage is not reported directly in the same table, but the 2026 backtest reports 0.785 for the model and 0.822 for the baseline. Both are near 0.8. That is reassuring but not conclusive: 219 players is a modest sample, and coverage can move by several points with a handful of extreme seasons.

> **What the range is for.** A bid ceiling should not be built on the median alone. If two players have the same median but one has a much wider interval, the wider one is a riskier buy. The interval also lets the project report an FMV range rather than a single number, and it lets the backtest ask whether the market price fell inside the range.

> **What this cost.** The ratio method is crude. It does not use the player's role or experience to widen or narrow the interval, except through the prior for no-history players. A better model might predict the scale as well as the centre. The project chose the simple version because the data are thin and the evaluation is already noisy.

*Where this lives: `src/auction/valuation/model.py` (`_fit_ratios`, `quantiles`), `reports/backtest-2026.md`.*

### 13. When there is no history

Some players have no usable ball-by-ball history. They may be uncapped domestic players who have not appeared in a covered competition, or their identity may not have been linked to a Cricsheet id. The project still has to value them, because a mini-auction pool is full of them. In 2026, only 46.3% of the pool was linked to history.

A player is treated as **no history** if either condition holds:

- he has no Cricsheet id, or
- he has fewer than 3 matches in the last 3 years before the auction date.

For such a player, the model does not invent a rate from a tiny sample. It uses the **prior** for comparable newcomers: the average season points of players with the same role, the same Indian/overseas status, and the same base-price band. The lookup is nested:

1. exact group (role, origin, base-price band);
2. role and origin;
3. role;
4. everyone.

The prior stores the group's mean season points, mean points per match, 10th percentile, 90th percentile, and group size. For a no-history player, the central estimate is the group's mean season points, and the interval is the group's own 10th and 90th percentiles, widened if necessary so that the central estimate lies inside. The match model is not used to scale the prior, because the player has no match evidence to scale.

> **Worked example.** An uncapped Indian all-rounder at a ₹30 L base has no linked history. The exact prior group has 14 comparable newcomers, a mean of 120 season points, a 10th percentile of 20, and a 90th percentile of 300. His central estimate is 120, and his interval is 20 to 300. A matched player with the same role but a strong recent record might have a central estimate of 250 and an interval of 150 to 400. The no-history player's interval is wider and starts lower, which is the honest representation of uncertainty.

The no-history flag is not cosmetic. It travels with the prediction into the FMV calculation, the report, and the backtest. The FMV rate is fitted only on sold players **with** history, because a prior-only player's points are an average, not a measurement, and including them would mix two kinds of evidence. In an earlier version of the code, the baseline did not carry the flag, so prior-only players leaked into its price rate. That was a real bug, caught in review and fixed with a regression test. The lesson is that a flag is part of the data contract, not a display label.

> **What this bought.** Every player in the pool can be valued, including the ones the data cannot see. The value is explicitly labelled as a prior, so a consumer can treat it with the right amount of suspicion.

> **What this cost.** The prior is only as good as the comparison group. A 19-year-old with no covered history but a strong domestic reputation may be undervalued; a player whose identity failed to link may be valued as a generic newcomer even though his history exists. The 2026 record shows both kinds of error.

*Where this lives: `src/auction/valuation/model.py` (`Prior`, `_no_history`), `src/auction/valuation/fmv.py` (`fit_rate`), `docs/solutions/logic-errors/baseline-no-history-flag.md`.*

### 14. Names are not identifiers

The auction feed and Cricsheet use different player identifiers. The feed has its own `player_id`; Cricsheet has a registry id. To attach ball-by-ball history to an auction player, the project has to link the two. This is a data-join problem, and it is harder than it looks.

The first idea was to use a shared key in Cricsheet's people register, such as `key_bcci` or `key_pulse`. The project checked. Of the 332 registered `player_id` values in the 2024 auction, 0 equal `key_bcci`. 63 equal `key_pulse` as strings, but every pair inspected was a different person: the feed's `player_id` and Cricsheet's `key_pulse` are different namespaces that happen to collide on small integers. Using either key would have created false links. The check is recorded in `src/auction/valuation/identity.py`, and the "try the register key first" step was skipped on evidence.

The fallback is name matching, with strict uniqueness rules:

1. **Exact scorecard name.** Normalise the name (strip accents, lowercase, keep letters only) and match it against Cricsheet's scorecard name. The match is accepted only if exactly one active person in the two years before the auction has that name.
2. **Alternate name.** Match against Cricsheet's register of alternate names, again requiring a unique active person. This catches "Cameron Green" against the scorecard name "C Green" when "CJ Green" is also active.
3. **Surname plus first initial.** Match "Ben Stokes" to "BA Stokes" only if the surname-initial pair is unique among active people and unique within the auction pool.
4. **Hand-checked override.** A small file of confirmed links wins over all three. A blank id there means "deliberately unlinked", for a player the loose tier had matched to someone else.
5. **Earlier link.** A player no tier matches keeps the link from the latest earlier auction under the same feed id. A quiet spell, or a namesake becoming active, no longer drops a link the pipeline already had.

Every tier enforces one Cricsheet id per pool player, and each link records which tier made it. If two pool players resolve to the same id, both are left unmatched. If a name is shared by two active people, it stays unmatched. The rule is **precision over recall**: a wrong link assigns one player's history to another, which is worse than admitting the history is missing. An unmatched player gets the no-history prior; a wrongly matched player gets a confident but false valuation.

> **Worked example.** The 2026 pool contains Cameron Green. Cricsheet's scorecard name is "C Green". Another active player, "CJ Green", also exists. A surname-plus-initial match is ambiguous, so the exact scorecard tier fails. The alternate-name register contains "Cameron Green" for the right person, and that alternate name is unique among active people, so the link succeeds. Before the alternate-name tier was added, Green fell through to the no-history prior. The fix raised the 2026 match rate, but it could not change the frozen 2026 backtest, which had already been recorded. It helps the 2027 pool.

The match rates tell the story: 69.9% of the 2023 pool, 72.3% of 2024, 69.4% of 2025, and 58.3% of 2026. Before the earlier-link tier and the December 2026 hand checks they were 69.7%, 67.5%, 62.6% and 46.3%. The hand checks also removed four wrong loose links, among them an uncapped Kuldip Yadav matched to India's Kuldeep Yadav. The 2026 pool is harder because it is dominated by uncapped Indian players and overseas players who have less covered history. The unmatched players are listed in the valuation report, not silently dropped.

> **What this bought.** A link layer that is conservative and auditable. The project knows which players are linked, which are not, and why. The alternative, a fuzzy match that maximizes coverage, would have produced more links and more invisible errors.

> **What this cost.** Many players are valued from a prior even though their history exists somewhere. The match rate is a real limitation, reported alongside every score. The project chose to live with it rather than guess.

*Where this lives: `src/auction/valuation/identity.py`, `data/valuation/people.csv`, `data/valuation/names.csv`, `data/valuation/id_overrides.csv`, `reports/valuation-baseline.md`.*

---

## Part III. What a player is worth

### 15. Price per point

The valuation model produces season points. The auction produces prices in lakh. To compare the two, the project needs an exchange rate: how many lakh is one predicted season point worth?

The first version used a single rate, fitted on sold players with history in the 2023 and 2024 mini auctions:

$$
\text{rate} = \operatorname{median}\left(\frac{\text{price}_i}{\text{predicted points}_i}\right).
$$

The rate is the median of the ratio, not the ratio of the totals. That distinction matters. A ratio of totals would let the most expensive player dominate the numerator and the highest-scoring player dominate the denominator. The median of individual ratios gives every sold player with history one vote, and it is robust to a few marquee prices.

> **Worked example.** Four sold players with history have these price and predicted-point pairs: (500 lakh, 500 points), (100, 200), (1,000, 400), and (200, 100). The ratios are 1.0, 0.5, 2.5, and 2.0. Sorted: 0.5, 1.0, 2.0, 2.5. The median is the average of the two middle values, 1.5 lakh per point. A player predicted at 300 points has an FMV of $300 \cdot 1.5 = 450$ lakh, or ₹4.50 Cr.

The committed rates are:

| Source | Rate (lakh per point) | 2025 diagnostic |
|---|---:|---:|
| Model | 0.684 | 1.140 |
| Baseline | 1.124 | 1.664 |

The interface serves the baseline because the model did not clear its verdict. In the flat-rate version, that means 1.124 lakh per point: a 300-point player is worth about $300 \cdot 1.124 = 337.2$ lakh, or ₹3.37 Cr. The served FMV is now a curve rather than a single rate (Chapter 16), but the flat rate remains the reference and the report still prints it. The 2025 mega auction is reported as a diagnostic only; its rate is higher, which is one reason the project did not pool it with the mini auctions.

The rate is fitted on mini auctions because the mega auction is a different mechanism. A mega auction has far more players, retentions and Right to Match cards, and a different purse dynamic. Mixing the two would estimate an exchange rate for an event that is not the target. The 2026 auction is also a mini auction, but its price was held out until the backtest. After the record exists, the rate can be refit with 2026 included for the 2027 model, but no 2026 result can change an earlier choice.

The FMV interval is the rate multiplied by the point quantiles:

$$
\text{FMV}_{10} = \text{rate} \cdot q_{10}, \qquad
\text{FMV}_{50} = \text{rate} \cdot q_{50}, \qquad
\text{FMV}_{90} = \text{rate} \cdot q_{90}.
$$

If the point interval is 120 to 600 with a median of 270, and the rate is 1.124, the FMV interval is 135 to 674 lakh with a median of 303 lakh.

> **Why a median rate?** Price per point is skewed. A few players are paid for reasons that have little to do with predicted points: a marquee name, a team's desperation, a rival's inflation. A mean rate would be pulled upward by those prices and would overvalue everyone. The median says: for the typical sold player with history, this is the exchange rate. It is not the rate for the most expensive player, and the project does not claim it is.

> **What this bought.** A way to turn points into lakh that is independent of any one player's price, with an interval that inherits the uncertainty in the point estimate. The FMV is not a price prediction; it is a value anchor. The market model predicts the price. The difference between the two is the overpayment or underpayment.

*Where this lives: `src/auction/valuation/fmv.py` (`fit_rate`), `reports/valuation-baseline.md`, `data/valuation/verdict.json`.*

### 16. Stars, liquidity, and a curve that can bend

A flat rate assumes that price rises in proportion to points. If a player is predicted at twice as many points, he is worth twice as much. That is a strong assumption. In real auctions, the very best players often go for more than twice the price of a good player, because the supply of stars is limited and the demand is concentrated. A curve that can bend is more realistic.

The project considers three forms:

1. **Linear.** $\text{FMV} = \text{rate} \cdot \text{points}$. This is the flat rate above.
2. **Power.** $\text{FMV} = e^{a} \cdot \text{points}^{b}$.
3. **Power with liquidity.** $\text{FMV} = e^{a} \cdot \text{points}^{b} \cdot L$, where $L$ is the auction's liquidity.

The power form is linear in the logs:

$$
\ln(\text{FMV}) = a + b \ln(\text{points}).
$$

The exponent $b$ is an elasticity. If $b = 1$, price rises proportionally. If $b > 1$, a 1% increase in points is associated with more than a 1% increase in price: stars carry a premium. If $b < 1$, price rises less than proportionally: the market pays a diminishing rate per point at the top.

The fit is a **median regression** of log price on log points, which minimises the sum of absolute errors:

$$
\min_{a,b} \sum_i \left| \ln(\text{price}_i) - (a + b \ln(\text{points}_i)) \right|.
$$

This is also called least absolute deviations, or an $L_1$ regression. It estimates the median relationship rather than the mean. With a small sample and a skewed price distribution, the median is the safer target: a single ₹25 Cr sale cannot drag the whole curve.

Liquidity is the league's spending power per open squad slot:

$$
L = \frac{\sum_{t=1}^{10} \text{starting purse}_t}{\sum_{t=1}^{10} (25 - \text{retained}_t)}.
$$

It is measured in lakh per open slot. A league with more money chasing fewer slots should produce higher prices, and the liquidity form lets the curve scale with that. The 2026 auction, for example, had a total starting purse of ₹237.55 Cr, or 23,755 lakh, and 77 open slots, so $L = 23755/77 = 308.5$ lakh per slot. The curve fitted on earlier auctions is multiplied by the target auction's liquidity, so a richer auction produces higher FMVs without refitting the shape.

The selection rule was written down before the curve was scored. There are two folds: fit on 2024 and test on 2023, and fit on 2023 and test on 2024. The metric is the median absolute log error,

$$
\text{error} = \operatorname{median}\left|\ln\left(\frac{\text{price}_i}{\text{FMV}_i}\right)\right|.
$$

A value of 0 is perfect. A value of $\ln 2 = 0.693$ means the typical price is off by a factor of 2 either way. The rule: take the liquidity form if it beats linear in both folds; otherwise take the power form if it beats linear in both folds; otherwise keep linear. The 2025 mega auction is a diagnostic, not a verdict fold.

The committed results:

| Test auction | Fitted on | Linear | Power | Power + liquidity |
|---|---|---:|---:|---:|
| 2023 | 2024 | 1.115 | 1.103 | 1.083 |
| 2024 | 2023 | 1.396 | 1.416 | 1.354 |
| 2025 (diagnostic) | 2023, 2024 | 0.844 | 0.877 | 0.813 |

The liquidity form beats linear in both verdict folds, so it is chosen. The served parameters, refitted on 2023, 2024, and 2026, are $a = -4.467908$ and $b = 0.772455$. The exponent is below 1. At the median, price per point **falls** as points rise. The curve does not price stars above the flat rate; it prices them below it in relative terms.

Notice the diagnostic row: on the 2025 mega auction, the chosen liquidity curve also has the lowest error (0.813, against 0.844 for linear). The selection rule deliberately does not use the mega auction, so this does not decide anything. It is still a warning in the other direction: before the December 2026 link fixes, linear led on 2025 (0.803 against 0.828), so the ordering on a different auction type moves with which players are linked.

That result deserves a pause, because the motivation for the curve was that a flat rate undervalues stars. The selection rule, however, was median absolute log error, not star pricing. The fitted median relationship says that, across sold players with history, the typical price rises sublinearly with predicted points. The biggest overpays in the 2026 backtest were still stars, because the market paid a premium that the median curve does not capture. The model solved the average case and left the tail case unsolved. That is a useful distinction: a metric can select a model that fits most rows while missing the rows a decision-maker cares most about.

> **Worked example.** Take a player predicted at 300 points. With the served curve and 2026 liquidity, the FMV is
> $$
> e^{-4.468} \cdot 300^{0.772} \cdot 308.5 \approx 0.01147 \cdot 81.9 \cdot 308.5 \approx 290 \text{ lakh}.
> $$
> At 600 points, the FMV is
> $$
> e^{-4.468} \cdot 600^{0.772} \cdot 308.5 \approx 0.01147 \cdot 140.0 \cdot 308.5 \approx 495 \text{ lakh}.
> $$
> Doubling the points raises the FMV by a factor of about 1.71, not 2. The flat rate would have given 674 lakh for 600 points. The curve says the median market pays less than proportional for the extra points.

> **What this bought.** A fair-value curve that scales with the auction's liquidity and can bend with points, selected by a rule fixed before scoring. The parameters and the fold errors are committed, so the choice can be checked.

> **What this cost.** The verdict-fold errors are 1.083 and 1.354 in log units, which are factors of about $e^{1.083} \approx 3.0$ and $e^{1.354} \approx 3.9$ either way. The diagnostic error is 0.813, a factor of about 2.3. Points explain price loosely. The FMV is a rough anchor, not a precise valuation, and the report says so. A bid ceiling should lean more on the market price quantiles than on the FMV point estimate.

*Where this lives: `src/auction/valuation/fmv.py` (`FmvCurve`, `fit_curve`, `choose_form`, `auction_liquidity`), `data/valuation/verdict.json` (`fmv_curve`, `fmv_curve_folds`), the remediation plan F2.*

### 17. Is the model any good? Rank correlation, folds, and a verdict

A model can look good on the data it was fitted on and fail on the next auction. The project's defence is a strict evaluation protocol: hold out a whole season, fit on the others, score on the held-out season, and compare with a baseline.

The metric is **Spearman rank correlation**. It measures how well the model orders players, not how close each prediction is in points. The formula for no ties is

$$
\rho = 1 - \frac{6 \sum_i d_i^2}{n(n^2 - 1)},
$$

where $d_i$ is the difference between the player's rank in the predictions and his rank in the realised points, and $n$ is the number of players. If the model's order is perfect, every $d_i = 0$ and $\rho = 1$. If the order is reversed, $\rho = -1$. A value of 0 means no rank relationship.

> **Worked example.** Three players have predicted points 10, 20, 30 and realised points 100, 50, 200. The predicted ranks are 1, 2, 3; the realised ranks are 2, 1, 3. The rank differences are $-1, 1, 0$, and the sum of squares is 2. Then
> $$
> \rho = 1 - \frac{6 \cdot 2}{3 \cdot (9 - 1)} = 1 - \frac{12}{24} = 0.5.
> $$
> The model gets the top player right and swaps the other two.

Why rank correlation rather than mean squared error? Season points are skewed and noisy. A single player who has an unexpected 600-point season can dominate a squared-error metric, and the model's ranking of the other 200 players may be fine. The auction decision is also ordinal: a team wants to know who is better than whom, and by how much only within a range. Spearman ignores the scale and the outliers, which is the right trade for a noisy target. It is not perfect: it treats a small difference and a large difference in points as the same rank step. The project reports the components as well, so a rank score is not the only evidence.

The folds are **leave-one-season-out**:

- test on 2023, fit on 2024 and 2025;
- test on 2024, fit on 2023 and 2025;
- test on 2025, fit on 2023 and 2024.

Each season's features are cut at that season's auction date. The scored set is every player in an IPL squad that season, including players who never appeared, who score zero. A player who was in no squad is not scored.

The baseline is a three-tier rule:

1. last IPL season's total points, if the player appeared;
2. otherwise, his strength-adjusted career points per match multiplied by the matches model's expected matches;
3. otherwise, the role prior for a no-history player.

The baseline gets its own quantiles and its own FMV rate. That is important: if the interface serves baseline points with the model's interval or the model's rate, it is mixing two models. The baseline is a full substitute, not a fallback column.

The verdict rule is strict: the model is **usable** only if it beats the baseline's Spearman in **every** held-out season. A tie does not count as beating it. The committed results:

| Season | Players | Model Spearman | Baseline Spearman | Winner |
|---|---:|---:|---:|---|
| 2023 | 228 | 0.511 | 0.456 | Model |
| 2024 | 224 | 0.492 | 0.512 | Baseline |
| 2025 | 230 | 0.665 | 0.622 | Model |

The model wins two of three and loses 2024 by 0.020. Under the rule, the verdict is **not usable**, and the interface serves the baseline. The 2024 loss is small enough to be noise, but the rule was fixed before the evaluation. Changing the rule after seeing the result would make the verdict meaningless.

The component scores show where the model is strong and weak. The per-match Spearman is 0.383 in 2023, 0.196 in 2024, and 0.373 in 2025. The matches MAE is better than the baseline in 2023 and 2024 and slightly worse in 2025. The weak part is the per-match rate, not the playing-time model. That is why a later candidate combined the baseline's per-match rate with the model's expected matches. It was not served unless it beat the baseline in all three seasons, and the rule did not change.

The 2026 backtest adds a final data point: the model's Spearman on the 2026 pool is 0.583 against the baseline's 0.545. The model would have won on 2026. But the headline predictor was fixed from the committed verdict before the run, and the verdict said baseline. The backtest reports the model's number and serves the baseline's number. That is the discipline: the test cannot be used to promote a model that failed its earlier test, even if it looks better on the test.

> **What "not usable" means.** It does not mean the model is worthless or that its predictions are random. It means the model has not cleared the bar the project set for serving it. The model is still reported, and its components are still useful for research. The bar is deliberately conservative because the cost of a wrong bid ceiling is real money.

> **What this bought.** A verdict that is hard to game: a fixed rule, fixed folds, a baseline with its own outputs, and a committed result. The interface can read the verdict instead of re-evaluating on every call, so the served model cannot drift between calls.

*Where this lives: `src/auction/valuation/evaluate.py`, `src/auction/valuation/baseline.py`, `data/valuation/verdict.json`, `reports/valuation-baseline.md`.*

### 18. The baseline is a competitor, not a strawman

A baseline is often treated as a formality: train a fancy model, compare it with a naive rule, and declare victory. The project treats the baseline as a real competitor, and that changes the work.

The valuation baseline has three tiers, in order:

1. **Last season's total points.** If the player appeared in the previous IPL season, use his total. This is a strong predictor: past playing time and past production are both informative.
2. **Strength-adjusted career rate times expected matches.** If he did not appear last season but has history, use his recency-weighted, strength-adjusted points per match multiplied by the matches model's expected matches.
3. **The role prior.** If he has no usable history, use the same prior as the no-history branch of the model.

The baseline's simplicity is the point. It encodes the single strongest signal (last season) and a sensible fallback. If a more complex model cannot beat it, the complexity is not earning its place. In 2024, the model lost by 0.020; that is exactly the kind of gap that a complex model can produce by fitting noise.

The baseline also has to be a **full substitute**. It carries its own 10th and 90th percentiles, computed by the same ratio method applied to its own predictions, and its own FMV rate, fitted on its own predicted points. If the interface served baseline points but used the model's rate, the FMV would mix two different point scales. The earlier bug where the baseline did not carry the no-history flag is the same kind of mistake: a fallback that is not fully specified leaks model assumptions into the served answer.

> **Worked example.** A player appeared in the 2025 IPL season and scored 280 points. The baseline's 2026 prediction is 280. The model might predict 320, based on a strong recent rate and 14 expected matches. If the model's verdict is not usable, the served prediction is 280, with the baseline's own interval and the baseline's FMV rate. The consumer sees one coherent model, not a blend.

> **What this bought.** A clear answer to "what would we do without the model?" and a safeguard against complexity for its own sake. The project can say exactly what it serves and why.

> **What this cost.** The baseline is hard to beat, especially with three seasons of data. That is not a flaw in the baseline; it is evidence about how much signal the extra model adds. The honest response is to keep the baseline and improve the model, not to weaken the baseline.

*Where this lives: `src/auction/valuation/baseline.py`, `src/auction/valuation/predict.py` (`choose`), `reports/valuation-baseline.md`.*

---

## Part IV. The market

### 19. The shape of a price

The market model starts with a transformation, not a model. Instead of predicting the price in lakh, it predicts the **log ratio of price to base price**:

$$
y = \ln\left(\frac{\text{price}}{\text{base price}}\right).
$$

Because a sold price is at or above the base price, $y \ge 0$. A player who sells at exactly his base price has $y = 0$. A player who sells at twice his base has $y = \ln 2 = 0.693$. A player who sells at ten times his base has $y = \ln 10 = 2.303$.

| Price / base | $y$ |
|---:|---:|
| 1.0 | 0.000 |
| 1.5 | 0.405 |
| 2.0 | 0.693 |
| 3.0 | 1.099 |
| 5.0 | 1.609 |
| 10.0 | 2.303 |
| 12.6 | 2.534 |

The log does two things. First, it makes the target scale-free. A move from ₹2 Cr to ₹4 Cr is the same ratio as a move from ₹10 Cr to ₹20 Cr, even though the absolute difference is four times larger. An auction with a bigger purse should not require a completely different model. Second, it turns multiplicative noise into additive noise: if the market's error is "he went for about 1.5 times what we expected", the log error is a constant offset.

But the most important feature of the target is not the log. It is the spike at zero. In the 2023 to 2025 auctions, a large share of sold players went at exactly their base price. In the committed 2026 sales file, 50 of 77 sold players (about 65%) went at base price. That means the distribution of $y$ has a **point mass** at 0: not a smooth bump around 0, but a pile of observations exactly at 0, plus a long right tail for the players who attracted competition.

A point mass is awkward for many models. A straight line through the data will predict a positive ratio for many players who actually sell at base, because the line has to compromise between the zero pile and the positive tail. A model that assumes a smooth bell-shaped error will also struggle: the truth is not a bell around a positive mean; it is a spike plus a tail.

The project learned this the hard way. The first price model was a linear quantile regression on the log ratio. It looked reasonable on its own. It lost to a simple lookup by base price. Chapter 22 explains why, and what was tried next.

> **What this changed.** The target became a ratio, not a price, and the shape of the ratio became a first-class fact. Any model that cannot represent the spike at zero is starting with a handicap.

*Where this lives: `src/auction/market/price.py`, `src/auction/market/features.py`.*

### 20. Quantile regression: predicting a range, not a point

A standard regression predicts a conditional mean: the average price ratio for players with these features. The project wants a range, because a single price prediction is fragile and because a bid ceiling needs to know the upside and downside. It uses **quantile regression**.

For a target $y$ and a prediction $q$, the **pinball loss** at quantile $\tau$ is

$$
\rho_\tau(y - q) =
\begin{cases}
\tau (y - q), & y \ge q,\\
(\tau - 1)(y - q), & y < q.
\end{cases}
$$

At $\tau = 0.5$, this is $0.5|y - q|$: the absolute error. At $\tau = 0.9$, an underprediction costs $0.9$ per unit and an overprediction costs $0.1$ per unit, so the model is pushed to predict high. At $\tau = 0.1$, the reverse: it is pushed to predict low.

Minimising the sum of pinball losses over the training rows gives an estimate of the conditional $\tau$-quantile. This is the key fact: the loss function is designed so that its minimiser is the quantile, not the mean. For $\tau = 0.5$, the minimiser is the median, which is robust to outliers. For $\tau = 0.9$, the minimiser is the value above which 10% of the data fall.

> **Worked example.** Suppose five players in a group have $y$ values 0, 0, 0.2, 0.8, and 2.0. The median is 0.2: three of the five are at or below it. A model that predicts 0.2 for the median pays $0.5 \cdot (0 + 0 + 0 + 0.6 + 1.8) = 1.2$ in absolute error. A model that predicts the mean, $0.6$, pays $0.5 \cdot (0.6 + 0.6 + 0.4 + 0.2 + 1.4) = 1.6$. The median is the better central guess for this skewed group. The 90th percentile is near 2.0; the 10th is near 0.

The linear quantile model assumes

$$
q_\tau(x) = \beta_\tau \cdot x,
$$

where $x$ is a vector of features and $\beta_\tau$ is a vector of coefficients fitted for that quantile. The features are:

- $\ln(\text{base price})$;
- whether the player is overseas;
- whether the auction is a mega auction;
- role indicators (all-rounder, batter, bowler, wicketkeeper);
- capped status, when the year's capped label is reliable.

The fit minimises the sum of pinball losses. There is no closed-form solution like least squares; the problem is a linear program, and the project uses the `highs` solver. One fit is made for each of $\tau = 0.1, 0.5, 0.9$. The three predictions are sorted and the log ratio is clipped at 0, so the predicted price is never below the base price.

The model also applies a small $L_1$ penalty to the coefficients, with strength 0.001. The penalty discourages large coefficients and stabilises the fit when features are correlated (for example, the role indicators sum to one). It is a small regularisation, not a major modelling choice.

The evaluation metric is the average pinball loss over rows and the three quantiles:

$$
\text{pinball} = \frac{1}{3n} \sum_{i=1}^{n} \sum_{\tau \in \{0.1,0.5,0.9\}} \rho_\tau(y_i - q_{\tau,i}).
$$

Lower is better. The project also reports **coverage**: the share of sold players whose actual $y$ falls between the 0.1 and 0.9 predictions. A well-calibrated 80% interval should cover about 80% of the rows.

> **Worked example.** A player has base price 100 lakh. The model predicts log ratios 0.1, 0.4, and 1.0. The price quantiles are $100e^{0.1} = 110.5$, $100e^{0.4} = 149.2$, and $100e^{1.0} = 271.8$ lakh. If the player actually sells for 180 lakh, his $y$ is $\ln(1.8) = 0.588$, which is inside the interval. If he sells for 300 lakh, $y = 1.099$, above the 0.9 quantile, and the model is penalised more heavily at the upper tail.

The linear quantile model's results were:

| Test auction | Trained on | Rows | Pinball (model / baseline) | Coverage 80% (model / baseline) |
|---|---|---:|---:|---:|
| 2023 | 2024, 2025 | 80 | 0.192 / 0.169 | 0.938 / 0.912 |
| 2024 | 2023, 2025 | 72 | 0.267 / 0.272 | 0.778 / 0.764 |
| 2025 (diagnostic) | 2023, 2024 | 182 | 0.197 / 0.192 | 0.973 / 0.945 |

The model wins 2024 narrowly, loses 2023, and loses the 2025 diagnostic. The verdict needs both 2023 and 2024, so it is not usable. The coverage is high, but that is partly because the intervals are wide; a wide interval can cover without being sharp.

> **Why the linear model struggles.** The model is linear in $\ln(\text{base price})$ and the other features. It cannot represent a point mass at zero. For a cheap player, the fitted line may predict a positive log ratio because the tail of expensive players pulls it up, even though most cheap players sell at base. The model is asked to fit a spike and a tail with a straight line. It does the best it can, and the best it can is worse than a lookup.

> **What this bought.** A range, a proper scoring rule (pinball), and a baseline comparison that is resistant to outliers. The quantile framework is the right one for a price band; the linear model inside it was not the right shape.

*Where this lives: `src/auction/market/price.py` (`PriceModel`, `pinball`, `score`), `reports/market-model-baseline.md`.*

### 21. The lookup that beat the model

The price baseline is almost embarrassingly simple. It sorts sold players into four base-price bands:

| Band | Base price |
|---:|---|
| 0 | at most ₹30 L |
| 1 | ₹31 L to ₹75 L |
| 2 | ₹76 L to ₹150 L |
| 3 | above ₹150 L |

Within each band, it computes the empirical 10th, 50th, and 90th percentiles of $y = \ln(\text{price}/\text{base})$. If a band has fewer than 5 sold rows, it uses the overall quantiles instead. To predict, it looks up the player's band and multiplies the base price by $e^{q}$.

Think of the band as a shelf of comparable *asking prices*, not a scout's verdict on the player. The lookup says how past bidding spread around a listed base price. It does not know the player's fitness, role scarcity, or the purse left at the moment his name is called. On the Results page these are the **served baseline bands**, even though the page also shows the linear model's evaluation scores.

> **Worked example.** Suppose the ₹76–150 L band has enough rows, and its empirical quantiles of $y$ are 0.0, 0.2, and 0.9. A player with a base price of 100 lakh gets price quantiles $100e^0 = 100$, $100e^{0.2} = 122.1$, and $100e^{0.9} = 245.9$ lakh. A player in the top band might have quantiles 0.1, 0.5, and 1.2, so a base of 200 lakh gives 221, 330, and 664 lakh.

Why is this hard to beat? Because the base price is not a random number. It is set by the player and the league before the auction, and it already encodes a lot of market information: a player with a ₹2 Cr base is expected to attract more than a player with a ₹30 L base. Within a narrow band, the ratio distribution is relatively stable, and the empirical quantiles capture both the spike at zero and the tail. The baseline is a **nonparametric conditional distribution**: it makes no assumption about the shape of $y$ within a band. With only 70 to 180 sold rows per auction, a nonparametric estimate is a strong competitor.

The baseline's weakness is also clear. The bands are arbitrary. A player at ₹75 L and a player at ₹76 L are treated as different, while two players at ₹70 L and ₹74 L are treated the same. The bands have no team state, no role, and no auction type. A more flexible model should be able to improve on it. In practice, the flexible models did not improve enough.

> **The lesson.** A baseline is not a strawman. A well-chosen nonparametric baseline can beat a parametric model when the data are few and the target is irregular. The correct response is not to abandon the baseline; it is to make the model earn its place.

*Where this lives: `src/auction/market/price.py` (`PriceBaseline`, `band`), `reports/market-model-baseline.md`.*

### 22. The hurdle model that was tried and dropped

The linear quantile model failed because the target has a point mass at zero. An early candidate modelled the point mass explicitly. It is worth keeping in the textbook because the idea is correct and because the project learned something from its failure. The code no longer contains it; the price output is still the baseline.

The candidate is a **hurdle model**, also called a two-part model:

1. First, estimate the probability that a sold player sells at exactly his base price: $p_0 = P(y = 0)$.
2. Then, conditional on selling above base, estimate the distribution of the positive ratios $y > 0$.

The two parts combine into a mixture. The cumulative distribution of $y$ is

$$
F(y) =
\begin{cases}
p_0, & y = 0,\\
p_0 + (1 - p_0) F_{\text{above}}(y), & y > 0.
\end{cases}
$$

The quantile at level $\tau$ follows directly:

$$
q_\tau =
\begin{cases}
0, & \tau \le p_0,\\
F_{\text{above}}^{-1}\left(\frac{\tau - p_0}{1 - p_0}\right), & \tau > p_0.
\end{cases}
$$

The first case says: if the point mass is at least as large as the quantile level, the quantile is zero. For example, if 60% of players sell at base, then the median ($\tau = 0.5$) is zero, and so is the 10th percentile. The 90th percentile is above zero, because 90% is greater than 60%; it is the 75th percentile of the above-base distribution, since $(0.9 - 0.6)/(1 - 0.6) = 0.75$.

> **Worked example.** Suppose $p_0 = 0.6$, and the above-base ratios have 75th percentile $\ln(1.5) = 0.405$. Then:
> - $q_{0.1} = 0$ because $0.1 \le 0.6$;
> - $q_{0.5} = 0$ because $0.5 \le 0.6$;
> - $q_{0.9} = 0.405$ because $0.9 > 0.6$ and $(0.9-0.6)/(1-0.6) = 0.75$.
> A player with base 100 lakh gets price quantiles 100, 100, and 150 lakh. The median is at base, and the upper tail is above it.

The probability $p_0$ is estimated with **logistic regression**. The model is

$$
p_0(x) = \frac{1}{1 + e^{-z}}, \qquad z = \beta_0 + \beta_1 x_1 + \cdots + \beta_m x_m.
$$

The logistic function maps any real number $z$ to a probability between 0 and 1. The coefficients are fitted by maximum likelihood: choose the $\beta$ that makes the observed at-base/above-base labels as likely as possible. Equivalently, minimise the log loss

$$
-\sum_i \left[ y_i \ln p_0(x_i) + (1 - y_i) \ln(1 - p_0(x_i)) \right],
$$

where $y_i = 1$ if player $i$ sold at base and 0 otherwise. The features are base-price band indicators, overseas, mega, and role indicators. The band indicators replace the continuous log base price so that the model does not impose a straight line in base price.

The above-base distribution is estimated empirically: for each band, collect the positive $y$ values and take their quantiles. If a band has fewer than 5 above-base rows, use the overall positive distribution. This is deliberately simple. The hurdle model's contribution is the point mass, not a fancy model of the tail.

The results from the run that led to its removal:

| Test auction | Trained on | Rows | Pinball (hurdle / baseline) | Coverage 80% (hurdle / baseline) |
|---|---|---:|---:|---:|
| 2023 | 2024, 2025 | 80 | 0.172 / 0.169 | 0.875 / 0.912 |
| 2024 | 2023, 2025 | 72 | 0.272 / 0.272 | 0.736 / 0.764 |
| 2025 (diagnostic) | 2023, 2024 | 182 | 0.195 / 0.192 | 0.951 / 0.945 |

Without the 2025 mega auction:

| Test auction | Trained on | Rows | Pinball (hurdle / baseline) |
|---|---|---:|---:|
| 2023 | 2024 | 80 | 0.206 / 0.193 |
| 2024 | 2023 | 72 | 0.264 / 0.278 |

The hurdle model beats the baseline on 2024 without 2025, and loses on 2023. The verdict rule requires it to beat the baseline in both 2023 and 2024, so it is not usable. It came close. The project did not tweak it to pass. The pass condition was written before the scoring, and the model was scored once.

> **Why it still lost.** The point-mass insight is correct, but the model has more moving parts than the lookup: a logistic fit for $p_0$, band indicators, and an empirical tail. Each part adds estimation noise on 70 to 160 rows. The baseline's empirical quantiles already capture the spike implicitly: in a band where most players sell at base, the median empirical quantile is zero. The hurdle model has to learn that fact through a logistic fit, and on a small sample it may not learn it better. A correct idea about the shape of the target is necessary, not sufficient.

> **What this taught.** The right question is not "is this model more sophisticated?" but "does this model estimate the thing the baseline estimates, with less error on the folds that count?" The hurdle model answered the first question yes and the second question no.

*Where this lives: the remediation plan F3 and the git history. The `HurdlePrice` class was removed after the run; the current `src/auction/market/price.py` contains only the linear quantile model and the baseline. The report no longer prints a hurdle section.*

### 23. Will he sell?

The sale model answers a question that sounds simple and has two versions: **given that a player is in the auction pool, what is the probability that he sells?**

The first version asked a narrower question: given that a player is brought to the floor, what is the probability that he sells? That version could not be evaluated. No year has a list of the players actually brought to the floor. The official unsold file lists the whole registered pool minus the sold players, not the subset that came up for bidding. Using the registered pool as a stand-in would answer a different, easier question.

The current version conditions on the **shortlist**: will a shortlisted player be buyable, or will the room never offer him? The pool sizes (every sold player plus the official unsold feed) were close to the published shortlists, but similar totals do not prove the same people are in both lists. So each year's official auction-list PDF is committed, pinned by its SHA-256, and matched to the feed **player by player**. A match needs the name, nationality, reserve price and date of birth to agree; the few exceptions are decided by hand, each with a written reason.

| Auction | List rows | Feed rows | Matched | Not scored |
|---|---:|---:|---:|---|
| 2023 | 405 | 402 | 401 | 4 list players missing from the feed (three share a name with a matched player; the feed keeps one per name), 1 feed player on no list row |
| 2024 | 333 | 332 | 328 | 3 list players missing (withdrawn), 2 feed players on no list row, 2 contested Shashank Singhs |
| 2025 | 577 | 575 | 575 | 2 list players missing (same-name duplicates) |
| 2026 | 369 | 369 | 369 | none |

The target is now

$$
P(\text{sold} \mid \text{shortlisted}),
$$

fitted and scored on matched rows only. Each year's `meta.json` records `shortlist_scope: "reconciled"`, and the dataset checks fail if a year claims the shortlist without its reconciliation file and pinned source. A year without one would fall back to P(sold | feed pool) under its own label. The code keeps the populations apart: a year with a floor list conditions on the floor, a reconciled year on the shortlist, an unreconciled year on the feed pool, and no fit mixes two kinds of year. Every prediction carries a `p_sold_scope` field that says which population its probability is conditional on.

> **The two Shashank Singhs.** The 2024 list has two players with that name, one born in 2003 and one in 1991. By date of birth, the feed's "sold" record belongs to the younger one, but Punjab Kings' purchase was widely reported as the older one. Rather than guess, both rows are excluded from scoring. Leaving out two rows costs almost nothing; attaching a sale to the wrong player would mislabel it.

Either way, this is not "would he sell if brought up?" A player in the pool who would have sold but was never called counts as unsold.

> **A bag-of-tickets analogy.** Imagine 100 names in a published draw, 20 of which are called, and 10 of those sell. The chance of selling *after being called* is 10/20 = 50%; the chance of selling *from the shortlist* is 10/100 = 10%. If the data bag quietly includes 20 people who were never in the draw, the measured shortlist rate becomes 10/120 = 8.3%. A model can beat a baseline on that mislabeled bag and still answer the wrong question. The pre-M5 gate asks for a player-by-player reconciliation, not just matching list sizes.

The model is a logistic regression on the pool rows. The features are the same market-visible facts used elsewhere: log base price, overseas, mega, role, and capped status when reliable. The fit is by maximum likelihood.

The evaluation uses two metrics:

- **Log loss.** For a predicted probability $p$ and outcome $y \in \{0,1\}$,
  $$
  \text{log loss} = -\left[ y \ln p + (1-y) \ln(1-p) \right].
  $$
  A confident wrong prediction is punished heavily. A prediction of 0.5 costs $\ln 2 = 0.693$; a prediction of 0.9 for a player who sells costs $-\ln 0.9 = 0.105$; a prediction of 0.9 for a player who does not sell costs $-\ln 0.1 = 2.303$.
- **Brier score.** $(p - y)^2$. A prediction of 0.5 costs 0.25; a perfect prediction costs 0. It is gentler than log loss and easier to interpret as a squared error.

The baseline is the sale rate within each base-price band. If 70% of players in a band sold, the baseline predicts 0.70 for every player in that band. This is a strong baseline: base price is correlated with sale probability.

The results:

| Test auction | Trained on | Rows | Log loss (model / baseline) | Brier (model / baseline) |
|---|---|---:|---:|---:|
| 2023 | 2024, 2025 | 401 | 0.468 / 0.487 | 0.147 / 0.155 |
| 2024 | 2023, 2025 | 328 | 0.475 / 0.490 | 0.150 / 0.156 |
| 2025 (diagnostic) | 2023, 2024 | 575 | 0.558 / 0.604 | 0.186 / 0.204 |

Without the 2025 mega auction:

| Test auction | Trained on | Rows | Log loss (model / baseline) | Brier (model / baseline) |
|---|---|---:|---:|---:|
| 2023 | 2024 | 401 | 0.464 / 0.476 | 0.146 / 0.151 |
| 2024 | 2023 | 328 | 0.479 / 0.488 | 0.152 / 0.156 |

The model beats the baseline on log loss in both verdict folds, so it is **usable** and served. The gain is modest but consistent: about 0.01 to 0.02 in log loss, and a similar small improvement in Brier. The larger effect is on the 2025 diagnostic, which is not part of the verdict.

> **What this bought.** A P(sold | shortlisted) output with a verdict on validated historical rows. It can help a team plan whether to wait for a player rather than only how much he might cost if he sells. For 2027 the official shortlist is the input, so the conditioning event is one a bidder can look up before the auction.

> **What this cost.** A few rows are left out: 5 in 2023, 7 in 2024 and 2 in 2025, counting list and feed rows. The scores moved by at most 0.004 in log loss after reconciliation, and the verdict did not change. The question is also coarser than the floor version: a shortlisted player who never comes up is treated as unsold, which is planning-relevant but not a statement about his market.

> **The earlier "not evaluable" verdict is still in the 2026 record.** The record was frozen before this model existed. It says P(sold) was not evaluable, and that remains true of the frozen pipeline. The current market model is a post-record improvement judged on the 2023 to 2025 folds; it cannot change the record.

*Where this lives: `src/auction/market/sold.py`, `src/auction/market/features.py` (`p_sold_scope`, `p_sold_rows`), `reports/market-model-baseline.md`.*

### 24. Which team buys?

When a player sells, one of the eligible teams wins him. The buyer model is a **conditional logit**, a standard discrete-choice model. It asks: among the teams that could legally buy this player at his base price, which one is most likely?

Eligibility uses the pre-auction snapshot, never the final price:

$$
\text{eligible}(t, i) \iff
\text{purse}_t \ge \text{base}_i
\;\land\; \text{open slots}_t \ge 1
\;\land\; (\text{not overseas}_i \;\lor\; \text{open overseas slots}_t \ge 1).
$$

A team with no purse, no open slot, or no overseas slot when the player is overseas is removed from the choice set. The model does not pretend that an ineligible team had a chance.

For each eligible team $t$, the model assigns a utility

$$
U_{it} = \theta \cdot x_{it} + \varepsilon_{it},
$$

where $x_{it}$ is a vector of team-and-player features, $\theta$ is a vector of coefficients, and $\varepsilon_{it}$ is a random shock. If the shocks are independent and follow a Gumbel distribution, the probability that team $t$ wins is the softmax:

$$
P(t \mid i) = \frac{e^{\theta \cdot x_{it}}}{\sum_{s \in \text{eligible}} e^{\theta \cdot x_{is}}}.
$$

The softmax turns scores into probabilities that sum to 1 over the eligible teams. A team with a higher score gets a higher probability, but not a certainty. The Gumbel assumption is what makes the formula tractable; it is the same assumption that underlies the multinomial logit model in economics. A plain reading: each team's unobserved appeal — the relationships, the scouting conviction, the owner's hunch — is a random shove added to its measured score. The Gumbel shape is a convenient way to model those shoves, and it produces the softmax.

The features are:

1. **Relative purse:** $\text{purse}_t / \overline{\text{purse}}$, where the mean is over all ten teams. A team with more money than average has a higher score.
2. **Open squad slots:** $\text{open slots}_t / 25$. A team with more room has a higher score.
3. **Overseas slot interaction:** $(\text{open overseas slots}_t / 8) \cdot \mathbf{1}[\text{overseas}_i]$. The slot only matters for an overseas player.
4. **Base-price interaction:** $\ln(\text{base}_i) \cdot (\text{purse}_t / \overline{\text{purse}})$. A high base price matters more for a rich team.

The coefficients are fitted by maximising the likelihood of the observed buyer:

$$
\max_\theta \sum_{\text{sold } i} \ln P(\text{actual buyer}_i \mid i) - \frac{\lambda}{2} \|\theta\|^2.
$$

The second term is an $L_2$ penalty with strength $\lambda = 1.0$. It keeps the coefficients from growing without bound when features are correlated, and it makes the fit more stable on a few hundred rows. The optimisation uses L-BFGS-B, a quasi-Newton method. The gradient of the log likelihood for one choice set is

$$
\theta - x_{\text{actual}} + \sum_s P(s) x_s,
$$

which has a natural reading: the first term pulls the coefficients toward zero (the penalty), the second pushes the actual buyer's features up, and the third pushes the average eligible team's features down. At the optimum, the model's predicted feature average matches the observed average, up to the pull of the penalty.

> **Worked example.** Two teams are eligible. Team A has twice the average purse and five open slots. Team B has the average purse and two open slots. Ignore the other features for a moment. Suppose the fitted coefficients give scores 0.8 for A and 0.2 for B. The probabilities are
> $$
> P(A) = \frac{e^{0.8}}{e^{0.8} + e^{0.2}} = \frac{2.2255}{2.2255 + 1.2214} = 0.646,
> \qquad P(B) = 0.354.
> $$
> Team A is more likely, but not overwhelmingly so. The model is expressing a tilt, not a prediction of certainty.

The baseline is uniform over eligible teams. If all ten teams are eligible, the baseline gives each 0.1 and has log loss $\ln 10 = 2.303$. If only five are eligible, the baseline gives each 0.2 and log loss $\ln 5 = 1.609$. The baseline is not a fixed 2.303; it depends on the choice set. The report's "2.303" reference is the ten-team case.

The results:

| Test auction | Trained on | Rows | Log loss (model / baseline) | Top-3 hit (model / baseline) |
|---|---|---:|---:|---:|
| 2023 | 2024, 2025 | 80 | 2.285 / 2.303 | 0.362 / 0.237 |
| 2024 | 2023, 2025 | 72 | 2.285 / 2.303 | 0.375 / 0.319 |
| 2025 (diagnostic) | 2023, 2024 | 182 | 2.294 / 2.303 | 0.335 / 0.324 |

Without 2025, the model's log loss is 2.288 in 2023 and 2.287 in 2024, against the same 2.303 baseline. It beats the baseline in both verdict folds, so the buyer model is **usable**. The gain is small in log loss but visible in top-3 hit rate: the model puts the actual buyer in its top three 36% of the time in 2023 against 24% for the baseline.

> **Why the gain is small.** The auction room is noisy. A team's purse and slots explain some of the choice, but not the scouting, the relationships, the timing, or the owner's mood. A log loss of 2.285 against 2.303 is a narrow improvement. The model is useful for ranking, not for confident single-team predictions.

> **What it is not.** The buyer model does not predict whether a team will bid, and it does not use the final price. It conditions on the player selling and asks who wins. That makes it safe to use before the auction: the inputs are the pre-auction snapshot.

*Where this lives: `src/auction/market/buyer.py`, `reports/market-model-baseline.md`.*

### 25. Testing on an auction, not a row

The evaluation protocol is the part of the project most likely to be copied into another domain, because it is about honesty rather than cricket.

The first rule is **group by auction**. A random split of rows into train and test would put some sales from the 2023 auction in training and other sales from the same auction in test. The rows are not independent: they share the same teams, purses, player pool, and market conditions. A model could memorize auction-specific patterns and look good on the test rows without generalizing to a new auction. The project holds out one whole auction at a time: train on 2024 and 2025, test on 2023; train on 2023 and 2025, test on 2024; and so on.

The second rule is **respect time**. For a valuation fold, the features for a season are cut at that season's auction date. For the market, the inputs are the pre-auction snapshot. A model must not see a price, a final purse, or a match result that was not known when the prediction would have been made. The 2026 hold-out is the extreme version of this rule: the whole auction is locked away until the one-shot backtest.

The third rule is **compare on the same rows**. The model and the baseline are scored on identical test rows, with the same metric. A model that is evaluated on a different subset can look better or worse for reasons that have nothing to do with the model. The report pairs the numbers side by side.

The fourth rule is **decide before you look**. The verdict rule is written down before the folds are scored. For price, the model must beat the baseline on pinball in both the 2023 and 2024 folds. For the buyer, it must beat the baseline on log loss in both. For valuation, it must beat the baseline on Spearman in all three seasons. A tie does not count. The 2025 mega auction is a diagnostic, not a verdict fold, because it is a different mechanism. The rules are simple enough to state in one line and rigid enough that a result cannot be rationalized after the fact.

The fifth rule is **report the row count**. One auction has 70 to 180 sold players. A difference of 0.02 in pinball can come from a handful of players. The report says the row count next to every score, and the "reading the numbers" section warns that small gaps are noise. The project does not compute confidence intervals for every metric, which is a limitation; a bootstrap would be a natural next step.

> **Why the all-folds rule?** A model that wins on average but loses in one fold may be unstable. With only two or three folds, an average can hide a failure. Requiring a win in every fold is conservative: it reduces the chance of serving a model that happened to fit one auction. The cost is low power: a small loss, like the valuation model's 0.020 in 2024, blocks the model even if it is probably noise. The project accepts that cost because the alternative, moving the bar after seeing the result, would make the verdict unfalsifiable.

> **What this bought.** A protocol that is hard to game and easy to audit. Every number in the reports can be traced to a fold, a row count, and a fixed rule.

*Where this lives: `src/auction/market/evaluate.py`, `src/auction/valuation/evaluate.py`, `reports/market-model-baseline.md`, `reports/valuation-baseline.md`.*

### 26. The sealed envelope: the 2026 hold-out

The 2026 auction was the project's one clean test. It was locked before the models were built, and it was scored once. The code enforces the lock, not just the convention.

There are two phases.

**Before the record exists.** The 2026 auction cannot be used to fit, tune, or score any model. The guard is a `HoldoutError` raised by the market and valuation code whenever 2026 appears in a training or test set. The valuation code also refuses 2026 prices when fitting the FMV rate. Valuing the 2026 pool itself is allowed, because the backtest needs it and it reads only pre-auction history.

**After the record exists.** 2026 may be used for fitting a later model, because its outcome is now known and recorded. It may never be used as an evaluation fold. The record is the only thing that moves the guard: a stray or partial file does not count. The record must parse and name the commit it was frozen at.

The backtest itself is a one-shot procedure:

1. The repository must be at a tagged commit, `m4-freeze`, with a clean working tree. The run refuses if `HEAD` is not the tag's commit or if there are uncommitted changes.
2. The 30 input files are hashed. The record stores the hashes, so the exact inputs are identified.
3. A `ScoringPermission` token is issued. Only the issuer can create one, and it refuses once a record exists.
4. The pipeline is fitted on the training auctions and scored on 2026.
5. The report and the record are written atomically. The record is written once; the report is rendered from the record, so its numbers are the record's numbers.

The frozen commit is `f2497c42d54357abdf21c60e5c436906865284fa`, tagged `m4-freeze`. The run time is `2026-12-07T06:21:47Z`. The record holds the headline choices, the metrics, and the input hashes.

Why so much ceremony? Because a test that can be re-run after a fix is not a test. If the project looks at the 2026 result and then changes the model, the 2026 result becomes a validation score for the changed model, and there is no clean test left. The next auction is the only new data. The sealed envelope is a way of spending the one test the project has.

> **The analogy.** A sealed exam paper is a test only while it is sealed. Once you open it, study the questions, and revise, it is a past paper. You can learn from it, but you cannot claim the revised answers were your original exam performance. The 2026 record is the sealed paper, opened once.

> **The human caveat.** The test is clean of model fitting, not of human eyes. People read the 2026 auction data while building the replay. They knew which players sold and for how much. That knowledge could influence a modelling choice in subtle ways. The project says so in the report rather than claiming a purity it does not have. A truly blind test would require the modellers not to see the auction at all, which is impossible when the same people are building the replay.

> **What this cost.** A bug found after the record cannot be fixed in the record. The 2026 report stays as it came out. Fixes go into the next model and are judged on the 2023 to 2025 folds. That is the price of a one-shot test, and the project pays it.

*Where this lives: `src/auction/backtest/run.py`, `src/auction/backtest/record.py`, `src/auction/market/evaluate.py`, `src/auction/valuation/holdout.py`, `data/backtest/2026.json`.*

---

## Part V. The test and the lessons

### 27. The 2026 scoreboard

The 2026 backtest scored the frozen pipeline once. The headline table is the first thing to read, because it says which predictor was designated for each question before the run:

| Question | Headline predictor |
|---|---|
| Price quantiles | Model |
| Buyer probabilities | Model |
| Season points | Baseline |
| FMV | Baseline |

The price headline says "model" because the pre-registered comparison was the model against its baseline. At the time of the run, the serving code had not yet followed the market report's verdict that the price model was not usable. The serving code was later corrected; the record was not edited. Chapter 33 treats this as a lesson about serving, not as a reason to distrust the record.

The record predates two later fixes: the feed-pool P(sold) model and the FMV curve. The record's P(sold) section therefore says "not evaluable", which is what the frozen pipeline could support. In the current repository, P(sold) is usable and the FMV curve is served. Neither fact changes the record; both are judged on the 2023 to 2025 folds.

The detailed results:

**Price quantiles.** 77 sold rows.

| Metric | Model | Baseline |
|---|---:|---:|
| Pinball loss | 0.242 | 0.213 |
| Coverage 80% | 0.935 | 0.922 |
| Share below the 10th percentile | 0.000 | 0.000 |
| Share above the 90th percentile | 0.065 | 0.078 |

The model lost on pinball by 0.029. It covered slightly more rows, but with wider intervals; coverage alone is not a win. The share below the 10th percentile is zero for both, which suggests the lower tail is not being tested much: no sold player fell below the model's 10th percentile. The share above the 90th is 6.5% for the model and 7.8% for the baseline, both close to the 10% a 90th percentile implies.

**Buyer probabilities.** 77 sold rows.

| Metric | Model | Baseline |
|---|---:|---:|
| Log loss | 2.237 | 2.303 |
| Top-3 hit rate | 0.455 | 0.286 |

The model won on both. The log loss gain is 0.066; the top-3 gain is 16.9 percentage points. The buyer model is one of the two market models that cleared their verdicts and are served; the other is the feed-pool P(sold) model, which postdates the record.

**Season points.** 219 players.

| Metric | Model | Baseline |
|---|---:|---:|
| Spearman | 0.583 | 0.545 |
| Coverage 80% | 0.785 | 0.822 |

The model's rank correlation is higher on 2026, but the headline was the baseline, fixed from the earlier verdict. The baseline's coverage is closer to 0.8. The model's interval is slightly too narrow on this sample.

**FMV delta.** 40 sold players with history and 37 with no history.

| Group | Rows | Median delta (lakh) | Median absolute delta (lakh) | Prices inside FMV interval |
|---|---:|---:|---:|---:|
| With history | 40 | +23.224 | 92.214 | 0.825 |
| No history | 37 | −49.039 | 49.039 | 0.838 |

A positive delta means the market paid more than the FMV; a negative delta means it paid less. The with-history group's median is slightly positive, and the median absolute gap is about ₹0.92 Cr. The no-history group's median is negative, which sounds like the market underpaid, but the prior is coarse: it gives many low-base players the same group average, so a ₹30 L player with a prior FMV of ₹1.33 Cr shows a large negative delta even though the market may be right. The median is not a clean measure of bias when the prior is a step function.

The most overpaid players with history were Matheesha Pathirana (price ₹18.00 Cr, FMV ₹3.71 Cr, delta +₹14.29 Cr), Liam Livingstone (₹13.00 Cr, FMV ₹2.44 Cr, +₹10.56 Cr), and Mustafizur Rahman (₹9.20 Cr, FMV ₹1.03 Cr, +₹8.17 Cr). The most underpaid were Jordan Cox (₹0.75 Cr, FMV ₹2.19 Cr, −₹1.44 Cr), Vignesh Puthur (₹0.30 Cr, FMV ₹1.70 Cr, −₹1.40 Cr), and Quinton de Kock (₹1.00 Cr, FMV ₹2.27 Cr, −₹1.27 Cr).

Among the no-history group, Cameron Green's price was ₹25.20 Cr against an FMV of ₹4.72 Cr, a delta of +₹20.48 Cr. Prashant Veer was ₹14.20 Cr against ₹0.19 Cr, and Kartik Sharma ₹14.20 Cr against ₹1.33 Cr. On the other side, Finn Allen was ₹2.00 Cr against ₹4.72 Cr. These are the rows where the prior is doing the most work, and where a missing identity link or an unusual auction can produce a very large delta.

> **How to read the deltas.** The FMV curve's median error is about a factor of 2.9 either way. A delta of ₹1 Cr is within that noise for many players. A delta of ₹14 Cr is not just noise; it is a signal that either the model is missing something (role, injury, scarcity, team-specific demand) or the market is paying for something the model does not measure. The delta is a flag for investigation, not a verdict on the player.

*Where this lives: `reports/backtest-2026.md`, `data/backtest/2026.json`.*

### 28. Why the price model lost

The price model's loss has one main cause: the point mass at the base price.

In the 2026 sales file, 50 of 77 sold players went at exactly their base price. That spike is a plausible contributor to the linear model's loss, though these scores alone do not isolate a single cause. A linear quantile model draws a straight line through the log ratio. For a cheap player, the line can predict a positive ratio even when many peers sell at base. Pinball loss punishes that gap when the truth is zero.

The baseline does not have this problem. Its empirical quantiles within a band can put the median at zero. If more than half the players in a band sell at base, the median of that band is exactly zero, and the baseline predicts base price. The point mass is represented directly, without a parametric shape.

A hurdle model was built to fix this. It estimates the probability of selling at base, then the distribution above base. It places the median at zero when $p_0 > 0.5$. It came close but did not pass: it lost the 2023 fold by 0.003 with 2025 included, and by 0.013 without 2025, while winning 2024 without 2025. The rule required a win in both folds. The class was later removed from the code, and the price output remains the baseline.

There are two lessons here, and they point in different directions.

The first is that **the shape of the target matters**. A model that cannot represent a spike at zero is at a disadvantage. The hurdle model was the right response to the shape.

The second is that **a correct response is not automatically a winning model**. The hurdle added a logistic fit and a separate tail estimate. On 70 to 160 rows, the extra estimation noise can cancel the gain from the shape. The baseline's nonparametric quantiles already capture the spike, and they have no parameters to estimate beyond the quantiles themselves. The hurdle model had to learn the spike from the features, and it did not learn it better enough.

The project's response was not to keep tuning the hurdle until it passed. The pass condition was fixed, the model was scored once, and it stayed out. The price output now uses the baseline, and the code switches to a model only if a candidate beats the baseline on pinball in both verdict folds.

> **What this changed in the product.** The interface does not show a model price band for a player unless the model has cleared the verdict. The 2026 record still compares the model and the baseline, because that was the pre-registered test. The served answer is the baseline's.

*Where this lives: `src/auction/market/price.py`, `src/auction/market/predict.py` (`chosen_price`), `reports/market-model-baseline.md`.*

### 29. Why the buyer model won a little

The buyer model was the first market model to clear its verdict, and its win is small. (The feed-pool P(sold) model later cleared its verdict too; it postdates the 2026 record.) The log loss is 2.237 against 2.303 on 2026, and 2.285 against 2.303 in the 2023 and 2024 folds. The top-3 hit rate is the more visible gain: 45.5% against 28.6% on 2026, 36.2% against 23.7% in 2023, 37.5% against 31.9% in 2024.

The features explain why. A team with more purse and more open slots is more likely to win a player, and a team with an overseas slot is more likely to win an overseas player. Those are real constraints, not noise. The conditional logit uses them in a way that respects the choice set: a team that cannot afford the base price is not a candidate, so the probabilities are spread over the teams that could actually bid.

The gain is small because the room is noisy. Two teams with similar purses and slots may have very different scouting opinions, and the model cannot see that. The buyer is often one of several plausible teams. The model's value is in ranking: it puts the actual buyer in the top three more often than a uniform guess. A team can use that to anticipate competition, not to predict the winner with confidence.

The buyer model also has a clean leakage story. It uses the pre-auction snapshot and the player's base price, never the final price. Eligibility is determined before the auction. That makes it usable for the 2027 pool: the inputs are known in advance.

> **What this bought.** A usable, if modest, answer to "who is likely to compete for this player?" It is the first model in the project to clear its verdict, and it shows that a simple discrete-choice model can extract signal from team state even when the sample is small.

*Where this lives: `src/auction/market/buyer.py`, `reports/market-model-baseline.md`.*

### 30. Why the valuation stayed on the baseline

The valuation model won two of its three folds and lost the third by 0.020. Under the rule, that is not usable. The 2026 backtest then showed the model with a higher Spearman than the baseline (0.583 against 0.545). If the project had chosen the model after seeing 2026, it would have looked justified. It did not, because the headline was fixed before the run.

The fold results:

| Season | Model | Baseline | Hybrid | Gap (model − baseline) |
|---|---:|---:|---:|---:|
| 2023 | 0.511 | 0.456 | 0.475 | +0.055 |
| 2024 | 0.492 | 0.512 | 0.495 | −0.020 |
| 2025 | 0.665 | 0.622 | 0.604 | +0.043 |

The 2024 loss is small. It could be noise. But the rule was "beat the baseline in every season", and a tie or a loss does not count. The project could have changed the rule to "beat on average" after seeing the result, but then the verdict would be a post-hoc choice. The whole point of the rule is to prevent that.

The component scores explain the weakness. The matches model beats the baseline's matches MAE in 2023 and 2024 (3.578 vs 4.158, 3.597 vs 4.107) and is slightly worse in 2025 (3.589 vs 3.539). The per-match Spearman is 0.383, 0.196, and 0.373. The per-match rate is the weak part. A hybrid candidate combined the baseline's per-match rate with the model's expected matches. It scores 0.475 in 2023 (above the baseline), 0.495 in 2024 (below), and 0.604 in 2025 (below), so it also fails the all-seasons rule. The rule did not change, and the served source remains the baseline.

The no-history share is 9.2% in 2023, 5.4% in 2024, and 13.0% in 2025. Those players are valued from a prior, which limits how well the model can rank them. The match rate is another limit: 69.9%, 72.3%, 69.4%, and 58.3% across the four pools. A model cannot rank a player whose history it cannot see.

> **What would change the verdict.** A better per-match model, more linked history, or more seasons. Not a looser rule. The project is explicit about the difference between "the model is not good enough yet" and "the bar is too high".

*Where this lives: `src/auction/valuation/evaluate.py`, `data/valuation/verdict.json`, `reports/valuation-baseline.md`.*

### 31. Overpaid and underpaid

The FMV delta is the difference between the price paid and the model's fair value:

$$
\Delta_i = \text{price}_i - \text{FMV}_i.
$$

A positive delta means the buying team paid more than the model's value; a negative delta means it paid less. The delta is not a claim that the team was wrong. It is a flag: either the model is missing something, or the market is pricing something the model does not measure.

The 2026 results, in lakh:

| Group | Median delta | Median absolute delta | Share inside FMV interval |
|---|---:|---:|---:|
| With history | +23.2 | 92.2 | 0.825 |
| No history | −49.0 | 49.0 | 0.838 |

The with-history group is close to zero at the median, which is a good sign for the rate: the market and the model agree on the typical player. The median absolute delta is about ₹0.92 Cr, which is large relative to many prices but small relative to the stars. The interval covers 82.5% of prices, close to the nominal 80%.

The no-history group is harder to read. The median delta is negative, which would suggest the market underpaid, but the prior gives many low-base players the same average. A ₹30 L player with a prior FMV of ₹1.33 Cr has a delta of −₹1.03 Cr even if the market is right that he is a fringe player. The prior is a coarse substitute for history, and the delta inherits that coarseness.

The extreme cases are the informative ones. Pathirana's ₹18.00 Cr price against a ₹3.71 Cr FMV is a ₹14.29 Cr gap. The model may be undervaluing a rare skill (death bowling) or ignoring a team-specific need; the market may be overpaying on reputation or scarcity. The data cannot settle it. Cameron Green's ₹25.20 Cr price against a ₹4.72 Cr FMV is the largest no-history gap, and it is exactly the kind of case where a missing identity link matters: the frozen record treated him as a no-history player, and the later identity fix could not change the record.

> **What this is for.** The delta is a diagnostic, not a decision rule. It tells a team where its valuation and the market disagree, so it can ask why. A team should not refuse to bid on a player just because the delta is positive; it should understand what the market sees that the model does not.

*Where this lives: `src/auction/backtest/score.py` (`fmv_delta`), `reports/backtest-2026.md`.*

### 32. The bid ceiling

The fourth question, "what is the highest bid a team should make?", is answered by an **integer linear program**, solved once per team. For a team with purse $B$, open slots $s$, open overseas slots $o$, and a value $v_i$ (median predicted season points) and expected cost $c_i$ for each available player, choose binary $x_i \in \{0,1\}$ and a non-negative integer $f$ to

$$
\max \sum_i v_i x_i
$$

subject to

$$
\sum_i c_i x_i + b_{\min} f \le B, \qquad
n_{\text{need}} \le \sum_i x_i + f \le s, \qquad
\sum_{i \text{ overseas}} x_i \le o.
$$

$f$ is **filler**: players bought at the lowest base price $b_{\min}$ with no points. It puts the minimum-remaining-budget rule inside the program, so a plan exists whenever the team can legally complete its squad. The expected cost is $c_i = P(\text{sold})\,m_i + (1 - P(\text{sold}))\,\text{base}_i$, where $m_i$ is the larger of the band median and the FMV median: a player who goes unsold can be had at base.

The bid ceiling for a player is not his value. It is the highest price at which the best squad *with* him, after paying that price, is still worth at least the best squad *without* him: the **opportunity cost** of his slot and his money. If $V_{\text{without}}$ is the plan's value with him excluded and $V_{\text{with}}(p)$ is his value plus the best plan for the rest after paying $p$, the plan price is the largest $p$ on the bid ladder with $V_{\text{with}}(p) \ge V_{\text{without}}$. $V_{\text{with}}$ only falls as $p$ rises, so a binary search over the ladder finds it.

Two more limits cap it. Unspent purse buys nothing after the auction, so a team with money to spare would otherwise justify paying its whole purse; the **market cap** keeps the ceiling within what the market has paid: the larger of the price band's 90th percentile (the top of what players at his base price have sold for) and the FMV median (the fair value of his predicted points). The band is a distribution of real sale prices; the FMV interval is not, and its 90th percentile runs about three times its median, because the season-points range starts at zero. An earlier version used it and gave an uncapped ₹30 L batter an ₹11.40 Cr ceiling, so only the FMV median counts. The **legal limit** is the highest bid the rules engine allows. The ceiling is the lowest of the three, and the sheet says which one set it.

Players with no usable history have only a role-prior value, so they are left out of every plan and get a **band-only** ceiling: the band's 90th percentile, or the legal limit if lower. It says how far the market has gone for players at that base price, not what he is worth.

The first 2027 run exposed a property of the method. Every team values players the same way, so the ten best plans overlap: across the league there are only 10 distinct first-choice players. Only one team can buy each, so most teams will lose most of their first choices. The sheet therefore gives each team three **tiers**: tier 1 is its best plan, tier 2 the best plan once every tier 1 target has gone elsewhere, and tier 3 once every tier 1 and tier 2 target has. And `python -m auction replan` re-solves a team from its live purse and slots during the auction.

The specification also describes a simulation layer: sample rival behaviour and lot order many times and adjust each ceiling. It was not built. The ceilings do not use the buyer probabilities at all, the backups it would have given come from the tiers instead, and no test exists that could show a simulated ceiling to be better than the deterministic one. The **winner's curse** still applies: the team that wins a lot is often the one that overrated the player, which is another reason to read a ceiling as a walk-away price, not a target.

> **How far to trust it.** The ceilings have no independent test. A retrospective replay of 2026 kept every squad legal and beat a "pay up to the band median" strategy for 5 of 10 teams, with a league total above both that strategy and the teams' real buys. 2026 had been seen, so this is not a test, and it was not used to choose the cap. The [readiness note](../reports/readiness-2027.md) shows that the price band covers sale prices better than the FMV interval, which is why the cap takes the top of the band but only the median of the FMV. Use the sheet as a guide to where a team should stop, with its own judgement on squad fit on top.

*Where this lives: `src/auction/ceiling/` (`ilp.py`, `sheet.py`, `replay.py`), `reports/ceilings-2027.md`, `reports/readiness-2027.md`.*

### 33. Lessons

These are the lessons the project actually paid for. Each one is tied to a result, not to a general belief.

**1. Reality is the best test oracle.**
The published bid ladder said +25 L above ₹5 Cr. Nine real prices were impossible under it. The replay found the error because it asked whether the recorded prices could be generated by the stated steps. A rule is a hypothesis; a real auction is a test.

**2. Store money as integers, in one unit.**
The replay has to reproduce every final purse to the lakh. Integer lakh makes the equality check exact and removes a class of conversion bugs. This is not a machine-learning lesson, but it is the foundation the models sit on.

**3. Separate the rules from the prediction.**
The rules engine is deterministic and testable. The valuation and market models are probabilistic and evaluated. Mixing them would make it impossible to tell whether a wrong answer came from a broken rule or a bad estimate.

**4. A model must beat a baseline, not just fit.**
The price model looked reasonable on its own and lost to a lookup by base price. The valuation model won two of three folds and lost the third, so it was not served. The baseline is a competitor, not a formality.

**5. Hold out a group, not rows.**
Rows within an auction are not independent. The project holds out a whole auction at a time, and a whole season at a time for valuation. A random row split would leak auction-specific patterns and produce optimistic scores.

**6. Lock the test and write the rule before you look.**
The 2026 auction was frozen, tagged, hashed, and scored once. The headline predictor was fixed before the run. This is the only way to avoid choosing a model because it happened to do well on the test. The cost is that a bug found later cannot be fixed in the record.

**7. Look at the shape of the target before choosing a model.**
The 2026 sales file has 50 of 77 sold players at exactly base price. A linear quantile model has difficulty representing that spike. The hurdle model represented it explicitly and came closer in some folds, but did not pass the verdict rule. The shape of the target matters alongside the features.

**8. A correct insight is not automatically a win.**
The hurdle model had the right idea and still lost the 2023 fold. Extra parameters add noise on small samples, and the baseline's empirical quantiles already captured the spike. A good idea has to survive the evaluation, not just the explanation.

**9. Use rank metrics for noisy, skewed targets.**
Season points and prices have long tails. A single outlier can dominate a squared-error metric. Spearman and top-3 hit rate focus on ordering, which is what an auction decision needs. The project reports both rank and error metrics, because neither tells the whole story.

**10. Small samples demand humility.**
One auction has 70 to 180 sold players. A few players can move a score by several points. The reports state the row count next to every number and warn that small gaps are noise. A difference of 0.020 in Spearman is not a decisive win or loss.

**11. Missing data is a signal, not a gap to fill.**
Unmatched players get a flagged prior, not a guessed link. The no-history flag travels with the prediction into the FMV rate and the report. A wrong identity link is worse than an honest "no history", because it assigns one player's record to another with confidence.

**12. A fix after the test cannot rescue the test.**
The identity fix improved the 2026 pool after the backtest was recorded. It could not change the record. The 2027 model benefits; the 2026 result stays as it came out. This is the price of a one-shot test, and it is the right price.

**13. The served model must follow the verdict.**
The price model was served even though the market report said it was not usable. The backtest's pre-registered price headline was "model", and the record says so. The serving code was later corrected to read the verdict. A verdict is not a suggestion; the thing the interface serves must read it. This is a process lesson as much as a modelling one.

**14. Complexity must earn its place.**
The project considered gradient-boosted trees and rejected them: three seasons and a few hundred rows cannot support them, and a simpler model with an interpretable structure is easier to check. The buyer model, a conditional logit with four features, is one of the models that cleared its verdict. The simplest model that captures the structure often wins on small data.

**15. The metric you optimise may not be the decision you care about.**
The FMV curve was selected by median absolute log error. The chosen curve has an exponent below 1, so it does not price stars above the flat rate, even though star pricing was the motivation for the curve. The metric solved the average case and left the tail case unsolved. A decision-maker should ask whether the metric matches the decision, not just whether the model improved.

**16. Human eyes can leak.**
The 2026 test is clean of model fitting, not of human knowledge. People read the auction data while building the replay. The report says so. A claim of a perfectly blind test would be false; an honest caveat is more useful than a false purity.

> **The thread through all of them.** The project's quality comes less from any single model than from the order of operations: write the rules down, test them against reality, build a baseline, evaluate on held-out groups, lock the test, and report the result even when it is inconvenient. The models are small; the discipline is the contribution.

---

## Appendix A. Notation

| Symbol | Meaning |
|---|---|
| $P$ | A team's remaining purse, in lakh. |
| $s$ | Squad size, including retained players. |
| $o$ | Known overseas players in the squad. |
| $u$ | Players whose origin is unknown. |
| $b$ | A player's base price, in lakh. |
| $p$ | A sale price, in lakh. |
| $\text{step}(p)$ | The bid increment at price $p$. |
| $d$ | Days between a match and the auction date. |
| $H$ | Recency half-life, 365 days. |
| $w(d)$ | Recency weight, $0.5^{d/H}$. |
| $f_c$ | Strength factor for competition $c$. |
| $n$ | Weighted match count, $\sum_j w(d_j)$. |
| $\bar p$ | Weighted mean points per match. |
| $\mu$ | Prior mean for comparable players. |
| $k$ | Shrinkage strength, 8 effective matches. |
| $\hat y$ | Predicted season points. |
| $q_\tau$ | The $\tau$-quantile of a prediction. |
| $\tau$ | Quantile level, in $\{0.1, 0.5, 0.9\}$. |
| $y$ | In the market model, $\ln(\text{price}/\text{base})$. |
| $\rho$ | Spearman rank correlation. |
| $\theta$ | Coefficients in the buyer model. |
| $x$ | A vector of features. |
| $p_0$ | Probability of selling at exactly base price. |
| $L$ | Auction liquidity, lakh per open squad slot. |
| $\Delta_i$ | Price minus FMV for player $i$. |

## Appendix B. The formulas in one place

**Money.**

$$
1\text{ Cr} = 100\text{ lakh}.
$$

**Reserve.**

$$
\text{reserve}(s) = \max(0,\,18 - s) \cdot 30 \text{ lakh}.
$$

**Bid ladder reachability.** Starting at $p_0 = b$,

$$
p_{k+1} = p_k + \text{step}(p_k),
$$

and a price is reachable if the sequence lands on it exactly.

**Strength factor.**

$$
f_c = \operatorname{median}_i\left(\frac{r_{i,\text{IPL}}}{r_{i,c}}\right),
$$

over players with at least 5 matches in each competition within the three years before the cutoff.

**Recency weight and weighted mean.**

$$
w(d) = 0.5^{d/H}, \qquad
\bar p = \frac{\sum_j w(d_j) f_{c_j} p_j}{\sum_j w(d_j)}, \qquad
n = \sum_j w(d_j).
$$

**Effective sample size.**

$$
n_{\text{eff}} = \frac{(\sum_j w_j)^2}{\sum_j w_j^2}.
$$

**Shrinkage.**

$$
\hat p = \frac{n \bar p + k \mu}{n + k}, \qquad
\text{weight on data} = \frac{n}{n+k}.
$$

**Season points and ratio quantiles.**

$$
\hat y = \hat p \cdot \hat m, \qquad
q_\tau = \hat y \cdot r_\tau,
$$

where $r_\tau$ is the empirical $\tau$-quantile of realised/predicted points on the training seasons.

**Spearman rank correlation (no ties).**

$$
\rho = 1 - \frac{6\sum_i d_i^2}{n(n^2-1)}.
$$

**FMV, flat rate.**

$$
\text{FMV}_\tau = \text{rate} \cdot q_\tau, \qquad
\text{rate} = \operatorname{median}\left(\frac{\text{price}_i}{\text{points}_i}\right).
$$

**FMV, power law.**

$$
\text{FMV} = e^a \cdot \text{points}^b \cdot L, \qquad
\ln(\text{FMV}) = a + b\ln(\text{points}) + \ln(L).
$$

**Liquidity.**

$$
L = \frac{\sum_t \text{starting purse}_t}{\sum_t (25 - \text{retained}_t)}.
$$

**Pinball loss.**

$$
\rho_\tau(y-q) =
\begin{cases}
\tau(y-q), & y \ge q,\\
(\tau-1)(y-q), & y < q.
\end{cases}
$$

**Mixture quantile for the hurdle model (tried, not served).**

$$
q_\tau =
\begin{cases}
0, & \tau \le p_0,\\
F_{\text{above}}^{-1}\left(\frac{\tau-p_0}{1-p_0}\right), & \tau > p_0.
\end{cases}
$$

**Logistic probability.**

$$
p = \frac{1}{1+e^{-z}}, \qquad z = \beta_0 + \beta_1 x_1 + \cdots + \beta_m x_m.
$$

**Log loss and Brier score.**

$$
\text{log loss} = -\left[y\ln p + (1-y)\ln(1-p)\right], \qquad
\text{Brier} = (p-y)^2.
$$

**Conditional logit.**

$$
P(t \mid i) = \frac{e^{\theta \cdot x_{it}}}{\sum_{s \in \text{eligible}} e^{\theta \cdot x_{is}}}.
$$

**FMV delta.**

$$
\Delta_i = \text{price}_i - \text{FMV}_i.
$$

**Integer program for the bid ceiling.**

$$
\max_{x \in \{0,1\}^n} \sum_i v_i x_i
$$

subject to

$$
\sum_i p_i x_i \le B, \qquad
\sum_i x_i \le \text{slots left}, \qquad
\sum_{i \text{ overseas}} x_i \le \text{overseas slots left}.
$$

## Appendix C. Glossary

**Auction pool.** Every player available in one auction, whether sold or unsold. Distinct from a squad, which is the roster a buyer assembles from the pool.

**Backtest record.** The single committed result of scoring the frozen pipeline on the 2026 auction. It is written once and never regenerated, and its existence is what lets 2026 be used for fitting while evaluation folds still refuse it.

**Base price.** The price at which a player is listed. A sale price is at or above it.

**Baseline.** The substitute model served when the verdict is not usable. For valuation, it is last season's points, otherwise a strength-adjusted career rate times expected matches, otherwise the role prior. It carries its own quantiles and its own FMV rate so serving it never mixes two models.

**Brier score.** The squared difference between a predicted probability and the outcome, $(p-y)^2$. Lower is better.

**Conditional logit.** A discrete-choice model that gives probabilities over a set of alternatives using alternative-specific features. The buyer model is a conditional logit over eligible teams.

**Coverage.** The share of outcomes that fall inside a predicted interval. An 80% interval should cover about 80% of outcomes in a large sample.

**Cricsheet id.** The player identifier Cricsheet's register assigns to a person, used to attach ball-by-ball history to an auction-pool player. It is a different namespace from the auction feed's player id.

**FMV.** Fair market value: the model's estimate of what a player is worth in lakh, independent of what the market paid.

**FMV rate.** The median price per predicted season point by sold players with history in earlier auctions, used to convert points into lakh.

**Hurdle model.** A two-part model for a target with a point mass at zero: first the probability of being at zero, then the distribution above zero. Tried for the price target and dropped after it failed the verdict folds; the idea survives in this textbook as a lesson about the shape of the target.

**Leakage.** Using information that would not have been available at prediction time. The project cuts history at the auction date and locks the 2026 auction.

**Liquidity.** The league's total starting purse divided by its open squad slots, in lakh per slot. A measure of how much money is chasing how few places.

**Log loss.** The negative log probability assigned to the observed outcome. Lower is better; it punishes confident mistakes heavily.

**No-history prior.** The season points assigned when a player has no usable ball-by-ball history or no matched identity: the average of comparable past newcomers with the same role, origin, and base-price band. Its interval comes from the prior group's own spread, and its row is flagged.

**Pinball loss.** The loss whose minimiser is a quantile. At the median it is half the absolute error; at other quantiles it penalises under- and over-prediction asymmetrically.

**Point mass.** A probability concentrated on a single value. In the price model, the mass at a price equal to the base price.

**Season points.** The fantasy points a player scores across one IPL season. Used both as the realised outcome of a past season and as the prediction for a future one.

**Shortlist.** The set of players published as available for an auction. P(sold) is P(sold | shortlisted) for a year whose feed pool has been reconciled player by player with a dated official shortlist (`shortlist_scope: "reconciled"`). 2023 to 2026 are all reconciled; an unreconciled year would give P(sold | feed pool).

**Shrinkage.** Pulling a noisy player estimate toward a group prior, with the pull stronger when the player has less evidence.

**Spearman rank correlation.** A correlation between the ranks of two variables. It measures ordering, not scale, and is robust to outliers.

**Strength factor.** A per-competition multiplier that puts match points on an IPL scale. Estimated from players who appear in both that competition and the IPL, rather than set by hand.

**Verdict.** The decision that a model is usable only when it beats the baseline in every held-out season or auction. Otherwise the verdict is not usable and the interface serves the baseline.

## Appendix D. Reading list

The textbook above is the main pathway. This appendix keeps the earlier resource list for readers who want external courses, books, and documentation. It is organised by the same topics, in the order they appear in the project.

<details>
<summary><strong>Open the external reading list</strong></summary>

#### 1. Python for data work

Load, clean, join, and reshape tables of player and auction data. Learn to work with whole columns at once rather than looping row by row.

- [Python Data Science Handbook](https://jakevdp.github.io/PythonDataScienceHandbook/) by Jake VanderPlas. Free book covering NumPy, pandas, and plotting.
- [pandas getting started guide](https://pandas.pydata.org/docs/getting_started/index.html). Official docs with short tutorials.
- [Kaggle Learn: Pandas and Data Cleaning](https://www.kaggle.com/learn). Free interactive courses with small exercises.
- [pytest documentation](https://docs.pytest.org/en/stable/). Official docs. Tests are how the project catches a wrong rule or a leaking feature.
- [uv documentation](https://docs.astral.sh/uv/). Official docs for the tool that runs the project's tests and commands.

#### 2. Linear algebra and calculus

Vectors, matrices, derivatives, and gradients. The goal is intuition first, then enough mechanics to read a model's documentation.

- [Essence of Linear Algebra](https://www.3blue1brown.com/topics/linear-algebra) by 3Blue1Brown. Free video series.
- [Essence of Calculus](https://www.3blue1brown.com/topics/calculus) by 3Blue1Brown. Free video series.
- [Mathematics for Machine Learning](https://mml-book.github.io/) by Deisenroth, Faisal, and Ong. Free book.
- [MIT 18.06 Linear Algebra](https://ocw.mit.edu/courses/18-06-linear-algebra-spring-2010/) with Gilbert Strang. Free university course.

#### 3. Probability and statistics

Random variables, distributions, expectation, variance, conditional probability, and how to tell signal from noise in a small sample.

- [Seeing Theory](https://seeing-theory.brown.edu/) from Brown University. Free interactive visual introduction.
- [Harvard Stat 110](https://stat110.hsites.harvard.edu/) with Joe Blitzstein. Free lectures and problem sets.
- [Think Stats](https://greenteapress.com/wp/think-stats-2e/) by Allen Downey. Free book taught through Python.
- [Khan Academy: Statistics and Probability](https://www.khanacademy.org/math/statistics-probability). Free, for filling specific gaps.
- [Computer Age Statistical Inference](https://hastie.su.domains/CASI/) by Efron and Hastie. Free book; the empirical Bayes chapters explain shrinkage.
- [scipy: Spearman rank correlation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.spearmanr.html). Official docs for the metric that decides the valuation verdict.

#### 4. Supervised learning and honest evaluation

Regression, classification, train/test splits, cross-validation, overfitting, and leakage.

- [An Introduction to Statistical Learning (with Python)](https://www.statlearning.com/) by James, Witten, Hastie, Tibshirani, and Taylor. Free book and videos.
- [Machine Learning Specialization](https://www.coursera.org/specializations/machine-learning-introduction) with Andrew Ng. Free to audit.
- [scikit-learn user guide](https://scikit-learn.org/stable/user_guide.html). Official docs; read model selection and evaluation.
- [Kaggle: Data Leakage](https://www.kaggle.com/code/alexisbcook/data-leakage). Free short lesson.
- [scikit-learn: Common pitfalls](https://scikit-learn.org/stable/common_pitfalls.html). Official docs on leakage, randomness, and evaluation mistakes.
- [scikit-learn: Cross-validation](https://scikit-learn.org/stable/modules/cross_validation.html). The project uses leave-one-group-out: each fold holds out a whole auction or season.
- [Forecasting: Principles and Practice](https://otexts.com/fpp3/) by Hyndman and Athanasopoulos. Free book on evaluating predictions over time.

#### 5. Gradient boosting, quantiles, and calibration

Decision trees, boosted trees, quantile regression, and probability calibration.

- [LightGBM documentation](https://lightgbm.readthedocs.io/). Official docs, including tuning guides.
- [XGBoost documentation](https://xgboost.readthedocs.io/). Official docs with an introduction to boosted trees.
- [Prediction intervals with gradient boosting](https://scikit-learn.org/stable/auto_examples/ensemble/plot_gradient_boosting_quantile.html). scikit-learn worked example.
- [Probability calibration](https://scikit-learn.org/stable/modules/calibration.html). scikit-learn guide.
- [scikit-learn: QuantileRegressor](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.QuantileRegressor.html). Official docs for the linear quantile model.
- [Pinball loss](https://scikit-learn.org/stable/modules/model_evaluation.html#pinball-loss). Official docs for the quantile score.

#### 6. Discrete choice

When a player sells, which of the ten teams buys him? Each option gets a score from its features, and a softmax turns the scores into probabilities.

- [Discrete Choice Methods with Simulation](https://eml.berkeley.edu/books/choice2.html) by Kenneth Train. Free book; the logit chapters cover the conditional logit.
- [scikit-learn: Logistic regression](https://scikit-learn.org/stable/modules/linear_model.html#logistic-regression). Official docs for the two-option case.

#### 7. Optimization under constraints

Linear and integer programming: choose the best combination of players subject to budget, squad size, and overseas cap.

- [Google OR-Tools: Mixed-Integer Programming](https://developers.google.com/optimization/mip). Official guide with Python examples.
- [PuLP documentation](https://coin-or.github.io/pulp/). A simple Python library for linear and integer programs.
- [scipy.optimize.milp](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.milp.html). A mixed-integer solver already in the project's scientific stack.
- [Convex Optimization](https://web.stanford.edu/~boyd/cvxbook/) by Boyd and Vandenberghe. Free book for the theory underneath.

#### 8. Simulation, auctions, and game theory

Monte Carlo simulation, auction theory, and the winner's curse.

- [Think Bayes](https://allendowney.github.io/ThinkBayes2/) by Allen Downey. Free book on Bayesian thinking and simulation in Python.
- [Algorithmic Game Theory lecture notes](https://timroughgarden.org/f13/f13.html) by Tim Roughgarden. Free Stanford course notes, including auction design.
- [Game Theory](https://oyc.yale.edu/economics/econ-159) with Ben Polak, Open Yale Courses. Free lectures, including the winner's curse.

#### 9. Cricket data

Where ball-by-ball data comes from, how it is structured, and how to turn it into features.

- [Cricsheet](https://cricsheet.org/). Free ball-by-ball data for IPL and international matches.
- [Cricsheet JSON format](https://cricsheet.org/format/json/). Documentation for the match files.
- [Cricsheet people register](https://cricsheet.org/register/). How Cricsheet identifies players; linking auction names to these ids is harder than it looks.
- [ESPNcricinfo Statsguru](https://stats.espncricinfo.com/ci/engine/stats/index.html). Searchable career and match statistics for checking numbers.

</details>

## Appendix E. Reproducing the results

The project uses Python 3.12 or newer and [uv](https://docs.astral.sh/uv/).

```bash
uv run pytest -q
```

Replay the 2026 auction through the rules engine:

```bash
uv run python -m auction replay data/2026
```

The market and valuation reports need the `model` extra:

```bash
uv run --extra model python -m auction market-report
uv run --extra model python -m auction valuation-report
```

The 2026 backtest refuses to run once `data/backtest/2026.json` exists, so it will not run again on a machine that has the committed record. That is intentional.

The main data and reports:

| Path | What it holds |
|---|---|
| `data/<year>/sales.csv` | A recorded auction's rows: player, base price, role, origin, status, price, buyer. |
| `data/<year>/pool.csv` | An auction not yet held (2027): the official list in lot order, with set, base price, role, origin and capped status, and no outcome columns. |
| `data/<year>/teams.csv` | Starting purse, retained count, retained overseas, published final purse (blank before the auction). |
| `data/valuation/player_matches.csv.gz` | One row per player per match, with the counting stats. |
| `data/valuation/verdict.json` | The committed valuation verdict and the served FMV curve. |
| `data/backtest/2026.json` | The one-shot 2026 record. |
| `reports/2026-mini-auction-replay.md` | Every rule check on the real 2026 auction. |
| `reports/market-model-baseline.md` | Leave-one-auction-out scores for price, sale, and buyer. |
| `reports/valuation-baseline.md` | Per-season scores, components, FMV rate, and the verdict. |
| `reports/backtest-2026.md` | The single recorded test on 2026. |

The website version of this document is generated from this Markdown file by `scripts/render_learning_page.py`, so the two stay in step. The page is `learn.html` on the public site; the page's reading-list appendix is the older course-and-book pathway, kept here in Appendix D.

---

*This document grows with the project. The numbers are from the committed reports and records as of 7 December 2026. The 2026 backtest is frozen and will not be re-run; later fixes are judged on the 2023 to 2025 folds and are reported separately.*
