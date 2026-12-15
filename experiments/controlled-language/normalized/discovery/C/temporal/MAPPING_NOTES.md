# Mapping notes — team C, repo temporal (glossary discovery-v1)

Input: `statements.jsonl` of team C's normalizer (222 statements, written without glossary). Output: `statements_C.jsonl`, `mapping_report.json`.
Glossary pin: `discovery-v1`, sha256 `4caaab2fb8ba157818cc13c3ed960587d1567092856312ab1e04e3633aae418b`. `glossary_version` is written as an object `{version, sha256}` (the task asked for both; FORMAT.md section 1 only names the hash).
Each term entry keeps the normalizer's id in `local_concept`; entries I added have no `local_concept` and a note starting with `added-by-mapper`.

## How the mapping was made
A script held my decisions (one per local concept and surface, plus per-statement overrides, additions, rewrites and ambiguities) and checked them mechanically: every surface occurs in `text`; every `exact`/`alias` surface is a listed surface of its term or carries a note saying why not; no `exact`/`alias` to an `ambiguous` term; every `ambiguous` mapping and every use of the conflicting term has a `[mapper]` entry in `ambiguities`. Nine mechanical additions were made by regular expression for unambiguous listed surfaces (retryable, registry is cleared, deduplicate, dynamic config, abort, deliver, resurrect, reapply, message); I read the resulting hits and excluded the false ones (error-message quotes, `deduplicated by request ID`, `message "..."` of an error). Everything else was decided by reading the statement, the observation where needed (21 of 40 observations re-read), and the definition.

`decisions` in the report (213) = distinct (surface, concept, mapping) triples that needed a note, plus the 20 rewrite edits. It is a proxy; the real number of separate judgments is lower because one policy often decided many triples.

## Policies I had to invent (rule gaps)
1. **What counts as "using the term's name" (R7.3).** State names are `X (state)`. No statement writes that. I read R7.3 narrowly, as the task text does: rewrite only a bare *overloaded* word for which a candidate was selected. So `Admitted`, `Accepted`, `Completed` (disambiguation entries) and `Aborted` (see glossary problems) were rewritten to the name form `Admitted (state)` etc.; `Sent`, `Created`, `Provisionally*` were left bare and mapped `exact` with a note. A strict reading of R7.3 ("text uses the term's name or an alias") would rewrite those too. This is the largest single source of possible disagreement with another mapper.
2. **Qualifier present but not adjacent.** `the state of the Update is Sent or Admitted` already says "state". I still rewrote (`... Sent or Admitted (state)`), so that every `exact`/`alias` surface is literally a listed surface. The result is ugly (`in state Created, Admitted (state), Accepted (state) or Completed (state)`) and arguably unnecessary. Where the text already had `state X` / `stage X` adjacent, nothing was rewritten.
3. **Verbs of overloaded words.** `the worker accepts`, `is rejected`, `completing`, `retry` are inflections of the bare words, so they are mentions of the disambiguation entries, but R7.3 and the task only speak of noun phrases. I added a term entry for the verb where it carries the condition or the obligation of the statement, selected a candidate when the subject or a qualifier decides (`the Workflow (worker) rejects` -> WorkerRejection; `the client SHOULD retry UpdateWorkflowExecution` -> CallerRetry; `retried inside the server` -> InternalRetry), mapped `ambiguous` otherwise, and never rewrote a verb. I did not tag every incidental verb (e.g. `recreate`, `is created`, `refuse` only where it is the main action). Another mapper will draw this line elsewhere.
4. **Narrowing the surface instead of rewriting.** `server-side soft timeout`, `Update request payload`, `NotFound error`, `reason RegistryCleared`: I set `surface` to the listed alias contained in the phrase and left the text alone.
5. **Words inside quoted error messages** ("workflow is closing", "workflow execution already completed", "UpdateId length exceeds limit.") were not linked, except where the whole quoted message is itself a listed alias (`workflow update was aborted`).
6. **Listed alias that is wrong for the mention.** Section 7 takes `alias` before anything else; R7.1 forbids a wrong mapping. Where the listed alias is merely of another kind (`rejected Update` on an outcome, `admission guards` on an operation, `reapplied Updates` on an operation, `registryClearedErr` on an abort reason) I followed the list and said so in the note. Where it changes the claim (`UpdateInfo` -> MutableState) I refused it and mapped `related`. The rules give no test for where that line is.
7. **Split and merged surfaces.** `UpdateAccepted/UpdateCompleted pair`, `accepted/outcome futures`, `UpdateWorkflowExecution caller`, `in-flight limits` were split into two entries.
8. **Non-domain words the normalizer had tagged** (`Go map iteration`) had to get a concept; they are `unmapped` with a note that the proposal should be rejected. `UUID` is `related` to Update ID.

