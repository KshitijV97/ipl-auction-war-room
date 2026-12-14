# 2027 bid ceilings

Bid ceilings for the 2027 auction (2026-12-16), for each of the 10 teams and each of the 282 listed players, from the pre-auction state. **Untested:** no part of the pipeline that produced this sheet has an independent test, and the 2026 ceiling replay (`reports/ceiling-replay-2026.md`) is a retrospective sanity check. Treat the ceilings as a walk-away guide, not a forecast.

## Inputs

Served through `data/serving/2027.json`, checked against the code, the verdicts and the pinned inputs before fitting. History cutoff 2026-12-16.

| Component | Training years | Predictor |
|---|---|---|
| price | 2023, 2024, 2025, 2026 | PriceBaseline |
| buyer | 2023, 2024, 2025, 2026 | BuyerModel |
| p_sold | 2023, 2024, 2025, 2026 | SoldModel |
| points | 2023, 2024, 2025, 2026 | baseline |
| fmv | 2023, 2024, 2026 | power_liquidity |

FMV curve: `power_liquidity`, a = -4.467908, b = 0.772455.

## How to read a ceiling

A team's ceiling for a player is the lowest of three limits; **Set by** names the one that binds:

- **plan**: the highest price at which buying him still leaves the team's best squad plan (most predicted season points under the auction rules, at expected costs) at least as good as passing;
- **market cap**: the larger of the price band's 90th percentile (the top of what players at his base price have sold for) and the FMV median (the going rate for his predicted points);
- **legal limit**: the highest bid the rules allow, keeping the reserve for the squad's open minimum slots.

Players with no usable history (`thin_history` or `no_record`) have only a role prior for value. They are left out of every plan and get a **band-only** ceiling: the price band's 90th percentile, or the legal limit if lower. It says how far the market has gone for players at that base price, not what he is worth. No FMV sets their ceiling.

A team's **tier 1** is the calibrated players in its best plan, at most one per open slot. Every team values players the same way, so the ten plans overlap and most teams will lose most of their tier 1 targets. **Tier 2** is the best plan once every tier 1 target has gone elsewhere, and **tier 3** once every tier 1 and tier 2 target has, each with ceilings from its own plan. A player in no tier has no ceiling for that team. During the auction, `python -m auction replan` re-solves a team from its current purse and slots and the players still to come.

## Pool

282 players: 182 calibrated, 182 linked, 82 no_record, 18 thin_history.

## Ceilings by team

### CSK

Purse ₹28.05 Cr; squad 19, so 6 open slots (2 overseas); must still buy 0.

Tier 1, the best plan:

| Player | Base | Ceiling | Set by | Plan | Market cap | History | Link |
|---|---:|---:|---|---:|---:|---|---|
| Allah Mohammad Ghazanfar | ₹1.50 Cr | **₹12.00 Cr** | market cap | ₹22.00 Cr | ₹12.00 Cr | linked | override |
| Pathum Nissanka | ₹0.75 Cr | **₹5.80 Cr** | market cap | ₹20.80 Cr | ₹5.80 Cr | linked | alias |
| Nitish Rana | ₹0.50 Cr | **₹4.00 Cr** | market cap | ₹20.20 Cr | ₹4.00 Cr | linked | alias |
| Atharva Taide | ₹0.30 Cr | **₹3.60 Cr** | market cap | ₹19.40 Cr | ₹3.60 Cr | linked | exact |
| Kodimela Himateja | ₹0.30 Cr | **₹3.60 Cr** | market cap | ₹19.00 Cr | ₹3.60 Cr | linked | initial |
| Mohammed Azharuddeen | ₹0.30 Cr | **₹3.40 Cr** | market cap | ₹18.80 Cr | ₹3.40 Cr | linked | exact |

Tier 2, if every tier 1 target goes elsewhere:

| Player | Base | Ceiling | Set by | Plan | Market cap | History | Link |
|---|---:|---:|---|---:|---:|---|---|
| Deepak Chahar | ₹2.00 Cr | **₹17.40 Cr** | market cap | ₹23.20 Cr | ₹17.40 Cr | linked | initial |
| Shai Hope | ₹2.00 Cr | **₹17.40 Cr** | market cap | ₹18.80 Cr | ₹17.40 Cr | linked | alias |
| Paul Walter | ₹0.50 Cr | **₹3.80 Cr** | market cap | ₹19.00 Cr | ₹3.80 Cr | linked | initial |
| Ankit Kumar | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹18.40 Cr | ₹3.20 Cr | linked | exact |
| Yash Dalal | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹22.20 Cr | ₹3.20 Cr | linked | initial |
| Yash Dhull | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹19.20 Cr | ₹3.20 Cr | linked | initial |

Tier 3, if every tier 1 and 2 target goes elsewhere:

| Player | Base | Ceiling | Set by | Plan | Market cap | History | Link |
|---|---:|---:|---|---:|---:|---|---|
| Kusal Mendis | ₹1.00 Cr | **₹8.00 Cr** | market cap | ₹23.40 Cr | ₹8.00 Cr | linked | alias |
| Andries Gous | ₹0.50 Cr | **₹3.80 Cr** | market cap | ₹22.60 Cr | ₹3.80 Cr | linked | initial |
| Ajay Mandal | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹23.00 Cr | ₹3.20 Cr | linked | exact |
| Balasubramaniam Sachin | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹22.80 Cr | ₹3.20 Cr | linked | initial |
| Rohan Kunnummal | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹23.00 Cr | ₹3.20 Cr | linked | exact |
| Vivek Shelar | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹22.60 Cr | ₹3.20 Cr | linked | exact |

Band-only ceilings: 100 uncalibrated players (see the player table).

### DC

Purse ₹39.50 Cr; squad 16, so 9 open slots (4 overseas); must still buy 2.

Tier 1, the best plan:

| Player | Base | Ceiling | Set by | Plan | Market cap | History | Link |
|---|---:|---:|---|---:|---:|---|---|
| Deepak Chahar | ₹2.00 Cr | **₹17.40 Cr** | market cap | ₹27.40 Cr | ₹17.40 Cr | linked | initial |
| Allah Mohammad Ghazanfar | ₹1.50 Cr | **₹12.00 Cr** | market cap | ₹30.40 Cr | ₹12.00 Cr | linked | override |
| Pathum Nissanka | ₹0.75 Cr | **₹5.80 Cr** | market cap | ₹29.20 Cr | ₹5.80 Cr | linked | alias |
| Nitish Rana | ₹0.50 Cr | **₹4.00 Cr** | market cap | ₹28.80 Cr | ₹4.00 Cr | linked | alias |
| Paul Walter | ₹0.50 Cr | **₹3.80 Cr** | market cap | ₹23.20 Cr | ₹3.80 Cr | linked | initial |
| Atharva Taide | ₹0.30 Cr | **₹3.60 Cr** | market cap | ₹27.80 Cr | ₹3.60 Cr | linked | exact |
| Kodimela Himateja | ₹0.30 Cr | **₹3.60 Cr** | market cap | ₹27.60 Cr | ₹3.60 Cr | linked | initial |
| Mohammed Azharuddeen | ₹0.30 Cr | **₹3.40 Cr** | market cap | ₹27.20 Cr | ₹3.40 Cr | linked | exact |
| Yash Dalal | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹27.20 Cr | ₹3.20 Cr | linked | initial |

Tier 2, if every tier 1 target goes elsewhere:

| Player | Base | Ceiling | Set by | Plan | Market cap | History | Link |
|---|---:|---:|---|---:|---:|---|---|
| Shai Hope | ₹2.00 Cr | **₹17.40 Cr** | market cap | ₹31.20 Cr | ₹17.40 Cr | linked | alias |
| Kusal Mendis | ₹1.00 Cr | **₹8.00 Cr** | market cap | ₹29.00 Cr | ₹8.00 Cr | linked | alias |
| Ottneil Baartman | ₹1.00 Cr | **₹8.00 Cr** | market cap | ₹28.20 Cr | ₹8.00 Cr | linked | initial |
| Andries Gous | ₹0.50 Cr | **₹3.80 Cr** | market cap | ₹28.00 Cr | ₹3.80 Cr | linked | initial |
| Ajay Mandal | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹28.40 Cr | ₹3.20 Cr | linked | exact |
| Ankit Kumar | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹28.60 Cr | ₹3.20 Cr | linked | exact |
| Balasubramaniam Sachin | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹28.00 Cr | ₹3.20 Cr | linked | initial |
| Rohan Kunnummal | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹28.40 Cr | ₹3.20 Cr | linked | exact |
| Yash Dhull | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹31.20 Cr | ₹3.20 Cr | linked | initial |

Tier 3, if every tier 1 and 2 target goes elsewhere:

| Player | Base | Ceiling | Set by | Plan | Market cap | History | Link |
|---|---:|---:|---|---:|---:|---|---|
| Avesh Khan | ₹2.00 Cr | **₹17.40 Cr** | market cap | ₹25.80 Cr | ₹17.40 Cr | linked | exact |
| Daryl Mitchell | ₹2.00 Cr | **₹17.40 Cr** | market cap | ₹29.00 Cr | ₹17.40 Cr | linked | alias |
| Sonny Baker | ₹2.00 Cr | **₹17.40 Cr** | market cap | ₹28.60 Cr | ₹17.40 Cr | linked | initial |
| Connor Esterhuizen | ₹0.75 Cr | **₹5.80 Cr** | market cap | ₹26.00 Cr | ₹5.80 Cr | linked | alias |
| M Nidheesh | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹21.60 Cr | ₹3.20 Cr | linked | initial |
| Naman Tiwari | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹21.60 Cr | ₹3.20 Cr | linked | carried |
| Vidwath Kaverappa | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹25.80 Cr | ₹3.20 Cr | linked | initial |
| Vivek Shelar | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹25.80 Cr | ₹3.20 Cr | linked | exact |
| Mahipal Lomror | ₹0.40 Cr | **₹3.00 Cr** | market cap | ₹26.20 Cr | ₹3.00 Cr | linked | initial |

Band-only ceilings: 100 uncalibrated players (see the player table).

### GT

Purse ₹8.75 Cr; squad 22, so 3 open slots (2 overseas); must still buy 0.

Tier 1, the best plan:

| Player | Base | Ceiling | Set by | Plan | Market cap | History | Link |
|---|---:|---:|---|---:|---:|---|---|
| Allah Mohammad Ghazanfar | ₹1.50 Cr | **₹6.00 Cr** | plan | ₹6.00 Cr | ₹12.00 Cr | linked | override |
| Pathum Nissanka | ₹0.75 Cr | **₹5.00 Cr** | plan | ₹5.00 Cr | ₹5.80 Cr | linked | alias |
| Nitish Rana | ₹0.50 Cr | **₹4.00 Cr** | market cap | ₹4.20 Cr | ₹4.00 Cr | linked | alias |

Tier 2, if every tier 1 target goes elsewhere:

| Player | Base | Ceiling | Set by | Plan | Market cap | History | Link |
|---|---:|---:|---|---:|---:|---|---|
| Atharva Taide | ₹0.30 Cr | **₹3.60 Cr** | market cap | ₹6.80 Cr | ₹3.60 Cr | linked | exact |
| Kodimela Himateja | ₹0.30 Cr | **₹3.60 Cr** | market cap | ₹6.40 Cr | ₹3.60 Cr | linked | initial |
| Mohammed Azharuddeen | ₹0.30 Cr | **₹3.40 Cr** | market cap | ₹6.00 Cr | ₹3.40 Cr | linked | exact |

Tier 3, if every tier 1 and 2 target goes elsewhere:

| Player | Base | Ceiling | Set by | Plan | Market cap | History | Link |
|---|---:|---:|---|---:|---:|---|---|
| Deepak Chahar | ₹2.00 Cr | **₹6.80 Cr** | plan | ₹6.80 Cr | ₹17.40 Cr | linked | initial |
| Yash Dalal | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹6.60 Cr | ₹3.20 Cr | linked | initial |
| Paul Walter | ₹0.50 Cr | **₹2.60 Cr** | plan | ₹2.60 Cr | ₹3.80 Cr | linked | initial |

