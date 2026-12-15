# Normalizer C, immich (discovery, no-glossary variant)

Input: the 38 observations with `repo = immich` in `observations/_combined/discovery.jsonl`.
Rules used: `FORMAT.md`, `rules/controlled-language.md`, `rules/atomicity.md`, `rules/ambiguity.md`, `rules/NORMALIZER_GUIDE.md`.
Not read: `rules/terminology.md`, `glossary/`, any other team's or repo's output.

## Counts

| | |
|---|---|
| observations | 38 |
| statements | 186 (mean 4.9 per observation, min 1, max 10) |
| concepts in `local_vocabulary.jsonl` | 170 (570 term occurrences) |
| normalizable | full 33, partial 5 (IMM-006, IMM-034, IMM-035, IMM-036, IMM-037), none 0 |
| patterns | ubiquitous 68, event 57, conditional 13, state 10, transition 7, open-question 7, ordering 6, formula 4, authorization 4, source-note 3, non-guarantee 2, invariant 2, table 1, definition 1, unpatterned 1 |
| modalities | OBSERVED 84, MUST 56, OBSERVED NOT 17, MUST NOT 10, UNKNOWN 7, CAN 4, NONE 4, NOT GUARANTEED 2, MAY 1, DEFINITION 1 |
| status_basis | inherited 149, stated 12, voice 10, unknown-obs-fact 9, uncertainty-default 6 |
| relations | refines 42, consequence-of 20, depends-on 16, part-of 15, conflicts-with 9, alternative-of 6, exception-of 1 |
| statements with assumptions / ambiguities / `[[ ]]` | 47 / 71 / 4 |
| confidence | high 115, medium 68, low 3 |
| residual items | 0 |
| dropped items | 3 (the heading `OPEN QUESTION:` in IMM-035, IMM-036, IMM-037) |
| linter | 0 errors, 1 warning (`IMM-009.n3: no terms`; the statement holds only the literal `{ count: 0 }` and a generic condition, left as is) |
| verbatim coverage | mean 98 %, min 96 % |

## Judgment calls (honest count)

241 in total (mean 6.3 per observation, max 16 in IMM-020):

- 167 recorded: every entry in `assumptions` (47) and `ambiguities` (80), every status that is not `inherited` (37), every dropped item (3).
  By code: REFERENT 29, IMPLIED 26, MODALITY 18, SYNONYM 17, STATUS 12, CONFLICT 10, QUANTIFIER 6, TIME 3, BOUNDARY 2, LIMITATION 2, ELSE 1, SCOPE 1.
- 74 split / merge / pattern / WHILE-versus-IF choices that another careful person could have made differently (my own count per observation, in `decisions_breakdown.split_merge_or_pattern`). This number is soft; I counted only the choices I noticed hesitating on.

Not counted, but real: about 170 vocabulary decisions (one id or two for near-synonyms, see below).

## What I could not normalize safely

- IMM-006 "There is no separate 'trash' or 'restore' permission": no modal keyword fits (see rule problem 1). `UNPATTERNED:`.
- IMM-018.n5 (doc phrase 'until the deletion date'): the observation quotes three words of the doc and one possible reading. The statement is a reconstruction; confidence low.
- IMM-028.n4 (ambiguous partner-sharing doc sentence): written with the disputed words in `[[ ]]`. The `conflicts-with` relation to n1 holds only under one of the two readings; the relation set has no conditional form.
- IMM-020.n8 ("on the server this holds only via cooperating clients (force flag) or, with a delay, via the nightly sweep"): a qualification of a doc sentence, half comparison, half behavior. Written as a statement, confidence low. Could equally be `residual` under escape 4.
- IMM-023.n6/n7 (FAQ: the file "cannot be deleted and 'will re-appear in the main timeline'"): inability plus prediction. Written as observed limitation; no keyword says "is unable to".
- IMM-037.n2 ("I found no transition out of status 'deleted' other than row removal"): the prescribed non-guarantee form gives "it is NOT GUARANTEED THAT a transition ... exists", which is weaker and stranger than the finding.
- Hedged guesses in `uncertainty` were kept in `uncertainty_notes`, not made statements: IMM-023 "presumably a later library scan re-imports the surviving file as a new asset"; IMM-030 "clients may use the isTrashed hint - not examined".
- Behavior that exists only in `detail` was not normalized, as the guide says (`detail_normalized: false` everywhere). Where it matters it is named in the record's `notes`: IMM-001 (event AssetTrashAll, resource-change notification), IMM-002 (FileDelete job, queue name), IMM-003 (authorization checked for the full id set before any update: an ordering rule), IMM-004 (admin non-owner: deny), IMM-007 (sixth transition), IMM-008 (three predicates), IMM-009 (idempotent: true), IMM-025 (exact condition), IMM-032 (five-row truth table). For IMM-008 and IMM-032 the `detail` is a better statement of the behavior than the claim.

