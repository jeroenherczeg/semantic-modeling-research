# Mapping notes: sentry (variant C, mapper pass)

Glossary: `heldout-v1@sha256:db67f4cff603137228fdf1793f11879e6d5752027f12ac3284e4557594ff6e09`. Rules: terminology-rules-v1. Statements: 121 (same sids, order, modality, pattern, spans as `statements.jsonl`).

| label | mentions |
|---|---|
| exact | 293 |
| alias | 175 |
| subtype | 10 |
| related | 14 |
| ambiguous | 13 |
| unmapped | 51 |

Term mentions 556; rewritten statements 43; candidate selections 48; entries added by the mapper 50; dropped entries 3; statements with at least one `ambiguous` mapping 13; decisions 128 distinct (240 instances).

## How the bare overloaded words were decided (R4.5 / R7.3)

- Upper-case `RESOLVED`, `UNRESOLVED`, `IGNORED`, `REGRESSED`, `NEW` equal the bare overloaded words under rule 7.1's case-insensitive comparison. In every statement they are stored values of an issue (status/substatus pairs, "stored as", "the issue MUST be", "the row is still"), so the stored-state candidate was selected and, as R7.3 requires, the token was replaced by an unambiguous surface: `GroupStatus.RESOLVED`, `GroupStatus.UNRESOLVED`, `GroupSubStatus.REGRESSED`, `GroupSubStatus.NEW` (listed aliases) and `IGNORED status` (term name; no enum alias listed). Token-for-token replacement, nothing else touched. Exception: SEN-026.n1 "reopen the issue as UNRESOLVED/REGRESSED" is as a whole a listed alias of `Regression` and was left as is. `GroupHistory REGRESSED` / `GroupHistory ARCHIVED_FOREVER` are listed aliases of history terms and were not touched.
- `status`: stored status (saved, changed, written, previous) -> `issue status`, rewritten (SEN-002.n2/n3, SEN-005.n1/n3, SEN-030.n15, SEN-032.n1/n3/n4). Inside listed surfaces it was left: "status 'resolved'" (ResponseStatus), "status pending" (ResolutionStatusPending), "status=resolvedInNextRelease", "status detail".
- `count`: snooze threshold -> `snooze count` (SEN-012.n5, SEN-014.n10); count of events in the current clock hour -> `hourly event count` (SEN-015.n2-n4, a conflicting term). The verb "count ... as" (SEN-010.n2, SEN-031.n2/n3) was tagged by the normalizer but is not a domain mention: entry dropped (R7.4), listed in `dropped_term_entries` of the report.
- `window` (SEN-012.n6) -> `snooze window` by the formula window*60.
- `regression(s)` noun -> `regression (reopening on a new event)` (SEN-026.n9, SEN-031.n5/n6); verb "regress the issue" linked, not rewritten.
- lower-case `unresolved`: SEN-023.n2 "stay unresolved" -> stored status, rewritten; SEN-032.n3/n4 "a request sets issues to unresolved" -> `ambiguous` (request value, operation or stored status).
- `resolved` lower case: "already resolved" (SEN-022.n4/n7) -> stored status, rewritten; verb uses ("WHEN an issue is resolved") have no candidate and were left untagged.
- `archived-forever` (SEN-010.n6) -> `ambiguous` (disambiguation entry). `new` in "new event" / "NEW open period" is the meaning without a candidate; mapped to Event / OpenPeriod with a note.

## Conventions I had to invent (rule gaps)

