

---
## agent result: v2:1ffd44b821fde6f7ca3a9945f3f80c91a37c39fa3226d26314cda9b8efea4bd8

All 80 sampled observations are aligned and the three output files are written. Team A wrote 420 statements, team C 402; about 82–85% pair off as equivalent 1:1.

## Summary counts

- **Same statement count:** 53 of 80 observations.
- **Zero differences of any kind:** 40 of 80 observations (ACT 9, PB 7, TMP 10, IMM 14). If a different cut with the same content is not counted, 49 of 80.

| Category | A (420) | C (402) |
|---|---|---|
| equivalent 1:1 | 343 (81.7%) | 343 (85.3%) |
| in a different-split group (18 groups) | 33 | 23 |
| same rule, different meaning | 9 | 9 |
| same rule, different status/modality | 23 | 23 |
| unmatched | 12 | 4 |

## Meaning differences

There are 31 distinct disagreements. Judged against the observation text, A matches the source in 6, C in 4, both are defensible in 21, neither in 0.

| Type | n | A matches | C matches | both defensible |
|---|---|---|---|---|
| modality | 9 | 1 | 1 | 7 |
| status (epistemic/intent) | 8 | 4 | 1 | 3 |
| negation placement | 5 | 0 | 0 | 5 |
| scope | 3 | 1 | 0 | 2 |
| other (referent, premise vs conclusion, folded clause) | 3 | 0 | 1 | 2 |
| exception | 2 | 0 | 0 | 2 |
| actor | 1 | 0 | 1 | 0 |
| condition, quantity | 0 | – | – | – |

## Top disagreement types

1. **Modality keyword choice.** The teams split between `IS OBSERVED NOT TO` and `NOT GUARANTEED` for flat negative claims that rest on "found none" (PB-033, PB-006). They also split on `CAN` vs `MAY` for the source word "may" (TMP-037), `MUST` vs `DEFINITION` for "X is a Y" (IMM-001, ACT-007), and `SOURCE NOTE`/`UNPATTERNED` vs a modal (TMP-024, IMM-006).
2. **Per-clause status taken from the uncertainty text.** A raises or lowers status more readily than C (PB-005, PB-010, ACT-033, PB-037). In PB-010 this gives `MUST` vs `IS OBSERVED TO` on the same sentence. Open questions under an intended observation get intent=unclear from A and intended from C (TMP-005, TMP-025).
3. **Negation placement.** "MUST NOT x anything" vs "MUST x nothing" is logically equal but flips the computed `modality` field (TMP-017, IMM-003, IMM-010, TMP-031, ACT-033). Neither team is consistent about which form it uses.
4. **Scope and exception reach.** The teams differ on whether to import a trigger from context or leave it open (ACT-030, TMP-014, ACT-021), and on how far an exemption sentence spreads (PB-036, ACT-026).
5. **Splitting and coverage.** The 18 split groups are mostly a relative clause or participle kept vs made a separate statement, or a table vs separate statements; they do not change content. Nine of A's 12 unmatched statements are evidence premises or negative findings from the uncertainty/conflicts text that C dropped or moved into an ambiguity note.

No disagreement on a number, unit or comparison operator was found.

## Caveats

- **Single judge, single pass.** There is no second rater, so the verdicts have no reliability estimate.
- **The teams' outputs are unusually alike.** 158 of the 343 equivalent pairs have the same text apart from quote style and case, and many assumption/ambiguity notes are near-identical. The shared rules and examples explain much of this, but the outputs alone do not show how independent the teams were, so agreement may be overstated.
- **What I did not count as a difference:** leading-clause choice for the same condition (WHEN/IF/WHILE), subject choice, EACH vs ALL in a sum, relations, and the content of assumption/ambiguity lists. A stricter judge would report lower agreement.
- **Source check is text-only.** "Which matches the source" was judged against the claim/uncertainty/conflicts text; repository evidence was not opened.

Files are in `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/evaluations/agreement/`:
- `alignment_verdicts.jsonl`
- `alignment_summary.json`
- `ALIGNMENT_NOTES.md`

---
## agent result: v2:19e34ac09d3a3d0ac9e816f527e08a73f61c0bf9e510df84ce1ff12cec145c4a

All three outputs are written for repo `actual`: 46 changes normalized into 156 statements plus one removal marker. The frozen linter could not be run on the files, because change sids and the new observation ids (`ACT-X04`, `ACT-N51`) do not match its id patterns. I imported its `classify`, `modality_of` and `check_text` functions instead (0 errors, 0 warnings) and checked spans and term surfaces by script.

**Counts**
- Changes: 46 (26 add, 19 modify, 1 remove).
- Statements: 156, mean 3.5 per change, max 9. The removal of ACT-022 is one extra line with `text: ""` and `removed: true`.
- Patterns: event 73, ubiquitous 30, invariant 19, formula 16, state 9, conditional 6, ordering 2, definition 1.
- Modalities: MUST 124, MUST NOT 28, CAN 2, MAY 1, DEFINITION 1. All statements are explicit/intended; 4 have `status_basis: stated`.
- Step 1 flags: 82 assumptions, 84 ambiguities, 65 relations; confidence high 108, medium 48.

**Mapping labels (step 2, 576 term mentions, glossary `discovery-v1`, sha `c62dc8e4…`)**

| label | mentions | share |
|---|---|---|
| exact | 225 | 39.1 % |
| alias | 124 | 21.5 % |
| unmapped | 108 | 18.8 % |
| related | 79 | 13.7 % |
| subtype | 23 | 4.0 % |
| ambiguous | 17 | 3.0 % |

There are 37 proposed `new:` concepts. `text` differs from `text_b` in 3 statements, where bare "budget" became "budgeted amount" under R7.3.

**Judgment calls: 335**
- Step 1: 240 (82 assumptions, 84 ambiguities, 4 non-inherited statuses, 70 split/clause/pattern choices).
- Step 2: 95 (91 distinct surface-to-term decisions that are not exact/alias, 3 text substitutions, 1 decision to link number phrases to constants).

