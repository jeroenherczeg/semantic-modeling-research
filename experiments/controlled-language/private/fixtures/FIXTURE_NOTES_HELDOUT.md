# Held-out fixtures: notes

Files: `conflict_cases_heldout.jsonl` (48), `glossary_change_cases_heldout.jsonl` (6),
`validate_cases_heldout.py` (passes: `.venv/bin/python experiments/controlled-language/private/fixtures/validate_cases_heldout.py`).

Base: only the 90 observations in `observations/_heldout/sample.jsonl`. Authored without looking at any
candidate system, model, encoded evaluation or result. All cases are synthetic; the claims describe
hypothetical changes, not facts about the real software.

## Quotas achieved

| | required | achieved |
|---|---|---|
| cases | 48, 8 per repo | 48, 8 per repo |
| labels per repo | 4 conflict / 4 compatible | 4 / 4 in all six repos |
| shapes | about half each | addition 25, two-branch 23 |
| conflicts: negation / prohibition vs obligation | >= 5 | 7 |
| conflicts: numeric (units, boundaries) | >= 5 | 6 |
| conflicts: temporal / ordering / timeouts | >= 5 | 6 |
| conflicts: authorization or state/lifecycle | >= 4 | 5 (1 authorization, 4 state-lifecycle) |
| conflicts with different terminology | >= 12 of 24 | 15 |
| compatible hard controls | >= 15 of 24 | 23 |
| compatible with term collision | >= 6 | 10 |
| compatible equivalent rewrites | - | 6 (one per repo) |
| glossary-change cases | 6, one per repo | 6 |

Per repo (addition conflict / addition compatible / two-branch conflict / two-branch compatible):
calcom 2/2/2/2, outline 3/1/1/3, medusa 2/2/2/2, redis 3/2/1/2, fastapi 2/2/2/2, sentry 2/2/2/2.

Operations: 54 `add`, 17 `modify`. Modify claims were produced by exact substring replacement on the
original claim, so they restate the whole claim with only the intended change. Two addition conflicts
are modify-shaped (NH-RED-01, NH-FA-02).

## Conventions

- `conflict_type`: `negation`, `numeric`, `temporal`, `authorization`, `state-lifecycle`; `none` for compatible.
  Secondary aspects are in `tags` (`unit-conversion`, `boundary`, `ordering`, `timeout`, `paraphrase`, ...).
- `terminology` is `same`/`different` for conflicts and `n/a` for compatible cases.
- `contradicts` is filled only for `addition` conflicts (existing observations other than the modified one).
  For `two-branch` conflicts it is empty: the contradiction is between the two branches, and each branch
  alone is consistent with main.
- Compatible tags: `hard-control`, `equivalent-rewrite`, `term-collision`, `independent-condition`,
  `different-quantity`.
- New observation ids are `<PREFIX>-Xnn`, unique across the file.
- Two-branch conflict patterns: (i) one branch changes a value and the other adds a rule that only holds
  for the old value (NH-CAL-03, NH-OUT-04, NH-MED-02, NH-RED-04, NH-FA-03, NH-FA-04, NH-SEN-03);
  (ii) both branches fill the same gap in main with opposite rules (NH-CAL-04, NH-MED-04, NH-SEN-04).

## Least-certain labels

1. **NH-FA-07 (compatible)** - branch a says the same callable with different OAuth2 scope lists is called
   once per list. FA-001 says "the same dependency" is called once per request. I read FA-001 as "same cache
   key" (FA-007 already shows other key components), but a literal reader could call this a conflict with FA-001.
2. **NH-CAL-03 (conflict)** - branch b says "offered to other bookers again no later than 10 minutes"; the
   conflict assumes a reservation blocks the slot for its whole lifetime (15 min in branch a). Main does not
   spell out the reserved-slot filter in the 15 sampled claims (only CAL-009's contrast note mentions it).
3. **NH-FA-02 (conflict, modify)** - contradiction with FA-009 rests on the parenthetical "(default)" and with
   FA-029 on "opt in to early exit". Definite in my reading, but both are indirect mentions; FA-027 and FA-041
   were judged not contradicted.
4. **NH-RED-01 (conflict, modify)** - only RED-029 is listed. The modified RED-014 keeps its closing sentence
   about identical PEXPIRETIME on primary and replica, which is now internally shaky for GETEX with a relative
   TTL; this is inside the modified claim, not a second contradicted observation.
5. **NH-OUT-01 (conflict)** - "background cleanup" is assumed to be the hourly retention task of OUT-031 and
   not the asynchronous task behind `documents.empty_trash` (OUT-032). If read as the latter, it is unrelated.
6. **NH-MED-03 (conflict)** - only MED-016 is listed. One could argue MED-027 ("deferred authorization does not
   block order creation") is also touched; I judged it not contradicted because authorize-first does not imply
   that a pending authorization blocks the order.
7. **NH-SEN-04 (conflict)** - branch b alone relies on reading auto-resolve by age (SEN-030) as "a new
   resolution"; otherwise b would already clash with main.
8. **NH-MED-08 (compatible)** - branch a says the cart "can be completed"; it presumes the other preconditions
   of main (inventory, region provider) are met.
9. **NH-RED-08 (compatible)** - branch a flips a config default; RED-024's matrix describes both values, so no
   observation depends on the default, but a system that treats defaults as facts used by tests might disagree.
10. **NH-CAL-06 (compatible)** - the only compatible case not tagged `hard-control`; it is a pure term collision
    ("interval", value 60) about a client refresh that main never mentions.

Glossary cases, least certain: **GH-OUT-01** (`deleted`: OUT-018 and OUT-032 are borderline, see explanation),
**GH-FA-01** (`request`: FA-027 and FA-041 listed in neither set; FA-029 is affected without containing the
word), **GH-CAL-01** (`busy`: only the Cal-booking half of CAL-013 is affected), **GH-SEN-01** (`escalating`:
established by a single observation, used by three).
