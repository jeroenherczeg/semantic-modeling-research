# Normalizer C, repo `actual`, discovery set, NO-GLOSSARY variant

Input: the 38 observations with `repo = actual` in `observations/_combined/discovery.jsonl` (ACT-001 to ACT-038).
Rules read: `FORMAT.md`, `rules/controlled-language.md`, `rules/atomicity.md`, `rules/ambiguity.md`, `rules/NORMALIZER_GUIDE.md`, and `rules/lint.py` (to see what is checked).
Not read: `terminology.md`, `glossary/`, any other normalizer's output, held-out data, evaluations.

## Counts

| | |
|---|---|
| observations | 38 |
| statements | 193 (mean 5.1 per observation, min 2, max 9) |
| concepts in `local_vocabulary.jsonl` | 184 (598 term occurrences) |
| normalizable | full 31, partial 6 (ACT-008, 010, 011, 033, 036, 037), none 1 (ACT-038) |
| patterns | event 77, ubiquitous 49, formula 18, state 16, open-question 9, source-note 6, conditional 5, definition 4, ordering 4, unpatterned 3, non-guarantee 1, invariant 1; table 0, transition 0, authorization 0 |
| modalities | OBSERVED 77, MUST 67, MUST NOT 11, OBSERVED NOT 11, UNKNOWN 9, NONE 9, DEFINITION 4, CAN 3, SHOULD NOT 1, NOT GUARANTEED 1; MAY 0, SHOULD 0 |
| status_basis | inherited 154, stated 14, uncertainty-default 14, voice 6, unknown-obs-fact 5 |
| relations | refines 22, consequence-of 21, depends-on 17, conflicts-with 14, alternative-of 8, exception-of 2, part-of 2 |
| statements with assumptions / ambiguities / `[[ ]]` | 64 / 61 / 5 |
| residual items / dropped items | 2 / 3 |
| linter | 0 errors, 1 warning (`ACT-029.n3: no terms`, accepted: "values saved for the other type" has no domain noun phrase that is not generic) |
| verbatim coverage | mean 99 %, min 96 % |

## Judgment calls (honest count)

251 in total (mean 6.6 per observation, max 16 on ACT-023).

- 179 recorded ones: 135 assumptions and ambiguities entries (REFERENT 45, IMPLIED 25, SYNONYM 22, MODALITY 10, CONFLICT 8, QUANTIFIER 7, STATUS 5, TIME 4, BOUNDARY 3, SCOPE 3, ACTOR 2, ELSE 1), 39 statuses that are not `inherited`, 5 residual/dropped items. A flag copied to two or three siblings (the same TIME or CONFLICT entry) is counted once per statement, so about 15 of the 135 are repeats.
- 72 split / merge / pattern / WHILE-versus-IF choices that I think another careful person could have made differently (self-estimated per observation; this number is soft, it could as well be 50 or 100).
- Not counted, but real: 184 vocabulary decisions (one id or two for near-identical phrases). See "Vocabulary" below.

REFERENT assumptions are mostly trivial pronoun replacements; they inflate the count. The calls that could change meaning are roughly: the 39 status changes, the 10 MODALITY, 8 CONFLICT, 5 STATUS, 3 SCOPE, 2 ACTOR entries, and about 20 of the splits.

## Where the rules were unclear, contradictory or did not fit

1. **Caveats about tests: SOURCE NOTE statement or `uncertainty_notes`?** `NORMALIZER_GUIDE.md` step 2 sends anything "about tests, docs, naming, coverage" to a `SOURCE NOTE:` statement; `ambiguity.md` §4 sends "No test asserts timing" to `uncertainty_notes`. Almost every `actual` observation has such a sentence ("No test of X was found"). I used `uncertainty_notes` when the sentence qualifies statements of the same observation (ACT-005, 008, 019, 020, 022, 025, 026, 028, 033) and `SOURCE NOTE:` only when the sentence is about the sources as such (ACT-009.n3, ACT-024.n6, ACT-037.n6, all of ACT-038). Another normalizer following step 2 literally would produce about 12 more statements.

