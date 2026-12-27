---
title: Scorecard initials cannot link famous players; use Cricsheet's alternate names
date: 2026-12-07
category: logic-errors
module: stage-1 valuation
problem_type: data_integrity
component: identity
symptoms:
  - "2026 pool 42% linked; Cameron Green, Steve Smith, Wanindu Hasaranga and Finn Allen valued from the no-history prior"
  - "Cameron Green's 2026 FMV was 472 lakh against a 2520 lakh price"
  - "Two 2024 feed players named Shashank Singh shared one Cricsheet id"
root_cause: data_integrity
resolution_type: code_fix
severity: high
tags: [valuation, identity, name-matching, cricsheet]
---

# Scorecard initials cannot link famous players; use Cricsheet's alternate names

## Problem

Cricsheet's `people.csv` stores scorecard names (`C Green`, `SPD Smith`). The
feed stores full names. With only exact names and a surname-plus-first-initial
fallback, `Cameron Green` reduced to `(green, c)`. That key matches both
`C Green` and `CJ Green` (Chris Green), who are both active, so he stayed
unlinked. The same happened to many established internationals. Unlinked
players get the role prior, so the most expensive valuations were the least
grounded.

Separately, the exact tier never checked that one Cricsheet id went to one pool
player. The 2024 pool has two different feed players named Shashank Singh, and
both took the same id.

## What didn't work

- **The register keys.** `key_bcci` matches none of the feed ids, and
  `key_pulse` collides with unrelated people (see the identity module
  docstring).
- **A looser fallback.** Loosening the initial rule trades misses for wrong
  links, and a wrong link is worse than the prior.

## Solution

- `scripts/build_valuation_data.py` now also downloads Cricsheet's
  `register/names.csv` (alternate names) and commits a subset for the people in
  `people.csv`.
- `identity.match_players` tries an exact alternate name, unique among people
  active in the two years before the auction, between the exact scorecard name
  and the loose key. Every tier hands an id to at most one pool player, and an
  exact name cannot take an id that an override already holds.
- Hand-checked overrides, each with its cricinfo id in the note, cover spelling
  variants among sold players priced at 2 Cr or more: Rasikh Dar is Rasikh
  Salam, Auqib Dar is Auqib Nabi, Syed Khaleel Ahmed is KK Ahmed, and so on.

Match rates rose in every year (2026 pool: 0.417 to 0.463). The 2026 backtest
record predates this and is not re-run.

## Reading "unlinked" correctly

Most players still unlinked are new, not missed. Kartik Sharma, Prashant Veer,
Gurjapneet Singh and Kumar Kushagra exist in Cricsheet, but had no matches in
the two years before their auction, so the no-history prior is correct for
them. Check the activity window before adding an override.

## Prevention

- Measure the link rate for sold players by price, not only the pool rate. A
  low rate among expensive players is a defect; among cheap uncapped players it
  is expected.
- Uniqueness is a property of the assignment (one id per pool player) in every
  tier, not of the candidate list.
