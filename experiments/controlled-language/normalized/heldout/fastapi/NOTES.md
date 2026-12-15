# NOTES: held-out normalization, fastapi (outside normalizer, no-glossary variant)

Input: the 15 observations with repo = fastapi in `observations/_heldout/sample.jsonl`.
Rules applied unchanged: FORMAT.md, controlled-language.md, atomicity.md, ambiguity.md, NORMALIZER_GUIDE.md.
Not read: terminology.md, glossary/, normalized/discovery/, evaluations, private.

Result: 72 statements, 15 records, 13 full / 2 partial / 0 none. Linter: 0 errors, 0 warnings.
Failures are in `failures.jsonl` (recorded before the workaround was chosen).

## How the files were produced

Statements were written by hand from each observation's claim / uncertainty / conflicts, in a small build script
(scratch only) that (a) computes `pattern` and `modality` with the linter's own `classify` / `modality_of`,
(b) checks every span as an exact substring, (c) tags `terms` by longest-match lookup of a hand-written
surface list, (d) counts `decisions` as recorded entries (assumptions + ambiguities + non-inherited status +
residual + dropped) plus a hand-set number of split/merge/pattern choices (`decisions_breakdown`).

## Judgment calls that recur

1. **IF versus WHEN versus WHILE for declarations.** "When the same dependency is declared more than once",
   "Declaring a dependency with ..." are standing properties of code, not events and not named modes. Written as IF.
   A scope value (`scope="function"`) was written as WHILE (named setting value) in FA-009 but as part of the IF
   condition or the subject in FA-027 / FA-012, following each observation's own sentence structure. Another
   normalizer could reasonably choose differently; the rules do not decide this for declaration-time properties.
2. **Qualifications that live in `uncertainty`.** FA-001 ("holds only for declarations that produce the same cache
   key") and FA-023 ("LIFO holds WITHIN one scope stack") narrow an explicit claim. The rules say a general
   statement with a known exception must not stand without it, so the qualification was written into the statement
   (UNLESS, IN) with a STATUS ambiguity. This mixes two statuses in one statement.
3. **Documented hazard / code-only parts in an intended observation.** FA-041 uses IS OBSERVED (NOT) TO with
   LIMITATION for "not prevented by the framework" and "resources are not reserved in advance"; the two mechanism
   sentences in between are MUST. FA-008.n2, FA-012.n3, FA-037.n2/n5/n6 are downgraded to observed because the
   uncertainty text says "code only" / "is code".
4. **Orders.** Binary orders use the ordering pattern. Three-element orders (FA-009) were cut into adjacent
   pairs. "Reverse order of startup / setup (LIFO)" (FA-014, FA-023) could not use the ordering pattern.
5. **Versions.** FA-029 uses `IN versions ...` as the rules anticipate (section 6.10); see failures.
6. **"This holds for ..."** (FA-027) was expanded into two extra statements.
7. **Cross-observation references.** FA-004, FA-006, FA-011, FA-020 are not in the sample, so the linter rejects
   them as relation targets. They are in `see_also`. Relations were written to FA-007 and FA-009 only.

## Terms

87 concepts. Ids follow guide step 9. Things kept apart although probably the same (definitions say "possibly the
same as"): dependant / dependent; scope / computed scope / explicit scope; lifespan dependency / dependency with
scope="lifespan"; cleanup / exit code; non-yield dependency / dependency that is not a generator; startup /
application startup; lifespan / application lifespan; distinct key / cache key.
Merged under one id: `scope="function"`, "function scope", "FUNCTION-scoped", "function-scoped" (and the same for
request, lifespan), because the observations use them interchangeably inside one observation (FA-009, FA-027).
`Request` (class) is not a term (collides with the generic word).

## Doubts about my own output

- FA-001.n1: the UNLESS clause is a negation I formed ("do not produce the same cache key").
- FA-009.n4 ("the default of scope MUST EQUAL "request"") is taken from the single word "(default)"; FA-008 gives
  the default only for yield dependencies. Flagged SCOPE.
- FA-016: the behavior quoted for FA-020 in `conflicts` has no statement, only `source_conflict`.
- FA-029: MUST for superseded versions is formally allowed (intent = intended) but reads oddly.
- `confidence` is medium for 52 of 72 statements because any recorded assumption or ambiguity was taken to lower it;
  the rule ("touches what the statement requires") would allow high in some of these.
- `detail` was never normalized (`detail_normalized: false`); several details hold content absent from the claim
  (FA-009 mechanism, FA-029 version operators, FA-041 actor responsible).
