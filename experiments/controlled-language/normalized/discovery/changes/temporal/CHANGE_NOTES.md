# Change notes: repo `temporal`, discovery change set

Input: `input_changes.jsonl` (46 lines: 25 `add`, 21 `modify`, 0 `remove`). Each line was normalized on its own.
Outputs: `statements_B.jsonl` (step 1, no glossary), `statements_C.jsonl` (step 2, glossary `discovery-v1`,
`temporal.json` sha256 `4caaab2fb8ba157818cc13c3ed960587d1567092856312ab1e04e3633aae418b`).
Rules used as frozen: `FORMAT.md`, `rules/controlled-language.md`, `rules/atomicity.md`, `rules/ambiguity.md`,
`rules/NORMALIZER_GUIDE.md`; for step 2 also `rules/terminology.md`. Not read: `private/`, `evaluations/`,
`normalized/discovery/C/`, `models/`, `results/`, `reports/`, `observations/_heldout/`.

Order of work: `statements_B.jsonl` was written completely before `terminology.md` and the glossary were opened.
After step 2 the B file was regenerated once to correct a bookkeeping field (`change_record.not_carried_old_sids`
of the two TMP-030 changes: the old source note n6 was listed as retired instead of not carried). A diff confirmed
that no statement field changed in that regeneration.

## 1. Counts

| | |
|---|---|
| changes | 46 (25 add, 21 modify, 0 remove) |
| statements | 171 in each file (mean 3.7 per change, min 1, max 12); 129 distinct statement texts |
| statements of `add` changes | 49 (mean 2.0) |
| statements of `modify` changes | 122: 66 text unchanged from the accepted set, 34 modified, 22 added |
| accepted statements with no partner in the new claim (retired) | 14 |
| accepted statements not carried because they came from `uncertainty` / `conflicts` | 19 (over 11 changes) |
| normalizable | full 44, partial 2 (both TMP-021 changes, one `UNPATTERNED:` statement each) |
| patterns | conditional 56, ubiquitous 43, event 25, formula 16, state 14, invariant 6, ordering 6, definition 2, unpatterned 2, transition 1 |
| modalities | MUST 136, MUST NOT 26, MAY 2, CAN 2, DEFINITION 2, NONE 2, OBSERVED 1 |
| relations | refines 22, consequence-of 12, depends-on 7, part-of 6, alternative-of 5 |
| flags (step 1) | 103 assumptions, 85 ambiguities; 6 statements with an ambiguous segment `[[ ]]` |
| flags added in step 2 | 32 ambiguities (one per `ambiguous` mapping) |
| confidence | step 1: high 99, medium 70, low 2; step 2: high 86, medium 83, low 2 |
| verbatim coverage of `new_claim` | min 97 % per change (only connectors uncovered) |
| term mentions | step 1: 635 over 132 concepts (34 new concepts); step 2: 631 over 75 glossary terms and 35 proposed `new:` ids |

Flag codes (step 1): ambiguity BOUNDARY 4, ambiguity ELSE 9, ambiguity IMPLIED 14, ambiguity MODALITY 12, ambiguity QUANTIFIER 11, ambiguity REFERENT 8, ambiguity SCOPE 7, ambiguity SYNONYM 13, ambiguity TIME 7, assumption IMPLIED 40, assumption LIMITATION 1, assumption MODALITY 3, assumption REFERENT 49, assumption SYNONYM 8, assumption TIME 2.

Checks: the frozen `lint.py` cannot be run on these files (its sid pattern is `<obs_id>.n<k>` and it needs a source
observation per obs id; `add` changes have none). The build script therefore imports `classify`, `modality_of` and
`check_text` from `rules/lint.py` and repeats the other checks itself (spans are exact substrings of `new_claim`,
one modal keyword, clause order, pattern and modality computed from the text, relation targets, surfaces occur in the
text, one concept per surface). Result: 0 errors, 0 warnings in both files.

