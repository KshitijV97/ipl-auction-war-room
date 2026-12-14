---
title: A name fallback must be unique within the pool, not just the roster
date: 2026-12-06
last_updated: 2026-12-14
category: logic-errors
module: stage-1 valuation
problem_type: logic_error
component: data_model
symptoms:
  - "Two different 2024 feed players, Mujeeb Rahman and Mustafizur Rahman, resolved to the same Cricsheet id"
  - "Both sale prices entered the FMV fit divided by one predicted season points value"
  - "Links that were unique in the Cricsheet register still collided inside the auction pool"
root_cause: data_integrity
resolution_type: code_fix
severity: high
tags: [valuation, identity, name-matching, cricsheet]
---

# A name fallback must be unique within the pool, not just the roster

## Problem

The stage-1 identity fallback matched a pool player to a Cricsheet person by surname plus first initial, and checked only that one active Cricsheet person carried that key. It never checked whether one Cricsheet id was being handed to more than one pool player. In the 2024 pool, **Mujeeb Rahman** and **Mustafizur Rahman** both reduced to `(rahman, m)` and both resolved to `0a8fce53`. Both were sold, so two sale prices (both 200 lakh) were divided by one prediction in the FMV fit, and `value_pool` gave them identical valuations.

## Symptoms

- Two feed players with different full names shared one `cricsheet_id` in the 2024 pool.
- `auction_rate` fitted the FMV median from two sale prices against the same predicted points.
- Pool match counts included links that passed the roster uniqueness test but collided inside the pool.

## What Didn't Work

- Checking `len(loose) == 1` against the Cricsheet roster. That proves one Cricsheet person matches the key, not that one pool player owns the resulting id. The unit that must be unique is the assignment, not the candidate list.
- Relying on the exact-name tier. "Mujeeb Rahman" and "Mustafizur Rahman" are different full names, so exact matching found nothing and both dropped to the loose tier.
- Relying on the override file. `data/valuation/id_overrides.csv` was header-only, so a wrong link had no escape hatch.

Session history shows the same fragility earlier: building the 2026 dataset stalled on six players whose names are spelled differently on iplt20.com and Wikipedia, which required a bespoke mapping and a name normaliser (session history). Cross-source name resolution is the weak point; the Cricsheet collision is a larger instance of it.

## Solution

`match_players` now resolves in one pass and enforces pool-level uniqueness (`src/auction/valuation/identity.py:126`). The snippet below is the PR #5 version; the current function also has an alternate-name tier, a blank-override rule and carried links, and tags the loose tier `"initial"`:

```python
resolved = []                      # overrides first, then unique exact names
for player in players:
    cricsheet_id = overrides.get(player.player_id)
    kind = "override"
    if cricsheet_id is None:
        exact = by_name.get(norm(player.name), [])
        if len(exact) == 1:
            cricsheet_id, kind = exact[0], "exact"
        else:
            kind = "ambiguous" if exact else "none"
    resolved.append([player, cricsheet_id, kind])

used = {cid for _, cid, _ in resolved if cid}
# loose keys only for players still unmatched, and only when the pool uses
# the key once, one active person matches, and the id is not already used
groups = {}
for index, (player, _, kind) in enumerate(resolved):
    if kind == "none":
        key = (surname_key(player.name), first_initial(player.name))
        groups.setdefault(key, []).append(index)
for key, indexes in groups.items():
    candidates = by_surname.get(key, [])
    if len(indexes) == 1 and len(candidates) == 1 and candidates[0] not in used:
        resolved[indexes[0]][1] = candidates[0]
        used.add(candidates[0])
```

Tests cover both collision shapes: two pool players sharing a loose key stay unmatched (`tests/test_valuation_identity.py:32`), and a loose match cannot reuse an id claimed by an exact match (`:46`).

## Why This Works

Uniqueness is a property of the finished assignment, not of the candidate list. The `used` set stops a loose link from reusing an id already claimed by an override or exact match; duplicate override/exact rows may still share an id, which the legitimate Shashank Singh duplicate depends on. The group check makes the auction pool the unit for the loose tier: if two pool players reduce to the same key, neither link fires. An ambiguous exact name now stops at `"ambiguous"` instead of falling through to a looser tier that would guess.

