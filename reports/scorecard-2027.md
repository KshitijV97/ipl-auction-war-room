# 2027 scorecard: the published predictions against the auction

The predictions published before the 2027 mini auction (16 December 2026, 11:00 IST), scored against the official results. Nothing was refitted. The auction settles the market claims: will a player sell, for how much, and to whom. The value claims (season points, FMV, ceilings) can only be scored after the IPL 2027 season.

## Inputs

| File | Commit | Published |
|---|---|---|
| `reports/ceilings-2027.csv` | `c82d836` | 2026-12-14T20:12:32Z (tag m6-freeze) |
| `reports/buyer-forecast-2027.csv` | `3b371eb` | 2026-12-15T12:50:39Z (merged to main) |

Results: `data/2027/sales.csv` and `data/2027/results.json`, from the official iplt20.com feeds, retrieved 2026-12-17. Each prediction file is checked against its published hash before scoring.

## Pool

282 players were listed when the predictions were made; 276 are in the results. 6 withdrew: Jake Fraser-McGurk, Kusal Mendis, Michael Bracewell, Will Sutherland, Riley Meredith, David Wiese. 19 were added after the predictions and have none; sold among them: Nahid Rana (RR, ₹15.00 Cr).

Starting purses that differ from the pre-auction snapshot the plans used:

| Team | Snapshot | Actual | Retained, snapshot | Retained, actual |
|---|---:|---:|---:|---:|
| CSK | ₹28.05 Cr | ₹34.05 Cr | 19 | 18 |
| GT | ₹8.75 Cr | ₹9.05 Cr | 22 | 22 |
| LSG | ₹47.45 Cr | ₹50.85 Cr | 18 | 17 |
| PBKS | ₹18.60 Cr | ₹24.60 Cr | 19 | 18 |

## Sale chance

Scored on the 276 listed players in the results; 67 sold against 70.7 expected.

| Metric | Predictions | Constant rate |
|---|---:|---:|
| Brier | 0.175 | 0.184 |
| AUC | 0.581 | 0.500 |
| Log loss | 0.535 | |

The constant rate is the realised sale rate, known only afterwards. "Likely to sell" (chance 50% or more): 6 of 13 sold.

| Predicted chance | Players | Mean prediction | Sold |
|---|---:|---:|---:|
| 0.0 to 0.1 | 8 | 0.07 | 0.12 |
| 0.1 to 0.2 | 95 | 0.17 | 0.24 |
| 0.2 to 0.3 | 132 | 0.25 | 0.17 |
| 0.3 to 0.5 | 28 | 0.43 | 0.50 |
| 0.5 to 0.7 | 11 | 0.58 | 0.36 |
| 0.7 to 1.0 | 2 | 0.82 | 1.00 |

| Base price | Players | Sold | Mean prediction |
|---|---:|---:|---:|
| ₹0.30 Cr | 196 | 40 (0.20) | 0.22 |
| ₹0.40 Cr | 4 | 1 (0.25) | 0.21 |
| ₹0.50 Cr | 6 | 2 (0.33) | 0.26 |
| ₹0.75 Cr | 25 | 3 (0.12) | 0.26 |
| ₹1.00 Cr | 15 | 6 (0.40) | 0.33 |
| ₹1.25 Cr | 2 | 0 (0.00) | 0.29 |
| ₹1.50 Cr | 5 | 1 (0.20) | 0.35 |
| ₹2.00 Cr | 23 | 14 (0.61) | 0.50 |

Unsold at a chance of 0.5 or more: Bevon Jacobs (0.55), Daryl Mitchell (0.55), Karun Nair (0.59), Kuldeep Sen (0.53), Shivam Mavi (0.53), Umesh Yadav (0.63), Umran Malik (0.53).

Sold at a chance under 0.15: JJ Basson (0.06, ₹0.30 Cr), James Coles (0.14, ₹7.20 Cr), Paul Walter (0.15, ₹5.20 Cr).

## Price

Scored on the 67 sold players who were listed; 40 went at base price.

Band (0.1 to 0.9 quantiles; the 2026 backtest scored 0.213 pinball and 92% inside on its baseline):

| Inside | Below | Above | Pinball |
|---:|---:|---:|---:|
| 87% | 0% | 13% | 0.224 |