Extra fields. Every statement: `change_id`, `case_id`, `branch`, `op`, `status_basis`. First statement of each
change: `change_record` (`n_statements`, `normalizable`, `residual`, `dropped`, `decisions`, `decisions_breakdown`,
`notes`, `coverage`; for `modify` also `old_statements`, `retired_old_sids`, `not_carried_old_sids`,
`relations_not_carried`, `change_counts`). `modify` statements: `change` (`unchanged` / `modified` / `added`),
`aligned_old_sid`, and `supersedes` (sha256 of the old text) when modified. Step 2 adds `text_b`, `terms_b`,
`glossary_version`, `glossary_label`, per term `mapping` and `note`, and where it applies `proposed_kind`,
`glossary_definition_affected`, `text_change_reason`, `confidence_b`.

## 2. Statements per change

Columns: statements; for `modify` unchanged / modified / added against the accepted statements of the observation;
accepted sids retired (no partner in the new claim); accepted sids not carried (they came from `uncertainty` or
`conflicts`); judgment calls; step-2 mapping labels (ex exact, al alias, su subtype, re related, am ambiguous, un unmapped).

| change | op | n | unch / mod / add | retired | not carried | calls | mappings |
|---|---|---|---|---|---|---|---|
| K142.a.TMP-029 | modify | 10 | 9 / 1 / 0 |  |  | 7 | ex19 al5 re1 un2 |
| K125.b.TMP-037 | modify | 4 | 0 / 1 / 3 | n2, n3, n4, n5, n6 |  | 8 | ex6 al2 su2 un5 |
| K082.b.TMP-X16 | add | 2 |  |  |  | 9 | ex4 al3 su1 un3 |
| K082.a.TMP-011 | modify | 4 | 3 / 1 / 0 |  |  | 4 | ex1 al8 su1 un1 |
| K111.a.TMP-N56 | add | 1 |  |  |  | 1 | ex2 un2 |
| K148.b.TMP-X08 | add | 2 |  |  |  | 6 | ex2 al3 re1 |
| K157.b.TMP-024 | modify | 3 | 2 / 1 / 0 |  | n4, n5 | 3 | ex6 al4 su1 |
| K125.b.TMP-034 | modify | 6 | 1 / 1 / 4 | n2, n4 |  | 9 | ex10 al13 un5 |
| K041.a.TMP-N51 | add | 3 |  |  |  | 4 | ex2 al5 su1 |
| K165.a.TMP-021 | modify | 6 | 1 / 3 / 2 |  |  | 12 | ex28 al4 am1 |
| K053.a.TMP-N52 | add | 1 |  |  |  | 1 | ex3 un2 |
| K165.b.TMP-X14 | add | 2 |  |  |  | 4 | ex6 am2 un1 |
| K106.a.TMP-031 | modify | 11 | 9 / 1 / 1 |  | n11 | 11 | ex18 al8 am1 un11 |
| K106.b.TMP-X15 | add | 1 |  |  |  | 3 | ex2 al1 |
| K113.a.TMP-011 | modify | 4 | 3 / 1 / 0 |  |  | 4 | ex1 al8 su1 un1 |
| K157.a.TMP-023 | modify | 5 | 4 / 1 / 0 |  | n6, n7 | 5 | ex5 al3 am2 un2 |
| K062.b.TMP-025 | modify | 4 | 1 / 3 / 0 | n4, n6 | n7, n8, n9 | 5 | ex6 al3 am2 un1 |
| K027.a.TMP-023 | modify | 5 | 4 / 1 / 0 |  | n6, n7 | 5 | ex5 al3 am2 un2 |
| K023.a.TMP-021 | modify | 6 | 1 / 3 / 2 |  |  | 12 | ex28 al4 am1 |
| K085.a.TMP-X03 | add | 2 |  |  |  | 5 | ex8 un1 |
| K059.a.TMP-X12 | add | 1 |  |  |  | 3 | ex4 un1 |
| K027.b.TMP-N01 | add | 4 |  |  |  | 5 | ex6 al2 |
| K039.b.TMP-N03 | add | 1 |  |  |  | 4 | ex4 al1 |
| K062.a.TMP-N02 | add | 2 |  |  |  | 7 | ex2 al1 re1 un2 |
| K028.a.TMP-X11 | add | 2 |  |  |  | 3 | ex3 al1 re2 am2 un4 |
| K129.a.TMP-N55 | add | 2 |  |  |  | 2 | ex6 un1 |
| K015.a.TMP-030 | modify | 5 | 0 / 5 / 0 |  | n6 | 8 | ex18 al2 re1 un1 |
| K141.a.TMP-N54 | add | 1 |  |  |  | 1 | ex1 al3 un1 |
| K079.a.TMP-X01 | add | 1 |  |  |  | 6 | ex4 un2 |
| K142.b.TMP-031 | modify | 12 | 9 / 1 / 2 |  | n11 | 13 | ex20 al7 am1 un11 |
| K077.b.TMP-X05 | add | 2 |  |  |  | 5 | ex5 re2 |
| K102.a.TMP-X10 | add | 3 |  |  |  | 7 | ex6 su1 am4 un1 |
| K147.a.TMP-X09 | add | 1 |  |  |  | 6 | ex4 un2 |
| K125.a.TMP-015 | modify | 5 | 1 / 1 / 3 | n3 | n4, n5, n6, n7 | 7 | ex14 al9 am4 |
| K088.b.TMP-X06 | add | 2 |  |  |  | 9 | ex4 al3 su1 un3 |
| K039.a.TMP-027 | modify | 3 | 2 / 1 / 0 |  | n4 | 3 | ex5 al2 re1 un1 |
| K052.a.TMP-X02 | add | 3 |  |  |  | 6 | ex7 su1 am3 |
| K023.b.TMP-X07 | add | 2 |  |  |  | 5 | ex5 al2 su1 |
| K074.a.TMP-N53 | add | 3 |  |  |  | 7 | ex3 al3 am2 un1 |
| K113.b.TMP-011 | modify | 4 | 0 / 1 / 3 | n2, n3, n4 |  | 7 | ex3 al6 un2 |
| K015.b.TMP-X13 | add | 2 |  |  |  | 5 | ex5 re2 |
| K125.b.TMP-002 | modify | 5 | 4 / 0 / 1 | n5 |  | 6 | ex7 al3 am1 un1 |
| K156.a.TMP-X04 | add | 3 |  |  |  | 7 | ex7 al5 re2 am3 |
| K088.a.TMP-011 | modify | 4 | 3 / 1 / 0 |  |  | 4 | ex1 al8 su1 un1 |
| K077.a.TMP-030 | modify | 5 | 0 / 5 / 0 |  | n6 | 8 | ex18 al2 re1 un1 |
| K148.a.TMP-031 | modify | 11 | 9 / 1 / 1 |  | n11 | 11 | ex18 al8 am1 un11 |

