from _dsl import *

# Sentry issue status lifecycle (held-out sample B: 15 observations). Hand-encoded, frozen representation.
UPDATE = "call:issue_update"                  # issue-update helper behind the public issue-update API
SAVE = "event:group_pre_save"
POST = "job:post_process"                     # per-event post-processing of an existing issue
INGEST = "event:event_ingested"
SCHED = "schedule:*/10 * * * *"
AUTO = "job:auto_resolve_project_issues"
RESOLVED_SIG = "event:issue_resolved"
SEN_ALL = ["SEN-002", "SEN-005", "SEN-008", "SEN-010", "SEN-014", "SEN-015", "SEN-022", "SEN-023", "SEN-024",
           "SEN-026", "SEN-030", "SEN-031", "SEN-032"]


def to(status, substatus):
    return [set_("group.status", f"'{status}'"), set_("group.substatus", "null" if substatus is None else f"'{substatus}'")]


# ---------------------------------------------------------------- SEN-002
term("SEN-002.status", "group.status", "state", "enum", values=["UNRESOLVED", "RESOLVED", "IGNORED"], obs=SEN_ALL,
     gloss="stored issue status; only the values named in the sampled observations (IGNORED = archived)")
term("SEN-002.sub", "group.substatus", "state", "enum",
     values=["NEW", "ONGOING", "ESCALATING", "REGRESSED", "UNTIL_ESCALATING", "UNTIL_CONDITION_MET", "FOREVER"],
     obs=SEN_ALL, gloss="null when the status has no substatus (RESOLVED)")
LEGAL = "group.substatus in allowed_substatuses(group.status)"
cons("SEN-002.inv", "invariant", mod="should", holds=LEGAL, intent="intended",
     label="status/substatus consistency: intended, NOT enforced",
     note="aspirational: stated and monitored (logged) but not guaranteed; a TODO plans a ValueError")
rule("SEN-002.1", on=SAVE, actor="system", if_=["not (" + LEGAL + ")"],
     then=[emit("log:error", note="e.g. 'Invalid substatus for IGNORED group.'"),
           respond(error="ValueError", neg=True, note="planned by a TODO, not raised today"),
           emit("event:group_saved", note="the save proceeds")],
     rel=[rel("contrasts", "SEN-002.noguard")], label="illegal substatus on save: only logged, save proceeds")
cons("SEN-002.noguard", "absence", of="guard", on=SAVE, expr=LEGAL,
     label="pre-save hook does not block an illegal status/substatus pair")

# ---------------------------------------------------------------- SEN-005
term("SEN-005.days", "const.ongoing.transition_after", "constant", "duration", unit="d", default=7,
     gloss="TRANSITION_AFTER_DAYS")
G5 = "sen.infer_unresolved_substatus"
UNRES = ["req.status == 'unresolved'", "req.substatus == null"]
ONE = "req.groups.count == 1"
rule("SEN-005.1", on=UPDATE, actor="user", group=G5,
     if_=UNRES + [ONE, "group.status == 'IGNORED'", "now - group.first_seen < const.ongoing.transition_after"],
     then=to("UNRESOLVED", "NEW"), label="unignored within 7 days of first seen -> NEW", ev=[0, 2, 3])
rule("SEN-005.2", on=UPDATE, actor="user", group=G5,
     if_=UNRES + [ONE, "group.status == 'IGNORED'", "now - group.first_seen >= const.ongoing.transition_after"],
     then=to("UNRESOLVED", "ONGOING"), label="unignored later -> ONGOING")
rule("SEN-005.3", on=UPDATE, actor="user", group=G5, if_=UNRES + [ONE, "group.status == 'RESOLVED'"],
     then=to("UNRESOLVED", "REGRESSED"), label="previously RESOLVED -> REGRESSED", ev=[4],
     note="labelled REGRESSED although no regression event occurred")
rule("SEN-005.4", on=UPDATE, actor="user", group=G5,
     if_=UNRES + [ONE, "group.status not in ['IGNORED', 'RESOLVED']"], then=to("UNRESOLVED", "ONGOING"),
     label="otherwise -> ONGOING")
rule("SEN-005.5", on=UPDATE, actor="user", group=G5, if_=UNRES + ["req.groups.count > 1"],
     not_required=["group.status == 'IGNORED'", "group.status == 'RESOLVED'",
                   "now - group.first_seen < const.ongoing.transition_after"],
     then=to("UNRESOLVED", "ONGOING"), intent="unclear", ev=[1],
     label="bulk update: every issue gets ONGOING", note="read from code only (the len == 1 guard)")
