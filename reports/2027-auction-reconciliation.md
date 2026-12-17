# 2027 auction: the frozen predictions against what happened

A reflection on the `m6-freeze` sheet and the buyer forecast published before the 16 December 2026 mini auction, set against the official results. The numbers come from [`scorecard-2027.md`](scorecard-2027.md) (`python -m auction scorecard`), and the results from `data/2027/sales.csv` and `data/2027/results.json`, built from the iplt20.com `auction/2027/sold`, `unsold` and `teams` feeds. Nothing below was used to change a prediction.

The outcomes and numbers are facts. The **Likely cause** paragraphs are our best explanations, not findings: some can be tested on past auctions, and the rest wait for the IPL 2027 season. They are written to be revisited.

## What the auction can and cannot test

The project makes two kinds of claim:

- **Market claims**: will a player sell, for how much, to whom. The auction settles these now.
- **Value claims**: how many points a player will score, so what he is worth and what to bid (FMV, plans, ceilings). The auction doesn't settle these. Only the IPL 2027 season can, around June 2027. When the market disagrees with the value model, either one could be wrong.

## Scorecard

276 of the 282 frozen players appear in the results (6 withdrew). 67 of them sold. One more sale, Nahid Rana (₹15 Cr), was a player added after the freeze.

| Layer | 2027 result | Comparison | Verdict |
|---|---|---|---|
| Total sales | 70.7 expected | 67 actual | Right |
| P(sold) ranking | AUC 0.58; Brier 0.175 | constant rate: Brier 0.184 | Barely better than knowing the overall sale rate |
| "Likely to sell" chip (p ≥ 0.5) | 6 of 13 sold | | Wrong more often than right |
| Price band (q10–q90) | 87% inside, 0% below, 13% above | target 80/10/10; 2026 backtest pinball 0.213 | Honest and calibrated, as in the backtest (pinball 0.224) |
| Headline price call | median error ×2.8; 31% within ×1.5; 43% within ×2 | just saying "base price": median error ×1.0 | **Worse than the naive answer** |
| Buyer forecast | log loss 2.274; top-3 hit 40% | uniform: 2.303 / 30%; 2026 backtest 2.237 / 45% | Barely better than uniform; same as the backtest |
| Team-level buying share | each team within ~3 points of its forecast share | | Right |
| Tier-1 targets | 2 of 66 tier-1 slots bought by the team they were planned for | | The plans didn't describe the market |

## What went right

1. **The price band was honest.** 87% of prices landed inside the 80% band, and none below it, in line with the 2026 backtest. The band was built to show what players at a given base price have sold for, and it did that.
2. **Aggregates were right.** Expected sales (70.7 against 67) and each team's share of purchases were close. The models are good at the *amount* of activity, not at *which player*.
3. **Accuracy matched the backtest.** Price pinball and buyer log loss in 2027 were about what the frozen 2026 backtest measured. The backtest numbers were real.
4. **The legality engine.** Every team ended inside the rules the engine encodes (25-player and 8-overseas limits, purse), including three teams that finished with under ₹3 Cr left.

## What went wrong, and likely causes

### 1. The headline price call was worse than "base price"

40 of the 67 sales went at base price. The public price call was the larger of the band median and the FMV median. For ₹30 L players that put the median call at 5× base, while the median actual price was 1× base. Meanwhile the five biggest buys (46% of all money spent) were called at a fifth or less of their price: Pathirana ₹5.6 Cr called against ₹28 Cr, Baker ₹5.6 Cr against ₹24 Cr, Joon ₹0.30 Cr against ₹19.75 Cr, Yeswanth ₹1.6 Cr against ₹15.25 Cr.

**Likely cause:** mini-auction prices look bimodal. Most players go at base or close to it, and a handful set off bidding wars. A single central number fits neither group. Taking `max(band median, FMV)` made it worse, because the FMV comes from the points model (see 3), so that model's errors went straight into the headline number. The band was right, but the site led with the point estimate.

### 2. P(sold) barely ranks players

With an AUC of 0.58, the model knew roughly *how many* players would sell but not *which*. Its strongest real signal was base price: 61% of ₹2 Cr players sold, against 20% of ₹30 L players. Seven players at p ≥ 0.5 went unsold, mostly veterans and Indian quicks (Umesh Yadav, Karun Nair, Shivam Mavi, Umran Malik, Kuldeep Sen), while James Coles (p = 0.14) went for ₹7.2 Cr.

**Likely cause:** the features know history and base price but not what a squad is missing. Our best guess is that squad needs drive which players get bought, and the model doesn't represent the retained squads by role. The 2026 backtest had no floor list, so P(sold) was never scored before the auction ("Not evaluable" in `backtest-2026.md`). This was its first real test.

