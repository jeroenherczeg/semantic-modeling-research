**Result: team A, repo `actual`, discovery set, no-glossary variant**

- Observations: 38 (ACT-001 to ACT-038)
- Statements: 200 (mean 5.3 per observation, min 2, max 9)
- Concepts: 175 (all 44 pilot ids reused, 131 new)
- Linter: 0 errors, 2 warnings ("no terms" on ACT-029.n3 and ACT-033.n8); verbatim coverage mean 99%, min 96%
- Normalizable: full 30, partial 7 (ACT-009, 010, 011, 024, 033, 036, 037), none 1 (ACT-038)
- Judgment calls: 272 self-reported (mean 7.2, max 16). These comprise 151 assumption/ambiguity entries, 44 non-inherited statuses, 3 residual/dropped items and 74 split/merge/clause choices.
- Residual/dropped: 1 residual (ACT-011, from the pilot), 2 dropped method notes (ACT-036, ACT-037); 2 `UNPATTERNED:` statements (ACT-010.n6, ACT-033.n4)

The eight pilot observations (ACT-001, 004, 008, 011, 016, 020, 036, 038) were copied unchanged; none broke the final rules. Only their terms were re-tagged, with three differences:
- **ACT-038:** the pilot's `source` term is removed; it matched the `SOURCE NOTE:` prefix.
- **ACT-016.n4:** "non-deleted category" now maps to `actual/non-deleted-category` instead of `actual/category`.
- **ACT-036.n3:** "per-category writes" now maps to `actual/per-category-write` instead of `actual/category`.

Terms were assigned by longest match against the hand-written vocabulary and then reviewed line by line, with 6 false matches removed by statement-level exclusions. `detail` was not normalized, as the rules prescribe; NOTES.md lists what that loses.

**Five most important rule problems**

1. **`conflicts` entries that are not source conflicts** (ACT-009, 013, 019, 023, 028; ACT-014 is the related cross-observation case). Most `conflicts` entries in this repo are inconsistencies between sibling operations or interfaces, where both behaviours hold. `conflicts-with` ("cannot both hold") and the `CONFLICT` flag ("which source is authoritative") do not fit. I used them anyway and said so in each note; a contrast relation is missing. The "Unlike X" comparison in the ACT-019 claim is carried only as relation notes.
2. **Obligation or advice for another actor when intent is not `intended`** (ACT-010 "must be reset month by month", ACT-033 "documented remedy is for the user to reset the hold"). `MUST`/`SHOULD` need `intended`, `SHOULD` needs the source to say "should", and `IS OBSERVED TO` describes the system. No keyword is left, so both became `UNPATTERNED:` and the observations partial.
3. **Per-clause status depends on incidental wording.** The `stated` basis let "The test asserts…" (ACT-015) and "The group behaviour is tested" (ACT-023) upgrade statements of inferred/unclear observations to `MUST`. Meanwhile `uncertainty-default` forces inferred/unclear on facts plainly read from code (ACT-030, 031, 033). Whether an "acknowledged TODO" counts as a `LIMITATION` is undefined. This is the largest expected source of disagreement between teams.
4. **One surface = one concept (linter) contradicts "do not merge" (guide step 9.7).** Homonyms such as `source`, `target`, `the flag`, `covered`, `guard` and `current month` were forced to share an id or left untagged. In the other direction, "do not merge" gives probable synonyms separate ids: 6 concepts for the rollover/carryover flag, 7 for the manual hold, and similar for envelope budget/mode and the budgeted/budget variants. The 175 concepts are therefore inflated, and cross-observation contradictions cannot be found mechanically.
5. **`normalizable` is defined inconsistently, and two keywords misfit.**
   - `controlled-language.md` §6 says any escape, including `SOURCE NOTE:`, makes an observation at most partial; guide step 10 does not mention source notes or non-core open questions. I followed §6 for source notes and step 10 for open questions; reading it the other way gives anywhere from 27 to 32 full.
   - `IS OBSERVED TO` is prescribed for "would" predictions the researcher did not execute (ACT-014, ACT-026.n9).
   - "found no X" must become a non-guarantee even when X is a capability, not a guard (ACT-013.n4, ACT-015.n5).

NOTES.md has ten further rule problems, including UI labels as literal versus term, identity statements, `MUST NEVER` under a trigger and the `ACTOR` flag.

Files are in `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/normalized/discovery/A/actual/`:
- statements.jsonl
- observations.jsonl
- local_vocabulary.jsonl
- NOTES.md

Scratch scripts with the hand-written statements are in `/tmp/claude-1000/s/129898598010/scratchpad/norm_A_actual/` (`fw.py`, `part1.py`, `part2.py`, `vocab.py`, `build.py`).All 38 `actual` observations are normalized into 193 statements and 184 concepts; the linter reports 0 errors and 1 warning.