Identical claims were given identical statements: TMP-021 (K165.a, K023.a), TMP-030 (K015.a, K077.a),
TMP-031 (K106.a, K148.a), TMP-X16 / TMP-X06. Claims that differ in one value share everything else:
TMP-011 (10s, 30s, 4s), TMP-023 (20, 50), TMP-X01 / TMP-X09, TMP-X05 / TMP-X13.

## 3. Mapping labels (step 2)

| label | mentions | share | distinct (statement text, surface) pairs | share |
|---|---|---|---|---|
| exact | 342 | 54.2 % | 255 | 54.1 % |
| alias | 145 | 23.0 % | 107 | 22.7 % |
| subtype | 12 | 1.9 % | 9 | 1.9 % |
| related | 14 | 2.2 % | 13 | 2.8 % |
| ambiguous | 32 | 5.1 % | 27 | 5.7 % |
| unmapped | 86 | 13.6 % | 60 | 12.7 % |
| total | 631 | | 471 | |

The first share is inflated by repetition: 27 of the 86 `unmapped` mentions are the IN clause
`frontend request preparation`, repeated in every statement of the three TMP-031 changes.

- **ambiguous** (32): 'accepted' -> `update:Accepted` (11); 'max ID length' -> `api:MaxIdLength` (3); 'rejection' -> `update:Rejected` (3); 'admitted Update' -> `update:Admitted` (3); 'Update already accepted' -> `update:AlreadyAccepted` (3); 'Workflow Task failure' -> `workflow:WorkflowTaskFailure` (3); 'heartbeat Workflow Task' -> `workflow:HeartbeatWorkflowTask` (2); 'in-flight' -> `update:InFlightUpdate` (2); 'server-generated failure' -> `update:Failed` (1); 'Updates already accepted' -> `update:AlreadyAccepted` (1).
- **related** (14): 'Update request' -> `update:UpdateRequest` (6); 'completion-callback limits' -> `workflow:CompletionCallback` (2); 'aborted entry' -> `update:StateAborted` (2); 'Workflow Task events' -> `workflow:WorkflowTask` (1); 'ADMITTED response' -> `api:StageAdmitted` (1); 'Update requests' -> `update:UpdateRequest` (1); 'WorkflowTaskStarted event ID' -> `workflow:WorkflowTaskStartedEvent` (1).
- **subtype** (12): 'most advanced stage reached' -> `api:LifecycleStage` (3); 'original run' -> `workflow:WorkflowRun` (2); 'replacement Workflow Task' -> `workflow:WorkflowTask` (2); 'completion command' -> `workflow:Command` (2); 'just-created Update' -> `update:Update` (1); 'concurrent Update' -> `update:Update` (1); 'ordinary (non-heartbeat) Workflow Task' -> `workflow:WorkflowTask` (1).

