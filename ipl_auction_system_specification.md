# IPL Auction: System Specification & ML Problem Formulation

**Target Consumer:** Automated Statistical & Machine Learning Coding Harness  
**Domain:** Sequential, Multi-Agent, Open Ascending-Bid (English) Auction under Hard Resource & Combinatorial Constraints  
**Cycle Reference:** TATA IPL 2025--2027 Player Regulations

---

## 1. Mechanism & Execution Flow (State Machine)

The IPL Auction is a sequential English (open ascending-bid) auction conducted over discrete **Sets** of players.

1. **Pre-Auction State Initialization:**
   * Eligible Indian and overseas players register with a self-selected **Base Price** $b_i$.
   * Franchises submit **Retentions** (existing squad players kept before the auction), deducting their contracted or slab salaries from the starting purse $B_t(0)$.
   * The governing body (BCCI) partitions the shortlisted pool into ordered **Sets** grouped by status and role (e.g., Marquee, Capped Batters, Capped Bowlers, Capped All-Rounders, Capped Wicketkeepers, and Uncapped variants).
2. **Sequential Bidding Loop (Per Player $i$):**
   * The auctioneer announces player $i$ at base price $b_i$.
   * Franchises $t \in \{1, \dots, 10\}$ raise paddles to bid in fixed discrete increments $\Delta(p)$ that scale with the current bid $p$ (smaller increments below ₹1 Cr, larger increments at higher tiers).
   * **Termination:** When no franchise outbids the current leader $t^*$ at price $p_i^*$, the gavel falls:
     * If at least one bid $p \ge b_i$ occurred: Player $i$ is assigned to $t^*$, and $B_{t^*} \leftarrow B_{t^*} - p_i^*$.
     * If zero bids occurred: Player $i$ is marked `UNSOLD`.
   * **Right to Match (RTM) [Mega Auctions Only]:** In Mega Auctions, the player's previous franchise may exercise an RTM card to match $p_i^*$ (subject to the winning bidder's final counter-offer rules under 2025--2027 regulations). RTM cards are not ordinarily available in Mini Auctions.
3. **Accelerated Round:**
   * After initial sets conclude, franchises submit a short list of remaining or previously `UNSOLD` players to re-enter the auction at rapid pace until all squads satisfy minimum size constraints or budgets are exhausted.

---

## 2. System Participants (Agents)

* **Franchise Bidding Tables ($N = 10$ competing agents):** Each table consists of owners, head coaches, scouts, and performance analysts. Agents act as utility maximizers under private valuations, shared public budgets, and imperfect information regarding rival valuations.
* **Player Pool ($M$ items):** Partitioned by:
  * $\text{origin}_i \in \{\text{Indian}, \text{Overseas}\}$
  * $\text{cap\_status}_i \in \{\text{Capped}, \text{Uncapped}\}$ (Note: Indian players who have not played international cricket in the preceding 5 calendar years and hold no BCCI central contract revert to `Uncapped`)
  * $\text{primary\_role}_i \in \{\text{Batter}, \text{Bowler}, \text{All-Rounder}, \text{Wicketkeeper}\}$
* **Auctioneer (Mechanism Controller):** Enforces bid increments, set order, and gavel finality.

---

## 3. Pre-Auction Agent Preparation (Feature & Strategy Generation)

Franchises construct their decision policies prior to $t = 0$ using:
* **Scouting & Telemetry Ingestion:** Aggregating ball-by-ball performance data from IPL, international T20s, and Indian domestic/state leagues.
* **Gap Analysis:** Mapping retained players onto an ideal Playing XI + Impact Player template (e.g., powerplay bowler, death-over specialist, spin-hitter) to define role-specific demand vectors.
* **Valuation & Reservation Pricing:** Estimating a fair market value $\hat{v}_{t,i}$ and a hard walk-away ceiling (reservation price) for each target, factoring in injury history and international availability.
* **Mock Auctions & Contingency Trees:** Simulating order-dependent scenarios (e.g., if Player A exceeds ₹12 Cr, pivot budget to Player B + Player C).
* **Price-Inflation Tactics:** Deliberately bidding on rival targets to drain competitors' remaining purses $B_{t'}$ before key sets arrive.

