# 01 — Repository findings

Status: **completed experiment** (Phases 1 and 4 extraction). Ten repositories, one independent researcher agent each,
one bounded functional area each. Nothing upstream was built or run; every claim rests on reading source at a pinned commit.

## Totals

| Measure | Value |
|---|---|
| Observations | 383 (discovery 153, held-out 230) |
| Evidence entries | 1,498 |
| Quotes found verbatim at the cited lines of the pinned commit | 1,498 / 1,498 |
| Epistemic class | explicit 289, inferred 70, unknown 24 |
| Intent | intended 268, observed in implementation only 69, unclear 46 |
| Observations recording a conflict between sources | 78 |
| Observations resting on code/comments/config only | 67 |

Citation existence is machine-checked (`scripts/validate_observations.py`). Whether the citation *supports* the claim was
checked separately by two independent verifier agents on random samples:

| Sample | Fully supported | Partially (one clause over-claimed) | Unsupported |
|---|---|---|---|
| Discovery, 48 of 142 non-unknown | 44 | 4 | 0 |
| Held-out, 36 of 217 non-unknown | 31 | 5 | 0 |
| **Combined, 84** | **75 (89.3%)** | **9** | **0** |

Strict evidence precision is therefore **89.3% (75/84)**, below the 95% target. No core claim was fabricated or
contradicted. The misses are: universal scope words asserted without reading the code that creates an exception,
enumerations presented as complete, a best-effort mitigation restated as a guarantee, and caveats the researcher wrote
in `uncertainty` but left out of the claim. Telling the held-out researchers to back every "only/never/always" removed
the first kind and not the others (discovery 91.7%, held-out 86.1%; the difference is within sampling noise at these sizes).
The single-valued `intent` label was wrong on 5 of 48 discovery observations because one claim mixed a documented core with a code-only clause.

## Per repository

| Repository | SHA (12) | Area | Obs. | Explicit / inferred / unknown | Intended / observed / unclear | Cite a test | Cite docs | Code-only | Source conflicts |
|---|---|---|---|---|---|---|---|---|---|
| actualbudget/actual | `20b629eb05a7` | Envelope-budget month arithmetic | 38 | 25 / 10 / 3 | 17 / 11 / 10 | 16 | 17 | 8 | 11 |
| pocketbase/pocketbase | `7f2773ec234b` | Record authentication (password, OTP, MFA, tokens) | 37 | 28 / 6 / 3 | 26 / 8 / 3 | 25 | 0 | 10 | 5 |
| temporalio/temporal | `63bf531f6fd5` | Workflow Update lifecycle | 40 | 36 / 2 / 2 | 35 / 1 / 4 | 25 | 31 | 2 | 11 |
| immich-app/immich | `b7f4c807a1bd` | Asset trash / delete / restore lifecycle | 38 | 19 / 16 / 3 | 20 / 11 / 7 | 25 | 8 | 8 | 8 |
| calcom/cal.com | `ae027bb70e69` | Public slot availability computation | 40 | 33 / 5 / 2 | 27 / 9 / 4 | 29 | 5 | 8 | 9 |
| outline/outline | `832c90ee0cf6` | Document lifecycle and its policies | 37 | 30 / 5 / 2 | 29 / 3 / 5 | 30 | 1 | 7 | 2 |
| medusajs/medusa | `3408788c4e86` | Cart completion to order placement | 38 | 26 / 9 / 3 | 24 / 9 / 5 | 23 | 13 | 9 | 9 |
| redis/redis | `fdd2e133f95e` | Whole-key expiration semantics | 38 | 32 / 4 / 2 | 29 / 7 / 2 | 29 | 6 | 6 | 8 |
| fastapi/fastapi | `37949d8ed5ff` | Dependency-injection lifecycle | 40 | 32 / 6 / 2 | 34 / 4 / 2 | 30 | 24 | 3 | 4 |
| getsentry/sentry | `4a2b66ded465` | Issue status lifecycle | 37 | 28 / 7 / 2 | 27 / 6 / 4 | 29 | 5 | 6 | 11 |

Full SHAs are in `repositories/manifest.json`. Each researcher's own report is `observations/<repo>/report.md`.

## What each repository contributed

**Actual Budget.** Derived-value formulas and month-to-month recurrences; a conservation property stated nowhere that emerges
from two formulas reading the same flag (ACT-001/003); "forever" implemented as a finite fan-out over existing months (ACT-011/015);
zero meaning "absent" (ACT-006/010); rules that exist only as a missing guard (ACT-005/019/033); one field with two meanings (ACT-007).
Evidence: the core carryover arithmetic has docs and code but no direct test (ACT-038). Coverage of the bounded area, by the researcher's estimate: 70–80%.