Text changed in step 2 (R7.3, bare overloaded word where a candidate is selected), 6 statements, 5 distinct:
`(Created, Admitted, Accepted and Completed Updates ...)` -> `(Updates in state Created, state Admitted, state Accepted and state Completed ...)` (TMP-021 n6, twice);
`an Accepted Update` -> `an Update in state Accepted` (TMP-034 n1, n2); `FROM Aborted TO Admitted` -> `FROM state Aborted TO state Admitted` (TMP-X04 n2);
`rejection` -> `worker rejection` (TMP-N02 n1). Pattern and modality did not change. The original is in `text_b`.

### Proposals for mentions the glossary lacks (35 `new:` ids)

| proposed id | kind | surfaces | obs | mentions | candidate definition (from the claim only) |
|---|---|---|---|---|---|
| `new:temporal:api:FrontendRequestPreparation` | operation | frontend request preparation | TMP-031 | 27 | The frontend step that validates and defaults an UpdateWorkflowExecution request. |
| `new:temporal:workflow:DefaultSettings` | setting | default settings | TMP-X01, TMP-X06, TMP-X09, TMP-X16 | 6 | All settings at their default values ('With default settings'). |
| `new:temporal:api:ContextError` | outcome | context error | TMP-011 | 4 | Error of the caller's own context (deadline expired or cancelled) with which the call fails. |
| `new:temporal:update:Slot` | quantity | slot | TMP-023 | 4 | One unit of the count compared with history.maxInFlightUpdates; freed by a rejection or completion. |
| `new:temporal:update:GeneratedUuid` | attribute | UUID | TMP-031 | 3 | The UUID the server generates (or no longer generates) for an empty Update ID. |
| `new:temporal:api:WholeApi` | entity | whole API | TMP-031 | 3 | 'The whole API' gated by frontend.enableUpdateWorkflowExecution; extent not stated. |
| `new:temporal:workflow:HistoryBranchReconciliation` | operation | history branch reconciliation | TMP-037 | 2 | History branch reconciliation, named next to Workflow Reset. |
| `new:temporal:workflow:ResetPoint` | entity | reset point | TMP-037 | 2 | The point in history from which a Workflow Reset creates the new run. |
| `new:temporal:api:SoftWaitTimeout` | setting | soft wait timeout | TMP-X06, TMP-X16 | 2 | 'The server's soft wait timeout' that the schedule-to-start timeout is compared with; nearest term api:ServerSoftTimeout, but 'soft wait timeout' is not a listed surface and no source equates them. |
| `new:temporal:workflow:AcceptanceInfo` | attribute | acceptance info | TMP-034 | 2 | Acceptance info of an UpdateInfo. |
| `new:temporal:workflow:CompletionInfo` | attribute | completion info | TMP-034 | 2 | Completion info of an UpdateInfo. |
| `new:temporal:update:Pending` | state | pending, pending Update | TMP-X10, TMP-X14 | 2 | An Update that has not ended; not defined by the claim. |
| `new:temporal:api:WaitingCall` | operation | waiting call | TMP-X11 | 2 | The API call that is waiting for an Update when the run timeout fires. |
| `new:temporal:workflow:RunTimeout` | setting | run timeout | TMP-X11 | 2 | The run timeout of a Workflow, whose firing closes the run. |
| `new:temporal:update:RegistryLimit` | setting | registry limits | TMP-030 | 2 | The limits checked after the admission guards ('then registry limits'); the claim does not list them. |
| `new:temporal:update:UpdateAllowance` | quantity | Update allowance | TMP-X01, TMP-X09 | 2 | The number of Updates a Workflow run may use; nearest term update:MaxTotalUpdates, not named in the claim. |
| `new:temporal:workflow:StickyTaskQueue` | entity | sticky task queues | TMP-029 | 1 | Sticky task queue, one of the two kinds of task queue the timeout applies on. |
| `new:temporal:workflow:NormalTaskQueue` | entity | normal task queue | TMP-029 | 1 | Normal task queue, to which a task is re-sent if the sticky worker is unavailable. |
| `new:temporal:workflow:Product` | entity | product | TMP-037 | 1 | 'The product' from which an event is removed; probably not a domain concept (R7.4). |
| `new:temporal:api:UpdateReference` | attribute | Update reference | TMP-N56 | 1 | Part of the UpdateWorkflowExecution response that identifies the Update; here it includes the run ID. |
| `new:temporal:workflow:RunId` | attribute | run ID | TMP-N56 | 1 | Identifier of a Workflow run. |
| `new:temporal:workflow:AdmissionInfo` | attribute | admission info | TMP-034 | 1 | Admission info of an UpdateInfo. |
| `new:temporal:update:UpdateRejectedEvent` | event | WorkflowExecutionUpdateRejected event | TMP-N52 | 1 | History event that records an Update the Workflow rejects, carrying the rejection failure. |
| `new:temporal:update:RejectionFailure` | outcome | rejection failure | TMP-N52 | 1 | The failure that a WorkflowExecutionUpdateRejected event carries for a rejected Update. |
| `new:temporal:update:Capacity` | quantity | capacity | TMP-025 | 1 | Room under the total Updates limit that rejecting an Update frees or does not free. |
| `new:temporal:update:ArrivalOrder` | quantity | arrival order | TMP-X03 | 1 | The order in which Signals and Updates arrive (at the server). |
| `new:temporal:workflow:DebugLogLine` | entity | debug log line | TMP-X12 | 1 | A debug log line written per UpdateWorkflowExecution request. |
| `new:temporal:update:PreCheck` | operation | pre-check | TMP-N02 | 1 | Use of rejection by a Workflow to check an Update request before doing work ('free pre-check'). |
| `new:temporal:workflow:Lifetime` | quantity | lifetime | TMP-N02 | 1 | The lifetime of a Workflow; relation to a Workflow run not stated. |
| `new:temporal:update:RejectionCounterMetric` | quantity | rejection counter metric | TMP-N55 | 1 | Counter metric the server increments when a worker rejects an Update. |
| `new:temporal:workflow:Gauge` | quantity | gauges | TMP-N54 | 1 | An exported metric value (here per namespace). |
| `new:temporal:update:SequencingEventId` | attribute | sequencing event ID | TMP-027 | 1 | Event ID carried by every Update message on a Workflow Task; equal to the WorkflowTaskStarted event ID minus one. |
| `new:temporal:api:EmptyResponse` | outcome | empty response | TMP-N53 | 1 | An UpdateWorkflowExecution response without outcome (here with stage ADMITTED); possibly the same as new:temporal:api:EmptySuccessfulResponse. |
| `new:temporal:api:EmptySuccessfulResponse` | outcome | empty successful response | TMP-011 | 1 | A successful response without outcome that carries only the reached stage. |
| `new:temporal:workflow:ServerMemory` | entity | server memory | TMP-002 | 1 | Memory of the server, where the request payload is held until acceptance. |

