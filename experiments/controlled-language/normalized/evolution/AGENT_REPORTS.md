

---
## agent result: v2:63d3dd74f3f66118b4a8b48f284e55aaa4a27445fa11a2cc5b663c096c387f5b

Both inputs are normalized and mapped, but the frozen linter does not pass on either: it reports 42 and 74 errors, all caused by the id format of the inputs. Its id pattern requires `[A-Z]+-\d+`, and these observations are named `ACT-E01` / `PB-E01`, so every sid and every relation target is rejected. With only that pattern widened in a scratch wrapper, both files give 0 errors and 0 warnings.

Output folders:
- `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/normalized/evolution/D1_actual_before/`
- `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/normalized/evolution/D1_pocketbase_after/`

Each holds `statements.jsonl`, `observations.jsonl`, `local_vocabulary.jsonl`, `statements_C.jsonl`, `NOTES.md`, plus a `proposals.jsonl` I added for the unmapped terms (terminology.md §10). Both `NOTES.md` writes succeeded.

| | D1_actual_before | D1_pocketbase_after |
|---|---|---|
| Observations | 11 (all full) | 12 (9 full, 3 partial: PB-E01, PB-E05, PB-E08) |
| Statements | 27 | 50 |
| Patterns | conditional 10, event 8, ubiquitous 5, formula 4 | event 18, ubiquitous 10, conditional 10, ordering 5, state 3, invariant 3, open-question 1 |
| Modalities | OBSERVED 24, OBSERVED NOT 3 | MUST 32, MUST NOT 10, OBSERVED 4, OBSERVED NOT 1, MAY 2, UNKNOWN 1 |
| Residual / dropped | 0 / 0 | 2 / 0 |
| Local concepts / term occurrences | 37 / 87 | 54 / 204 |
| Frozen linter | 42 errors (27 sid format, 15 relation target), 0 warnings | 74 errors (50 sid format, 24 relation target), 0 warnings |
| Linter with id pattern widened | 0 errors, 0 warnings | 0 errors, 0 warnings |
| Mapping: exact | 40 | 113 |
| Mapping: alias | 21 | 33 |
| Mapping: subtype | 3 | 4 |
| Mapping: related | 6 | 3 |
| Mapping: ambiguous | 3 | 16 |
| Mapping: unmapped | 14 (7 new ids) | 32 (12 new ids) |
| Text changed in step 2 | 0 statements | 9 statements (original in `text_b`) |
| Glossary version | `c62dc8e4de6308993e57af39369bca09287b16828b76a91793c13734c6ff5e80` | `56ed0bfcda0741d9e8840f2c4c2b267e0c854c4a432ea7d8695c0113b8e8c931` |

Two things to know before using the output:
- **Late step-1 correction:** after step 2 had started I removed one term from `statements.jsonl` (ACT-E05.n2, the word `category` inside the quoted menu label "Move to a category"). The reason is guide step 9.8 (quoted literals are not terms), not the glossary, but it happened after the glossary was read.
- **Skipped linter checks:** because the frozen linter's id pattern does not match, it silently skips the sid-numbering check and the relation-target-exists check on these files.

Judgment calls, actual:
- **ACT-E01:** kept as one formula with a `WHERE` binding for "the held amount is the manually held amount". That binding is the operand most likely to differ between versions, so splitting it out was the alternative.
- **ACT-E03:** six statements; the strictly-positive branch (n4–n6) rests on an IMPLIED assumption, and "(floored at 0)" is kept verbatim with a BOUNDARY question.
- **ACT-E04:** "Afterwards" written as `WHEN the hold has been reset`, not `EVENTUALLY`. All three statements stay inferred, with a STATUS question on n1.
- **ACT-E05:** the parenthesis about "Move to a category" became its own statement at medium confidence.
- **ACT-E11:** one statement for a figure used in two places.
- **Mapping of "amount held for next month":** left `ambiguous` on the bare-word entry `Hold`. The glossary's To Budget uses `SelectedHold`, the observation binds it to `ManualHold`, and the two are `distinct_from` each other.
- **Unlisted handler ids:** `budget/reset-hold` and `budget/set-carryover` are mapped `related` with alias proposals, because their spelling is not listed.
- **Glossary drift:** the definitions of `ToBudget` and `FromLastMonth` use the selected hold, while these observations use the manual hold. I mapped by name and noted the difference.