**Main problems**
1. **Modify is defined twice.** The guide keeps old sids with `supersedes`/`retired`; the task asks for a complete new set under new sids. I did the latter and recorded the old partner in an extra field `aligned_sid`.
2. **Old statements cut from `uncertainty`/`conflicts` cannot be carried.** Spans must be substrings of `new_claim`, so those statements vanish on modify (ACT-008.n7, ACT-013.n4–5, ACT-020.n8–9, ACT-022.n7, ACT-025.n8–9). The ACT-008 docs-versus-code conflict is silently gone.
3. **Intent flips from observed to intended.** Five modified observations were `IS OBSERVED TO` and are now `MUST`, so a text diff against the old statements overstates the change.
4. **Claim wording that is not behavior.** "now", "no longer" and "instead of a boolean" describe the edit, not the rule. K166.b contradicts itself (returns false versus returns the total hold); both are kept and linked `conflicts-with`, not repaired.
5. **Scenario claims with literal numbers** (ACT-X13, X05, X16, X09, X01) are kept literal. Presupposed behavior was handled inconsistently: no statement for ACT-N04 and X06/X15, but a statement for the sibling clause in ACT-028.
6. **Modality of "is allowed / can / may / cannot"** needed a MODALITY ambiguity each time; the possibility/permission/obligation split is thin for decided requirements.
7. **No label for a known concept under an unlisted spelling.** Plain-language paraphrases ("left to budget", "money left to assign", "shortfall", "amount set aside", "minor unit", "appended line") had to be `related`, which forbids treating the statements as about the same concept.
8. **Changes redefine glossary terms.** Definitions of `BudgetMonthRange`, `MaxMonthsAfterCurrent`, `SetZero`, `HiddenCategory`, `SetBudgetCarryover`, `HoldForNextMonth`, `MovementNote` and others restate the rules the changes alter, so each would be a rev+1 definition change.
9. **Constants have no surface.** I linked 32 number phrases in C (22 `related`, 10 `unmapped`), which goes beyond "the same statements with terms mapped". Without them the shares are related 10.5 % and exact 41.4 %.
10. **Context undecidable for `balance`** in ACT-N52 and ACT-X01 (envelope versus tracking), so those are `ambiguous`. `non-deleted category` is a listed alias of `DeletedCategory`, i.e. it maps to its own negation.

Files are in `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/normalized/discovery/changes/actual/`:
- `statements_B.jsonl`
- `statements_C.jsonl`
- `CHANGE_NOTES.md`

Build scripts are in `/tmp/claude-1000/s/129898598010/scratchpad/chg_actual/` (`build_b.py`, `build_c.py`).

---
## agent result: v2:f89d45654a5cc07e037f770825ae10122e9962baa5f6d11693d29910adb6fb08

**Result: immich change normalization (steps 1 and 2 complete)**

Files written in `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/normalized/discovery/changes/immich/`:
- `statements_B.jsonl`
- `statements_C.jsonl`
- `CHANGE_NOTES.md`

**Counts**
- Changes: 46 (27 add, 19 modify, 0 remove).
- Statements: 124 (47 from add, 77 from modify); mean 2.70 per change, min 1, max 8.
- Modalities: MUST 99, MUST NOT 24, MAY 1.
- Patterns: event 61, ubiquitous 31, state 11, formula 7, invariant 4, authorization 4, table 3, ordering 2, conditional 1.
- Confidence: high 71, medium 53.
- Modify lines: 18 statements unchanged, 41 modified, 18 added; 25 accepted statements have no partner in the new claim.
- Lint: `rules/lint.py` on a scratch copy (change ids standing in as observation ids) gave 0 errors and 1 warning (no terms on `K008.a.IMM-009.n6`). C texts were re-checked for pattern and modality only.

**Mapping labels (C, 462 term mentions; B has 406)**

| label | mentions | share |
|---|---|---|
| exact | 179 | 38.7% |
| alias | 137 | 29.7% |
| unmapped | 78 | 16.9% |
| ambiguous | 41 | 8.9% |
| subtype | 21 | 4.5% |
| related | 6 | 1.3% |

- The 78 unmapped mentions use 37 distinct `new:` ids.
- `text` differs from `text_b` in 11 statements, where a candidate of an overloaded word had to be named.
- 48 `ambiguities` entries were added in C for ambiguous or conflicting glossary terms.
- Glossary version: `discovery-v1`, sha256 `0b79641548149569a2f3e60563535956d29a0f4f01043d4ba25419f1e31d34bc`.

**Judgment calls**
- Step 1: 199 self-reported (116 recorded assumptions/ambiguities plus 83 split, pattern, clause and alignment choices).
- Step 2: about 62 distinct surface decisions — an estimate, not a mechanical count.

**Main problems**
1. **sid scheme versus edit procedure.** The task's `sid = <change_id>.n<k>` and "complete new set" conflict with the guide's keep-sids / retired-lines procedure. I numbered in reading order, wrote no retired lines, and recorded alignment in extra fields `aligns_with`, `change`, `supersedes`.
2. **Modify lines carry only `new_claim`.** At least 9 of the 25 partner-less accepted statements came from the old `uncertainty`/`conflicts` fields and could not be carried, since spans must be substrings of `new_claim`. Old `uncertainty_notes` and `source_conflict` side fields were dropped for the same reason.
3. **Forced explicit/intended status.** For the four observations whose accepted status was observed or unclear (IMM-008, IMM-010, IMM-017, IMM-038), every statement flips from IS OBSERVED TO to MUST. Absence claims ("no scheduled sweep any more") became MUST NOT, which the rules forbid for observed omissions; "any more" / "no longer" has no construct.
4. **No keyword for some source wordings.** "is enough to", "can be stopped only by", "in only two ways" and "need not" were written as authorization, ONLY IF or MAY, each with a MODALITY flag.
5. **Scenario claims.** Four claims are concrete scenarios (four-photo stack, two weeks, 720 hours) and were written as statements, not generalized.
6. **Split-or-not conflict.** Atomicity §2 and §3 both apply to lists of permitted actions; I split them, which is debatable.
7. **Glossary definitions encode the behaviour being changed.** Terms such as AssetDeletePermission, DeleteAssets, StorageUsage, IsTrashed, Stack and the restore `count` meaning define what the change alters. I mapped by name/alias anyway.
8. **`count` stays ambiguous.** The claim redefines the restore-by-ids count, but the statement that states the formula cannot name the selected candidate without becoming a tautology.
9. **New restore permission.** `asset.restore` collides with the conflicting term `access:AssetRestoreAccess`; I left it unmapped so as not to resolve the conflict.
10. **Obvious but unlisted spellings.** "administrator", "nightly retention check", "permanently remove" and "number of assets actually restored" had to be `related`. A few others (`asset.delete`, "the check", `DELETE /assets`, "storage quota") were mapped exact/alias by lenient judgment.
11. **Subtype hides distinct concepts.** Seven qualified nouns (live photo, expired asset, photo and others) all map as `subtype` of `asset:Asset`.
12. **No context for the machine-learning service.** I invented a `system` context for its `new:` ids.
13. **Confidence not adjusted in C.** 15 statements that had no ambiguity in B gained one in C; confidence was left as in B, so some are `high` with a glossary-level ambiguity.

