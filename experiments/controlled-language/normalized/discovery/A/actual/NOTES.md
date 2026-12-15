# Normalizer notes: team A, repo `actual`, discovery set, NO-GLOSSARY variant

## Counts

| | |
|---|---|
| observations | 38 (ACT-001 .. ACT-038) |
| statements | 200 (mean 5.3 per observation, min 2, max 9) |
| concepts in `local_vocabulary.jsonl` | 175 (44 reused from the pilot, 131 new), 609 term occurrences |
| normalizable | full 30, partial 7 (ACT-009, 010, 011, 024, 033, 036, 037), none 1 (ACT-038) |
| patterns | event 82, ubiquitous 44, formula 19, state 18, open-question 9, conditional 6, source-note 6, definition 5, ordering 4, invariant 3, non-guarantee 2, unpatterned 2; table 0, transition 0, authorization 0 |
| modalities | OBSERVED 81, MUST 66, OBSERVED NOT 13, MUST NOT 12, UNKNOWN 9, NONE 8, DEFINITION 5, CAN 3, NOT GUARANTEED 2, SHOULD NOT 1; MAY 0, SHOULD 0 |
| status_basis | inherited 156, uncertainty-default 17, stated 14, voice 8, unknown-obs-fact 5 |
| relations | depends-on 33, consequence-of 30, refines 25, conflicts-with 18, alternative-of 9, exception-of 4, part-of 2 |
| residual / dropped | 1 residual (ACT-011, from the pilot), 2 dropped method notes (ACT-036, ACT-037) |
| linter | 0 errors, 2 warnings ("no terms" on ACT-029.n3 and ACT-033.n8; both statements have no domain noun phrase that is not a pronoun-like reference) |
| verbatim coverage | mean 99 %, min 96 % |
| judgment calls (self-reported, sum of `decisions`) | 272 (mean 7.2 per observation, max 16); 151 recorded assumption/ambiguity entries, 44 non-inherited statuses, 3 residual/dropped, the rest split / merge / WHILE-versus-IF choices |

Flags used: REFERENT 30, IMPLIED 26, SYNONYM 24, CONFLICT 16, MODALITY 14, QUANTIFIER 11, BOUNDARY 8, STATUS 7, SCOPE 6, TIME 4, ELSE 4, ACTOR 1.

## Pilot observations (ACT-001, 004, 008, 011, 016, 020, 036, 038)

Statements, relations, flags and records were copied unchanged from the designer's pilot; none broke the final rules (linter clean).
Only the `terms` were re-tagged from the merged vocabulary, with the pilot concept ids. Three differences from the pilot terms:

- ACT-038.n1..n3: the pilot tagged the surface `source` (concept `actual/source`) because the word occurs in the prefix `SOURCE NOTE:`. That is a tagging error; removed.
- ACT-016.n4 "a non-deleted category" is now `actual/non-deleted-category` (new concept needed by ACT-028) instead of `actual/category`.
- ACT-036.n3 "per-category writes" is now `actual/per-category-write` (new concept needed by ACT-037) instead of `actual/category`.

## Where the rules were unclear, contradictory or did not fit

1. **"Conflicts" that are not conflicts between sources (ACT-009, ACT-013, ACT-019, ACT-023, ACT-028, ACT-014).**
   `ambiguity.md` section 5 only knows "another source says a different behavior", "loose wording" and "points to another observation".
   In `actual` most `conflicts` entries are a fourth kind: *two sibling operations or two interfaces behave inconsistently*
   (API forbids negative amounts, internal action accepts them; `transferAvailable` clamps, `transferCategory` does not; whole-month copy leaves unchanged, group copy overwrites with 0;
   setZero touches hidden categories, the other bulk actions skip them). Both behaviors hold at once, so `conflicts-with` ("cannot both hold as written") is false for them,
   and a `CONFLICT` ambiguity ("which source is authoritative") asks the wrong question. I used `conflicts-with` anyway (18 uses, about 10 of this kind) and said so in each note. A relation such as `inconsistent-with` / `contrasts-with` is missing.
   The same holds for "Unlike X (ACT-018) and the cover actions (ACT-020, ACT-021)" in a claim: section 6.4 of `controlled-language.md` sends comparisons to `residual`; I carried it as relations to the observation ids instead, to avoid losing it from the statements.

2. **Obligation or advice for another actor when intent is not `intended` (ACT-010 "Holds across several months must be reset month by month", ACT-033 "the documented remedy is for the user to reset the hold").**
   `MUST`/`SHOULD` require `intent = intended` and `SHOULD` requires the source to say "should"; `IS OBSERVED TO` describes the system, not the user. No keyword is left. Both became `UNPATTERNED:` and made the observation partial. Section 6.1 covers only *predictions* about another actor.