---

## 4. Hard Constraints (Optimization Boundaries)

Any solver, simulator, or recommendation engine must enforce the following non-negotiable feasibility constraints for every franchise $t$ (per 2025--2027 IPL Regulations):

| Constraint Parameter | Mathematical Bound | Notes |
| :--- | :--- | :--- |
| **Auction Purse ($B_t$)** | $\sum_{i \in S_t} p_i \le B_{\max}$ | ₹120 Cr (2025), **₹125 Cr (2026)**, **₹130 Cr (2027)** |
| **Total Salary Cap** | $\text{Purse} + \text{Match Fees} + \text{Perf. Pay}$ | ₹146 Cr (2025), ₹151 Cr (2026), ₹157 Cr (2027); match fee is ₹7.5 Lakh/match |
| **Squad Size ($|S_t|$)** | $18 \le |S_t| \le 25$ | Hard upper bound of 25 players |
| **Overseas Squad Cap** | $\sum_{i \in S_t} \mathbb{I}(\text{overseas}_i) \le 8$ | Max 8 overseas players in the full squad |
| **Overseas Playing XI Cap** | $\sum_{i \in XI_t} \mathbb{I}(\text{overseas}_i) \le 4$ | Max 4 overseas players in any active Playing XI |
| **Minimum Remaining Budget** | $B_t(\text{rem}) \ge \max(0, 18 - |S_t|) \cdot b_{\min}$ | Must retain enough purse to fill remaining mandatory slots at minimum base price |
| **Mega Auction Retentions** | $\le 6$ total (Retentions + RTM) | Max 5 capped, max 2 uncapped (Mega Auction only; Mini Auctions have no 6-player retention cap) |

---

## 5. Prior ML, Deep Learning & LLM Approaches

Existing implementations fall into four technical categories:

1. **Tabular Regression for Price Prediction:** Random Forests, XGBoost, Support Vector Regression (SVR), and Linear/Ridge models trained on career T20 stats, age, nationality, and base price to predict final sold price $p_i^*$.
   * *Known Failure Mode:* Purely static player-attribute models exhibit severe overfitting and low out-of-sample $R^2$ (often near $0$ or negative in recent empirical tests) because they ignore real-time auction state, rival purse liquidity, and set ordering.
2. **Unsupervised Clustering & Role Valuation:** K-Means clustering and Multi-Criteria Decision Making (MCDM) frameworks (e.g., TOPSIS, DEA) used to tier players, set base prices, and identify undervalued domestic talent.
3. **Constrained Optimization & Dynamic Bidding:** Integer Linear Programming (ILP) / Knapsack formulations to select optimal squads under budget and overseas constraints, paired with dynamic programming or real-time re-optimization after every gavel fall.
4. **LLM / Agentic Decision Support:** Prototypes using LLMs as qualitative scouting aggregators (parsing injury news, pitch reports, and domestic form) or as multi-agent auction simulators, though production franchises rely primarily on deterministic statistical models and proprietary ball-by-ball analytics engines.

---

## 6. Relevant Academic Literature

* **Hedonic Pricing & Attribute Valuation:**
  * *Rastogi, S. K., & Deodhar, S. (2009).* "Player Pricing and Valuation of Cricketing Attributes: Exploring the IPL Twenty20 Vision."
  * *Depken, C. A., et al. (2010).* Economic valuation of IPL players as a function of quantitative performance, experience, and personal characteristics.
  * *Karnik, A. (2010).* Franchise valuation inefficiencies in IPL auctions.
