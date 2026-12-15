# Methodology — what was actually run

Status words used in the reports: **completed** (run, output on disk), **post-hoc** (run after seeing results, not frozen in advance), **not measured**.

## Revisions and models

| Item | Reference |
|---|---|
| First study, unchanged | commit `33a5378`, models at tag `freeze-v1` |
| Controlled-language rules, glossary `discovery-v1`, fixtures, re-extractions | tag `cl-rules-v1` (commit `1523707`); rules were not edited afterwards |
| Conflict pipeline, prompts and parameters (tuned on the 54 development cases, variant A only) | tag `cl-conflict-pipeline-v1`; `evaluations/conflicts/CONFLICT_PIPELINE.md`, `params.json` |
| Research lead and every authoring subagent (rules, glossaries, normalizers, mappers, typed-assertion authors, fixture authors, extractors, researchers, adversary, evaluator) | Claude Fable 5.2 (`claude-fable-5-2`), Claude Code 2.1.347 |
| Conflict judge, question answerer | Claude Sonnet 5.5 (`claude-sonnet-5-5`) via `claude -p --tools ""`, one call per case, cached |
| Answer grader, meaning-preservation judge | Claude Opus 5.5 (`claude-opus-5-5`), same mechanism |
| Embeddings | `BAAI/bge-small-en-v1.5` |
| Prompts | subagent prompts and workflow scripts verbatim in `prompts/`; scripted prompts inside `evaluations/llm_eval.py` and `evaluations/conflicts/detect.py` |

**No human validated anything.** All content, labels and judgments come from models of one family. Different models of that family were used for authoring (Fable), judging conflicts and answering (Sonnet) and grading (Opus).

## Who did what, and what each was not allowed to see

| Role in the brief | Agent(s) | Isolation |
|---|---|---|
| A — normalization researcher | 1 agent: rules + 32-observation pilot; then 4 "team A" normalizers (one per repository) who could see the pilot | never saw held-out data, fixtures or the glossary |
| B — domain language researcher | 1 agent: `rules/terminology.md` + glossary for 4 repositories; a second author rebuilt 2 glossaries from the rules alone | never saw normalized statements |
| C — independent normalizer | 4 "team C" normalizers (one per repository), rules only | never saw team A's output |
| Glossary mapping (variant C) | 2 mappers per team | never saw the other team |
| Typed assertions (variant D) | 1 author per repository, specification and change statements | told to type each statement from its own text; did not see cases or labels |
| D — conflict detection researcher | 1 agent; built `detect.py`, tuned on the 54 development cases with variant A | never saw the 112 hidden cases' labels |
| Fixture authors | 2 agents: 64 + 48 conflict cases, 16 glossary-change cases | never saw any candidate, rule or normalized data |
| Change normalizers | 1 per discovery repository, 1 per pair of held-out repositories | saw changes as a shuffled list without case structure or labels |
| Held-out | 3 normalizers, 2 glossary authors, 3 mappers, 3 typed-assertion authors | frozen rules only; never saw discovery outputs |
| E — versioning researcher | 2 extractors (each saw one commit per project), 4 normalizers (each saw one side per project), 1 researcher | matchers blind to ids |
| F — adversarial reviewer | 1 agent, 450 LLM calls | never saw hidden labels |
| G — evaluation and synthesis | 1 agent recomputing every metric from raw files; reports written by the lead from that summary | may read hidden labels; may not change anything |

## Procedure as executed

1. **Baseline.** First study's natural-language model re-run through a copy of the harness that cannot overwrite earlier results (`evaluations/harness2.py`). Every deterministic metric matched the stored values on discovery and held-out (`evaluations/baseline/`).
2. **Rules** developed on the 153 discovery observations, piloted on 32, frozen.
3. **Independent normalization** of all 153 observations by two teams (variant B), then mapping to the glossary (variant C). Agreement judged on 80 randomly sampled non-pilot observations by a separate agent; term agreement computed mechanically on the statement pairs that agent judged equivalent.
4. **Typed assertions** (variant D) added to team A's statements.
5. **Engine.** B, C and D run on the first study's natural-language adapter (imported, not copied). Team A's normalization is the stored specification for all downstream tests.
6. **Meaning preservation and question answering** with one scripted protocol for all four variants, including a fresh run of A, on the first study's checklists and questions.
7. **Conflict detection** on 166 cases: 54 development (first study's scenarios and seeded contradictions) and 112 hidden (64 discovery, 48 held-out), half compatible. No relation link is exported to any detector. Three trials per variant for the LLM judge.
8. **Held-out**: everything repeated on 90 observations of six repositories by outsiders with frozen rules. Failures recorded before any change; no rule was changed afterwards.
9. **Evolution**: two real upstream changes, three independent descriptions each, normalized side by side by different agents.
10. **Adversarial review** with 63 new cases and a random audit of 120 statements.

## Deviations and known weaknesses

- **Variant A is not the same information as B.** A's conflict view contains only the claim; 16% of B's statements come from the observation's uncertainty and source-conflict text. A post-hoc baseline "A+" adds that text to A (reported separately).
- **B, C, D conflict runs were executed per dataset** (118 discovery cases, then 48 held-out), A in one run of 166; results are compared per set on identical cases.
- **Post-hoc runs:** k = 30 sensitivity for B and C; A+.
- **Projection fidelity of generated views was not measured** for B–D (no scenario generation was built); meaning preservation of the specification view was.
- **The merge-based tests of the first study were not repeated** for B–D: they depend on hand-written links, which this experiment deliberately removes.
- **Question-answering contexts differ in length** (B 2.7–3.2×, C 5.4–6.4×, D 6.3–7.3× the baseline) and C's glossary definitions were written from all observations.
- **Typed assertions**: the same author typed a repository's specification and its change statements with a shared spelling registry, which favours matching.
- **The frozen linter rejects ids like `ACT-E01`**; evolution normalizers ran it with the id pattern widened in a scratch copy.
- **The first glossary's rules file contains worked examples from the discovery repositories**, so the second glossary author was not fully blind to the first author's context choices.
- **Scale:** 15–40 observations per repository. Candidate retrieval for conflict review is close to exhaustive; the adversary's dilution test reached about 540 units.
- **Shared scratch directory** again; every agent was given its own subfolder and no cross-agent incident was observed.