example("SEN-005.e1", of="SEN-005.1", given={"test": "test_unresolve_new_group"},
        expect={"group.substatus": "NEW"}, ev=[3])
example("SEN-005.e2", of="SEN-005.3", given={"test": "test_unresolve_regressed_group"},
        expect={"group.substatus": "REGRESSED"}, ev=[4])

# ---------------------------------------------------------------- SEN-006 (open question)
UE = "req.status_details['untilEscalating']"
cons("SEN-006.reads", "absence", of="evidence",
     expr="'the public issue-update API can deliver statusDetails untilEscalating'",
     searched=["status_change.py (inference)", "activity payload", "statusDetails validator", "archive.tsx (web UI)",
               "tests/sentry/issues/test_status_change.py"],
     label="'untilEscalating' reachability via the public API not established")
rule("SEN-006.infer", on="call:infer_substatus", via="internal", if_=[UE + " == true"],
     then=[emit("event:until_escalating_branch", note="the branch whose reachability over HTTP is in question")],
     ep="explicit", label="inference code reads statusDetails['untilEscalating']", ev=[0, 4])
rule("SEN-006.activity", on=UPDATE, via="internal",
     then=[set_("activity.data['ignoreUntilEscalating']", "req.status_details['ignoreUntilEscalating']")],
     ep="explicit", label="activity payload reads 'ignoreUntilEscalating'", ev=[1])
cons("SEN-006.undeclared", "absence", of="operation", on=UPDATE, via=None,
     expr="'statusDetails validator declares untilEscalating or ignoreUntilEscalating'", ep="explicit",
     label="request validator declares neither key", ev=[2])
rule("SEN-006.ui", on="ui:archive until escalating", actor="user",
     then=[emit("call:issue_update", note="substatus=archived_until_escalating with empty statusDetails")],
     ep="explicit", label="web UI requests it via substatus, not statusDetails", ev=[3])
caveat("SEN-006.q", "open_question",
       "Is the 'untilEscalating' status detail reachable through the public issue-update API? The inference code "
       "reads statusDetails['untilEscalating'], the activity payload reads 'ignoreUntilEscalating', the request "
       "validator declares neither key, and the web UI sends substatus=archived_until_escalating with empty "
       "statusDetails.",
       about=["SEN-006.reads", "SEN-006.infer", "SEN-006.activity", "SEN-006.undeclared", "SEN-006.ui"],
       topic=[UPDATE, "req.status_details", "group.substatus"],
       looked_at=["src/sentry/issues/status_change.py", "validators/status_details.py",
                  "static/app/components/actions/archive.tsx", "tests/sentry/issues/test_status_change.py"])
sides("SEN-006",
      side("code:substatus inference", "reads statusDetails['untilEscalating']", field="spelling",
           value="untilEscalating", ev=0),
      side("code:activity payload", "reads 'ignoreUntilEscalating'", field="spelling", value="ignoreUntilEscalating",
           ev=1),
      side("ui", "sends substatus=archived_until_escalating", field="spelling",
           value="substatus=archived_until_escalating", ev=3),
      side("docstring:archive-until-escalating handler", "mentions 'archiveDuration: until_escalating'",
           field="spelling", value="archiveDuration: until_escalating"))

# ---------------------------------------------------------------- SEN-008
rule("SEN-008.1", on=UPDATE, actor="user", if_=["req.status == 'ignored'", "not req.status_details.has_condition"],
     then=to("IGNORED", "FOREVER") + [
         delete("group_snooze", where="snooze.group_id in req.group_ids", note="any existing snooze"),
         create("group_history:ARCHIVED_FOREVER"),
         respond(body={"status": "ignored", "statusDetails": {}})],
     label="archive forever: delete snooze, IGNORED/FOREVER")
example("SEN-008.e1", of="SEN-008.1", given={"snooze.exists": True, "req.status": "ignored"},
        expect={"snooze.exists": False}, ev=[1])

# ---------------------------------------------------------------- SEN-010
term("SEN-010.cnt", "req.ignore_count", "input", "int", min=0, gloss="statusDetails.ignoreCount (validator min 0)",
     ev=[3])
defn("SEN-010.present", "archive.condition_present", "req.ignore_count != null", ev=[0],
     label="substatus inference: 'is not None' counts as a condition",
     note="code tests every field in IGNORED_CONDITION_FIELDS; ignoreCount is the worked case")
defn("SEN-010.snooze", "snooze.count", "if(req.ignore_count == 0 or req.ignore_count == null, null, req.ignore_count)",
     label="snooze builder: falsy value treated as absent", ev=[1])
