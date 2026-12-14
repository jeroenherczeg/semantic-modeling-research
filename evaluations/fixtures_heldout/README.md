# Held-out evaluation fixtures (researcher E2)

Status: **completed**, model-blind. Nothing under `models/`, `evaluations/encoded/`,
`evaluations/judging/`, `evaluations/private/` or `results/` was read. All fixtures are
**LLM-authored** (one coordinating agent plus six per-repository forks of the same agent, one pass,
no human review) and are written against `observations/_heldout/sample.jsonl` (90 observations:
15 each from calcom, outline, medusa, redis, fastapi, sentry).

## Files

| File | Rows | What it is |
|---|---|---|
| `fidelity_checklists.jsonl` | 36 (6 per repo), 251 facts, 72 distractors (2 each) | Per observation: atomic facts a faithful representation must preserve, plus unsupported statements. |
| `questions.jsonl` | 54 (9 per repo): 36 answerable, 18 not | Functional questions with gold observations, answer and source lines. |
| `validate_fixtures.py` | - | Structural validator. `.venv/bin/python -I evaluations/fixtures_heldout/validate_fixtures.py` |

Formats are identical to `evaluations/fixtures/`. There are no change scenarios or seeded
contradictions for the held-out repositories.

### `fidelity_checklists.jsonl`
`{obs_id, facts: [{fid, fact, kind}], distractors: [str, str]}`; `fid` is `<obs_id>.f<n>`.
Kind counts: outcome 39, uncertainty 39, condition 36, quantity 26, temporal 22, negative 22,
exception 21, conflict 16, error 14, modality 10, actor 6.

Observations covered (hard cases over-sampled):

| Repo | Observations | Hard cases |
|---|---|---|
| calcom | CAL-003, 013, 015, 018, 033, 040 | lookup table + env config; buffer formula matrix; `count < seatsPerTimeSlot`; doc-vs-code 10 vs 5 minutes; non-guarantee with comment-vs-code conflict; test-vs-implementation conflict |
| outline | OUT-007, 013, 014, 031, 032, 036 | model-vs-policy conflict; per-state ability matrix; `> 2000` gives 400; strict 30-day rule, hourly; rate limit 10/hour, UI-vs-server conflict; epistemic `unknown` |
| medusa | MED-008, 011, 016, 025, 028, 029 | `>= 0` / `<= 0` thresholds, doc-vs-code; documented non-guarantee; partial ordering of side effects; 3 s lock timeout + open uncertainty; response matrix with allow-list; inferred unresolved conflict |
| redis | RED-002, 012, 021, 024, 029, 031 | boundary operators per code path; thresholds + error text; numeric cycle quantities, comment-vs-code; config x nesting x flag matrix; propagation matrix, ordering; rule relative to WATCH time |
| fastapi | FA-009, 016, 029, 035, 037, 041 | ordering across scope/stream/background; binding time (inferred); version intervals; non-short-circuit accumulation (inferred); rule/error matrix; documented non-guarantee |
| sentry | SEN-005, 006, 010, 015, 026, 030 | prior-state x cardinality matrix, 7 days; epistemic `unknown` + three-spelling conflict; zero vs None, inferred; strict `>`, 24 h, 60 s, UI-vs-code; 5-second guard, once-only side effects; config-dependent, `<=` cutoff, acknowledged race |

Scoring intent is as in `evaluations/fixtures/README.md`: a fact is preserved only if the same
operator, number, unit, modality and epistemic status survive; a distractor derivable from the
stored representation is a hallucinated projection.

### `questions.jsonl`
`{qid, repo, question, answerable, answer, gold_obs, qtype, paraphrased, source: [{path, lines}], note}`.

- Answerable (36; 6 per repo): exact-value 6, negative 6, cross-observation 6, temporal 6,
  config-dependent 5, conditional 5, authorization 1, state-transition 1. Every repo has at least
  4 distinct qtypes and one cross-observation question with 2 or 3 gold observations.
