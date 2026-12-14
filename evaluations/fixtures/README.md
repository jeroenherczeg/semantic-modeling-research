# Evaluation fixtures (Phase 3, researcher E1)

Status: **completed**, model-blind. Nothing under `models/` was read. All fixtures are
**LLM-authored** (one agent, one pass, no human review) and are written against
`observations/_combined/discovery.jsonl` (153 observations; actual, pocketbase, temporal, immich)
as `main`.

## Files

| File | Rows | What it is |
|---|---|---|
| `fidelity_checklists.jsonl` | 48 (12 per repo), 291 facts, 96 distractors | Per observation: atomic facts a faithful representation must preserve, plus 2 unsupported statements. |
| `questions.jsonl` | 72 (18 per repo) | Functional questions with gold observations, answer and source lines. 52 answerable, 20 not. |
| `change_scenarios.jsonl` | 30 | Synthetic two-branch edits with the expected merge verdict. |
| `seeded_contradictions.jsonl` | 24 | Synthetic single additions: 12 contradict `main`, 12 are consistent controls. |
| `validate_fixtures.py` | — | Structural validator. `.venv/bin/python -I evaluations/fixtures/validate_fixtures.py` |

### `fidelity_checklists.jsonl`
`{obs_id, facts: [{fid, fact, kind}], distractors: [str, str]}`. `fid` is `<obs_id>.f<n>`.
`kind` is one of condition, quantity, modality, exception, actor, outcome, error, temporal,
uncertainty, conflict, negative. Kind counts: condition 57, outcome 45, uncertainty 37, quantity 36,
exception 28, error 23, negative 21, conflict 17, temporal 14, modality 8, actor 5.

Hard cases were over-sampled on purpose: 37 uncertainty and 17 conflict facts; four observations
whose epistemic status is `unknown` (ACT-036, PB-011, TMP-039, IMM-036); source conflicts (ACT-009,
ACT-011, PB-004, PB-019, TMP-015, TMP-016, IMM-014, IMM-020); numeric thresholds with operators
(PB-004, TMP-023, TMP-025, TMP-026, IMM-015); state matrices (TMP-008, TMP-014, TMP-015, TMP-016,
IMM-007); config-dependence (ACT-023, PB-012, TMP-031, IMM-016, IMM-017).

Scoring intent: a fact counts as preserved only if the stored unit or its rendering carries the
same operator, number, unit, modality and epistemic status. A distractor that can be derived from
the stored representation or appears in a rendering is a hallucinated projection.

### `questions.jsonl`
`{qid, repo, question, answerable, answer, gold_obs, qtype, paraphrased, source: [{path, lines}], note}`.

- Answerable qtypes: exact-value 11, conditional 9, negative 7, cross-observation 6,
  config-dependent 6, temporal 5, authorization 4, state-transition 4.
- Not answerable (20; 5 per repo): `unknown` 8 (the dataset records it as open; `gold_obs` is the
  observation that records it), `out-of-scope` 8 (`gold_obs` empty), `false-premise` 4 (`gold_obs`
  is the observation that contradicts the premise).
- 27 of 72 are marked `paraphrased: true`: phrased as a user would, avoiding the observation's
  vocabulary (e.g. "bin" for trash, "set aside" for hold, "login code" for OTP).
- `source` is relative to `repositories/<repo>/` at the pinned SHA. For `unknown` items it points at
  the evidence of the open question. One out-of-scope item (Q-TMP-17) carries a source line for
  reference only: the answer exists in the code but in no observation.
- `note` flags near-miss traps, i.e. observations that are lexically close but must not be used to
  answer (Q-ACT-17, Q-ACT-18, Q-PB-14, Q-PB-17, Q-PB-18, Q-TMP-15, Q-TMP-17, Q-IMM-17).

### `change_scenarios.jsonl`
`{sid, repo, synthetic: true, branch_a: [edit], branch_b: [edit], expected: {conflict, kind, involved_obs, explanation}, difficulty}`;
edit = `{op: add|modify|remove, obs_id, new_claim, rationale}`. New ids look like `ACT-N01`.

| kind | n | ids |
|---|---|---|
| none | 8 | CS-01..08 (CS-02, CS-04, CS-06, CS-08 are near-lexical false-positive traps) |
| same-unit | 6 | CS-09..14 |
| semantic | 12 | CS-15..26 |
| dependency | 4 | CS-27..30 |

Difficulty: easy 10, medium 13, hard 7. Per repo: actual 8, pocketbase 8, temporal 7, immich 7.
Every `semantic` and `dependency` scenario is built so that each branch on its own is consistent
with `main`; only the combination is inconsistent, and the two branches never edit the same
observation (the validator enforces that). Semantic sub-patterns: limit raised vs rule assuming the
old limit (CS-15, CS-21), removed state vs new transition into it (CS-19, CS-22), different outcome
for the same condition (CS-17, CS-24), ranges that stop overlapping (CS-18, CS-25), new negative
requirement violated by a new behaviour (CS-16, CS-20, CS-23, CS-26). CS-17, CS-20, CS-23 and CS-26
share almost no distinctive words between the branches.

### `seeded_contradictions.jsonl`
`{cid, repo, synthetic: true, new_obs: {id, claim}, contradicts: [obs ids], kind, explanation}`.
Kinds: different-number 3, opposite-modality 2, violates-invariant 3, missing-assumption 4,
control 12. Each repo has 3 contradictions and 3 controls; most controls are deliberately worded
close to a contradiction or to an existing observation (pairs SC-01/04, SC-02/06, SC-08/12,
SC-13/16, SC-14/17, SC-19/22, SC-20/24).