rule("SEN-010.1", on=UPDATE, if_=["req.status == 'ignored'", "req.ignore_count == 0"],
     then=to("IGNORED", "UNTIL_CONDITION_MET") + [create("group_snooze", neg=True)],
     rel=[rel("derived_from", "SEN-010.cnt"), rel("derived_from", "SEN-010.present"),
          rel("derived_from", "SEN-010.snooze")],
     label="EMERGENT: ignoreCount=0 -> UNTIL_CONDITION_MET with no snooze row")
rule("SEN-010.2", on=POST, if_=["group.substatus == 'UNTIL_CONDITION_MET'", "not snooze.exists"],
     then=[set_("group.status", "'UNRESOLVED'", neg=True)],
     rel=[rel("derived_from", "SEN-010.1"), rel("derived_from", "SEN-014.keep")], ev=[2],
     label="such an issue behaves like archived-forever",
     note="un-archiving on events requires a snooze row; labelled 'until condition met' nonetheless")
example("SEN-010.e1", of=["SEN-010.present", "SEN-010.snooze"], given={"req.ignore_count": 0},
        expect={"archive.condition_present": True, "snooze.count": None},
        note="composed from code; no test exercises ignoreCount=0 end to end")
sides("SEN-010",
      side("SEN-004 (substatus inference)", "zero counts as a present condition (is not None)", field="zero",
           value="present"),
      side("SEN-007 (snooze builder)", "zero is treated as absent (falsy)", field="zero", value="absent"))

# ---------------------------------------------------------------- SEN-012
term("SEN-012.count", "snooze.count", "state", "int", unit="events", gloss="threshold of a count-within-window snooze",
     rel=[rel("contrasts", "SEN-010.snooze")])
term("SEN-012.window", "snooze.window", "state", "int", unit="min", gloss="window of the snooze, in minutes")
CHECK = "call:snooze.is_valid"
G12 = "sen.snooze_window_check"
W = ["snooze.window != null"]
rule("SEN-012.1", on=CHECK, actor="system", group=G12, seq=1, if_=W,
     then=[set_("snooze.cache_counter", "snooze.cache_counter + 1")], label="per-snooze cache counter ++ on every check")
rule("SEN-012.2", on=CHECK, actor="system", group=G12, seq=2, if_=W + ["snooze.cache_counter < snooze.count"],
     then=[respond(body="true", note="snooze declared still valid"), emit("query:timeseries_event_count", neg=True)],
     label="below threshold: valid without querying the store", ev=[0])
rule("SEN-012.3", on=CHECK, actor="system", group=G12, seq=3, if_=W + ["snooze.cache_counter >= snooze.count"],
     then=[emit("query:timeseries_event_count", note="real event count over the last snooze.window minutes"),
           respond(body="false", if_="event_count_within(snooze.window) >= snooze.count", note="snooze is lifted")],
     label="at/after threshold: fetch real count; lift when rate >= count")
rule("SEN-012.4", on=CHECK, actor="system", group=G12, seq=3, if_=W + ["not snooze.cache_counter.exists"],
     then=[emit("query:timeseries_event_count", note="fallback: sentinel +inf when the cache key does not exist")],
     label="missing cache key falls back to querying")
defn("SEN-012.ttl", "snooze.cache_counter.ttl", "snooze.window * 60s", ev=[1],
     note="deliberately over-long: 'rather over-estimate and call Snuba more often than under-estimate and not trigger'")
cons("SEN-012.sound", "invariant", holds="snooze.lifted implies event_count_within(snooze.window) >= snooze.count",
     ep="inferred", label="approximate by design: never lifts early",
     rel=[rel("derived_from", "SEN-012.2"), rel("derived_from", "SEN-012.3")])
cons("SEN-012.assume", "invariant", mod="should", holds="snooze.check_calls == group.event_count", ev=[2],
     label="assumption: the check runs once per event",
     note="stated assumption (post-processing), not enforced: 'so we can assume that the call-count == event count'")

# ---------------------------------------------------------------- SEN-014
G14 = "sen.post_process_snooze"
defn("SEN-014.flag0", "job.has_reappeared", "not group.is_new", ev=[2], label="has_reappeared starts as 'not new'",
     note="later narrowed by SEN-014.keep/until/cond to mean 'was un-archived by this event'")
rule("SEN-014.skip", on=POST, actor="system", group=G14, seq=1, if_=["job.is_reprocessed or group.is_new"],
     then=[none(note="the step is skipped entirely")], ev=[1],
     label="skipped for reprocessed events and events that created the issue")
