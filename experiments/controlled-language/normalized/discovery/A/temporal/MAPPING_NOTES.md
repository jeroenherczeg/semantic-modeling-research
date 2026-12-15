# Mapping notes: temporal, team A (term mapper)

Glossary `discovery-v1`, `temporal.json` sha256 `4caaab2fb8ba157818cc13c3ed960587d1567092856312ab1e04e3633aae418b`,
rules `terminology-rules-v1`. Input: 214 statements written without a glossary. Output: `statements_C.jsonl`,
`mapping_report.json`.

Result: 975 term mentions: exact 472, alias 326, subtype 12, related 23, ambiguous 70, unmapped 72
(37 proposed concepts). 21 statements rewritten. 64 statements carry a `TERM-AMBIGUOUS` / `TERM-CONFLICTING`
entry in `ambiguities`; 26 carry `term_flags` (related, unmapped of a flag kind, two terms matched, repeated subtype).

## How it was done

Every (local concept, surface) pair of the normalizer (about 250) was decided by hand against the term definition and
the observation; the decisions are a table that a script applied (the script decides nothing). Entries the normalizer
had not tagged were added by hand-chosen statement lists or narrow patterns and are marked `added-by-mapper`.
Extra fields: `rev`, `local_concept` (the normalizer's id), `proposed_kind` on unmapped entries, `term_flags`.
`glossary_version` is `{"version", "sha256"}`.
`decisions` in the report = distinct (concept, mapping, note) triples that needed a justification + rewrite rules (210).
The variant A/B linter still passes on the rewritten text for pattern, modality and spans; it fails by design on
"concept id format" and "one concept per surface" (an overloaded word maps to several terms here).

## Where the glossary did not fit

1. **Listed aliases that fail the substitution test.** I did not label these `alias` (R7.1 over the literal reading of
   section 7 step 2); they are `related` and listed in `glossary_problems`:
   `UpdateInfo` -> MutableState (an UpdateInfo is one map entry); `after-commit callback` and `after-rollback callback`
   -> TwoPhaseTransition (two different steps on one term); `admission guards` -> Admission; `non-terminal` ->
   TerminalState (a negation); `registryClearedErr` -> AbortReasonRegistryCleared (an error vs an abort reason).
   Another mapper following step 2 literally will label all of these `alias`; expect disagreement here.
2. **Aliases that are narrower than the term**, kept as `alias` but reported: `sticky worker` -> Worker,
   `workflow completion command` -> Command.
3. **`Update request` is defined as the payload only.** TMP-005 uses it for incoming calls, TMP-038 for the Update being
   admitted. Surface equals the name, meaning does not: mapped `related`.
4. **`rejected Update` is an alias of WorkerRejection**, which decides an overloaded word in advance. TMP-004 and
   TMP-025 do not say whether Updates rejected on the worker's behalf are included. Mapped `alias` as the glossary
   says, with a note; the bare `rejection` in the same observations is `ambiguous`. That is inconsistent inside one
   observation and it is caused by the alias.
5. **`Rejected` has no candidate RejectionMessage**, and RejectionMessage has no alias `Rejection`, although TMP-008/022
   call the worker message "Rejection". "an Acceptance or Rejection" was rewritten to "an Acceptance or Rejection message".
6. **No operation terms for accept / complete / reject by the worker.** The glossary has states, stages, messages and
   events. "WHEN an Update is accepted and completed in the same Workflow Task" (TMP-010), "IF the Update has
   completed" (TMP-006), "(and not completed)" (TMP-022) can only be mapped `ambiguous` to the bare-word entries.
   This is the largest source of `ambiguous` mappings (27 of 70: Completed 19, Accepted 8).
7. **Ambiguous (undetermined) terms have no candidates**, so a statement can never select a reading:
   `InFlightUpdate` (even the defining statement 023.n3), `AlreadyAccepted` (8 statements, though TMP-014/015 use it
   consistently as the complement of the approved `PreAccepted`), `HeartbeatWorkflowTask`, `WorkflowPaused`,
   `MaxIdLength`, `CompletedFuture`.
8. **`aborted` is overloaded without a disambiguation entry**: alias of the operation Abort and the bare word of state
   Aborted. "aborted Update" (TMP-018) matched both; I chose the state because the observation equates them, and flagged it.
9. **State names are `X (state)` with no bare-word surface.** `Created`, `Sent`, `ProvisionallyAccepted` ... in a list of
   states match no surface literally. Mapped `exact` with a note. Only the declared overloaded words (Admitted,
   Accepted, Completed) were rewritten to `state Admitted` / `state Accepted` / `Completed (state)`.
10. **`completed Updates` is an alias of the quantity CompletedCount** and also a plain phrase in TMP-037.
11. **`Retry` lacks the Workflow-retry meaning** ("continue-as-new, retry, cron", TMP-015): unmapped `WorkflowRetry`.
12. **`InternalRetry` is conflicting**: every use gets an R7.2 ambiguity, also 015.n5, which reports exactly the doc side.
13. Missing surfaces: `SpeculativeWorkflowTaskScheduleToStartTimeout` (code identifier), `registry-cleared (Unavailable)
    error` for AbortedByServerErr, `history gRPC client in the frontend`, `execution`.
14. `workflow is closing` (alias of ClosedWithNewRun) is an error text; not used to link the quoted message.
15. ServerSoftTimeout: "The server-side soft timeout MUST be set by history.longPollExpirationInterval" (011.n3) maps
    both noun phrases to one term, so the statement is a tautology under the glossary (setting and its key are one term).

## Unmapped (37 proposals; full records in `mapping_report.json` -> `unmapped`)

Each record has proposed id, kind, definition from the observation, surfaces, sids and the nearest terms considered.
Flag kinds (must be clarified by a human): settings `CompletionCallbackLimit`, `RegistryLimit`.
Generic concepts with only specific terms in the glossary: `UpdateFuture`, `StateTransition`, `RetryableUpdateError`.
Parts of mutable state: `UpdateAdmissionInfo`, `UpdateAcceptanceInfo`, `UpdateCompletionInfo`.
Named in a definition but not a term: `WaitLifecycleStage`.
Others: `SoftTimeoutResponse`, `ContextError`, `InconsistentStateError`, `RejectionFailure`, `UpdateStateMachine`,
`NewRegistry`, `SequencingEventId`, `FailoverVersion`, `FirstRunId`, `WorkflowChain`, `ResetPoint`, `ResetEvent`,
`HistoryBranchReconciliation`, `PersistenceWrite`, `ServerMemory`, `NormalTaskQueue`, `StickyTaskQueue`,
`StableSortByAdmissionTime`, `WorkflowExecutionOptionsUpdatedEvent`, `UpdateRef`, `Uuid`, `FrontendRequestPreparation`,
`NonBlockingStatusRead`, `Effect`, `ExternallyObservableEffect`, `TotalUpdatesCapacity`, `InFlightSlot`, `WorkflowRetry`.
`Uuid` is arguably not a domain concept (R7.4); kept because the normalizer tagged it.

## Subtype and related

Subtype (12): in-registry / just-created / converted / Admitted-from-store Update -> Update; `ErrWorkflowClosing` ->
ResourceExhausted; `Workflow Task events` -> HistoryEvent (occurs in TMP-001 and TMP-029: should become a term).
`in-registry Update` occurs in TMP-002 and TMP-025 with slightly different surfaces (singular / plural) and probably
equals reading B of InFlightUpdate.
Related (23 mentions, 17 distinct): see `term_flags` in the statements.

## Rule gaps

- **Step 2 vs R7.1.** "Surface equals a listed alias" forces `alias` even when the alias is wrong. The rules do not say
  what a mapper does with a wrong alias. I chose `related` + problem report.
- **Inflection makes aliases collide with bare overloaded words**: `admit` (Admission) vs `Admitted`; `aborted`;
  `rejected Update`; `reapplied`. "is admitted" was read as the operation (verb), "admitted Updates" as the bare word.
  The rules ignore inflection for matching and so cannot tell these apart.
- **Finite verbs.** "the worker accepts", "rejecting an Update", "completes the Workflow Task" were left untagged unless
  a listed alias clause matched (`Update that the Workflow (worker) rejects`, `Update is refused`). Participles and
  nouns of overloaded words were tagged. This boundary is my own; R7.4 does not cover it.
- **Paraphrase of a name.** "closes without creating a new run" vs name `Closed without new run`: labelled `exact`
  (the statement repeats the definition's list). Strictly this is an unlisted paraphrase (`related`).
- **R7.3 and coordination.** "in state Sent or Admitted": is `Admitted` bare? I rewrote to "state Sent or state
  Admitted". "the reached stage is ADMITTED" was not rewritten (the qualifier is in the clause).
- **R7.3 and quotations.** Code comments and error texts quoted verbatim were not rewritten (015.n7).
- **Compound mentions.** One normalizer entry sometimes needs two terms ("accepted/outcome futures",
  "UpdateAccepted/UpdateCompleted pair", "UpdateWorkflowExecution caller"); I split them. Entry counts therefore differ
  from the input beyond the `added-by-mapper` entries.
- **"the System"** as subject was not linked to `workflow:Server`; the controlled language uses it as a fixed subject.
- **Where an ambiguity entry is "mandatory"** the same text is repeated in up to six sibling statements of one
  observation (e.g. "in flight" in TMP-005). The count of flagged statements overstates the number of open questions.
- `decisions` has no definition in the task; mine is stated above and in the report.

## Not tagged on purpose

"Update Rejected" event (001.n3, named only to deny it exists); generic "Update event(s)"; "fails"/"completes" inside
the parenthesis "(completes, fails, is terminated, times out)"; quoted error messages; "reset completedCount" (not a
Workflow Reset).