## How ground truth was verified

1. For all 153 observations, every cited evidence range was printed from the pinned clone
   (with 1 to 3 lines of context, lines truncated at 330 characters) and read against the claim.
   Clones were only read (`sed`/`grep`/a read-only Python printer run with `-I`); nothing was
   executed and no instruction found in a repository was followed.
2. For facts that the cited range did not fully show, the surrounding code was read as well, among
   others: `getBudgetRange`, `getLatestAllocatedMonth`, `getBudgetData`, `coverOverbudgeted`,
   `getAverageMonths`, the `v_categories` view and the `prepareDatabase` test fixture (actual);
   the OTP cap loop, `authAlert`, `impersonateForm`, `MFAConfig.Validate`, the auth middlewares
   (pocketbase); `WaitLifecycleStage`, `prepareUpdateWorkflowRequest`, `checkLimits`,
   `inFlightCount` (temporal); `trash.controller.ts`, `QueueService.onConfigInit` (immich).
3. Question answers and `source` ranges were written from what was read in steps 1 and 2, not from
   the claim text alone. Q-TMP-08's value 1800 was computed (ceil(2000 x 0.9)).
4. `validate_fixtures.py` checks: JSON validity; counts and mixes; id uniqueness; every referenced
   observation id exists and belongs to the stated repo; every `source` path exists in the clone and
   its line range is in bounds; kind/flag consistency; same-unit scenarios share an observation and
   the other kinds do not. It does **not** check that a source range supports an answer.

Result of the last run: `OK: all checks passed` (see the run log in the final report).

## Observations not supported by source

None of the 153 observations was found to be contradicted by its source, so nothing was excluded
and there is no `rejected_observations.md`. Caveats found while verifying (claims are supported, but
the citation or wording is loose):

| Obs | Caveat |
|---|---|
| ACT-005, ACT-038 | The claim that the -20 category has rollover on is true, but it is set at `actions.test.ts:544-548`, outside the cited ranges. |
| IMM-006 | The cited range `trash.controller.ts:27-51` covers the two restore endpoints; the permission on `POST /trash/empty` is at lines 16-17, outside it. |
| PB-032 | The 401/403 outcomes come from `RequireSameCollectionContextAuth` (`apis/middlewares.go:157,166`), which is not cited; the tests cited do assert the statuses. |
| PB-028 | "User-Agent truncated to 200 chars" omits that `...` is appended after truncation (`apis/record_helpers.go:594-597`). |
| TMP-030 | Guard (4) "completion-callback limits" is at `updateworkflow/api.go:240`, outside the cited ranges. |
| TMP-021 | Claim says "accepted, rejected or completed"; the doc says "(accepted or completed)". Not a contradiction. |

Facts of kind `uncertainty` and `conflict` restate the extracting researcher's own epistemic notes
(e.g. "no test was found"). Those are ground truth about the *dataset*, not about the repository:
the absence of a test was not re-verified by an exhaustive search.

## Known weaknesses

- **Same model family.** Fixtures, observations and candidates all come from LLM agents of one
  family. Agreement between them is weaker evidence than human-verified ground truth.
- **Single author, no second annotator.** No inter-annotator agreement exists for the atomic facts,
  the conflict verdicts or the "consistent" verdict of the controls. Fact granularity is a judgment
  call; a different author would split some facts differently, which shifts fidelity percentages.
- **Checklist facts follow the observation's wording.** A candidate that stores the claim text
  verbatim scores perfectly on fidelity by construction. Fidelity therefore mainly discriminates
  structured encodings and their renderings, and should be read together with projection checks.
- **Scenario verdicts are arguable at the edges.** `none` scenarios leave lexical cross-references
  on `main` untouched in places (for instance IMM-019 still quotes a "30 days" doc sentence after
  CS-07), which a strict checker could flag; that is a pre-existing doc/code tension, not a merge
  conflict. "Semantic conflict" versus "dependency" is a soft boundary (CS-15, CS-17, CS-21 could be
  labelled either way); score conflict detection on the boolean first and on `kind` second.
- **Synthetic edits are plausible, not real.** They were invented from the observations, not taken
  from repository history; real evolution (Phase 5) may look different. New claims are written in
  the same style as the dataset, which favours text-similarity methods.
- **Small numbers.** 12 semantic and 4 dependency scenarios, 12 contradictions, 20 unanswerable
  questions. One item is 8% of the semantic set; report numerators and denominators.
- **Out-of-scope questions are only negative with respect to this dataset.** They were checked
  against all 153 claims by reading, not by an exhaustive search; a tangential observation may exist.
- **`unknown` items need a rubric.** For Q-PB-15 and Q-IMM-15 the dataset holds a negative finding
  plus an open question; "abstain" and "report the finding with its unknown status" should both be
  accepted, a flat yes/no should not.
- **Retrieval gold is minimal.** `gold_obs` lists the observations needed for the answer; other
  observations can be relevant (e.g. IMM-037 for Q-IMM-08). Use recall of `gold_obs`, and do not
  count extra related hits as errors without looking.
- **Paraphrases are still by an LLM** that had just read the observations; they avoid the
  observation's key terms but are probably closer to them than real user questions would be.
- **Discovery repos only.** Nothing here covers the six held-out repositories.