rule("SEN-014.keep", on=POST, actor="system", group=G14, seq=2, if_=["not snooze.exists or snooze.still_valid"],
     then=[set_("job.has_reappeared", "false"), set_("group.status", "'UNRESOLVED'", neg=True),
           delete("group_snooze", neg=True)], ev=[4], label="no snooze / snooze still holds: nothing changes")
EXPIRED = ["group.status == 'IGNORED'", "snooze.exists", "not snooze.still_valid"]
COMMON14 = [delete("group_snooze"), emit("event:issue_unignored", note="signal; transition_type='automatic'"),
            set_("job.has_reappeared", "true", note="flag for downstream alert evaluation")]
rule("SEN-014.until", on=POST, actor="system", group=G14, seq=3, if_=EXPIRED + ["snooze.until != null"],
     not_required=["snooze.tripped_condition == 'until'"],
     then=to("UNRESOLVED", "ONGOING") + COMMON14 + [create("activity:SET_UNRESOLVED")], ev=[0, 3],
     label="expired snooze with a time limit -> UNRESOLVED/ONGOING",
     note="depends on the kind of condition configured, not on which one tripped (code reading)")
rule("SEN-014.cond", on=POST, actor="system", group=G14, seq=3, if_=EXPIRED + ["snooze.until == null"],
     then=to("UNRESOLVED", "ESCALATING") + COMMON14 + [
         set_("job.has_escalated", "true", note="flag for downstream alert evaluation"),
         create("activity:SET_ESCALATING", note="with expired_snooze details")], ev=[0],
     label="expired count / user-count snooze -> UNRESOLVED/ESCALATING")
example("SEN-014.e1", of="SEN-014.until", given={"test": "test_invalidates_snooze"},
        expect={"group.substatus": "ONGOING"}, ev=[3])
example("SEN-014.e2", of="SEN-014.keep", given={"test": "test_maintains_valid_snooze", "snooze.still_valid": True},
        expect={"snooze.exists": True}, ev=[4])

# ---------------------------------------------------------------- SEN-015
term("SEN-015.age", "const.escalation.min_age", "constant", "duration", unit="h", default=24,
     gloss="MAX_NEW_ESCALATION_AGE_HOURS; age since first_seen", ev=[1])
term("SEN-015.ttl", "const.escalation.count_cache_ttl", "constant", "duration", unit="s", default=60,
     gloss="GROUP_HOURLY_COUNT_TTL: the hourly count is cached this long (decision stale by design)", ev=[4])
term("SEN-015.dflt", "const.escalation.default_forecast", "constant", "int", unit="events/day", default=10,
     gloss="ONE_EVENT_FORECAST: [10] * 14", ev=[5])
defn("SEN-015.count", "group.hourly_count", "count_where(group.events, event.datetime >= floor_hour(now))", ev=[3],
     label="events in the current clock hour",
     note="window = start of the current clock hour .. now, not a rolling 60 minutes; cached for "
          "const.escalation.count_cache_ttl")
defn("SEN-015.fc", "forecast.today", "const.escalation.default_forecast", if_=["not forecast.stored"], ev=[5],
     label="no stored forecast: default 10 per day")
UE15 = ["group.status == 'IGNORED'", "group.substatus == 'UNTIL_ESCALATING'"]
DET = "issue_type.escalation_detection_enabled"
rule("SEN-015.1", on=POST, actor="system",
     if_=UE15 + [DET, "now - group.first_seen >= const.escalation.min_age", "group.hourly_count > forecast.today"],
     then=to("UNRESOLVED", "ESCALATING") + [create("activity:SET_ESCALATING", note="records the forecast")],
     label="hourly count above today's forecast -> ESCALATING", ev=[2, 6])
rule("SEN-015.young", on=POST, actor="system",
     if_=UE15 + [DET, "now - group.first_seen < const.escalation.min_age"],
     then=[none(note="escalation check skipped; falls through to the snooze check (SEN-014)")], ev=[0, 7],
     label="issues younger than 24 hours skip this check")
rule("SEN-015.off", on=POST, actor="system", if_=["not " + DET], then=[none(note="the whole step is skipped")],
     label="issue types with escalation detection disabled")
rule("SEN-015.regen", on=POST, actor="system", if_=UE15 + ["not forecast.stored"],
     then=[emit("job:generate_forecast", timing="async")], label="missing forecast: regeneration scheduled", ev=[5])
cons("SEN-015.blind", "absence", of="transition", target="group.substatus", from_="UNTIL_ESCALATING", to="ESCALATING",
     if_=["now - group.first_seen < const.escalation.min_age"], ep="inferred",
     rel=[rel("see", "SEN-015.1"), rel("derived_from", "SEN-015.young"), rel("derived_from", "SEN-014.keep")],
     label="UNTIL_ESCALATING issue cannot escalate before it is a day old",
     note="the snooze check finds no snooze; the 'new -> escalating' detector only acts on substatus NEW (SEN-016)")
