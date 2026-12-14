# 07 — Open questions, risks and required experiments

Status: **not established by this research**. Ordered by how much each one could change the recommendation in report 06.

## A. Questions that could change the recommendation

### A1. Can an LLM-assisted check detect semantic conflicts at usable precision?
The largest gap. Deterministic detection of contradictions between statements failed in every candidate (0/12, 0/9, 0/5; 5/5 silent when re-spelled), and the only high score (21/22) was a fixture artefact.
An LLM reviewing a change against its neighbourhood was never tested; all runtime code in this study was deterministic by design.
- **Experiment.** For each of the 30 two-branch scenarios, the 24 seeded contradictions and the adversary's link-free cases: retrieve neighbours of each changed statement (relations + shared terms + embedding top-k), ask a model for a verdict with the statement ids it relies on. Measure recall, false-alarm rate on compatible edits, and stability across repeated runs. Add at least 30 new control pairs of *compatible* edits to related statements.
- **Decides.** Whether Atlas can promise conflict detection or only review prompts.
- **Risk if skipped.** Building merge gating on links, which blocks every compatible related edit and misses unrelated-looking conflicts.

### A2. Does a governed term glossary make typed checks reproducible?
Typed terms and quantities were the only structure that detected anything by evaluating state, and they failed whenever two encoders chose different names (fact-key agreement 0.10; 680 invented identifiers, 4 reused).
- **Experiment.** Give two independent encoders a shared, curated term registry for one repository and the instruction to reuse before inventing. Measure key agreement, how many seeded contradictions land on a shared term, and the registry's growth rate per 100 statements.
- **Decides.** Whether the optional typed layer is worth building at all.

### A3. Is identity stable across independent re-extraction?
Identities, statements and the expected diff in the evolution experiment came from one researcher. Two extractions of the same code already cut statements differently (ACT-012 versus four statements).
- **Experiment.** A second, blind researcher extracts before/after for the same two commit pairs; then an extractor is given the accepted statements at `before` and the code at `after` and must emit operations against existing identities. Score identity agreement and operation agreement against `expected_diff.json`.
- **Decides.** Whether Atlas can be kept in sync with code by re-extraction, or only by reviewed change sets.

### A4. What is the right statement granularity?
One unit per observation was safe at merge and coarse (one 651-character sentence held about eight rules). Sentence-level identity was reported fragile. Field-level merged incompatible edits silently.
- **Experiment.** Encode the same 60 observations at three granularities; replay the 30 scenarios and the two real changes; measure reviewer-visible diff size, false conflicts, silent merges, and retrieval.

### A5. Does a human agree with any of this?
No human reviewed observations, fixtures, encodings or verdicts. Evidence precision (89.3%), fidelity and question grades are LLM judgments on LLM output from one model family.
- **Experiment.** Human review of a stratified sample: 40 observations against source, 40 fact-checklist verdicts, 40 question grades, 20 conflict labels. Report agreement with the agent verdicts.
- **Risk.** Shared blind spots inflate every number in report 04 by an unknown amount.

## B. Questions the experiments left partly answered