1. Value literals of constants (7 days, 24 hours, 60 s, 5 seconds, 10 minutes, 1000 per run) are linked with label `alias` and a note; section 7 has no label for them. "EVERY 10 minutes" vs "within the last 10 minutes" were separated by their clause (schedule interval vs per-project minimum interval, the section-8 class "two numbers that happen to be equal").
2. A rewritten term entry carries the new `surface` and keeps the original in `surface_b`; the statement keeps the original in `text_b` (only when rewritten). `b_concept` keeps the normalizer's local concept id.
3. "the System" (controlled-language placeholder subject) is NOT linked to `sentry:issues:System` (defined as Sentry acting without a user request; the placeholder is also used for request handling). Lower-case "the system" in SEN-015, tagged by the normalizer, is `exact`.
4. Mapping to conflicting terms (`forecast`, `hourly event count`, `status=resolvedInNextRelease`) always adds a `TERM-CONFLICT:` line to `ambiguities`, with the reading the statement uses when the observation states it.
5. Context choice: stored values and system processing -> context `issues`; request/response vocabulary -> `api`. No surface matched terms of both contexts (case (b) of the `ambiguous` rule did not occur).

## Flagged for a human: `related` mappings

| surface | term | why | sids |
|---|---|---|---|
| activity payload | `sentry:issues:Activity` | the mention is the data payload of an activity (the part that reads 'ignoreUntilEscalating'), not the activity record | SEN-006.n3 |
| threshold | `sentry:issues:SnoozeCount` | 'the threshold' the cache counter is compared with is presumably the snooze count (the glossary defines snooze count as 'the event-count threshold'); the observation uses 'threshold' and 'count' without equating them | SEN-012.n3, SEN-012.n4 |
| rate | `sentry:issues:WindowEventCount` | the statement itself equates 'the rate' with 'the real event count over the last window minutes' by apposition, but 'rate' is not a listed surface (proposal: alias) | SEN-012.n5 |
| current clock hour | `sentry:issues:HourlyEventCount` | the mention is the window of 'the number of events in the current clock hour', which paraphrases reading A of the conflicting term hourly event count; the paraphrase is not a listed surface | SEN-015.n1, SEN-015.n2 |
| today's value of a stored per-issue forecast | `sentry:issues:ForecastToday` | paraphrase of the term name 'today's forecast value'; not a listed surface, so not an alias (rule 7.2); added-by-mapper | SEN-015.n1 |
| today's value of the stored per-issue forecast | `sentry:issues:ForecastToday` | paraphrase of the term name 'today's forecast value'; not a listed surface, so not an alias (rule 7.2); added-by-mapper | SEN-015.n3, SEN-015.n4 |
| row | `sentry:issues:Issue` | the mention is the stored Group row that the guarded write tests, not the issue as a domain entity | SEN-026.n2 |
| in-memory group object | `sentry:issues:Issue` | the mention is the in-memory object of a Group during ingestion, which can differ from the stored issue | SEN-026.n11 |
| per-project work | `sentry:issues:AutoResolve` | the glossary defines auto-resolve as 'per-project work that resolves issues ...'; 'per-project work' is not a listed surface and here names what the scheduler enqueues | SEN-030.n2, SEN-030.n4 |
| activity types | `sentry:issues:Activity` | the mention is the type field of an activity, not the activity record | SEN-031.n5 |

## Flagged for a human: `subtype` mappings

| surface | term | why | sids |
|---|---|---|---|
| targeted issues | `sentry:issues:Issue` | narrowing: the issues 'targeted' by the archive request | SEN-008.n1 |
| count-within-window snooze | `sentry:issues:Snooze` | narrowing: a snooze whose condition is an event 'count' within a 'window' | SEN-012.n1, SEN-012.n2, SEN-012.n3, SEN-012.n4, SEN-012.n5, SEN-012.n6, SEN-012.n7 |
| selected issues | `sentry:issues:Issue` | narrowing: the issues 'selected' by the request | SEN-022.n2 |
| in_release / resolved resolution | `sentry:issues:ResolutionRecord` | narrowing: a resolution (record) of type 'in_release' and status 'resolved' | SEN-024.n4 |

## Unmapped mentions = proposals (section 10)

Definition from the observation only. Kinds setting / constant / state / actor / permission are **flagged** for human clarification.