**Housekeeping**
- My first script run wrote five scratch files (`summary_b.json`, `surf.json`, `lint_src.jsonl`, `lint_st.jsonl`, `lint_rec.jsonl`) into the repo root by mistake. I moved them straight to the scratchpad; nothing else outside the output folder was touched.
- `built_b.json` and `built_c.json` in the repo root are not mine and were left alone.

---
## agent result: v2:021e71d5c11accae3c0d399e07ecb6f8c81fc38292e0dc28f224081b64ff737e

Changes: 46 (25 add, 21 modify, 0 remove), all normalized.
Statements: 186 in B and 186 in C (same sids; 1 to 11 per change, mean 4.04).
Modalities: MUST 155, MUST NOT 19, MAY 5, DEFINITION 4, OBSERVED NOT 2, NONE 1 (one `UNPATTERNED:`).
The linter's `classify`, `modality_of` and `check_text` gave 0 errors and 0 warnings on every text in B and C. The full `lint.py` could not run on these files (sid format, new observation ids), so spans, relation targets, term surfaces and glossary ids were checked with a scratch script.

Mapping labels in C (550 term mentions, glossary `discovery-v1`, sha256 `56ed0bfc…e8c931`):

| label | mentions | share | distinct (surface, term) pairs |
|---|---|---|---|
| exact | 264 | 48.0 % | 51 |
| alias | 96 | 17.5 % | 39 |
| subtype | 10 | 1.8 % | 5 |
| related | 75 | 13.6 % | 34 |
| ambiguous | 23 | 4.2 % | 6 |
| unmapped | 82 | 14.9 % | 41 (39 `new:` ids) |

The text differs between B and C in 16 statements (original kept in `text_b`): "record" became "auth record" in 14, "password" became "OTP password" in 2.

Judgment calls: 367 in total.
- **Step 1 (B): 274.** 110 assumptions, 95 ambiguities, 2 non-inherited statuses, 6 dropped headings, 61 split/merge/clause/alignment choices.
- **Step 2 (C): 93.** 86 distinct mappings that are not a mechanical name or alias match, plus 7 candidate selections for an overloaded word.
- Identical input lines inflate the total: PB-030 appears three times (two identical), PB-029 twice, PB-008 three times (two identical).

Main problems:
1. **Uncertainty and conflicts are lost on modify.** The input has only `new_claim`, and spans must be substrings of it. Accepted statements that came from an observation's `uncertainty` or `conflicts` (e.g. PB-009.n7–n11, PB-028.n7–n10, PB-034.n11–n12, PB-006.n10–n12) therefore have no counterpart in the replacing set.
2. **Explicit/intended status rewrites untouched sentences.** For observations accepted as observed (PB-006, 008, 026, 029, 030), `IS OBSERVED TO` becomes `MUST` everywhere. Of the 137 modify statements, 78 are "modified", 41 unchanged and 18 added; most of the 78 differ only in the modal keyword, so text diffs overstate these edits.
3. **Rule by omission under intended status.** "(no upper bound in the validator)" in both PB-006 changes was kept as `IS OBSERVED NOT TO` with intent observed and a `STATUS` flag. These are the only two non-intended statements.
4. **sid convention conflicts with the guide.** The task wants `<change_id>.n<k>`; the guide wants old sids kept and retired lines. I numbered in reading order and carried alignment in the extra fields `change`, `aligned_old_sid` and `supersedes`. Two alignments are doubtful (PB-008 new n3 with old n2, PB-003 new n2 with old n3).
5. **Cut of unchanged sentences is not fresh.** The old statements had to be read to align, so unchanged sentences follow the accepted cut.
6. **Glossary definitions embed behavior that changes restate.** This affects `OTPExpired`, `OTPDuration`, `TokenKey`, `ImpersonationDuration`, `MFARule`, `OTPAttemptLimiter` and `DifferentMethodRequired`. I mapped them exact or alias for the thing named; the rules do not say whether that is still "exact".
7. **Some listed aliases do not fit their use.** "MFA" (alias of the setting), "client" (alias of `Caller`), "fingerprint", "attempt" and "OTP" as a method name were mapped `related` instead of the mechanical alias or exact. "auth-with-otp attempt", the central noun of PB-009, is broader than `otp:OTPAttempt` and is also `related` (10 mentions).
8. **Lay paraphrases in added claims have no listed alias.** "account", "password sign-in endpoint", "client address", "sign-in" and "guard against guessing emailed sign-in codes" are `related`; "emailed sign-in code" is `unmapped`. Add changes have a much lower exact/alias share than modify changes.
9. **Overloaded "record" and "password".** Whether a qualifier in a sibling clause of the same claim selects a candidate is a judgment call (R4.5 against section 7.3). I selected `AuthRecord` in 14 statements and left 10 `ambiguous`. PB-024's table uses "record" in two senses in one statement.
10. **Soft wording.** "rely on" (PB-N03) went to `UNPATTERNED:`; "does not care", "processed normally", "same latency envelope" and "can be configured" carry `[[ ]]` or `MODALITY`/`IMPLIED` flags.

No `.md` write was refused. Build scripts are in `/tmp/claude-1000/s/129898598010/scratchpad/chg_pocketbase/`.

Files are in `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/normalized/discovery/changes/pocketbase/`:
- `statements_B.jsonl`
- `statements_C.jsonl`
- `CHANGE_NOTES.md`

---
## agent result: v2:7893e0277242b7ea166f85aee71bbd545638902bf23d9d1f1055aa0904bc8670

Changes: 46 (25 add, 21 modify, 0 remove). Statements: 171 in each of `statements_B.jsonl` and `statements_C.jsonl` (129 distinct texts); the 122 `modify` statements split into 66 unchanged, 34 modified, 22 added against the accepted set. My own checks (pattern/modality via `rules/lint.py` functions, spans as exact substrings of `new_claim`, surfaces in text) give 0 errors; the frozen `lint.py` itself cannot run on these sids.

**Mapping labels (631 term mentions, step 2)**

| label | mentions | share |
|---|---|---|
| exact | 342 | 54.2 % |
| alias | 145 | 23.0 % |
| subtype | 12 | 1.9 % |
| related | 14 | 2.2 % |
| ambiguous | 32 | 5.1 % |
| unmapped | 86 | 13.6 % |