3. **`normalizable` is defined twice, differently.** `controlled-language.md` section 6: both escapes (`UNPATTERNED:`, `SOURCE NOTE:`) make the observation "at most partial". `NORMALIZER_GUIDE.md` step 10: partial = residual, `UNPATTERNED:`, or core is an open question (source notes and non-core open questions not mentioned).
   I followed section 6 for source notes (ACT-009 and ACT-024 are partial only because one sentence is about the docs; all their behavior is patterned) and step 10 for open questions (ACT-019, ACT-022, ACT-029 each contain one non-core `UNKNOWN:` taken from `uncertainty` and are counted full). Another normalizer can defensibly report 32 full or 27 full.

4. **Status of clauses inside one observation, especially behavior in `uncertainty` (ACT-003, 015, 019, 023, 030, 031, 033).**
   - The `stated` basis lets a normalizer *upgrade*: ACT-015 "The test asserts the flag reaches the last existing month" and ACT-023 "The group behaviour is tested" turned statements of inferred/unclear observations into explicit/intended `MUST`. The rule allows it, but how much of the sentence the test covers is not stated; I added `STATUS` ambiguities. This is the largest source of disagreement I expect with team B.
   - `uncertainty-default` forces `inferred`/`unclear` on facts the researcher clearly read from code (ACT-030 "skipped ... (acknowledged TODO)", ACT-031 "the delete handler itself accepts a missing transferId", ACT-033 "the hold cell having no dependencies"). ACT-019's "read directly from the function body" could be made `explicit` via `stated`; the similar ACT-031 sentence has no such words and stays `inferred`. The outcome depends on incidental wording.
   - ACT-030's "(acknowledged TODO)" could also be a `LIMITATION` with intent intended; the rules do not say whether a TODO counts as "acknowledged limitation".
   - A rationale that the researcher hedges ("presumably ...; this rationale is my interpretation", ACT-012) goes verbatim to `rationale`, which has no status of its own.

