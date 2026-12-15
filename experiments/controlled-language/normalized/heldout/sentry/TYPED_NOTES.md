# Typed assertions (variant D) - sentry

## Counts

- Specification: 93 / 121 statements typed, 107 assertions (postcondition 43, precondition 4, quantity 47, transition 13)
- Changes: 51 / 53 statements typed, 60 assertions (postcondition 19, precondition 2, quantity 30, transition 9)
- Registry: 116 (subject, attr, unit) entries (10 first used by a change), 7 (entity, event), 12 actions

## Untyped statements by category

### spec (28 untyped)

- implementation observation (code path, key spelling) without a behavioural value: 12 (SEN-002.n5, SEN-006.n2, SEN-006.n3, SEN-006.n4, SEN-006.n5, SEN-015.n8, SEN-015.n9, SEN-015.n11, SEN-022.n9, SEN-026.n11, SEN-026.n12, SEN-032.n5)
- qualitative characterisation (approximate, behaves like, cleans up) without a checkable value: 9 (SEN-010.n6, SEN-012.n1, SEN-014.n9, SEN-015.n12, SEN-023.n6, SEN-023.n7, SEN-030.n14, SEN-031.n6, SEN-032.n1)
- unpatterned / unknown / source note: 5 (SEN-002.n4, SEN-006.n1, SEN-006.n6, SEN-006.n7, SEN-010.n7)
- unresolved referent ([[...]]): 2 (SEN-002.n6, SEN-031.n5)

### changes (2 untyped)

- qualitative characterisation (approximate, behaves like, cleans up) without a checkable value: 2 (K032.a.SEN-030.n14, K089.a.SEN-030.n14)

## Conventions used in this repository

- `subject`, `entity`, `action`, `event` are full glossary concept ids wherever the glossary has the concept. Local spellings: subjects `pre_save_hook`, `queryset_update_write`, `snooze_builder`, `analytics`; events `periodic_task`, `scheduled_job`; action `save_project_option`.
- Transition states are spelled `STATUS` or `STATUS/SUBSTATUS` with the stored names: `RESOLVED`, `IGNORED`, `UNRESOLVED/NEW`, `UNRESOLVED/ONGOING`, `UNRESOLVED/REGRESSED`, `UNRESOLVED/ESCALATING`, `IGNORED/FOREVER`, `IGNORED/UNTIL_ESCALATING`. When a statement names only a substatus, the status is completed from the glossary definition of that substatus (for example REGRESSED is a substatus of UNRESOLVED).
- In conditions (`when`, `requires`, `ensures`) status and substatus are separate: `IssueStatus.value`, `Substatus.value` ("substatus cleared" = `none`).
- A recorded activity / history / signal is a boolean on its glossary event concept (`...recorded`, `...sent`).
- `UNLESS a OR b` is typed as the conjunction of the two negated conditions in `when`.
- Named constants (10 minutes, 1000 per run, 24 hours, 60 s, 5 seconds, 7 days, 10 per day, min 0) are typed on the glossary constant concept with attr `value`.
- Status is carried as `"status": "<epistemic>/<intent>"` on every assertion of a statement that is not explicit/intended.
- Change statements that repeat a specification family (SEN-005, SEN-015, SEN-030) were typed with the same template as the specification, with the values of their own text.

## Schema gaps

- No disjunction in `when`: SEN-014.n8 ("no snooze OR the snooze still holds") is two assertions; SEN-030.n3 ("0/empty") is two assertions; SEN-032.n3/n4 ("unresolved or archived") uses `in` on the request status; SEN-022.n2 (three variants) is three postconditions.
- No OTHERWISE / negated disjunction: the OTHERWISE branches of SEN-005.n2, K054.b.SEN-005.n2 (=> ONGOING) and SEN-023.n5 (=> in_next_release / pending, anchored at the latest release) are not typed; a `from "*"` transition or an unconditioned postcondition would contradict the sibling cases.
- No arithmetic between quantities: SEN-012.n6 (TTL = window * 60 seconds) is typed as `value_per_snooze_window_minute = 60 s`; K089.b.SEN-X03.n1 (144 times per day) is on `Scheduler.runs_per_day` and cannot be compared with an interval in minutes; SEN-030.n4 cutoff (now - age hours) is a symbolic comparison; SEN-012.n3-n5 and SEN-015.n3 compare two quantities and are symbolic (`below`, `at_or_above`, `greater`).
- State spelling: a transition from `IGNORED` (any substatus) is not matched with one from `IGNORED/UNTIL_ESCALATING`; partial states cannot be expressed.
- "ONLY IF" (necessity) has no form of its own: SEN-005.n1 is a negative quantity for the bulk case, K084.a.SEN-X02.n1 is a transition with `allowed: false` outside the 72 hours.
- Anchoring / payload details (SEN-023.n5 "anchored at", "activity shows the version"; SEN-026.n6 payload fields; SEN-026.n9 "starting at the regression") are not expressible.
- "NOT GUARANTEED" (SEN-030.n15) has no modality; typed as a boolean `..._guaranteed_atomic = false`.
- Approximate values: SEN-026.n10 "[[~5 s]]" typed as `le 5 s`.
- Synonymous events without a glossary concept: `periodic_task` (K071.a.SEN-X04.n1) and `scheduled_job` (K071.b.SEN-X05.n2) are spelled as in their own sentence and will not be matched with each other.

