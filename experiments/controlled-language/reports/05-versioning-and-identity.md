# 05 — Versioning and identity

Status: **completed experiments** on two real upstream changes (Actual Budget #4778, PocketBase OTP), each described three times independently; plus prototype tests in the first study's revision store. Detail: `evaluations/evolution/VERSIONING_FINDINGS.md`, `results.json`.

Small numbers throughout: two changes, 49 observations, 157 statements, 16 glossary cases. Several results rest on one researcher's own alignment and are marked.

## 1. Design of the test

- **D1**: the first study's researcher described before and after and assigned identities (ground truth: 12 and 5 functional changes).
- **X1, X2**: two other extractors, each of whom saw only one commit of each project. Before and after therefore come from different people.
- Every one of the eight descriptions was normalized (B) and mapped to the glossary (C) by an agent that saw only that side. Matchers were blind to ids.

## 2. Does atomicity improve change tracking? — one author, before → after

| | A: original claims | B: atomic statements | C: + glossary |
|---|---|---|---|
| Actual: correct pairs (of 11) | 11 | 10–11 | 10–11 |
| Actual: units a reviewer sees as changed, for 12 real changes | 12 | 33–48 | 34–40 |
| PocketBase: correct pairs (of 10) | 10 | 9–10 | 10 |
| PocketBase: units a reviewer sees as changed, for 5 real changes | 5 | 28–39 | 29–32 |
| Unchanged observations reported as modified (of 11) | 0 | 3 (LLM matcher) to 10 (signature matcher) | 3 to 9 |
| Statements with identical text after re-normalizing an unchanged claim | (11 of 11 claims, copied) | 11 of 36 | 9 of 36 |

- **No.** Pairing works in every variant. Recognizing "unchanged" fails for B and C, because the same unchanged claim normalized by two agents comes out with different wording in two statements of three, and cut into a different number of statements in 3 of 11 observations.
- **A's perfect score is circular:** the ground-truth author copied unchanged claims byte for byte. What it shows is that verbatim text makes "unchanged" trivially detectable, and that normalization destroys that property unless the normalized text is stored and never regenerated.
- **Localization is partial.** In 4 of 10 modified observations at least one statement stayed untouched. In PB-E01 a single narrowed condition appears as three modified statements, because each atomic statement repeats the condition.

## 3. Does normalization make identity stable across independent extractions?

Same commit, two extractors, compared with the versioning researcher's own reference alignment (not ground truth).

| | A: observations | B / C: statements |
|---|---|---|
| Exact one-to-one counterpart | 22 of 49 (45%) | 92 of 157 (59%) |
| Cut differently | 26 | 46 |
| No counterpart | 1 (2%) | 19 (12%) |
| Observations where every statement is one-to-one | — | 15 of 49 |
| Text matcher: top hit is a counterpart | 46 of 48 | 93 of 138 |
| Glossary term-id signature: top hit is a counterpart | — | 41 of 138 |
| Firm term-id set identical on one-to-one links | — | 28 of 92 (own ids, no glossary: 7 of 92) |

- **Somewhat.** Atomic statements raise the one-to-one share from 45% to 59%, and leave more orphans.
- **Deterministic matching gets harder**, because sibling statements share a condition and differ in a few words.
- **The glossary is a ranking signal, not an identity key.** Term overlap separates linked from unlinked pairs (mean 0.62 against 0.10) but is identical in under a third of true matches, and adding it to text similarity made matching worse than text alone.

**Across extractors and across versions at once** (X before → other X after), no variant produced a usable diff: 23 visible changes for 12 real ones in A's best case; over 100 for B and C. Every reported removal was spurious.

## 4. Identity operations in the revision store (prototype tests)

| Operation | A | B / C |
|---|---|---|
| Modification of one observation (PB-E01) | 1 identity to review | 5 |
| Addition (ACT-E13) | 2 | 7 |
| Splitting a coarse unit | 3 decisions | 0 |
| Split caused only by the normalizer's cut | 0 | 3 |
| Equivalent rewrite, same meaning | 0 visible | 25–27 of 36 statements show as modified |
| Term renamed | 8 claims edited by hand | B: 18 statements; C: 1 glossary edit |
| Term definition changed | nothing flagged | B: nothing flagged; C: 18 statements flagged stale |

- Atomic statements help when a coarse unit must split, and when one rule inside an observation changes.
- They cost on every ordinary modification and addition, and they add identity churn that comes from the normalizer and not from the product.
- Positional ids (`<observation>.n<k>`) are not identities: 6 of 57 same-position pairs are different rules.

## 5. Glossary changes and historical meaning

(Also in report 02.)

- **Pinning works.** A statement pinned to glossary revision 1 keeps resolving to the old definition after the term is redefined; a whole old revision renders with its original meaning; re-pinning is an explicit, reviewable act.
- **A definition change is invisible without it.** In A and B, redefining a word silently changes what statements mean and the store shows no diff.
- **Impact prediction is imperfect in every method** (16 cases, 82 affected observations): keyword search found 78 with 41 false flags among 52 unaffected mentions; firm term links found 66 with 21; an LLM found 62 with 11.
- **Therefore a glossary definition change should itself be a change set requiring review**, listing the statements it touches. Measured load: a median of 12 to 15 statements per change, 2% to 33% of a repository's statements.

## 6. Conclusions

1. **Atomicity did not improve change tracking.** It multiplied the reviewer-visible diff by three to seven and produced false "modified" on unchanged behavior.
2. **Normalization does not make identity derivable.** Identity must still be assigned and stored, as the first study concluded. A normalized form may only be used for versioning if it is stored once and edited, never regenerated.
3. **Across independent extractions**, atomic statements match one-to-one somewhat more often (59% against 45%), which helps reconciliation by a reviewer but does not automate it.
4. **A glossary adds three real things to versioning:** mechanical renames, a stable meaning for history through pinning, and a computable (leaky) review list for definition changes.
5. **Unsolved:** keeping a specification in sync by re-extraction; the cross-extractor diff; incremental normalization (normalizing only the changed claim against stored statements was not tested and is the obvious next step).