Judgment calls, pocketbase:
- **PB-E01:** cut like the pilot's PB-002 (one prohibition plus three means). The untested 500 branch stays `MUST` with a STATUS question, and "whether it weakens the non-disclosure property" became an `UNKNOWN:` statement.
- **Version-relative wording:** "no longer masked" (PB-E01), "changed from … to …" (PB-E05) and "was removed" (PB-E08) are carried only as the state at this commit. The "equivalent unless …" comparisons went to `residual` in PB-E05 and PB-E08.
- **PB-E03:** `UNLESS the issuance cap is hit` on all three statements, with a `depends-on` relation to PB-E04 because no relation type means "has an exception described in".
- **PB-E09:** eight statements. "regardless of the outcome" could not be written with `EVEN IF` and stays in source words.
- **PB-E10:** `tokenKey` and `password` are separate `MUST NEVER` statements, which the linter classifies as invariants despite the `WHILE` clause.
- **Bare "record" and "password" in step 2:** treated as selected (text changed under R7.3) only where a qualifier stands in the same sentence or observation: PB-E01, PB-E02, PB-E07.n3 for record; PB-E03, PB-E06, PB-E10 for password. Elsewhere they are `ambiguous`: `record` 13 times in PB-E04, PB-E09 and PB-E10, `password` twice in PB-E07.
- **Hook handlers:** the two handler mentions are unmapped actors and need a human decision.
- **Overloaded "email":** it means an address in some statements and a message in others. The linter allows one concept per surface, so step 1 has one concept marked OVERLOADED; step 2 splits it into `auth:Email` and a new `OTPEmail`.
- **Outcome and constant terms not linked:** the glossary has terms for the 400, 429 and 401 responses and for the cap and attempt numbers, but codes, numbers and quoted messages are not terms under the guide.

`hard_to_model` and `detail` were not normalized. For PB-E11, `hard_to_model` holds a behavioural remark (ordering against a fast auth-with-otp call is not guaranteed) that appears nowhere in claim, uncertainty or conflicts. The full lists of rule problems are in the two `NOTES.md` files.

---
## agent result: v2:da6fd7890646d4bb54c2e1a0890ae0fcb9d6fde2bc9a63b362a9debffccd0929

Both files are normalized (steps 1 and 2) and all outputs are written, but the frozen linter still exits 1 on both. Every remaining error comes from its id patterns rejecting the `E` ids (`ACT-E01`, `PB-E01`), which cannot be fixed in the output.

## Results per file

| | D1_actual_after (actual) | D1_pocketbase_before (pocketbase) |
|---|---|---|
| observations | 16, all `full`, 1 dropped fragment | 10, all `full`, nothing dropped |
| statements | 50 | 30 |
| local concepts | 48 | 36 |
| self-reported judgment calls | 70 (max 13, ACT-E05) | 39 (max 10, PB-E07) |
| frozen `lint.py` | 83 errors, 0 warnings | 44 errors, 0 warnings |
| of which `sid must be <obs_id>.n<k>` | 50 | 30 |
| of which `relation target must be a sid or an observation id` | 33 | 14 |
| scratch linter copy, id patterns accept `E` | 0 errors, 0 warnings | 0 errors, 0 warnings |
| statement texts changed in `statements_C.jsonl` | 1 (ACT-E01.n1) | 6 (PB-E01.n2-n4, PB-E03.n1-n3) |

- **Linter:** `SID_RE` / `OBS_RE` in `lint.py` require digits directly after the hyphen. The scratch copy changes only those two regexes; the rules files are untouched.
- **Step order:** the step-1 files of both inputs were written before `terminology.md` and the glossary were opened, and were not changed afterwards.
- **`statements_C.jsonl`:** `lint.py` cannot lint it (concept id format). I checked instead that every surface occurs in the text, every non-`new:` id exists in the glossary, and pattern and modality are unchanged by the text edits.

## Mapping label counts (glossary `discovery-v1`)

Term occurrences, with distinct surface/concept pairs in brackets.

| label | actual | pocketbase |
|---|---|---|
| exact | 94 (23) | 71 (17) |
| alias | 28 (13) | 19 (8) |
| subtype | 2 (2) | 1 (1) |
| related | 5 (5) | 11 (5) |
| ambiguous | 10 (3) | 11 (3) |
| unmapped | 28 (13) | 5 (2) |