Band-only ceilings: 100 uncalibrated players (see the player table).

### KKR

Purse ₹41.65 Cr; squad 17, so 8 open slots (3 overseas); must still buy 1.

Tier 1, the best plan:

| Player | Base | Ceiling | Set by | Plan | Market cap | History | Link |
|---|---:|---:|---|---:|---:|---|---|
| Deepak Chahar | ₹2.00 Cr | **₹17.40 Cr** | market cap | ₹30.40 Cr | ₹17.40 Cr | linked | initial |
| Allah Mohammad Ghazanfar | ₹1.50 Cr | **₹12.00 Cr** | market cap | ₹33.60 Cr | ₹12.00 Cr | linked | override |
| Pathum Nissanka | ₹0.75 Cr | **₹5.80 Cr** | market cap | ₹32.40 Cr | ₹5.80 Cr | linked | alias |
| Nitish Rana | ₹0.50 Cr | **₹4.00 Cr** | market cap | ₹31.80 Cr | ₹4.00 Cr | linked | alias |
| Atharva Taide | ₹0.30 Cr | **₹3.60 Cr** | market cap | ₹31.00 Cr | ₹3.60 Cr | linked | exact |
| Kodimela Himateja | ₹0.30 Cr | **₹3.60 Cr** | market cap | ₹30.80 Cr | ₹3.60 Cr | linked | initial |
| Mohammed Azharuddeen | ₹0.30 Cr | **₹3.40 Cr** | market cap | ₹30.40 Cr | ₹3.40 Cr | linked | exact |
| Yash Dalal | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹30.40 Cr | ₹3.20 Cr | linked | initial |

Tier 2, if every tier 1 target goes elsewhere:

| Player | Base | Ceiling | Set by | Plan | Market cap | History | Link |
|---|---:|---:|---|---:|---:|---|---|
| Shai Hope | ₹2.00 Cr | **₹17.40 Cr** | market cap | ₹34.60 Cr | ₹17.40 Cr | linked | alias |
| Kusal Mendis | ₹1.00 Cr | **₹8.00 Cr** | market cap | ₹31.80 Cr | ₹8.00 Cr | linked | alias |
| Paul Walter | ₹0.50 Cr | **₹3.80 Cr** | market cap | ₹34.20 Cr | ₹3.80 Cr | linked | initial |
| Ajay Mandal | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹31.20 Cr | ₹3.20 Cr | linked | exact |
| Ankit Kumar | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹34.20 Cr | ₹3.20 Cr | linked | exact |
| Balasubramaniam Sachin | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹31.20 Cr | ₹3.20 Cr | linked | initial |
| Rohan Kunnummal | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹34.20 Cr | ₹3.20 Cr | linked | exact |
| Yash Dhull | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹34.80 Cr | ₹3.20 Cr | linked | initial |

Tier 3, if every tier 1 and 2 target goes elsewhere:

| Player | Base | Ceiling | Set by | Plan | Market cap | History | Link |
|---|---:|---:|---|---:|---:|---|---|
| Avesh Khan | ₹2.00 Cr | **₹17.40 Cr** | market cap | ₹34.40 Cr | ₹17.40 Cr | linked | exact |
| Ottneil Baartman | ₹1.00 Cr | **₹8.00 Cr** | market cap | ₹35.00 Cr | ₹8.00 Cr | linked | initial |
| Connor Esterhuizen | ₹0.75 Cr | **₹5.80 Cr** | market cap | ₹30.40 Cr | ₹5.80 Cr | linked | alias |
| Andries Gous | ₹0.50 Cr | **₹3.80 Cr** | market cap | ₹34.60 Cr | ₹3.80 Cr | linked | initial |
| M Nidheesh | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹30.20 Cr | ₹3.20 Cr | linked | initial |
| Vidwath Kaverappa | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹34.40 Cr | ₹3.20 Cr | linked | initial |
| Vivek Shelar | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹34.40 Cr | ₹3.20 Cr | linked | exact |
| Mahipal Lomror | ₹0.40 Cr | **₹3.00 Cr** | market cap | ₹34.80 Cr | ₹3.00 Cr | linked | initial |

Band-only ceilings: 100 uncalibrated players (see the player table).

### LSG

Purse ₹47.45 Cr; squad 18, so 7 open slots (3 overseas); must still buy 0.

Tier 1, the best plan:

| Player | Base | Ceiling | Set by | Plan | Market cap | History | Link |
|---|---:|---:|---|---:|---:|---|---|
| Allah Mohammad Ghazanfar | ₹1.50 Cr | **₹12.00 Cr** | market cap | ₹40.40 Cr | ₹12.00 Cr | linked | override |
| Pathum Nissanka | ₹0.75 Cr | **₹5.80 Cr** | market cap | ₹39.20 Cr | ₹5.80 Cr | linked | alias |
| Nitish Rana | ₹0.50 Cr | **₹4.00 Cr** | market cap | ₹38.80 Cr | ₹4.00 Cr | linked | alias |
| Atharva Taide | ₹0.30 Cr | **₹3.60 Cr** | market cap | ₹37.80 Cr | ₹3.60 Cr | linked | exact |
| Kodimela Himateja | ₹0.30 Cr | **₹3.60 Cr** | market cap | ₹37.60 Cr | ₹3.60 Cr | linked | initial |
| Mohammed Azharuddeen | ₹0.30 Cr | **₹3.40 Cr** | market cap | ₹37.20 Cr | ₹3.40 Cr | linked | exact |
| Yash Dalal | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹37.20 Cr | ₹3.20 Cr | linked | initial |

Tier 2, if every tier 1 target goes elsewhere:

| Player | Base | Ceiling | Set by | Plan | Market cap | History | Link |
|---|---:|---:|---|---:|---:|---|---|
| Deepak Chahar | ₹2.00 Cr | **₹17.40 Cr** | market cap | ₹41.40 Cr | ₹17.40 Cr | linked | initial |
| Shai Hope | ₹2.00 Cr | **₹17.40 Cr** | market cap | ₹37.40 Cr | ₹17.40 Cr | linked | alias |
| Kusal Mendis | ₹1.00 Cr | **₹8.00 Cr** | market cap | ₹34.40 Cr | ₹8.00 Cr | linked | alias |
| Paul Walter | ₹0.50 Cr | **₹3.80 Cr** | market cap | ₹37.20 Cr | ₹3.80 Cr | linked | initial |
| Ankit Kumar | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹34.80 Cr | ₹3.20 Cr | linked | exact |
| Rohan Kunnummal | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹34.00 Cr | ₹3.20 Cr | linked | exact |
| Yash Dhull | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹37.40 Cr | ₹3.20 Cr | linked | initial |

Tier 3, if every tier 1 and 2 target goes elsewhere:

| Player | Base | Ceiling | Set by | Plan | Market cap | History | Link |
|---|---:|---:|---|---:|---:|---|---|
| Ottneil Baartman | ₹1.00 Cr | **₹8.00 Cr** | market cap | ₹41.80 Cr | ₹8.00 Cr | linked | initial |
| Connor Esterhuizen | ₹0.75 Cr | **₹5.80 Cr** | market cap | ₹41.40 Cr | ₹5.80 Cr | linked | alias |
| Andries Gous | ₹0.50 Cr | **₹3.80 Cr** | market cap | ₹41.20 Cr | ₹3.80 Cr | linked | initial |
| Ajay Mandal | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹41.60 Cr | ₹3.20 Cr | linked | exact |
| Balasubramaniam Sachin | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹41.40 Cr | ₹3.20 Cr | linked | initial |
| Vivek Shelar | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹41.20 Cr | ₹3.20 Cr | linked | exact |
| Mahipal Lomror | ₹0.40 Cr | **₹3.00 Cr** | market cap | ₹41.20 Cr | ₹3.00 Cr | linked | initial |

Band-only ceilings: 100 uncalibrated players (see the player table).

### MI

Purse ₹30.25 Cr; squad 16, so 9 open slots (2 overseas); must still buy 2.

Tier 1, the best plan:

| Player | Base | Ceiling | Set by | Plan | Market cap | History | Link |
|---|---:|---:|---|---:|---:|---|---|
| Deepak Chahar | ₹2.00 Cr | **₹17.40 Cr** | market cap | ₹18.00 Cr | ₹17.40 Cr | linked | initial |
| Allah Mohammad Ghazanfar | ₹1.50 Cr | **₹12.00 Cr** | market cap | ₹20.60 Cr | ₹12.00 Cr | linked | override |
| Pathum Nissanka | ₹0.75 Cr | **₹5.80 Cr** | market cap | ₹19.60 Cr | ₹5.80 Cr | linked | alias |
| Nitish Rana | ₹0.50 Cr | **₹4.00 Cr** | market cap | ₹19.40 Cr | ₹4.00 Cr | linked | alias |
| Atharva Taide | ₹0.30 Cr | **₹3.60 Cr** | market cap | ₹18.40 Cr | ₹3.60 Cr | linked | exact |
| Kodimela Himateja | ₹0.30 Cr | **₹3.60 Cr** | market cap | ₹18.00 Cr | ₹3.60 Cr | linked | initial |
| Mohammed Azharuddeen | ₹0.30 Cr | **₹3.40 Cr** | market cap | ₹17.80 Cr | ₹3.40 Cr | linked | exact |
| Yash Dalal | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹17.80 Cr | ₹3.20 Cr | linked | initial |
| Yash Dhull | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹14.00 Cr | ₹3.20 Cr | linked | initial |

Tier 2, if every tier 1 target goes elsewhere:

| Player | Base | Ceiling | Set by | Plan | Market cap | History | Link |
|---|---:|---:|---|---:|---:|---|---|
| Shai Hope | ₹2.00 Cr | **₹17.40 Cr** | market cap | ₹22.00 Cr | ₹17.40 Cr | linked | alias |
| Paul Walter | ₹0.50 Cr | **₹3.80 Cr** | market cap | ₹22.20 Cr | ₹3.80 Cr | linked | initial |
| Ajay Mandal | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹22.00 Cr | ₹3.20 Cr | linked | exact |
| Ankit Kumar | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹22.80 Cr | ₹3.20 Cr | linked | exact |
| Balasubramaniam Sachin | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹22.00 Cr | ₹3.20 Cr | linked | initial |
| Rohan Kunnummal | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹22.80 Cr | ₹3.20 Cr | linked | exact |
| Vidwath Kaverappa | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹19.20 Cr | ₹3.20 Cr | linked | initial |
| Vivek Shelar | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹21.40 Cr | ₹3.20 Cr | linked | exact |
| Mahipal Lomror | ₹0.40 Cr | **₹3.00 Cr** | market cap | ₹21.80 Cr | ₹3.00 Cr | linked | initial |

Tier 3, if every tier 1 and 2 target goes elsewhere:

| Player | Base | Ceiling | Set by | Plan | Market cap | History | Link |
|---|---:|---:|---|---:|---:|---|---|
| Avesh Khan | ₹2.00 Cr | **₹17.40 Cr** | market cap | ₹23.20 Cr | ₹17.40 Cr | linked | exact |
| Kusal Mendis | ₹1.00 Cr | **₹8.00 Cr** | market cap | ₹19.60 Cr | ₹8.00 Cr | linked | alias |
| Andries Gous | ₹0.50 Cr | **₹3.80 Cr** | market cap | ₹18.60 Cr | ₹3.80 Cr | linked | initial |
| Ashwin Hebbar | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹18.60 Cr | ₹3.20 Cr | linked | exact |
| Bipin Saurabh | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹18.40 Cr | ₹3.20 Cr | linked | exact |
| M Nidheesh | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹19.00 Cr | ₹3.20 Cr | linked | initial |
| Naman Tiwari | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹19.00 Cr | ₹3.20 Cr | linked | carried |
| Pukhraj Mann | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹18.80 Cr | ₹3.20 Cr | linked | exact |
| Vihaan Malhotra | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹19.00 Cr | ₹3.20 Cr | linked | initial |