Unmapped mentions whose kind would be setting, state or actor (must be flagged, terminology.md section 7):
`DefaultSettings`, `SoftWaitTimeout`, `RunTimeout`, `RegistryLimit` (settings), `Pending` (state).
Introduced by the changes and absent from the glossary: `UpdateRejectedEvent` (TMP-N52), `RejectionFailure`,
`RejectionCounterMetric` (TMP-N55), `Gauge` (TMP-N54), `UpdateAllowance` (TMP-X01, TMP-X09), `Pending` (TMP-X14, TMP-X10),
`RunTimeout`, `WaitingCall` (TMP-X11), `UpdateReference`, `RunId` (TMP-N56), `ArrivalOrder` (TMP-X03),
`DebugLogLine` (TMP-X12), `PreCheck`, `Lifetime` (TMP-N02), `DefaultSettings`, `SoftWaitTimeout` (TMP-X16, TMP-X06),
`EmptyResponse` (TMP-N53), `EmptySuccessfulResponse` (TMP-011 K113.b), `Product` (TMP-037).
The other proposals are mentions that the accepted statements already had and the glossary does not cover.

## 4. Where the rules did not fit

1. **A change carries only a claim.** The guide's edit input has `claim`, `uncertainty`, `conflicts`, `epistemic`,
   `intent`; the change lines have `new_claim` only, and spans must be substrings of `new_claim`. Statements that the
   accepted set derived from `uncertainty` or `conflicts` (19 statement instances in 11 changes, e.g. TMP-023 n6/n7,
   TMP-025 n7..n9, TMP-015 n4..n7, TMP-031 n11) cannot be reproduced and are absent from the "complete new set".
   A consumer that replaces all statements of the observation loses them although the change says nothing about them.
   The same holds for relations taken from `conflicts` (TMP-029 n9 `exception-of TMP-001`) and for the cross-observation
   relations of TMP-030 n5, whose anchor text `(TMP-023..025)` is not in the new claim. All are listed per change in `change_record`.