| # | Question | What is known | Experiment |
|---|---|---|---|
| B1 | Can generated projections reach 95% fidelity? | Template generation from typed units: 66/73, one contradiction. LLM-generated views untested | Generate scenarios, journeys and state diagrams by LLM from statements with mandatory statement-id citations; judge each item against cited statements |
| B2 | How should per-clause status be authored and stored? | One label per statement is wrong often enough to matter; nobody built the alternative | Prototype clause spans with status and evidence; measure authoring cost and whether question answering reports mixed status correctly |
| B3 | What does extraction cost and how much does it cover? | 37–40 observations per bounded area, 55–80% of that area by researcher estimate, no timing | Extract one whole mid-size service end to end; record agent time, tokens, human correction time, and coverage against its test suite |
| B4 | How do real removals and concurrent branches behave? | No removal in either real change; no real merge conflict | Replay two upstream pull requests that touched the same area close in time as two functional branches (candidates: Actual #5239 and #5735; #5988 → #7272) |
| B5 | How fast do evidence links rot, and can re-anchoring be automated? | 27–43% on the same line after one commit; short quotes re-anchor wrongly | Track 500 citations across 50 commits with quote, AST-node and test-id anchors; measure survival and wrong re-anchors |
| B6 | Does it scale? | Tested to 864 units | Synthetic load at 10^4 and 10^5 statements and 10^3 revisions: storage, diff, merge, search latency, embedding rebuild |
| B7 | Are relations worth authoring? | 114 of 137 linked pairs already in embedding top 10; links are judgment (140 of 144 on held-out) | Two agents independently link the same 150 statements; measure overlap, and how many A1 conflicts lie on a link versus an embedding neighbour |
| B8 | How should "bug fix or functional change" be decided? | Rule proposed: independent intent evidence unchanged across the fix. 115 of 383 statements lack such evidence | Classify 30 real fix commits across three repositories with the rule; have a maintainer-informed reviewer label them |
| B9 | Do the conclusions hold for other kinds of software? | Ten repositories, web services and infrastructure, one library; one area each | Repeat discovery on a UI-heavy application, an embedded or protocol implementation, and a data pipeline |
| B10 | Can a version-validity interval be a first-class statement property? | FA-029 needed it; no candidate had it | Add `valid_from` / `valid_until` in system-version terms to the statement model; re-encode FA-028/029 |

## C. Known threats to the validity of what was measured

- **Circularity.** One model family extracted, modelled, wrote fixtures, encoded, answered, judged and attacked. Independence was enforced by isolation between agents, not by different minds.
- **Fixture bias toward prose.** Fact checklists follow the observation wording; questions were written right after reading the observations. Both favour verbatim text and text similarity.
- **Conflict benchmark shape.** Conflict label correlated with scenario shape; eight controls. The adversarial numbers are on smaller, hand-built sets (5–16 cases each).
- **Small samples.** Every held-out percentage rests on 36 or 18 items; per-repository numbers on 6–9.
- **Unequal implementation effort.** The structured model's search was keyword-only; a shared retriever narrowed but did not close its gap (40 versus 46 of 52).
- **Self-tuned checkers.** The structured designer tuned its checker on the data after 15 false findings; the natural-language designer tuned thresholds on its own questions. Baseline "zero findings" is not independent evidence.
- **Encoders smoothed over failures.** Both structured held-out encoders added the relations the guide prescribes wherever the checker would otherwise have fired, so "0 findings" there was never inspected.
- **Isolation incidents.** Shared scratch directory: one researcher ran another's script once; one encoder deleted two temporary stores it did not own. Outputs were re-validated and are intact.
- **Not executed.** No upstream code or test was run. Inferred observations and "the test passes" are reading, not observation.
- **Held-out conflict detection not measured.** Generalization of conflict and contradiction detection is unknown.

## D. Risks for a production implementation

1. **False assurance.** A merge that passes structural checks looks validated. The UI and API must say what was and was not checked.
2. **Specification drift from code.** Without A3, Atlas stays correct only through reviewed change sets; extraction alone will silently re-cut statements.
3. **Glossary and relation debt.** Both are judgment, both decay, neither has a completeness test.
4. **Status erosion.** Every projection that drops "inferred" or "open question" turns a guess into a requirement. This happened in all three prototypes.
5. **Over-trust in intent.** 30% of extracted statements are observed-only or unclear; treating them as accepted requirements freezes accidental behavior (Cal.com's tests already pin known defects).
6. **Evidence rot.** Citations degrade with every commit and need a maintenance process, not a one-time capture.

## E. Experiments required before production, in order

1. A1 — LLM-assisted conflict review, with proper controls.
2. A5 — human agreement sample on the existing data (cheap, and calibrates everything else).
3. A3 — identity under re-extraction.
4. A2 — term glossary reproducibility.
5. B1 — generated views with citation checking.
6. B3 and B6 — whole-service extraction and scale.
