# Held-out normalization: calcom (no-glossary variant, frozen rules)

Input: the 15 observations with `repo = calcom` in `observations/_heldout/sample.jsonl`.
Output: 76 statements, 104 concepts, 21 failure records. Linter: 0 errors, 0 warnings.
Normalizable: full 13, partial 2 (CAL-009, CAL-033), none 0.

The statements were written by reading each observation; a small generator script only numbered sids, checked that
every span is verbatim, computed `pattern` / `modality` with the linter's own `classify` / `modality_of`, and tagged
term surfaces from a hand-written surface list (longest match first).

## Judgment calls that another normalizer could make differently

- **SOURCE NOTE and `normalizable`.** `controlled-language.md` section 6 says both escapes make an observation at most
  `partial`; `NORMALIZER_GUIDE.md` step 10 and the linter make only `UNPATTERNED:` / residual / a core open question do so.
  I followed the guide and the linter. Affected: CAL-034, CAL-040 (full here; partial under section 6).
- **Open question that is not the core** (CAL-015, CAL-029): kept `full` (guide step 10). CAL-033 is partial because of
  its UNPATTERNED statement, not because of its open question.
- **Headings** ("Slot start alignment:", "Reservation lifetime:", ...) are dropped, except in CAL-029 where the heading
  carries the mode (`period type ROLLING`), which became the WHILE clause.
- **WHILE versus IF.** Settings and named values are WHILE (showOptimizedSlots, scheduling type, period type,
  periodCountCalendarDays, useBookerTimezone). CAL-015's "while the count ... is below seatsPerTimeSlot" is IF, against
  the source's own word, because the rules send counts to IF.
- **Status from the uncertainty text.** "code-only", "(code)", "my reading of the code", "(inference)", "unit-tested"
  were taken as `stated` status for the clause they name (10 statements). `uncertainty-default` lowers 7 statements to
  inferred even where the sentence reads like a plain fact (CAL-015.n6, CAL-028.n4).
- **Code-comment voice.** `ambiguity.md` section 4 lists doc / test / spec voices only. A comment that describes
  (CAL-015.n8) was written as observed; a comment that states a need (CAL-033.n5) as MUST; a comment that justifies with a
  prediction about the frontend (CAL-033.n4) as UNPATTERNED.
- **CAL-018.n4** (doc: "typically expire after 10 minutes") is a MUST with an ambiguous segment, confidence low.
- **CAL-021** is cut into five ROUND_ROBIN statements; the last sentence was not given the ROUND_ROBIN prefix (SCOPE flag).
- **CAL-040**: code as read (dormant) and test file are two voices; n1-n4 describe code that does not run.
- **Cross-references.** CAL-009 names CAL-016, which is not in the held-out sample: the linter rejects a relation to an
  id that is not in the source file, and no relation type means "contrast". Sentence kept in `residual`, id in `see_also`.
- **Examples** with a derivation word (CAL-003 "therefore starts at 07:22") are kept as `examples`, not as consequence statements.
- **Concept ids.** Identifiers with `_` cannot be slugs (linter regex); `_` became `-`. `ROLLING` (CAL-029) and
  `ROLLING_WINDOW` (CAL-033) are two concepts ("possibly the same"), as are range / availability range / free range,
  booking / existing Cal booking / original booking / booking being rescheduled, slot / time slot / candidate slot.
  This is rule 9.7 (do not merge) applied literally; it inflates the concept count.

## Where the frozen rules did not fit (details in `failures.jsonl`)

lossy 4, awkward 15, cosmetic 2.

1. Behavior shown only by paired example series (CAL-009 re-anchoring): the checkable content sits in `examples`.
2. Hedged doc voice "typically" (CAL-018): no keyword between MUST and nothing.
3. A justification in a comment that is a prediction about another actor (CAL-033): escape.
4. Implemented but unreachable behavior (CAL-040): no modality for "the code contains this but it cannot run";
   also "cannot execute" (impossibility) and "in this snapshot / this edition" (version-relative truth).
5. Nested quantifiers / set expressions (CAL-021), fallback chains (CAL-003, CAL-034), viewer-relative bounds (CAL-029),
   requester-relative truth (CAL-015), over-approximation plus compensating filter (CAL-028), admitted gap (CAL-033),
   "must" as a condition on a result (CAL-021), negative search result on an unnamed path (CAL-036): expressible, with
   composed clauses, long repeated prefixes or ambiguity flags.
6. `detail` was not normalized (`detail_normalized: false`); several `hard_to_model` notes name properties (hidden
   invariants, compositions) that are not in the claim and were therefore not written.