example("SEN-015.e1", of="SEN-015.1", given={"forecast.today": 0}, expect={"activity.data.forecast": 0}, ev=[6])
example("SEN-015.e2", of="SEN-015.young", given={"group.is_young": True}, expect={"is_escalating.called": False},
        ev=[7])
sides("SEN-015",
      side("ui", "When events exceed their weekly forecast", field="forecast.period", value="weekly", ev=8),
      side("code", "current clock-hour count compared with a single daily forecast value", field="forecast.period",
           value="daily", ev=2),
      side("docstring", "events a group has had today in the last hour", field="window", value="last hour"),
      side("code", "query window is start-of-current-hour..now", field="window", value="floor_hour(now)..now", ev=3))

# ---------------------------------------------------------------- SEN-022
RV = "req.resolve_variant"
term("SEN-022.rv", RV, "input", "enum", values=["now", "in_next_release", "in_release", "in_commit"],
     obs=["SEN-022", "SEN-023", "SEN-024"], gloss="variant of manual resolution selected by the request")
term("SEN-022.rel", "req.status_details['inRelease']", "input", "string", gloss="release version; 'latest' is allowed "
     "and means the latest release", ev=[4])
defn("SEN-022.isres", "req.is_resolve", "req.status in ['resolved', 'resolvedInNextRelease']",
     label="the request asks for a resolution")
_v = [("next", "'in_next_release'", "req.status == 'resolvedInNextRelease' or req.status_details['inNextRelease']"),
      ("rel", "'in_release'", "req.status_details['inRelease'] != null"),
      ("commit", "'in_commit'", "req.status_details['inCommit'] != null"),
      ("now", "'now'", "'none of the other variants selected'")]
for _i, (_l, _e, _c) in enumerate(_v):
    defn("SEN-022.v_" + _l, RV, _e, if_=["req.is_resolve", _c],
         rel=[rel("contrasts", "SEN-022.v_" + o[0]) for o in _v[:_i]] or None, ev=[0] if _l == "next" else None)
rule("SEN-022.multi", on=UPDATE, actor="user",
     if_=[RV + " in ['in_next_release', 'in_release', 'in_commit']", "req.groups.project_count > 1"],
     then=[respond(400, message="Cannot set resolved for multiple projects.")], ev=[1],
     label="release/commit variants: single project only")
rule("SEN-022.plain", on=UPDATE, actor="user", if_=[RV + " == 'now'", "req.groups.project_count > 1"],
     then=[respond(400, neg=True)], label="plain resolve is allowed across projects")
rule("SEN-022.skip", on=UPDATE, actor="user", if_=["req.is_resolve", "group.status == 'RESOLVED'"],
     then=[none(), create("activity", neg=True), emit(RESOLVED_SIG, neg=True), create("group_resolution", neg=True)],
     ev=[2], label="already-resolved issues are skipped")
rule("SEN-022.ok", on=UPDATE, actor="user", if_=["req.is_resolve", "group.status != 'RESOLVED'"],
     then=to("RESOLVED", None) + [set_("group.resolved_at", "now"),
                                  respond(body={"status": "resolved", "statusDetails": {}})], ev=[3, 5],
     label="success: RESOLVED, substatus cleared, resolved_at set")
cons("SEN-022.idem", "idempotency", guarantee="idempotent", on=UPDATE, key="group.id", if_=["req.is_resolve"],
     rel=[rel("derived_from", "SEN-022.skip")], ep="inferred",
     note="re-resolving 'in release X' an already resolved issue does not change its resolution record")
sides("SEN-022",
      side("code:STATUS_UPDATE_CHOICES", "request value 'resolvedInNextRelease' maps to UNRESOLVED",
           field="group.status", value="UNRESOLVED"),
      side("code:resolve branch", "the request is handled by the resolve branch and the issue ends RESOLVED",
           field="group.status", value="RESOLVED", ev=0))

# ---------------------------------------------------------------- SEN-023
term("SEN-023.semver", "project.follows_semver", "predicate", "bool",
     gloss="decided by a helper not read here; looks at recent releases, so the answer can change over time")
term("SEN-023.flag", "config.features.release_resolution_finalized_order", "config", "bool",
     gloss="feature flag organizations:release-resolution-finalized-order; selects the release ordering used by "
           "SEN-023.nonsemver")