The unmapped mentions cover 35 proposed `new:` ids; 27 of the 86 are the repeated clause `frontend request preparation`. Six statements had their text adjusted under R7.3, with the original kept in `text_b`.

**Judgment calls:** 273 self-reported in step 1 (194 recorded as flags or dropped items, 79 split/clause/pattern choices; about 225 over distinct claims). Step 2 added roughly 45 more.

**Main problems**

1. **Modify changes carry only a claim.** 19 accepted statements (in 11 changes) and several relations came from `uncertainty`/`conflicts` and cannot be reproduced, so they are missing from the "complete new set". A further 14 accepted statements are retired because the new claim has no partner for them. Both lists are in `change_record` on the first statement of each change.
2. **Fixed explicit/intended status changes modal keywords.** TMP-030 was observed-only, so all five of its statements flip from `IS OBSERVED TO` to `MUST` in both of its changes, though the claim differs in one guard. The same fixed status blocks the rule for "will" and descriptive wording.
3. **Some wording has no controlled form.** "is expected to" in TMP-021 became `UNPATTERNED:`, making those two changes partial. "no longer / any more / now" and absence statements ("there is no …", "removed from the product") were written as prohibitions with `IMPLIED` flags. Several "can / cannot / will / means" clauses carry `MODALITY` flags.
4. **Two-case decision is not a table.** TMP-034 lost one of three cases, so the accepted table statement became four conditionals.
5. **Glossary definitions embed values and behavior that changes alter.** 14 (observation, term) pairs are marked `glossary_definition_affected` while the label stays exact/alias (defaults, the attempt threshold, StageAdmitted, UpdateAdmittedEvent, MaxTotalUpdates and others).
6. **Glossary misfits.**
   - `history.longPollExpirationInterval` and the soft timeout are one term, which makes TMP-011 n3 empty.
   - `UpdateInfo` is listed as an alias of Mutable state; I labelled it `alias` as the rules dictate but think the alias is wrong.
   - `Update request` is defined as the payload; I labelled it `related` where the claim means the request as an act, which departs from the letter of section 7.
   - Bare "accepted"/"admitted" collide with the disambiguation entries.
7. **Envelope conflicts with the guide's edit procedure.** I followed the task (sids `<change_id>.n<k>`, full replacement) and recorded the guide's alignment in `aligned_old_sid`, `change` and `supersedes`. Where claim wording was unchanged I reused the accepted statements rather than normalizing blind.
8. **Bookkeeping regeneration after step 2.** `statements_B.jsonl` was regenerated once after the glossary was read, to fix `not_carried_old_sids` for the two TMP-030 changes; a diff confirmed no statement field changed.

No vocabulary file was among the outputs, so the 34 new step-1 concepts exist only inside `terms` and as proposals in the notes.

Files are in `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/normalized/discovery/changes/temporal`:
- `statements_B.jsonl`
- `statements_C.jsonl`
- `CHANGE_NOTES.md`

Build scripts are in `/tmp/claude-1000/s/129898598010/scratchpad/chg_temporal/` (`content.py`, `build_b.py`, `build_c.py`).

---
## agent result: v2:92892d7e8338deb6ba124c57e9aaa8f36492d7798294bee9284fbb624e2c6883

Both repos are mapped; `statements_C.jsonl`, `mapping_report.json` and `MAPPING_NOTES.md` are written for each. Statement count, order and `sid`s are unchanged, `text_b` holds the original sentence, and `glossary_version` is `discovery-v1` plus the repo file's sha256.

| | actual | pocketbase |
|---|---|---|
| statements | 200 | 230 |
| term mentions | 676 (609 from normalizer, 67 added-by-mapper) | 799 (730 from normalizer, 69 added-by-mapper) |
| exact | 302 | 415 |
| alias | 175 | 195 |
| subtype | 9 | 17 |
| related | 48 | 57 |
| ambiguous | 51 | 8 |
| unmapped | 91 | 107 |
| rewritten statements | 17 | 64 |
| unmapped concepts (`new:` ids) | 47 | 57 |
| glossary problems | 17 | 20 |
| decisions | 58 | 72 |

The `decisions` figures are my estimate of non-obvious judgment calls, not a mechanical count.

**Things that affect how the counts should be read**

