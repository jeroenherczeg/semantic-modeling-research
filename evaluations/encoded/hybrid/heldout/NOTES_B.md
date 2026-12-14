# Encoder B — held-out sample B, hybrid representation (frozen)

Input: `observations/_heldout/sample_B.jsonl` (45 observations: 15 redis, 15 fastapi, 15 sentry).
All 45 are encoded; none skipped, no placeholders.

## Files

- `part_B.json` — data file (`hybrid-graph/1`), built by the designer's unmodified `models/hybrid/encoding/build.py`
  from `src_B/{redis,fastapi,sentry}.{ent,ann}`:
  `.venv/bin/python models/hybrid/encoding/build.py --obs observations/_heldout/sample_B.jsonl --ann-dir evaluations/encoded/hybrid/heldout/src_B --out evaluations/encoded/hybrid/heldout/part_B.json`
- `failures_B.jsonl` — 53 entries (written by `src_B/make_failures_B.py`, content by hand).
- `verify_B.py` — verification, run from the workspace root.

## Counts

| | |
|---|---|
| observations encoded | 45 / 45 (33 split into several statements, max 5) |
| statements | 93 (redis 29, fastapi 26, sentry 38) |
| entities | 88 (redis 27, fastapi 23, sentry 38); 11 used by a single statement |
| statement→entity edges | 345 (reads 125, defines 98, mentions 50, writes 30, governed-by 14, triggers 13, actor 12, limits 3) |
| links | 58: 4 follow an explicit cross-reference in the source, 54 by my judgment (27 of the 58 are inside one observation) |
| link types | depends-on 22, exception-of 12, refines 11, jointly-imply 8, contrasts 4, same-term 1, contradicts 0 |
| facts | 75, 72 distinct keys (3 keys deliberately reused across observations, same value) |
| kinds | rule 66, definition 8, transition 7, limit 3, sideeffect 3, 1 each of obligation, nonguarantee, invariant, formula, absence, open |
| modality | is 78, only-if 6, must-not 5, 1 each of must, may, at-most, unknown |
| conditions / trigger | on 57 / 14 statements |
| statement-level intent overrides | 4 (RED-024.2, FA-008.2, SEN-005.2 → observed; SEN-002.2 → intended); 0 epistemic overrides; `u=` never used |

## Verification (`verify_B.py`)

- Fresh `Model` in a temp dir loads `part_B.json` without error (93 units).
- All 45 observation ids return ≥ 1 unit; `render(units, "spec")` and `render(units, "scenarios")` return non-empty
  text for each; the statements of each observation re-join to the claim; envelope fields equal the source.
- `check()`: **9 findings, all `recorded-source-conflict`** (the 9 observations with a non-empty `conflicts` field:
  RED-002, RED-021, RED-035, FA-016, SEN-002, SEN-006, SEN-010, SEN-015, SEN-022). They are informational, as the guide
  expects — not encoding errors. Two caveats: FA-016's and SEN-010's "conflicts" texts are a contrast / a pointer to
  other observations rather than a source disagreement, so those two are false alarms in substance; and no
  `fact-mismatch`, `dangling-link`, `unknown-entity`, `missing-observation` or `near-duplicate-divergence` appeared.
  The absence of `recorded-conflict` findings is itself a weakness: none of the real disagreements in this sample
  (RED-021 1x vs 2x, SEN-015 weekly vs daily forecast, SEN-022 choice map vs handler) could be made a `contradicts`
  link or colliding fact, because the dissenting sentence is only in the `conflicts` field, never in the claim.

## Hand effort

One pass, single encoder: read the two documents and three annotated examples, read all 45 observations, wrote
3 entity files (88 lines) and 3 annotation files (93 `s` lines, 58 `l` lines), about 33 KB of shorthand for 88 KB of
source. The build passed first time (the sentence-coverage check is helpful). Rough split of the effort: entities
30 %, conditions/facts 35 %, links 20 %, kind/modality 5 %, failure log 10 %. Nothing was automated except
copying of verbatim fields.

## Guide ambiguities met

1. **Links to observations outside the encoded set.** The sources name 12 observation ids that are not in this sample
   (FA-004/006/011/020, SEN-001/004/007/016/019/027/028/034). The guide says "add a link when the source names the
   other observation" but targets must be existing statement ids (otherwise `dangling-link`, an error). I dropped them
   as links; the ids survive in the verbatim text. Only 4 named references could be followed.
2. **Entity budget.** "Aim for 1 entity per 2 statements" could not be met on a 15-observation sample per repository
   without merging things the guide says deserve an entity (settings, endpoints, states, actors): 88 entities for 93
   statements. With the full repositories the ratio would fall, but the entity list is clearly sample-dependent.