G23 = "sen.resolve_in_next_release"
NEXT = [RV + " == 'in_next_release'"]
rule("SEN-023.norel", on=UPDATE, actor="user", group=G23, seq=1, if_=NEXT + ["project.release_count == 0"],
     then=[respond(400, error="no_releases"), set_("group.status", "'RESOLVED'", neg=True)], ev=[0, 3],
     label="no release in the project: 400 no_releases")
rule("SEN-023.semver_now", on=UPDATE, actor="user", group=G23, seq=2,
     if_=NEXT + ["project.release_count >= 1", "project.follows_semver", "group.current_release != null"],
     then=to("RESOLVED", None) + [create("group_resolution"), set_("resolution.type", "'in_release'"),
                                  set_("resolution.status", "'resolved'"),
                                  set_("resolution.release", "group.current_release",
                                       note="anchor; compared later as '> current version'")], ev=[1, 2],
     label="semver short-circuit: in_release / resolved at current release")
rule("SEN-023.nonsemver", on=UPDATE, actor="user", group=G23, seq=3,
     if_=NEXT + ["project.release_count >= 1", "not project.follows_semver", "release.successor_of_last_seen != null"],
     then=to("RESOLVED", None) + [create("group_resolution"), set_("resolution.type", "'in_release'"),
                                  set_("resolution.status", "'resolved'"),
                                  set_("resolution.release", "release.successor_of_last_seen"),
                                  set_("activity.version", "release.successor_of_last_seen.version")], ev=[5],
     rel=[rel("depends_on", "SEN-023.flag")],
     label="non-semver with an existing newer release: in_release",
     note="successor = a release newer than the last release the issue was seen in")
rule("SEN-023.base", on=UPDATE, actor="user", group=G23, seq=4, if_=NEXT + ["project.release_count >= 1"],
     then=to("RESOLVED", None) + [create("group_resolution"), set_("resolution.type", "'in_next_release'"),
                                  set_("resolution.status", "'pending'"),
                                  set_("resolution.release", "project.latest_release", note="anchor"),
                                  set_("activity.version", "''")], ev=[4],
     label="base case: in_next_release / pending, anchored at latest release")
example("SEN-023.e1", of="SEN-023.norel", given={"project.release_count": 0},
        expect={"resp.status": 400, "response.data.code": "no_releases"}, ev=[3])
example("SEN-023.e2", of="SEN-023.base", given={"test": "test_set_resolved_in_next_release"},
        expect={"resolution.status": "pending"}, ev=[4])

# ---------------------------------------------------------------- SEN-024
COMMIT = [RV + " == 'in_commit'"]
rule("SEN-024.1", on=UPDATE, actor="user", if_=COMMIT,
     then=[set_("group.status", "'RESOLVED'"),
           create("group_link", note="ensured (get-or-create): from the issue to the commit"),
           set_("group_link.relationship", "'resolves'"),
           create("activity:SET_RESOLVED_IN_COMMIT"), create("group_history:SET_RESOLVED_IN_COMMIT")], ev=[1, 2],
     label="resolve in commit: RESOLVED + 'resolves' link + activity")
rule("SEN-024.released", on=UPDATE, actor="user", if_=COMMIT + ["commit.release_count > 0"],
     then=[create("group_resolution"), set_("resolution.type", "'in_release'"), set_("resolution.status", "'resolved'"),
           set_("resolution.release", "most_recent_release_matching_commit(projects, commit)")], ev=[0],
     label="commit already released: also in_release / resolved",
     note="as if the user had chosen 'in release'; rests on code and a code comment (test not read)")
rule("SEN-024.unreleased", on=UPDATE, actor="user", if_=COMMIT + ["commit.release_count == 0"],
     then=[create("group_resolution", neg=True)], label="no release contains the commit: no resolution record",
     note="regression behaviour of this state is governed by SEN-028")
example("SEN-024.e1", of="SEN-024.1", given={"commit.release_count": 0},
        expect={"group_link.relationship": "resolves"}, ev=[2])

# ---------------------------------------------------------------- SEN-026
term("SEN-026.win", "const.regression.race_window", "constant", "duration", unit="s", default=5,
     gloss="added to the regression window to account for races", ev=[0])
defn("SEN-026.date", "regression.date", "max(event.datetime, group.last_seen)")
WON = "event:regression_write_won"
rule("SEN-026.1", on=INGEST, actor="system",
     if_=["group.status == 'RESOLVED'", "not resolution.event_release_not_newer",
          "not commit_resolution.pending_release",
          "not (group.active_at >= regression.date - const.regression.race_window)"],
     then=to("UNRESOLVED", "REGRESSED") + [emit(WON, if_="regression.write_applied")], ev=[0, 1, 4, 5],
     label="event into a RESOLVED issue reopens it as REGRESSED",
     note="guarded write (compare-and-set): applies only if the row is still RESOLVED. Exceptions: "
          "(a) release not newer than the fix = SEN-027, (b) commit resolution pending release = SEN-028")