Price call (the site's headline price) against simply calling base price:

| Call | Median error | Within ×1.5 | Within ×2 |
|---|---:|---:|---:|
| Price call | ×2.80 | 31% | 43% |
| Base price | ×1.00 | 60% | 67% |

Called in total ₹154.45 Cr; paid ₹208.25 Cr.

Furthest under the price call:

| Player | Base | Call | Band | Paid | Buyer | History |
|---|---:|---:|---|---:|---|---|
| Siddharth Joon | ₹0.30 Cr | ₹0.30 Cr | ₹0.30 Cr to ₹3.24 Cr | ₹19.75 Cr | LSG | none usable |
| Ravi Singh | ₹0.30 Cr | ₹0.30 Cr | ₹0.30 Cr to ₹3.24 Cr | ₹3.20 Cr | SRH | calibrated |
| Bailapudi Yeswanth | ₹0.30 Cr | ₹1.60 Cr | ₹0.30 Cr to ₹3.24 Cr | ₹15.25 Cr | SRH | calibrated |
| Matheesha Pathirana | ₹2.00 Cr | ₹5.60 Cr | ₹2.00 Cr to ₹17.60 Cr | ₹28.00 Cr | MI | calibrated |
| Sonny Baker | ₹2.00 Cr | ₹5.60 Cr | ₹2.00 Cr to ₹17.60 Cr | ₹24.00 Cr | DC | calibrated |
| James Coles | ₹0.75 Cr | ₹1.80 Cr | ₹0.75 Cr to ₹6.00 Cr | ₹7.20 Cr | RR | calibrated |
| Nehal Wadhera | ₹0.30 Cr | ₹1.70 Cr | ₹0.30 Cr to ₹3.24 Cr | ₹6.00 Cr | KKR | calibrated |
| Sukhdeep Singh Bajwa | ₹0.30 Cr | ₹0.30 Cr | ₹0.30 Cr to ₹3.24 Cr | ₹1.00 Cr | DC | none usable |
| Samant Jakhar | ₹0.30 Cr | ₹1.60 Cr | ₹0.30 Cr to ₹3.24 Cr | ₹5.20 Cr | CSK | calibrated |
| Akash Deep | ₹1.00 Cr | ₹1.10 Cr | ₹1.00 Cr to ₹8.00 Cr | ₹3.20 Cr | PBKS | calibrated |

Furthest over the price call:

| Player | Base | Call | Band | Paid | Buyer | History |
|---|---:|---:|---|---:|---|---|
| Kodimela Himateja | ₹0.30 Cr | ₹3.60 Cr | ₹0.30 Cr to ₹3.24 Cr | ₹0.30 Cr | RR | calibrated |
| Vivek Shelar | ₹0.30 Cr | ₹2.60 Cr | ₹0.30 Cr to ₹3.24 Cr | ₹0.30 Cr | DC | calibrated |
| Pukhraj Mann | ₹0.30 Cr | ₹2.40 Cr | ₹0.30 Cr to ₹3.24 Cr | ₹0.30 Cr | RR | calibrated |
| Nitish Rana | ₹0.50 Cr | ₹4.00 Cr | ₹0.50 Cr to ₹4.00 Cr | ₹0.50 Cr | CSK | calibrated |
| Ashwin Hebbar | ₹0.30 Cr | ₹2.20 Cr | ₹0.30 Cr to ₹3.24 Cr | ₹0.30 Cr | DC | calibrated |
| SDNV Prasad | ₹0.30 Cr | ₹2.00 Cr | ₹0.30 Cr to ₹3.24 Cr | ₹0.30 Cr | MI | calibrated |
| Sairaj Patil | ₹0.30 Cr | ₹1.80 Cr | ₹0.30 Cr to ₹3.24 Cr | ₹0.30 Cr | KKR | calibrated |
| Raj Limbani | ₹0.30 Cr | ₹1.80 Cr | ₹0.30 Cr to ₹3.24 Cr | ₹0.30 Cr | LSG | calibrated |
| Prashant Veer | ₹0.30 Cr | ₹1.80 Cr | ₹0.30 Cr to ₹3.24 Cr | ₹0.30 Cr | CSK | calibrated |
| Aman Khan | ₹0.30 Cr | ₹1.80 Cr | ₹0.30 Cr to ₹3.24 Cr | ₹0.30 Cr | PBKS | calibrated |

## Buyer

Scored on the 67 sold players who were listed. The 2026 backtest scored 2.237 log loss and 45% top 3.

| Metric | Forecast | Uniform |
|---|---:|---:|
| Log loss | 2.274 | 2.303 |
| Top 1 | 13% | 10% |
| Top 3 | 40% | 30% |

| Team | Forecast share | Actual share |
|---|---:|---:|
| CSK | 9% | 10% |
| DC | 12% | 13% |
| GT | 8% | 4% |
| KKR | 11% | 12% |
| LSG | 11% | 12% |
| MI | 11% | 12% |
| PBKS | 9% | 10% |
| RCB | 8% | 7% |
| RR | 10% | 7% |
| SRH | 11% | 10% |

## Squad plans

Whether the plans matched what teams did. Whether the plans were good buys waits for the season.

| Team | Tier 1 targets | Tier 1 bought | Buys | Buys in any tier | Paid above own ceiling |
|---|---:|---:|---:|---:|---|
| CSK | 6 | 1 | 7 | 1 |  |
| DC | 9 | 1 | 9 | 3 | Sonny Baker (₹24.00 Cr vs ₹17.40 Cr), Paul Walter (₹5.20 Cr vs ₹3.80 Cr) |
| GT | 3 | 0 | 3 | 0 |  |
| KKR | 8 | 0 | 8 | 0 |  |
| LSG | 7 | 0 | 8 | 1 |  |
| MI | 9 | 0 | 8 | 0 |  |
| PBKS | 6 | 0 | 7 | 0 |  |
| RCB | 5 | 0 | 5 | 0 |  |
| RR | 6 | 1 | 6 | 1 |  |
| SRH | 7 | 0 | 7 | 1 |  |

Tier 1 targets of five or more teams:

| Player | Teams | Outcome |
|---|---:|---|
| Allah Mohammad Ghazanfar | 10 | unsold |
| Nitish Rana | 10 | CSK, ₹0.50 Cr |
| Pathum Nissanka | 9 | unsold |
| Mohammed Azharuddeen | 9 | unsold |
| Atharva Taide | 9 | unsold |
| Kodimela Himateja | 9 | RR, ₹0.30 Cr |
| Yash Dalal | 5 | unsold |

## Not yet scored

Season points, FMV and the ceilings are claims about the IPL 2027 season. They are scored after it ends.