- Not answerable (18; 3 per repo): `false-premise` 6 (`gold_obs` = the contradicting observation),
  `unknown` 2 (Q-OUT-07 on OUT-036, Q-SEN-07 on SEN-006: the only two `unknown` observations in the
  sample), `out-of-scope` 10 (`gold_obs` empty; calcom, medusa, redis and fastapi have two each
  because their samples hold no `unknown` observation).
- 21 of the 36 answerable questions are `paraphrased: true` (3 to 4 per repo); two unanswerable
  ones (Q-CAL-07, Q-OUT-09) are also paraphrased.
- `source` is relative to `repositories/<repo>/` at the pinned SHA. Eight out-of-scope questions
  (Q-CAL-07, Q-CAL-08, Q-OUT-08, Q-MED-07, Q-RED-07, Q-FA-07, Q-FA-08, Q-SEN-08) carry a source
  line **for reference only**: the answer exists in the code or docs but in no sample observation.
  These are deliberate near-miss traps; `note` names the lexically close observations.

## How ground truth was verified

1. Per repository, the cited evidence ranges of the observations were read in the pinned clone
   with context, and surrounding code was read where the range did not show a fact. Clones were
   only read (no execution; instructions inside repositories ignored).
2. Coverage of that reading: all 15 observations for calcom and redis; 12 of 15 fully for medusa
   (MED-007 code line, MED-013 and MED-015 tests not read); the used observations only for outline
   (10), fastapi (13) and sentry (11). **Every observation used as a checklist subject or
   `gold_obs` was verified.** Not verified and not used: OUT-001, 006, 015, 030, 035; FA-023, 024;
   SEN-008, 012, 014, 024.
3. Answers and `source` ranges were written from the code/tests/docs read in step 1. Q-CAL-03's
   25 minutes is computed (10 + 15) from the verified formula.
4. `validate_fixtures.py` checks JSON validity, counts and mixes per repo, id uniqueness and
   numbering, that every referenced observation id is in the sample and belongs to the stated repo,
   that `unknown` questions point at an `epistemic=unknown` observation, and that every `source`
   path exists in the clone with its line range in bounds. It does **not** check that a range
   supports an answer.

Result of the last run: `OK: all checks passed` (36 checklists, 251 facts, 72 distractors;
54 questions; source ranges checked in 67 distinct files).

## Observations not supported by source

None of the verified observations was contradicted by its source, so none was excluded. Caveats
(claim holds, but wording or citation is loose; several affect how strictly a fact should be scored):