### 3. The value model and the market disagreed completely

Among calibrated players, predicted season points had **no correlation** with whether a player sold (Spearman −0.05), and a slightly *negative* one with the price multiple paid (−0.20). Of the 30 players with the highest predicted points, 10 sold.

**Likely cause 1: the served points predictor measures availability as much as ability.** Its first tier is *last IPL season's total points*. Pathirana played one IPL match in 2026 (8 balls), so his predicted points median was 3.2 and his FMV ₹13 L. But he took 44 T20 wickets in 2024, and he sold for ₹28 Cr. Stokes (₹14 Cr) may be a similar case. The market seems to price ability and assume fitness, while the baseline reads a lost season as no ability. The `HybridModel` candidate (points per appearance × expected matches) was built for exactly this and lost the verdict folds. It would probably have done better on these players, but whether it does better overall needs testing on past auctions.

**Likely cause 2: the optimiser may have amplified the model's errors.** The plans maximise predicted points per rupee, so they go for cheap players the model rates highly. Where the model overrates a player, the optimiser is drawn to him (the optimiser's curse). Pathum Nissanka, Ghazanfar, Atharva Taide and Mohammed Azharuddeen were each a tier-1 target for 9–10 of the 10 teams. All four went **unsold**. Either the market missed four bargains or the model overrated four players. The 2027 season will decide which. Either way, a plan that all ten teams shared and the market passed over did not describe what happened on the day.

**Likely cause 3: teams may not be buying to maximise points.** The money was concentrated: the five biggest buys took 46% of all spending, and 40 of the 67 sales went at base price. One team spent over 90% of its purse on a single player and filled seven slots at ₹30 L. Base-price signings may be bought as squad depth rather than for points, and a points-maximising plan doesn't account for that.

### 4. Players with no data are where the big surprises are

Siddharth Joon (`no_record`, called ₹30 L) went for ₹19.75 Cr, the third-biggest buy. 12 of the 67 sales (₹23.75 Cr) were players the model had no T20 history for.

**Likely cause:** domestic Indian form (Syed Mushtaq Ali, state leagues, trials) isn't in the Cricsheet history the model uses, and it is probably what teams scouted. The sheet said these players were band-only, which was honest. But a band of ₹30 L–₹3.2 Cr can't express "unknown, could go for ₹20 Cr".

### 5. Process: the pre-auction recheck was skipped

The pool recheck planned for 15 Dec never happened. The results show what it would have caught:

- **6 withdrawals**: Fraser-McGurk, Kusal Mendis, Bracewell, Sutherland, Meredith, Wiese.
- **19 late additions**, among them Nahid Rana (sold ₹15 Cr), Conway, Gurbaz, Mayank Agarwal and Taskin Ahmed.
- **Four purses were wrong.** Retained spend fell after the 12 Dec snapshot, so CSK started with ₹6 Cr more than the sheet assumed, PBKS ₹6 Cr more, LSG ₹3.4 Cr more and GT ₹0.3 Cr more. Every ceiling and plan for those teams was built on the wrong purse.

**Cause:** the freeze was treated as final. The only rule was "re-tag if the official pool changes", and nothing checked whether it had.

### 6. The buyer forecast was a team prior, not a player forecast

Player rows were near-identical (Bevon Jacobs and Daryl Mitchell got the same ten probabilities to four decimals). That's why team shares were right and the top-3 hit rate was only 40%. As with P(sold), the model has nothing that describes a team's need for a particular kind of player.

## What carries forward

1. **Lead with the band and the chance of a bidding war, not a single number.** Report P(price > 2× base) next to the band. Drop `max(band, FMV)` as the headline.
2. **Model squad needs.** A per-team, per-role gap feature from retained squads is the missing input for P(sold), the buyer forecast and the "which player" question.
3. **Re-test the hybrid points predictor** against the verdict folds with injury-shortened seasons in view. Add age, which the results feed carries.
4. **Treat no-record players as a separate population** with a wide tail, not a base-price band.
5. **Make the pool and purse recheck a gate.** A script that refetches the feeds and fails if the pool or purses differ from `data/2027/`, run the day before.
6. **Score the value layer after the season.** Points, FMV and ceilings against IPL 2027 results, including whether the four unsold tier-1 favourites would have been bargains.

## Data notes

- Prices in lakh (₹1 Cr = 100 L). No RTM was used.
- "Unsold" covers every listed player who wasn't sold, including any who were never called in the accelerated rounds. This matches how P(sold | shortlisted) was defined.
- One listed player, Aman Bhadoriya, is in the unsold feed but marked `retained` by GT; he is scored as unsold.
- Per-player detail (largest misses, calibration by base price, each team's plans) is in the scorecard.