**PocketBase.** Emergent cascade across four hooks asserted only by a test (PB-013); side effects that happen regardless of the
overall outcome (PB-010/012); indistinguishability requirements over pairs of executions (PB-002/007/015); authorization by
composition and by absence (PB-019). No public API documentation is in the repository, so intent rests on tests, comments and changelogs. Coverage estimate: 70–80%.

**Temporal.** An 11-state machine with provisional states; an abort-reason by state matrix where the same trigger yields a
retryable error, a non-retryable error, a success at a lower stage, a server-made failure, or nothing (TMP-013..018); two racing
timeouts (TMP-011); scoped idempotency and deliberate non-durability (TMP-003..006/020); a negative requirement with tested exceptions (TMP-001/029/037).
Best-documented of the ten (architecture document), hence 36/40 explicit and a clean support check. Coverage estimate: 65–75%.

**Immich.** "Trashed" is three different predicates (IMM-008/011/014/019/032); retention is an interval bounded by five settings and a lock, not a number (IMM-015..018);
a documented rule that only holds as the combination of client, server and scheduler (IMM-020); success reported before or without the effect (IMM-002/010/013/021);
tests whose titles contradict their assertions (IMM-014/034). 42% of observations are inferred from code. Coverage estimate not stated as a single number.

**Cal.com.** Viewer-dependent results: slots are aligned in the booker's time zone and reservations keyed by an anonymous cookie (CAL-004/016/029);
behavior emergent from step order (CAL-009 vs 016); a limit defined over the availability it filters (CAL-030); tests that pin "known sub-optimal" behavior (CAL-008/031/033);
a feature gate hard-wired off while tests expect the feature (CAL-040). GitHub serves the repository as `calcom/cal.diy`. Coverage estimate: 55–65%.

**Outline.** Inverses that are not inverses: unarchive is recursive, un-delete is not (OUT-025); an ambient default query scope leaking into cascades (OUT-002/012/019/026);
irreversibility for one actor class that follows from four policies jointly (OUT-021); a condition present in about ten rules that always returns true (OUT-037);
request-shape-dependent authorization (OUT-015). No product documentation in the repository. Coverage estimate: 60–70%.

**Medusa.** Conditional idempotency decided by step position (MED-001/002); rules enforced by create-then-undo, where the requirement is absence of residue (MED-020/024);
cross-execution compensation involving money (MED-031..033); an explicitly documented non-invariant (MED-011); failure returned as HTTP 200 with a tagged body (MED-028).
Orchestrator semantics were not read, leaving three unknowns. Coverage estimate: 75–80% of the workflow.

**Redis.** Logical versus physical expiry (RED-001/015/033/035); no upper bound on reclamation, only "eventually" (RED-020/022, recorded unknown);
three different "already past" comparisons on two clocks (RED-002); answers that depend on role and caller identity (RED-016/017);
command rewriting in the replication stream and an option matrix the command spec declares differently from the code (RED-006/014/029). Coverage estimate: 60–70%.

**FastAPI.** Version-indexed truth: teardown timing changed in 0.106, was reverted in 0.118 and became selectable in 0.121 (FA-029);
outcome that depends on the observer, client 200 with a server-side error versus client 503 (FA-026/027); an identity rule the docs leave undefined (FA-003..007);
one mechanism with two binding times (FA-016/020); a documented non-guarantee whose outcome is non-termination (FA-041). Behavior partly delegated to other libraries. Coverage estimate: 65–75%.

**Sentry.** One rule realized three ways that disagree in corner cases (SEN-018/019/035); guarded transitions where only the winner emits side effects (SEN-017/026);
emergent states from composing reasonable rules (SEN-010/034, code-only, not executed); anchors that depend on versioning scheme, a feature flag and evaluation time (SEN-023/027);
UI text contradicting the comparison in code (SEN-015). No product documentation in the repository. Coverage estimate: 65–75%.

## Limitations that apply to all ten

- One LLM researcher per repository, one pass, static reading only. Inferred observations were not executed.
- One bounded area per repository: 37–40 observations cover, by the researchers' own estimates, 55–80% of the area and a small fraction of each system.
  Nothing here supports a claim about whole-system coverage.
- Extraction, verification and judging use the same model family. Independent ground truth is approximated by source grounding and cross-agent checks; no human reviewed the observations.
- Process incident: agents shared a scratch directory. The Redis researcher once executed the FastAPI researcher's generator script and saw four lines of it.
  Both output files were re-validated afterwards and are intact (FastAPI 129/129, Redis 160/160 quotes exact).
- Several subagent report files were blocked by the agent harness; those reports were saved by the lead from the researchers' final messages and are marked as such.