2. **Status by instruction changes the modal keyword.** TMP-030 is inferred / observed in the accepted set
   (`IS OBSERVED TO`). A change is explicit / intended, so all five claim statements become `MUST` and count as modified,
   although the claim differs in one guard only. The measured edit size of K015.a and K077.a is mostly a status effect.
3. **`modify` procedure versus the requested envelope.** The guide keeps old sids, never renumbers and keeps retired
   lines; the task asks for sids `<change_id>.n<k>` and a complete replacement set. I followed the task and recorded the
   guide's alignment in `aligned_old_sid`, `change`, `supersedes`, and retired sids in `change_record`. Step 1 of the
   guide ("normalize as if new, without looking at the old statements") was not followed strictly: where the claim wording
   is unchanged I reused the accepted statement (text, flags, terms), which is what the alignment step would have produced.
4. **"No longer", "any more", "now".** Five claims describe the change itself ("are no longer reapplied", "There is no
   ... any more", "are now carried over"). The language has no construct for a reference to earlier behavior; the words
   were dropped with an `IMPLIED` assumption and the remaining content written as a plain rule or prohibition.
5. **Absence statements.** "There is no server-side soft timeout", "There is no UpdateInfo with admission info",
   "is removed from the product" had to be written as `MUST NOT have / exist / contain`; the verbs are mine.
6. **Descriptive or predictive wording in a decided change.** "is expected to" (TMP-021) has no modal keyword and went
   to `UNPATTERNED:`. "clients treat ... and retry" (TMP-X08), "will reach the worker" (TMP-N53), "is guaranteed that"
   (TMP-N03), "can turn down ... without ever being refused" (TMP-N02), "cannot leave ... waiting" (TMP-X07) were written
   with MUST / CAN / MUST NOT plus a `MODALITY` flag. The rule that maps "will" to `IS OBSERVED TO` with inferred status
   cannot be applied when the status is fixed to explicit / intended.
7. **Two cases are not a table.** TMP-034 loses one of three cases; the table pattern needs three (or two with
   OTHERWISE), so the accepted table statement became four conditional statements. One removed case changes every
   statement of that decision.
8. **Exceptions without the word.** TMP-021 no longer says "Exceptions:"; "When the Workflow has just completed, such
   Updates are aborted" may or may not override "stays in state Sent". No `UNLESS` was added; the question is an
   `IMPLIED` ambiguity on n3 and n4. The rule "a general statement without UNLESS that has a known exception is an error"
   assumes the normalizer knows; here it does not.
9. **"means"** (TMP-X15) is the keyword of the definition pattern but the sentence is a guarantee. Written as a
   conditional with a `MODALITY` ambiguity.
10. **Both forms of a bound.** TMP-030 "> 3, i.e. from the fourth attempt on" and TMP-X01 "three quarters ..., that is
    from 1500 Updates on" keep both forms in one statement, as the rules ask; nothing checks that the two agree.
11. **No vocabulary file is among the outputs.** The 34 new step-1 concepts and 10 new surfaces of accepted concepts
    exist only inside `terms` (and as proposals in section 3).
12. **Term tagging of reused statements.** Statements whose text is unchanged keep the accepted term list; new texts
    were tagged by matching vocabulary surfaces. The two are not equally dense (the accepted lists skip some
    lower-case "accepted" / "admitted"), so term counts are not comparable between unchanged and new statements.

## 5. Where the glossary did not fit

1. **Definitions state behavior and values that changes alter.** The mapping is still `exact` / `alias` by identity
   (same key, same name), but the definition would need a new `rev`. Marked per term with `glossary_definition_affected`:

| obs | term | what differs | mentions |
|---|---|---|---|
| TMP-011 | `api:ServerSoftTimeout` | glossary default is 20 seconds; the claim gives another default | 3 |
| TMP-011 | `api:ServerSoftTimeout` | glossary defines the term as an existing server-side wait limit; the claim says there is none | 1 |
| TMP-015 | `update:DurableAdmission` | glossary definition says durable admission is provided only on the reset path; the claim provides it when a new run is created | 1 |
| TMP-015 | `update:UpdateAdmittedEvent` | glossary definition says the event is written only by reset/reapply; the claim writes it when a new run is created | 1 |
| TMP-023 | `update:MaxInFlightUpdates` | glossary default is 10; the claim gives another default | 2 |
| TMP-024 | `update:MaxInFlightUpdatePayloads` | glossary default is 20971520 bytes; the claim gives 40*1024*1024 bytes | 1 |
| TMP-025 | `update:MaxTotalUpdates` | glossary definition counts in-Registry + completed and says rejected Updates do not count; the claim counts every admitted Update ID | 1 |
| TMP-029 | `workflow:SpeculativeWorkflowTaskScheduleToStartTimeout` | glossary value is 5 seconds; the claim gives 10 seconds | 1 |
| TMP-030 | `workflow:FailUpdateWorkflowTaskAttemptCount` | glossary value is 3 with 'at or above'; the claim says attempt > 3 | 2 |
| TMP-031 | `api:StageAdmitted` | glossary definition says the stage cannot be requested as a wait stage (PermissionDenied); the claim allows it | 4 |
| TMP-031 | `update:UpdateId` | glossary definition says 'caller-supplied (or server-generated UUID)'; the claim removes the server-generated case | 1 |
| TMP-037 | `update:UpdateAdmittedEvent` | glossary definition says the event is written by reset/reapply; the claim says it is never written | 2 |
| TMP-037 | `workflow:WorkflowReset` | glossary definition says 'Updates after the reset point are reapplied'; the claim says they are not | 1 |
| TMP-N51 | `update:MaxInFlightUpdates` | glossary definition says refused when the number is >= this; the claim says strictly greater | 2 |
| TMP-X03 | `workflow:Signal` | glossary definition says 'Updates are not ordered relative to Signals'; the claim states an order | 2 |

   The list holds only cases where the statement itself gives the differing value or behavior. I did not check
   other definitions against the changes.
2. **`history.longPollExpirationInterval` is an alias of `api:ServerSoftTimeout`.** TMP-011 n3 ("The server-side soft
   timeout MUST be set by history.longPollExpirationInterval PER namespace") maps both mentions to one term, so the
   statement is empty under the glossary. The terminology rules say a setting and the quantity it influences are never
   the same term.
3. **`UpdateInfo` is an alias of `workflow:MutableState`.** In TMP-034 an UpdateInfo is one entry inside mutable state;
   "constructed from mutable state" and "an UpdateInfo has acceptance info" land on one term. Labeled `alias` because the
   surface is listed; I think the alias is wrong.
4. **`update:UpdateRequest` is defined as the request payload**, and `Update request` is its name. In five claims the
   mention is the request as an act (arrives, waits, is turned down). Labeled `related` there and `exact` in TMP-X15
   (written to history). By the letter of section 7 step 1 all would be `exact`.
5. **State names.** Names are `Sent (state)`, `Created (state)`; aliases `state Sent`, `state Admitted`, `state Accepted`
   exist, `state Created`, `state Completed`, `state Aborted` do not. Bare `Sent` and `state Completed` / `state Created` /
   `state Aborted` were labeled `exact` with a note. `Aborted` also collides with alias `aborted` of `update:Abort`.
6. **Lower-case "accepted" and "admitted".** As verb or participle they match the disambiguation entries. "accepted"
   was labeled `ambiguous` everywhere (11 mentions); "admitted" as a verb was mapped to `update:Admission` (inflection of
   alias `admit`) although the disambiguation entry also matches, a two-term match that needs a human. "admitted Update"
   (TMP-025, TMP-N53) is `ambiguous`.
7. **`update:AlreadyAccepted` has status ambiguous**, so "Updates already accepted" in TMP-015 is `ambiguous`
   although the surface is a listed alias.
8. **Near misses left unmapped or weak.** "the server's soft wait timeout" (not a listed surface of `ServerSoftTimeout`),
   "Update allowance" (nearest `MaxTotalUpdates`), "Update reference" (no `UpdateRef` term), "completion command"
   (`workflow completion command` is an alias of the broader `Command`: labeled `subtype`), "server-generated failure"
   (the alias is `server-generated failure outcome`: labeled `ambiguous` via `update:Failed`), "pending".
9. **One gain.** "the speculative Workflow Task's schedule-to-start timeout" (TMP-X16, TMP-X06) equals a glossary name,
   so two step-1 concepts became one `exact` term; "the server's soft timeout" (TMP-X08) likewise.
10. Step 2 maps the step-1 term mentions only. Mentions that step 1 did not tag ("deliver", "rejects", "refuse",
    "per-namespace" in a parenthesis) were not added, so glossary terms such as `update:Delivery`, `update:WorkerRejection`
    or `update:AdmissionRefusal` are underused.

## 6. Judgment calls

Self-reported: **273** over 46 changes (mean 5.9, max 13): 194 recorded (188 flag entries, 6 dropped items) and
79 split / merge / clause / pattern choices. Counted per change line, so identical claims count twice; over
distinct claims the number is about 225. Step 2 added about 45 more: 32 `ambiguous` labels, 14 `related`, 12 `subtype`
choices overlap with these, plus 5 text rewrites and the selection decisions in section 5 (items 4 to 6).

Calls a second normalizer would most likely make differently:
- TMP-021 n1 as `UNPATTERNED:` (rather than MUST or SHOULD with a flag);
- TMP-X08 n2, TMP-N53 n3, TMP-N02 n2, TMP-X07 n1: which modal keyword for descriptive or "can" wording;
- TMP-X15 conditional versus definition;
- TMP-011 K113.b: "Waiting has a single timeout" dropped as a summary; TMP-037: "removed from the product" as its own statement;
- TMP-034: completion case split into two effects; TMP-X14: two statements for one fact; TMP-N54: one statement for two gauges;
- TMP-N51 n3 and TMP-X01: consequence or example kept as a statement; no default statements derived for TMP-X01 / X09;
- `WHILE default settings are in effect` (state) versus IF; WHILE / WHEN / IF cut in TMP-X05 / X13;
- relations without a derivation word (TMP-037 n2, TMP-N53 none written);
- not carrying statements and relations that came from `uncertainty` / `conflicts` (section 4, item 1).

## 7. Main problems, short

1. A `modify` change without `uncertainty` / `conflicts` cannot yield the complete statement set of an observation:
   19 accepted statements and several relations fall out for reasons unrelated to the change.
2. Fixed status (explicit / intended) rewrites every statement of an observed-only observation (TMP-030) and blocks
   the rules for "will" and for descriptive wording.
3. The glossary encodes defaults, bounds and behaviors in definitions; 14 (observation, term) pairs are affected by a
   change while the mapping label stays `exact` or `alias`.
4. 13.6 % of term mentions are unmapped and 5.1 % ambiguous; the changes introduce 19 concepts the glossary lacks (17 of them in `add` changes).
5. Wording about the change itself ("no longer", "any more", "now") and absence statements have no controlled form.