- **Observations:** 38 (ACT-001 to ACT-038)
- **Statements:** 193 (mean 5.1 per observation, min 2, max 9)
- **Concepts in the local vocabulary:** 184
- **Linter:** 0 errors, 1 warning (`ACT-029.n3: no terms`, accepted because "values saved for the other type" has no non-generic domain noun phrase). Verbatim coverage is mean 99%, min 96%.
- **Normalizable:**
  - full: 31
  - partial: 6 (ACT-008, 010, 011, 033, 036, 037)
  - none: 1 (ACT-038, source notes only)
- **Judgment calls:** 251
  - 179 are recorded: 135 assumption and ambiguity entries, 39 statuses that are not `inherited`, and 5 residual or dropped items.
  - 72 are a soft self-estimate of split, merge, pattern and WHILE-versus-IF choices.
  - The 184 vocabulary decisions (one id or two for near-identical phrases) are not included in the 251.

The five most important rule problems:

1. **Status of behavior claims in `uncertainty`.** `uncertainty-default` downgrades them to inferred/unclear even when they read as plain facts of the code (ACT-030.n7–n9, ACT-031.n2–n4). Whether phrases like "is tested", "acknowledged TODO" or "read from the ternary" justify `stated` instead is a judgment. That choice flips the modal keyword between MUST and IS OBSERVED TO in ACT-005.n4, ACT-015.n1 and ACT-023.n5–n7. This is the most likely source of disagreement between normalizers.

2. **Test and doc caveats have two contradictory destinations.** `NORMALIZER_GUIDE.md` step 2 sends anything about tests, docs or coverage to a `SOURCE NOTE:` statement; `ambiguity.md` §4 sends "No test asserts ..." to `uncertainty_notes`. I used `uncertainty_notes` for caveats on sibling statements and `SOURCE NOTE:` only when the sources are the subject (6 statements). Following step 2 literally would add about 12 statements.

3. **Comparisons between sibling operations or entry points have no relation type.** This affects ACT-009, 019, 023, 024 and 028. `controlled-language.md` §6.4 says residual, `ambiguity.md` §5.3 says `conflicts-with`. I used `conflicts-with`, although both statements are true and the relation's own test ("cannot both hold") fails. A "contrast / differs-from" relation is missing. A related gap: an observation labeled `intended` whose claim is code behavior contradicted by docs yields two conflicting MUST statements (ACT-011 n2 vs n4, ACT-015 n1 vs n6), because there is no "code voice" basis.

4. **Vocabulary rules pull in opposite directions.**
   - The linter's one-surface-one-concept rule forces homonyms together: "the current month" (today's month in ACT-016/025, the month being budgeted in ACT-023), and "flag", "hold", "source", "target".
   - "Do not merge" forces near-synonyms apart: six flag concepts, five hold-amount concepts, balance / category-balance, envelope-budget / envelope-mode. This accounts for most of the 184 concepts.
   - "Quoted literals are not terms" would leave actions whose only name is a quoted UI label without a term ('Copy until year end', 'Hold for next month'). I tagged them as terms anyway.

5. **Missing modal keywords.**
   - A necessity or remedy addressed to the user under observed intent has no keyword (ACT-010 "must be reset month by month", ACT-033 "the documented remedy is for the user to ..."); both became `UNPATTERNED:`.
   - Hedged evidence has none either (ACT-036 "batchMessages suggests ...").
   - Derived predictions ("would", ACT-014, ACT-026.n8) must be written `IS OBSERVED TO`, which reads stronger than a source that says "not executed".
   - "Found no X" as a non-guarantee does not fit the absence of a thing (ACT-013 "no other API method ... was found"); I kept it as `uncertainty_notes`.

`NOTES.md` lists 18 rule problems in total, including that behavior appearing only in `detail` or `hard_to_model` was not normalized.

The script fills `pattern`/`modality` with the linter's own functions and fills `terms` by matching my hand-written vocabulary surfaces against each statement text. Statement texts were written by hand per observation.

Files are in `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/normalized/discovery/C/actual/`:
- `statements.jsonl`
- `observations.jsonl`
- `local_vocabulary.jsonl`
- `NOTES.md`

Scratch sources are in `/tmp/claude-1000/s/129898598010/scratchpad/norm_C_actual/`:
- `stmts.py`
- `vocab.py`
- `build.py`Normalization of the immich discovery observations (team C, no-glossary variant) is complete and the linter passes with 0 errors.

**Counts**
- Observations: 38
- Statements: 186 (mean 4.9 per observation, min 1, max 10)
- Concepts in the local vocabulary: 170
- Normalizable: full 33, partial 5 (IMM-006, IMM-034, IMM-035, IMM-036, IMM-037), none 0
- Residual items: 0; dropped: 3 (the heading `OPEN QUESTION:` in IMM-035, IMM-036, IMM-037)

