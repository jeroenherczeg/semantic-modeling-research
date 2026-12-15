# NOTES: held-out normalization, sentry (outside normalizer, no-glossary variant)

Input: the 15 observations with repo = sentry in `observations/_heldout/sample.jsonl`.
Rules applied unchanged: FORMAT.md, controlled-language.md, atomicity.md, ambiguity.md, NORMALIZER_GUIDE.md.
Not read: terminology.md, glossary/, normalized/discovery/, evaluations, private.

Result: 121 statements, 15 records, 13 full / 2 partial / 0 none. Linter: 0 errors, 0 warnings.
Failures are in `failures.jsonl` (recorded before the workaround was chosen).
Produced the same way as the fastapi set (hand-written statements, build script for bookkeeping; see that NOTES.md).

## Judgment calls that recur

1. **Long effect lists.** SEN-014, SEN-026 and SEN-030 list 5 to 7 effects of one trigger. Each effect is its own
   statement (atomicity section 2), repeating a 15 to 25 word prefix and, in SEN-014 / SEN-015, an UNLESS clause.
   Where the list has no verbs (SEN-026, SEN-030) the statements use "produce" (source word) or "the outcome MUST
   include ..." rather than an invented verb per item.
2. **State changes as plain statements.** "becomes UNRESOLVED/ESCALATING", "reopened as UNRESOLVED/REGRESSED",
   "ends in IGNORED/FOREVER" were NOT written with the transition pattern: the from-state is given only loosely
   ("archived issue") or the source verb would be lost. Another normalizer could have used `move ... FROM ... TO`.
3. **Tables.** Used twice: SEN-005 (substatus by previous status, nested age condition verbatim in a cell) and
   SEN-023 (base case and two short-circuits; "base case" written as OTHERWISE, an assumption).
4. **Behavior claims inside `uncertainty`.** Many (SEN-002, 012, 014, 015, 022, 023, 026, 030, 031, 032). Each became a
   statement with `uncertainty-default` (inferred / unclear, or observed when the observation is observed) or
   `stated` when the text says "inference", "code reading", "from code".
5. **Voices.** SEN-015 UI text (MUST, low confidence), SEN-022 three code-voice statements for an inconsistency
   inside the code, SEN-030 code comment (non-guarantee), SEN-002 TODO (UNPATTERNED).
6. **Limitation.** Only SEN-012.n1 ("approximate by design") uses IS OBSERVED TO + LIMITATION.
7. **Cross-observation references.** SEN-001, 004, 007, 016, 027, 028, 034 are outside the sample: `see_also` only.
   SEN-010 is in the sample but is mentioned as "see", so no relation. No relation was written between SEN-030
   and SEN-031 although SEN-031 details SEN-030's exception: neither observation names the other.

## Terms

About 150 concepts. State values follow `<field>=<value>`: `status=ignored`, `substatus=until_escalating`, ...
Kept apart: snooze / snooze row; resolution record / release resolution record / in_release-resolved resolution;
'resolves' link / 'resolves' commit links; resolveAge / resolve age; auto-resolve / auto-resolve by age; issue / Group;
statusDetails / status details; archived (state) / IGNORED; UNTIL_ESCALATING / substatus=archived_until_escalating.
Forced together by the one-concept-per-surface rule: "count" (three different quantities, see failures).
Request value `status=unresolved` and stored `UNRESOLVED` share an id through id rule 4 (see failures).
Combined states such as IGNORED/FOREVER are tagged as two terms (status value and substatus value).

## Doubts about my own output

- SEN-014.n8/n9: no UNLESS although "the step is skipped entirely" may cover them (flagged SCOPE).
- SEN-015.n12 ("Events MUST exceed a 'weekly forecast'.") is a fragment; it is there because the rules demand a
  statement per conflicting source voice.
- SEN-023.n5: a very long table; cells are verbatim except pronoun replacement and "converted immediately to".
- SEN-026.n1 read alone omits the guard (n2); the claim is built the same way, flagged IMPLIED.
- SEN-030: seven "the outcome MUST include ..." statements are faithful but weak as testable rules.
- SEN-031.n1: the 59/60-minute example carries the only precise content of "fresh interval"; it is in `examples`.
- SEN-032.n1 (general clean-up sentence) is vague; n3/n4 extend the deletes to unchanged issues, which n1's
  trigger ("status is changed") does not cover.
- SEN-012.n1 LIMITATION for "by design" is a stretch of the LIMITATION notion.
- `detail` was never normalized; SEN-015 detail has "count > forecast (strict)" and "[10]*14", SEN-026 the exact
  guard and `max(event.datetime, group.last_seen)`, SEN-032 the intended invariant.