* **Machine Learning & Economic Value Creation:**
  * *Malhotra, A. (2022).* "A comprehensive approach to predict auction prices and economic value creation of cricketers in the Indian Premier League (IPL)." *Journal of Sports Analytics*, 8(3), 149--170.
  * *J. Rani P., Kulkarni, A., et al. (2020).* "Prediction of Player Price in IPL Auction Using Machine Learning Regression Algorithms." *IEEE CONECCT*.
  * *Punjabi, K., Lekha, J., & Sweety (2024).* "IPL Player Valuation: A Data-Driven Approach for Efficient Auctions Using K-Means Clustering." *IEEE Conference*.
* **Game Theory, Winner's Curse & Mechanism Design:**
  * *Singh, S., Gupta, S., & Gupta, V. (2010).* "Dynamic Bidding Strategy for Players Auction in IPL."
  * *Devanur, N. R.* "IPL Player Auctions, a better way." (Analyzes systemic ordering bias in sequential IPL auctions).
  * *Singh, I. (2026).* "The Winner's Curse in the IPL Auction." *Haverford College Department of Economics*.
* **Operations Research & Player Selection:**
  * *Adhikari, A., Majumdar, A., Gupta, G., & Bisi, A. (2018/2020).* "An innovative super-efficiency data envelopment analysis, semi-variance, and Shannon-entropy-based methodology for player selection: evidence from cricket." *Annals of Operations Research*.

---

## 7. Reliably Predictable Targets (2026 Backtest & 2027 Inference)

Treat the concluded **IPL 2026 Mini Auction** (₹125 Cr purse, 77 sold players) as the **validation/backtest split**, and the **IPL 2027 Mini Auction** (December 16, 2026, ₹130 Cr purse) as the **live inference target**.

Target high-signal, lower-variance quantities rather than raw MSE point-estimates of $p_i^*$:

1. **Binary Acquisition Probability $P(\text{Sold}_i = 1)$:**
   * Driven by base price $b_i$, recent T20 workload, domestic/overseas slot scarcity, and role demand.
2. **Price Tier / Quantile Classification:**
   * Bucketed price bands (`Unsold`, `Base--₹1 Cr`, `₹1--5 Cr`, `₹5--10 Cr`, `> ₹10 Cr`) or quantile regression for $\tau \in \{0.10, 0.50, 0.90\}$.
3. **Expected Next-Season Performance (WAR / Fantasy Points):**
   * Target $\mathbb{E}[\text{Impact}_i]$ adjusted for phase of play (powerplay, middle, death).
   * Converts the problem to computing Fair Market Value ($\text{FMV}_i$) and flagging overpayment/underpayment deltas:
     $$\Delta_i = p_i^* - \text{FMV}_i$$
4. **Franchise-Specific Demand Probability $P(t^* = t \mid \text{Squad}_t, B_t)$:**
   * Conditioned on each team's retained roster gaps and remaining purse $B_t$.
5. **Purse Liquidity & Set-Order Inflation Factor:**
   * Modeling the decay curve of average winning bid per set as aggregate league purse $\sum_{t=1}^{10} B_t$ depletes across the auction timeline.

---

## 8. Recommended Pipeline Architecture

Structure the solver as a **two-stage decoupled pipeline**:

1. **Stage 1 -- Intrinsic Valuation Engine (Supervised ML):**
   * Train role-specific gradient-boosted models (LightGBM/XGBoost) on ball-by-ball historical data (e.g., Cricsheet) to predict next-season **Wins Above Replacement (WAR)** or **Expected Fantasy Points** $\hat{y}_i$ with uncertainty intervals.
2. **Stage 2 -- Dynamic Market & Constrained Allocation Engine (Simulation + Optimization):**
   * **Input:** $\hat{y}_i$ and current auction state vector:
     $$S(k) = \{B_1(k), \dots, B_{10}(k), \text{Slots}_1(k), \dots, \text{Slots}_{10}(k), \text{SetIndex}(k)\}$$
   * **Solver:** Run Monte Carlo rollouts of the sequential English auction or solve an **Integer Linear Program (ILP)** at each step $k$ to output the optimal maximum bid ceiling $p_{t,i}^{\max}$ maximizing expected squad $\sum_{i \in S_t} \hat{y}_i$ subject to all Section 4 hard constraints.