**Linter result**
- 0 errors, 1 warning: `IMM-009.n3: no terms`. The statement contains only an endpoint, a generic condition and the literal `{ count: 0 }`, so I left it.
- Verbatim coverage: mean 98%, min 96%.

**Judgment calls: 241** (mean 6.3 per observation, max 16 in IMM-020)
- 167 are recorded: 47 assumptions, 80 ambiguities, 37 statuses that are not `inherited`, 3 dropped items.
- 74 are split, merge, pattern or WHILE-versus-IF choices, counted by me per observation. This number is soft: I counted only the choices I noticed hesitating on.
- Not counted: about 170 vocabulary decisions (one concept id or two for near-synonyms).

**The 5 most important rule problems**
1. **Intended absence or design fact has no keyword** (IMM-006.n1; also IMM-032.n1, IMM-019.n1). "There is no separate restore permission" is explicit and intended, but no keyword fits:
   - `MUST NOT` is forbidden for a rule by omission (`controlled-language.md` §6.9).
   - `IS OBSERVED NOT TO` with intent = intended requires a `LIMITATION:` assumption, and it is not a limitation.
   - The non-guarantee weakens "there is no" to "not guaranteed".

   I used `UNPATTERNED:`, which makes IMM-006 partial. More generally, structural facts in an intended observation are forced into MUST ("MUST share the deletedAt column").
2. **The rules contradict each other on `SOURCE NOTE:`.** `controlled-language.md` §6 says a source note makes the observation at most partial; `NORMALIZER_GUIDE.md` step 10 and the linter do not. I followed §6, so IMM-034 and IMM-036 are partial. Separately, text about a test title has three legitimate destinations: a source-note statement (guide step 2), `source_conflict` (`ambiguity.md` §5.2) or a voice statement (§5.1). I chose per case in IMM-006, IMM-014, IMM-016 and IMM-027; another normalizer would get different full/partial counts.
3. **Intent is undefined for a clause the text marks only as "inferred"** (IMM-011.n5/n6, IMM-016.n3, IMM-021.n4/n5, IMM-024.n3, IMM-029.n5). `status_basis = stated` covers epistemic only. Inheriting `intended` would force MUST on an inferred consequence, so I set intent to `unclear` and added a STATUS ambiguity each time. The `voice` basis likewise has no status for a code voice (IMM-019.n5) or for a skipped test the observation calls "not authoritative" (IMM-034.n4).
4. **No keyword for counterfactuals, predictions or inability** ("would", "will", "cannot": IMM-011.n1, IMM-013.n6, IMM-020.n7, IMM-023.n6/n7, IMM-027.n6, IMM-031.n4, IMM-036.n3–n5). The mapping gives `IS OBSERVED TO` or `MUST NOT`, so the text alone reads as an observed run or a prohibition. Only the MODALITY flag and `epistemic = inferred` say otherwise.
5. **The no-merge vocabulary rule and "one surface, one concept" fragment the vocabulary.** 36 of the 170 definitions say "possibly the same as ..." (for example `retention-sweep` / `sweep` / `nightly-sweep` / `deletion-check` / `assetdeletecheck`). The overloaded "trashed" (IMM-008) cannot be marked per statement. I deviated from the letter of guide step 9 rule 4 here: `status=trashed` is used only where the status value is named, and unqualified "trashed asset(s)" get a separate `trashed-asset` concept.

Other points in NOTES.md:
- `conflicts-with` covers three different things: real contradiction, an inconsistency where both can hold (IMM-010 → IMM-009), and a conflict under one reading only (IMM-028.n4).
- The pattern depends on capitalization of ALWAYS / NEVER / AFTER (IMM-015.n1, IMM-017.n8, IMM-022.n1).
- The MODALITY flag for ONLY IF was applied inconsistently (IMM-012 flagged, four similar cases not).
- Behavior found only in `detail` was not normalized, as the guide says; for IMM-008 and IMM-032 the `detail` states the behavior better than the claim.

**Method**
Statements and vocabulary were hand-written per observation in a scratch script. The script computes `pattern` and `modality` with the linter's own functions, attaches `terms` by longest-match lookup of my hand-written surfaces (I reviewed the full list), and sums `decisions`. Effort is roughly 2–3 hours of equivalent careful human work, about half of it on reading the rules and building the vocabulary.

Files are in `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/normalized/discovery/C/immich/`:
- `statements.jsonl`
- `observations.jsonl`
- `local_vocabulary.jsonl`
- `NOTES.md`