5. **One surface = one concept per repo (linter) contradicts "do not merge" (guide step 9.7).**
   Homonyms had to share a concept id or be left untagged: `source` / `target` (cover action in ACT-020, transfer in ACT-019, delete-with-transfer in ACT-030), `the flag` / `flag` (ACT-007, 011, 013, 015), `covered` (ACT-020 overspent category; ACT-021 over-budgeted month: left untagged there), `guard` (ACT-026 integer guard; ACT-029 guard on budget type: left untagged), `current month` (today's month in ACT-016/025; the month being edited in ACT-023: left untagged), `budgeted` as a verb.
   The opposite problem is larger: the observations use many names for what is probably one thing, and "do not merge" gives each its own id:
   rollover flag / 'Rollover overspending' / `carryover` field / the flag / auto-hold flag / rollover/auto-hold flag (6 concepts);
   manual hold / manually held amount / `buffered` manual hold cell / hold amount / amount already held / held amount / the hold (7);
   selected hold / `buffered-selected` hold that actually reduces To Budget; automatic hold / auto hold; `last-month-overspent` / last month's overspending; envelope budget / envelope mode; tracking budget / tracking mode; budgeted / budget / budgeted amount / budget amount / budgeted value; holding for next month / 'Hold for next month' / holdForNextMonth / holdBudgetForNextMonth.
   175 concepts for 38 observations is therefore inflated; each definition says "possibly the same as ...". Without a glossary these cannot be joined, so cross-observation contradictions (e.g. ACT-006 vs ACT-014) are not mechanically findable.

6. **UI labels and action names: literal or term?** `'Rollover overspending'`, `'Hold for next month'`, `'Copy until year end'`, `'Set to N-month average'` are quoted in the observations. Principle 5 says literals go in double quotes; guide step 9.8 says quoted literals are not terms. Then the central setting of the repo would have no concept. I kept the observation's single quotes for labels and tagged them; error messages and the note template are in double quotes and untagged.

7. **`IS OBSERVED TO` for things nobody observed (ACT-014, ACT-026.n9).** Section 6.6 prescribes `IS OBSERVED TO` + `epistemic = inferred` + `MODALITY` flag for "would". ACT-014 says "not executed": the keyword then asserts an observation that did not happen. A keyword for derived predictions (e.g. `IS EXPECTED TO`) is missing; the flag is easy to overlook.

8. **"found no X" as non-guarantee when X is not a guard (ACT-013 "no other API method setting the flag was found", ACT-015 "found no code that propagates the flag").** `ambiguity.md` section 3 maps "I found no X" to `non-guarantee`. "it is NOT GUARANTEED THAT an API method other than setBudgetCarryover sets the flag" is a strange sentence: the source reports a missing capability, not a missing guarantee. Also the required `IN <what was read>` scope is unknown in ACT-015 (flagged `SCOPE`).

9. **Identity statements (ACT-007 "The flag is the same per-month, per-category `carryover` field that means X on expense categories; on income categories it means Y").** Not behavior; written as three `definition` statements with `IN <scope>`, although `IN` is defined for interfaces. One field with two meanings by category kind is exactly the "overloaded term" of section 6.8, which the syntax cannot mark in later statements.

10. **`never` under a trigger (ACT-018).** `ambiguity.md` section 3 allows `MUST NOT` / `MUST NEVER`; `MUST NEVER` makes the linter classify the statement as `invariant`, which section 4.2 defines as "not the response to one trigger". Used `MUST NOT`. The two keywords are not interchangeable although the modality table lists them together.

11. **`ACTOR` flag (ACT-031).** The rule says: no flag when no actor is named. The claim names none, but the `uncertainty` field says the UI flow enforces the rule and the server does not. The default subject `the System` then hides the one fact that matters. Flagged `ACTOR` against the letter of the rule.

12. **Identical leading clauses for siblings (ACT-021).** `atomicity.md` section 6 wants identical words. "Covering an over-budgeted month (negative To Budget)" cannot be the trigger of the no-op statement "if To Budget is not negative"; n5/n6 have a shorter trigger. (The pilot kept the contradictory trigger in ACT-020.)

13. **`BY DEFAULT` (ACT-002, ACT-034).** "By default (rollover flag off)" is at once a default value and the condition of the rule; "by default nothing carries over ... With 'Rollover overspending' on ..." is a rule with an exception. I wrote a default formula + `WHILE` in ACT-002 and `BY DEFAULT ... UNLESS` + `exception-of` in ACT-034. The rules give `BY DEFAULT` only as "default value of a setting".

14. **Vague comparators (ACT-021 "enough balance" / "too little", ACT-025 "up to N complete months", "cut off at").** Kept as words with `BOUNDARY`; only ACT-025.n1 uses `[[ ]]`. When to bracket and when to flag only is not sharp (ACT-018 "between 0 and the current To Budget" is flagged without brackets because a clamp is inclusive by nature).

15. **`detail` not normalized (by rule).** Lost for `actual`: the exact formulas (ACT-001, 004, 005, 006, 008, 020), sign conventions, ACT-003's invariant ("counted in exactly one of {leftover[m], last-month-overspent[m]}"), ACT-007's "read from month m-1 / month m", worked examples (ACT-016, 018, 021, 025), ACT-025's divisor, ACT-002's "including hidden ones". Several of these are sharper than the claim text and would resolve flags I had to raise (ACT-001 `BOUNDARY`, ACT-006 "not non-zero", ACT-021 `ELSE`).

## Not normalized safely

- ACT-010.n6 and ACT-033.n4: `UNPATTERNED:` (see 2).
- ACT-011: residual comparison of "12 months" with the budget horizon (pilot).
- ACT-036, ACT-037: core is an open question; ACT-038: only source notes.
- ACT-019: the comparison "Unlike transferAvailable ... and the cover actions" exists only as relation notes.
- ACT-005, ACT-038: test fixtures kept verbatim as `examples`, not as rules.
- Method notes dropped: ACT-036 (sync layer not read), ACT-037 (undo.ts not read).

## Judgment calls

272 self-reported (mean 7.2 per observation). The ones most likely to differ between normalizers:
status upgrades through `stated` (ACT-015.n1, ACT-023.n5/n6); status of ACT-003.n3 (downgraded to inferred/observed); split versus keep (ACT-032 blank sheet kept as one, ACT-026 guard split in two, ACT-014 "from X, not from Y" kept as one, ACT-029 "are ignored" kept as its own statement);
WHILE versus WHEN for "enabled" settings (ACT-003, ACT-034, ACT-014); the default statement ACT-002.n1; the `UNLESS` on ACT-026.n6; open question versus `CAN` for "the UI may constrain the amount" (ACT-019.n6); `conflicts-with` for sibling inconsistencies.

## Method and effort

Each statement was written by hand from the observation (scratch: `/tmp/claude-1000/s/129898598010/scratchpad/norm_A_actual/part1.py`, `part2.py`); spans are exact substrings taken from the observation by start/end markers; `pattern` and `modality` are computed from the text with the linter's own functions; `terms` are tagged from the hand-written vocabulary (`vocab.py`) by longest match, then reviewed line by line (6 false matches removed by statement-level exclusions).
Rough effort: one pass of about 30 newly normalized observations plus 8 pilot observations checked; roughly 200 statements and 175 vocabulary lines; one lint cycle to zero errors (the first run had no errors; one review round for term tagging).