- **`related` is two populations.** 39 of the 48 in actual and 14 of the 57 in pocketbase are mentions that clearly denote the term but use a surface the glossary does not list (rule 7(2) forbids calling them alias). Their notes start with `unlisted-surface:`. The rest are true related, or cases where a listed surface matched but the definition did not fit (notes start with `R7.1:` or state the mismatch).
- **Pocketbase rewrites are almost all one word.** 54 of the 64 rewritten statements are `record` → `auth record`. The glossary has a disambiguation entry for `record`, and the observation settles the meaning in every mention, so R7.3 forces the rewrite. `collection` is overloaded in the same way but has no entry, so nothing was rewritten there.
- **Actual has many ambiguous mappings because several entries list meanings with no candidate term.** "Auto hold is enabled / active" (8 mentions), "carryover arithmetic" and "rollover chains" can only be mapped ambiguous even where the reading is clear.
- **Some `alias` labels point at the opposite or a different kind of thing.** I kept `alias` where the glossary lists the surface deliberately, with a warning note and a glossary problem. Examples are the negations (`non-deleted category`, `non-expired OTP`, `unverified`) and `delete handler`, `horizon`, `superuser token`.
- **Exact name matches I rejected as wrong.** In pocketbase: `OTP` and `password` as method names in "(password, OAuth2, OTP)", `authAlert` as a function, `caller` as calling code, `authentication` in PB-023 (a credential check), `generic 400` in PB-007, `fingerprint` in PB-028, and "attempts that fail earlier" in PB-009. In actual: `current month` in ACT-023 means the month the action is applied to.
- **Numbers were not linked to constant terms**, following R7.4, although the glossary has terms for them.
- **Additions outside the envelope.** Each term entry also carries `concept_b` (the normalizer's local id) and, where the text was rewritten, `surface_b`; `mapping_report.json` has an extra `proposals` list.

**Rule gaps recorded in the notes:** no label for "same concept, unlisted surface"; no stated precedence between a surface match and R7.1; R7.3 says nothing about quoted labels, body literals, coordinations, possessives or anaphors; no polarity for negated aliases; verbs; no field for which reading of a conflicting term a statement uses.

Every ambiguous mapping has a `TERM` entry in the statement's `ambiguities`, as does every mapping to a conflicting term unless its note names the reading. All `related` mappings are tabled in `MAPPING_NOTES.md`.

Files are in `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/normalized/discovery/A/`:
- `actual/statements_C.jsonl`
- `actual/mapping_report.json`
- `actual/MAPPING_NOTES.md`
- `pocketbase/statements_C.jsonl`
- `pocketbase/mapping_report.json`
- `pocketbase/MAPPING_NOTES.md`

The decision tables and the script that applied them are in `/tmp/claude-1000/s/129898598010/scratchpad/map_A_actual/` (`actual_dec.py`, `pb_dec.py`, `maplib.py`).

---
## agent result: v2:305af1decb02376e57f685addaf64c4f8482c90fa88bafeefd903a6c7764a7eb

Both repos are mapped: `statements_C.jsonl`, `mapping_report.json` and `MAPPING_NOTES.md` are written for temporal and immich, with the same sids, count and order as the input.

| | temporal | immich |
|---|---|---|
| statements | 214 | 193 |
| term mentions | 975 | 648 |
| exact | 472 | 238 |
| alias | 326 | 267 |
| subtype | 12 | 6 |
| related | 23 | 25 |
| ambiguous | 70 | 51 |
| unmapped mentions | 72 | 61 |
| unmapped concepts (`new:` ids) | 37 | 38 |
| rewritten statements | 21 | 21 |
| glossary problems | 21 | 17 |
| decisions | 210 | 177 |
| statements with a `TERM-AMBIGUOUS` / `TERM-CONFLICTING` ambiguity | 64 | 57 |
| statements with `term_flags` | 26 | 37 |

The variant A/B linter still passes on the rewritten text for pattern, modality and source spans. It fails by design on concept id format and on "one concept per surface".

**How the files deviate from a plain reading of the task**
- `glossary_version` is an object `{"version": "discovery-v1", "sha256": ...}`; the hashes were checked against `VERSION.json` and the file bytes.
- Term entries carry extra fields: `rev`, `local_concept` (the normalizer's id) and `proposed_kind` on unmapped entries. Statements carry `term_flags` for related mappings, unmapped mentions of a flag kind, two terms matching one surface, and a subtype repeated across observations.
- Some normalizer entries were split into two (for example "accepted/outcome futures"), so entry counts differ from the input beyond the `added-by-mapper` entries.
- `decisions` had no definition, so I used: distinct (concept, mapping, note) triples that needed a justification, plus rewrite rules.
- Every non-exact mapping was decided by hand in a table; a script only applied it.

**Unmapped concepts**
- temporal (37), including two settings that need human clarification: `CompletionCallbackLimit` and `RegistryLimit`. Others include `UpdateFuture`, `StateTransition`, `WaitLifecycleStage`, `SoftTimeoutResponse` and `WorkflowRetry`.
- immich (38), including two actors (`Server`, `NonMicroservicesWorker`) and four permissions or checks (`OwnershipCheck`, `AccessCheck`, `SharedAccessCheck`, `SharedLinkAndAlbumAccess`) that need human clarification. `CodeSite` and `TrashDeleteCode` are not domain concepts and are kept only because the normalizer tagged them.
- Full proposal records (id, kind, definition, surfaces, sids, nearest terms) are in each `mapping_report.json` under `unmapped`.

**Main glossary problems, temporal**
- Five listed aliases fail the substitution test: `UpdateInfo` (MutableState), `after-commit callback` and `after-rollback callback` (TwoPhaseTransition), `admission guards` (Admission), `non-terminal` (TerminalState) and `registryClearedErr` (AbortReasonRegistryCleared). I mapped them `related`, not `alias`; a mapper following section 7 step 2 literally will label them `alias`, so expect disagreement with the other team here.
- `Update request` is defined as the payload only, but observations use it for the incoming call and for the Update being admitted.
- The alias `rejected Update` on WorkerRejection decides an overloaded word in advance; the bare `rejection` in the same observations stays ambiguous.
- `Rejected` has no RejectionMessage candidate, so "an Acceptance or Rejection" had to be rewritten to "Rejection message".
- There are no operation terms for the worker accepting, completing or rejecting an Update. This causes 27 of the 70 ambiguous mappings.
- Ambiguous terms without candidates (`InFlightUpdate`, `AlreadyAccepted`) can never be resolved by a statement, not even the one that defines the word.
- `aborted` is overloaded (operation alias and state) without a disambiguation entry.

**Main glossary problems, immich**
- `Offline` is conflicting and is the main library term, so all 23 mentions get an R7.2 ambiguity although nearly all use one reading.
- `trashed asset` and `in the trash` are surfaces of the disambiguation entry, so every such mention is ambiguous by rule.
- `trash` is both a verb alias of SoftDelete and the name of Trash, with no homonym relation; I decided by grammar.
- `physical removal` is an alias of the state Removed but is used for the whole operation including the file.
- R7.3 cannot be applied to the API literal `{ count }`; I mapped to the candidate and kept the literal.
- `User` has only caller and owner as candidates, so generic uses are all ambiguous.
- The alias `library` on ExternalLibrary collides with the partner-sharing sense in IMM-028; I left that mention unlinked.

**Rule gaps recorded in the notes**
- Step 2 of section 7 forces `alias` on a wrong alias, against R7.1.
- Inflection makes operation aliases collide with bare overloaded words (`admit` / `Admitted`, `trash` / `Trashed`).
- Finite verbs of overloaded words have no rule; I tagged participles and nouns and left most finite verbs untagged.
- R7.3 is unclear for coordinated phrases, quotations, API literals and defining statements.
- R4.5 ("the observation itself") produces ambiguities that the corpus as a whole resolves.
- Mandatory ambiguity entries repeat across sibling statements, so flagged-statement counts overstate the number of open questions.

Files are in `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/normalized/discovery/A/`:
- `temporal/statements_C.jsonl`
- `temporal/mapping_report.json`
- `temporal/MAPPING_NOTES.md`
- `immich/statements_C.jsonl`
- `immich/mapping_report.json`
- `immich/MAPPING_NOTES.md`

The decision tables and the script that applied them are in `/tmp/claude-1000/s/129898598010/scratchpad/map_A_temporal/` (`dec_temporal.py`, `dec_immich.py`, `engine.py`).

---
## agent result: v2:6cd2c3bd244aa1acb35902edfc3bd2abedf9c6045ab10b5bb8550e3fc1776cd2

Both repos are mapped and written; a mechanical check confirmed same sids, count and order as the input, with only `text`, `terms`, `ambiguities` changed and `text_b`, `glossary_version` added. Glossary pinned: `discovery-v1`, sha256 recomputed and equal to `VERSION.json` for both files.

| | actual | pocketbase |
|---|---|---|
| statements | 193 | 225 |
| term mentions (after mapping) | 658 (598 original + 60 added-by-mapper) | 810 (758 original + 52 added-by-mapper) |
| exact | 297 | 390 |
| alias | 174 | 223 |
| subtype | 16 | 17 |
| related | 30 | 50 |
| ambiguous | 48 | 11 |
| unmapped (mentions) | 93 | 119 |
| unmapped concepts (distinct `new:` ids) | 54 | 67 |
| rewritten statements | 17 | 64 |
| glossary problems | 19 | 23 |
| decisions | 142 | 190 |
| flagged for human | 111 | 95 |

`decisions` is a derived count, not a hand tally: distinct surface/concept/label choices that needed a note.

Things that shape the numbers and that an evaluator should know:

- **pocketbase `record` → "auth record" accounts for 54 of the 64 rewrites.** `auth:Record` is a disambiguation entry; I judged per observation that the bare word is the auth record (OTP and MFA records are always qualified there) and applied R7.3. A stricter reading of R4.5 would instead give 56 `ambiguous` links and almost no rewrites, so expect a large gap between teams here.
- **PB-024.n1** "an expired record is deleted" was rewritten to "an expired MFA record", following terminology.md section 8; it is flagged in `ambiguities` for confirmation.
- **actual rewrites** are mostly bare `flag` → "rollover flag" / "auto hold flag" / "rollover/auto-hold flag", `` `carryover` field `` → "carryover flag", "target's/source's budget" → "budgeted amount", and ACT-030 "target" → "transfer target". The `carryover` one replaces a code identifier with the term name and is the rewrite I trust least.
- **Listed aliases I did not follow (R7.1):**
  - pocketbase bare `MFA` is listed as alias of the setting `MFAEnabled`, but 7 mentions mean the protocol; they are unmapped as `new:pocketbase:mfa:MFA`.
  - `generic 400` in PB-007.n1 maps to `otp:InvalidOrExpiredOTP` by its quoted message, not to `auth:GenericAuthFailure`.
- **Listed aliases followed but reported as glossary problems:**
  - negations: `non-deleted category`, `non-expired OTP`, `unverified`;
  - aliases of a different kind: `superuser token` → actor, `refreshable token` → claim, `on-budget transaction` → account state, `delete handler` → Server, `client` → Caller.
- **actual has 48 ambiguous mappings** because the disambiguation entries `AutoHold`, `Hold`, `Rollover`, `Carryover`, `Available` lack a candidate for the sense actually used (the feature, the arithmetic as a whole), or carry qualified-looking surfaces themselves.
- **Unmapped is inflated** by implementation identifiers the normalizer had tagged (`Math.round`, `checkRateLimit`, `batchMessages` and similar); each got a `new:` id with "proposal: reject" in the note.
- **Not linked at all:** bare numbers that are values of constant terms (R7.4), verbs on overloaded stems, and "the budget" inside "the budget is an envelope/tracking budget".
- **`glossary_version` is an object** `{"version","sha256"}`, not a bare hash string; say if the comparison tooling expects a string.
- **Extra fields:** term entries carry `concept_b`, `surface_b` and `added_by_mapper`; `mapping_report.json` also has `unmapped_concepts`, `subtype_in_two_or_more_observations` and `flagged_for_human`.

`MAPPING_NOTES.md` in each folder holds the ten rule gaps and the label policy I adopted for them, the repo-specific decisions, every before/after rewrite, the proposal table for unmapped concepts, and the flag tables. The rule gap that matters most: `related` now mixes "same thing, spelling not listed" with "different thing needed for understanding".

Files are in `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/normalized/discovery/C/`:
- `actual/statements_C.jsonl`
- `actual/mapping_report.json`
- `actual/MAPPING_NOTES.md`
- `pocketbase/statements_C.jsonl`
- `pocketbase/mapping_report.json`
- `pocketbase/MAPPING_NOTES.md`

Decision tables and the applying script are in `/tmp/claude-1000/s/129898598010/scratchpad/map_C_actual/` (`engine.py`, `dec_actual.py`, `dec_pocketbase.py`, `final.py`).

---
## agent result: v2:976efc8387bfb811f2458177f29e6e1abf6808e334d7afdab9439742634576ff

B and C are built and measured on discovery (team A); D is not, because `statements_D.jsonl` does not exist for any repo. `run_all.sh discovery` skips D with the list of missing files. D's code path ran only on synthetic input in scratch, and `run_all.sh heldout` has never run (no held-out statements or glossary yet).

The C inputs were rewritten by another process while I worked (last change 13:40:17). The recorded C build matches the files as of 13:41 (sha256 `fe59193d…`); rerun `models/run_all.sh discovery` if they change again.

## Units, store size, load time (discovery, 153 observations)

| | A natural-language | B syntax-only | C ubiquitous-language | D |
|---|---|---|---|---|
| units | 320 | 837 statements | 837 statements | not built |
| encoded data file | 420,649 B | 2,368,848 B | 3,913,969 B | |
| store after load | 720,896 B | 3,649,536 B | 4,677,632 B | |
| store with embedding cache | 1,011,712 B | 5,328,896 B | 6,356,992 B | |
| load | 0.013 s | 0.05 s | 0.064 s | |
| first search (encoder load + embedding all units, GPU) | 3.3 s | 3.8 s | 3.7 s | |
| engine `check()` findings above info level | 1 | 93 | 94 | |

Most of the B/C size is repetition: the observation's evidence and record are copied onto each statement, and in C the glossary definition is copied into every term mention.

## Engine retrieval (52 answerable questions, 19 paraphrased)

The harness takes `search(k=10)`, maps each unit to its observations, and counts the first rank holding a gold observation. For B and C several of the ten slots are statements of the same observation (about 5 distinct observations in the top ten, against 8.9 for A), so the harness count is stricter for them.

| | hit@1 | hit@3 | hit@5 | hit@10 | paraphrased @1/3/5/10 |
|---|---|---|---|---|---|
| A, ranked units (harness; reproduces the stored first-study numbers) | 42 | 46 | 48 | 49 | 11/13/15/16 |
| A, distinct observations | 42 | 46 | 49 | 49 | 11/13/16/16 |
| B, ranked statements (harness) | 38 | 46 | 47 | 51 | 10/13/14/18 |
| B, distinct observations | 38 | 47 | 49 | 51 | 10/14/16/18 |
| C, ranked statements (harness) | 38 | 47 | 48 | 50 | 10/14/15/17 |
| C, distinct observations | 38 | 47 | 49 | 51 | 10/14/16/18 |
| C without alias expansion, distinct observations | 37 | 46 | 48 | 51 | 9/13/15/18 |

- **Other harness output:** fingerprint reproducible, 837/837 units deterministic and with provenance, for both B and C.
- **Unanswerable questions:** 0/20 return an empty result, same as A.
- **Multi-gold, all found in top ten units:** B 8/13, C 10/13, A 11/13.
- **Scenarios and contradictions:** `null` for both, as expected (no encoded edits exist).

## Shared-retriever control (hits over distinct observations, n=52)

| surface | docs | BM25 @1/3/5 | embedding @1/3/5 | fused @1/3/5 | paraphrased fused @1/3/5 (n=19) |
|---|---|---|---|---|---|
| a raw claim | 153 | 38/46/46 | 36/46/48 | 40/48/48 | 10/15/15 |
| b A render(spec) | 153 | 30/43/44 | 33/42/46 | 32/41/47 | 6/10/14 |
| c B, per statement | 837 | 31/41/45 | 33/43/46 | 33/45/49 | 8/13/16 |
| c B, joined per observation | 153 | 35/44/46 | 36/43/45 | 39/44/47 | 10/12/14 |
| c B render(spec) | 153 | 34/43/46 | 23/36/38 | 34/41/45 | 5/11/14 |
| d C, per statement | 837 | 31/41/45 | 33/43/46 | 34/45/49 | 8/13/16 |
| d C, joined per observation | 153 | 35/45/47 | 36/42/46 | 39/44/49 | 10/12/16 |
| e C + alias expansion, per statement | 837 | 36/44/46 | 34/45/48 | 40/45/49 | 12/14/16 |
| e C + alias expansion, joined | 153 | 34/43/47 | 35/41/44 | 36/46/50 | 8/16/17 |
| d C render(spec) | 153 | 36/43/47 | 20/33/38 | 36/42/46 | 8/11/15 |
| f D | | not built | | | |

- **No ranking supported:** differences of one or two questions out of 52 are within tie-break noise, so nothing here ranks A, B and C on retrieval. The raw claim is as good as or better than every modelled surface.
- **Truncation:** the B/C render(spec) rows exceed the embedding model's 512 tokens, which is why their embedding columns are low.
- **Small mismatch with the first study:** fused rank-1 for (a) and (b) differs by one question from `results/control_retrieval.json` (40 vs 39, 32 vs 33), probably because ties are broken with a stable sort here.

## Mean QA context length (characters)

The harness applies no character cap to any model, so none is applied here.

| | mean chars |
|---|---|
| A as judged in the first study (top five units) | 4,944 |
| A, top five distinct observations (computed, not written) | 5,351 |
| B, top five distinct observations (the QA files) | 13,325 |
| C, top five distinct observations (the QA files) | 26,925 |

About 11.3k of C's context is the term-definition section. Harness-style contexts (top five statements) average 7,737 for B and 16,221 for C.

## Fairness caveats

Against B and C:
1. **No titles.** A's hand-written titles get the highest BM25 weight and are embedded. Removing them from A costs about two questions at rank 1 (40/46/48/48 over units).
2. **The observation `detail` field was not normalized.** 105 of 153 observations have one; A carries it as searchable, rendered notes, so anything only in `detail` is absent from B and C.
3. **No cross-observation links.** All 462 relations are within one observation, so A's `related` and link-based merge conflicts have nothing to work on.
4. **Evidence is not attributed to statements.** It is copied to every sibling and adds index noise: B without evidence in the index scores 36/48/51/51 over distinct observations. I kept the as-built configuration.
5. **The engine's check was tuned on prose.** 85 of B's 93 findings are "possible contradiction" warnings, 74 between statements of the same observation (for example "flag is set" / "flag is not set"). Expect false positives in any conflict evaluation that uses `check()`.

In favour of B and C:
6. **Much longer contexts.** B is about 2.5x and C about 5x A's length, and both include whole observations, not only the hit.
7. **C's definitions leak knowledge from other observations.** The glossary was written from all 153 observations, so a definition can contain the answer when the gold observation was not retrieved (for example the To Budget formula). QA on C measures statements plus glossary.
8. **Renders include normalizer-authored text.** The 570 assumption and ambiguity strings are labelled, but a judge may count them either as preserved meaning or as unsupported additions.
9. **Residual text is rendered verbatim** (one observation, ACT-011). Text of the 22 "dropped" passages is not rendered, only their count and reason.
10. **Alias expansion adds glossary-author text to the index.** Its measured effect on the engine search is one question at ranks 1, 3 and 5.

Other things to know:
- **Thresholds** (abstention 0.65, fusion depth) were tuned on A's units and not re-tuned.
- **Lexical-only B** scores 30/35/39/39, so retrieval on this engine is carried by the embeddings.
- **Variant folders** in the output paths use the model names (`syntax-only`, `ubiquitous-language`), not B/C.
- **Fidelity renders** cover 48 observations per variant, none without units.
- **Neutral edits** addressed by observation id fail for multi-statement observations ("name the unit id"); they must address statement ids.
- **No unit tests** were written for the adapters; checks were the harness, one manual branch/modify/diff/merge round trip, and a consistency check of `search_observations`.
- **Extra files** beyond the brief: `models/common/export.py` and `summary.py`, `evaluations/retrieval/summary_discovery_<model>.json`, and `evaluations/retrieval/logs/`.
- **First-study paths** (`models/`, `evaluations/`, `results/` at the repo root) are untouched per `git status`.

Everything is under `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/`; start with `models/README.md`, and rerun with `models/run_all.sh <discovery|heldout>`.

---
## agent result: v2:6813f47e596a1da7790de7475b3a0ca96e9b876f1165def1b3c9f0ac6d04b126

Both repos are mapped: `statements_C.jsonl`, `mapping_report.json` and `MAPPING_NOTES.md` are written for temporal and immich. The decision script's checks pass with no errors: same sids, count and order; `text_b`, modality and source spans unchanged; every surface occurs in `text`.

| | temporal | immich |
|---|---|---|
| statements | 222 | 186 |
| term mentions | 1047 | 696 |
| exact | 503 | 261 |
| alias | 366 | 267 |
| subtype | 15 | 0 |
| related | 51 | 39 |
| ambiguous | 58 | 48 |
| unmapped mentions | 54 | 81 |
| rewritten statements | 17 | 26 |
| unmapped concepts (`new:` ids) | 29 | 27 |
| glossary problems | 16 | 11 |
| decisions | 213 | 173 |

`decisions` is a proxy: distinct (surface, concept, mapping) triples that needed a note, plus rewrite edits. The real number of separate judgments is lower, because one policy often decided many triples.

**Unmapped concepts, temporal (29):**
- api: `CauseBusyWorkflow`, `CauseConcurrentLimit`, `ContextError`, `ErrWorkflowClosing`, `InconsistentStateError`, `RequestInput`, `RequestInputName`, `RequestMeta`, `RetryableUpdateError`, `UpdateRef`
- update: `Effect`, `Future`, `GoMapIteration` (not a domain concept, reject), `ObservableEffect`, `RequestSize`, `SequencingEventId`, `UpdateStateMachine`, `WaitLifecycleStage`
- workflow: `BadUpdateWorkflowExecutionMessage`, `FailoverVersion`, `HistoryBranchReconciliation`, `NormalTaskQueue`, `PersistenceWrite`, `StickyTaskQueue`, `UpdateAcceptanceInfo`, `UpdateAdmissionInfo`, `UpdateCompletionInfo`, `WorkflowExecutionOptionsUpdatedEvent`, `WorkflowRetry`

**Unmapped concepts, immich (27):**
- access: `AssetAccessCheck` (permission), `OwnershipCheck` (permission), `Server` (actor), `Session`
- asset: `AssetId`, `AssetRow`, `BackgroundQueue`, `BulkUploadCheck`, `ChecksumConstraint`, `Code`, `Database`, `IntegrityReportDeletion`, `LivePhoto`, `MainTimeline`, `MotionVideoAsset`, `NonPrimaryStackMember`, `RecordedFileSize`, `StackMember`, `TimelineRequest`, `Upload`, `WebsocketEvent`
- library: `LibraryId`
- trash: `ConfigSchema`, `NightlyJobsLock`, `NonMicroservicesWorker` (actor), `SystemConfiguration`, `Undo`
- Probably not domain concepts: `Code`, `Database`, `BackgroundQueue`, `ConfigSchema`.

**Main glossary problems, temporal** (full list with sids in the report):
- **No candidates on undetermined terms:** `AlreadyAccepted`, `InFlightUpdate`, `HeartbeatWorkflowTask`, `CompletedFuture`, `WorkflowPaused` and `MaxIdLength` can never be resolved from an observation. That makes 19 statements ambiguous, including TMP-023.n4, which defines in-flight.
- **No candidate for the act of accepting or completing:** TMP-010 explicitly skips state Accepted, so none of the listed candidates fits.
- **State names carry "(state)":** no bare surface is listed, and the `state X` alias exists for only 5 of 11 states.
- **`aborted` is an alias of the operation Abort:** the state Aborted has no bare surface and there is no disambiguation entry.
- **`rejected Update` and `rejection` land differently:** the first is an alias of `WorkerRejection`, the second sits on the disambiguation entry, so TMP-004 maps one as alias and the other as ambiguous.
- **`ServerSoftTimeout` merges the config key with the effective timeout:** TMP-011.n3 becomes a tautology after mapping.
- **Wrong or too-narrow entries:** the alias `UpdateInfo` on `MutableState` is wrong for TMP-034 (I refused it and mapped related); `UpdateRequest` is defined as the payload only; `Retry` lacks a "workflow retry" candidate.
- **Alias collisions with ordinary words:** `reset`, `completed Updates`, `closing`, and `workflow update was aborted` (a prefix of a different error's message).

**Main glossary problems, immich:**
- **`library:Offline` is conflicting:** R7.2 forces an ambiguity entry on 22 statements, none of which depends on the difference.
- **`trashed asset` and `in the trash` belong to the disambiguation entry:** 12 statements are ambiguous by construction.
- **`trash` is unmarked across contexts:** it is an alias of `SoftDelete` and the name of `Trash`, with no disambiguation entry; I let verb versus noun decide.
- **Near-identical aliases on three terms:** `physical removal`, `physical deletion` and `pending physical deletion` sit on `Removed`, `PermanentDeletion` and `StatusDeleted`. Five paraphrases of "really gone" hit no term.
- **`Deleted` has no candidate for the request itself:** IMM-003 means `DeleteAssets`.
- **`count` cannot be rewritten:** it is the literal response field, so R7.3 would falsify the API shape.
- **Aliases of another kind:** `album membership`, `shared link`, `timeline visibility`, `trash is disabled`.
- **`User` has only Caller and Owner as candidates.**
- **Status aliases use single quotes:** statements use double quotes, and the normalisation does not equate them.

**Rule gaps that will cause disagreement with another mapper** (details in `MAPPING_NOTES.md`):
- **Scope of R7.3:** I rewrote only bare overloaded words (plus `Aborted`); a strict reading would also rewrite `Sent`, `Created` and the `Provisionally*` states.
- **Qualifier present but not adjacent:** I still rewrote, which gives ugly text such as `the status of the asset is status "deleted"`.
- **Verbs of overloaded words:** I tagged them where they carry the statement, never rewrote them, and drew the line by hand, so it is not perfectly uniform.
- **Listed alias versus R7.1:** the rules give no test for when a listed alias may be refused.
- **Most interpretive rewrites:** `user` → `caller` in IMM-012.n3 and IMM-013.n1; only IMM-012.n3 carries a flag in `ambiguities`.

Two format points to know about:
- `glossary_version` is an object `{version, sha256}`, not the bare hash string FORMAT.md describes. A checker expecting a string will need adjusting.
- `surface` in the report's `unmapped` rows is a list of surfaces, with `kind` and `definition` added.

I re-read 21 of 40 temporal observations and 12 immich ones, only where a statement left a choice open. Mechanical regex additions for unambiguous listed surfaces were reviewed by hand and the false hits excluded.

Files are in `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/normalized/discovery/C/`:
- `temporal/statements_C.jsonl`
- `temporal/mapping_report.json`
- `temporal/MAPPING_NOTES.md`
- `immich/statements_C.jsonl`
- `immich/mapping_report.json`
- `immich/MAPPING_NOTES.md`

The decision scripts are in `/tmp/claude-1000/s/129898598010/scratchpad/map_C_temporal/` (`engine.py`, `temporal_dec.py`, `immich_dec.py`, `notes.py`).