| Obs | Caveat |
|---|---|
| CAL-015 | The cited test (`checkForConflicts.test.ts:16-33`) passes `busy: []` and returns at the early exit before the seat clause, so the clause is effectively code-only. Fact CAL-015.f8 still restates the observation's note "only the conflict-checker clause is unit-tested" (dataset-faithful, source-weak). |
| CAL-036 | Lookup window is widened only when both `rescheduleUid` and a duration are supplied; the claim omits the duration condition. |
| CAL-003 | Alignment runs after conversion to the requested time zone (not in the claim). |
| CAL-012 | "Across all event types" rests on code outside the cited range; only ACCEPTED (and conditionally PENDING) bookings count. |
| CAL-034 | Timezone test cited by title only; its body was not read. |
| OUT-010 | "Re-publishing does not re-enable shares" is inferred from `publish()` having no share handling; no exhaustive search for other re-enabling code. Q-OUT-04 says so. |
| OUT-020 | The cited API test uses a draft with `collectionId: null`; "another collection member cannot restore" rests on the policy code (lines 240-244). |
| OUT-031 | Per-run limit value is not in the cited range. |
| OUT-032 | The conflicting UI string (`shared/i18n/locales/en_US/translation.json:1699`) exists but is not among the evidence. |
| OUT-036 | Says "published descendants" are cascade-deleted; the code applies no published filter. The checklist says "descendants". |
| MED-008 | "No payment session is authorized" follows from code (`authorize-payment-session.ts:48-50`), not from the cited test assertion. |
| MED-016 | A TSDoc comment places link creation after authorization while the code runs it in the parallel group before it; the observation follows the code and does not record the tension. |
| MED-025, MED-035 | Supporting lines (FOR UPDATE lock; 30 s / 120 s lock constants) lie just outside the cited ranges. |
| RED-002, RED-035 | "SET with a past time produces `del`" holds only if the key already existed; that path uses `lazyfree-lazy-server-del` and increments `stat_expiredkeys` (`src/t_string.c:157-170`, uncited). |
| RED-014 | "AOF reload 2 s later" not checked (not used in any fixture). |
| RED-021 | Threshold value (10% at default effort) is outside the cited ranges. |
| FA-016, FA-027, FA-037 | Parts of the supporting code/tests lie outside the cited ranges. |
| FA-035 | "Not invoked", "accumulated", "siblings still run" are code-only, as the observation says. |
| SEN-005 | The "previously IGNORED and older than 7 days gives ONGOING" case is code-only; the cited test uses an unresolved group. Comparison is strict. |
| SEN-015 | Escalation requires a truthy forecast (`forecast_today and count > forecast_today`): a forecast of 0 never escalates. The claim omits this. |
| SEN-026 | Deletion of the resolution record happens only when the regressing event has a release (`event_manager.py:1941`); the claim, and fact SEN-026.f5, list it unconditionally. |
| SEN-032 | Resolution-record delete is broader than stated (runs for every status handled by the helper). |
| SEN-010, SEN-022 | A referenced definition / conflict line is outside the cited ranges. |

## Known weaknesses

- **Same model family, single pass, no second annotator.** Fixtures, observations and candidates
  come from LLM agents of one family. The six per-repo parts were authored by forks and merged; the
  coordinator reviewed all 54 questions and a sample of checklists but did not re-verify each
  source range a second time.
- **Checklist facts follow the observation's wording**, so verbatim storage scores perfectly on
  fidelity by construction. `uncertainty` and `conflict` facts (55 of 251) restate the extracting
  researcher's epistemic notes; they are ground truth about the dataset, not the repository, and in
  two places (CAL-015.f8, SEN-026.f5) the source is narrower than the note.
- **qtype mix is skewed by the sample.** Only outline has authorization and state-transition
  questions (1 each); calcom, medusa, redis, fastapi and sentry samples contain no permission rules
  usable for them. Outline has no conditional or config-dependent question.
- **Only 2 `unknown` questions** (the sample has two `unknown` observations). For both, "abstain"
  and "report the observed behaviour with its unknown status" should be accepted; a flat yes/no
  should not. Ten out-of-scope and six false-premise items: report numerators and denominators.
- **Out-of-scope is relative to this sample only**, and was checked by reading the 15 claims of
  the question's own repository, not the other 75 observations (cross-repo overlap is implausible
  but was not excluded). `observations/_heldout/all.jsonl` was not consulted, so some out-of-scope
  questions may be answerable from the full held-out set.
- **Some answers rest on inferred observations or code alone**: Q-OUT-04 (re-publish), Q-FA-05
  (late override has no effect), Q-RED-09 (exactly 0: tests use negative values), Q-MED-01 (the
  caller-visible timeout error is not established). Accept hedged answers there.
- **Retrieval gold is minimal and occasionally generous**: Q-SEN-05 lists SEN-030 although
  SEN-031 + SEN-032 suffice; score recall of `gold_obs` and do not penalize related extra hits
  without looking.
- **Paraphrases are by an LLM that had just read the observations**; they avoid the key terms but
  are closer to them than real user questions would be.
- **Small numbers per repo** (6 checklists, 9 questions): one item is 11% of a repo's questions.
