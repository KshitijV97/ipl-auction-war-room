# Diagrams

Mermaid diagrams that explain how Auction War Room fits together. GitHub renders them inline. Read them in order for a guided tour, or jump to the part you care about.

| # | Diagram page | Answers | Diagram types |
|---|---|---|---|
| 1 | [System overview](01-system-overview.md) | What does the project do, what are its layers, how far along is it? | context flow, question map, milestone progress |
| 2 | [Package architecture](02-package-architecture.md) | How is `src/auction` organised and what depends on what? | module dependency graph |
| 3 | [Data pipeline](03-data-pipeline.md) | Where does each dataset come from and how is it checked? | pipeline flow, ER diagram of the replay inputs |
| 4 | [Rules engine and replay](04-rules-engine-and-replay.md) | How is a purchase checked, and how is a real auction replayed? | component flow, check map, replay loop, sequence |
| 5 | [Player valuation](05-valuation-pipeline.md) | How does ball-by-ball history become a value in lakh, and when is the model trusted? | pipeline flow, class diagram, decision flows |
| 6 | [Market model](06-market-model.md) | How are sale, price and buyer predicted and evaluated? | model flow, eligibility decision, fold layout |
| 7 | [Backtest and hold-out guard](07-backtest-and-holdout-guard.md) | How is 2026 kept clean and scored exactly once? | state diagram, run flow, sequence |
| 8 | [CI and testing](08-ci-and-testing.md) | What runs on every pull request? | job flow, test map |

## Suggested paths

- **New to the project:** read [How this was built](../learning-pathway.md), then 1 and 7 for the ideas that make the results trustworthy.
- **Want to run or extend a model:** 2, 3, then 5 or 6.
- **Care about the auction rules:** 4.

Each page links to the code and to the plan that holds its requirements. Plans are listed in the [documentation index](../../README.md#documentation-index).

## Editing

Diagrams are plain Mermaid in fenced code blocks, so they diff and review like code. When a module, data file or rule changes, update the matching page in the same pull request.