Band-only ceilings: 100 uncalibrated players (see the player table).

### PBKS

Purse ₹18.60 Cr; squad 19, so 6 open slots (2 overseas); must still buy 0.

Tier 1, the best plan:

| Player | Base | Ceiling | Set by | Plan | Market cap | History | Link |
|---|---:|---:|---|---:|---:|---|---|
| Allah Mohammad Ghazanfar | ₹1.50 Cr | **₹12.00 Cr** | market cap | ₹12.40 Cr | ₹12.00 Cr | linked | override |
| Pathum Nissanka | ₹0.75 Cr | **₹5.80 Cr** | market cap | ₹11.40 Cr | ₹5.80 Cr | linked | alias |
| Nitish Rana | ₹0.50 Cr | **₹4.00 Cr** | market cap | ₹10.80 Cr | ₹4.00 Cr | linked | alias |
| Atharva Taide | ₹0.30 Cr | **₹3.60 Cr** | market cap | ₹10.00 Cr | ₹3.60 Cr | linked | exact |
| Kodimela Himateja | ₹0.30 Cr | **₹3.60 Cr** | market cap | ₹9.60 Cr | ₹3.60 Cr | linked | initial |
| Mohammed Azharuddeen | ₹0.30 Cr | **₹3.40 Cr** | market cap | ₹9.40 Cr | ₹3.40 Cr | linked | exact |

Tier 2, if every tier 1 target goes elsewhere:

| Player | Base | Ceiling | Set by | Plan | Market cap | History | Link |
|---|---:|---:|---|---:|---:|---|---|
| Deepak Chahar | ₹2.00 Cr | **₹13.60 Cr** | plan | ₹13.60 Cr | ₹17.40 Cr | linked | initial |
| Shai Hope | ₹2.00 Cr | **₹9.40 Cr** | plan | ₹9.40 Cr | ₹17.40 Cr | linked | alias |
| Paul Walter | ₹0.50 Cr | **₹3.80 Cr** | market cap | ₹9.40 Cr | ₹3.80 Cr | linked | initial |
| Ankit Kumar | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹9.00 Cr | ₹3.20 Cr | linked | exact |
| Yash Dalal | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹12.80 Cr | ₹3.20 Cr | linked | initial |
| Yash Dhull | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹9.80 Cr | ₹3.20 Cr | linked | initial |

Tier 3, if every tier 1 and 2 target goes elsewhere:

| Player | Base | Ceiling | Set by | Plan | Market cap | History | Link |
|---|---:|---:|---|---:|---:|---|---|
| Kusal Mendis | ₹1.00 Cr | **₹8.00 Cr** | market cap | ₹14.00 Cr | ₹8.00 Cr | linked | alias |
| Andries Gous | ₹0.50 Cr | **₹3.80 Cr** | market cap | ₹13.00 Cr | ₹3.80 Cr | linked | initial |
| Ajay Mandal | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹13.40 Cr | ₹3.20 Cr | linked | exact |
| Balasubramaniam Sachin | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹13.40 Cr | ₹3.20 Cr | linked | initial |
| Rohan Kunnummal | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹13.60 Cr | ₹3.20 Cr | linked | exact |
| Vivek Shelar | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹13.20 Cr | ₹3.20 Cr | linked | exact |

Band-only ceilings: 100 uncalibrated players (see the player table).

### RR

Purse ₹27.05 Cr; squad 19, so 6 open slots (3 overseas); must still buy 0.

Tier 1, the best plan:

| Player | Base | Ceiling | Set by | Plan | Market cap | History | Link |
|---|---:|---:|---|---:|---:|---|---|
| Allah Mohammad Ghazanfar | ₹1.50 Cr | **₹12.00 Cr** | market cap | ₹21.20 Cr | ₹12.00 Cr | linked | override |
| Pathum Nissanka | ₹0.75 Cr | **₹5.80 Cr** | market cap | ₹20.00 Cr | ₹5.80 Cr | linked | alias |
| Nitish Rana | ₹0.50 Cr | **₹4.00 Cr** | market cap | ₹19.60 Cr | ₹4.00 Cr | linked | alias |
| Atharva Taide | ₹0.30 Cr | **₹3.60 Cr** | market cap | ₹18.40 Cr | ₹3.60 Cr | linked | exact |
| Kodimela Himateja | ₹0.30 Cr | **₹3.60 Cr** | market cap | ₹18.20 Cr | ₹3.60 Cr | linked | initial |
| Mohammed Azharuddeen | ₹0.30 Cr | **₹3.40 Cr** | market cap | ₹17.80 Cr | ₹3.40 Cr | linked | exact |

Tier 2, if every tier 1 target goes elsewhere:

| Player | Base | Ceiling | Set by | Plan | Market cap | History | Link |
|---|---:|---:|---|---:|---:|---|---|
| Deepak Chahar | ₹2.00 Cr | **₹17.40 Cr** | market cap | ₹22.00 Cr | ₹17.40 Cr | linked | initial |
| Shai Hope | ₹2.00 Cr | **₹17.40 Cr** | market cap | ₹17.80 Cr | ₹17.40 Cr | linked | alias |
| Paul Walter | ₹0.50 Cr | **₹3.80 Cr** | market cap | ₹18.00 Cr | ₹3.80 Cr | linked | initial |
| Ankit Kumar | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹15.20 Cr | ₹3.20 Cr | linked | exact |
| Yash Dalal | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹18.60 Cr | ₹3.20 Cr | linked | initial |
| Yash Dhull | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹18.20 Cr | ₹3.20 Cr | linked | initial |

Tier 3, if every tier 1 and 2 target goes elsewhere:

| Player | Base | Ceiling | Set by | Plan | Market cap | History | Link |
|---|---:|---:|---|---:|---:|---|---|
| Kusal Mendis | ₹1.00 Cr | **₹8.00 Cr** | market cap | ₹22.40 Cr | ₹8.00 Cr | linked | alias |
| Ottneil Baartman | ₹1.00 Cr | **₹8.00 Cr** | market cap | ₹21.60 Cr | ₹8.00 Cr | linked | initial |
| Andries Gous | ₹0.50 Cr | **₹3.80 Cr** | market cap | ₹21.60 Cr | ₹3.80 Cr | linked | initial |
| Ajay Mandal | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹21.80 Cr | ₹3.20 Cr | linked | exact |
| Balasubramaniam Sachin | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹21.60 Cr | ₹3.20 Cr | linked | initial |
| Rohan Kunnummal | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹22.00 Cr | ₹3.20 Cr | linked | exact |

Band-only ceilings: 100 uncalibrated players (see the player table).

### RCB

Purse ₹14.15 Cr; squad 20, so 5 open slots (1 overseas); must still buy 0.

Tier 1, the best plan:

| Player | Base | Ceiling | Set by | Plan | Market cap | History | Link |
|---|---:|---:|---|---:|---:|---|---|
| Allah Mohammad Ghazanfar | ₹1.50 Cr | **₹8.40 Cr** | plan | ₹8.40 Cr | ₹12.00 Cr | linked | override |
| Nitish Rana | ₹0.50 Cr | **₹4.00 Cr** | market cap | ₹9.20 Cr | ₹4.00 Cr | linked | alias |
| Atharva Taide | ₹0.30 Cr | **₹3.60 Cr** | market cap | ₹8.20 Cr | ₹3.60 Cr | linked | exact |
| Kodimela Himateja | ₹0.30 Cr | **₹3.60 Cr** | market cap | ₹8.00 Cr | ₹3.60 Cr | linked | initial |
| Mohammed Azharuddeen | ₹0.30 Cr | **₹3.40 Cr** | market cap | ₹7.60 Cr | ₹3.40 Cr | linked | exact |

Tier 2, if every tier 1 target goes elsewhere:

| Player | Base | Ceiling | Set by | Plan | Market cap | History | Link |
|---|---:|---:|---|---:|---:|---|---|
| Deepak Chahar | ₹2.00 Cr | **₹9.40 Cr** | plan | ₹9.40 Cr | ₹17.40 Cr | linked | initial |
| Pathum Nissanka | ₹0.75 Cr | **₹5.80 Cr** | market cap | ₹10.40 Cr | ₹5.80 Cr | linked | alias |
| Ankit Kumar | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹5.20 Cr | ₹3.20 Cr | linked | exact |
| Yash Dalal | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹9.00 Cr | ₹3.20 Cr | linked | initial |
| Yash Dhull | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹5.40 Cr | ₹3.20 Cr | linked | initial |

Tier 3, if every tier 1 and 2 target goes elsewhere:

| Player | Base | Ceiling | Set by | Plan | Market cap | History | Link |
|---|---:|---:|---|---:|---:|---|---|
| Paul Walter | ₹0.50 Cr | **₹3.80 Cr** | market cap | ₹10.20 Cr | ₹3.80 Cr | linked | initial |
| Ajay Mandal | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹10.40 Cr | ₹3.20 Cr | linked | exact |
| Balasubramaniam Sachin | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹10.20 Cr | ₹3.20 Cr | linked | initial |
| Rohan Kunnummal | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹10.40 Cr | ₹3.20 Cr | linked | exact |
| Vivek Shelar | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹10.00 Cr | ₹3.20 Cr | linked | exact |

Band-only ceilings: 100 uncalibrated players (see the player table).

### SRH

Purse ₹40.15 Cr; squad 18, so 7 open slots (3 overseas); must still buy 0.

Tier 1, the best plan:

| Player | Base | Ceiling | Set by | Plan | Market cap | History | Link |
|---|---:|---:|---|---:|---:|---|---|
| Allah Mohammad Ghazanfar | ₹1.50 Cr | **₹12.00 Cr** | market cap | ₹33.00 Cr | ₹12.00 Cr | linked | override |
| Pathum Nissanka | ₹0.75 Cr | **₹5.80 Cr** | market cap | ₹32.00 Cr | ₹5.80 Cr | linked | alias |
| Nitish Rana | ₹0.50 Cr | **₹4.00 Cr** | market cap | ₹31.60 Cr | ₹4.00 Cr | linked | alias |
| Atharva Taide | ₹0.30 Cr | **₹3.60 Cr** | market cap | ₹30.60 Cr | ₹3.60 Cr | linked | exact |
| Kodimela Himateja | ₹0.30 Cr | **₹3.60 Cr** | market cap | ₹30.20 Cr | ₹3.60 Cr | linked | initial |
| Mohammed Azharuddeen | ₹0.30 Cr | **₹3.40 Cr** | market cap | ₹30.00 Cr | ₹3.40 Cr | linked | exact |
| Yash Dalal | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹29.80 Cr | ₹3.20 Cr | linked | initial |

Tier 2, if every tier 1 target goes elsewhere:

| Player | Base | Ceiling | Set by | Plan | Market cap | History | Link |
|---|---:|---:|---|---:|---:|---|---|
| Deepak Chahar | ₹2.00 Cr | **₹17.40 Cr** | market cap | ₹34.00 Cr | ₹17.40 Cr | linked | initial |
| Shai Hope | ₹2.00 Cr | **₹17.40 Cr** | market cap | ₹30.00 Cr | ₹17.40 Cr | linked | alias |
| Kusal Mendis | ₹1.00 Cr | **₹8.00 Cr** | market cap | ₹27.20 Cr | ₹8.00 Cr | linked | alias |
| Paul Walter | ₹0.50 Cr | **₹3.80 Cr** | market cap | ₹30.00 Cr | ₹3.80 Cr | linked | initial |
| Ankit Kumar | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹27.40 Cr | ₹3.20 Cr | linked | exact |
| Rohan Kunnummal | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹26.60 Cr | ₹3.20 Cr | linked | exact |
| Yash Dhull | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹30.20 Cr | ₹3.20 Cr | linked | initial |

Tier 3, if every tier 1 and 2 target goes elsewhere:

