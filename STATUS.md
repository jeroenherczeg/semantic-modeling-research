# Workstream status

Actual state at the end of the run. `done` = artifacts exist and were checked by the lead.

| # | Workstream | Phase | State | Output |
|---|---|---|---|---|
| 0 | Workspace, manifest (10 repos pinned), evidence envelope, validator | 0 | done | `repositories/manifest.json`, `observations/EVIDENCE_FORMAT.md`, `scripts/validate_observations.py` |
| A1–A4 | Discovery extraction: actual, pocketbase, temporal, immich (153 observations) | 1 | done | `observations/<repo>/` |
| L1 | Citation validation, preliminary taxonomy, model contract | 1b | done | `results/observation-validation.json`, `results/phase1-preliminary-taxonomy.md`, `evaluations/INTERFACE.md` |
| V1, V2 | Independent support checks (48 discovery + 36 held-out observations) | 1b / 4 | done | `evaluations/support-check/` |
| B1–B3 | Three competing prototypes, frozen at tag `freeze-v1` | 2 | done | `models/{natural-language,structured,hybrid}/` |
| E1, E2 | Model-blind fixtures, discovery and held-out | 3 / 4 | done | `evaluations/fixtures/`, `evaluations/fixtures_heldout/` |
| H | Harness, control retrieval, evolution replay | 3 | done | `evaluations/harness.py`, `evaluations/control_retrieval.py`, `evaluations/evolution_replay.py`, `results/` |
| X | Outside encoders: 105 blind edits per model; 90 held-out observations per model | 3 / 4 | done | `evaluations/encoded/<model>/` |
| J | Blind judging: fact preservation, scenario projection, question answering and grading | 3 / 4 | done | `evaluations/judging/`, `evaluations/judging_heldout/` |
| A5–A10 | Held-out extraction: calcom, outline, medusa, redis, fastapi, sentry (230 observations) | 4 | done | `observations/<repo>/` |
| D1 | Versioning research, neutral revision store, two real changes and one real bug fix | 5 | done | `experiments/versioning/` |
| C1 | Adversarial review (147 scripted cases, 91 findings) | 6 | done | `evaluations/adversarial/` |
| S | Synthesis, reports 01–08 | 7 | done | `reports/` |

## Not done / deliberately out of scope
- Conflict detection and seeded contradictions on held-out repositories (discovery only).
- Held-out encoding covers a random sample of 90 of the 230 held-out observations (15 per repository).
- No post-held-out schema revision, so there are no post-revision results.
- No LLM at runtime in any prototype; LLM-assisted conflict review and LLM-generated views were not tested.
- No human review of observations, fixtures, encodings or verdicts.
- No upstream code or test was executed; verification evidence in the versioning replay is simulated.
- Authoring time was not measured.

## Setup notes and incidents
- `calcom/cal.com` resolves to `calcom/cal.diy` on GitHub (renamed; redirect followed, recorded in manifest).
- `pocketbase/pocketbase` is flagged archived on GitHub at capture time.
- Clones are depth-1 at the pinned SHA; the versioning researcher used its own blobless clones (git-ignored).
- The agent harness blocked several subagent `.md` writes; those reports were saved by the lead from the agents' final messages (`scripts/save_agent_report.py`) and are marked.
- Agents shared one scratch directory: the Redis researcher executed the FastAPI researcher's generator script once; one encoder deleted two temporary stores it did not own. Affected outputs were re-validated and are intact.

## Experiment 2 (controlled language) — done
All nine phases run; see `experiments/controlled-language/methodology.md` for what was executed, deviations and what was not measured (generated-view fidelity for B–D, merge-based tests, human validation, authoring time, scale).
