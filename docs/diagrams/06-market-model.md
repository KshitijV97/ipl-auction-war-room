# 6. Market model

Predicts how the auction market behaves, using only facts known before the auction. Code is in [`src/auction/market`](../../src/auction/market). Requirements and decisions are in the [market model plan](../plans/2026-12-06-1837-feat-market-model-baseline-plan.md).

## Three models behind one call

```mermaid
flowchart TB
  DATA["data/2023, 2024, 2025<br/>(features.load_market_year)"] --> MY["MarketYear<br/>PlayerRow, TeamRow, Outcome kept apart"]
  MY --> PRICE["PriceModel<br/>quantile regression on log(price / base)<br/>q10, q50, q90, given the player sells"]
  MY --> SOLD["SoldModel<br/>logistic regression<br/>P(sold) on the floor, or on the shortlist"]
  MY --> BUY["BuyerModel<br/>conditional logit over eligible teams<br/>purse, open slots, open overseas slots"]
  PRICE --> PRED["predict.predict(players, on_floor, teams)"]
  SOLD --> PRED
  BUY --> PRED
  PRED --> OUT["Prediction per player:<br/>price_lakh (q10, q50, q90)<br/>p_sold (or None)<br/>buyer: team to probability"]
```

## Baselines each model must beat

```mermaid
flowchart LR
  P1["PriceModel"] -.compared with.-> PB["PriceBaseline<br/>quantiles by base-price band"]
  S1["SoldModel"] -.compared with.-> SB["SoldBaseline<br/>sale rate by base-price band"]
  B1["BuyerModel"] -.compared with.-> UB["UniformBuyer<br/>equal odds across eligible teams"]
```

## Who counts as an eligible buyer

```mermaid
flowchart TB
  T(["Team and player"]) --> A{"Team purse at least<br/>player base price?"}
  A -- no --> X["Not eligible"]
  A -- yes --> B{"At least one open slot?"}
  B -- no --> X
  B -- yes --> C{"Player overseas?"}
  C -- no --> OK["Eligible"]
  C -- yes --> D{"Open overseas slot?"}
  D -- yes --> OK
  D -- no --> X
```

Eligibility uses the pre-auction snapshot and base price, never the final price.

## Leave-one-auction-out evaluation

```mermaid
flowchart TB
  Y["Auctions 2023, 2024, 2025"] --> F1["Fold: test 2023, train 2024 + 2025"]
  Y --> F2["Fold: test 2024, train 2023 + 2025"]
  Y --> F3["Fold: test 2025 (mega, diagnostic only)<br/>train 2023 + 2024"]
  F1 --> S["Score model and baseline<br/>report row counts"]
  F2 --> S
  F3 --> S
  S --> REP["reports/market-model-baseline.md"]
  G["HoldoutError if 2026 appears<br/>in any fold before the backtest record exists"] -.-> F1
```

## Current findings

| Question | Result |
|---|---|
| Which team buys? | Usable, narrowly: beats the uniform baseline. |
| What price band? | No better than a base-price lookup. |
| Will the player sell? | Usable, narrowly: P(sold \| shortlisted) beats the base-price-band sale rate in both verdict folds. The 2026 record predates this model and still says not evaluable. |

Details and numbers are in [`reports/market-model-baseline.md`](../../reports/market-model-baseline.md).
