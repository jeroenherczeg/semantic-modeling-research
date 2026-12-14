# Temporal — extraction report (researcher A-temporal)

Repo `temporalio/temporal` @ `63bf531f6fd547cdcfbccb3eb21e4ef2ebf4cc60`. Status: **completed** (40 observations, 192 evidence entries; validator: 192 exact / 0 near / 0 missing).

(Saved by the research lead from the researcher's final message; the agent harness blocked the subagent from writing report files.)

## Area chosen and why
**Workflow Update**: the history service `service/history/workflow/update` package, the `updateworkflow` and `pollupdate` API handlers, Update handling in `RespondWorkflowTaskCompleted`, and frontend request preparation.

It is bounded (one package plus three handlers) and has all three source kinds: a 494-line architecture doc, unit tests, and a 6k-line functional suite. It is dense in behavior that is not "the system shall…": an 11-state machine with provisional states, an abort-reason × state matrix, deliberate non-durability, idempotency keys, soft vs hard timeouts, and documented races.

## Boundaries
- **Covered:** admission, dedup, state machine, waiting and timeouts, abort matrix, limits and continue-as-new suggestion, delivery ordering, speculative-task scheduling as seen from Update, unprocessed-Update rejection, resurrection, registry lifecycle, frontend validation and feature flags.
- **Skimmed only:** completion callbacks (TMP-035); reset/reapply (TMP-037, doc-only).
- **Excluded:** Update-with-Start, speculative workflow task internals (persist-or-discard, stale-token checks), Nexus serialization context, links, replication, metrics, workflow-heartbeat notification, SDK behavior, generic RPC retry policies.

## Kinds of behavior found
- State machine with two-phase commit/rollback transitions (TMP-008 to TMP-010).
- Decision matrices: abort reason × state → error vs failure outcome (TMP-013 to TMP-018).
- Guarantees and non-guarantees: no durability before acceptance, idempotency by Update ID but not for rejections, at-least-once across continue-as-new (TMP-003 to TMP-006, TMP-020).
- Negative requirements: no history trace on reject; Updates never block completion (TMP-001, TMP-019).
- Quantitative and dynamic-config behavior: three limits, continue-as-new threshold arithmetic, 20s soft timeout, 5s speculative timeout, workflow task attempt ≥ 3 (TMP-011, TMP-023 to TMP-026, TMP-029, TMP-030).
- Inference from silence: the server rejects on the worker's behalf (TMP-021).
- Obligations on other actors: client retry/poll protocol (TMP-012); locking discipline (TMP-036).

## Hardest cases to represent
1. **Abort matrix.** One trigger yields a transport error, an application failure payload, a success at a lower stage, or nothing, depending on state.
2. **Two racing timeouts.** One yields an error; the other yields a success that does not mean the requested stage was reached.
3. **Scoped idempotency.** Per-run, in-memory, absent for rejected Updates, defeated across continue-as-new.
4. **Rules with tested exceptions.** "No trace on reject" vs the 5s timeout path (TMP-029) and the reset path writing an Admitted event (TMP-037).
5. **Emergent guarantees.** "Caller will not notice" depends on retries in generic infrastructure (TMP-039, unknown).

## Evidence quality
- 36 explicit, 2 inferred, 2 unknown.
- 34 observations cite the docs, 35 cite code or config, and 27 cite at least one test.
- No doc and no test: TMP-030 (guard order) and TMP-040.
- Doc-only: TMP-012, TMP-020, TMP-037.
- Tests were read, never run. Test citations are assertions or test-case descriptions, so "the test passes" is assumed.

## Docs/code/test conflicts
- The doc names the retryable error `WorkflowUpdateAbortedErr`; code has `AbortedByServerErr` (TMP-013).
- The doc says `ErrWorkflowClosing` is never returned to the caller; a functional test asserts the caller receives it, and a code comment says the SDK retries (TMP-015).
- The doc's "Workflow Task Failure" section says the caller gets no error; another doc section and a test show `WorkflowNotReady` when the failure occurs inside `RespondWorkflowTaskCompleted` (TMP-016, TMP-017).
- The doc flowchart omits the paused, failing-task and closing admission guards (TMP-030).
- A unit subtest named "do not enforce in-flight update limit" does not actually exercise the bypass (TMP-022).

## Limitations
- Single pass by one LLM agent; no code executed.
- Claims about SDK/client behavior rest on server docs only.
- Call sites that abort Updates on terminate, timeout and reset were located but not read in depth.
- Guard precedence (TMP-030) is read off code order.

## Coverage estimate
Roughly 65–75% of the core Update lifecycle as bounded above. Every section of the architecture doc except "Persistence Method" maps to at least one observation, and all exported Registry and Update methods were read.

Counting the excluded neighbours (Update-with-Start, speculative task internals, callbacks, reset implementation), coverage of everything Update-related is nearer 35–45%. The functional suite has about 45 Update tests plus about 25 Update-with-Start cases; 16 of the Update tests were cited as evidence.