After the fix, 2024 pool matches fell from 199 to 196 and 2025 from 328 to 321; sold-player coverage is 65.3% and 68.7% in those years. Every dropped link was a duplicate assignment to a colliding id, so at most one per colliding group could be right; several (Mujeeb Rahman, Akhil Rawat, Atif Mushtaq) are demonstrably wrong. The feed's legitimate duplicate "Shashank Singh" (one person listed twice under two feed ids) still shares an id through exact matching; the rule targets loose links between different names, not duplicate feed rows for the same name.

## Prevention

- Test the assignment property, not the candidate count. The regression should assert that two different pool names never share a loose-linked `cricsheet_id`, and that a loose link never takes an id already claimed exactly.
- Treat a Cricsheet id as single-use per pool. When adding another fallback tier, carry the `used` set through it.
- Guard the last-resort tier hardest. In this pipeline neither Cricsheet register key reliably identifies the feed's `player_id`: `key_bcci` never equals it, and `key_pulse` string-matches many ids but points at different people (recorded in `src/auction/valuation/identity.py`). Name matching therefore carries the whole load. The collision rule stops two pool players sharing an id, but it cannot tell whether a unique loose link is the right person (next section).
- Keep ambiguity unresolved. An ambiguous or colliding name goes to the R10 prior, matching the project's stance of refusing to guess when data is ambiguous (session history).

## Unique is not correct (update, 14 Dec 2026)

The collision rule made every loose link unique, and loose links were still wrong. Fixing P1-5 (PR #25) and then spot-checking all 74 loose links in the 2027 pool found seven wrong ones, and every wrong link found in that work came from this tier:

- Mangesh Yadav linked to MP Yadav (2026), and Abhilash Shetty to Adhitya Shetty (2025).
- Kuldip Yadav linked to India's Kuldeep Yadav, and Vijay Kumar to Virendra Kumar of Israel.
- Navpreet Singh linked to Nirmaljit Singh of Cambodia, Atif Mushtaq to Abid Mushtaq, and Divansh Rawat to D Rawat of Costa Rica.

Atif Mushtaq is the same player this doc lists above as a dropped collision: once the collision went away, the tier linked him again, to another wrong person.

**Why uniqueness cannot catch these.** "Active" means any Cricsheet match in the two years before the auction, which includes associate nations and other domestic leagues. When the real player has no Cricsheet record at all, which is common for uncapped Indian players, the only active person with that surname and initial is unique and wrong. Nothing inside the name data can tell the two apart.

**What catches them.** Compare each loose link against the official auction list: the player's state association, nationality, last IPL team and specialism, against the Cricsheet person's teams, spelled-out first name and balls bowled. Of the 74 checked links, 65 agreed on state, country or IPL team, and 5 overseas players appeared only in their home country's domestic league, which fits. The wrong ones disagree outright: a Punjab bowler linked to a Cambodia player who has never bowled.

**How to fix one.** Add a row to `data/valuation/id_overrides.csv` with a blank `cricsheet_id` and a note naming the wrong person's Cricinfo id. A blank override means "deliberately unlinked" and stops every tier, carried links included (`tests/test_valuation_identity.py`, `test_a_blank_override_leaves_the_player_unlinked`). When the right person is in Cricsheet, give their id instead. An unlinked player gets the no-history prior, which is better than another player's record.

**When to repeat it.** Spot-check the `source == "initial"` links whenever a new pool is linked: a new target pool, or a target year converted into a recorded year after its auction. No automated check holds this yet, because the repo has no nationality or state for Cricsheet people. A check would first need that data, which is product work.

## Related Issues

- Originating plan: `docs/plans/2026-12-06-2047-feat-stage1-valuation-plan.md` (U3, KTD11).
- Adjacent learning: `docs/solutions/logic-errors/baseline-no-history-flag.md` covers the no-history flag that consumes the same `cricsheet_id`.
- The collision fix landed in PR #5. The carried links, blank overrides and spot-check blocks landed in PR #25, recorded in `docs/plans/2026-12-12-p1-5-p1-6-decisions.md`.