Scratch sources are in `/tmp/claude-1000/s/129898598010/scratchpad/norm_C_immich/` (`stmts1.py`, `stmts2.py`, `vocab.py`, `dsl.py`, `build.py`).All 38 immich observations are normalized.

**Counts**
- Observations: 38 (8 copied from the pilot with corrections, 30 normalized here)
- Statements: 193 (48 from the pilot, 145 new); mean 5.1 per observation, min 1, max 11
- Concepts: 156 (42 pilot ids reused, 114 new); 28 definitions say "possibly the same as ..."
- Residual / dropped: 0 / 0; verbatim coverage mean 98 %, min 92 %

**Linter**: `errors: 0   warnings: 1`. The remaining warning is `IMM-002.n2: no terms` ("... the System MUST return 204."). The pilot's only term there was `assets` taken from the endpoint path, which guide step 9.8 excludes, so I left the warning standing.

**Normalizable**: full 34, partial 4 (IMM-034, 035, 036, 037), none 0.

**Judgment calls**: 230 self-reported (mean 6.1, max 12 per observation).
- 139 are recorded in the output and counted mechanically (99 assumption/ambiguity entries, 40 non-inherited statuses).
- 91 are split / merge / WHILE-versus-IF / pattern choices, counted by me afterwards and probably low.
- The 8 pilot records keep the pilot's own numbers.
- My estimate of points where a second careful normalizer could differ is 350 to 450; that includes clause wording, relation type and concept ids, which the 230 does not.

**Five most important rule problems**
1. **Absence in an intended observation has no legal form.** IMM-006 "There is no separate 'trash' or 'restore' permission": `MUST NOT` is forbidden for a rule by omission, `IS OBSERVED TO` with intent=intended needs a `LIMITATION:` entry that does not apply, and a non-guarantee has the wrong meaning. I got out only because `conflicts` happened to say "in the code I searched", which let me give the statement its own status.
2. **Observation-level `intent = intended` forces `MUST` onto mechanism and "cannot" sentences.** Examples: IMM-019.n1 "The retention sweep MUST select by deletedAt ONLY, not by status", IMM-032.n1, and IMM-011.n1 where a silent no-op becomes `MUST NOT restore`. Conversely, "would" predictions and FAQ "will re-appear" become `IS OBSERVED TO` though nobody observed anything (IMM-013.n6, IMM-023.n6/n7, IMM-027.n5, IMM-031.n5).
3. **The rule files contradict each other on source notes and conflict readings.**
   - `controlled-language.md` §6 says a `SOURCE NOTE:` makes an observation at most partial; guide step 10 says full means all behavior is patterned.
   - Guide step 2 sends coverage caveats to a `SOURCE NOTE:` statement; `ambiguity.md` §4 sends them to `uncertainty_notes`.
   - `ambiguity.md` §5.2 (no statement), §5.1/§4 (low-confidence voice statement) and `controlled-language.md` §6.4 (residual) give three destinations for a doc reading; I applied §5.2 in IMM-028 and §4 in IMM-018.n5.
   - These changed statement counts and the full/partial label.
4. **`ONLY IF` and `UNLESS` cannot carry common source shapes.**
   - "Does X, but only if/when C" asserts both the effect and the necessary condition; `ONLY IF` keeps only the condition (IMM-012, 022, 024, 025; 7 MODALITY flags).
   - One trailing "unless" over two effects cannot be written without choosing its scope, so IMM-032.n6 keeps the clause verbatim in `[[ ]]`.
   - Other shapes with no fitting keyword: "regardless of <value>", "always" meaning unconditionally, "the only way to X is Y", and a race with no stated outcome.
5. **The vocabulary rules break on overloaded words and identifier collisions.**
   - "trashed" means status = 'trashed' or deletedAt set, and the one-surface-one-concept rule cannot express that; I had to add `trashed-asset` and `trashed-offline`.
   - `AssetDelete` is both a job and an event under one slug rule; `deletedAt` and `asset.deletedAt` get two ids.
   - Noun/verb words (`trash`, `restore`, `deleted`, `count`, `status`) needed a per-statement opt-in, which is judgment the output does not show.
   - "Do not merge" produced 28 near-duplicate concepts, such as actual-removal / real-deletion / physical-removal / permanent-deletion.

**Pilot corrections**
- Removed term tags taken from endpoint paths, identifiers and verbs (IMM-002, 014, 020, 026).
- Removed the relation IMM-026.n1 `depends-on IMM-027`, because the observation does not name IMM-027.
- Added the terms the pilot script missed.
- Texts, spans, status and flags of the 48 pilot statements are unchanged; each carries `"from_pilot": true`.

`detail`-only behavior was not normalized, as the guide prescribes; NOTES.md lists what was lost per observation. No second reader checked the statements against the observations.