3. **`u=`** is in the shorthand but no rule says when to use it; not used.
4. **Intent override for "code-only" parts.** Step 6 mentions inferred parts and documented parts; I extended it to
   "the uncertainty says this sentence is code-only → `in=observed`" (as the designer's PB-005 does). "Code-only and
   unclear whether intended" (SEN-005.2): observed or unclear? I chose observed.
5. **Kind of a sentence that reports a TODO / planned behaviour** (SEN-002.2): none fits; encoded as `rule`, `in=intended`.
6. **Kind of supporting findings under an open question** (SEN-006.2) and whether they may be marked explicit.
7. **rule vs limit, and which modality**, when a sentence has a gate and a time bound (RED-021.1); whether "does not"
   / "is not invoked" counts as `must-not` (I used `must-not` only for "never"; "does not" stayed `is`).
8. **`cfg` for states** (server loading, clients paused): "settings and mode switches only" — I treated global server
   modes as mode switches.
9. **`same-term` and entity kind**: REGRESSED needed to be a `term` for the link and a `state` like its siblings.
10. **`contradicts` vs `contrasts`** for code paths that are mutually inconsistent yet all true (RED-002).
11. **Fact values that are not literals**: operands (`> when`, `> forecast`), expressions (`window*60 seconds`),
    alternatives (`DEL|UNLINK`), enumerations (`before-response-sent`). The guide allows "comparison operators" and
    "yes/no properties" but says nothing about symbolic values; `build.py` also turns the last word of a
    two-word value into a unit.
12. **Examples in the claim** (RED-001 500 ms keys, RED-017 command sequence, SEN-031 59/60 minutes): no rule on
    whether example numbers are facts. I did not make them facts.

## Failures by severity (`failures_B.jsonl`, 53 entries, 39 of 45 observations have at least one)

- lossy: 5 — RED-009 (per-clause epistemic status lost inside one sentence), FA-023 (restriction of the rule exists
  only in the uncertainty field, so the LIFO fact is unqualified), SEN-006 (explicit findings inherit `unknown`),
  SEN-015 and SEN-030 (emergent consequences stated only in the uncertainty field cannot become statements or links).
  "Lossy" here means lost from the indexed layer (kind/status/facts/links); the verbatim text is always still in
  the observation record.
- awkward: 36
- cosmetic: 12

Recurring causes, in order of frequency: no sub-sentence unit / per-clause status (about 12 entries); tables,
matrices, sequences and version intervals flattened into ad-hoc qualifiers (about 11); references to absent
observations (9); conflicts, open questions and emergent consequences that live only in the `conflicts` /
`uncertainty` / `hard_to_model` fields and therefore cannot be statements, facts or links (8).

## Would another encoder choose the same?

- **Statement splits**: fairly confident (maybe 70 %) — the splitter and the "default one statement" rule constrain it;
  disagreement would come from whether to split examples and consequences (RED-001, RED-025, FA-023, FA-027).
- **Entities**: low to moderate without a given list. The obvious ones (commands, config keys, statuses, actors) would
  recur under different ids; the abstract ones I invented (`expiry_boundary`, `past_time_delete`, `physical_deletion`,
  `dep_resolution`, `guarded_write`, `substatus_inference`, `snooze_check`) probably not. I would guess Jaccard 0.4–0.5
  on entity sets after alias matching, well below the designer's 0.89 (which was measured with the list given). Roles:
  lower again; `reads` vs `mentions` vs `triggers` was often arbitrary.
- **Links**: low. The 4 cross-reference links and the intra-observation exception/consequence links (about 20)
  would likely recur; the type would often differ (refines / depends-on / exception-of). I expect about 0.3 target
  agreement, similar to the designer's 0.32.
- **Fact keys**: very low (≤ 0.1). Status codes and defaults would be chosen by everyone, but under other
  attribute names and qualifiers; there were no existing keys for these repositories to reuse, so every key is new.
  The three reused keys only collide because the same encoder wrote both sides.
- **Kind / modality**: 66/93 `rule` and 78/93 `is` — agreement would be high mostly because the catch-alls dominate.

## Was anything systematically harder than the guide's examples?

- **redis**: behaviour is a relation between layers (logical vs physical expiry; what the client sent vs what is
  propagated; master vs replica; snapshot clock vs real clock). The guide's examples are endpoint rules with a
  trigger, a guard and a response. Here there is often no trigger and no response; the "outcome" is a rewriting
  table or a property over two nodes. Almost every statement needed `=>` conditions and qualifier-encoded facts, and
  the central difficulty (two meanings of "expired/exists") is not a `same-term` case between statements.
- **fastapi**: orderings of events (teardown vs response vs background tasks), declaration-time vs request-time
  binding, and truth that depends on the framework version. None of these has a native form; ordering became
  enumerated fact values, versions became qualifiers.
- **sentry**: state machine with status × substatus and several decision tables; many claims are single long
  sentences holding 4–8 clauses (SEN-014.1, SEN-026.2, SEN-030.4), and the researcher put much of the important
  content (source conflicts, emergent consequences, feature-flag dependence, blind spots) in `conflicts`,
  `uncertainty` and `hard_to_model` rather than in the claim. The representation only indexes the claim, so that
  content is carried but not addressable. Sentry also has the densest cross-referencing to observations outside the
  sample.
- Across all three: sampling 15 of ~40 observations per repository breaks guide step 1 ("read the whole area
  first; entities and links cannot be chosen one observation at a time") — both the entity list and the link set are
  what the sample allowed, not what the area needs.
