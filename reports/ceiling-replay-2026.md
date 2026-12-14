# Ceiling replay check: 2026

A **retrospective check** of the M5 ceiling engine on the 2026 auction, not a holdout. The frozen `m4-freeze` record stays in `data/backtest/2026.json` and `reports/backtest-2026.md`. These results were inspected after the auction, so they must not be used to tune the engine.

## Setup

- Market model (price band, P(sold)): fitted on 2023, 2024, 2025.
- Season points: the committed points source, fitted on the seasons before 2026.
- FMV curve: `power_liquidity` refitted on the 2023, 2024 auctions only (a = -4.424683, b = 0.751975), because the served curve includes 2026 prices.
- Each team is replayed on its own through the 77 sold lots in `sales.csv` row order, which is not true lot order. It may buy a player at his real price if the rules allow. Rivals are not re-simulated.
- Unsold players are left out: they have no realised season to score.
- A squad short of the minimum at the end is filled with filler at the lowest base price, scoring nothing.
- Score: realised 2026 IPL season points of the players bought. Unlinked players score nothing.

Strategies:

- **Ceilings**: buy when the price is within the market cap and the team's best plan over the players still to come prefers buying. Never buys an uncalibrated player.
- **Band median**: buy when the price is at most the price band's median.
- **FMV median**: buy when the price is at most the FMV median.
- **Real buys**: what the team actually bought, for reference.

## Result

- Legal squads: 40 of 40 runs.
- Ceilings beat band median for 5 of 10 teams, and FMV median for 9 of 10.
- League total points: ceilings 9678, band median 8614, fmv median 6310, real buys 7106.

Each cell: realised points (players bought, spend).

| Team | Ceilings | Band median | FMV median | Real buys |
|---|---:|---:|---:|---:|
| CSK | 1520 (9, ₹32.85 Cr) | 924 (9, ₹11.55 Cr) | 595 (9, ₹10.45 Cr) | 463 (9, ₹41.00 Cr) |
| DC | 871 (8, ₹18.75 Cr) | 1141 (8, ₹11.50 Cr) | 595 (8, ₹9.55 Cr) | 1345 (8, ₹21.45 Cr) |
| GT | 1300 (5, ₹10.80 Cr) | 378 (5, ₹7.50 Cr) | 378 (5, ₹7.50 Cr) | 671 (5, ₹10.95 Cr) |
| KKR | 1648 (13, ₹48.85 Cr) | 1695 (13, ₹15.15 Cr) | 1149 (13, ₹12.35 Cr) | 1882 (13, ₹63.85 Cr) |
| LSG | 871 (6, ₹17.00 Cr) | 924 (6, ₹9.50 Cr) | 595 (6, ₹8.50 Cr) | 716 (6, ₹18.40 Cr) |
| MI | 554 (5, ₹2.40 Cr) | 378 (2, ₹2.75 Cr) | 378 (2, ₹2.75 Cr) | 221 (5, ₹2.20 Cr) |
| PBKS | 516 (4, ₹6.80 Cr) | 378 (4, ₹5.50 Cr) | 378 (4, ₹5.50 Cr) | 815 (4, ₹8.00 Cr) |
| RCB | 428 (8, ₹14.00 Cr) | 932 (8, ₹7.85 Cr) | 378 (8, ₹8.45 Cr) | 583 (8, ₹16.15 Cr) |
| RR | 428 (9, ₹13.55 Cr) | 932 (9, ₹6.45 Cr) | 932 (9, ₹7.05 Cr) | 355 (9, ₹13.40 Cr) |
| SRH | 1542 (10, ₹22.55 Cr) | 932 (10, ₹8.45 Cr) | 932 (10, ₹9.05 Cr) | 55 (10, ₹20.05 Cr) |

Illegal squads: none.

## Reading

One season of realised points is noisy, and a few players decide most cells. The replay assumes the team could have bought each player at the price he really went for, and that his season would have been the same in its squad. Treat the comparison as a sanity check of the engine, not as evidence that its ceilings are accurate.