| proposed id | kind | surfaces | definition | sids |
|---|---|---|---|---|
| `new:sentry:issues:StatusSubstatusConsistencyRule` | **permission** | status/substatus consistency rule | The rule that a Group's substatus must be legal for its status; logged but not enforced. | SEN-002.n1 |
| `new:sentry:issues:PreSaveHook` | operation | pre-save hook | The hook that, when a Group is saved with an illegal substatus, only logs an error. | SEN-002.n2, SEN-002.n5, SEN-002.n8 |
| `new:sentry:issues:GroupSave` | operation | save | Saving a Group, which proceeds even with an illegal substatus. | SEN-002.n3 |
| `new:sentry:issues:PreSaveSignal` | event | Django pre_save receiver / pre_save | Django's pre_save signal / receiver mechanism, which queryset .update()/bulk_update does not fire. | SEN-002.n5, SEN-002.n7 |
| `new:sentry:issues:QuerysetUpdateWrite` | operation | queryset .update()/bulk_update | A write done with queryset .update() or bulk_update, bypassing pre_save. | SEN-002.n6, SEN-002.n7, SEN-002.n8 |
| `new:sentry:issues:LifecycleTransition` | operation | lifecycle transition / transitions | A change of an issue's lifecycle state (several of which write with queryset .update()/bulk_update; some reopen). | SEN-002.n6, SEN-002.n8, SEN-031.n5 |
| `new:sentry:api:RequestValidator` | **permission** | request validator | The request validator for statusDetails, which declares neither 'untilEscalating' nor 'ignoreUntilEscalating'. | SEN-006.n4 |
| `new:sentry:api:ZeroValuedCondition` | **state** | zero-valued condition | A condition whose value is zero, such as ignoreCount=0. | SEN-010.n1, SEN-010.n2, SEN-010.n3, SEN-010.n4, SEN-010.n7 |
| `new:sentry:api:RequestValidation` | operation | validation | Validation of the request, which ignoreCount=0 passes (min 0). | SEN-010.n1 |
| `new:sentry:issues:SnoozeBuilder` | operation | snooze builder | The code that builds the snooze from the conditions and treats a zero value as absent. | SEN-010.n3 |
| `new:sentry:issues:TimeSeriesStore` | entity | time-series store | The store queried for the real event count. | SEN-012.n3 |
| `new:sentry:issues:SnoozeCacheKey` | entity | cache key | The cache key of the per-snooze counter; if it does not exist the check falls back to querying. | SEN-012.n7 |
| `new:sentry:issues:SnoozeCountCondition` | **state** | count / user-count conditions | A snooze having no time limit, i.e. only count / user-count conditions. | SEN-014.n3, SEN-014.n7 |
| `new:sentry:issues:TransitionType` | attribute | transition_type | Field transition_type of the issue_unignored signal; value 'automatic' here. | SEN-014.n5 |
| `new:sentry:issues:AlertEvaluation` | operation | downstream alert evaluation | Downstream alert evaluation that reads has_reappeared / has_escalated. | SEN-014.n6, SEN-014.n7 |
| `new:sentry:issues:ForecastRegeneration` | operation | regeneration | Regeneration (of the forecast) scheduled asynchronously when none is stored. | SEN-015.n6 |
| `new:sentry:issues:NewEscalatingDetector` | operation | 'new -> escalating' detector | The 'new -> escalating' detector, which acts only on substatus NEW. | SEN-015.n11 |
| `new:sentry:issues:StoredState` | **state** | stored state | What is stored for an issue after manual resolution: RESOLVED, substatus cleared, resolved_at set. | SEN-022.n5 |
| `new:sentry:api:StatusUpdateChoices` | **constant** | STATUS_UPDATE_CHOICES | The table STATUS_UPDATE_CHOICES that maps request status values to stored statuses. | SEN-022.n8 |
| `new:sentry:api:ResolveBranch` | operation | resolve branch | The code branch that handles resolve requests, including the value 'resolvedInNextRelease'. | SEN-022.n9 |
| `new:sentry:issues:ReleaseOrdering` | quantity | release ordering | The ordering of releases used in case (b) of resolve in next release. | SEN-023.n7 |
| `new:sentry:issues:Fix` | entity | fix | The release an issue was resolved in, against which the event's release is compared. | SEN-026.n1 |
| `new:sentry:issues:ReopeningSideEffect` | outcome | side effects | The side effects of the reopening that only the first event to win the guarded write produces. | SEN-026.n3 |
| `new:sentry:issues:AutoResolveProcessing` | operation | processing | The chunked processing of auto-resolve (1000 per run, self-rescheduling). | SEN-030.n5 |
| `new:sentry:issues:Analytics` | event | analytics | Analytics, one outcome of a successful auto-resolve. | SEN-030.n12 |
| `new:sentry:issues:SignalResolutionType` | attribute | resolution_type | Field resolution_type of the issue_resolved signal; 'autoresolve' for auto-resolve. | SEN-030.n13 |
| `new:sentry:issues:AutoResolveBookkeepingOption` | **setting** | bookkeeping option | The bookkeeping option of a project used by auto-resolve; deleted when the project has no resolve age. | SEN-030.n14 |
| `new:sentry:issues:ProjectOption` | **setting** | options | The options of a project that are deleted when it has the bookkeeping option and no resolve age. | SEN-030.n14 |
| `new:sentry:issues:AutoResolveInterval` | quantity | auto-resolve interval | The interval an issue must stay idle before auto-resolve; granted afresh when the issue is reopened. | SEN-031.n1 |
| `new:sentry:issues:AutoResolveCandidate` | **state** | candidates | Being a candidate (for auto-resolve); archived issues never are. | SEN-031.n4 |
| `new:sentry:issues:Escalation` | operation | escalations | An escalation of an issue, which refreshes last_seen. | SEN-031.n6 |
| `new:sentry:issues:OppositeState` | **state** | opposite state | 'The opposite state' whose bookkeeping is cleaned up when an issue's status changes; not defined. | SEN-032.n1 |
| `new:sentry:issues:StateBookkeeping` | entity | bookkeeping | The bookkeeping of a state (snooze, release-resolution record, commit links) cleaned up on a status change. | SEN-032.n1 |
| `new:sentry:issues:SnoozeRemovalOnResolve` | operation | snooze removal on resolve | Deleting the snooze when an issue is resolved; done in a signal receiver, best-effort. | SEN-032.n5, SEN-032.n6 |
| `new:sentry:issues:ResolveTransaction` | entity | resolve transaction | The transaction of the resolve, outside which snooze removal happens. | SEN-032.n5 |
| `new:sentry:issues:SignalReceiver` | entity | signal receiver | The receiver of the issue_resolved signal that removes the snooze. | SEN-032.n5 |
| `new:sentry:issues:SendRobust` | operation | send_robust | send_robust, the way the signal is sent (failures swallowed). | SEN-032.n5 |

