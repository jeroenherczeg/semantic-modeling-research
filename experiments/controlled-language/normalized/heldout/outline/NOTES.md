# Held-out normalization: outline (no-glossary variant, frozen rules)

Input: the 15 observations with `repo = outline` in `observations/_heldout/sample.jsonl`.
Output: 109 statements, 104 concepts, 26 failure records. Linter: 0 errors, 1 warning
(`OUT-001.n6: no terms`: the statement is `[[The three]] MUST be orthogonal.`, whose only noun phrase is the ambiguous segment).
Normalizable: full 13, partial 2 (OUT-001, OUT-036), none 0.

The statements were written by reading each observation; a small generator script only numbered sids, checked that
every span is verbatim, computed `pattern` / `modality` with the linter's own `classify` / `modality_of`, and tagged
term surfaces from a hand-written surface list (longest match first, quoted literals excluded).

## Judgment calls that another normalizer could make differently

- **OUT-001.n1** "A document has no stored lifecycle status" is UNPATTERNED: the rules forbid MUST NOT for a rule by
  omission and the linter forbids IS OBSERVED NOT TO with intent = intended without a LIMITATION. This alone makes
  OUT-001 partial. A normalizer who writes MUST NOT gets `full`.
- **SOURCE NOTE and `normalizable`** (OUT-020): section 6 of `controlled-language.md` says at most partial; guide step 10
  and the linter do not. Recorded as full.
- **Authorization with conditions.** "allowed only when ALL hold ..." / "requires ..." are written
  `MUST allow an actor TO <action> ONLY IF <conjunction>` (OUT-007.n1, OUT-020.n1, n2). The pattern in the rules is
  `allow [ONLY] <actor> TO <action>`; the linter accepts the longer form. The conjunctions are not split.
  Nested AND / OR is written with parentheses, which the rules do not define (OUT-018, OUT-020).
- **"can / cannot" about abilities** is read as permission (`MAY`, `MUST NOT allow`), each with a MODALITY flag where it matters.
- **OUT-022**: required ability per state is one table; effects per state are conditionals, and nothing is written
  for the effect of case (c) because the observation states none.
- **OUT-032.n3** "does not purge the whole team trash" is a non-guarantee (a prohibition would be false when everything
  qualifies). "Deletion is asynchronous" is `MUST EVENTUALLY`. The two UI strings are MUST voice statements, confidence low.
- **OUT-031**: the task sentence keeps "without any user action and without a policy check" inside one statement;
  the purge-time sum is an ambiguous segment; "no upper bound guaranteed by the code" is a non-guarantee.
- **OUT-018**: the two-member condition of the no-cascade branch is split because the uncertainty text weakens one member.
- **Status from the uncertainty text**: "code only", "code+comment only", "inferred from ...", "is my inference" are
  `stated` (13 statements); other behavior sentences in `uncertainty` are `uncertainty-default` (7). OUT-022.n11 keeps
  explicit / intended with basis `stated` because the sentence cites a docstring and a test title.
- **OUT-036**: open question plus five `unknown-obs-fact` statements; partial because the core is the question.
- **Cross-references** to OUT-024 and OUT-028 could not become relations (ids not in the held-out sample; linter error) -> `see_also`.
- **Concepts.** deleted / trashed / soft-deleted / destroyed, descendant / child / cascade-deleted child, actor / caller,
  reason / deprecatedReason are kept apart (rule 9.7) with "possibly the same" in the definitions and SYNONYM flags on
  the statements. The word "deleted" is tagged as the state only where it is used as a state, not in the trigger
  "WHEN a document is deleted"; verbs such as "trash", "share" are not tagged.

## Where the frozen rules did not fit (details in `failures.jsonl`)

lossy 0, awkward 19, cosmetic 7. Nothing in the claims had to be given up entirely, but:

1. Structural absence in an intended observation has no modal (OUT-001).
2. Overlapping derived-state predicates: definitions hold them; "orthogonal" and the unreachable/reachable combinations do not get structure (OUT-001).
3. Nested boolean conditions and rules given by analogy ("has the parallel rule") (OUT-018, OUT-020).
4. Per-conjunct status inside a conjunction that may not be split (OUT-007).
5. Entry-point-dependent conflict and reachability ("before that branch can be reached through the API") (OUT-007).
6. Ability matrix per state (OUT-013), one endpoint with several behaviours and a missing cell (OUT-022).
7. Mode selected by the shape of the request, unnamed (OUT-015): 23-word prefix repeated in four siblings.
8. Lower-bounded time trigger with a best-effort upper bound (OUT-031); "without X" manner phrases (OUT-031).
9. Caller-relative scope of a bulk operation, UI text as a voice (OUT-032).
10. Set-relative quantifier over a batch, race window derived from an order (OUT-030).
11. An invariant kept by two code paths (OUT-035): each path is a statement, the invariant is not in the claim.
12. "must" as practical necessity (OUT-036), "must first" without a second event (OUT-022), "deepest first" (OUT-018).
13. Non-reversibility (OUT-010) is only reachable as a scoped observed-not statement about one function.