2. **Behavior claims in `uncertainty` are downgraded mechanically.** `uncertainty-default` makes them `inferred` and (for an intended observation) `unclear`, even when the text reads as a plain fact of the code: ACT-030.n7–n9 ("The budget transfer is skipped for income categories ... (acknowledged TODO)"), ACT-031.n2–n4 ("the delete handler itself accepts a missing transferId"), ACT-029.n8, ACT-025.n8–n9, ACT-026.n7–n8, ACT-020.n8. The alternative basis `stated` needs words that give a status, and it is a judgment whether "read from the ternary", "acknowledged TODO" or "is tested" are such words. I used `stated` for ACT-003.n3, ACT-005.n4, ACT-008.n6–n7, ACT-015.n1, ACT-020.n7, ACT-023.n5–n7, ACT-024.n5. This choice flips the modal keyword (MUST versus IS OBSERVED TO) in ACT-005.n4, ACT-015.n1 and ACT-023.n5–n7, where a test or doc is mentioned inside an observation whose intent is `unclear`. This is the largest source of likely disagreement between normalizers.

3. **Intent `intended` forces MUST on code-voice behavior that a doc contradicts.** ACT-011 is inferred/intended; the claim describes what the code does (flag set through the latest existing month) and the conflicts field says the docs give 12 months. The rules give MUST to the inherited statements (n2) and MUST to the doc voice (n4): two MUST statements that conflict, where the first is really observed code behavior. Same shape in ACT-015 (n1 versus n6). The rules have no "code voice" basis to write the claim as observed when the observation itself is labeled intended.

4. **No keyword for a necessity or remedy addressed to the user.** ACT-010 "Holds across several months must be reset month by month" (intent observed, so MUST is forbidden; it is not an observation of the system either) and ACT-033 "the documented remedy is for the user to reset the hold" (SHOULD needs the word "should"). Both became `UNPATTERNED:` and made the observation partial.

5. **"Found no X" as a non-guarantee does not fit absence of a thing.** ACT-013: "no other API method setting the flag was found in api.ts". The prescribed form "IN api.ts, it is NOT GUARANTEED THAT another API method sets the flag" states something different (nobody claims such a method should exist). Kept as `uncertainty_notes` of ACT-013.n3. The form did fit ACT-015.n5 ("I found no code that propagates the flag"), but there the required `IN <what was read>` could not be written because the observation does not say what was read (SCOPE flag).

6. **Comparisons between sibling operations have no home.** ACT-019 ("Unlike transferAvailable (ACT-018) and the cover actions (ACT-020, ACT-021)"), ACT-023 (whole-month versus group copy), ACT-028 (set-zero versus copy/average), ACT-024 ("Unlike the other group bulk actions"), ACT-009 ("the internal action accepts negative amounts but the API forbids them"). `controlled-language.md` §6.4 says comparisons go to `residual`; `ambiguity.md` §5.3 says a pointer in `conflicts` becomes a `conflicts-with` relation. I wrote each side as its own statement and used `conflicts-with`, although the two statements are both true (different operations or entry points) and the relation's test "cannot both hold as written" fails. A relation "differs-from / contrast" is missing. No CONFLICT flag was set in these cases. Only ACT-008 and ACT-011 have real comparisons of two readings in `residual`.

7. **One surface, one concept per repo (linter) versus homonyms.** "the current month" is today's month in ACT-016/025 and the month being budgeted in ACT-023.n6; "flag" is the rollover flag in ACT-003 and the auto-hold flag in ACT-007/011/012/013; "hold" is a manual hold in ACT-010 and unspecified in ACT-032; "target"/"source" are a category or To Budget depending on the action. The linter forces one concept id; I gave generic concepts (`actual/flag`, `actual/hold`, `actual/source`, `actual/target`, `actual/current-month`) and said so in the definitions. This merges things the "do not merge" rule wants apart.

8. **"Do not merge" produces many near-duplicates.** Following step 9.7 strictly gives separate ids for `rollover-flag`, `rollover-overspending`, `carryover`, `auto-hold-flag`, `rollover-auto-hold-flag`, `flag` (ACT-007 says they are one stored field, but only for two of the names); `automatic-hold` / `auto-hold`; `manual-hold` / `manually-held-amount` / `amount-already-held` / `hold-amount` / `held-amount`; `selected-hold` / `buffered-selected`; `balance` / `category-balance`; `envelope-budget` / `envelope-mode`; `budgeted` / `budgeted-amount` / `budgeted-value` / `budget-amount` / `budget`. 184 concepts for 38 observations is mostly this. I deviated once: "whole balance" and "full balance" both map to `actual/balance` ("whole" is not in the list of instance qualifiers).

9. **Quoted literals are "not terms", but UI labels are the names of actions.** 'Copy until year end', 'Set to N-month average', 'Hold for next month', 'Disable current auto hold', 'Rollover overspending' are quoted in the observations and are the only name the action or setting has. I kept the actions in double quotes and still listed them as terms (7 concepts); 'Rollover overspending' is written without quotes. Step 9.8 read literally would leave these statements without their main term.