- **Glossary hashes:** actual `c62dc8e4de6308993e57af39369bca09287b16828b76a91793c13734c6ff5e80`, pocketbase `56ed0bfcda0741d9e8840f2c4c2b267e0c854c4a432ea7d8695c0113b8e8c931`.
- **New ids, actual (11):** `ToBudgetMenu`, `DesktopIncomeMenu`, `MobileIncomeBalanceMenu`, `HoldAmountStep`, `BudgetSummary`, `ForNextMonthFigure`, `RequestedHoldAmount`, `ResetIncomeCarryover` (all `new:actual:envelope:`), `new:actual:budget:CategoryType`, `new:actual:api:PublicApi`, `new:actual:api:BudgetMonthSummary`.
- **New ids, pocketbase (2):** `new:pocketbase:otp:OTPEmail`, `new:pocketbase:auth:ApplicationCode`.
- **Confidence:** 9 actual and 14 pocketbase statements went from high to medium because the mapping added an ambiguity; the old value is in `confidence_b`.

## Judgment calls and rule problems

**Actual**
- ACT-E05.n1 has intent `unclear` (basis `stated`), from "Whether ... was intended is not stated".
- ACT-E05.n5 states a claim about another commit ("at the discovery SHA ...") using an `IN` clause with a SCOPE ambiguity. "it is no longer tied to To Budget > 0" is in `dropped`; "still", "now" and "again" are not expressible.
- ACT-E11.n2 is a derived claim from the `conflicts` field ("UI and API can show different amounts"), written as `CAN`. No status basis exists for a non-voice claim in `conflicts`, so I used `uncertainty-default`.
- ACT-E14.n2 (one stored field, two meanings) is written as a `definition`, to avoid `MUST` on a structural fact.
- "only when" became `ONLY IF` in ACT-E06 and "when" became a leading `IF` in ACT-E17, so the two menu conditions are not symmetric.
- ACT-E05 cites ACT-012, which is not in the file; it is in `see_also` only.
- Ambiguous segments are kept in `[[ ]]` in ACT-E09.n1 (the slash between "Enable auto hold" / "Disable auto hold") and ACT-E15.n6 ("the same way").
- Step 2: "carryover flag" maps `exact` to the raw field `budget:CarryoverFlag` in all 13 occurrences; the expense or income meaning is only in `note`.
- Step 2: "amount held for next month" is resolved to `SelectedHold` in ACT-E01 (text changed) and is `ambiguous` (`envelope:Hold`) in ACT-E06 and ACT-E17.
- Step 2: `budget/reset-hold` and `budget/set-carryover` map `exact`, ignoring the `budget/` prefix.
- Step 2: `budget/reset-income-carryover` is `unmapped`; `DisableCurrentAutoHold` has the same effect but is named after one menu item.
- Quoted UI labels ("Hold for next month", "Reset next month's buffer", "Disable current auto hold") are untagged per the guide, although they are glossary surfaces.

**Pocketbase**
- PB-E02.n3 "application code cannot intervene" is written `IS OBSERVED NOT TO be able to intervene` with a forced `LIMITATION:` assumption. The language has no keyword for a derived inability; `UNPATTERNED:` was the alternative.
- PB-E03: "(and while the issuance cap PB-E04 is not hit)" is a second `IF` condition, and "in the background" is `EVENTUALLY`.
- PB-E04: the heading with "(skipped in dev mode)" became `UNLESS in dev mode` on all three siblings.
- PB-E07: the guard label is kept as subject and the verb "limit" is supplied. Window kind and which attempts count are flagged.
- PB-E08.n2 ("including when ... 401 with an mfaId") is a separate `EVEN IF` statement that repeats n1.
- `MUST NEVER` forces the pattern `invariant` on PB-E09.n1 and PB-E10.n4, although both are responses to one trigger.
- Step 2: bare "record" is `ambiguous` in PB-E04, PB-E07.n3, PB-E09 and PB-E10, because the observation never says "auth record" there. It is resolved to `AuthRecord` with a text change in PB-E01 and PB-E03.
- Step 2: "password" is `ambiguous` in PB-E07.n2 and PB-E10.n4.
- Step 2: "client" is a listed alias of `auth:Caller` but is mapped `related`, because the context does not fit.
- Step 2: "non-expired OTPs" maps by alias to `otp:OTPExpired`, the opposite state.
- "email" and "password" are overloaded, so some occurrences are untagged in step 1 and therefore absent from the C mapping.
- The glossary terms `otp:OTPConsumption` and `otp:VerifiedUpgrade` contradict this commit (PB-E08, PB-E09) and were not used.

## Files