## Where the glossary did not fit
See `glossary_problems` in `mapping_report.json` (16 entries with sids). The ones that changed results most:
- **Undetermined ambiguous terms cannot be resolved by any observation.** AlreadyAccepted, InFlightUpdate, HeartbeatWorkflowTask, CompletedFuture, WorkflowPaused, MaxIdLength have no candidates. 19 statements (20 mentions) are `ambiguous` only because of this, including TMP-023.n4, which *defines* in-flight.
- **Accepted / Completed have no candidate for the act.** TMP-010 ("accepted and completed in the same Workflow Task ... skipping state Accepted") cannot be mapped to any candidate: the state is explicitly excluded, the message is the worker's side only. 8 ambiguous mentions.
- **`rejected Update` vs `rejection`.** The first is an alias of WorkerRejection, the second belongs to the disambiguation entry. Inside TMP-004 one maps `alias`, the other `ambiguous`.
- **`aborted`** is an alias of the operation Abort while the state Aborted has no bare surface: a de facto overloaded word without disambiguation entry. I used capitalisation and predicate position to choose, which is a guess about the observation author's habits (2.1(5) weakness, section 12).
- **ServerSoftTimeout merges the key and the effective timeout**; TMP-011.n3 becomes a tautology. Same pattern, weaker: TwoPhaseTransition owning both callbacks.
- **UpdateRequest is defined as the payload**; `Update request(s)` in TMP-005 and TMP-038 means the API request / the Update. Mapped `related` although the surface equals the name.
- **Retry** lacks the candidate "workflow retry (new run)" (TMP-015) -> `new:temporal:workflow:WorkflowRetry`.
- **Alias collisions with ordinary words:** `reset` (reset a counter), `completed Updates` (the Updates, not the count), `closing` / `workflow is closing` (error message text), `workflow update was aborted` (prefix of another error's message).

## Things a human must look at
- All `ambiguous` mappings (58 mentions) and the 6 statements that use the conflicting term api:InternalRetry: each has a `[mapper]` line in `ambiguities`.
- All `related` mappings (51 mentions, table below).
- `subtype` narrowings that recur across observations and should probably be terms: `Update event(s)` (TMP-001, TMP-003), `Workflow Task events` (TMP-001, TMP-029), `in-registry Update(s)` (TMP-002, TMP-025).
- Two-term matches: lower-case `aborted` (Abort vs StateAborted), TMP-018.n2/n3; `in-flight limits` (count vs payload limit), TMP-026.n3; `soft timeout` and its key in TMP-011.n3.
- Unmapped mentions whose kind would be setting/constant/state/actor/permission: none in this repo (the 29 proposals are entities, attributes, outcomes, operations, events, a quantity); the outcome-like ones (`CauseBusyWorkflow`, `CauseConcurrentLimit`, `BadUpdateWorkflowExecutionMessage`, `ErrWorkflowClosing`, `ContextError`, `InconsistentStateError`, `RetryableUpdateError`) occur in definitions of existing terms and are the strongest candidates for minting.
- Not mapped at all, deliberately: the hypothetical `"Update Rejected" event` (TMP-001.n3; no such event exists, the statement says so), `cache eviction` / `shard movement` (TMP-003.n3), `cron` as a way of creating a new run (TMP-015), the retry policy/budget of the source note TMP-039.n5.

## Honest limits
- I did not re-read all 40 observations, only the 21 where a statement left a choice open.
- The verb policy (3) was applied by hand and is certainly not perfectly uniform across 222 statements.
- Proposals for `new:` ids are in `mapping_report.json` (`unmapped`, with kind and a definition taken from the observation); `nearest_terms` are named in the notes of the entries only where a near term exists.

## Table: related and subtype mappings

| mapping | surface | concept | statements |
|---|---|---|---|
| related | `"Update Admitted/Received" event` | `temporal:update:UpdateAdmittedEvent` | TMP-001.n2 (1) |
| related | `State transitions` | `temporal:update:TwoPhaseTransition` | TMP-009.n1 (1) |
| related | `UUID` | `temporal:update:UpdateId` | TMP-031.n2 (1) |
| related | `Update request` | `temporal:update:UpdateRequest` | TMP-038.n4, TMP-038.n5 (2) |
| related | `Update requests` | `temporal:update:UpdateRequest` | TMP-005.n1 (1) |
| related | `UpdateInfo` | `temporal:workflow:MutableState` | TMP-034.n1, TMP-034.n2, TMP-034.n3, TMP-034.n4 (4) |
| related | `WorkflowCompleted error` | `temporal:update:AbortReasonWorkflowCompleted` | TMP-038.n5 (1) |
| related | `WorkflowTaskStarted event ID` | `temporal:workflow:WorkflowTaskStartedEvent` | TMP-027.n2 (1) |
| related | `capacity` | `temporal:update:MaxTotalUpdates` | TMP-025.n6, TMP-025.n7 (2) |
| related | `completion-callback limits` | `temporal:workflow:CompletionCallback` | TMP-030.n2 (1) |
| related | `current reached status` | `temporal:api:LifecycleStage` | TMP-032.n3 (1) |
| related | `deadline` | `temporal:api:CallerDeadline` | TMP-029.n8 (1) |
| related | `delivery order` | `temporal:update:Delivery` | TMP-040.n1 (1) |
| related | `durable` | `temporal:update:DurableAdmission` | TMP-003.n1 (1) |
| related | `first run ID` | `temporal:workflow:FirstExecutionRunId` | TMP-007.n2 (1) |
| related | `in flight` | `temporal:update:InFlightUpdate` | TMP-005.n2, TMP-005.n3, TMP-005.n4, TMP-005.n5 ... (6) |
| related | `in-flight limits` | `temporal:update:MaxInFlightUpdatePayloads` | TMP-026.n3 (1) |
| related | `reason TOO_MANY_UPDATES` | `temporal:workflow:SuggestContinueAsNew` | TMP-026.n1 (1) |
| related | `registry limits` | `temporal:update:UpdateRegistry` | TMP-030.n2 (1) |
| related | `registry-cleared Unavailable error` | `temporal:update:AbortedByServerErr` | TMP-012.n6 (1) |
| related | `registry-cleared error` | `temporal:update:AbortedByServerErr` | TMP-016.n2 (1) |
| related | `rejection failure` | `temporal:update:WorkerRejection` | TMP-004.n4 (1) |
| related | `reset event` | `temporal:workflow:WorkflowReset` | TMP-037.n2 (1) |
| related | `reset point` | `temporal:workflow:WorkflowReset` | TMP-037.n1 (1) |
| related | `run boundary` | `temporal:workflow:WorkflowRun` | TMP-020.n4 (1) |
| related | `slot` | `temporal:update:MaxInFlightUpdates` | TMP-023.n5, TMP-023.n6 (2) |
| related | `soft-timeout response` | `temporal:api:ServerSoftTimeout` | TMP-012.n1, TMP-012.n2, TMP-012.n3, TMP-012.n4 ... (5) |
| related | `stable sort` | `temporal:update:Delivery` | TMP-027.n1, TMP-040.n3 (2) |
| related | `state transition` | `temporal:update:TwoPhaseTransition` | TMP-009.n2, TMP-009.n3, TMP-009.n4 (3) |
| related | `timestamp resolution collisions` | `temporal:update:AdmittedTime` | TMP-040.n9 (1) |
| related | `total` | `temporal:update:MaxTotalUpdates` | TMP-025.n4 (1) |
| related | `whole API` | `temporal:api:UpdateWorkflowExecution` | TMP-031.n9 (1) |
| related | `workflow chain` | `temporal:workflow:Workflow` | TMP-007.n2 (1) |
| subtype | `Admitted-from-store Updates` | `temporal:update:Update` | TMP-040.n5, TMP-040.n6, TMP-040.n7 (3) |
| subtype | `Update event` | `temporal:workflow:HistoryEvent` | TMP-001.n7 (1) |
| subtype | `Update events` | `temporal:workflow:HistoryEvent` | TMP-003.n5 (1) |
| subtype | `Workflow Task events` | `temporal:workflow:HistoryEvent` | TMP-001.n6, TMP-029.n9 (2) |
| subtype | `buffered callbacks` | `temporal:workflow:CompletionCallback` | TMP-035.n4 (1) |
| subtype | `in-registry Update` | `temporal:update:Update` | TMP-002.n2, TMP-002.n5 (2) |
| subtype | `in-registry Updates` | `temporal:update:Update` | TMP-025.n1 (1) |
| subtype | `old run` | `temporal:workflow:WorkflowRun` | TMP-020.n2 (1) |
| subtype | `ordinary Updates` | `temporal:update:Update` | TMP-040.n9 (1) |
| subtype | `original run` | `temporal:workflow:WorkflowRun` | TMP-037.n1 (1) |
| subtype | `outgoing message` | `temporal:update:Message` | TMP-040.n6 (1) |

## Table: proposals (unmapped)

| proposed id | kind | surfaces | statements | candidate definition (from the observation) |
|---|---|---|---|---|
| `new:temporal:api:CauseBusyWorkflow` | outcome | BUSY_WORKFLOW | 2 | ResourceExhausted cause BUSY_WORKFLOW (TMP-015, TMP-035). |
| `new:temporal:api:CauseConcurrentLimit` | outcome | CONCURRENT_LIMIT | 2 | ResourceExhausted cause CONCURRENT_LIMIT (TMP-023, TMP-024). |
| `new:temporal:api:ContextError` | outcome | context error | 1 | The error of the caller's own context (deadline exceeded or cancelled) with which the call fails (TMP-011). |
| `new:temporal:api:ErrWorkflowClosing` | outcome | ErrWorkflowClosing | 2 | The error value ErrWorkflowClosing that, per the doc, is retried internally and not returned to the API caller (TMP-015). |
| `new:temporal:api:InconsistentStateError` | outcome | inconsistent-state error | 1 | The error with which the request fails when a normal task results although a speculative one was requested (TMP-028). |
| `new:temporal:api:RequestInput` | attribute | input | 1 | Request field 'input' whose absence is an error (TMP-031). |
| `new:temporal:api:RequestInputName` | attribute | input name | 1 | Request field 'input name' whose absence is an error (TMP-031). |
| `new:temporal:api:RequestMeta` | attribute | meta | 1 | Request field 'meta' whose absence is an error (TMP-031). |
| `new:temporal:api:RetryableUpdateError` | outcome | retryable Update errors | 4 | Collective for the retryable Update errors: Unavailable 'workflow update was aborted' and ResourceExhausted 'workflow is closing' (TMP-039). |
| `new:temporal:api:UpdateRef` | attribute | UpdateRef | 1 | Response field UpdateRef that returns the (possibly server-generated) Update ID (TMP-031). |
| `new:temporal:update:Effect` | event | Effects | 1 | 'Effects' that must be applied immediately after a successful persistence write (TMP-009); the observation does not say what they are. Possibly the same as new:temporal:update:ObservableEffect. |
| `new:temporal:update:Future` | entity | both futures, futures, thread-safe futures | 3 | A future of an Update that waiters wait on; 'both futures' are the accepted future and the outcome/completed future (TMP-013, TMP-014, TMP-036). |
| `new:temporal:update:GoMapIteration` | entity | Go map iteration | 1 | Go map iteration (non-deterministic order) from which the slice of Updates is built before sorting (TMP-027, TMP-040). Implementation detail, not a domain concept: proposal should be rejected (R10.5d). |
| `new:temporal:update:ObservableEffect` | event | externally observable effect | 1 | The externally observable effect of a state transition: resolving the accepted/outcome futures and reaching the final state (TMP-009). Possibly the same as new:temporal:update:Effect. |
| `new:temporal:update:RequestSize` | quantity | size of the new request | 2 | Size of the new Update request added to the Registry size in the payload-limit check (TMP-024). |
| `new:temporal:update:SequencingEventId` | attribute | sequencing event ID | 1 | The sequencing event ID carried by every Update message on a Workflow Task; equals the WorkflowTaskStarted event ID minus one (TMP-027). |
| `new:temporal:update:UpdateStateMachine` | entity | Update state machine | 4 | The per-Update state machine that accepts worker messages only in specific states (TMP-008). |
| `new:temporal:update:WaitLifecycleStage` | operation | WaitLifecycleStage | 3 | The method WaitLifecycleStage, the only Update/Registry method that may run without the Workflow lock (TMP-036). |
| `new:temporal:workflow:BadUpdateWorkflowExecutionMessage` | outcome | BAD_UPDATE_WORKFLOW_EXECUTION_MESSAGE | 2 | Workflow Task failure cause BAD_UPDATE_WORKFLOW_EXECUTION_MESSAGE, used when a worker message is invalid for the Update's state or names an unknown Update (TMP-008, TMP-022). |
| `new:temporal:workflow:FailoverVersion` | attribute | recorded failover version | 1 | The failover version recorded with an Update Registry and compared with the mutable state's current version (TMP-033). |
| `new:temporal:workflow:HistoryBranchReconciliation` | operation | history branch reconciliation | 3 | History branch reconciliation, during which Updates are reapplied as after a Workflow Reset (TMP-037). |
| `new:temporal:workflow:NormalTaskQueue` | entity | normal task queue | 1 | The normal task queue to which a task is re-sent when the sticky worker is unavailable (TMP-029). |
| `new:temporal:workflow:PersistenceWrite` | operation | persistence write, successful persistence write | 3 | The persistence write whose success or failure decides commit or rollback of a provisional state (TMP-009). |
| `new:temporal:workflow:StickyTaskQueue` | entity | sticky task queues | 1 | A sticky task queue, on which the speculative schedule-to-start timeout also applies (TMP-029). |
| `new:temporal:workflow:UpdateAcceptanceInfo` | attribute | acceptance info | 3 | Acceptance info of an UpdateInfo record in mutable state (TMP-034). |
| `new:temporal:workflow:UpdateAdmissionInfo` | attribute | admission info | 2 | Admission info of an UpdateInfo record in mutable state (TMP-034). |
| `new:temporal:workflow:UpdateCompletionInfo` | attribute | completion info | 1 | Completion info of an UpdateInfo record in mutable state (TMP-034). |
| `new:temporal:workflow:WorkflowExecutionOptionsUpdatedEvent` | event | WorkflowExecutionOptionsUpdated event | 1 | History event WorkflowExecutionOptionsUpdated, written once per attached completion-callback request (TMP-035). |
| `new:temporal:workflow:WorkflowRetry` | operation | retry | 4 | Closing a run by creating a new run through workflow retry (listed next to continue-as-new and cron in TMP-015). |
