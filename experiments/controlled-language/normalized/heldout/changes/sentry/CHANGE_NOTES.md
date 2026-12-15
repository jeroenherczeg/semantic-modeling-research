# Change normalization notes: sentry

Inputs: `input_changes.jsonl` (12 changes: 8 add, 4 modify). Outputs: `statements_B.jsonl` (step 1, no glossary), `statements_C.jsonl` (step 2, glossary `heldout-v1`, sha256 `db67f4cff603137228fdf1793f11879e6d5752027f12ac3284e4557594ff6e09`). Step 1 was written completely before `terminology.md` and the glossary were opened.

## Counts

- changes: 12; statements: 53 (same 53 in C)
- patterns: {'ubiquitous': 17, 'event': 29, 'conditional': 5, 'transition': 1, 'table': 1}
- modality: {'MUST': 50, 'MUST NOT': 3}; all explicit / intended
- confidence: {'medium': 46, 'high': 7}
- recorded assumptions: 44; ambiguities in B: 29; ambiguities added in C by the mapping: 27
- statements whose text changed in C: 15
- term mappings in C: 223 -> exact 126 (56.5%), alias 54 (24.2%), related 19 (8.5%), unmapped 17 (7.6%), ambiguous 7 (3.1%)

## Statements per change

| change_id | op | statements | vs accepted (unchanged / modified / added) | accepted sids without new partner | assumptions | ambiguities B | + in C | text changed in C | mappings |
|---|---|---|---|---|---|---|---|---|---|
| K089.b.SEN-X03 | add | 1 | - | - | 0 | 1 | 1 | 0 | exact 1, alias 1 |
| K032.b.SEN-X08 | add | 2 | - | - | 1 | 1 | 0 | 0 | alias 2, unmapped 1 |
| K114.a.SEN-X07 | add | 3 | - | - | 2 | 3 | 0 | 2 | exact 11, unmapped 2, alias 1 |
| K071.b.SEN-X05 | add | 2 | - | - | 2 | 0 | 0 | 1 | exact 8, unmapped 2 |
| K032.a.SEN-030 | modify | 14 | 13 / 1 / 0 | SEN-030.n15, SEN-030.n16, SEN-030.n17 | 9 | 6 | 4 | 2 | exact 17, alias 15, unmapped 4, related 3, ambiguous 1 |
| K049.a.SEN-X06 | add | 1 | - | - | 1 | 2 | 2 | 0 | related 1, exact 1, alias 1 |
| K071.a.SEN-X04 | add | 1 | - | - | 1 | 1 | 1 | 1 | exact 3, ambiguous 1, alias 1, unmapped 1 |
| K004.a.SEN-X01 | add | 3 | - | - | 2 | 4 | 3 | 0 | related 6, exact 3, unmapped 2 |
| K084.a.SEN-X02 | add | 2 | - | - | 2 | 3 | 4 | 1 | ambiguous 4, exact 3, related 2, alias 1 |
| K054.b.SEN-005 | modify | 3 | 1 / 2 / 0 | - | 1 | 0 | 2 | 1 | exact 18, related 2, alias 2 |
| K054.a.SEN-015 | modify | 7 | 1 / 6 / 0 | SEN-015.n8, SEN-015.n9, SEN-015.n10, SEN-015.n11, SEN-015.n12 | 14 | 2 | 6 | 5 | exact 44, alias 15, related 2, unmapped 1 |
| K089.a.SEN-030 | modify | 14 | 12 / 2 / 0 | SEN-030.n15, SEN-030.n16, SEN-030.n17 | 9 | 6 | 4 | 2 | exact 17, alias 15, unmapped 4, related 3, ambiguous 1 |

## Judgment calls (step 1, no glossary)

