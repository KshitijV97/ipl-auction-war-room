# Concepts

Shared domain vocabulary for this project — entities, named processes, and status concepts with project-specific meaning. Seeded with core domain vocabulary, then accretes as ce-compound captures and refreshes learnings; direct edits are fine. Glossary only, not a spec or catch-all.

## Valuation

### Auction pool

Every player available in one auction, whether sold or unsold. Distinct from a squad, which is the roster a buyer assembles from the pool.

### Shortlist

The players published as available for one auction: smaller than the full list of registrations, and the population P(sold) is conditional on. A year's sale outcomes count as P(sold | shortlisted) only after its feed pool has been matched player by player to the dated official list; only matched players are scored, and a shortlisted player who is never called counts as unsold. A year that has not been matched gives P(sold | feed pool) instead. Similar totals between the feed and the list never establish membership.

### Cricsheet id

The player identifier Cricsheet's register assigns to a person, used to attach ball-by-ball match history to an auction-pool player. It is a different namespace from the auction feed's own player identifier; a player has no Cricsheet id when no confident link exists.

### Alternate name

A name Cricsheet's names register records for a person besides their scorecard
name, often the full name (`Cameron Green` for `C Green`). Used to link pool
players whose scorecard initials are shared by another active player.

### Carried link

A Cricsheet id kept from an earlier auction for the same auction-feed player
when no name rule links that player this time. It applies last: a current name
match or a hand-checked override always wins, and a player deliberately left
unlinked stays unlinked.

### Season points

The fantasy points a player scores across one IPL season. Used both as the realised outcome of a past season and as the prediction for a future one.

### No-history prior

The season points assigned when a player has no usable ball-by-ball history or no matched identity: the average of comparable past newcomers with the same role, origin, and base-price band. Its interval comes from the prior group's own spread rather than the matched-player ratio method, and its row is flagged.

### Strength factor

A per-competition multiplier that puts match points on an IPL scale. Estimated from players who appear in both that competition and the IPL, rather than set by hand.

### FMV rate

The median price paid per predicted season point by sold players with history in earlier auctions. Converts predicted season points into lakh.

### Liquidity

Lakh available per open squad slot across the league going into an auction:
the sum of team starting purses divided by the sum of open squad slots. The
served FMV curve scales with it, so a richer auction gets a higher FMV.

### FMV curve

The served map from predicted season points to lakh, FMV = exp(a) * points^b,
times liquidity for the `power_liquidity` form. Chosen from the flat rate and
two power-law forms by a rule fixed before scoring, and stored in
`data/valuation/verdict.json`.

### Baseline

The substitute valuation served when the verdict is not usable: last IPL season's points if the player appeared, otherwise a strength-adjusted career rate times expected matches, otherwise the no-history prior. It carries its own quantiles and its own FMV rate so serving it never mixes the two models.

## Evaluation

### Verdict

The decision that the model is usable only when it beats the baseline's rank correlation in every held-out season. Otherwise the verdict is not usable and the interface serves the baseline.

### Served source

What the interface actually serves, read from the committed verdict: the model
when usable, else a pre-registered alternative that passed the same test,
else the baseline. A test ties the served predictor to the committed report, so
the two cannot drift apart.

### Backtest record

The single committed result of scoring the frozen pipeline on the 2026 auction. It is written once and never regenerated, and its existence is what lets 2026 be used for fitting while evaluation folds still refuse it.

## Allocation

### Squad plan

A team's best set of remaining buys under the auction rules (purse, squad size, overseas slots, minimum-remaining-budget reserve), chosen to maximise predicted season points at each player's expected cost. Money left after the auction counts for nothing in the plan, and players with only a no-history prior are left out of it.

### Filler

A stand-in player in a squad plan, bought at the lowest base price and worth no points. It puts the reserve rule inside the plan: a team that must still reach the minimum squad can always do so with filler, so a plan exists whenever the team can legally finish its squad.

### Bid ceiling

The most a given team should pay for a given player: the lowest of three limits, with the binding one named. The plan limit is the highest price at which buying still leaves a squad plan at least as good as passing. The market cap is the larger of the price band's 90th percentile (the top of what players at his base price have sold for) and the FMV median; the FMV's own 90th percentile is not a price range and is never used. The legal limit is the highest bid the rules allow. Without the market cap, a team whose purse does not bind would have a plan limit equal to its whole purse, because unspent money is worthless to the plan.

### Tier

A team's tier 1 is the calibrated players in its best squad plan, each with a ceiling. Tier 2 is the best plan once every tier 1 target has gone elsewhere, and tier 3 once every tier 1 and tier 2 target has, each with ceilings from its own plan. Every team values players the same way, so tier 1 targets overlap across teams and the later tiers are the backups.

### Band-only ceiling

The bid ceiling of a player whose value is only a no-history prior: the 90th percentile of his price band, or the legal limit if lower. It is marked uncalibrated, and no fair market value sets it.