Files are in `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/normalized/discovery/A/immich`:
- statements.jsonl
- observations.jsonl
- local_vocabulary.jsonl
- NOTES.md

The build script is `/tmp/claude-1000/s/129898598010/scratchpad/norm_A_immich/build.py`, with `vocab.py` and `lib.py` beside it.Normalization of the pocketbase discovery observations (team A, no-glossary) is complete and the linter passes with 0 errors and 0 warnings.

| | |
|---|---|
| Observations | 37 (PB-001 to PB-037), each with a record |
| Statements | 230: 51 copied from the pilot (8 observations), 179 written here (29 observations) |
| Concepts | 179 in the local vocabulary (36 pilot ids reused, 143 new) |
| Linter | 0 errors, 0 warnings, run with `--vocab ... --subset` |
| Normalizable | full 34, partial 2 (PB-011, PB-033), none 1 (PB-037) |
| Judgment calls | 351 self-reported (237 recorded mechanically, 114 split/merge/WHILE-IF/pattern choices); mean 9.5 per observation, max 23 (PB-006) |

For the 29 observations written here the count is 288, about 9.9 per observation. My estimate of points where a second careful normalizer could differ is 12 to 18 per observation.

Three things to know before using the output:
- **Pilot correction:** PB-028.n8 was changed from `CAN` to `IS OBSERVED TO` with a MODALITY flag, because the final rules map "would" that way. All other pilot statement texts are unchanged.
- **Terms were assigned by script:** longest match of my hand-written vocabulary surfaces against each statement text, also re-run over the pilot statements. One pilot term changed (PB-011.n2). I did not check all 730 term occurrences one by one.
- **No full re-read:** I did not re-read all 179 statements against their observations after writing them. No residual and no `UNPATTERNED:` statement was needed, but that partly reflects choices that hide difficulty; NOTES.md section 4 lists the statements I do not fully trust.

The five most important rule problems (NOTES.md lists 25, with obs ids):

1. **Rule by omission in an intended observation has no legal form (PB-036.n7).** `controlled-language.md` §6.9 forbids `MUST NOT`, and the linter rejects `IS OBSERVED NOT TO` with intent = intended unless a `LIMITATION:` entry exists. The observation does not call it a limitation; I wrote the entry anyway and said so in it. The line between "does not do X" and "has no X" is undefined, and I wrote PB-010.n6, PB-022.n1, PB-032.n7 and PB-034.n9 as `MUST NOT`.
2. **intent = intended forces `MUST` onto inferred or purely descriptive content.** PB-010.n4 is "inferred from statement order; no test covers it" yet must be `MUST`. PB-017.n5 becomes "the lookup MUST error", and PB-013.n2 is similar.
3. **Hedges and "would" predictions have no faithful form.**
   - "would" becomes `IS OBSERVED TO` by rule although nothing was observed (PB-006.n11, PB-017.n7, PB-028.n8).
   - "appears to remain valid" and "appear possible" (PB-033.n3, PB-034.n12) fit neither the soft-bound segment nor a keyword. I kept the hedge verbatim in a parenthesised `[[ ]]` segment next to the unhedged verb, which is my own construct, not one from the rules.
4. **Two rules disagree on `SOURCE NOTE:` and `normalizable`, and "partial" is undefined for an unknown observation worded as facts.** `controlled-language.md` §6 says both escapes make the observation at most partial; guide step 10 does not mention source notes; the linter checks only unpatterned. So choosing a side field over a source note silently decides full versus partial (PB-015, PB-034, PB-016 versus PB-037). PB-033 is `unknown` but asserts five facts, which `unknown-obs-fact` turns into `inferred` statements stronger than the observation; I marked it partial, but full is equally defensible.
5. **Exception, conflict and source-voice rules do not fit several cases.**
   - PB-036: one of three exemptions is the negation of the `WHILE` state, so it cannot be an `UNLESS`; the single source sentence ends up cited six times across two mechanisms.
   - PB-036: the `conflicts` field is a "contrast" with PB-009, but the rules force `conflicts-with`, which overstates it.
   - PB-015, PB-025, PB-032: "the code does X" inside the uncertainty text has no `voice` basis and gets downgraded to `inferred` in an explicit observation.
   - Mixed setting and request conditions give sibling statements different leading clauses and patterns (PB-021, PB-022, PB-025.n2).

One vocabulary issue also affects comparability: one-surface-one-concept breaks on overloaded words (OTP, MFA, "the code", caller, password), and do-not-merge produced 18 "possibly the same as" near-duplicates.

Flag counts are not comparable between the pilot part and my part: I recorded 55 REFERENT assumptions in 29 observations, where the pilot recorded 9 in 32. Ten pilot statements also keep `confidence: high` despite an ambiguity entry, whereas mine default to medium.