| Player | Base | Ceiling | Set by | Plan | Market cap | History | Link |
|---|---:|---:|---|---:|---:|---|---|
| Ottneil Baartman | ₹1.00 Cr | **₹8.00 Cr** | market cap | ₹34.40 Cr | ₹8.00 Cr | linked | initial |
| Connor Esterhuizen | ₹0.75 Cr | **₹5.80 Cr** | market cap | ₹34.00 Cr | ₹5.80 Cr | linked | alias |
| Andries Gous | ₹0.50 Cr | **₹3.80 Cr** | market cap | ₹34.00 Cr | ₹3.80 Cr | linked | initial |
| Ajay Mandal | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹34.20 Cr | ₹3.20 Cr | linked | exact |
| Balasubramaniam Sachin | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹34.00 Cr | ₹3.20 Cr | linked | initial |
| Vivek Shelar | ₹0.30 Cr | **₹3.20 Cr** | market cap | ₹33.80 Cr | ₹3.20 Cr | linked | exact |
| Mahipal Lomror | ₹0.40 Cr | **₹3.00 Cr** | market cap | ₹33.80 Cr | ₹3.00 Cr | linked | initial |

Band-only ceilings: 100 uncalibrated players (see the player table).

## Players

In published list order. Season points and FMV are 10th / 50th / 90th percentiles; the price band is given a sale. FMV is not shown where it is a role prior. The band-only ceiling is before each team's legal limit.

