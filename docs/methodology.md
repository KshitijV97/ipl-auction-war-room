# The mathematics of the IPL 2027 auction predictions

This is the complete method behind every number on the [predictions site](https://kshitijv97.github.io/ipl-auction-war-room/ipl-2027-auction-predictions/) and in [`reports/ceilings-2027.csv`](../reports/ceilings-2027.csv): what is modelled, the exact formulas, how each model was chosen, and where it is weak. The 2027 sheet was frozen at git tag `m6-freeze` before the auction on 16 December 2026. Every formula below names the code that implements it.

For a gentler, textbook-style walk through the same ideas, read [How this was built](learning-pathway.md). For the vocabulary, see [CONCEPTS.md](../CONCEPTS.md).

## Contents

1. [The pipeline in one picture](#1-the-pipeline-in-one-picture)
2. [Notation and units](#2-notation-and-units)
3. [The auction rules](#3-the-auction-rules)
4. [Fantasy points: the unit of value](#4-fantasy-points-the-unit-of-value)
5. [Predicted season points](#5-predicted-season-points)
6. [Fair market value (FMV)](#6-fair-market-value-fmv)
7. [The market models](#7-the-market-models)
8. [Expected price and expected cost](#8-expected-price-and-expected-cost)
9. [Each team's best squad plan: an integer program](#9-each-teams-best-squad-plan-an-integer-program)
10. [The bid ceiling](#10-the-bid-ceiling)
11. [Backup tiers](#11-backup-tiers)
12. [What the website shows](#12-what-the-website-shows)
13. [How the models were chosen and tested](#13-how-the-models-were-chosen-and-tested)
14. [Limitations](#14-limitations)
15. [Worked example: Allah Mohammad Ghazanfar](#15-worked-example-allah-mohammad-ghazanfar)

## 1. The pipeline in one picture

```
ball-by-ball T20 records ──► fantasy points per match ──► predicted IPL 2027 season points (q10, q50, q90)
                                                                    │
2023–2026 auction prices ──► FMV curve: price for a given number of points ◄─┘
                                                                    │
2023–2026 auction lists ──► market models: P(sold), price band, buyer
                                                                    │
                                    value, expected cost per player ▼
2027 pool + team purses ──► each team's best squad plan (integer program)
                                                                    │
                                   bid ceiling = min(plan, market cap, legal maximum)
                                                                    │
                                    three tiers of targets per team ▼
```

The models that are served for 2027, and the training years of each, are pinned in [`data/serving/2027.json`](../data/serving/2027.json) (the serving manifest), which also records the SHA-256 of every input file.

| Component | Served predictor | Trained on | Code |
|---|---|---|---|
| Season points | Recent-form baseline | 2023–2026 seasons | `valuation/baseline.py` |
| FMV | Power curve with liquidity | 2023, 2024, 2026 mini auctions | `valuation/fmv.py` |
| Price band | Base-price-band quantiles | 2023–2026 auctions | `market/price.py` |
| P(sold) | Logistic regression | 2023–2026 shortlists | `market/sold.py` |
| Buyer | Conditional logit | 2023–2026 sales | `market/buyer.py` |
| Ceilings | Integer program | (no training) | `ceiling/ilp.py` |

## 2. Notation and units

All money is in **lakh** (1 crore = 100 lakh; ₹1.50 Cr = 150). For a listed player $i$ and a team $t$:

| Symbol | Meaning |
|---|---|
| $\beta_i$ | base price |
| $o_i \in \{0,1\}$ | 1 if overseas |
| $v_i$ | predicted season points, the median (q50) |
| $\text{FMV}_i$ | fair market value of $v_i$ points |
| $\pi_i$ | probability he sells, $P(\text{sold}_i)$ |
| $B_i^{(\tau)}$ | price band quantile $\tau \in \{0.1, 0.5, 0.9\}$, given he sells |
| $P_t$ | team $t$'s purse going into the auction |
| $S_t$, $O_t$ | team $t$'s open squad slots and open overseas slots |
| $b_{\min}$ | the lowest base price, 30 |

## 3. The auction rules

The 2027 rules are in [`rules/2027.json`](../rules/2027.json), each with its source. Every team starts from a ₹130 Cr purse before retentions.

- **Squad size**: between $n_{\min} = 18$ and $n_{\max} = 25$, so $S_t = 25 - \text{retained}_t$.
- **Overseas cap**: 8, so $O_t = 8 - \text{retained overseas}_t$.
- **Reserve**: a team must keep enough purse to fill every slot short of the minimum at the lowest base price:

$$\text{reserve}(n) = \max(0,\ n_{\min} - n)\cdot b_{\min}$$

  where $n$ is the squad size. A purchase is legal only if the purse left after it covers the reserve of the squad after it, the squad stays within 25 and the overseas count within 8 (`checks.py`).

- **The bid ladder**: bids rise from the base price in steps of 5 below 100, 10 from 100 to 200, and 20 from 200 up. Every price this project outputs is a reachable bid, rounded **down** to the ladder:

$$\text{ladder}(\beta, x) = \max\{\,p \le x : p \text{ is reachable from } \beta\,\}$$

  (`ceiling/ilp.py`, `ladder`). The +20 step above ₹2 Cr is inferred from the 2026 auction, where all 77 sale prices are reachable only that way; no official rulebook was found.

## 4. Fantasy points: the unit of value

A player's worth is measured in fantasy points, on a fixed table modelled on the common Dream11 T20 scoring ([`rules/fantasy_points.json`](../rules/fantasy_points.json)). For example: 4 for playing, 1 per run, 1 extra per four and 2 per six, 25 per wicket, 8 per catch, bonuses at 30, 50 and 100 runs and at 3, 4 and 5 wickets, and bonuses or penalties for economy rate (12+ balls bowled) and strike rate (10+ balls faced).

Points are computed for every player in every match of the ball-by-ball records ([Cricsheet](https://cricsheet.org/)), across the IPL and other T20 competitions. A player's **season total** is the sum of his points over an IPL season.

## 5. Predicted season points

For 2027 the served predictor is the **recent-form baseline** (`valuation/baseline.py`). A richer model (a per-match rate shrunk towards the role prior, times expected matches) and a hybrid of the two were built and tested, but neither beat the baseline's rank correlation with real season points in every test season (section 13), so neither is served.

### 5.1 The point estimate

For each player, with the history cut at the auction date $c$, the first rule that applies gives his point estimate $\hat v_i$:

1. **He played the last IPL season**: his total points in that season.
2. **He has other T20 history**: a strength-adjusted, recency-weighted mean per match, times his expected matches:

$$\hat v_i = \bar r_i \cdot \hat m_i$$

3. **No usable record**: the mean season total of newcomers like him (the role prior, below).

### 5.2 Recency weights and competition strength

A match played $d$ days before the cutoff has weight

$$w(d) = 2^{-d/365}$$

so a match a year old counts half. Points from competition $k$ are scaled by a strength factor $\phi_k$, so a run in a weaker league counts for less:

$$\bar r_i = \frac{\sum_j w(d_j)\,\phi_{k_j}\,x_j}{\sum_j w(d_j)}$$

over his matches $j$ before the cutoff, with $x_j$ his fantasy points in match $j$.

$\phi_k$ is the median, over players with at least 5 matches in both competition $k$ and the IPL in the 3 years before the cutoff, of the ratio of their IPL points per match to their points per match in $k$. A competition with fewer than 15 such players takes the median of the other factors. $\phi_{\text{IPL}} = 1$ (`valuation/history.py`, `strength_factors`).

### 5.3 Expected matches

$\hat m_i$ is a linear regression, fitted on the training seasons, of the IPL matches a player went on to play. Its features are:

- his share of his team's matches last IPL season;
- his recency-weighted match count over the past 365 days;
- overseas status;
- one-hot role.

The prediction is clipped to $[0, 16]$ (`valuation/model.py`, `fit_matches_model`).

### 5.4 Role priors

A player with no usable record takes the mean season total of **newcomers**: players in the training seasons with no earlier IPL appearance. They are grouped by (role, overseas, base-price band), falling back to (role, overseas), then role, then everyone (`valuation/model.py`, `Prior`).

A player is **calibrated** when he has at least 3 matches in the 3 years before the cutoff. An uncalibrated player's value is a prior, not a measurement, so the squad plans never count him (section 9).

### 5.5 The interval

The q10, q50 and q90 of a player's season points come from how far real seasons have landed from the point estimate. On the training seasons, collect the ratios $\rho = \text{actual season points} / \max(\hat v, 1)$ and take their 10th, 50th and 90th percentiles $\rho_{0.1}, \rho_{0.5}, \rho_{0.9}$. Then

$$v_i^{(\tau)} = \max\!\big(0,\ \rho_\tau \cdot \hat v_i\big), \qquad \tau \in \{0.1, 0.5, 0.9\}$$

sorted into order. The interval is wide: many players play few matches, so $\rho_{0.1}$ is 0 and every q10 on the sheet is 0. The **value** used everywhere below is the median, $v_i = v_i^{(0.5)}$.

## 6. Fair market value (FMV)

FMV translates points into rupees: what auctions have paid for a given number of predicted points. The served curve is a **power law scaled by the auction's liquidity** (`valuation/fmv.py`):

$$\text{FMV}(v) = e^{a}\, v^{\,b} \cdot L$$

where $L$ is the money available per open slot across the league:

$$L = \frac{\sum_t P_t}{\sum_t S_t}$$

For 2027, $L = 29{,}560 / 66 \approx 447.9$ lakh per slot. The parameters come from a **median (quantile 0.5) regression** of $\log(\text{price}/L)$ on $\log v$ over sold players with a record at the 2023, 2024 and 2026 mini auctions:

$$a = -4.468, \qquad b = 0.772$$

Because $b < 1$, each extra point is worth a little less than the last, so the curve does not price stars above a flat rate per point. The FMV interval applies the curve to each point quantile: $\text{FMV}^{(\tau)} = \text{FMV}(v^{(\tau)})$.

The fit is loose: on held-out auctions the median absolute $\log(\text{price}/\text{FMV})$ was about 1, a factor of about $e \approx 2.7$ either way. That is why the ceilings use only the FMV *median* and lean on the market's price band for the top of the range.

## 7. The market models

The market models see only facts known before the auction. Each player is a feature vector (`market/features.py`, `player_vector`):

$$\mathbf{x}_i = \big(\log \beta_i,\ o_i,\ \text{mega},\ \text{role one-hot (4)},\ \text{capped}_i\big)$$

where `mega` is 1 for a mega auction, and capped status is used only when every training year records it reliably.

### 7.1 Price band, given a sale

The target is the log ratio of price to base price, $y = \log(\text{price}/\beta)$. The served predictor is the **base-price-band baseline** (`market/price.py`, `PriceBaseline`). Base prices fall into four bands: $\le 30$, $31$–$75$, $76$–$150$, $> 150$. Within each band, $\hat y^{(\tau)}$ is the empirical $\tau$-quantile of $y$ over every sale in that band in 2023–2026; a band with fewer than 5 sales uses all sales. Then

$$B_i^{(\tau)} = \beta_i \exp\!\big(\max(0,\ \hat y^{(\tau)})\big)$$

with the three quantiles sorted, so no price falls below base. A quantile-regression model on $\mathbf{x}_i$ was tested and did not beat this (section 13).

### 7.2 Chance to sell

$\pi_i$ is a **logistic regression** on $\mathbf{x}_i$ with an L2 penalty ($C = 1$):

$$\pi_i = \sigma(\mathbf{w}^\top \mathbf{x}_i + w_0), \qquad \sigma(z) = \frac{1}{1 + e^{-z}}$$

It is fitted on every player on the official 2023–2026 shortlists, each reconciled player by player with the auction feed; a shortlisted player who never came up counts as unsold. So it estimates $P(\text{sold} \mid \text{shortlisted})$ (`market/sold.py`).

Because its inputs are base price, nationality, role and capped status, players who share those share a probability. 219 of the 282 players in 2027 sit between 15% and 30%, which is why the site shows it in small print.

### 7.3 Who buys

Given a sale, the buyer is a **conditional logit** over the teams that could legally buy him at base price ($P_t \ge \beta_i$, $S_t \ge 1$, and $O_t \ge 1$ if he is overseas). Team $t$'s utility for player $i$ is $\boldsymbol\theta^\top \mathbf{z}_{it}$, with

$$\mathbf{z}_{it} = \Big(\tilde P_t,\ \frac{S_t}{25},\ \frac{O_t}{8}\, o_i,\ \tilde P_t \log \beta_i\Big), \qquad \tilde P_t = \frac{P_t}{\overline{P}}$$

where $\overline P$ is the mean purse. The probabilities are a softmax over the eligible teams:

$$P(\text{buyer} = t \mid \text{sold}) = \frac{\exp(\boldsymbol\theta^\top \mathbf{z}_{it})}{\sum_{u\ \text{eligible}} \exp(\boldsymbol\theta^\top \mathbf{z}_{iu})}$$

$\boldsymbol\theta$ minimises the negative log-likelihood of the real buyers plus $\tfrac12\lVert\boldsymbol\theta\rVert^2$, by L-BFGS-B (`market/buyer.py`). The model knows nothing about the player beyond base price and nationality, so its 2027 forecasts stay between about 6% and 14% per team. The site therefore shows it as one team table, not as a "likely buyer" per player. The per-player table is [`reports/buyer-forecast-2027.csv`](../reports/buyer-forecast-2027.csv).

## 8. Expected price and expected cost

The **market price** is what a sale is expected to cost: the band median, or the FMV median when that is higher. The band alone knows only base price, so it would price a 350-point player like any other at his base; FMV prices the points.

$$\mu_i = \begin{cases} \max\big(B_i^{(0.5)},\ \beta_i,\ \text{FMV}_i^{(0.5)}\big) & \text{calibrated} \\ \max\big(B_i^{(0.5)},\ \beta_i\big) & \text{uncalibrated} \end{cases}$$

The **expected cost** of a player in a plan allows for him going unsold:

$$c_i = \pi_i\, \mu_i + (1 - \pi_i)\, \beta_i$$

(`ceiling/inputs.py`). It is a cautious choice: the plan budgets at least the base price for every player it counts on, whether or not he sells.

## 9. Each team's best squad plan: an integer program

For team $t$, choose players $x_i \in \{0, 1\}$ from the calibrated players with $v_i > 0$, plus $f \ge 0$ **filler** players (the cheapest possible signings: worth no points, costing $b_{\min}$ each), to maximise predicted points:

$$
\begin{aligned}
\max_{x,\,f} \quad & \sum_i v_i\, x_i \\
\text{s.t.} \quad & \sum_i c_i\, x_i + b_{\min} f \;\le\; P_t && \text{(purse, reserve included)} \\
& \nu_t \;\le\; \sum_i x_i + f \;\le\; S_t && \text{(squad size)} \\
& \sum_i o_i\, x_i \;\le\; O_t && \text{(overseas)} \\
& x_i \in \{0,1\}, \quad f \in \mathbb{Z}_{\ge 0}
\end{aligned}
$$

where $\nu_t = \max(0,\ n_{\min} - (n_{\max} - S_t))$ is how many players the team must still buy to reach 18. The filler puts the reserve rule inside the program, so a plan exists whenever the team can legally complete its squad. It is solved exactly with HiGHS (`scipy.optimize.milp`, relative gap 0) in `ceiling/ilp.py`, `best_plan`. Write $V^\ast_t(\mathcal{R}, \text{state})$ for the optimal value over a set of players $\mathcal R$.

## 10. The bid ceiling

A team's ceiling for a player is the most it should bid before walking away. It is the lowest of three limits, each a ladder price:

$$\text{ceiling}_{it} = \min\big(\ p^{\text{plan}}_{it},\ \ p^{\text{market}}_{i},\ \ p^{\text{legal}}_{it}\ \big)$$

### 10.1 The plan price

The highest bid at which buying him still leaves a plan at least as good as passing. Let $V^{\text{without}}$ be the best plan from every *other* player at the team's current state. Buying $i$ at price $p$ leaves purse $P_t - p$, $S_t - 1$ slots and $O_t - o_i$ overseas slots, and is worth it when

$$v_i + V^\ast_t\big(\mathcal R \setminus \{i\},\ \text{state after buying at } p\big) \;\ge\; V^{\text{without}}$$

The left side only falls as $p$ rises, so $p^{\text{plan}}_{it}$, the highest ladder price where this holds, is found by binary search over the ladder from $\beta_i$ to the legal maximum. Points are the objective and leftover money buys nothing, so when a team's purse does not bind, this price runs up to the whole legal maximum. That is why the market cap matters.

### 10.2 The market cap

The top of what the market pays for players like him:

$$p^{\text{market}}_i = \text{ladder}\Big(\beta_i,\ \max\big(B_i^{(0.9)},\ \text{FMV}_i^{(0.5)}\big)\Big)$$

The band's q90 is a distribution of real sale prices; the FMV interval is not, so only its median is used (its q90 runs about three times the median). A floating-point slack of $10^{-6}$ keeps a value like 1199.9999 from losing a whole step.

### 10.3 The legal maximum

$p^{\text{legal}}_{it}$ is the highest ladder price at which the rules allow team $t$ to buy him: within purse, leaving the reserve, within squad and overseas limits (`ceiling/ilp.py`, `legal_max`).

### 10.4 Uncalibrated players

A player with no usable record has only a prior for value, so the plan never counts him, as a buy or as an alternative. His ceiling is band-only:

$$\text{ceiling}_{it} = \min\big(\text{ladder}(\beta_i, B_i^{(0.9)}),\ p^{\text{legal}}_{it}\big)$$

The `bound` column of the sheet records which limit set each ceiling: `plan`, `market`, `legal` or `band_only`.

## 11. Backup tiers

Every team values players the same way, so the ten opening plans overlap: every one of them wants Ghazanfar. Most teams will lose most of their first choices, so each team gets three tiers (`ceiling/ilp.py`, `backup_tiers`):

- **Tier 1** is the calibrated players in the team's best plan, each with its ceiling.
- **Tier 2** is the best plan once every tier 1 target is gone (as if rivals bought them), from the same team state, with ceilings computed in that reduced pool.
- **Tier 3** is the same again once tiers 1 and 2 are gone.

During the auction, `python -m auction replan` re-solves a team's tiers from its live purse, slots and the players already gone ([auction-day guide](auction-day.md)).

## 12. What the website shows

Each player's card shows:

| On the card | Formula |
|---|---|
| Our price call if he sells | $\min\big(\text{ladder}(\beta_i, \mu_i),\ p^{\text{market}}_i\big)$: the market price, rounded down to a bid, never above the market cap |
| Players at a similar base price went for | $B_i^{(0.1)}$ to $B_i^{(0.9)}$ |
| Predicted IPL 2027 fantasy points | $v_i$, with range $v_i^{(0.1)}$ to $v_i^{(0.9)}$ |
| First choice for N teams | the teams whose tier 1 contains him |
| Walk away above | $\max_t \text{ceiling}_{it}$ over the teams that have him in a tier |
| Chance to sell | $\pi_i$, in small print |
| With a team picked | that team's tier and $\text{ceiling}_{it}$ |

The headline tiles on the site are computed from the same data when the page is rendered (`scripts/render_predictions_page.py`), so they change only if the frozen sheet does.

## 13. How the models were chosen and tested

**Leave one auction out.** Each candidate model is fitted with one auction held out and scored on it. A market model replaces its simple baseline only if it beats it on the **2023 and 2024** mini auction folds, both of them; the 2025 mega auction is a diagnostic. The season-points model had to beat the baseline in 2023, 2024 and 2025, and lost in 2024. The 2026 auction was held out of all fitting until its backtest was frozen ([`reports/backtest-2026.md`](../reports/backtest-2026.md)), and no choice was tuned on a 2026 score.

| Component | Metric | 2023 (model / baseline) | 2024 (model / baseline) | Served |
|---|---|---|---|---|
| Price band | mean pinball loss over q10, q50, q90 (lower is better) | 0.192 / 0.169 | 0.267 / 0.272 | baseline |
| P(sold) | log loss (lower is better) | 0.468 / 0.487 | 0.475 / 0.490 | model |
| Buyer | log loss; uniform over 10 teams is 2.303 | 2.285 / 2.303 | 2.285 / 2.303 | model |
| Season points | Spearman rank correlation with real season points (higher is better) | 0.511 / 0.456 | 0.492 / 0.512 | baseline |

The pinball loss for quantile $\tau$ is $\ell_\tau(y, q) = \max\big(\tau(y-q),\ (\tau-1)(y-q)\big)$. Full tables: [`reports/market-model-baseline.md`](../reports/market-model-baseline.md) and [`reports/valuation-baseline.md`](../reports/valuation-baseline.md).

**The FMV form** was chosen by a rule fixed before scoring: the power-with-liquidity curve wins if it beats the flat rate per point in both folds, then the plain power curve, else the flat rate. Power with liquidity won.

**The ceiling replay.** The 2026 auction is replayed for each team on its own: walking the sold lots, a team may buy a player at his real price whenever its ceiling allows. The players it ends up with are scored on their real 2026 seasons ([`reports/ceiling-replay-2026.md`](../reports/ceiling-replay-2026.md)):

- the ceilings beat bidding up to the band median for 5 of 10 teams, and up to the FMV median for 9 of 10;
- league total: ceilings 9,678 points, band median 8,614, FMV median 6,310, the teams' real buys 7,106.

Rivals are not re-simulated and one season is noisy, so this is a sanity check of the engine, not evidence that the ceilings are accurate.

**Scoring after the auction.** The frozen 2027 predictions (`m6-freeze`) will be scored against the real 2027 auction and published, hits and misses alike.

## 14. Limitations

- **One valuation for every team.** Each team's plan values players by the same predicted points, ignoring its existing squad's needs (a team short of a keeper does not value keepers more). This is why the plans overlap and why the tiers exist.
- **Points explain price loosely.** FMV misses real prices by a factor of about 3 either way, and the price band knows only base price.
- **Small samples.** One mini auction sells 70 to 80 players. Differences of a few hundredths in a fold's score are noise.
- **Uncalibrated players** (no recent T20 record) are valued from a role prior and get band-only ceilings.
- **The increment ladder** above ₹2 Cr is inferred, not published.
- **Fantasy points are a proxy.** They reward what a scorer can count, not leadership, matchups or a player's role in a side.

## 15. Worked example: Allah Mohammad Ghazanfar

An overseas bowler with base price $\beta = 150$ (₹1.50 Cr).

1. **Points.** The baseline gives $v^{(0.1)}, v, v^{(0.9)} = 0,\ 354,\ 1{,}484$.
2. **FMV.** $\text{FMV} = e^{-4.468} \times 354^{0.772} \times 447.9 \approx 478$ lakh.
3. **Price band.** He is in the 76–150 band: $B^{(0.1)}, B^{(0.5)}, B^{(0.9)} = 150,\ 150,\ 1{,}200$.
4. **Market price.** $\mu = \max(150, 150, 478) = 478$.
5. **Price call.** The ladder from 150 runs 150, 160, …, 200, 220, …, 460, 480, so $\text{ladder}(150, 478) = 460$: **₹4.60 Cr**.
6. **Chance to sell and expected cost.** $\pi = 0.388$, so $c = 0.388 \times 478 + 0.612 \times 150 \approx 277$ lakh.
7. **Market cap.** $\text{ladder}(150, \max(1{,}200,\ 478)) = 1{,}200$: ₹12.00 Cr.
8. **CSK's ceiling.** Its plan price is 2,200 and its legal maximum 2,800, so the market cap binds: $\min(2{,}200,\ 1{,}200,\ 2{,}800) = 1{,}200$, ₹12.00 Cr, bound `market`.
9. **GT's ceiling.** GT has ₹8.75 Cr for 3 slots. Its plan price is 600 and its legal maximum 860, so $\min(600,\ 1{,}200,\ 860) = 600$: **₹6.00 Cr**, bound `plan`. Paying more would cost GT more predicted points elsewhere than he brings.
10. **Tiers.** He is in all ten teams' tier 1. The site's headline, "All 10 teams want Ghazanfar", is this fact.

To reproduce any row: `uv run --extra model python -m auction ceiling-sheet 2027 --csv ceilings.csv` regenerates the sheet, and CI checks that the committed sheet and buyer forecast match what the code produces.