rule("SEN-026.2", on=WON, actor="system",
     then=[emit("event:issue_unresolved", note="signal; transition_type automatic"), delete("group_resolution"),
           create("activity:SET_REGRESSION", note="event id, release version, resolved-in version when known"),
           create("group_history:REGRESSED"), emit("integration:status_sync", to="outbound"),
           create("open_period", note="a NEW open period"),
           set_("open_period.date_started", "activity.datetime", note="starts at the regression")], ev=[2, 3, 4],
     label="side effects only for the first event that wins the write")
cons("SEN-026.once", "idempotency", guarantee="at_most_once", on=INGEST, key="group.id",
     scope="side effects per regression, under concurrent events", rel=[rel("derived_from", "SEN-026.2")], ev=[2])
rule("SEN-026.3", on=INGEST, actor="system",
     if_=["group.status == 'RESOLVED'", "group.active_at >= regression.date - const.regression.race_window"],
     then=[set_("group.status", "'UNRESOLVED'", neg=True)], ep="inferred",
     label="event within ~5 s of active_at does not regress the issue")
rule("SEN-026.4", on=INGEST, actor="system", mod="may", if_=["group.status == 'RESOLVED'", "not regression.write_applied"],
     then=[set_("group_in_memory.substatus", "'REGRESSED'")], ep="inferred",
     label="in-memory group may show REGRESSED when the write lost",
     note="later steps of the same ingestion may see REGRESSED while is_regression is False")

# ---------------------------------------------------------------- SEN-030
term("SEN-030.age", "config.project.resolve_age", "config", "int", unit="h", min=0,
     gloss="project option sentry:resolve_age (resolveAge), hours; 0 or empty disables auto-resolve", ev=[4],
     obs=["SEN-030", "SEN-031"])
term("SEN-030.int", "const.auto_resolve.min_interval", "constant", "duration", unit="s", default=600,
     gloss="TEN_MINUTES: a project is not enqueued again if it ran within this interval", ev=[0])
term("SEN-030.chunk", "const.auto_resolve.chunk", "constant", "int", unit="issues", default=1000,
     gloss="issues processed per run")
defn("SEN-030.cutoff", "auto_resolve.cutoff", "now - config.project.resolve_age * 1h", obs=["SEN-030", "SEN-031"])
REOPENED = "exists_activity(group, 'SET_UNRESOLVED', activity.datetime > auto_resolve.cutoff)"
rule("SEN-030.sched", on=SCHED, actor="system",
     if_=["config.project.resolve_age > 0",
          "not (now - project.auto_resolve.last_run < const.auto_resolve.min_interval)"],
     then=[emit(AUTO, note="per-project work")], ev=[0, 5],
     label="every 10 minutes: enqueue projects with a resolve age")
rule("SEN-030.resolve", on=AUTO, actor="system",
     if_=["group.status == 'UNRESOLVED'", "issue_type.enable_auto_resolve",
          "group.last_seen <= auto_resolve.cutoff", "not " + REOPENED],
     then=[set_("group.status", "'RESOLVED'", timing="eventually"), set_("group.substatus", "null"),
           create("activity:SET_RESOLVED_BY_AGE"), create("group_history:AUTO_RESOLVED"),
           set_("open_period.status", "'closed'"), emit("integration:status_sync"), emit("analytics:auto_resolved"),
           emit(RESOLVED_SIG, note="generic signal with resolution_type 'autoresolve'")], ev=[1, 3, 6],
     label="auto-resolve by age",
     note="each resolve is a guarded write that re-checks all conditions; 'after N hours' really means some time "
          "after N hours (rate-limited scheduler, bounded batches)")
rule("SEN-030.chunked", on=AUTO, actor="system", if_=["chunk.found_count == const.auto_resolve.chunk"],
     then=[emit(AUTO, timing="scheduled", note="self-rescheduling with the same fixed cutoff")],
     label="chunked: 1000 per run, continues while a full chunk is found")
rule("SEN-030.cleanup", on=SCHED, actor="system",
     if_=["project.auto_resolve.bookkeeping.exists", "config.project.resolve_age == 0 or config.project.resolve_age == null"],
     then=[delete("project_option:auto_resolve_bookkeeping")],
     label="bookkeeping options deleted for projects without a resolve age")
cons("SEN-030.race", "invariant", mod="not_guaranteed", holds="'status write and Activity write are atomic'", ev=[2],
     label="acknowledged residual race",
     note="a reopening whose Activity is not yet committed can still race (code comment)")
