# 07 — Recommendation

Status: **recommendation derived from the experiments in reports 01–06.** Each element is marked **supported** (measured), **proposed** (follows from a measured result, not itself tested) or **open**.

## 1. Decision

**Option B — natural language with optional normalization**, in a narrow form:

- **The original natural-language statement stays the authoritative record.** (supported)
- **Controlled-language rewriting is not adopted as a stored representation**, mandatory or canonical. It may be used as a *review step* whose useful output is the list of assumptions, ambiguities and status questions it raises. (supported for the first sentence, proposed for the second)
- **Add a small governed glossary**, limited to overloaded words, settings and constants, states and roles, with version pinning. (supported as useful for those purposes; not supported as a general consistency mechanism)
- **Add LLM-assisted conflict review over the plain statements**, with retrieved candidates and verified citations, as a review aid at change time. (supported at small scale; open at production scale)
- **Typed assertions stay optional**, attached where a statement has a number, a duration, a default or a state transition, as input to a deterministic check. (supported as a high-precision partial detector; not as a general one)

Options C and D are **not** supported: making normalized statements canonical lost meaning and improved nothing downstream. Option A ("keep natural language only") is also not the best reading, because two additions around the natural-language record did earn their place: the conflict reviewer and, in a limited role, the glossary.

## 2. Comparative evidence for the decision

| Question from the brief | Answer | Evidence |
|---|---|---|
| Does controlled language improve semantic understanding? | **No.** | Facts preserved 290 → 265 of 291 and 246 → 217 of 251; question answering and retrieval within noise of the original at 3–7 times the context |
| Does ubiquitous language improve normalization agreement? | **Yes, moderately, for terms only.** | Identical concept sets 43% → 51% (69% on firm mappings). A plain naming convention already gives 0.71 overlap. Two authors do not build the same glossary |
| Does atomicity improve change tracking? | **No; it makes it worse.** | 17 real changes show as 17 units in the original and 61–63 atomic statements; 3 to 10 of 11 unchanged observations appear modified |
| Does terminology normalization improve conflict detection? | **No.** | Hidden cases: original 55/56 caught, 0/56 false alarms; glossary variant 52/56 and 3/56. Term matching alone flags 41 of 56 compatible changes |
| Does optional formal structure offer measurable benefits? | **Yes, one.** | Deterministic typed check: 24 of 25 flags correct, 24 of 56 conflicts found. It adds nothing to the LLM reviewer and 12 typed assertions were themselves unsupported |
| What additional authoring effort does it require? | **Large.** | 8–10 judgment calls per observation for syntax; about one per statement for term mapping; a 400–525-term glossary per 90–150 observations; 1,184 typed assertions. Time not recorded |
| Which behaviors remain difficult to represent? | Nested conditions and quantifiers, fallback chains, hedged or predictive statements, pairwise properties, contrasts between operations, relative truth, unreachable behavior, formulas between quantities | Reports 01 and 04 |
| Authoritative, derived, optional, or not at all? | **Not authoritative. Not a stored derivative either. Optional as a review procedure.** | An unchanged claim re-normalized keeps its text in 31% of statements, so a regenerated derivative is unstable; a stored one is a second copy to maintain |

## 3. What Atlas should build, in order of evidence

1. **LLM-assisted conflict review at change time** (supported, small scale).
   - Input: each changed or added statement, plus retrieved candidates from the same system (keyword + embeddings), plus the previous text of a modified statement.
   - Output: findings that cite statement ids and exact quotes, verified by code; no finding without a verifiable citation.
   - Use it as evidence for the reviewer, not as a gate. Run three samples and show disagreement.
   - This closes the main gap of the first study's recommendation (its section 8), with the caveats in section 5 below.
2. **Carry uncertainty and source-conflict text with the statement in every view**, including the reviewer's context. (supported: two adversarial conflicts were only detectable through that text.)
3. **A minimal glossary** (proposed scope, supported purpose): one entry per overloaded word, per setting or constant with value and unit, per state and per role. Versioned; statements pin the revision they were written against; a definition change is a change set that lists the statements it touches (keyword search plus term links, because each alone misses some). No attempt at full coverage; no negated aliases.
4. **A naming convention for anything that needs an identifier** (supported): derive it from the words used. It gave most of the agreement the glossary gave.
5. **Optional typed values on statements** (supported, narrow): quantity with operator and unit, default, state transition. Checked deterministically; a flag from this check is nearly always right and worth blocking on. Requires a registry of attribute names per system.
6. **Per-clause status inside a statement** (proposed, as in the first study): the normalizers' most valuable output was status per clause; 72 of 153 observations contain clauses of different status. Store it as an annotation on a span of the natural-language text, not as separate statements.
7. **A normalization-style review pass** (proposed): when a statement is added or changed, have a reviewer model list assumptions, ambiguous referents, missing else-branches and status doubts against the controlled-language checklist. Keep the questions; discard the rewritten text.

## 4. What Atlas should not build

- A mandatory controlled syntax, or EARS templates as the stored form. (9–14% of facts weakened; a fifth of statements need non-EARS constructs; a third are observations, not obligations.)
- Atomic statements as the unit of storage and versioning. (Larger diffs, false modifications, weaker conflict review, 5 times the storage.)
- A comprehensive glossary with every domain noun, or term ids as identity keys or as conflict detectors.
- Automatic regeneration of normalized statements from source text.
- A conflict gate based on shared terms, links or similarity. (All remain at chance.)

## 5. Conditions and risks attached to this recommendation

- **One model family wrote and judged everything; no human reviewed any of it.** The conflict cases in particular may be easier than real disagreements. The recommendation to build the reviewer stands on 112 hidden and 63 adversarial cases, not on field data.
- **Scale is untested.** Specifications here have 15–40 observations per system; candidate retrieval is nearly exhaustive. At 500 units the contradicted unit was still retrieved in 29 of 33 cases. At thousands, retrieval recall, not judgment, is the expected limit.
- **The reviewer is not a proof.** It missed lexically distant paraphrases and once cited the wrong statement while being scored correct.
- **The comparison is not perfectly fair to normalization.** The pipeline was tuned on the original text; a larger candidate budget recovers most of the conflict gap. That changes "worse" to "no better at higher cost", not to "better".
- **The fidelity loss is partly a rule choice** (the observation's structured detail was not normalized). A better rule set would lose less; nothing measured suggests it would gain.

## 6. If there is insufficient evidence — what remains undecided

Three things this experiment cannot settle, with the experiment that would (details in section 7 of the executive summary):

1. Whether the conflict reviewer holds at production scale and on human-written disagreements.
2. Whether clause-level annotations inside a natural-language statement give the benefits atomicity was meant to give (localized change, per-clause status, typed values) without its costs.
3. Whether *incremental* normalization (normalize only the changed claim against stored statements) is stable enough for a derived view. Only full re-normalization was tested, and it was not.