10. **Derived predictions ("would").** ACT-014.n2–n4 and ACT-026.n8 rest on "would"; written `IS OBSERVED TO` + MODALITY flag as §6.6 says. "IS OBSERVED TO" for something the researcher explicitly did not execute ("Derived from cell names only; not executed") reads stronger than the source; the hedge survives only in `epistemic`, the flag and `uncertainty_notes`.

11. **Hedged evidence ("suggests", "presumably").** ACT-036 "batchMessages suggests the writes are sent as one batch" has no keyword (UNPATTERNED). ACT-012 "presumably why ..." is a hedged rationale, kept verbatim in `rationale`.

12. **`IN <scope>` for definitions.** ACT-007: one field means two things depending on the category kind. Written as two definitions "IN expense categories, ... MEANS ..." / "IN income categories, ...". `IN` is defined as an interface or component; here it is a kind of entity.

13. **Invariant versus event for "never".** ACT-018 ("never makes To Budget negative") and ACT-025 ("The window never includes ...") are tied to one operation; I wrote `MUST NOT` under the WHEN clause. `MUST NEVER` would classify them as `invariant` and the pattern definition says an invariant is "not the response to one trigger". Only ACT-008.n6 is an invariant. The mapping table (`ambiguity.md` §3) allows both.

14. **Subject default hides the layer.** ACT-031: the obligation "requires choosing a transfer target" is intended, but the uncertainty says the server does not enforce it. "The System MUST require ..." is too wide; flagged ACTOR, but the controlled sentence itself is misleading when read alone.

15. **Trigger wording inherited from the claim can contradict a sibling.** ACT-020: the shared clause "WHEN an overspent category is covered ..." is copied to n8, which says the target need not be overspent. Copying the clause identically (atomicity §6) and not inventing a new trigger collide here.

16. **Order implied by "then" / "and".** ACT-008 ("clamped ..., then ADDED"), ACT-029 ("deletes ... and rebuilds"): I wrote no `ordering` statement because the order is not independently meaningful; ACT-011 ("first ... then") and ACT-009 ("after checking") did get one. The rule "an explicit order: always split" leaves it open whether "then" between a computation and its use counts.

17. **`WHERE` bindings for sign conventions** (ACT-004.n1): "WHERE last month's overspending = a non-positive number" abuses "=" for a property. No better place exists for a parenthetical sign convention.

18. **`hard_to_model` and `detail`** were not normalized (the rules say so for `detail`; `hard_to_model` is not mentioned at all). Several `detail` fields contain behavior that is not in the claim (ACT-002 "sign: always <= 0", "including hidden ones"; ACT-008 "negative_amount: releases up to the existing hold"; ACT-020 "side_effect: appends a movement note"; ACT-016/018/021/025 examples). All records have `detail_normalized: false`.

## What could not be normalized safely

- ACT-008 residual: "Because To Budget already excludes the existing hold, both readings agree only for the first hold of a month."
- ACT-011 residual: the whole uncertainty sentence comparing "12 months" with the budget horizon.
- ACT-010.n6, ACT-033.n4, ACT-036.n6: `UNPATTERNED:` (see items 4 and 11).
- ACT-036, ACT-037: the core is an open question (9 `UNKNOWN:` statements in the repo in total).
- ACT-038: only source notes; no behavior.
- Dropped: the heading "OPEN:" in ACT-036, 037, 038.

## Method and effort

Each statement was written by hand from the observation text, observation by observation, in a script file in the scratch folder. The script only does bookkeeping: `pattern` and `modality` are computed with the linter's own `classify` / `modality_of`; inherited status is copied from the observation; `terms` are filled by looking up my hand-written vocabulary surfaces in the statement text (longest surface first, quoted literals skipped, generic words such as "hold", "flag", "budget", "source", "target" only where I listed them by hand); `confidence` defaults to `medium` when a statement has an ambiguity and `high` otherwise (one `low`, ACT-008.n8, a doc reading the observation qualifies with "reads as").

Because the terms were matched from a vocabulary, a statement may lack a term for a noun phrase I did not put in the vocabulary (for example "month", "amount", "group", "writes" in ACT-036.n5); I did not add concepts for generic words.

Effort: about 2 to 3 minutes per statement including spans, flags and vocabulary; the vocabulary (184 definitions) took about a quarter of the total. The first linter run had 0 errors; one term-matching bug and two wording fixes followed from reading the term listing.