| # | Player | Base | O/S | Role | History | Link | Points | FMV (L) | Band (L) | P(sold) | Band-only ceiling |
|---:|---|---:|---|---|---|---|---|---|---|---:|---:|
| 1 | Bevon Jacobs | ₹2.00 Cr | yes | Batter | linked | initial | 0 / 120 / 505 | 0 / 208 / 629 | 200 / 575 / 1760 | 0.55 |  |
| 2 | Daryl Mitchell | ₹2.00 Cr | yes | Batter | linked | alias | 0 / 164 / 687 | 0 / 264 / 798 | 200 / 575 / 1760 | 0.55 |  |
| 3 | Jake Fraser-McGurk | ₹2.00 Cr | yes | Batter | linked | alias | 0 / 128 / 535 | 0 / 218 / 659 | 200 / 575 / 1760 | 0.55 |  |
| 4 | Karun Nair | ₹0.75 Cr |  | Batter | linked | alias | 0 / 21 / 90 | 0 / 55 / 166 | 75 / 75 / 600 | 0.59 |  |
| 5 | Pathum Nissanka | ₹0.75 Cr | yes | Batter | linked | alias | 0 / 352 / 1478 | 0 / 477 / 1443 | 75 / 75 / 600 | 0.24 |  |
| 6 | Shimron Hetmyer | ₹2.00 Cr | yes | Batter | linked | initial | 0 / 130 / 544 | 0 / 220 / 666 | 200 / 575 / 1760 | 0.55 |  |
| 7 | Sineth Jayawardena | ₹0.75 Cr | yes | Batter | linked | exact | 0 / 103 / 434 | 0 / 185 / 560 | 75 / 75 / 600 | 0.24 |  |
| 8 | Ben Stokes | ₹2.00 Cr | yes | All-Rounder | linked | carried | 0 / 52 / 216 | 0 / 108 / 327 | 200 / 575 / 1760 | 0.39 |  |
| 9 | Deepak Hooda | ₹0.75 Cr |  | All-Rounder | linked | initial | 0 / 45 / 188 | 0 / 97 / 293 | 75 / 75 / 600 | 0.43 |  |
| 10 | Dian Forrester | ₹0.75 Cr | yes | All-Rounder | linked | initial | 0 / 87 / 363 | 0 / 161 / 488 | 75 / 75 / 600 | 0.14 |  |
| 11 | Duan Jansen | ₹1.00 Cr | yes | All-Rounder | linked | override | 0 / 144 / 605 | 0 / 239 / 724 | 100 / 100 / 800 | 0.19 |  |
| 12 | Nathan Smith | ₹1.00 Cr | yes | All-Rounder | linked | initial | 0 / 58 / 245 | 0 / 119 / 360 | 100 / 100 / 800 | 0.19 |  |
| 13 | Rachin Ravindra | ₹2.00 Cr | yes | All-Rounder | linked | alias | 0 / 117 / 489 | 0 / 203 / 614 | 200 / 575 / 1760 | 0.39 |  |
| 14 | Shamar Springer | ₹0.75 Cr | yes | All-Rounder | linked | initial | 0 / 83 / 349 | 0 / 156 / 473 | 75 / 75 / 600 | 0.14 |  |
| 15 | Wanindu Hasaranga | ₹2.00 Cr | yes | All-Rounder | linked | alias | 0 / 119 / 498 | 0 / 206 / 623 | 200 / 575 / 1760 | 0.39 |  |
| 16 | Connor Esterhuizen | ₹0.75 Cr | yes | Wicketkeeper | linked | alias | 0 / 167 / 699 | 0 / 267 / 809 | 75 / 75 / 600 | 0.17 |  |
| 17 | Kusal Mendis | ₹1.00 Cr | yes | Wicketkeeper | linked | alias | 0 / 196 / 821 | 0 / 303 / 916 | 100 / 100 / 800 | 0.24 |  |
| 18 | Rahul Tripathi | ₹0.75 Cr |  | Wicketkeeper | linked | initial | 0 / 121 / 509 | 0 / 209 / 633 | 75 / 75 / 600 | 0.50 |  |
| 19 | Shai Hope | ₹2.00 Cr | yes | Wicketkeeper | linked | alias | 0 / 199 / 834 | 0 / 307 / 928 | 200 / 575 / 1760 | 0.45 |  |
| 20 | Akash Deep | ₹1.00 Cr |  | Bowler | linked | exact | 0 / 57 / 240 | 0 / 117 / 355 | 100 / 100 / 800 | 0.63 |  |
| 21 | Anrich Nortje | ₹2.00 Cr | yes | Bowler | linked | alias | 0 / 2 / 7 | 0 / 7 / 22 | 200 / 575 / 1760 | 0.49 |  |
| 22 | Avesh Khan | ₹2.00 Cr |  | Bowler | linked | exact | 0 / 160 / 670 | 0 / 259 / 783 | 200 / 575 / 1760 | 0.82 |  |
| 23 | Deepak Chahar | ₹2.00 Cr |  | Bowler | linked | initial | 0 / 221 / 927 | 0 / 333 / 1006 | 200 / 575 / 1760 | 0.82 |  |
| 24 | Jaydev Unadkat | ₹1.00 Cr |  | Bowler | linked | alias | 0 / 116 / 487 | 0 / 202 / 612 | 100 / 100 / 800 | 0.63 |  |
| 25 | Matheesha Pathirana | ₹2.00 Cr | yes | Bowler | linked | initial | 0 / 3 / 13 | 0 / 13 / 38 | 200 / 575 / 1760 | 0.49 |  |
| 26 | Trent Boult | ₹2.00 Cr | yes | Bowler | linked | alias | 0 / 67 / 280 | 0 / 132 / 399 | 200 / 575 / 1760 | 0.49 |  |
| 27 | Tushar Deshpande | ₹1.00 Cr |  | Bowler | linked | initial | 0 / 127 / 534 | 0 / 217 / 657 | 100 / 100 / 800 | 0.63 |  |
| 28 | Allah Mohammad Ghazanfar | ₹1.50 Cr | yes | Bowler | linked | override | 0 / 354 / 1484 | 0 / 478 / 1448 | 150 / 150 / 1200 | 0.39 |  |
| 29 | Arab Gul | ₹0.75 Cr | yes | Bowler | linked | exact | 0 / 66 / 275 | 0 / 130 / 394 | 75 / 75 / 600 | 0.19 |  |
| 30 | Maheesh Theekshana | ₹1.00 Cr | yes | Bowler | linked | initial | 0 / 111 / 466 | 0 / 195 / 591 | 100 / 100 / 800 | 0.26 |  |
| 31 | Mujeeb Ur Rahman | ₹2.00 Cr | yes | Bowler | linked | exact | 0 / 106 / 444 | 0 / 188 / 570 | 200 / 575 / 1760 | 0.49 |  |
| 32 | Himmat Singh | ₹0.30 Cr |  | Batter | linked | exact | 0 / 111 / 464 | 0 / 195 / 589 | 30 / 30 / 324 | 0.29 |  |
| 33 | Mahipal Lomror | ₹0.40 Cr |  | Batter | linked | initial | 0 / 163 / 685 | 0 / 263 / 797 | 40 / 40 / 320 | 0.38 |  |
| 34 | Nitish Rana | ₹0.50 Cr |  | Batter | linked | alias | 0 / 293 / 1227 | 0 / 413 / 1250 | 50 / 50 / 400 | 0.45 |  |
| 35 | Pukhraj Mann | ₹0.30 Cr |  | Batter | linked | exact | 0 / 147 / 614 | 0 / 242 / 732 | 30 / 30 / 324 | 0.29 |  |
| 36 | Sahil Parakh | ₹0.30 Cr |  | Batter | linked | initial | 0 / 63 / 264 | 0 / 126 / 381 | 30 / 30 / 324 | 0.29 |  |
| 37 | Shahrukh Khan | ₹0.30 Cr |  | Batter | linked | alias | 0 / 89 / 374 | 0 / 165 / 499 | 30 / 30 / 324 | 0.29 |  |
| 38 | Uday Saharan | ₹0.30 Cr |  | Batter | linked | initial | 0 / 131 / 551 | 0 / 222 / 673 | 30 / 30 / 324 | 0.29 |  |
| 39 | Yash Dhull | ₹0.30 Cr |  | Batter | linked | initial | 0 / 216 / 905 | 0 / 326 / 988 | 30 / 30 / 324 | 0.29 |  |
| 40 | Khilan Patel | ₹0.30 Cr |  | All-Rounder | linked | exact | 0 / 74 / 310 | 0 / 143 / 431 | 30 / 30 / 324 | 0.18 |  |
| 41 | Krish Bhagat | ₹0.30 Cr |  | All-Rounder | linked | exact | 0 / 16 / 67 | 0 / 44 / 132 | 30 / 30 / 324 | 0.18 |  |
| 42 | M Hemanth Reddy | ₹0.30 Cr |  | All-Rounder | linked | exact | 0 / 83 / 347 | 0 / 156 / 471 | 30 / 30 / 324 | 0.18 |  |
| 43 | Manvanth Kumar | ₹0.30 Cr |  | All-Rounder | no_record | none | 0 / 15 / 65 | — | 30 / 30 / 324 | 0.18 | ₹3.20 Cr |
| 44 | Nehal Wadhera | ₹0.30 Cr |  | All-Rounder | linked | initial | 0 / 99 / 417 | 0 / 179 / 543 | 30 / 30 / 324 | 0.18 |  |
| 45 | Prashant Veer | ₹0.30 Cr |  | All-Rounder | linked | initial | 0 / 107 / 447 | 0 / 189 / 573 | 30 / 30 / 324 | 0.18 |  |
| 46 | Sukhdeep Singh Bajwa | ₹0.30 Cr |  | All-Rounder | no_record | none | 0 / 15 / 65 | — | 30 / 30 / 324 | 0.18 | ₹3.20 Cr |
| 47 | Vikalp Tiwari | ₹0.30 Cr |  | All-Rounder | linked | exact | 0 / 105 / 440 | 0 / 187 / 566 | 30 / 30 / 324 | 0.18 |  |
| 48 | Abishek Porel | ₹0.40 Cr |  | Wicketkeeper | linked | exact | 0 / 122 / 510 | 0 / 210 / 635 | 40 / 40 / 320 | 0.29 |  |
| 49 | Bipin Saurabh | ₹0.30 Cr |  | Wicketkeeper | linked | exact | 0 / 135 / 567 | 0 / 228 / 689 | 30 / 30 / 324 | 0.22 |  |
| 50 | Mohammed Azharuddeen | ₹0.30 Cr |  | Wicketkeeper | linked | exact | 0 / 239 / 1001 | 0 / 353 / 1068 | 30 / 30 / 324 | 0.22 |  |
| 51 | Ravi Singh | ₹0.30 Cr |  | Wicketkeeper | linked | exact | 0 / 7 / 30 | 0 / 24 / 71 | 30 / 30 / 324 | 0.22 |  |
| 52 | SDNV Prasad | ₹0.30 Cr |  | Wicketkeeper | linked | exact | 0 / 127 / 532 | 0 / 216 / 655 | 30 / 30 / 324 | 0.22 |  |
| 53 | Siddharth Joon | ₹0.30 Cr |  | Wicketkeeper | no_record | none | 0 / 16 / 67 | — | 30 / 30 / 324 | 0.22 | ₹3.20 Cr |
| 54 | Tejasvi Dahiya | ₹0.30 Cr |  | Wicketkeeper | linked | initial | 0 / 22 / 93 | 0 / 56 / 171 | 30 / 30 / 324 | 0.22 |  |
| 55 | Yash Dalal | ₹0.30 Cr |  | Wicketkeeper | linked | initial | 0 / 225 / 945 | 0 / 338 / 1022 | 30 / 30 / 324 | 0.22 |  |
| 56 | Abhilash Shetty | ₹0.30 Cr |  | Bowler | linked | override | 0 / 92 / 386 | 0 / 169 / 511 | 30 / 30 / 324 | 0.24 |  |
| 57 | Mohammed Izhar | ₹0.30 Cr |  | Bowler | thin_history | exact | 0 / 93 / 390 | — | 30 / 30 / 324 | 0.24 | ₹3.20 Cr |
| 58 | Money Grewal | ₹0.30 Cr |  | Bowler | no_record | none | 0 / 61 / 258 | — | 30 / 30 / 324 | 0.24 | ₹3.20 Cr |
| 59 | Naman Tiwari | ₹0.30 Cr |  | Bowler | linked | carried | 0 / 155 / 652 | 0 / 253 / 766 | 30 / 30 / 324 | 0.24 |  |
| 60 | Onkar Tarmale | ₹0.30 Cr |  | Bowler | no_record | none | 0 / 61 / 258 | — | 30 / 30 / 324 | 0.24 | ₹3.20 Cr |
| 61 | Pratyush Kumar | ₹0.30 Cr |  | Bowler | linked | exact | 0 / 69 / 288 | 0 / 135 / 408 | 30 / 30 / 324 | 0.24 |  |
| 62 | Raj Limbani | ₹0.30 Cr |  | Bowler | linked | initial | 0 / 106 / 444 | 0 / 188 / 570 | 30 / 30 / 324 | 0.24 |  |
| 63 | Satyanarayana Raju | ₹0.30 Cr |  | Bowler | no_record | none | 0 / 61 / 258 | — | 30 / 30 / 324 | 0.24 | ₹3.20 Cr |
| 64 | Badal Rawat | ₹0.30 Cr |  | Bowler | linked | exact | 0 / 99 / 417 | 0 / 179 / 543 | 30 / 30 / 324 | 0.24 |  |
| 65 | Bailapudi Yeswanth | ₹0.30 Cr |  | Bowler | linked | initial | 0 / 90 / 377 | 0 / 166 / 503 | 30 / 30 / 324 | 0.24 |  |
| 66 | Gurdeep Singh Sodhi | ₹0.30 Cr |  | Bowler | no_record | none | 0 / 61 / 258 | — | 30 / 30 / 324 | 0.24 | ₹3.20 Cr |
| 67 | Kartik Chadha | ₹0.30 Cr |  | Bowler | linked | initial | 0 / 90 / 379 | 0 / 167 / 505 | 30 / 30 / 324 | 0.24 |  |
| 68 | Kumar Kartikeya | ₹0.30 Cr |  | Bowler | linked | initial | 0 / 95 / 398 | 0 / 173 / 524 | 30 / 30 / 324 | 0.24 |  |
| 69 | Mayank Markande | ₹0.30 Cr |  | Bowler | linked | alias | 0 / 10 / 40 | 0 / 29 / 89 | 30 / 30 / 324 | 0.24 |  |
| 70 | Satvik Deswal | ₹0.30 Cr |  | Bowler | no_record | none | 0 / 61 / 258 | — | 30 / 30 / 324 | 0.24 | ₹3.20 Cr |
| 71 | Shivam Shukla | ₹0.30 Cr |  | Bowler | linked | exact | 0 / 58 / 245 | 0 / 119 / 360 | 30 / 30 / 324 | 0.24 |  |
| 72 | Dan Lawrence | ₹2.00 Cr | yes | All-Rounder | linked | alias | 0 / 89 / 375 | 0 / 165 / 500 | 200 / 575 / 1760 | 0.39 |  |
| 73 | James Coles | ₹0.75 Cr | yes | All-Rounder | linked | initial | 0 / 101 / 425 | 0 / 182 / 550 | 75 / 75 / 600 | 0.14 |  |
| 74 | Keemo Paul | ₹1.50 Cr | yes | All-Rounder | linked | alias | 0 / 75 / 312 | 0 / 144 / 434 | 150 / 150 / 1200 | 0.30 |  |
| 75 | Michael Bracewell | ₹2.00 Cr | yes | All-Rounder | linked | initial | 0 / 73 / 306 | 0 / 141 / 427 | 200 / 575 / 1760 | 0.39 |  |
| 76 | Nikhil Chaudhary | ₹1.00 Cr | yes | All-Rounder | linked | exact | 0 / 111 / 467 | 0 / 196 / 592 | 100 / 100 / 800 | 0.19 |  |
| 77 | Tom Curran | ₹2.00 Cr | yes | All-Rounder | linked | alias | 0 / 106 / 443 | 0 / 188 / 569 | 200 / 575 / 1760 | 0.39 |  |
| 78 | Wiaan Mulder | ₹2.00 Cr | yes | All-Rounder | linked | alias | 0 / 98 / 413 | 0 / 178 / 539 | 200 / 575 / 1760 | 0.39 |  |
| 79 | Will Sutherland | ₹0.75 Cr | yes | All-Rounder | linked | alias | 0 / 72 / 302 | 0 / 140 / 423 | 75 / 75 / 600 | 0.14 |  |
| 80 | Kuldeep Sen | ₹0.75 Cr |  | Bowler | linked | carried | 0 / 114 / 476 | 0 / 199 / 602 | 75 / 75 / 600 | 0.53 |  |
| 81 | Mahli Beardman | ₹2.00 Cr | yes | Bowler | linked | initial | 0 / 98 / 409 | 0 / 177 / 535 | 200 / 575 / 1760 | 0.49 |  |
| 82 | Riley Meredith | ₹1.50 Cr | yes | Bowler | linked | alias | 0 / 135 / 568 | 0 / 228 / 689 | 150 / 150 / 1200 | 0.39 |  |
| 83 | Shamar Joseph | ₹0.75 Cr | yes | Bowler | linked | initial | 0 / 136 / 570 | 0 / 228 / 691 | 75 / 75 / 600 | 0.19 |  |
| 84 | Shivam Mavi | ₹0.75 Cr |  | Bowler | linked | exact | 0 / 110 / 463 | 0 / 194 / 588 | 75 / 75 / 600 | 0.53 |  |
| 85 | Sonny Baker | ₹2.00 Cr | yes | Bowler | linked | initial | 0 / 164 / 688 | 0 / 264 / 799 | 200 / 575 / 1760 | 0.49 |  |
| 86 | Spencer Johnson | ₹2.00 Cr | yes | Bowler | linked | initial | 0 / 57 / 240 | 0 / 117 / 354 | 200 / 575 / 1760 | 0.49 |  |
| 87 | Umran Malik | ₹0.75 Cr |  | Bowler | thin_history | exact | 0 / 99 / 415 | — | 75 / 75 / 600 | 0.53 | ₹5.80 Cr |
| 88 | Aaryavir Sehwag | ₹0.30 Cr |  | Batter | no_record | none | 0 / 108 / 453 | — | 30 / 30 / 324 | 0.29 | ₹3.20 Cr |
| 89 | Abhinav Manohar | ₹0.30 Cr |  | Batter | linked | alias | 0 / 90 / 376 | 0 / 165 / 501 | 30 / 30 / 324 | 0.29 |  |
| 90 | Ashwin Hebbar | ₹0.30 Cr |  | Batter | linked | exact | 0 / 140 / 588 | 0 / 234 / 708 | 30 / 30 / 324 | 0.29 |  |
| 91 | Atharva Taide | ₹0.30 Cr |  | Batter | linked | exact | 0 / 263 / 1102 | 0 / 380 / 1150 | 30 / 30 / 324 | 0.29 |  |
| 92 | Balasubramaniam Sachin | ₹0.30 Cr |  | Batter | linked | initial | 0 / 173 / 727 | 0 / 276 / 834 | 30 / 30 / 324 | 0.29 |  |
| 93 | Kodimela Himateja | ₹0.30 Cr |  | Batter | linked | initial | 0 / 247 / 1034 | 0 / 362 / 1095 | 30 / 30 / 324 | 0.29 |  |
| 94 | Shikhar Mohan | ₹0.30 Cr |  | Batter | no_record | none | 0 / 108 / 453 | — | 30 / 30 / 324 | 0.29 | ₹3.20 Cr |
| 95 | Vihaan Malhotra | ₹0.30 Cr |  | Batter | linked | initial | 0 / 153 / 640 | 0 / 250 / 755 | 30 / 30 / 324 | 0.29 |  |
| 96 | Emanjot Singh Chahal | ₹0.30 Cr |  | All-Rounder | linked | exact | 0 / 80 / 335 | 0 / 152 / 459 | 30 / 30 / 324 | 0.18 |  |
| 97 | Karan Lal | ₹0.30 Cr |  | All-Rounder | linked | exact | 0 / 121 / 507 | 0 / 209 / 631 | 30 / 30 / 324 | 0.18 |  |
| 98 | Mangesh Yadav | ₹0.30 Cr |  | All-Rounder | thin_history | override | 0 / 8 / 31 | — | 30 / 30 / 324 | 0.18 | ₹3.20 Cr |
| 99 | Md Kounain Quraishi | ₹0.30 Cr |  | All-Rounder | linked | exact | 0 / 53 / 222 | 0 / 110 / 333 | 30 / 30 / 324 | 0.18 |  |
| 100 | Nachiket Bhute | ₹0.30 Cr |  | All-Rounder | linked | alias | 0 / 112 / 470 | 0 / 197 / 595 | 30 / 30 / 324 | 0.18 |  |
| 101 | Samant Jakhar | ₹0.30 Cr |  | All-Rounder | linked | initial | 0 / 90 / 375 | 0 / 165 / 501 | 30 / 30 / 324 | 0.18 |  |
| 102 | Sanvir Singh | ₹0.30 Cr |  | All-Rounder | linked | exact | 0 / 47 / 195 | 0 / 100 / 302 | 30 / 30 / 324 | 0.18 |  |
| 103 | Yudhvir Singh | ₹0.30 Cr |  | All-Rounder | linked | exact | 0 / 76 / 320 | 0 / 146 / 442 | 30 / 30 / 324 | 0.18 |  |
| 104 | Andries Gous | ₹0.50 Cr | yes | Wicketkeeper | linked | initial | 0 / 179 / 752 | 0 / 283 / 856 | 50 / 50 / 400 | 0.11 |  |
| 105 | Aryan Juyal | ₹0.30 Cr |  | Wicketkeeper | linked | exact | 0 / 133 / 559 | 0 / 225 / 680 | 30 / 30 / 324 | 0.22 |  |
| 106 | Harvansh Pangalia | ₹0.30 Cr |  | Wicketkeeper | linked | initial | 0 / 126 / 530 | 0 / 216 / 653 | 30 / 30 / 324 | 0.22 |  |
| 107 | Harvik Desai | ₹0.30 Cr |  | Wicketkeeper | linked | initial | 0 / 135 / 566 | 0 / 227 / 687 | 30 / 30 / 324 | 0.22 |  |
| 108 | Kunal Chandela | ₹0.30 Cr |  | Wicketkeeper | linked | exact | 0 / 109 / 457 | 0 / 193 / 583 | 30 / 30 / 324 | 0.22 |  |
| 109 | Kunal Singh Rathore | ₹0.30 Cr |  | Wicketkeeper | linked | carried | 0 / 126 / 528 | 0 / 215 / 652 | 30 / 30 / 324 | 0.22 |  |
| 110 | Robin Minz | ₹0.30 Cr |  | Wicketkeeper | linked | initial | 0 / 12 / 50 | 0 / 35 / 106 | 30 / 30 / 324 | 0.22 |  |
| 111 | Ruchit Ahir | ₹0.30 Cr |  | Wicketkeeper | no_record | none | 0 / 16 / 67 | — | 30 / 30 / 324 | 0.22 | ₹3.20 Cr |
| 112 | Chetan Sakariya | ₹0.30 Cr |  | Bowler | linked | alias | 0 / 114 / 479 | 0 / 200 / 604 | 30 / 30 / 324 | 0.24 |  |
| 113 | Harsh Raj | ₹0.30 Cr |  | Bowler | linked | exact | 0 / 134 / 560 | 0 / 225 / 682 | 30 / 30 / 324 | 0.24 |  |
| 114 | Ishant Sharma | ₹0.50 Cr |  | Bowler | linked | alias | 0 / 55 / 233 | 0 / 114 / 346 | 50 / 50 / 400 | 0.39 |  |
| 115 | M Nidheesh | ₹0.30 Cr |  | Bowler | linked | initial | 0 / 156 / 652 | 0 / 253 / 767 | 30 / 30 / 324 | 0.24 |  |
| 116 | Rishabh Rajput | ₹0.30 Cr |  | Bowler | no_record | none | 0 / 61 / 258 | — | 30 / 30 / 324 | 0.24 | ₹3.20 Cr |
| 117 | Safvan Patel | ₹0.30 Cr |  | Bowler | thin_history | exact | 0 / 33 / 137 | — | 30 / 30 / 324 | 0.24 | ₹3.20 Cr |
| 118 | Simarjeet Singh | ₹0.30 Cr |  | Bowler | linked | exact | 0 / 61 / 255 | 0 / 123 / 371 | 30 / 30 / 324 | 0.24 |  |
| 119 | Vivek Shelar | ₹0.30 Cr |  | Bowler | linked | exact | 0 / 164 / 690 | 0 / 265 / 801 | 30 / 30 / 324 | 0.24 |  |
| 120 | Amit Kumar | ₹0.30 Cr |  | Bowler | thin_history | exact | 0 / 192 / 806 | — | 30 / 30 / 324 | 0.24 | ₹3.20 Cr |
| 121 | Jhathavedh Subramanyan | ₹0.30 Cr |  | Bowler | thin_history | initial | 0 / 65 / 275 | — | 30 / 30 / 324 | 0.24 | ₹3.20 Cr |
| 122 | Karthik B Nair | ₹0.30 Cr |  | Bowler | linked | exact | 0 / 108 / 451 | 0 / 191 / 577 | 30 / 30 / 324 | 0.24 |  |
| 123 | Mohit Rathee | ₹0.30 Cr |  | Bowler | thin_history | carried | 0 / 0 / 0 | — | 30 / 30 / 324 | 0.24 | ₹3.20 Cr |
| 124 | Rahul Bhutra | ₹0.30 Cr |  | Bowler | no_record | none | 0 / 61 / 258 | — | 30 / 30 / 324 | 0.24 | ₹3.20 Cr |
| 125 | Rohan Bhutra | ₹0.30 Cr |  | Bowler | no_record | none | 0 / 61 / 258 | — | 30 / 30 / 324 | 0.24 | ₹3.20 Cr |
| 126 | Vignesh Puthur | ₹0.30 Cr |  | Bowler | linked | initial | 0 / 74 / 311 | 0 / 143 / 432 | 30 / 30 / 324 | 0.24 |  |
| 127 | Vishal Nishad | ₹0.30 Cr |  | Bowler | no_record | none | 0 / 61 / 258 | — | 30 / 30 / 324 | 0.24 | ₹3.20 Cr |
| 128 | Daniel Sams | ₹1.50 Cr | yes | All-Rounder | linked | alias | 0 / 112 / 469 | 0 / 197 / 595 | 150 / 150 / 1200 | 0.30 |  |
| 129 | David Wiese | ₹1.50 Cr | yes | All-Rounder | linked | alias | 0 / 77 / 322 | 0 / 147 / 444 | 150 / 150 / 1200 | 0.30 |  |
| 130 | Matthew Forde | ₹1.25 Cr | yes | All-Rounder | linked | initial | 0 / 84 / 354 | 0 / 158 / 479 | 125 / 125 / 1000 | 0.25 |  |
| 131 | Mohammad Nabi | ₹1.00 Cr | yes | All-Rounder | linked | exact | 0 / 99 / 417 | 0 / 179 / 542 | 100 / 100 / 800 | 0.19 |  |
| 132 | Nqobani Mokoena | ₹0.75 Cr | yes | All-Rounder | linked | alias | 0 / 83 / 347 | 0 / 156 / 472 | 75 / 75 / 600 | 0.14 |  |
| 133 | Roston Chase | ₹0.75 Cr | yes | All-Rounder | linked | alias | 0 / 107 / 450 | 0 / 190 / 576 | 75 / 75 / 600 | 0.14 |  |
| 134 | Adam Milne | ₹2.00 Cr | yes | Bowler | linked | alias | 0 / 0 / 0 | 0 / 0 / 0 | 200 / 575 / 1760 | 0.49 |  |
| 135 | Blessing Muzarabani | ₹0.75 Cr | yes | Bowler | linked | alias | 0 / 87 / 367 | 0 / 163 / 492 | 75 / 75 / 600 | 0.19 |  |
| 136 | Dilshan Madushanka | ₹0.75 Cr | yes | Bowler | linked | initial | 0 / 36 / 150 | 0 / 81 / 247 | 75 / 75 / 600 | 0.19 |  |
| 137 | Fazalhaq Farooqi | ₹2.00 Cr | yes | Bowler | linked | exact | 0 / 109 / 455 | 0 / 192 / 581 | 200 / 575 / 1760 | 0.49 |  |
| 138 | Gerald Coetzee | ₹2.00 Cr | yes | Bowler | linked | alias | 0 / 120 / 502 | 0 / 207 / 627 | 200 / 575 / 1760 | 0.49 |  |
| 139 | Ottneil Baartman | ₹1.00 Cr | yes | Bowler | linked | initial | 0 / 175 / 736 | 0 / 278 / 842 | 100 / 100 / 800 | 0.26 |  |
| 140 | Umesh Yadav | ₹1.00 Cr |  | Bowler | linked | alias | 0 / 71 / 299 | 0 / 139 / 420 | 100 / 100 / 800 | 0.63 |  |
| 141 | Will O'Rourke | ₹2.00 Cr | yes | Bowler | linked | initial | 0 / 99 / 417 | 0 / 179 / 543 | 200 / 575 / 1760 | 0.49 |  |
| 142 | Ajay Mandal | ₹0.30 Cr |  | Batter | linked | exact | 0 / 179 / 752 | 0 / 283 / 856 | 30 / 30 / 324 | 0.29 |  |
| 143 | Aman Mokhade | ₹0.30 Cr |  | Batter | thin_history | initial | 0 / 173 / 724 | — | 30 / 30 / 324 | 0.29 | ₹3.20 Cr |
| 144 | Ankit Kumar | ₹0.30 Cr |  | Batter | linked | exact | 0 / 196 / 824 | 0 / 304 / 918 | 30 / 30 / 324 | 0.29 |  |
| 145 | Anmolpreet Singh | ₹0.30 Cr |  | Batter | linked | exact | 0 / 129 / 542 | 0 / 220 / 665 | 30 / 30 / 324 | 0.29 |  |
| 146 | Jay Jain | ₹0.30 Cr |  | Batter | no_record | none | 0 / 108 / 453 | — | 30 / 30 / 324 | 0.29 | ₹3.20 Cr |
| 147 | Manan Vohra | ₹0.30 Cr |  | Batter | linked | alias | 0 / 106 / 446 | 0 / 189 / 572 | 30 / 30 / 324 | 0.29 |  |
| 148 | Paul Walter | ₹0.50 Cr | yes | Batter | linked | initial | 0 / 220 / 922 | 0 / 331 / 1002 | 50 / 50 / 400 | 0.15 |  |
| 149 | Rahul Kumar | ₹0.30 Cr |  | Batter | no_record | none | 0 / 108 / 453 | — | 30 / 30 / 324 | 0.29 | ₹3.20 Cr |
| 150 | Arjun Rajput | ₹0.30 Cr |  | All-Rounder | thin_history | exact | 0 / 32 / 132 | — | 30 / 30 / 324 | 0.18 | ₹3.20 Cr |
| 151 | Ayush Vartak | ₹0.30 Cr |  | All-Rounder | no_record | none | 0 / 15 / 65 | — | 30 / 30 / 324 | 0.18 | ₹3.20 Cr |
| 152 | Deepesh Devendran | ₹0.30 Cr |  | All-Rounder | no_record | none | 0 / 15 / 65 | — | 30 / 30 / 324 | 0.18 | ₹3.20 Cr |
| 153 | Kartik Yadav | ₹0.30 Cr |  | All-Rounder | thin_history | exact | 0 / 56 / 233 | — | 30 / 30 / 324 | 0.18 | ₹3.20 Cr |
| 154 | Mohit Ulva | ₹0.30 Cr |  | All-Rounder | thin_history | initial | 0 / 120 / 501 | — | 30 / 30 / 324 | 0.18 | ₹3.20 Cr |
| 155 | R S Ambrish | ₹0.30 Cr |  | All-Rounder | no_record | none | 0 / 15 / 65 | — | 30 / 30 / 324 | 0.18 | ₹3.20 Cr |
| 156 | Tripuresh Singh | ₹0.30 Cr |  | All-Rounder | linked | exact | 0 / 78 / 329 | 0 / 149 / 452 | 30 / 30 / 324 | 0.18 |  |
| 157 | Varun Bisht | ₹0.30 Cr |  | All-Rounder | linked | initial | 0 / 43 / 179 | 0 / 93 / 282 | 30 / 30 / 324 | 0.18 |  |
| 158 | Abhishek Pathak | ₹0.30 Cr |  | Wicketkeeper | no_record | none | 0 / 16 / 67 | — | 30 / 30 / 324 | 0.22 | ₹3.20 Cr |
| 159 | Aditya Raval | ₹0.30 Cr |  | Wicketkeeper | no_record | none | 0 / 16 / 67 | — | 30 / 30 / 324 | 0.22 | ₹3.20 Cr |
| 160 | Ashish Siwach | ₹0.30 Cr |  | Wicketkeeper | no_record | none | 0 / 16 / 67 | — | 30 / 30 / 324 | 0.22 | ₹3.20 Cr |
| 161 | Athish SR | ₹0.30 Cr |  | Wicketkeeper | no_record | none | 0 / 16 / 67 | — | 30 / 30 / 324 | 0.22 | ₹3.20 Cr |
| 162 | Dinesh Bana | ₹0.30 Cr |  | Wicketkeeper | linked | initial | 0 / 77 / 321 | 0 / 147 / 444 | 30 / 30 / 324 | 0.22 |  |
| 163 | Hardik Tamore | ₹0.30 Cr |  | Wicketkeeper | linked | exact | 0 / 111 / 464 | 0 / 195 / 590 | 30 / 30 / 324 | 0.22 |  |
| 164 | Rituraj Sharma | ₹0.30 Cr |  | Wicketkeeper | no_record | none | 0 / 16 / 67 | — | 30 / 30 / 324 | 0.22 | ₹3.20 Cr |
| 165 | Tushar Raheja | ₹0.30 Cr |  | Wicketkeeper | linked | exact | 0 / 65 / 273 | 0 / 129 / 392 | 30 / 30 / 324 | 0.22 |  |
| 166 | Jakeem Pollard | ₹0.40 Cr | yes | Bowler | linked | initial | 0 / 58 / 242 | 0 / 118 / 356 | 40 / 40 / 320 | 0.09 |  |
| 167 | KM Asif | ₹0.30 Cr |  | Bowler | linked | exact | 0 / 66 / 278 | 0 / 131 / 397 | 30 / 30 / 324 | 0.24 |  |
| 168 | Kuldip Yadav | ₹0.30 Cr |  | Bowler | no_record | none | 0 / 61 / 258 | — | 30 / 30 / 324 | 0.24 | ₹3.20 Cr |
| 169 | Navpreet Singh | ₹0.30 Cr |  | Bowler | no_record | none | 0 / 61 / 258 | — | 30 / 30 / 324 | 0.24 | ₹3.20 Cr |
| 170 | Pranav Ragavendra | ₹0.30 Cr |  | Bowler | no_record | none | 0 / 61 / 258 | — | 30 / 30 / 324 | 0.24 | ₹3.20 Cr |
| 171 | Sahil Bhaskar | ₹0.30 Cr |  | Bowler | thin_history | initial | 0 / 56 / 233 | — | 30 / 30 / 324 | 0.24 | ₹3.20 Cr |
| 172 | Sayan Ghosh | ₹0.30 Cr |  | Bowler | linked | exact | 0 / 132 / 554 | 0 / 223 / 676 | 30 / 30 / 324 | 0.24 |  |
| 173 | Tom Balkin | ₹0.30 Cr | yes | Bowler | linked | initial | 0 / 98 / 410 | 0 / 177 / 536 | 30 / 30 / 324 | 0.06 |  |
| 174 | Aniket Rahal | ₹0.30 Cr |  | Bowler | no_record | none | 0 / 61 / 258 | — | 30 / 30 / 324 | 0.24 | ₹3.20 Cr |
| 175 | Jassinder Singh | ₹0.30 Cr |  | Bowler | no_record | none | 0 / 61 / 258 | — | 30 / 30 / 324 | 0.24 | ₹3.20 Cr |
| 176 | Jikku Bright | ₹0.30 Cr |  | Bowler | no_record | none | 0 / 61 / 258 | — | 30 / 30 / 324 | 0.24 | ₹3.20 Cr |
| 177 | Jishan Adil | ₹0.30 Cr |  | Bowler | no_record | none | 0 / 61 / 258 | — | 30 / 30 / 324 | 0.24 | ₹3.20 Cr |
| 178 | Khairullah Nikmal | ₹0.30 Cr | yes | Bowler | no_record | none | 0 / 181 / 757 | — | 30 / 30 / 324 | 0.06 | ₹3.20 Cr |
| 179 | Mayur Patel | ₹0.30 Cr |  | Bowler | no_record | none | 0 / 61 / 258 | — | 30 / 30 / 324 | 0.24 | ₹3.20 Cr |
| 180 | Ramesh Kumar | ₹0.30 Cr |  | Bowler | no_record | none | 0 / 61 / 258 | — | 30 / 30 / 324 | 0.24 | ₹3.20 Cr |
| 181 | Tejpreet Singh | ₹0.30 Cr |  | Bowler | no_record | none | 0 / 61 / 258 | — | 30 / 30 / 324 | 0.24 | ₹3.20 Cr |
| 182 | Chris Green | ₹0.75 Cr | yes | All-Rounder | linked | alias | 0 / 103 / 431 | 0 / 184 / 557 | 75 / 75 / 600 | 0.14 |  |
| 183 | Dunith Wellalage | ₹1.00 Cr | yes | All-Rounder | linked | initial | 0 / 95 / 398 | 0 / 173 / 524 | 100 / 100 / 800 | 0.19 |  |
| 184 | Eathan Bosch | ₹0.75 Cr | yes | All-Rounder | linked | alias | 0 / 73 / 305 | 0 / 141 / 426 | 75 / 75 / 600 | 0.14 |  |
| 185 | Jason Smith | ₹0.75 Cr | yes | All-Rounder | linked | alias | 0 / 43 / 178 | 0 / 93 / 282 | 75 / 75 / 600 | 0.14 |  |
| 186 | Zak Foulkes | ₹1.00 Cr | yes | All-Rounder | linked | initial | 0 / 59 / 248 | 0 / 120 / 364 | 100 / 100 / 800 | 0.19 |  |
| 187 | Billy Stanlake | ₹1.25 Cr | yes | Bowler | linked | alias | 0 / 64 / 269 | 0 / 128 / 387 | 125 / 125 / 1000 | 0.33 |  |
| 188 | Dushmantha Chameera | ₹1.00 Cr | yes | Bowler | linked | alias | 0 / 3 / 13 | 0 / 13 / 38 | 100 / 100 / 800 | 0.26 |  |
| 189 | Kwena Maphaka | ₹0.75 Cr | yes | Bowler | linked | alias | 0 / 80 / 336 | 0 / 152 / 459 | 75 / 75 / 600 | 0.19 |  |
| 190 | Lizaad Williams | ₹0.75 Cr | yes | Bowler | linked | initial | 0 / 105 / 439 | 0 / 187 / 565 | 75 / 75 / 600 | 0.19 |  |
| 191 | Matthew Fisher | ₹1.00 Cr | yes | Bowler | linked | override | 0 / 77 / 322 | 0 / 147 / 444 | 100 / 100 / 800 | 0.26 |  |
| 192 | Aarya Desai | ₹0.30 Cr |  | Batter | linked | exact | 0 / 100 / 419 | 0 / 180 / 545 | 30 / 30 / 324 | 0.29 |  |
| 193 | Adarsh Singh | ₹0.30 Cr |  | Batter | linked | exact | 0 / 82 / 344 | 0 / 154 / 467 | 30 / 30 / 324 | 0.29 |  |
| 194 | Danish Malewar | ₹0.30 Cr |  | Batter | linked | initial | 0 / 6 / 27 | 0 / 21 / 65 | 30 / 30 / 324 | 0.29 |  |
| 195 | Parth Choudhary | ₹0.30 Cr |  | Batter | no_record | none | 0 / 108 / 453 | — | 30 / 30 / 324 | 0.29 | ₹3.20 Cr |
| 196 | Rohan Kunnummal | ₹0.30 Cr |  | Batter | linked | exact | 0 / 187 / 786 | 0 / 293 / 886 | 30 / 30 / 324 | 0.29 |  |
| 197 | Sachin Yadav | ₹0.30 Cr |  | Batter | no_record | none | 0 / 108 / 453 | — | 30 / 30 / 324 | 0.29 | ₹3.20 Cr |
| 198 | Salman Nizar | ₹0.30 Cr |  | Batter | linked | exact | 0 / 127 / 531 | 0 / 216 / 654 | 30 / 30 / 324 | 0.29 |  |
| 199 | Yajas Sharma | ₹0.30 Cr |  | Batter | no_record | none | 0 / 108 / 453 | — | 30 / 30 / 324 | 0.29 | ₹3.20 Cr |
| 200 | Aman Bhadoriya | ₹0.30 Cr |  | All-Rounder | no_record | none | 0 / 15 / 65 | — | 30 / 30 / 324 | 0.18 | ₹3.20 Cr |
| 201 | Arjun Azad | ₹0.30 Cr |  | All-Rounder | linked | exact | 0 / 70 / 293 | 0 / 137 / 413 | 30 / 30 / 324 | 0.18 |  |
| 202 | Aryaman Singh | ₹0.30 Cr |  | All-Rounder | linked | exact | 0 / 86 / 360 | 0 / 160 / 485 | 30 / 30 / 324 | 0.18 |  |
| 203 | Maxwell Swaminathan | ₹0.30 Cr |  | All-Rounder | linked | initial | 0 / 85 / 356 | 0 / 159 / 481 | 30 / 30 / 324 | 0.18 |  |
| 204 | Pugazhendi Akash | ₹0.30 Cr |  | All-Rounder | linked | initial | 0 / 89 / 372 | 0 / 164 / 497 | 30 / 30 / 324 | 0.18 |  |
| 205 | Ritik Tada | ₹0.30 Cr |  | All-Rounder | thin_history | exact | 0 / 28 / 118 | — | 30 / 30 / 324 | 0.18 | ₹3.20 Cr |
| 206 | Sunny Sandhu | ₹0.30 Cr |  | All-Rounder | linked | exact | 0 / 95 / 399 | 0 / 174 / 525 | 30 / 30 / 324 | 0.18 |  |
| 207 | Yash Kadam | ₹0.30 Cr |  | All-Rounder | linked | initial | 0 / 135 / 567 | 0 / 227 / 688 | 30 / 30 / 324 | 0.18 |  |
| 208 | Anshuman Hooda | ₹0.30 Cr |  | Bowler | no_record | none | 0 / 61 / 258 | — | 30 / 30 / 324 | 0.24 | ₹3.20 Cr |
| 209 | Arbind Rai | ₹0.30 Cr |  | Bowler | no_record | none | 0 / 61 / 258 | — | 30 / 30 / 324 | 0.24 | ₹3.20 Cr |
| 210 | Atif Mushtaq | ₹0.30 Cr |  | Bowler | no_record | none | 0 / 61 / 258 | — | 30 / 30 / 324 | 0.24 | ₹3.20 Cr |
| 211 | Ishant Bhardwaj | ₹0.30 Cr |  | Bowler | no_record | none | 0 / 61 / 258 | — | 30 / 30 / 324 | 0.24 | ₹3.20 Cr |
| 212 | JJ Basson | ₹0.30 Cr | yes | Bowler | no_record | none | 0 / 181 / 757 | — | 30 / 30 / 324 | 0.06 | ₹3.20 Cr |
| 213 | Rakshan Readdi | ₹0.30 Cr |  | Bowler | linked | exact | 0 / 121 / 507 | 0 / 209 / 631 | 30 / 30 / 324 | 0.24 |  |
| 214 | Vidwath Kaverappa | ₹0.30 Cr |  | Bowler | linked | initial | 0 / 162 / 680 | 0 / 262 / 792 | 30 / 30 / 324 | 0.24 |  |
| 215 | Vijay Kumar | ₹0.30 Cr |  | Bowler | no_record | none | 0 / 61 / 258 | — | 30 / 30 / 324 | 0.24 | ₹3.20 Cr |
| 216 | Blair Tickner | ₹1.00 Cr | yes | Bowler | linked | initial | 0 / 103 / 432 | 0 / 184 / 558 | 100 / 100 / 800 | 0.26 |  |
| 217 | Jayden Seales | ₹1.50 Cr | yes | Bowler | linked | alias | 0 / 61 / 256 | 0 / 123 / 372 | 150 / 150 / 1200 | 0.39 |  |
| 218 | Matthew Potts | ₹0.75 Cr | yes | Bowler | linked | initial | 0 / 112 / 469 | 0 / 196 / 594 | 75 / 75 / 600 | 0.19 |  |
| 219 | Reece Topley | ₹0.75 Cr | yes | Bowler | linked | initial | 0 / 103 / 431 | 0 / 184 / 556 | 75 / 75 / 600 | 0.19 |  |
| 220 | Richard Gleeson | ₹1.50 Cr | yes | Bowler | linked | alias | 0 / 141 / 591 | 0 / 235 / 710 | 150 / 150 / 1200 | 0.39 |  |
| 221 | Anirudh Singh | ₹0.30 Cr |  | Batter | no_record | none | 0 / 108 / 453 | — | 30 / 30 / 324 | 0.29 | ₹3.20 Cr |
| 222 | Anmol Sharma | ₹0.30 Cr |  | Batter | no_record | none | 0 / 108 / 453 | — | 30 / 30 / 324 | 0.29 | ₹3.20 Cr |
| 223 | Matthew de Villiers | ₹0.30 Cr | yes | Batter | linked | initial | 0 / 126 / 528 | 0 / 215 / 651 | 30 / 30 / 324 | 0.08 |  |
| 224 | Musaif Ajaz | ₹0.30 Cr |  | Batter | no_record | none | 0 / 108 / 453 | — | 30 / 30 / 324 | 0.29 | ₹3.20 Cr |
| 225 | Rahul Raj Namala | ₹0.30 Cr |  | Batter | no_record | none | 0 / 108 / 453 | — | 30 / 30 / 324 | 0.29 | ₹3.20 Cr |
| 226 | Atharva Ankolekar | ₹0.30 Cr |  | All-Rounder | linked | exact | 0 / 88 / 368 | 0 / 163 / 493 | 30 / 30 / 324 | 0.18 |  |
| 227 | Daksh Kamra | ₹0.30 Cr |  | All-Rounder | no_record | none | 0 / 15 / 65 | — | 30 / 30 / 324 | 0.18 | ₹3.20 Cr |
| 228 | Dev Lakra | ₹0.30 Cr |  | All-Rounder | thin_history | carried | 0 / 9 / 39 | — | 30 / 30 / 324 | 0.18 | ₹3.20 Cr |
| 229 | Eden Apple Tom | ₹0.30 Cr |  | All-Rounder | no_record | none | 0 / 15 / 65 | — | 30 / 30 / 324 | 0.18 | ₹3.20 Cr |
| 230 | Jordan Thompson | ₹0.50 Cr | yes | All-Rounder | linked | initial | 0 / 83 / 347 | 0 / 156 / 471 | 50 / 50 / 400 | 0.08 |  |
| 231 | Madhav Singh Pathania | ₹0.30 Cr |  | All-Rounder | no_record | none | 0 / 15 / 65 | — | 30 / 30 / 324 | 0.18 | ₹3.20 Cr |
| 232 | Sairaj Patil | ₹0.30 Cr |  | All-Rounder | linked | exact | 0 / 103 / 432 | 0 / 184 / 558 | 30 / 30 / 324 | 0.18 |  |
| 233 | Swapnil Singh | ₹0.30 Cr |  | All-Rounder | linked | carried | 0 / 73 / 308 | 0 / 142 / 429 | 30 / 30 / 324 | 0.18 |  |
| 234 | Divansh Rawat | ₹0.50 Cr |  | Bowler | no_record | none | 0 / 93 / 391 | — | 50 / 50 / 400 | 0.39 | ₹3.80 Cr |
| 235 | Ganesh Suthar | ₹0.30 Cr |  | Bowler | no_record | none | 0 / 61 / 258 | — | 30 / 30 / 324 | 0.24 | ₹3.20 Cr |
| 236 | Jitender Rana | ₹0.30 Cr |  | Bowler | linked | exact | 0 / 54 / 227 | 0 / 112 / 340 | 30 / 30 / 324 | 0.24 |  |
| 237 | Lalit Yadav | ₹0.30 Cr |  | Bowler | linked | exact | 0 / 133 / 558 | 0 / 225 / 680 | 30 / 30 / 324 | 0.24 |  |
| 238 | Manit Jasrotia | ₹0.30 Cr |  | Bowler | no_record | none | 0 / 61 / 258 | — | 30 / 30 / 324 | 0.24 | ₹3.20 Cr |
| 239 | Parush Mandal | ₹0.30 Cr |  | Bowler | no_record | none | 0 / 61 / 258 | — | 30 / 30 / 324 | 0.24 | ₹3.20 Cr |
| 240 | Dheeraj Kumar | ₹0.30 Cr |  | Batter | no_record | none | 0 / 108 / 453 | — | 30 / 30 / 324 | 0.29 | ₹3.20 Cr |
| 241 | S Sooraj Varma | ₹0.30 Cr |  | Batter | no_record | none | 0 / 108 / 453 | — | 30 / 30 / 324 | 0.29 | ₹3.20 Cr |
| 242 | Shubham Khajuria | ₹0.30 Cr |  | Batter | linked | exact | 0 / 134 / 562 | 0 / 226 / 683 | 30 / 30 / 324 | 0.29 |  |
| 243 | Sumeir Zaveri | ₹0.30 Cr |  | Batter | no_record | none | 0 / 108 / 453 | — | 30 / 30 / 324 | 0.29 | ₹3.20 Cr |
| 244 | Yash Bhatia | ₹0.30 Cr |  | Batter | no_record | none | 0 / 108 / 453 | — | 30 / 30 / 324 | 0.29 | ₹3.20 Cr |
| 245 | Aman Khan | ₹0.30 Cr |  | All-Rounder | linked | alias | 0 / 102 / 427 | 0 / 183 / 553 | 30 / 30 / 324 | 0.18 |  |
| 246 | Atit Sheth | ₹0.30 Cr |  | All-Rounder | linked | initial | 0 / 88 / 370 | 0 / 163 / 495 | 30 / 30 / 324 | 0.18 |  |
| 247 | Chiragvir Dhindsa | ₹0.30 Cr |  | All-Rounder | linked | initial | 0 / 67 / 281 | 0 / 132 / 401 | 30 / 30 / 324 | 0.18 |  |
| 248 | Hrithik Shokeen | ₹0.30 Cr |  | All-Rounder | thin_history | carried | 0 / 54 / 226 | — | 30 / 30 / 324 | 0.18 | ₹3.20 Cr |
| 249 | Mayank Rawat | ₹0.30 Cr |  | All-Rounder | linked | exact | 0 / 3 / 13 | 0 / 13 / 38 | 30 / 30 / 324 | 0.18 |  |
| 250 | Praveen Dubey | ₹0.30 Cr |  | All-Rounder | linked | initial | 0 / 58 / 241 | 0 / 118 / 356 | 30 / 30 / 324 | 0.18 |  |
| 251 | Tanush Kotian | ₹0.30 Cr |  | All-Rounder | linked | carried | 0 / 64 / 268 | 0 / 128 / 386 | 30 / 30 / 324 | 0.18 |  |
| 252 | Yuvraj Chaudhary | ₹0.30 Cr |  | All-Rounder | linked | exact | 0 / 77 / 325 | 0 / 148 / 448 | 30 / 30 / 324 | 0.18 |  |
| 253 | Ajay Yadav | ₹0.30 Cr |  | Bowler | no_record | none | 0 / 61 / 258 | — | 30 / 30 / 324 | 0.24 | ₹3.20 Cr |
| 254 | Gideon Peters | ₹0.30 Cr | yes | Bowler | linked | initial | 0 / 116 / 488 | 0 / 203 / 613 | 30 / 30 / 324 | 0.06 |  |
| 255 | Harsh Tanna | ₹0.30 Cr |  | Bowler | no_record | none | 0 / 61 / 258 | — | 30 / 30 / 324 | 0.24 | ₹3.20 Cr |
| 256 | Irfan Umair | ₹0.30 Cr |  | Bowler | no_record | none | 0 / 61 / 258 | — | 30 / 30 / 324 | 0.24 | ₹3.20 Cr |
| 257 | Sayed Irfan Aftab | ₹0.30 Cr |  | Bowler | no_record | none | 0 / 61 / 258 | — | 30 / 30 / 324 | 0.24 | ₹3.20 Cr |
| 258 | Sunil Kumar | ₹0.30 Cr |  | Bowler | no_record | none | 0 / 61 / 258 | — | 30 / 30 / 324 | 0.24 | ₹3.20 Cr |
| 259 | Divyansh Joshi | ₹0.30 Cr |  | All-Rounder | linked | initial | 0 / 60 / 250 | 0 / 121 / 366 | 30 / 30 / 324 | 0.18 |  |
| 260 | Kartik Siddhu | ₹0.30 Cr |  | All-Rounder | no_record | none | 0 / 15 / 65 | — | 30 / 30 / 324 | 0.18 | ₹3.20 Cr |
| 261 | R Rajkumar | ₹0.30 Cr |  | All-Rounder | linked | exact | 0 / 82 / 344 | 0 / 155 / 468 | 30 / 30 / 324 | 0.18 |  |
| 262 | Rajandeep Singh | ₹0.30 Cr |  | All-Rounder | linked | exact | 0 / 41 / 172 | 0 / 91 / 274 | 30 / 30 / 324 | 0.18 |  |
| 263 | Sammar Gajjar | ₹0.30 Cr |  | All-Rounder | linked | initial | 0 / 45 / 189 | 0 / 97 / 294 | 30 / 30 / 324 | 0.18 |  |
| 264 | Shubhang Hegde | ₹0.30 Cr |  | All-Rounder | thin_history | carried | 0 / 17 / 72 | — | 30 / 30 / 324 | 0.18 | ₹3.20 Cr |
| 265 | Vanshaj Sharma | ₹0.30 Cr |  | All-Rounder | no_record | none | 0 / 15 / 65 | — | 30 / 30 / 324 | 0.18 | ₹3.20 Cr |
| 266 | Yash Dabas | ₹0.30 Cr |  | All-Rounder | no_record | none | 0 / 15 / 65 | — | 30 / 30 / 324 | 0.18 | ₹3.20 Cr |
| 267 | Amshi de Silva | ₹0.40 Cr | yes | All-Rounder | linked | exact | 0 / 80 / 335 | 0 / 152 / 459 | 40 / 40 / 320 | 0.06 |  |
| 268 | Aryan Pandey | ₹0.30 Cr |  | All-Rounder | no_record | none | 0 / 15 / 65 | — | 30 / 30 / 324 | 0.18 | ₹3.20 Cr |
| 269 | Ashwanth Valthapa | ₹0.30 Cr |  | All-Rounder | no_record | none | 0 / 15 / 65 | — | 30 / 30 / 324 | 0.18 | ₹3.20 Cr |
| 270 | Harsh Tyagi | ₹0.30 Cr |  | All-Rounder | thin_history | carried | 0 / 37 / 154 | — | 30 / 30 / 324 | 0.18 | ₹3.20 Cr |
| 271 | Luckyraj Vaghela | ₹0.30 Cr |  | All-Rounder | no_record | none | 0 / 15 / 65 | — | 30 / 30 / 324 | 0.18 | ₹3.20 Cr |
| 272 | Mopada Ravikiran | ₹0.30 Cr |  | All-Rounder | no_record | none | 0 / 15 / 65 | — | 30 / 30 / 324 | 0.18 | ₹3.20 Cr |
| 273 | Rohit Kumar | ₹0.30 Cr |  | All-Rounder | no_record | none | 0 / 15 / 65 | — | 30 / 30 / 324 | 0.18 | ₹3.20 Cr |
| 274 | Yash Rathod | ₹0.30 Cr |  | All-Rounder | thin_history | alias | 0 / 87 / 364 | — | 30 / 30 / 324 | 0.18 | ₹3.20 Cr |
| 275 | Ankit Dabas | ₹0.30 Cr |  | All-Rounder | no_record | none | 0 / 15 / 65 | — | 30 / 30 / 324 | 0.18 | ₹3.20 Cr |
| 276 | Irfan ul-Haq | ₹0.30 Cr |  | All-Rounder | no_record | none | 0 / 15 / 65 | — | 30 / 30 / 324 | 0.18 | ₹3.20 Cr |
| 277 | Jitender Pal | ₹0.30 Cr |  | All-Rounder | no_record | none | 0 / 15 / 65 | — | 30 / 30 / 324 | 0.18 | ₹3.20 Cr |
| 278 | Jonty Sidhu | ₹0.30 Cr |  | All-Rounder | no_record | none | 0 / 15 / 65 | — | 30 / 30 / 324 | 0.18 | ₹3.20 Cr |
| 279 | Pavan Shankar | ₹0.30 Cr |  | All-Rounder | no_record | none | 0 / 15 / 65 | — | 30 / 30 / 324 | 0.18 | ₹3.20 Cr |
| 280 | Rohan Rana | ₹0.30 Cr |  | All-Rounder | no_record | none | 0 / 15 / 65 | — | 30 / 30 / 324 | 0.18 | ₹3.20 Cr |
| 281 | Siddhant Bansal | ₹0.30 Cr |  | All-Rounder | no_record | none | 0 / 15 / 65 | — | 30 / 30 / 324 | 0.18 | ₹3.20 Cr |
| 282 | Sumit Sharma | ₹0.30 Cr |  | All-Rounder | no_record | none | 0 / 15 / 65 | — | 30 / 30 / 324 | 0.18 | ₹3.20 Cr |
