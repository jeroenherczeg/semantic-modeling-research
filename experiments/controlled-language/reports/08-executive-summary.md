# 08 — Executive summary

**Question.** Does rewriting requirements into atomic statements in a controlled syntax, with a governed domain vocabulary and optional typed assertions, give Atlas a more reliable representation of functional behavior than the natural-language statements recommended by the first study?

**Answer.** No. On the same observations, questions and conflict cases, the original natural language was equal or better on every downstream measure. Normalization weakened about one fact in ten and made change tracking and conflict review worse. Two things did earn a place next to the natural-language record: an LLM-assisted conflict reviewer, which largely closes the first study's main open problem without any normalization, and a small glossary for overloaded words and versioned definitions.

**Recommendation: Option B, narrowly** — natural language stays authoritative; controlled language is used only as a review checklist; add the conflict reviewer, a minimal glossary and optional typed values. Details in report 07.

**Basis.** Four variants on one storage and search engine: A original text, B controlled syntax, C plus glossary, D plus typed assertions. 153 observations from four repositories normalized twice independently; 90 observations from six unseen repositories normalized by outsiders; 166 conflict cases of which 112 hidden; two real upstream changes described three times; an adversarial review with 63 new cases; an independent evaluator who recomputed 543 figures (539 matched, 4 immaterial differences).
**No human validated anything**: one model family wrote all content and labels, and other models of the same family judged it.

## 1. The comparison in one table

| | A: original | B: controlled syntax | C: + glossary | D: + typed |
|---|---|---|---|---|
| Facts preserved, design repositories (of 291) | 290 | 265 | 265 | 266 |
| Facts preserved, unseen repositories (of 251) | 246 | 217 | 221 | 220 |
| Questions answered correctly, design / unseen (of 72 / 54) | 63 / 47 | 65 / 41 | 66 / 47 | 64 / 47 |
| Right observation ranked first, design / unseen (of 52 / 36) | 42 / 26 | 38 / 25 | 38 / 24 | 38 / 24 |
| Hidden conflicts caught by LLM review (of 56) | 55 | 50 | 52 | 52 |
| Compatible changes wrongly flagged (of 56) | 0 | 1 | 3 | 3 |
| Units a reviewer sees for 17 real changes | 17 | 61 | 63 | — |
| Stored size for the same 153 observations | 0.7 MB | 3.6 MB | 4.7 MB | 4.8 MB |
| Extra authoring, per observation | — | 8–10 judgment calls | + glossary, + about 5 mapping calls | + about 5 typed assertions |

## 2. What we learned

1. **An LLM reviewer detects conflicts between plain statements.** With retrieved candidates and verified citations, it caught 55 of 56 hidden conflicts with no false alarm on 56 compatible changes, including all 34 conflicts worded differently from the statement they contradict, at about 4,400 input tokens per change. The first study had no working method for this.
2. **Normalization did not help that reviewer; it hurt.** Splitting an observation into five or six statements separates a rule from the siblings that give it meaning and pushes the decisive statement out of the retrieved candidates.
3. **Rewriting loses meaning.** 9% of checklist facts were weakened on the design repositories and 12–14% on unseen ones, mostly negative statements, timing and uncertainty. Status errors rose about fivefold. A random audit found a defect in 8% of normalized statements.
4. **EARS covers four statements in five, and a third of the statements are not requirements.** They record what the software was seen to do. A requirements syntax must carry that distinction or it converts observation into obligation.
5. **Two normalizers agree on statements, not on observations.** About 83% of individual statements match one-to-one; only half of the observations come out equivalent as a whole. Their main disagreement is `MUST` versus "is observed to".
6. **Most term agreement comes from a naming convention.** Deriving ids from the words used gave 0.71 overlap between independent teams with no glossary; the glossary raised identical concept sets from 43% to 51% (69% counting only confident mappings).
7. **A glossary is not reproducible and never complete.** A second author matched about 85% of concepts and a minority of ids; one term mention in five had no firm mapping.
8. **Atomic statements make versioning harder.** The same unchanged claim, normalized again, keeps its exact text in 31% of statements, so real changes drown in rewording.
9. **Typed assertions are the one structural element with a measured benefit:** a deterministic check that was right in 24 of 25 flags and found 24 of 56 conflicts.

## 3. What worked

- The original natural-language record, again.
- LLM-assisted conflict review with citations (new).
- Glossary version pinning: a historical statement keeps its original meaning after a term is redefined.
- Typed values as a precise, partial, deterministic check.
- Feasibility: every observation, including on unseen repositories, could be written in the controlled language at least in part.

## 4. What failed

- Controlled syntax as a way to preserve or improve meaning.
- Atomicity as the storage and versioning unit.
- Glossary term identity as a conflict detector (flags 41 of 56 compatible changes) or as an identity key (identical term sets in 28 of 92 true matches).
- Reproducible glossary construction.
- Keeping a specification in sync by re-extraction: no variant produced a usable diff across two independent extractors.

## 5. Critical success criteria

| Criterion | Met? |
|---|---|
| No material loss of behavioral meaning | No |
| Fewer unsupported or invented statements | No |
| Improved agreement between independent normalizers | Partly (terms, with a glossary) |
| Improved conflict detection without excessive false positives | No |
| Better or equivalent retrieval and question answering | Equivalent, at 3–7 times the context |
| Reproducible terminology mapping | Partly (mapping yes, glossary no) |
| Acceptable authoring and maintenance overhead | No |
| Stable historical meaning across revisions | Yes for pinned definitions; no for statement identity |

## 6. Limits you should weigh

- One model family produced the observations, rules, glossaries, statements, fixtures, labels and judgments.
- The conflict cases are synthetic and the specifications small (15–40 observations per system). Production scale and human-written disagreements are untested.
- The conflict pipeline was tuned on the original text. Giving the atomic variants three times as many candidates recovers most of their gap, at two to three times the cost.
- Generated views (scenarios, journeys) were not evaluated in this experiment.
- Authoring time was not recorded; effort is counted in self-reported judgment calls.
- Differences in question answering and retrieval are within noise. The fidelity loss is not.

## 7. Next experiments

1. **Conflict reviewer at scale and on real disagreements.** Several thousand statements for one system; conflicts taken from real pull requests and issue threads where maintainers disagreed about intended behavior; a human-labelled sample. Measures whether retrieval recall holds and whether the judge agrees with people.
2. **Clause-level annotation instead of atomic statements.** Keep the natural-language statement as the unit; attach status, uncertainty and typed values to spans. Repeat the change-tracking, conflict and fidelity tests.
3. **Human agreement sample** on existing data: 40 observations, 40 fidelity verdicts, 40 conflict labels, 40 statement alignments. Cheap, and it calibrates both studies.
4. **Minimal glossary in practice.** Overloaded words, constants, states and roles only, for one system; measure the size, the maintenance load over a sequence of real changes, and whether definition-change review lists are complete.
5. **Incremental normalization as a review aid.** Normalize only a changed statement against the stored text and measure whether the questions it raises are ones a reviewer wants.
