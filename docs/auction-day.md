# Auction day cheat sheet (16 December 2026)

The published sheet, [`reports/ceilings-2027.md`](../reports/ceilings-2027.md), gives each team's ceilings before the first lot. Once a team has bought players or lost targets, re-plan it from its live state with `replan`. It takes about 35 seconds and changes nothing on disk unless you pass `--out`.

## Before the first lot

1. From the repo root, warm up the environment once (the first run installs packages):

   ```bash
   uv run --python 3.12 --extra model python -m auction replan --help
   ```

2. Create an empty gone file, one player per line, for players sold to *any* team or withdrawn:

   ```bash
   touch gone-2027.txt
   ```

## After each lot you care about

1. Add the player to `gone-2027.txt` (one per line; `#` starts a comment):

   ```text
   Ghazanfar        # DC, 9.50 Cr
   Deepak Chahar    # MI
   ```

2. Re-plan your team:

   ```bash
   uv run --python 3.12 --extra model python -m auction replan 2027 CSK --purse 13.05cr --open-slots 3 --open-overseas 1 --gone-file gone-2027.txt
   ```

3. Check the "Read as gone" line at the top of the output: it lists the full names the file was read as.

## The numbers you type

- **Team**: its code, any case: CSK, DC, GT, KKR, LSG, MI, PBKS, RR, RCB, SRH.
- **`--purse`**: purse left, in lakh (`1305`) or crore with `cr` (`13.05cr`). ₹1 Cr = 100 lakh.
- **`--open-slots`**: 25 minus the players the team now holds.
- **`--open-overseas`**: 8 minus the overseas players the team now holds.
- **Players** (`--gone` or the gone file): a full name, a player id, or a last name only one player in the pool has. Case and spacing do not matter.

Each team's state before the first lot, from [`data/2027/teams.csv`](../data/2027/teams.csv):

| Team | Purse | Squad | Open slots | Overseas held | Open overseas |
|---|---:|---:|---:|---:|---:|
| CSK | ₹28.05 Cr | 19 | 6 | 6 | 2 |
| DC | ₹39.50 Cr | 16 | 9 | 4 | 4 |
| GT | ₹8.75 Cr | 22 | 3 | 6 | 2 |
| KKR | ₹41.65 Cr | 17 | 8 | 5 | 3 |
| LSG | ₹47.45 Cr | 18 | 7 | 5 | 3 |
| MI | ₹30.25 Cr | 16 | 9 | 6 | 2 |
| PBKS | ₹18.60 Cr | 19 | 6 | 6 | 2 |
| RR | ₹27.05 Cr | 19 | 6 | 5 | 3 |
| RCB | ₹14.15 Cr | 20 | 5 | 7 | 1 |
| SRH | ₹40.15 Cr | 18 | 7 | 5 | 3 |

After each purchase: purse minus the price, open slots minus 1, and open overseas minus 1 if he is overseas.

## When it refuses

`replan` checks what you typed before the slow part, so a mistake costs a second, not half a minute. It lists every problem at once:

- **`X is not in the pool (did you mean Y?)`**: a spelling slip; use the suggested name.
- **`X could be any of: …`**: that last name is shared; type the full name.
- **`unknown team`**: use a code from the table above.
- **`… is outside 0 to …`**: a purse or slot count higher than the team had before the auction, or negative; usually a typing slip (lakh typed as crore, or the other way).
- **`cannot cover the … reserve`**: the purse is below what the team needs to fill its minimum squad at ₹30 L each; recheck the purse and open slots.

## Reading the output

Tiers, ceilings and limits mean the same as in the published sheet: bid up to the **Ceiling**, and **Set by** names the limit that binds. Tier 2 and 3 are backups if tier 1 targets go elsewhere. Uncalibrated players (no usable history) are not re-planned: use their band-only ceiling from the published sheet, capped by what the team can legally bid.

The ceilings are an untested walk-away guide ([readiness note](../reports/readiness-2027.md)). Every team uses the same player values, so judgement on squad fit comes on top.