cons("SEN-030.norec", "absence", of="effect", on=AUTO, effect=create("group_resolution"), ep="inferred",
     rel=[rel("see", "SEN-026.1")], label="auto-resolve creates no resolution record",
     note="so the next event of any release regresses the issue (per SEN-027)")
example("SEN-030.e1", of="SEN-030.resolve", given={"test": "ScheduleAutoResolutionTest.test_simple"},
        expect={"group.status": "RESOLVED"}, ev=[6])
example("SEN-030.e2", of="SEN-030.resolve",
        given={"test": "test_reopening_after_selection_preserves_status", "group.reopened_after_selection": True},
        expect={"group.status": "UNRESOLVED"}, ev=[7])

# ---------------------------------------------------------------- SEN-031
rule("SEN-031.1", on=AUTO, actor="system",
     if_=["group.status == 'UNRESOLVED'", "issue_type.enable_auto_resolve", "group.last_seen <= auto_resolve.cutoff",
          REOPENED],
     then=[set_("group.status", "'RESOLVED'", neg=True)], rel=[rel("exception_of", "SEN-030.resolve")], ev=[0, 2],
     label="reopening grants a fresh auto-resolve interval", note="even though last_seen is unchanged")
defn("SEN-031.idle", "group.idle_since", "max(group.last_seen, last_activity_time(group, 'SET_UNRESOLVED'))",
     ep="inferred", label="idle clock = max(last event, last reopening activity)",
     note="the two facts are kept in different tables")
rule("SEN-031.snooze", on="job:clear_expired_snoozes", actor="system", if_=["snooze.until <= now"],
     then=[create("activity:SET_UNRESOLVED", note="an archive-for-duration that expires counts as a reopening")],
     ev=[0, 3], label="snooze expiry via the periodic task resets the clock")
cons("SEN-031.only", "absence", of="guard", on=AUTO,
     expr="exists_activity(group, ['SET_REGRESSION', 'SET_ESCALATING', 'AUTO_SET_ONGOING'], activity.datetime > auto_resolve.cutoff)",
     label="only 'set unresolved' activities count as reopening",
     note="regressions and escalations are event-driven and refresh last_seen anyway (inference)")
rule("SEN-031.archived", on=AUTO, actor="system", if_=["group.status == 'IGNORED'"],
     then=[set_("group.status", "'RESOLVED'", neg=True)], ev=[1], rel=[rel("derived_from", "SEN-030.resolve")],
     label="archived issues are never auto-resolve candidates",
     note="the filter requires stored status UNRESOLVED")
example("SEN-031.e1", of="SEN-031.1", given={"config.project.resolve_age": 1, "since_reopen_min": 59},
        expect={"group.status": "UNRESOLVED"}, ev=[2], note="reopened via the API")
example("SEN-031.e2", of="SEN-030.resolve", given={"config.project.resolve_age": 1, "since_reopen_min": 60},
        expect={"group.status": "RESOLVED"}, ev=[2])

# ---------------------------------------------------------------- SEN-032
rule("SEN-032.1", on=RESOLVED_SIG, actor="system",
     then=[delete("group_snooze", best_effort=True,
                  note="signal receiver invoked with send_robust outside the resolve transaction (best-effort is inferred)")],
     ev=[0, 3], label="resolving deletes the snooze", note="any 'issue_resolved' signal, including auto-resolve")
rule("SEN-032.2", on=UPDATE, actor="user", if_=["req.status in ['unresolved', 'ignored']"],
     not_required=["group.status_changed"],
     then=[delete("group_resolution", where="resolution.group_id in req.group_ids"),
           delete("group_link", where="group_link.relationship == 'resolves' and group_link.group_id in req.group_ids")],
     ev=[1, 2], label="unresolve/archive deletes resolution record and commit links",
     note="for every issue named in the request, including ones whose status did not change")
cons("SEN-032.inv1", "invariant", mod="should", holds="snooze.exists implies group.status == 'IGNORED'", ep="inferred",
     label="intended: a snooze exists only on an archived issue",
     note="maintained by scattered cleanup hooks, not by construction; post-processing logs a metric on violation")
cons("SEN-032.inv2", "invariant", mod="should", holds="resolution.exists implies group.status == 'RESOLVED'",
     ep="inferred", label="intended: a resolution record exists only on a resolved issue")
example("SEN-032.e1", of="SEN-032.1", given={"group.status": "IGNORED", "snooze.exists": True},
        expect={"snooze.exists": False}, ev=[3], note="test_resolve_ignored")