Each output folder holds `statements.jsonl`, `observations.jsonl`, `local_vocabulary.jsonl`, `statements_C.jsonl` and `NOTES.md` (both `NOTES.md` writes succeeded; proposals for the new ids are inside them):
- `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/normalized/evolution/D1_actual_after/`
- `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/normalized/evolution/D1_pocketbase_before/`

Scratch, in `/tmp/claude-1000/s/129898598010/scratchpad/evonorm_n2/`:
- `/tmp/claude-1000/s/129898598010/scratchpad/evonorm_n2/gen1.py`
- `/tmp/claude-1000/s/129898598010/scratchpad/evonorm_n2/gen2.py`
- `/tmp/claude-1000/s/129898598010/scratchpad/evonorm_n2/patched/lint_idfix.py`

---
## agent result: v2:3bdd15f90cc8c70435959e91c0de8136d243e89aa7982925f9d013f3f815fb61

Both files are normalized and mapped, but the frozen linter does not pass on either: it rejects the observation id format itself, which I could not fix without changing ids.

## Linter result

`rules/lint.py` only accepts ids shaped `[A-Z]+-\d+`, so `X2-ACT-01` / `X1-PB-01` fail on every sid and every relation target. No other error and no warning is reported.

| file | frozen linter | of which sid format | of which relation target |
|---|---|---|---|
| X2_actual_after | 157 errors, 0 warnings | 125 | 32 |
| X1_pocketbase_after | 152 errors, 0 warnings | 129 | 23 |

As a cross-check I ran a scratch copy of the linter with only those two id regexes widened (the rules folder is untouched): 0 errors, 0 warnings for both files. Verbatim coverage is 98% mean, 96% minimum, in each file. `statements_C.jsonl` was not linted, because the linter requires `<repo>/<slug>` concept ids; I only checked it for consistency with step 1.

## Per file

| | X2_actual_after (actual) | X1_pocketbase_after (pocketbase) |
|---|---|---|
| observations | 20 | 19 |
| statements | 125 | 129 |
| normalizable | full 20 | full 19 |
| modalities | OBSERVED 93, MUST 14, OBSERVED NOT 9, UNKNOWN 3, MUST NOT 2, CAN 2, NOT GUARANTEED 1, DEFINITION 1 | MUST 86, MUST NOT 23, OBSERVED 8, MAY 3, OBSERVED NOT 3, UNKNOWN 3, DEFINITION 2, CAN 1 |
| status_basis | inherited 111, uncertainty-default 10, stated 4 | inherited 114, uncertainty-default 9, stated 6 |
| assumptions / ambiguities (step 1) | 13 / 21 | 14 / 14 |
| residual / dropped | 0 / 1 | 0 / 3 |
| local concepts | 93 | 83 |
| self-reported judgment calls | 90 | 88 |

## Mapping label counts (step 2, glossary `discovery-v1`)

Counts are term occurrences, with distinct (label, target) pairs in brackets.

| label | actual | pocketbase |
|---|---|---|
| exact | 144 (27) | 149 (15) |
| alias | 38 (12) | 44 (14) |
| subtype | 1 (1) | 32 (3) |
| related | 47 (17) | 75 (15) |
| ambiguous | 28 (4) | 21 (3) |
| unmapped | 138 (37) | 57 (19) |

- **Text changes:** none in actual; two in pocketbase, with the original in `text_b`. X1-PB-14.n5 changes "the record" to "the auth record", and X1-PB-05.n9 changes "the password itself" to "the OTP password itself".
- **Ambiguity entries:** they rise from 21 to 58 (actual) and 14 to 35 (pocketbase). One was added for every `ambiguous` mapping and for every link to a `conflicting` term where the observation does not state the reading.
- **Glossary version:** each statement carries the sha256 of its repo's glossary file as `glossary_version`.
- **Proposals:** I also wrote `proposals_C.jsonl` in each folder (37 and 19 records for the unmapped mentions); this was not asked for.

## Judgment calls

