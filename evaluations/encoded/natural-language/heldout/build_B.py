"""Encoder B: assemble part_B.jsonl (natural-language model, frozen) from observations/_heldout/sample_B.jsonl.

Mechanical (copied verbatim): claim -> text, uncertainty -> caveat text, conflicts -> conflict text,
hard_to_model -> modeling_note, evidence (+repo, sha), detail flattened to notes per ENCODING_GUIDE step 4.
Hand-written (this file): titles, modality tags, typed links with reasons, scenarios.
Run from the workspace root:  .venv/bin/python evaluations/encoded/natural-language/heldout/build_B.py
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "models", "natural-language"))
from adapter import canonical, MODALITY, STRONG_RELS, WEAK_RELS  # noqa: E402

SRC = os.path.join(ROOT, "observations", "_heldout", "sample_B.jsonl")
OUT = os.path.join(HERE, "part_B.jsonl")
ID = re.compile(r"\b(RED|FA|SEN)-(\d{3})\b")

# obs id -> (title, modality tags, [ "rel TARGET-OBS why" ])
A = {
"RED-001": ("Expired keys are reclaimed lazily on access and by a background active-expire scan", "must eventually", []),
"RED-002": ("Expiry boundary differs by path: lookup now > when; active cycle and past-time commands >=", "is-defined-as only-if", [
    "depends-on RED-001 compares the boundary used by the lazy and the active mechanism described there"]),
"RED-003": ("keyIsExpired reports nothing expired while loading or with allow_access_expired set", "must-not only-if", [
    "exception-of RED-001 in these two server states an access does not find a key expired, so lazy expiry does not happen",
    "refines RED-002 same keyIsExpired check; adds the states in which it always answers 'not expired'"]),
"RED-009": ("EXPIRE-family command with a non-future time deletes the key now (reply 1, 'del' event)", "must only-if", [
    "depends-on RED-002 'not in the future' is the checkAlreadyExpired comparison when <= command time snapshot",
    "depends-on RED-034 DEL versus UNLINK propagation is selected by lazyfree-lazy-expire",
    "exception-of RED-014 a non-future time is propagated as DEL/UNLINK instead of PEXPIREAT <ms>"]),
"RED-012": ("SET/SETEX/PSETEX/GETEX reject expire <= 0; the EXPIRE family treats it as 'delete now'", "must-not only-if", [
    "contrasts-with RED-009 the EXPIRE family accepts the zero and negative values rejected here and deletes the key"]),
"RED-014": ("TTL-setting commands are propagated to replicas and AOF as absolute millisecond timestamps", "must is-defined-as", []),
"RED-015": ("A replica does not delete expired keys on its own but hides them from reads", "must-not must eventually", [
    "exception-of RED-001 on a replica neither access nor a local scan reclaims the key; the master drives deletion",
    "depends-on RED-034 the master's synthesized deletion is DEL or UNLINK as chosen there"]),
"RED-017": ("Commands arriving over the replication link never treat keys as expired on the replica", "must-not only-if", [
    "refines RED-015 replicated writes operate on keys that are logically expired but still stored on the replica"]),
"RED-021": ("Fast expire cycle: when it is skipped; never within 2x its duration; stale-key estimate", "only-if must-not at-least is-defined-as", [
    "refines RED-001 when the fast variant of the background active expire cycle is allowed to run"]),
"RED-024": ("Config lazyexpire-nested-arbitrary-keys (default yes) gates lazy expiry in MULTI/Lua", "only-if must-not", [
    "exception-of RED-001 with the config set to no, an arbitrary-keys command inside MULTI/EXEC or Lua does not lazily delete expired keys"]),
"RED-025": ("While clients are paused, active and lazy expiration are suspended", "must-not only-if eventually", [
    "exception-of RED-001 both reclaim mechanisms are suspended during a client pause",
    "contrasts-with RED-015 same split between hidden-from-reads and still-stored, caused by a pause instead of the replica role"]),
"RED-029": ("GETEX is never propagated verbatim: PERSIST, DEL/UNLINK, PEXPIREAT <ms> or nothing", "must-not only-if", [
    "refines RED-014 full list of GETEX propagation forms, including those that are not a PEXPIREAT rewrite",
    "depends-on RED-034 DEL versus UNLINK is selected by lazyfree-lazy-expire",
    "see-also RED-012 GETEX rejects values <= 0, yet an elapsed EXAT/PXAT timestamp deletes the key"]),
"RED-031": ("WATCH/EXEC: a watched key that becomes logically expired, or gets EXPIRE, aborts EXEC", "must only-if must-not", [
    "depends-on RED-001 separates logical expiry from physical deletion by the lazy and active mechanisms"]),
"RED-034": ("Expiry deletion is synchronous DEL by default; UNLINK with lazyfree-lazy-expire yes", "must only-if", [
    "refines RED-001 how the reclaiming deletion is performed and propagated"]),
"RED-035": ("'expired' keyspace event is generated at actual deletion, not when the TTL reaches zero", "must eventually not-guaranteed", [
    "depends-on RED-001 the event is emitted by the lazy and active reclaim mechanisms and inherits their timing",
    "depends-on RED-009 a past-time EXPIRE emits 'del' as stated there",
    "see-also RED-015 replicas do not delete expired keys locally; whether the event fires there is not established"]),

"FA-001": ("A dependency declared more than once for one path operation is called once per request", "at-most-once must", [
    "depends-on FA-007 'the same dependency' means the same cache key; scope is a component of that key"]),
"FA-002": ("Depends(dep, use_cache=False) calls the dependency again instead of using the cached value", "must only-if", [
    "exception-of FA-001 use_cache=False opts a declaration out of the once-per-request cache"]),
"FA-007": ("Non-generator dependency: a differing explicit scope gives a different cache key", "is-defined-as", [
    "refines FA-001 a case in which the same callable is called once per distinct cache key in one request",
    "depends-on FA-008 without explicit scope a non-yield dependency has no computed scope (key component '')"]),
"FA-008": ("Default scope is \"request\" for yield dependencies; no computed scope for non-yield ones", "is-defined-as only-if", []),
"FA-009": ("Exit code timing: function scope before the response is sent, request scope after", "must is-defined-as only-if", [
    "depends-on FA-008 \"request\" is the default scope of a yield dependency"]),
"FA-012": ("A scope=\"lifespan\" dependency may only take lifespan-scoped dependencies as parameters", "only-if must-not", [
    "depends-on FA-014 a lifespan-scoped dependency is called at application startup, outside any request"]),
"FA-014": ("Lifespan dependency: called once at startup, shared by all requests, exit code at shutdown", "at-most-once must", [
    "contrasts-with FA-001 once per lifespan run and shared across requests, instead of once per request",
    "see-also FA-023 the same reverse-order teardown for yield dependencies inside a request"]),
"FA-016": ("Overrides for lifespan dependencies are looked up at startup, not at request time", "must only-if must-not", [
    "depends-on FA-014 the startup cache of lifespan values is described there"]),
"FA-023": ("Yield dependencies are torn down in reverse order of their setup (LIFO)", "must", [
    "depends-on FA-009 across scopes, function-scoped teardown precedes request-scoped teardown",
    "depends-on FA-002 'two uncached executions of the same dependency' relies on use_cache=False"]),
"FA-024": ("A path operation's exception is thrown into each entered yield dependency at its yield", "must only-if", [
    "depends-on FA-023 the dependencies receive the exception in their teardown order"]),
"FA-027": ("HTTPException in exit code: function scope gives the error (503), request scope keeps 200", "must only-if", [
    "depends-on FA-009 the outcome follows from exit code running before or after the response is sent",
    "contrasts-with FA-024 here the exception originates in the dependency's exit code, not in the path operation"]),
"FA-029": ("Exit code timing relative to the response changed in 0.106.0, 0.118.0 and 0.121.0", "is-defined-as", [
    "depends-on FA-009 states the current timing rule that the last two timeline entries describe"]),
"FA-035": ("A dependency whose parameters fail validation is not invoked; one 422 reports all errors", "must-not must", [
    "depends-on FA-023 valid sibling yield dependencies are entered and later torn down"]),
"FA-037": ("Declaration-time rules for Depends markers: AssertionError, last marker decides, TypeError", "must-not only-if is-defined-as", [
    "see-also FA-012 another error raised at declaration/registration time for an invalid Depends"]),
"FA-041": ("Documented hazard: a request can deadlock on a limited dependency it already holds", "not-guaranteed may", [
    "depends-on FA-002 the example needs use_cache=False so the dependency is acquired twice in one request",
    "see-also FA-009 a request-scoped dependency is released only after the response"]),

"SEN-002": ("Status/substatus consistency is NOT enforced: the pre-save hook only logs an error", "not-guaranteed may", [
    "see-also SEN-010 a stored state that the invariant's spirit would forbid"]),
"SEN-005": ("Unresolve without substatus: inferred from the previous status; bulk update gets ONGOING", "is-defined-as only-if", [
    "same-term SEN-026 REGRESSED here labels a manually reopened resolved issue; there it marks a regression by a new event",
    "contrasts-with SEN-014 automatic un-archiving chooses ONGOING/ESCALATING by snooze kind, not by previous status and 7-day age"]),
"SEN-006": ("Open: is the 'untilEscalating' status detail reachable through the public issue-update API", "unknown", [
    "see-also SEN-015 behaviour of the archived-until-escalating state that these request spellings are meant to select"]),
"SEN-008": ("Archive forever deletes any existing snooze; the issue ends in IGNORED/FOREVER", "must", [
    "see-also SEN-032 other bookkeeping deleted when an issue is archived"]),
"SEN-010": ("Emergent: ignoreCount=0 yields IGNORED/UNTIL_CONDITION_MET with no snooze row", "may not-guaranteed", [
    "depends-on SEN-014 un-archiving on events requires a snooze row",
    "contrasts-with SEN-008 behaves like archived-forever but is labelled 'until condition met' instead of FOREVER"]),
"SEN-012": ("Count-within-window snooze: the per-event check is approximate by design", "only-if at-least", [
    "refines SEN-014 how 'the snooze condition no longer holds' is decided for a count-within-window snooze"]),
"SEN-014": ("An event on an archived issue whose snooze no longer holds un-archives it", "must only-if", []),
"SEN-015": ("Archived-until-escalating: clock-hour event count above today's forecast escalates", "only-if at-least eventually", [
    "contrasts-with SEN-014 until-escalating issues are compared with a forecast; other archived issues are un-archived by their snooze"]),
"SEN-022": ("Manual resolve has four variants; release/commit variants are limited to one project (400)", "only-if must-not at-most-once", [
    "see-also SEN-032 resolving also deletes the issue's snooze"]),
"SEN-023": ("Resolve in next release: requires a release (400 'no_releases'); two short-circuits", "only-if must", [
    "refines SEN-022 the 'resolve in next release' variant in detail"]),
"SEN-024": ("Resolve in commit: RESOLVED, 'resolves' link; in_release record if a release contains it", "must only-if", [
    "refines SEN-022 the 'resolve in a commit' variant in detail",
    "see-also SEN-023 the in_release / resolved record type also produced there"]),
"SEN-026": ("Regression: a new event on a RESOLVED issue reopens it as UNRESOLVED/REGRESSED (5 s guard)", "must only-if at-most-once at-least", [
    "depends-on SEN-022 the RESOLVED state and resolution record come from manual resolution",
    "depends-on SEN-023 the resolution record consulted and deleted on regression is created there",
    "depends-on SEN-024 exception (b) concerns a commit resolution without a release"]),
"SEN-030": ("Auto-resolve by age: resolveAge hours, scheduler every 10 minutes, chunks of 1000", "eventually only-if at-most", [
    "contrasts-with SEN-022 manual resolution is a user request; this is the scheduled variant with resolution_type 'autoresolve'",
    "see-also SEN-026 what happens when an event arrives for a resolved issue"]),
"SEN-031": ("Reopening grants a fresh auto-resolve interval; only 'set unresolved' activities count", "only-if must-not at-least", [
    "refines SEN-030 details the 'set unresolved' activity exception to the last_seen cutoff",
    "see-also SEN-014 un-archiving by an event records SET_UNRESOLVED only for snoozes with a time limit"]),
"SEN-032": ("Status change cleans up the opposite state's bookkeeping (snooze vs. resolution records)", "must", [
    "depends-on SEN-030 auto-resolve sends the 'issue_resolved' signal that triggers the snooze deletion",
    "depends-on SEN-023 the release-resolution record deleted here is created there",
    "depends-on SEN-024 the 'resolves' commit links deleted here are created there",
    "see-also SEN-008 archiving forever deletes the snooze directly"]),
}

# (obs, title, text) -- every condition, number and message occurs in the claim of that observation
S = [
("RED-001", "Without active expiry, expired keys stay counted until read",
 "Given active expiry is disabled (DEBUG SET-ACTIVE-EXPIRE 0)\nAnd three keys with a 500 ms TTL\nWhen one second has passed and no command has accessed the keys\nThen the three keys are still counted in DBSIZE\nAnd they stay counted until a read (MGET) touches them"),
("RED-001", "With active expiry, expired keys disappear without access",
 "Given active expiry is on\nAnd three keys with a 500 ms TTL\nWhen the keys are not accessed\nThen they disappear from DBSIZE"),
("RED-009", "EXPIRE with a negative TTL deletes a key that had no TTL",
 "Given a master\nAnd a key foo that has no TTL\nWhen EXPIRE foo -10 LT is executed\nThen the reply is 1\nAnd the key is deleted immediately instead of an expiry being stored\nAnd a subsequent TTL returns -2\nAnd the keyspace event emitted is 'del'"),
("RED-012", "SET with a non-positive expire value is rejected",
 "Given a SET command with EX/PX/EXAT/PXAT\nWhen its expire value is <= 0\nThen the command is rejected with \"ERR invalid expire time in '<cmd>' command\""),
("RED-015", "Replica hides a logically expired key but still stores it",
 "Given a replica holding a key that is logically expired\nAnd the master's DEL for that key has not arrived\nWhen read commands are run on the replica\nThen EXISTS returns 0\nAnd PFCOUNT returns 0\nAnd DBSIZE is 1"),
("RED-025", "No expiry deletion while clients are paused",
 "Given clients are paused with CLIENT PAUSE ... WRITE\nAnd keys whose TTL elapses during the pause\nWhen a client reads those keys with GET\nThen GET returns nil\nAnd the keys are not deleted\nAnd the expired_keys statistic does not change"),
("RED-025", "Access after unpause expires the keys",
 "Given keys whose TTL elapsed while clients were paused\nWhen CLIENT UNPAUSE is issued and the keys are accessed\nThen the keys are expired\nAnd expired_keys increases by the number of keys"),
("RED-031", "A watched key that logically expires before EXEC aborts the transaction",
 "Given active expiry is disabled\nAnd a key that is not expired when WATCH is issued for it\nWhen the key is logically expired at the time EXEC runs and has not been physically deleted\nThen EXEC is aborted and returns nil"),
("RED-031", "A key already expired at WATCH time does not abort EXEC",
 "Given a key that is already logically expired when WATCH is issued for it\nWhen the key is later lazily deleted or FLUSHDB is run\nThen EXEC is not aborted"),
("FA-001", "A shared dependency is called once per request",
 "Given a dependency declared more than once for one path operation, directly and as a shared sub-dependency\nWhen one request is handled\nThen the framework calls the dependency only once for that request\nAnd passes the saved value to every dependant in that request\nAnd a second request calls the dependency again"),
("FA-002", "use_cache=False forces another call in the same request",
 "Given a dependency whose value was cached earlier in the same request\nWhen a declaration Depends(dep, use_cache=False) of that dependency is resolved\nThen the framework calls the dependency again for that declaration"),
("FA-009", "Order of cleanup with a StreamingResponse and background tasks",
 "Given a yield dependency, a path operation returning a StreamingResponse, and background tasks\nWhen the dependency is declared with scope=\"function\"\nThen the observable order is cleanup, stream body, background task\nAnd with scope=\"request\" the observable order is stream body, background task, cleanup"),
("FA-012", "Lifespan dependency with a Request parameter is refused at registration",
 "Given a dependency declared with scope=\"lifespan\" that has a Request parameter\nWhen the dependency is registered\nThen DependencyScopeError is raised"),
("FA-027", "Function-scoped exit code can replace the response",
 "Given a FUNCTION-scoped yield dependency whose exit code raises HTTPException\nWhen the path operation returns its result\nThen the client receives that error response instead of the path operation's result"),
("FA-027", "Request-scoped exit code cannot replace the response",
 "Given the identical yield dependency declared with scope=\"request\" whose exit code raises HTTPException\nWhen the path operation returns its result\nThen the client is left with the 200 result"),
("SEN-005", "Manually unresolving a resolved issue labels it REGRESSED",
 "Given a single issue whose previous status is RESOLVED\nWhen a user sets status=unresolved without a substatus for that one issue\nThen the substatus is REGRESSED"),
("SEN-005", "Unresolving a recently first-seen archived issue labels it NEW",
 "Given a single issue whose previous status is IGNORED\nAnd the issue was first seen less than 7 days ago\nWhen a user sets status=unresolved without a substatus for that one issue\nThen the substatus is NEW"),
("SEN-008", "Archive forever removes an existing snooze",
 "Given an issue that has an existing snooze\nWhen the issue is archived without any condition\nThen the snooze is deleted\nAnd the response has empty status details\nAnd the issue ends in IGNORED/FOREVER with GroupHistory ARCHIVED_FOREVER"),
("SEN-014", "An expired time snooze un-archives to ONGOING",
 "Given an existing archived issue with a snooze that had a time limit ('until' set) and whose condition no longer holds\nAnd an event that is not reprocessed and did not create the issue\nWhen the event is post-processed\nThen the issue becomes UNRESOLVED/ONGOING\nAnd the snooze row is deleted\nAnd an 'issue_unignored' signal with transition_type 'automatic' is sent\nAnd the event is flagged has_reappeared"),
("SEN-022", "Release-based resolve across projects is rejected",
 "Given selected issues that span more than one project\nWhen they are resolved in the next release, in a named release or in a commit\nThen the request is rejected with HTTP 400 'Cannot set resolved for multiple projects.'"),
("SEN-023", "Resolve in next release without any release",
 "Given a project that has no release\nWhen an issue is resolved in the next release\nThen the response is HTTP 400 with code 'no_releases'\nAnd the issue stays unresolved"),
("SEN-031", "A reopened issue gets a fresh auto-resolve interval",
 "Given a project with a 1-hour resolve age\nAnd an issue reopened via the API whose last_seen is unchanged\nWhen 59 minutes have passed since the reopening\nThen the issue is not auto-resolved\nAnd at 60 minutes it is auto-resolved"),
]


def mentioned(text):
    out = []
    for m in ID.finditer(text or ""):
        oid = f"{m.group(1)}-{m.group(2)}"
        if oid not in out:
            out.append(oid)
    return out


def flatten(value, label=""):
    """ENCODING_GUIDE step 4. Deviations from the designer's tools/build_data.py, both recorded in failures_B.jsonl:
    JSON null is written 'null' (guide silent), an empty object leaf is written '{}' instead of vanishing."""
    lab = label.replace("_", " ")
    if isinstance(value, dict):
        if not value and label:
            return [f"{lab}: {{}}"]
        out = []
        for k, v in value.items():
            out += flatten(v, f"{label}.{k}" if label else str(k))
        return out
    if isinstance(value, list):
        if all(not isinstance(x, (dict, list)) for x in value):
            return [f"{lab}: " + "; ".join(str(x) for x in value)]
        out = []
        for i, x in enumerate(value, 1):
            out += flatten(x, f"{label}[{i}]")
        return out
    if isinstance(value, bool):
        value = "true" if value else "false"
    if value is None:
        value = "null"
    return [f"{lab}: {value}"]


def main():
    rows = [json.loads(l) for l in open(SRC, encoding="utf-8")]
    assert len(rows) == 45 and set(A) == {r["id"] for r in rows}
    primary = {r["id"]: r["id"] + (".q" if r["epistemic"] == "unknown" else ".a") for r in rows}
    units, dropped = [], []
    for r in rows:
        title, mods, links = A[r["id"]]
        assert len(title) <= 90, (r["id"], len(title))
        mods = mods.split()
        assert all(m in MODALITY for m in mods), (r["id"], mods)
        pid = primary[r["id"]]
        src = {"repo": r["repo"], "sha": r["sha"], "researcher": r["researcher"]}
        ls = []
        for ln in links:
            rel, to, why = ln.split(" ", 2)
            assert rel in STRONG_RELS + WEAK_RELS and to in primary and to != r["id"], ln
            ls.append({"rel": rel, "to": primary[to], "why": why})
        for oid in mentioned(r["claim"]):
            if oid == r["id"]:
                continue
            if oid not in primary:
                dropped.append((r["id"], "claim", oid))
            else:
                assert primary[oid] in [l["to"] for l in ls], (r["id"], oid, "claim names it: needs a hand link")
        u = {"id": pid, "kind": "question" if r["epistemic"] == "unknown" else "assertion",
             "title": title, "text": r["claim"], "modality": mods,
             "epistemic": r["epistemic"], "intent": r["intent"], "obs": [r["id"]], "source": src,
             "links": ls, "notes": flatten(r.get("detail") or {}),
             "evidence": [{**e, "repo": r["repo"], "sha": r["sha"]} for e in r["evidence"]]}
        if r.get("hard_to_model"):
            u["modeling_note"] = r["hard_to_model"]
            for oid in mentioned(r["hard_to_model"]):
                if oid not in primary:
                    dropped.append((r["id"], "hard_to_model", oid))
        units.append(u)
        for field, letter, kind in (("uncertainty", "u", "caveat"), ("conflicts", "c", "conflict")):
            if r.get(field):
                sl = [{"rel": "about", "to": pid, "why": f"{field} recorded with the observation"}]
                for oid in mentioned(r[field]):
                    if oid == r["id"]:
                        continue
                    if oid in primary:
                        sl.append({"rel": "involves", "to": primary[oid], "why": "named in the text"})
                    else:
                        dropped.append((r["id"], field, oid))
                units.append({"id": f"{r['id']}.{letter}", "kind": kind, "title": "", "text": r[field],
                              "obs": [r["id"]], "source": dict(src), "links": sl})
    count, repo = {}, {r["id"]: r for r in rows}
    for obs, title, text in S:
        assert all(re.match(r"(Given|When|Then|And) ", line) for line in text.split("\n")), (obs, title)
        count[obs] = count.get(obs, 0) + 1
        r = repo[obs]
        assert r["epistemic"] != "unknown"
        units.append({"id": f"{obs}.s{count[obs]}", "kind": "scenario", "title": title, "text": text, "obs": [obs],
                      "source": {"repo": r["repo"], "sha": r["sha"], "researcher": "encoder-B",
                                 "origin": "hand-written from the assertion text; not executed"},
                      "links": [{"rel": "verifies", "to": primary[obs], "why": "scenario written from this assertion"}]})
    assert len({u["id"] for u in units}) == len(units)
    with open(OUT, "w", encoding="utf-8") as f:
        for u in units:
            f.write(canonical(u) + "\n")
    kinds = {}
    for u in units:
        kinds[u["kind"]] = kinds.get(u["kind"], 0) + 1
    report = {"units": len(units), "kinds": kinds, "links": sum(len(u["links"]) for u in units),
              "hand_links": sum(len(v[2]) for v in A.values()), "scenarios": len(S),
              "note_lines": sum(len(u.get("notes", [])) for u in units),
              "bytes": os.path.getsize(OUT),
              "references_to_observations_outside_the_sample_not_linked": dropped}
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