1. **Status of every change is explicit / intended** (task rule). For `modify` this overrides one accepted status: SEN-005.n3 (bulk update gets ONGOING) was observed / intent unclear because of the observation's uncertainty field; the change repeats the sentence word for word without that qualifier, so it is now `MUST` and counts as `modified`. A `STATUS:` assumption records it.
2. **Statements of the accepted observation that come from its `uncertainty` / `conflicts` fields are not restated** (the change supplies only `new_claim`; spans must be substrings of it): SEN-030.n15-n17 (both SEN-030 changes) and SEN-015.n8-n12. Listed under `old_sids_without_new_partner` on the first statement of each change. Side fields (`uncertainty_notes`, `source_conflict`) and the CONFLICT ambiguity of SEN-015.n1 that quoted those fields were removed for the same reason.
3. The three `modify` claims differ from the accepted claims in numbers only, so the accepted cut was kept and aligned one to one:
   - K032.a SEN-030 (1000 -> 500 per run): n5 modified, 13 unchanged.
   - K089.a SEN-030 (10 -> 60 minutes, twice): n1, n2 modified, 12 unchanged.
   - K054.b SEN-005 (7 -> 14 days): n2 modified (table), n3 modified by status only, n1 unchanged.
   - K054.a SEN-015 (24 -> 48 hours, twice): the number sits in the shared WHEN clause, so 6 of 7 statements are modified (n2 unchanged). More than half of the observation changes for a one-number edit (the measurement the guide asks for).
4. SEN-X04 written as one `transition` with the 7 days as WHEN trigger; TIME ambiguity (exactly at 7 days, or at the next run of the task).
5. SEN-X01: "cannot be saved" -> `MUST NOT save` with a MODALITY ambiguity; the two effects after the colon are two statements (`refines`). "sub-state" / "main state" kept as new concepts, not merged with substatus / status (SYNONYM ambiguity).
6. SEN-X02: "only if" kept as `ONLY IF` (MODALITY ambiguity: also sufficient?); "older issues" written as "IF the issue was not first seen within the last 72 hours" (REFERENT assumption), `alternative-of`.
7. SEN-X05: "no scheduled job rewrites it" written as "A scheduled job MUST NOT rewrite ..." (QUANTIFIER assumption); `UNTIL` used for "is kept until".
8. SEN-X06: "when ... was less than 600 seconds ago" is a predicate, so `IF ... LESS THAN 600 seconds ago`; ELSE ambiguity. 600 seconds not converted.
9. SEN-X07: third clause ("stored separately") written without the IN clause, SCOPE ambiguity; "base case" is undefined in the claim (REFERENT ambiguity).
10. SEN-X03: "144 times PER day" kept as worded; BOUNDARY ambiguity (exact count or rate). Not converted to an interval.
11. SEN-X08: "accepts at most 720 hours" and "a larger value is rejected when the project option is saved" are two statements (`refines`).
12. New local concepts: auto-resolve-work, project-option, base-case, resolution-record-status, resolution-record-status=pending, resolution, scheduled-job, run, periodic-task, sub-state, main-state. No `local_vocabulary.jsonl` was written for them (not an assigned output).

## Where the rules did not fit

- Same envelope problems as in fastapi: the guide's edit procedure expects the full observation fields and keeps sids; here alignment is in `aligned_old_sid`, `change`, `supersedes`, `old_sids_without_new_partner`. `rules/lint.py` cannot run as a whole (sid pattern, no records); its `classify`, `modality_of`, `check_text` were used, plus own checks of spans, surfaces and relations. No errors, no warnings.
- Headings ("Auto-resolve by age:", "Archived-until-escalating:") have no `dropped` list to go to; the first is inside a span of SEN-030.n1, the second is carried by no statement.
- The accepted statements contain literal-looking state names (RESOLVED, IGNORED/UNTIL_ESCALATING). Step 2 has to rewrite them (see below), which collides with "literals are copied exactly" (controlled-language.md 1.5).

## Judgment calls (step 2, glossary heldout-v1)