**Step 1**
- **Menu conditions (actual):** the five "only if" offer conditions of X2-ACT-13 are five statements, not a table, because they are not mutually exclusive. Each carries a MODALITY ambiguity.
- **Tables:** the four action-to-method mappings of X2-ACT-16 and the four early rejections of X1-PB-12 are one table statement each.
- **"cannot be switched" (X2-ACT-11.n9):** written `MUST NOT` with a MODALITY ambiguity; it is a derived inability, not a stated prohibition.
- **Negative search result (X2-ACT-11.n10):** written as a non-guarantee scoped `IN api.ts`.
- **Identifiers as concept ids (actual):** `buffered`, `buffered-selected` and `buffered-auto` merge "manual hold" / "manual buffer" and the "effective held amount" variants. One name used on two layers (`reset-hold`, `reset-income-carryover`) is one local concept.
- **Conflicts fields (X2-ACT-12, -18):** kept in `source_conflict` with no `conflicts-with` relation, because both behaviors can hold.
- **Everything intended is MUST (pocketbase):** this includes internals such as the handler's internal error return (X1-PB-04.n4, flagged STATUS).
- **Labels as context (pocketbase):** "Normal case (...)" became an IF condition and "Built-in attempt limit on OTP authentication:" became an IN clause; four other labels were dropped as headings.
- **Exceptions (pocketbase):** the dev-mode exception is `UNLESS` on seven siblings. "if and only if" in X1-PB-15 is split into a leading IF plus the negative branch.
- **Hedge (X1-PB-14.n10, n11):** "appears to apply" is kept as an ambiguous segment, which makes those two sentences ungrammatical.
- **Merges a stricter reader would split:** the `_otps` field list and the three `email` constraints are one statement each.

**Step 2**
- **Unlisted spellings:** where a term fits by definition but the spelling is not a listed alias (`reset-income-carryover`, `buffered-auto`, `__otpsCleanup__`, "extra rate-limit rule"), I mapped `related` plus an alias proposal. The terminology rules forbid declaring an unlisted paraphrase an alias, so `related` understates glossary coverage.
- **Overloaded bare words:** `hold`, `auto hold`, `record`, `password` and `limiter` are `ambiguous` unless the observation itself selects a candidate; I did not select from context alone.
- **UI elements (actual):** 21 of the 37 proposals are UI elements, for which the glossary has no terms or kind.
- **Hook names (pocketbase):** mapped `subtype` of `auth:Hook`; they recur in seven observations and should probably become terms.
- **Glossary disagrees with X1-PB-17:** `otp:OTPConsumption` says the OTP is deleted as soon as its code matches, while the observation says it is deleted after the auth response succeeded. I did not link "single-use" to it and adjusted nothing to the glossary.

## Rule problems

- **Id format:** the linter's id regex does not fit these observation ids (see above).
- **Concept id syntax:** it forbids `_`, so `zero_budget_months`, `_otps` and `__otpsCleanup__` could not be used as slugs.
- **Missing constructs:** there is no pattern for an ordered list of checks, for comparisons ("unlike the desktop menu"), or for a hedge inside a verb phrase.
- **`uncertainty-default`:** it forces plainly stated facts in the `uncertainty` field down to `inferred`.

Files are in `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/normalized/evolution/`, in the folders `X2_actual_after/` and `X1_pocketbase_after/`; each contains:
- statements.jsonl
- observations.jsonl
- local_vocabulary.jsonl
- statements_C.jsonl
- proposals_C.jsonl
- NOTES.md

Scratch scripts (builder, mapping tables, id-patched linter copy) are in `/tmp/claude-1000/s/129898598010/scratchpad/evonorm_n4/`.

---
## agent result: v2:4c55962f5fde04f1cb7fa2b1b17d5b5b67d48cdc964b787cdeb85ac45d4d77fd

Both input files are normalized (steps 1 and 2) and all files are written, but the frozen linter does not pass: it rejects the observation id format of these inputs, which I cannot fix from the normalizer side.

## Linter result

- **Frozen `lint.py`:** 157 errors for actual (123 sid + 34 relation) and 148 for pocketbase (124 sid + 24 relation). `SID_RE` / `OBS_RE` expect `<LETTERS>-<digits>`, so ids like `X1-ACT-01` fail on every sid and every sibling relation. There are no other errors and no warnings.
- **Same linter with only those two regexes widened** (a scratch wrapper; `lint.py` untouched): 0 errors, 0 warnings for both files, verbatim coverage mean 98 %, min 97 %.
- **`statements_C.jsonl`** cannot be run through `lint.py` (glossary ids are not `<repo>/<slug>`). I checked by script that every non-`new:` concept exists in the glossary and that pattern and modality still match the text after text changes.

## Per file