Files are in /home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/normalized/discovery/A/pocketbase:
- statements.jsonl
- observations.jsonl
- local_vocabulary.jsonl
- NOTES.md

The hand-written statement source and build script are in /tmp/claude-1000/s/129898598010/scratchpad/norm_A_pocketbase (data.py, vocab.py, build.py).All 40 `temporal` observations are normalized and the linter passes with 0 errors and 0 warnings.

## Counts

| | |
|---|---|
| Observations | 40 (TMP-001 to TMP-040), each with a record |
| Statements | 214 (mean 5.35 per observation, min 1, max 11) |
| Concepts | 183 (27 defined with "possibly the same as …") |
| Normalizable | full 34, partial 6 (TMP-013, 015, 024, 030, 039, 040), none 0 |
| Judgment calls | 305 self-reported (mean 7.6, max 13): about 194 recorded in the output, about 111 split/merge/clause choices |
| Residual / dropped | 0 residual, 4 dropped (3 headings, 1 summary sentence) |
| Verbatim coverage | mean 98%, min 97% |

I think the real number of places where a second normalizer would differ is nearer 10 to 12 per observation. The statements were written in one pass with no second independent check.

## Pilot observations

The 8 pilot observations (TMP-001, 003, 008, 012, 015, 020, 026, 040) were copied with the pilot's concept ids, and terms were re-tagged. Six are unchanged in text. Two were corrected:

- **TMP-040:** pilot n5 cited a span containing two facts and a hedge that its text did not carry. These are now n5 to n7, with the hedge in `uncertainty_notes` of n4.
- **TMP-040:** pilot n6 dropped the hedge "appear unlikely"; it is now kept as `[[appear unlikely]]` in n8.
- **TMP-012.n6:** the wrong `Registry` term (matched inside "registry-cleared") is gone.

## Five most important rule problems

1. **Descriptive clauses under `intent = intended` have no fitting modal.** "A speculative task is lost together with the registry" and "the caller observes a delay" are false with `MUST`, and `IS OBSERVED TO` needs a `LIMITATION:` assumption the observation does not support. I stretched `LIMITATION` for TMP-022.n8 and TMP-029.n7, and used `MUST` with a flag for TMP-017.n6 and TMP-002.n4.
2. **The rules contradict each other on whether a `SOURCE NOTE:` makes an observation partial.** `controlled-language.md` §6 says yes; `NORMALIZER_GUIDE.md` step 10 implies no; the linter only enforces it for `unpatterned`. I followed §6, so TMP-024 and TMP-030 are partial only because of one source note each. Under the guide's wording the split would be full 36, partial 4.
3. **The linter's case-insensitive one-surface-one-concept check conflicts with "do not merge".**
   - Forced merges: `Rejection` (message) with `rejection` (act), and `accepted event` with `Accepted event`.
   - Bare stage values `ADMITTED` and `COMPLETED` cannot be tagged at all.
   - Forced splits of obvious duplicates: `history.maxTotalUpdates` / `maxTotalUpdates` / `total-Updates limit`, seven caller variants, and five registry-cleared/Unavailable error variants.
   - The pilot ids I had to reuse already merge against the rule (the three worker message kinds), so the vocabulary's merging policy is not uniform.
4. **Cross-observation pointers in `conflicts` only offer `conflicts-with` or `exception-of` (`ambiguity.md` §5.3).** TMP-004's "Asymmetry with TMP-005/006" is a contrast, but I wrote `conflicts-with` as prescribed, so a contradiction check will count it. For TMP-016 ("See TMP-017", which the observation resolves itself) I deviated and used `see_also` plus `source_conflict`. TMP-018 cites TMP-036 where TMP-034 seems meant; there is no place to record a wrong reference.
5. **Unmarked exceptions inside one observation set two rules against each other.** `atomicity.md` §5 says a general statement with a known exception but no `UNLESS` is an error, while `FORMAT.md` §5 forbids adding one by inference. This hit TMP-002.n1, TMP-028.n1 and TMP-016.n1 ("all Updates are aborted" next to "… are not aborted"). I left `UNLESS` out and flagged it, using `[[all Updates]]` in TMP-016.