- **Text rewritten in 15 of 53 statements** (R7.3). The glossary makes the bare words resolved, ignored, unresolved, new, regressed, status and count disambiguation entries, and surfaces are compared case-insensitively, so upper-case `RESOLVED`, `IGNORED`, `UNRESOLVED`, `NEW`, `REGRESSED` are bare overloaded words. Where the claim selects the stored status or substatus (slash notation, "the issue's status", "previously ..."), the word was replaced by the term's name: `RESOLVED status`, `IGNORED status`, `UNRESOLVED status`, `NEW substatus`, `REGRESSED substatus`, `issue status`, `resolution record status`, `hourly event count`. This gives clumsy text ("IGNORED status/UNTIL_ESCALATING", "MUST become NEW substatus", "the issue status MUST be RESOLVED status") and changes table cells that atomicity.md calls verbatim. `ONGOING`, `ESCALATING`, `UNTIL_ESCALATING` are listed aliases of one term each and stay as they are, so one slash pair now mixes both forms. Original text is in `text_b`. Unchanged accepted statements (SEN-030.n4, n7) now differ in `text` from the accepted file while `text_b` is identical.
- Lower-case "ignored" and "unresolved" in SEN-X02 ("a single ignored issue is set back to unresolved") were NOT selected: mapped `ambiguous` to the disambiguation entries. "regression" in SEN-X04 likewise (`Regressed` entry): the 7 days may count from the regression operation or from entering the REGRESSED substatus by another route.
- `status=unresolved` equals the name of the api-context term `RequestStatusUnresolved`: `exact`. In step 1 (accepted vocabulary) it shared one concept with stored `UNRESOLVED`; the glossary separates them, so step 1 and step 2 disagree on identity here.
- `substatus` in "without a substatus" is the request's substatus, for which the glossary has no term: `exact` where the sentence also speaks of the stored substatus (SEN-005), `related` in SEN-X02.
- `forecast` equals the name of the `conflicting` term EscalatingForecast: `exact` plus a CONFLICT ambiguity (R7.2). `stored per-issue forecast` and `hourly event count` map to conflicting terms without a flag, because the claim words state the reading (today's value; current clock hour).
- `auto-resolve work` -> `AutoResolve` as `alias` (name plus the genus noun of its definition; flagged). `per-project work`, `processing`, `previous run` -> `AutoResolve` as `related` only. `sub-state` -> `Substatus`, `main state` -> `IssueStatus`, `previous status` -> `IssueStatus`: `related` only. A tool that ignores `related` will not connect SEN-X01 to the accepted status/substatus rules, nor SEN-X06 to the per-project interval.
- Surfaces widened to hit a listed surface: `auto-resolve` -> "auto-resolve enabled" (AutoResolveEnabled), `escalation detection` -> "escalation detection disabled" (alias), `REGRESSED` -> "REGRESSED substatus" (SEN-X05, already qualified by the claim).
- Glossary definitions contain values that some changes contradict (Scheduler "runs every 10 minutes", SubstatusNew "less than 7 days", EscalationCheck "at least 24 hours old"). Mapped by name only; the claim's numbers stay in the text. The constants that hold these numbers (AutoResolveScheduleInterval, AutoResolveProjectMinInterval, AutoResolveChunkSize, TransitionAfterDays, MaxNewEscalationAge) have no surface in any claim, so no statement links to them: the glossary cannot show that a change touches a constant.
- `integration status sync` maps to a term with status `ambiguous`: label `ambiguous`.

## New local concepts of step 1 (would be `local_vocabulary.jsonl` lines)

| concept | kind | definition | surfaces |
|---|---|---|---|
| `sentry/auto-resolve-work` | event | Work enqueued by the scheduler for auto-resolve (SEN-X03, SEN-X06). Possibly the same as per-project work. | auto-resolve work |
| `sentry/project-option` | setting | Option of a project that is saved (SEN-X08). Possibly the same as options / resolveAge. | project option |
| `sentry/base-case` | state | The base case of resolve in next release (SEN-X07); not defined by the claim. | base case |
| `sentry/resolution-record-status` | state | Status of a resolution record, stored separately from the status of the issue (SEN-X07). | status of the resolution record |
| `sentry/resolution-record-status=pending` | state | Resolution record status pending (SEN-X07). | status pending |
| `sentry/resolution` | event | A resolution of an issue that changes the status of the issue (SEN-X05). | new resolution |
| `sentry/scheduled-job` | actor | A job run on a schedule (SEN-X05). Possibly the same as periodic task. | scheduled job |
| `sentry/run` | event | A run of a project's auto-resolve work (SEN-X06). | previous run |
| `sentry/periodic-task` | actor | Task run periodically that moves issues from REGRESSED to ONGOING (SEN-X04). Possibly the same as scheduled job. | periodic task |
| `sentry/sub-state` | state | Sub-state of an issue that must belong to the main state (SEN-X01). Possibly the same as substatus. | sub-state |
| `sentry/main-state` | state | Main state of an issue (SEN-X01). Possibly the same as status. | main state |

## Proposals for unmapped mentions (terminology.md section 10)

| proposed_id | kind | definition (from the claim only) | surfaces | nearest terms considered |
|---|---|---|---|---|
| `new:sentry:issues:Analytics` | event | Analytics emitted when auto-resolve resolves an issue. | analytics | - |
| `new:sentry:issues:ResolveInNextReleaseBaseCase` | state | The base case of resolve in next release (not defined by the claim). | base case | sentry:issues:ResolveInNextRelease; sentry:issues:ResolutionStatusPending |
| `new:sentry:issues:AutoResolveBookkeepingOption` | setting | Project option kept for auto-resolve bookkeeping. | bookkeeping option | sentry:issues:ResolveAge (distinct option) |
| `new:sentry:issues:Resolution` | operation | Any resolution of an issue. | new resolution | sentry:issues:ManualResolution (narrower); sentry:issues:AutoResolve (narrower) |
| `new:sentry:issues:Option` | setting | Options of a project deleted when there is no resolve age. | options | new:sentry:issues:AutoResolveBookkeepingOption; new:sentry:issues:ProjectOption |
| `new:sentry:issues:PeriodicTask` | actor | A task run periodically that moves issues from REGRESSED to ONGOING. | periodic task | sentry:issues:ClearExpiredSnoozes (another periodic task); sentry:issues:Scheduler; sentry:issues:ActivityAutoSetOngoing (the auto-ongoing transition, ambiguous) |
| `new:sentry:issues:ProjectOption` | setting | An option of a project that is saved. | project option | sentry:issues:ResolveAge (one such option); new:sentry:issues:Option |
| `new:sentry:issues:ForecastRegeneration` | operation | Regeneration of the forecast, scheduled when none is stored. | regeneration | sentry:issues:EscalatingForecast |
| `new:sentry:issues:SignalResolutionType` | attribute | Attribute resolution_type of the 'issue_resolved' signal. | resolution_type | sentry:issues:ResolutionRecordType (distinct: type of a resolution record); sentry:issues:SignalIssueResolved |
| `new:sentry:issues:IssueSave` | operation | Saving an issue. | save | sentry:issues:GuardedWrite |
| `new:sentry:issues:ScheduledJob` | actor | Any job run on a schedule. | scheduled job | sentry:issues:Scheduler; sentry:issues:System; sentry:issues:ClearExpiredSnoozes |

Unmapped mentions whose kind would be setting, state or actor (must be flagged, terminology.md section 7): `new:sentry:issues:ResolveInNextReleaseBaseCase`, `new:sentry:issues:AutoResolveBookkeepingOption`, `new:sentry:issues:Option`, `new:sentry:issues:PeriodicTask`, `new:sentry:issues:ProjectOption`, `new:sentry:issues:ScheduledJob`.

## Related / ambiguous / subtype mappings (all flagged)

| surface | concept | mapping | uses |
|---|---|---|---|
| ignored | `sentry:issues:Ignored` | ambiguous | 2 |
| integration status sync | `sentry:issues:IntegrationStatusSync` | ambiguous | 2 |
| regression | `sentry:issues:Regressed` | ambiguous | 1 |
| unresolved | `sentry:issues:Unresolved` | ambiguous | 2 |
| PREVIOUS status | `sentry:issues:IssueStatus` | related | 1 |
| current clock hour | `sentry:issues:HourlyEventCount` | related | 2 |
| main state | `sentry:issues:IssueStatus` | related | 3 |
| per-project work | `sentry:issues:AutoResolve` | related | 4 |
| previous run | `sentry:issues:AutoResolve` | related | 1 |
| previous status | `sentry:issues:IssueStatus` | related | 1 |
| processing | `sentry:issues:AutoResolve` | related | 2 |
| sub-state | `sentry:issues:Substatus` | related | 3 |
| substatus | `sentry:issues:Substatus` | related | 2 |