| | X1_actual_before | X2_pocketbase_before |
|---|---|---|
| observations | 20 (19 full, 1 partial) | 19 (18 full, 1 partial) |
| statements | 123 | 124 |
| local concepts | 111 | 97 |
| term occurrences mapped in step 2 | 396 | 442 |
| exact | 135 | 190 |
| alias | 63 | 68 |
| subtype | 23 | 24 |
| related | 40 | 73 |
| ambiguous | 9 | 2 |
| unmapped | 126 (47 proposed `new:` ids) | 85 (32 proposed `new:` ids) |
| texts changed in step 2 (original in `text_b`) | 1 | 21 |

`glossary_version` is the sha256 from `VERSION.json` (set `discovery-v1`): `c62dc8e4…` for actual and `56ed0bfc…` for pocketbase, both matching the files.

## Judgment calls

**Step 1**
- **Cross-observation pointers:** "(see X1-ACT-07)" and similar went to `see_also`, not relations; a relation to an observation id would also fail the frozen linter.
- **Modes:** "In an envelope budget" and "in envelope budgeting" are WHILE clauses sharing one concept. Named settings (OTP enabled, MFA enabled, dev mode) are WHILE, request properties are IF, which splits "In both cases no hooks/events fire" (X2-PB-01) into two statements.
- **Tables:** X1-ACT-12 is not a table because the observation says the menu conditions are independent. The three 400 cases in X2-PB-02 and X2-PB-12 are tables with an ELSE flag.
- **X1-ACT-20:** absences are written as observed facts with a STATUS flag rather than as non-guarantees. "At this commit" became "IN the observed commit," and the missing scope files are a SOURCE NOTE, which makes the observation partial.
- **X1-ACT-07:** "would reduce the hold" is inferred observed behaviour with a MODALITY flag; "no UI path … was found" is a non-guarantee. n12 may contradict n2 when To Budget <= 0; the observation does not address it, so no conflict relation was written.
- **X2-PB-07:** the dev-mode UNLESS is repeated on five siblings, and both threshold forms ("exceeds 9", "10 or more") are kept.
- **X2-PB-13:** the five conditions are one OR list repeated in four statements; "without revealing the reason" is a prohibition with a QUANTIFIER flag.
- **X2-PB-14:** "Attempts limit" is taken as the name of the built-in limit; "appears to apply" stays in an ambiguous segment.
- **X2-PB-15:** the test-comment sentence is inferred observed behaviour, not a MUST in a test voice.
- **X2-PB-17:** "(unlike password-reset confirmation)" is residual, so the observation is partial.
- **X2-PB-19:** the doc-comment wording is kept as `source_conflict` with no doc-voice statement.
- **Literals and slugs:** messages are in double quotes in the text while spans keep the source's single quotes. Slugs use `-` where identifiers have `_`, because the linter's concept regex has no underscore.

**Step 2**
- **Unlisted paraphrases are `related`**, even when the observation equates them with a listed identifier (for example "amount held for next month (`buffered`)", "attempts limit", "one-time password"). The terminology rules have no label for this case, so the `related` counts are inflated.
- **Later-version definitions:** approved terms whose definition describes a later product state are still `exact`/`alias`, with the difference in the term note. This applies to ToBudget and FromLastMonth ("selected hold" versus `buffered`), CoverOverbudgeted, and HoldForNextMonth (conflicting in the glossary).
- **Possible contradictions with the glossary:** OTPConsumption timing differs from X2-PB-16, and VerifiedUpgrade contradicts X2-PB-17. Neither is mapped; both are recorded in the pocketbase `NOTES.md`.
- **Text changes:** bare "record" became "auth record" or "OTP record", and bare "password" became "OTP password", only where the observation selects the meaning. Code literals and verbatim parentheses were left unchanged. The one actual change is "Holding" to "Holding for next month" in X1-ACT-07.n9.
- **Not mapped by surface:** "email" as a sent message is unmapped although it equals the name of `auth:Email`; bare "MFA" in "for MFA purposes" is `related`, not the listed alias of the setting.
- **Unmapped UI elements:** most of the actual unmapped mentions are UI elements (menus, modals, forms), for which the terminology rules have no kind.

Each `NOTES.md` also holds the full list of flagged mappings, the proposal table for `new:` ids, and the rule problems.

Files are in `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/normalized/evolution/X1_actual_before/` and `/home/jeroen/code/protoku/atlas/semantic-modeling-research/experiments/controlled-language/normalized/evolution/X2_pocketbase_before/`:
- statements.jsonl
- observations.jsonl
- local_vocabulary.jsonl
- statements_C.jsonl
- NOTES.md

The generator scripts and the lint wrapper (`lintx.py`) are in `/tmp/claude-1000/s/129898598010/scratchpad/evonorm_n3/`.