## Glossary problems met while mapping (glossary NOT changed)

- `sentry:issues:StatusIgnored`: No enum alias (GroupStatus.IGNORED) unlike StatusResolved / StatusUnresolved; the rewrite of bare IGNORED had to use the name ('IGNORED status/FOREVER'). Aliases 'archived issue(s)' are entity-in-state phrases on a state term; alias 'archived' also serves as the verb of the operations archive forever / archive with a condition. (SEN-008.n3, SEN-010.n4, SEN-014.n1, SEN-008.n1, SEN-032.n3)
- `sentry:issues:ArchivedForever`: Disambiguation entry name 'archived forever' and the operation ArchiveForever's name 'archive forever' are equal under the inflection-insensitive comparison of rule 7.1. (SEN-008.n1, SEN-010.n6)
- `sentry:issues:New`: Third meaning ('simply a fresh object': 'a new event', 'a NEW open period') has no candidate term, so these uses can neither be selected nor rewritten. (SEN-026.n1, SEN-026.n9)
- `sentry:issues:Resolved`: Bare 'resolved' as a verb ('WHEN an issue is resolved', 'issue resolved within ~5 s') has no candidate (the candidates are states and a response value); left untagged. (SEN-032.n2, SEN-026.n10)
- `sentry:issues:Unresolved`: 'a request sets issues to unresolved or archived': 'unresolved' is `ambiguous` while 'archived' in the same phrase is a unique alias of StatusIgnored; the two halves of one phrase get different treatment. (SEN-032.n3, SEN-032.n4)
- `sentry:issues:System`: Name 'system' collides with the controlled-language placeholder subject 'the System', which is used also where a user request triggers the behavior (the term is defined as Sentry acting WITHOUT a user request). Only the lower-case 'the system' tagged by the normalizer (SEN-015) was mapped; 'the System' was not linked. (SEN-015.n1)
- `sentry:issues:HasReappeared`: Raw flag is approved and its name is the only surface used; the two meaning terms have names that never occur, so the split is not reachable from statements. (SEN-014.n6, SEN-014.n8)
- `sentry:issues:CommitPendingRelease`: Ambiguous (undetermined) term whose name 'commit resolution pending release' overlaps alias 'commit resolution' of the operation ResolveInCommit. (SEN-026.n1)
- `sentry:issues:Regression`: Alias 'reopened as UNRESOLVED/REGRESSED' contains two bare overloaded words; rewriting them (R7.3) would destroy the alias. Left unrewritten in SEN-026.n1. Name 'regression (reopening on a new event)' is awkward in running text. (SEN-026.n1, SEN-026.n9, SEN-031.n5, SEN-031.n6)
- `sentry:issues:SubstatusInference`: Alias 'inferred from the PREVIOUS status' contains the bare overloaded word 'status'; rewriting 'status' to 'issue status' removes the alias from the text. (SEN-005.n1)
- `sentry:issues:HourlyEventCount`: Conflicting term whose reading A is paraphrased in SEN-015 ('the number of events in the current clock hour'); no surface matches, mapped `related` in n1 and selected from bare 'count' in n2-n4. (SEN-015.n1, SEN-015.n2, SEN-015.n3, SEN-015.n4)
- `sentry:issues:ForecastToday`: Name 'today's forecast value' vs statement wording 'today's value of a stored per-issue forecast': paraphrase, so only `related`. (SEN-015.n1, SEN-015.n3, SEN-015.n4)
- `sentry:issues:SnoozeCount`: 'threshold' (SEN-012) is used in the term's own definition but is not a surface; mapped `related`. (SEN-012.n3, SEN-012.n4)
- `sentry:issues:MaxNewEscalationAge`: Constants (7 days, 24 hours, 60 s, 5 seconds, 10 minutes twice, 1000) occur in statements only as value literals; rules section 7 has no label for that; mapped `alias` with a note. (SEN-005.n2, SEN-015.n1, SEN-015.n2, SEN-026.n2, SEN-030.n1, SEN-030.n2, SEN-030.n5)
- `sentry:issues:AutoResolve`: Definition says auto-resolve is 'per-project work', which the statements use as a separate noun ('the scheduler MUST enqueue per-project work'); not a surface, mapped `related`. (SEN-030.n2, SEN-030.n4)
- `sentry:api:RequestStatusResolvedInNextRelease`: Conflicting term; statements SEN-022.n8 (reading A) and n9/n10 (reading B) each report one code site, n1 uses it as a selector. (SEN-022.n1, SEN-022.n8, SEN-022.n9, SEN-022.n10)

## Honest limits

- One mapper, one pass; no second reader. The callable/declaration and stored/request selections are my reading of each statement against the observation and the definition.
- Rewrites make some sentences clumsier (e.g. enum aliases or a parenthesised term name in running text); structure, modality, conditions and numbers are unchanged, and the B linter reports no pattern or modality error on the C file (only the expected concept-id-format errors).
- Many `unmapped` entries are implementation words the normalizer tagged (hooks, blocks, error classes); whether they deserve terms is the maintainer's call under 2.2.