## Places where the rules were unclear, contradictory or did not fit

1. **Intended absence has no keyword** (IMM-006.n1; also felt in IMM-032.n1, IMM-019.n1). "There is no separate restore permission" is explicit / intended. `MUST NOT` is forbidden for a rule by omission (`controlled-language.md` §6.9), `IS OBSERVED NOT TO` with intent = intended requires a `LIMITATION:` assumption (it is no limitation), and the non-guarantee weakens "there is no" to "not guaranteed". More generally, any structural or design fact in an intended observation must be written with MUST ("External-library scan and the trash MUST share the deletedAt column"), which states an obligation that no source expresses.
2. **Does a `SOURCE NOTE:` make an observation partial?** `controlled-language.md` §6 says both escapes "make the observation at most partial". `NORMALIZER_GUIDE.md` step 10 lists only residual, `UNPATTERNED:` and an open-question core as reasons for partial, and the linter checks only `unpatterned`. I followed §6 (IMM-034, IMM-036 are partial). The contradiction also creates a pull to avoid source notes: in IMM-016 (test title 'Immediately') and IMM-027 (test title '3 trashed assets') I used `uncertainty_notes` / `source_conflict`, both allowed, but another normalizer could write source notes there and get different full / partial counts.
3. **Where text about a test title or naming goes** (IMM-006, IMM-014, IMM-016, IMM-027). Guide step 2: "about tests, docs, naming, coverage → SOURCE NOTE: statement". `ambiguity.md` §5.2: loose wording that the observation resolves → `source_conflict`, "no extra statement". §5.1: a different behavior attributed to another source → voice statement. One test-title sentence can fall under all three; I chose per case (IMM-014 voice statement, IMM-006 and IMM-027 `source_conflict`, IMM-016 `uncertainty_notes`).
4. **Intent of a clause that the text marks only as "inferred"** (IMM-011.n5/n6, IMM-016.n3, IMM-021.n4/n5, IMM-024.n3, IMM-029.n5). `status_basis = stated` allows "whatever the text says", but the text says something only about `epistemic`. Inheriting `intended` would force MUST on an inferred consequence ("Disabling trash MUST also purge ..."), which is an upgrade in substance. I set intent to `unclear` (borrowing the `uncertainty-default` rule) and added a STATUS ambiguity each time. The rules should say this explicitly. Related: `voice` gives a status only for doc / test / spec voices; for a code voice (IMM-019.n5) I used explicit / observed; for a skipped test that the observation calls "not authoritative" (IMM-034.n4) explicit / intended overstates it.
5. **"cannot", "would", "will" and inability** (IMM-011.n1, IMM-013.n6, IMM-020.n7, IMM-023.n6/n7, IMM-027.n6, IMM-031.n4, IMM-036.n3-n5). The mapping table sends "cannot" to MUST NOT / IS OBSERVED NOT TO and "would" to IS OBSERVED TO. For counterfactuals ("with status Trashed the code would ...", "the sweep would then expire everything") the text then reads as an observed run, and only the MODALITY flag and `epistemic = inferred` say otherwise. A reader of `text` alone is misled. A keyword for derived / predicted behavior is missing, as §6.6 itself admits.
6. **`conflicts-with` is used for three different things.** Real contradiction between sources (IMM-014, IMM-019, IMM-020), an inconsistency between two endpoints that can both hold (IMM-010 → IMM-009, prescribed by `ambiguity.md` §5.3), and a contradiction that exists only under one reading (IMM-028.n4). §5.3 also covers only pointers in the `conflicts` field; IMM-037 has the same kind of pointer ("see IMM-031(b) for an accidental path back") in `uncertainty`, where the rule is silent; I added the relation by judgment.
7. **A labelling copula** ("DELETE /assets with ... force absent or false is a soft delete", IMM-001; "Deleting assets is all-or-nothing", IMM-003; "File removal is best-effort", IMM-023). The rules do not say whether "X is a <name>" is a definition, a heading to drop, or a general property. I wrote a definition for IMM-001 (later observations use the noun) and general-property statements for the other two.
8. **Leading clause for an unlabelled trigger** (IMM-007). The observation labels transitions with nouns in parentheses ("(soft delete)", "(restore)"). The transition pattern needs a WHEN clause to say when; the event wording ("WHEN soft delete happens") is mine. The pilot example in the rules ("WHEN an asset is restored") makes the same addition without an assumption.
9. **ALWAYS / NEVER and AFTER change the pattern mechanically.** IMM-022 "are always queued" is a response to a trigger, so I kept "always" lowercase to avoid the invariant pattern; IMM-017.n8 has a WHILE clause but classifies as invariant because of NEVER; IMM-015.n1 "after a retention period" had to stay lowercase to avoid `ordering`; IMM-002.n7 could not keep "then". The pattern field therefore depends on capitalization choices, not on the kind of rule.
10. **ONLY IF and the MODALITY flag** (IMM-012.n3/n4). "only when count > 0 does it notify" almost certainly means "if and only if". The table says flag MODALITY "if the observation may also mean 'if'", which is nearly always the case; I flagged here but not for IMM-017.n4, IMM-022.n2, IMM-024.n1, IMM-025.n1 where the source says "only if / only when / but only for" in a defining way. Inconsistent, and I do not see a rule that would make it consistent.
11. **STATUS for an inseparable condition** (IMM-024.n1, IMM-033.n2). The uncertainty text weakens only the condition part (ONLY IF / EVEN IF). The rule (keep one statement, add STATUS) was followed, but the statement then carries explicit / intended for a part that is code-only.
12. **Vocabulary, rule 7 "do not merge"** produces many near-duplicate concepts in this repo: `retention-sweep` / `sweep` / `nightly-sweep` / `deletion-check` / `assetdeletecheck`; `actual-removal` / `physical-removal` / `real-deletion`; `owner` / `asset-owner` / `caller` / `user` / `acting-user`; `asset-row` / `row` / `db-row`; `offline-asset` / `offline-external-library-asset`. 36 of the 170 definitions say "possibly the same as ...". The rule was followed; the cost is that cross-observation comparison by concept id will miss most links.
13. **Overloaded "trashed"** (IMM-008). Rule 4 would give every "trashed asset" the id `status=trashed`, but IMM-008 says that "trashed" as shown (isTrashed, deletedAt set) differs from status 'trashed'. I used `immich/status=trashed` only where the text names the status value (quoted, or in a transition) and a separate `immich/trashed-asset` for unqualified "trashed asset(s)". This deviates from the letter of rule 4 and follows escape 8.
14. **Verbs are not terms, but the domain words here are verbs** ("trash", "restore", "empty", "force-delete"). I gave `trash` one concept that covers the noun and the verb, and listed `restore` only where it is the subject. "One surface, one concept" makes anything finer impossible.
15. **Scope of UNLESS** (IMM-032.n5). `atomicity.md` §5 says to append UNLESS to every sibling the exception covers; when the source's "unless" has an ambiguous scope over two field changes, the only way not to decide was to keep both changes in one statement and flag QUANTIFIER.
16. **Negative finding about removal** (IMM-029.n4, "is not shown to be removed by trashing"). The prescribed non-guarantee ("it is NOT GUARANTEED THAT trashing removes the album membership row") points the wrong way: the observation's interest is that the row probably stays.
17. **Small ones.** FORMAT.md §3 says the vocabulary line is `{concept, repo, definition, surfaces}`, the guide adds `kind`; I wrote `kind`. Guide step 9.8 says endpoint paths and generic words are not terms, so statements that are only an endpoint, a literal and a status code have few or no terms (IMM-009.n3). `rationale` hides a behavior claim in IMM-024.n3 ("since usage changes only in this job").

## Method and effort

Each statement was written by hand, observation by observation, in a scratch script
(`/tmp/claude-1000/s/129898598010/scratchpad/norm_C_immich/stmts1.py`, `stmts2.py`), with a hand-written vocabulary (`vocab.py`).
Mechanical parts done by the script: `pattern` and `modality` are computed with the linter's own `classify` / `modality_of` (the rules define them as functions of the text); `terms` are attached by longest-match lookup of the hand-written surfaces in the statement text (short, overloaded words such as `status`, `trashed`, `deleted`, `id`, `force`, `count` only where I listed them per statement), then reviewed by reading the full list; default confidence is `medium` when a statement has an ambiguity and `high` otherwise, overridden by hand in 4 cases; `decisions` = recorded entries + my per-observation split count.

Effort: one pass over the rules (about 115 kB), one pass writing 186 statements, one review pass over terms; the linter was clean on the first run apart from the one warning. Roughly 2 to 3 hours of equivalent careful human work; the rules reading and the vocabulary were about half of it.
