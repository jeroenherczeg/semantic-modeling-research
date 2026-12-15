# 02 — Ubiquitous language: the governed glossary

Status: **completed experiments.** Rules `rules/terminology.md`; glossaries in `glossary/`; agreement data in `evaluations/agreement/`.

## 1. What was built

- **Rules** for term identity, bounded contexts, seven relation kinds (alias inside a context, subtype, related-but-distinct, same word in another context, ambiguous, conflicting definitions…), six mapping labels a normalizer uses (`exact`, `alias`, `subtype`, `related`, `ambiguous`, `unmapped`) and versioning of definitions.
- **Glossary `discovery-v1`:** 400 terms in 15 contexts for four repositories; 51 terms marked ambiguous or conflicting; 541 aliases. **Glossary `heldout-v1`:** 525 terms for six repositories, written by outsiders from the frozen rules.
- Terms are per repository and per context. Nothing is shared across repositories.

## 2. Experiment 1 and 2 — does a shared glossary make two independent normalizers agree on terms?

Two teams normalized the same 153 observations independently. Term agreement was measured on the 366 statement pairs that an independent judge had found equivalent (80 sampled observations).

| | Without glossary (each team invents ids) | With the shared glossary | With glossary, firm mappings only |
|---|---|---|---|
| Mean overlap of the two concept sets (Jaccard) | 0.71 | 0.80 | 0.87 |
| Pairs with identical concept sets | 159 of 366 (43%) | 186 (51%) | 251 (69%) |
| Paired comparison against "without glossary": pairs identical only with / only without | — | 67 / 40 | 116 / 24 |
| Same words tagged by both, mapped to the same concept | 901 of 979 (92%) | 1,049 of 1,104 (95%) | — |
| Same words, both firm, mapped to **different** concepts (incorrect reuse by at least one) | — | — | 1 |

- **The glossary improves term agreement, moderately.** Identical concept sets rise from 43% to 51%, or to 69% when ambiguous, related and unmapped mappings are left out.
- **Most of the agreement comes from a naming convention, not from governance.** Without any glossary, a rule as simple as "derive the id from the words used" already gave 0.71 overlap. The first study's 0.10 was caused by free naming, not by the absence of a glossary.
- **What the convention cannot do is join synonyms.** Without a glossary each team minted six separate concepts for Actual's rollover flag and five to seven for the manual hold. Agreement without a glossary is agreement on words, not on concepts.
- **Incorrect reuse was rare** where both teams were confident: one case ("trash" as the setting versus the feature).

## 3. How much of the text the glossary actually covers

| Mapping label | Discovery (3,098 term mentions) | Held-out (2,456 mentions) |
|---|---|---|
| exact | 46% | 52% |
| alias | 31% | 23% |
| subtype | 1% | 2% |
| related | 5% | 6% |
| ambiguous | 6% | 4% |
| unmapped | 11% | 12% |

- **About one mention in five has no firm mapping**, on the repositories the glossary was written for.
- **Each team proposed about 178 new terms** the glossary lacked (106 of them under the same name).
- **Mapping is itself judgment:** 517 recorded non-obvious decisions for 837 discovery statements, 946 for 564 held-out statements.
- **The most frequent words are the least resolvable.** Bare "record", "deleted", "trashed", "budget", "rejected" are disambiguation entries; a statement can only say which candidate it means if the observation settles it.

## 4. Can a glossary be built reproducibly?

A second author rebuilt the glossaries of two repositories from the written rules alone.

| | PocketBase | Immich |
|---|---|---|
| Terms, first / second author | 104 / 138 | 80 / 101 |
| First author's terms with a counterpart in the second (shared name or alias; the evaluator's stricter matching gives 88 for PocketBase) | 90 (87%) | 72 (90%) |
| Second author's terms with a counterpart in the first | 98 (71%) | 81 (80%) |
| Identical term ids | 51 | 18 |
| Same contexts | yes (4) | no (4 versus 3) |
| Terms flagged ambiguous or conflicting, first / second / same name | 8 / 15 / 7 | 14 / 17 / 9 |

- **Two authors find mostly the same concepts and cut them differently.** Granularity moved the term count by 25–33%, and because the context is part of the id, a different context cut changes ids even when the concept agrees.
- The identical PocketBase contexts are not independent evidence: the rules file contains worked examples from that repository.
- The second author listed 37 places where the rules gave no answer (context boundaries, when an enum value is a term, negated states, kinds for request inputs, symmetry of relations).
- The first author found 36 aliases that it had invented and that occur in no observation, only because it ran a mechanical check.

## 5. Context-dependent meaning (same word, different meaning)

- **In the glossary:** overloaded words are explicit (26 disambiguation entries on discovery), and the rules force a statement to use the qualified term or be flagged. 123 discovery statements and 177 held-out statements were rewritten for that reason (54 of them the single change "record" → "auth record").
- **In conflict detection:** on 20 hidden compatible cases built around a term collision, the natural-language baseline raised 0 false alarms without any glossary. B also raised 0; C and D raised 1 each (majority of three trials). The glossary was not needed for this and did not help.
- **A defect the adversary found:** ten aliases are the negation of their own term ("unverified" under `Verified`, "trash disabled" under `TrashEnabled`), used in 44 statements. A term-id comparison then treats opposite states as the same concept.

## 6. Experiment 3 — an evolving glossary

**Mechanics (prototype, `evaluations/evolution/glossary_versioning.py`).** Statements pin the glossary revision they were interpreted with. After a definition change, an old revision still renders with the old definition; statements referencing the term are flagged stale; an editorial edit or a rename flags nothing. This worked as specified.

**Which observations does a changed definition affect?** 16 cases with hidden answers (82 affected observations; 52 that mention the word but are not affected).

| Method | Affected found | Unaffected mentions wrongly flagged | Cases with every affected observation found |
|---|---|---|---|
| Keyword search over plain claims (no glossary) | 78 of 82 (95%) | 41 of 52 | 13 of 16 |
| Glossary term ids, firm mappings | 66 (80%) | 21 | 8 |
| Glossary term ids, including related and ambiguous | 74 (90%) | 30 | 9 |
| LLM judgment per observation | 62 (76%) | 11 | 8 |

- **No method is reliable.** Term links halve the false flags of keyword search but miss a tenth to a fifth of the affected observations, mainly where the term is marked ambiguous (one Temporal term had 0 firm links and 12 ambiguous ones) or where an observation depends on the concept without naming it.
- **A definition change should be a reviewed change set.** Without one, statements silently change meaning and the store shows no diff. The measured review load is a median of 12 to 15 statements per definition change, between 2% and 33% of a repository's statements.
- **Historical meaning is preserved only if the pin is real.** In the data the pin was spelled three different ways by different agents; that is a format defect, not a design one.

## 7. Conclusions for this report

1. **A glossary gives a measurable but moderate gain in term agreement** (43% → 51–69% identical concept sets), and nearly eliminates confident mis-mapping.
2. **It is not reproducible as an artifact.** Two authors agree on about 85% of concepts and on a minority of ids.
3. **It is expensive and never complete:** 400 terms for 153 observations, one mention in five without a firm mapping, about one judgment call per statement to apply it.
4. **Its distinct value is small and specific:** an explicit list of overloaded words, mechanical renames, a pinned meaning for history, and a review list for definition changes that is shorter than keyword search but leaks.
5. **It did not improve conflict detection, retrieval or question answering** over plain statements (report 06).