## Doubts about shared subject / attr

- `AutoResolveProjectMinInterval.value`: SEN-030.n2 ("UNLESS the project ran within the last 10 minutes", mapped to the constant) and K049.a.SEN-X06.n1 ("previous run of a project was LESS THAN 600 seconds ago ... MUST NOT enqueue"); K049.a does not name the constant, it was matched on the glossary definition. Registered once per unit (min, s); both convert to seconds.
- `TransitionAfterDays.value`: SEN-005.n2 (7 days, mapped) and K084.a.SEN-X02.n1 (72 hours, not mapped by the statement; matched on the glossary definition "age limit below which an un-ignored single issue gets NEW instead of ONGOING").
- Event `ManualUnresolve` for K084.a.SEN-X02 ("a single ignored issue is set back to unresolved without a substatus"): the sentence is passive and does not name a user or the API.
- `HourlyCountCacheTtl.value` for K054.a.SEN-015.n2 ("cache the count of events in the current clock hour for 60 s"): matched on the glossary definition.
- `MaxNewEscalationAge.value` is asserted by n1 and n7 of the SEN-015 family (the statements that gate the comparison); the other statements of the family carry the age only as a condition `FirstSeen.age`.
- `ResolveAge.value`: used as a condition in SEN-030.n3 (= 0) and as a limit in K032.b.SEN-X08.n1 (le 720 h); the method compares quantities only, so the two do not meet.
- `Issue.save_proceeds`: SEN-002.n3 ("the save IS OBSERVED TO proceed") and K004.a.SEN-X01.n1/n2 ("MUST NOT save", "refuse the save"); K004.a speaks of "sub-state" and "main state" (mapped `related` to Substatus / IssueStatus), read as substatus and status.
- `IssueStatus.value` appears in `ensures` of several actions and in conditional quantities (SEN-010.n4, SEN-022.n10); comparison is limited by the method to the same action or to quantities.
- `ResolutionRecord.exists` (store / ensure / delete) versus `ResolutionRecord.created` (SEN-024.n5, SEN-030.n16 "create no ..."): two spellings kept apart on purpose.
- K114.a.SEN-X07.n1/n2 carry the condition `ResolveInNextRelease.case = "base"`; the sentence does not say what the base case is.

## Judgment calls

- SEN-005.n2: three transitions (IGNORED -> NEW below the age limit, IGNORED -> ONGOING from the limit, RESOLVED -> REGRESSED) plus the constant; "less than 7 days" = `lt`, "else" = `ge`.
- SEN-005.n3: `from "*"` because the sentence says "regardless of the previous issue status".
- SEN-010.n4: typed as conditional quantities (status, substatus, no snooze row) under `IgnoreCount.value = 0`, not as a transition, because no event is named.
- SEN-010.n5: "un-archiving on events requires a snooze row" is the only precondition on UnarchiveOnEvent; SEN-014.n8 is therefore typed as a quantity, not as a postcondition.
- SEN-014.n1: "un-archive" typed as `ensures IssueStatus.value ne IGNORED`; the specific target states are in n2/n3.
- SEN-014.n10: typed without the reprocessed / created-the-issue conditions, which the sentence does not state.
- SEN-015.n10: "a day old" typed as `FirstSeen.age lt 1 days` (not as 24 h).
- SEN-015.n5: the default forecast is typed without conditions, unit `per_day`.
- SEN-022.n10 and SEN-022.n8 are both typed (the glossary marks the concept as conflicting); they are on different attributes.
- SEN-026.n2: precondition on Regression (row still RESOLVED, active_at more than 5 s older) plus the constant.
- SEN-026.n17 and SEN-026.n1: "regress the issue" typed as RESOLVED -> UNRESOLVED/REGRESSED.
- SEN-031.n4 ("Archived issues MUST NEVER be candidates"): typed as a precondition of AutoResolve although the sentence does not name auto-resolve; the glossary uses "candidates for auto-resolve".
- SEN-032.n2: the action is the glossary event SignalIssueResolved ("any issue_resolved signal").
- K071.b.SEN-X05.n2: transition with `allowed: false` and no `to` ("to another substatus").
- K032.b.SEN-X08.n2: action `save_project_option` is local; no glossary operation for saving the option.
- Untyped on purpose: SEN-014.n9 ("change nothing"), SEN-030.n14 and its copies (deleting "the options"), SEN-032.n1 ("clean up the bookkeeping of the opposite state"), SEN-015.n12 ("weekly forecast", no value).
