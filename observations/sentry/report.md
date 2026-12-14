# Sentry — extraction report (researcher A-sentry)

Status: completed extraction. Repository `getsentry/sentry` @ `4a2b66ded4650538a93ad916f4d178a321f188ec`. Read and search only; nothing executed.

## Area and why
**Issue (group) status lifecycle**: status/substatus model, archive ("ignore") with until-conditions, escalation, regression detection, resolve variants (now / next release / release / commit), auto-resolve by age, auto-transition to "ongoing".

Chosen because it is compact (about 15 source files, most with a dedicated test file) yet dense with real rules: a two-level state machine, time windows, thresholds, three independent actors (user, ingest pipeline, cron tasks) writing the same state, and couplings to releases, commits, priority and notifications.

## Boundaries
In:
- `models/group.py` (status parts), `types/group.py`
- `issues/status_change.py`, `issues/ignored.py`, `issues/ongoing.py`, `issues/escalating/escalating.py` (decision part)
- `models/groupsnooze.py`, `models/groupresolution.py`
- `api/helpers/group_index/update.py` (status paths) and its validators
- `event_manager._handle_regression`, `tasks/post_process.py` (snoozes, new escalation)
- tasks `auto_resolve_issues`, `auto_ongoing_issues`, `clear_expired_snoozes`, `clear_expired_resolutions`, and their tests

Out: forecast computation, project escalation threshold, semver detection helper, open-period internals, issue-platform status-change consumer, merge/delete/reprocess, integrations' inbound status sync, alert rule evaluation, permissions, frontend (one UI string and one payload constant cited only).

## Kinds of behavior found (37 observations: 28 explicit, 7 inferred, 2 unknown)
- State model and a non-enforced invariant (SEN-001/002).
- Derived state: inferred substatus (004/005), virtual read-time status (019).
- Threshold and window rules: snooze conditions (007, 011–013), escalation (015/016), 7-day decay (020), auto-resolve (030/031), 5-second regression guard (026).
- Decision tables: regression vs. release ordering (027), resolve-in-next-release (023).
- Eventual/asynchronous completion: 018, 020, 029, 030.
- Races resolved by guarded writes with conditional side effects: 017, 026, 030.
- Cross-feature coupling: priority (017, 021), commits/releases (024, 028, 029), notifications (033, 037).
- Emergent or anomalous combinations: 010, 034, 035.
- Open questions: 006, 036.

## Hardest to represent
1. **One rule, several realisations.** Snooze expiry is implemented by a read-time override, a per-event check and a 5-minute cron; they disagree in corner cases (019, 035). A single requirement sentence hides that.
2. **Guarded transitions.** "Becomes X unless someone else changed it first, and only the winner emits side effects" (017, 026).
3. **Approximate-by-design thresholds.** Cache counters as sound lower bounds, 60 s caches, debounce options (012, 013, 015) — the guarantee is a bound, not an output.
4. **Relative anchors.** "Next release" depends on versioning scheme, feature flag and the moment of evaluation (023, 027).
5. **Negatives and emergent states** that exist only as the composition of rules (010, 025, 034) and cannot be cited positively.
6. **Request cardinality changing semantics** (bulk vs. single: 005, 033).

## Evidence quality
179 evidence entries, all exact per validator. Most explicit observations pair code with a named test. Product documentation is not in this repository, so "intended" rests on tests, serializer help texts, docstrings and comments. Inferred observations (010, 017, 019, 025, 034, 035, 037) are compositions of code I read end to end but did not run; each states this in `uncertainty`. Some tests are cited by name without reading their body (flagged in the observation).

## Conflicts noted
- UI text "weekly forecast" vs. code comparing the current clock-hour count with a daily forecast value (015).
- Docstrings "upto 50 subtasks" vs. constant 250 (020).
- Priority lock honoured on escalation but not on the escalating→ongoing reset (021).
- `resolvedInNextRelease` mapped to UNRESOLVED in a constant yet handled as a resolve (022).
- Three spellings of "until escalating", not all declared in the validator (006).
- Zero-valued conditions treated as present in one function and absent in another (010).

## Limitations
No execution, so emergent findings are unverified hypotheses. Helpers outside the boundary were not read (semver detection, release ordering, forecast generation). The issue-platform status-change path and integration-driven status sync may add transitions not captured. Feature-flag variants were read only for release ordering.

## Coverage estimate
For the bounded area: roughly 65–75% of distinct behavioral rules, by my estimate. Reasoning: the main write paths for `status`/`substatus` in the listed files were read in full, and a subset of the relevant tests was inspected by name or body. The untouched remainder is mainly the status-change consumer, open periods, the finalized-order release path details, and the windowed snooze cache tests. For Sentry as a whole: well under 1%.

_(Saved by the research lead from the researcher's final message.)_