`NOTES.md` covers 13 further rule problems (items 6–18), led by the missing construct for an ordered sequence of more than two things (TMP-030's five guards became one chained-`BEFORE` statement) and the `afterwards` → `EVENTUALLY` mapping losing order (TMP-019). It also lists what could not be normalized safely.

## Files

Output, in `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/normalized/discovery/A/temporal/`:
- `statements.jsonl`
- `observations.jsonl`
- `local_vocabulary.jsonl`
- `NOTES.md`

Scratch (hand-written statements and vocabulary, plus the bookkeeping script), in `/tmp/claude-1000/s/129898598010/scratchpad/norm_A_temporal/`:
- `content.py`
- `vocab.py`
- `build.py`**Result: pocketbase normalized, team C, no-glossary variant**

| | |
|---|---|
| Observations | 37 (PB-001 to PB-037) |
| Statements | 225 (mean 6.1 per observation, min 2, max 13) |
| Concepts in local vocabulary | 224 (758 term occurrences) |
| Linter | 0 errors, 0 warnings; verbatim coverage mean 98 %, min 94 % |
| Normalizable | full 33, partial 3 (PB-011, PB-024, PB-033), none 1 (PB-037) |
| Judgment calls (self-reported) | 308 (mean 8.3 per observation, max 23 on PB-009) |

The 308 judgment calls break down as:
- 152 recorded assumptions and ambiguities
- 62 statuses that are not inherited
- 18 residual or dropped items
- 76 non-obvious splits, merges and clause choices — this last figure is my per-observation estimate, probably an undercount

Choosing concept ids and deciding what counts as a term are not in the 308.

**Five most important rule problems**

1. **Exception with weaker status than the rule (PB-009, PB-007).** `atomicity.md` §5 requires `UNLESS` on a general statement with a known exception. In PB-009 the exception ("RealIP empty, check skipped") is only inferred and stands in `uncertainty`, so an inferred condition now sits inside explicit `MUST` statements (n1, n2, n6, flagged `STATUS`). Conversely, PB-007's exception appears only in `hard_to_model`, which is not normalized, so PB-007.n1 is too strong when read alone.

2. **Rule by omission in an intended observation (PB-036.n6; also PB-007.n2, PB-032.n7, PB-034.n9).** §6.9 forbids `MUST NOT`, but the linter then demands a `LIMITATION:` assumption for `IS OBSERVED NOT TO` with `intent = intended`. That entry is false here, since the absence is not an acknowledged shortcoming. "Must not do X" versus "does not do X" is not decidable from most claims.

3. **`stated` may raise status, while FORMAT.md says never upgrade (PB-005.n4, n5).** The uncertainty text says the sentTo behaviour "is tested", which `ambiguity.md` §4 would allow as explicit/intended with `MUST`. I kept the inherited inferred/observed status with `IS OBSERVED TO` and a `STATUS` flag. Two careful normalizers will choose different modal keywords here.

4. **One surface, one concept (linter) versus overloaded words (§6.8 "keep two concepts").** `email`, `password`, `code`, `counter`, `expiry`, `duration` and `AuthAlert`/`authAlert` each carry two or three senses that the linter forces into one concept. My workarounds were artificial longer surfaces (`send an email`, `AuthAlert is enabled`), a changed subject in PB-004.n5, and "OTP duration" where the claim says "duration" in PB-006 and PB-008. The `terms` field therefore asserts sameness the observations do not assert.

5. **No modal for hedges and predictions, plus the `SOURCE NOTE` inconsistency.**
   - "appears to" and "appear possible" had to become `IS OBSERVED TO [[appear ...]]` (PB-009.n9/n10, PB-033.n3, PB-034.n13), with the segment inflected rather than verbatim.
   - "would" became `IS OBSERVED TO` (PB-006.n11, PB-017.n6, PB-028.n8), so the text alone is stronger than the source.
   - `controlled-language.md` §6 says `SOURCE NOTE:` makes an observation at most partial; the guide and the linter do not. I therefore put test-coverage sentences in `uncertainty_notes` and used `SOURCE NOTE:` only in PB-037.

**Other things to know**

- `terms` were attached mechanically from my hand-written vocabulary by longest-surface matching. I reviewed the full listing once and fixed the false matches; after that fix I only spot-checked eight statements.
- 116 of 225 statements have confidence `medium`, so that level discriminates little.
- PB-024 is `partial` because of two residual words ("Unlike OTP failures").
- `detail` and `hard_to_model` were not normalized; NOTES.md lists what was left there.
- My cut is not independent for PB-018 (a worked example in the guide) or for PB-002, PB-004, PB-009, PB-011, PB-024, PB-028 and PB-034, whose statements are quoted in the rule files.

NOTES.md lists 20 rule problems in total, each with observation ids.

Files are in `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/normalized/discovery/C/pocketbase/`:
- statements.jsonl
- observations.jsonl
- local_vocabulary.jsonl
- NOTES.md

Scratch sources (hand-written statements `p1.py`, `p2.py`, `p3.py`, plus `vocab.py`, `dsl.py`, `build.py`) are in `/tmp/claude-1000/s/129898598010/scratchpad/norm_C_pocketbase/`.All 40 `temporal` observations are normalized and the linter passes with 0 errors.

| | |
|---|---|
| Observations | 40 (TMP-001 to TMP-040) |
| Statements | 222 (mean 5.55 per observation, min 2, max 12) |
| Concepts in the local vocabulary | 208 (816 term occurrences) |
| Linter | 0 errors, 2 warnings |
| Normalizable | full 36, partial 4 (TMP-013, TMP-015, TMP-039, TMP-040), none 0 |
| Judgment calls (self-reported) | 321 (mean 8.0 per observation, max 19 on TMP-029) |
| Verbatim coverage | mean 98 %, min 95 % |

- **Warnings:** both are "no terms" (TMP-014.n5, TMP-027.n3), accepted because their only nouns are generic words or sit inside an ambiguous segment.
- **Judgment calls:** 215 recorded assumptions/ambiguities, 29 non-inherited statuses, 6 residual/dropped items, and 71 split/merge/pattern choices. The 71 is my own per-observation estimate and probably low. Concept-boundary decisions in the vocabulary are not counted.
- **Not safely normalized:** two `UNPATTERNED:` statements (TMP-013.n4, TMP-015.n7) and one residual in TMP-040 ("which may make their sort position irrelevant").

Two caveats on method:
- **Independence:** the rules files contain the pilot's own statements for TMP-003 and TMP-015 (full worked examples) and single statements for TMP-001, TMP-008 and TMP-026. My cut of those five observations is therefore not fully independent of the rule designer's.
- **Bookkeeping by script:** statement texts, spans, relations, flags and record notes are hand-written per observation. `pattern` and `modality` are computed with the linter's own functions. `terms` are filled by longest-match of my hand-written vocabulary against each text, so I checked the untagged remainder of every statement once, not each of the 816 occurrences.

## The 5 most important rule problems

1. **The `LIMITATION` door is too narrow.** With `intent = intended`, `IS OBSERVED TO` is allowed only for a documented shortcoming. Intended observations also contain plain facts and consequences that are not goals. I stretched `LIMITATION:` for TMP-012.n1, TMP-022.n9 and TMP-029.n7. Where I did not, the result is an odd obligation, e.g. TMP-017.n6 "the caller MUST time out", TMP-002.n1 and TMP-002.n4.
2. **Pointers to other observations in `conflicts` force a wrong relation type.** `ambiguity.md` 5.3 prescribes `conflicts-with` for any such pointer, including "Asymmetry with…" and "See TMP-015", where both rules can hold. That contradicts the definition in `atomicity.md` 4; 5 of my 10 `conflicts-with` relations are not conflicts. `atomicity.md` 5 also names no relation type for an exception that lives in another observation, and `exception-of` points the wrong way from the general rule (TMP-001 to TMP-029).
3. **Status rules have gaps.**
   - Behavior claims found in `conflicts` that are not a source voice have no status rule (TMP-020.n3 and n4).
   - "Evidenced by code comment only" is not covered by the phrases that justify `stated` (TMP-038).
   - "A functional test shows X" inside an unknown observation fits both `voice` (giving `MUST`) and `unknown-obs-fact` (giving `IS OBSERVED TO`), so the same sentence gets different modals (TMP-039.n6).
4. **Pattern is decided by keywords, not by what the rule is.**
   - TMP-036 is labelled "Concurrency invariant" but classifies as `ubiquitous`.
   - The five-step guard order in TMP-030 cannot be an `ordering`.
   - "before"/"after" inside a condition or with a duration would wrongly become `ordering` if uppercased (TMP-011.n1, TMP-029.n3).
   - "afterwards" must become `EVENTUALLY`, which overstates the delay (TMP-019.n3).
   - A `MODALITY` ambiguity can never be left open, because every statement needs exactly one modal keyword (TMP-037.n6 and the "cannot" cases).
5. **Term rules conflict with the linter and the domain.**
   - Guide step 9.3 gives slugs like `busy_workflow`, but the linter's concept pattern rejects `_`; I used `-`.
   - Case-insensitive "one surface, one concept" collides with state `Admitted` versus stage `ADMITTED` and with `Rejection` (message) versus `rejection` (act). I had to add the words "stage" and "message" to statement texts.
   - "Do not merge" yields about 30 near-duplicate concepts marked "possibly the same as…", including seven caller-like actors and four names for the total-updates limit.

`NOTES.md` lists 16 rule problems in total with observation ids; the remaining ones include table versus list of pairs (TMP-031), labels that carry content, and behavior left in `detail`.

Files are in `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/normalized/discovery/C/temporal/`:
- `statements.jsonl`
- `observations.jsonl`
- `local_vocabulary.jsonl`
- `NOTES.md`

Scratch sources (hand-written statements in `p1.py` to `p4.py`, `vocab.py`, `build.py`, `dsl.py`) are in `/tmp/claude-1000/s/129898598010/scratchpad/norm_C_temporal/`.