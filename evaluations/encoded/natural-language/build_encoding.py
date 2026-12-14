"""Independent encoding of the blind edit list + the two evolution `before` sets for the
natural-language model, following models/natural-language/ENCODING_GUIDE.md.

Everything that is a judgement (titles, modality tags, links, what happens to caveats / conflicts /
scenarios, corrected note lines) is written by hand below; the script only assembles and checks shape.
Run from the workspace root:  .venv/bin/python evaluations/encoded/natural-language/build_encoding.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
DISCOVERY = os.path.join(ROOT, "models", "natural-language", "data", "discovery.jsonl")
EDITS = os.path.join(ROOT, "evaluations", "blind", "edits.jsonl")
EVO = os.path.join(ROOT, "experiments", "versioning", "evolution")

MODALITY = ("must", "must-not", "may", "only-if", "at-most", "at-least", "at-most-once",
            "eventually", "not-guaranteed", "is-defined-as", "unknown")


def flatten(value, label=""):
    """ENCODING_GUIDE step 4: detail -> note lines."""
    lab = label.replace("_", " ")
    if isinstance(value, dict):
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
    return [f"{lab}: {value}"]


# --------------------------------------------------------------------------- evolution base sets
# obs id -> (title, modality, [(rel, target obs, why)])
BASE = {
    "ACT-E01": ("To Budget formula: the held amount is the manual hold (`buffered`)", "is-defined-as",
                [("depends-on", "ACT-E08", "last month's overspending is the non-positive sum described there")]),
    "ACT-E02": ("Amount from last month is the unclamped previous To Budget plus the manual hold",
                "is-defined-as must-not",
                [("depends-on", "ACT-E01", "uses the previous month's To Budget and held amount defined there")]),
    "ACT-E03": ("Hold for next month: only with strictly positive To Budget, clamped, added to the hold",
                "only-if at-most at-least",
                [("depends-on", "ACT-E01", "the guard and the clamp read To Budget")]),
    "ACT-E04": ("Resetting the hold writes a manual hold of 0; nothing is held afterwards", "must",
                [("depends-on", "ACT-E01", "the consequence follows from the To Budget formula")]),
    "ACT-E05": ("To Budget menu: 'Hold for next month' is offered only when To Budget is greater than 0",
                "only-if",
                [("depends-on", "ACT-E03", "the hold action the menu item leads to")]),
    "ACT-E06": ("To Budget menu: 'Reset next month's buffer' is offered whenever the held amount is > 0",
                "only-if",
                [("depends-on", "ACT-E04", "the reset action the menu item runs"),
                 ("depends-on", "ACT-E11", "the 'for next month' figure the menu uses")]),
    "ACT-E07": ("Setting a carryover flag writes it from the start month through the latest existing month",
                "must not-guaranteed", []),
    "ACT-E08": ("Expense category: the carryover flag of month M decides what month M+1 receives",
                "must only-if",
                [("depends-on", "ACT-E07", "the carryover flag is written by that action")]),
    "ACT-E09": ("Clicking an income category's received amount opens its transactions for the month",
                "must", []),
    "ACT-E10": ("API budget-month summary reports forNextMonth as the manual hold cell (`buffered`)",
                "is-defined-as",
                [("depends-on", "ACT-E01", "reports the held amount that the To Budget formula subtracts")]),
    "ACT-E11": ("Desktop 'for next month' figure is the manually held amount (`buffered`)", "is-defined-as",
                [("depends-on", "ACT-E01", "shows the held amount that the To Budget formula subtracts")]),
    "PB-E01": ("request-otp does not reveal whether an email belongs to an auth record", "must-not must",
               [("contrasts-with", "PB-E03", "the existing-record path that must look the same from outside")]),
    "PB-E02": ("OnRecordRequestOTPRequest hook fires only when a matching auth record was found",
               "only-if must-not",
               [("refines", "PB-E01", "what happens to the hook on the unknown-email path")]),
    "PB-E03": ("request-otp for an existing record creates an OTP and emails it in the background",
               "must only-if eventually",
               [("depends-on", "PB-E04", "applies only while the issuance cap is not hit")]),
    "PB-E04": ("Per-record OTP issuance cap: more than 9 non-expired OTPs (skipped in dev mode)",
               "at-most must-not only-if",
               [("exception-of", "PB-E03", "at the cap no new OTP is created and no email is sent")]),
    "PB-E05": ("A failed background OTP email deletes the OTP after the 200 was already sent",
               "eventually only-if",
               [("depends-on", "PB-E03", "the background send and the just-created OTP described there")]),
    "PB-E06": ("auth-with-otp answers every OTP-specific failure with the same generic 400", "must", []),
    "PB-E07": ("At most 5 auth-with-otp attempts per 180 seconds per (auth record, client IP)",
               "at-most must-not",
               [("refines", "PB-E06", "the guard runs between the OTP-specific failure checks listed there")]),
    "PB-E08": ("A correct OTP is deleted after the auth-response step returns without error",
               "must only-if not-guaranteed",
               [("depends-on", "PB-E10", "the 401-with-mfaId outcome of the auth-response step")]),
    "PB-E09": ("Authenticating with a valid OTP never changes the record's `verified` state", "must-not", []),
    "PB-E10": ("Correct OTP: 401 with an mfaId when MFA is enabled, 200 with token and record otherwise",
               "must must-not only-if", []),
}


def encode_base(repo):
    rows = [json.loads(l) for l in open(os.path.join(EVO, repo, "before.jsonl"), encoding="utf-8")]
    prim = {r["id"]: r["id"] + (".q" if r["epistemic"] == "unknown" else ".a") for r in rows}
    units = []
    for r in rows:
        title, mods, links = BASE[r["id"]]
        assert len(title) <= 90, (r["id"], len(title))
        mods = mods.split()
        assert all(m in MODALITY for m in mods)
        src = {"repo": r["repo"], "sha": r["sha"], "researcher": r["researcher"]}
        u = {"id": prim[r["id"]], "kind": "question" if r["epistemic"] == "unknown" else "assertion",
             "title": title, "text": r["claim"], "modality": mods,
             "epistemic": r["epistemic"], "intent": r["intent"], "obs": [r["id"]], "source": src,
             "links": [{"rel": rel, "to": prim[to], "why": why} for rel, to, why in links],
             "notes": flatten(r.get("detail") or {}),
             "evidence": [{**e, "repo": r["repo"], "sha": r["sha"]} for e in r["evidence"]]}
        if r.get("hard_to_model"):
            u["modeling_note"] = r["hard_to_model"]
        units.append(u)
        for field, letter, kind in (("uncertainty", "u", "caveat"), ("conflicts", "c", "conflict")):
            if r.get(field):
                sl = [{"rel": "about", "to": prim[r["id"]], "why": f"{field} recorded with the observation"}]
                for oid in prim:
                    if oid != r["id"] and oid in r[field]:
                        sl.append({"rel": "involves", "to": prim[oid], "why": "named in the text"})
                units.append({"id": f"{r['id']}.{letter}", "kind": kind, "text": r[field],
                              "obs": [r["id"]], "source": src, "links": sl})
    out = os.path.join(HERE, "evolution", repo)
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "before.jsonl"), "w", encoding="utf-8") as f:
        for u in units:
            f.write(json.dumps(u, ensure_ascii=False, sort_keys=True) + "\n")
    return {u["id"]: u for u in units}


# --------------------------------------------------------------------------- modify edits
# eid -> dict(title=, modality=, notes={old line: new line | None}, sat={unit id: "repin" | "remove" |
#             {"set": {...}, "remove_links": [...]}}, add_links=[(rel, unit id, why)])
# Attached caveats / conflicts / scenarios not listed in `sat` are deliberately left alone (stale link =
# review signal), as the guide does for PB-004.c: whether they still apply needs the source.
RP, RM = "repin", "remove"


def scen(title=None, text=None):
    s = {}
    if title:
        s["title"] = title
    if text:
        s["text"] = text
    return {"set": s}


MOD = {
    # ---- evolution-actual
    "E001": dict(title="Amount from last month is the unclamped previous To Budget plus the selected hold",
                 notes={"formula: from_last_month[m] = to_budget[m-1] + buffered[m-1]":
                        "formula: from_last_month[m] = to_budget[m-1] + buffered_selected[m-1]"}),
    "E069": dict(title="To Budget formula: the held amount is the selected hold (`buffered-selected`)",
                 notes={"formula: to_budget[m] = available_funds[m] + last_month_overspent[m] + total_budgeted[m] - buffered[m]":
                        "formula: to_budget[m] = available_funds[m] + last_month_overspent[m] + total_budgeted[m] - buffered_selected[m]"}),
    "E047": dict(title="To Budget menu: 'Reset next month's buffer' is offered only for a non-zero manual hold"),
    "E055": dict(title="To Budget menu: 'Hold for next month' is offered whenever the automatic hold is 0",
                 modality="only-if must"),
    "E059": dict(title="Clicking an income category's received amount opens a menu; transactions via an item"),
    "E083": dict(title="Desktop 'for next month' figure is the selected hold (`buffered-selected`)"),
    "E086": dict(title="Resetting the hold writes a manual hold of 0 and releases only manually held money",
                 modality="must only-if", sat={"ACT-E04.u": RM}),
    # ---- evolution-pocketbase
    "E023": dict(title="OnRecordRequestOTPRequest hook fires for every valid request-otp call; Record may be nil",
                 modality="must may"),
    "E074": dict(title="request-otp does not reveal whether an email exists; other lookup errors give 500",
                 modality="must-not must only-if",
                 add_links=[("depends-on", "PB-E02.a", "a handler of that hook may supply the record for an unknown email")]),
    "E075": dict(title="OTP login marks the record verified only when the OTP's sentTo equals its current email",
                 modality="must only-if not-guaranteed"),
    # ---- discovery: actual
    "E002": dict(title="Hold for next month: allowed for any To Budget, clamped only from below, accumulating",
                 modality="may at-least",
                 notes={"precondition: to_budget > 0": None,
                        "new hold: old_hold + clamp(amount, -old_hold, max(to_budget, 0))": "new hold: old_hold + max(amount, -old_hold)",
                        "negative amount: releases up to the existing hold, but only while to_budget > 0": "negative amount: releases up to the existing hold"},
                 sat={"ACT-008.s1": scen("Hold is allowed when To Budget is not positive",
                                         "Given an envelope budget month whose To Budget is zero or negative\n"
                                         "When 'hold for next month' is requested for that month\n"
                                         "Then the requested amount is clamped only to at least minus the amount already held\n"
                                         "And it is added to the existing manual hold")}),
    "E046": dict(notes={"returns: true if written, false otherwise": "returns: the resulting total hold if written, false otherwise"},
                 sat={"ACT-008.s1": RP}),
    "E104": dict(title="Hold for next month: only with positive To Budget, clamped, replacing the manual hold",
                 notes={"new hold: old_hold + clamp(amount, -old_hold, max(to_budget, 0))": "new hold: clamp(amount, 0, to_budget + old_hold)",
                        "negative amount: releases up to the existing hold, but only while to_budget > 0": None},
                 sat={"ACT-008.c": RM, "ACT-008.s1": RP}),
    "E005": dict(title="Budget month range: 3 months back to at least 18 ahead, extended up to 60",
                 notes={"min after current: 12": "min after current: 18",
                        "examples[1].range: 2025-10..2027-10": "examples[1].range: 2025-10..2028-04"}),
    "E045": dict(title="Budget month range: 3 months back to at least 12 ahead, extended up to 120",
                 notes={"max after current: 60": "max after current: 120",
                        "examples[3].end: 2031-10": "examples[3].end: 2036-10"}),
    "E068": dict(title="Budget month range: 3 months back to at least 12 ahead, extended up to 36",
                 notes={"max after current: 60": "max after current: 36",
                        "examples[3].end: 2031-10": "examples[3].end: 2029-10"}),
    "E029": dict(sat={"ACT-020.u": {"set": {"text": "No test of coverOverspending found. With an explicit amount the target need not be overspent at all."}}}),
    "E053": dict(sat={"ACT-021.s1": RP}),
    "E020": dict(notes={"rounding: Math.round on signed mean, then negate for expense":
                        "rounding: half away from zero on signed mean, then negate for expense"},
                 sat={"ACT-025.u": {"set": {"text": "No test pins the half case. The docs (envelope-budgeting.md) only recommend averaging, they do not specify the window."}}}),
    "E035": dict(),
    # ---- discovery: immich
    "E010": dict(sat={"IMM-009.s1": RP}),
    "E027": dict(title="POST /trash/restore/assets: count is the number of assets actually restored",
                 modality="must only-if", sat={"IMM-010.u": RM, "IMM-010.c": RM}),
    "E034": dict(title="Emptying the trash also removes offline external-library assets",
                 modality="must eventually", sat={"IMM-014.u": RM}),
    "E028": dict(title="Trashed assets are permanently deleted after the retention period (default 90 days)",
                 notes={"window: trash.days (int >= 0, default 30)": "window: trash.days (int >= 0, default 90)"}),
    "E098": dict(title="Trashed assets are permanently deleted after the retention period (default 60 days)",
                 notes={"window: trash.days (int >= 0, default 30)": "window: trash.days (int >= 0, default 60)"}),
    "E044": dict(title="Trashed assets are deleted after the retention period, only on demand (default 30 days)",
                 modality="must only-if eventually",
                 notes={"enforcement: periodic job, see IMM-017": "enforcement: on demand, when the owner opens the trash view"}),
    "E080": dict(title="With trash disabled the deletion check does nothing",
                 modality="only-if must-not",
                 sat={"IMM-016.u": RM,
                      "IMM-016.s1": scen("Disabled trash keeps what is already in it",
                                         "Given trash.enabled is false\n"
                                         "And an asset that already has a deletedAt\n"
                                         "When the deletion check runs\n"
                                         "Then the deletion check does nothing\n"
                                         "And the asset is kept until the trash is enabled again")}),
    "E093": dict(title="Trash disabled: retention window is 0 days and the check runs after every delete request",
                 sat={"IMM-016.u": {"set": {"text": "Consequence (inferred): disabling trash also purges assets that were trashed earlier while it was enabled."},
                                    "remove_links": [{"rel": "involves", "to": "IMM-017.a"}]},
                      "IMM-016.s1": RP}),
    "E054": dict(title="No scheduled retention sweep: expiry only when the owner opens the trash view",
                 modality="only-if not-guaranteed",
                 notes={"schedule: cron \"<min> <hour> * * *\" from nightlyTasks.startTime": None,
                        "gates: nightlyTasks.databaseCleanup; NightlyJobs DB lock held": None,
                        "derived bound: [days, days + ~24h + queue latency]": None},
                 sat={"IMM-017.u": RM}),
    "E064": dict(notes={"cases[2].action: promote remainingStackAssetIds[0]": "cases[2].action: promote the most recently created remaining asset"},
                 sat={"IMM-026.s1": scen(None,
                                         "Given a stack in which at least 2 assets would remain after the deletion\n"
                                         "When the primary asset is deleted\n"
                                         "Then the most recently created remaining asset is promoted to primary")}),
    "E089": dict(sat={"IMM-032.u": RP}),
    "E081": dict(sat={"IMM-038.u": {"set": {"text": "Notifications go to auth.user.id (the actor); since only owners can act, actor == owner here. Partners/album members whose view changes are not notified by this code."}}}),
    # ---- discovery: pocketbase
    "E061": dict(title="request-otp for an existing record creates an OTP and waits for the mail hand-off",
                 modality="must only-if",
                 notes={"email: async, fire-and-forget": "email: awaited until the mail server accepts the message; a delivery failure is logged"},
                 sat={"PB-003.u": RP}),
    "E057": dict(notes={"duration seconds.min: 10": "duration seconds.min: 600",
                        "duration seconds.default: 180": "duration seconds.default: 600"},
                 sat={"PB-006.u": RP}),
    "E101": dict(notes={"duration seconds.max: 86400": "duration seconds.max: 3600"}, sat={"PB-006.u": RP}),
    "E062": dict(title="OTP expiry at use time against the current duration, hard cap 300 s; hourly purge",
                 modality="is-defined-as at-most eventually",
                 notes={"expiry: now - otp.created > collection.OTP.Duration":
                        "expiry: now - otp.created > collection.OTP.Duration, or now - otp.created > 300 seconds (hard cap)"},
                 sat={"PB-008.u": RP}),
    "E004": dict(title="At most 5 auth-with-otp attempts per 180 s per OTP (otpId and client IP)",
                 notes={"limit.key: auth record id; client IP": "limit.key: otpId; client IP",
                        "tested sequence: A wrong 400; A wrong 400; B wrong 400; B wrong 400; B wrong 400; A wrong 429; A correct 429; A correct 429; B correct 429": None},
                 sat={"PB-009.u": RP, "PB-009.c": RM,
                      "PB-009.s1": scen(None,
                                        "Given 5 auth-with-otp attempts for the same OTP from the same client IP have reached the limiter within one 180-second window\n"
                                        "When a further auth-with-otp attempt is made for that OTP in that window with the correct code\n"
                                        "Then the response is 429 'Too many attempts, please try again later with a new OTP.'")}),
    "E033": dict(title="At most 3 auth-with-otp attempts per 180 s per record and client IP",
                 notes={"limit.max: 5": "limit.max: 3",
                        "tested sequence: A wrong 400; A wrong 400; B wrong 400; B wrong 400; B wrong 400; A wrong 429; A correct 429; A correct 429; B correct 429": None},
                 sat={"PB-009.u": RP,
                      "PB-009.s1": scen("Fourth OTP attempt in the window is refused even with the right code",
                                        "Given 3 auth-with-otp attempts for the same auth record from the same client IP have reached the limiter within one 180-second window\n"
                                        "When a further auth-with-otp attempt is made in that window with the correct code\n"
                                        "Then the response is 429 'Too many attempts, please try again later with a new OTP.'")}),
    "E070": dict(notes={"table[4].mfa record: kept": "table[4].mfa record: deleted"},
                 sat={"PB-024.u": RP,
                      "PB-024.s1": scen("Second factor with the same method is refused and the MFA record is deleted",
                                        "Given an MFA record created by one auth method\n"
                                        "When the second step supplies that mfaId using the same auth method\n"
                                        "Then the response is 400 'A different authentication method is required.'\n"
                                        "And the MFA record is deleted")}),
    "E095": dict(notes={"duration seconds.max: 86400": "duration seconds.max: 43200"}, sat={"PB-026.u": RP}),
    "E092": dict(notes={"retention.max origins: 5": "retention.max origins: 10"}, sat={"PB-028.u": RP}),
    "E072": dict(notes={"defaults.auth: 432000": "defaults.auth: 604800"}),
    "E003": dict(modality="must-not only-if must",
                 notes={"header forms: Authorization: <token>; Authorization: Bearer <token>": "header forms: Authorization: Bearer <token>"},
                 sat={"PB-031.u": RP}),
    "E014": dict(notes={"duration.zero: collection default": "duration.zero: maximum lifetime of 94670856 seconds"},
                 sat={"PB-034.u": RP, "PB-034.s1": RP}),
    "E065": dict(notes={"duration.min: 0": "duration.min: greater than 0",
                        "duration.zero: collection default": "duration.zero: 400"},
                 sat={"PB-034.u": RP, "PB-034.s1": RP}),
    # ---- discovery: temporal
    "E097": dict(notes={"data location by stage.accepted: UpdateAccepted event (or earlier UpdateAdmitted event)":
                        "data location by stage.accepted: UpdateAccepted event"}),
    "E016": dict(title="A single timeout while waiting: the caller's own context deadline",
                 modality="must must-not eventually",
                 notes={"timers[2].name: server soft timeout": None,
                        "timers[2].config: history.longPollExpirationInterval": None,
                        "timers[2].default: 20s": None,
                        "timers[2].on expiry: OK response, empty outcome, stage = most advanced reached": None},
                 sat={"TMP-011.s1": RM}),
    "E021": dict(notes={"timers[2].default: 20s": "timers[2].default: 30s"},
                 sat={"TMP-011.s1": scen(None,
                                         "Given an Update that has not been accepted\n"
                                         "And the caller's context deadline is later than the server-side soft timeout\n"
                                         "When the soft timeout (history.longPollExpirationInterval, default 30s) expires\n"
                                         "Then the call succeeds with an empty outcome\n"
                                         "And the reported stage is ADMITTED")}),
    "E049": dict(title="Workflow closes by creating a new run: unaccepted Updates aborted, accepted carried over",
                 modality="must",
                 notes={"accepted.channel: outcome.failure": "accepted.channel: carried over as a WorkflowExecutionUpdateAdmitted event in the new run's history",
                        "accepted.same as: TMP-014": None}),
    "E024": dict(title="In-flight Update count limit (default 20)", notes={"default: 10": "default: 20"},
                 sat={"TMP-023.u": RP, "TMP-023.s1": RP}),
    "E105": dict(title="In-flight Update count limit (default 50)", notes={"default: 10": "default: 50"},
                 sat={"TMP-023.u": RP, "TMP-023.s1": RP}),
    "E091": dict(title="In-flight Update payload size limit (default 40 MiB)",
                 notes={"default bytes: 20971520": "default bytes: 41943040"}, sat={"TMP-024.u": RP}),
    "E022": dict(notes={"counts: in-flight + completed(accepted)": "counts: distinct Update IDs ever admitted in this run",
                        "excludes: rejected": None}),
    "E011": dict(title="Updates are delivered sorted by Update ID, not by admission time",
                 notes={"order key: admittedTime (UTC wall clock at commit of admission)": "order key: Update ID (lexicographic, stable)"},
                 sat={"TMP-027.u": RP}),
    "E088": dict(title="Speculative task push failure: 10 s timeout, then a normal task",
                 notes={"timeout: 5s": "timeout: 10s"}, sat={"TMP-029.c": RP}),
    "E100": dict(notes={"defaults.update id: uuid if empty": None},
                 sat={"TMP-031.u": RM, "TMP-031.s1": RP}),
    "E056": dict(notes={"mapping.UpdateInfo.admission: Admitted, request=nil": None}),
    "E043": dict(title="Reset no longer reapplies Updates; the UpdateAdmitted event is removed",
                 modality="must-not must",
                 notes={"event: WorkflowExecutionUpdateAdmitted": "event: WorkflowExecutionUpdateAdmitted (removed from the product, never written)",
                        "limit bypass: history.maxInFlightUpdates": None},
                 sat={"TMP-037.c": RM}),
}
MOD["E071"] = MOD["E045"]          # identical neutral edit

# --------------------------------------------------------------------------- add edits
# eid -> (title, modality (without "unknown"), [(rel, unit id, why)])
# No evidence is given with any add, so per the guide every added unit is a `question`
# (epistemic unknown, intent unclear, evidence []).
ADD = {
    "E006": ("Open: automatic hold is the sum of received amounts of income categories with the flag set",
             "is-defined-as only-if",
             [("same-term", "ACT-E08.a", "the same carryover flag means 'rollover overspending' on an expense category"),
              ("depends-on", "ACT-E07.a", "the carryover flag is written by set-carryover, which does not check the category type")]),
    "E025": ("Open: reset-income-carryover clears every income category's flag for exactly one month",
             "must",
             [("contrasts-with", "ACT-E07.a", "set-carryover writes the flag through the latest existing month, this action for exactly one month")]),
    "E031": ("Open: 'Disable current auto hold' is offered when held amount > 0 and manual hold is 0",
             "only-if must",
             [("contrasts-with", "ACT-E06.a", "the other To Budget menu item that is offered when the held amount is greater than 0"),
              ("depends-on", "ACT-E11.a", "the amount held for next month that the To Budget menu uses")]),
    "E060": ("Open: enabling auto hold resets the manual hold, then sets the flag to the latest month",
             "must must-not",
             [("depends-on", "ACT-E04.a", "the manual hold reset that is run first"),
              ("depends-on", "ACT-E07.a", "the flag is set from the viewed month through the latest existing month")]),
    "E079": ("Open: selected hold is the manual hold if non-zero, otherwise the automatic hold",
             "is-defined-as only-if must-not",
             [("depends-on", "ACT-E01.a", "the To Budget formula whose held amount this defines"),
              ("depends-on", "ACT-E04.a", "a manual hold of 0 is what reset-hold writes")]),
    "E017": ("Open: OTP records have a hidden system field sentTo that may hold any string", "must may",
             [("depends-on", "PB-E03.a", "the OTP record that request-otp creates")]),
    "E041": ("Open: sentTo is set to the first recipient after the OTP email was actually sent",
             "must only-if must-not",
             [("depends-on", "PB-E03.a", "the background OTP email send"),
              ("depends-on", "PB-E05.a", "the failed-send path, in which the OTP is deleted")]),
    # discovery: actual
    "E007": ("Open: 'get budget bounds' returns first and last budget month, last at most 60 months on",
             "must at-most",
             [("depends-on", "ACT-016.a", "the month range and its cap of 60 months after the current month")]),
    "E030": ("Open: activity panel lists the month's reassign actions, read from the notes lines", "must",
             [("depends-on", "ACT-022.a", "the '- Reassigned ...' lines that those actions append to the month's notes")]),
    "E040": ("Open: mobile month summary recomputes To Budget from API fields; always equals toBudget",
             "is-defined-as must",
             [("depends-on", "ACT-004.a", "the To Budget formula that is recomputed"),
              ("questions", "ACT-014.a", "says forNextMonth is only the manual hold, so the recomputed value can differ from toBudget")]),
    "E048": ("Open: archiving a category marks it hidden and never changes any month's To Budget",
             "must must-not",
             [("depends-on", "ACT-027.a", "whether hidden categories still count in month totals"),
              ("depends-on", "ACT-004.a", "total budgeted is an operand of To Budget")]),
    "E050": ("Open: a hold action must never leave To Budget below zero; otherwise it is rolled back",
             "must must-not only-if",
             [("depends-on", "ACT-008.a", "the hold action and its clamp"),
              ("depends-on", "ACT-004.a", "To Budget, the value that is checked"),
              ("contrasts-with", "ACT-033.a", "there To Budget can become negative later; this check is immediately after the hold action")]),
    "E052": ("Open: a category-to-category move exceeding the source's balance must be refused",
             "must must-not only-if",
             [("questions", "ACT-019.a", "says the transfer has no check against the source's balance and can drive it negative")]),
    "E063": ("Open: the transfer dialog does not let the user pick the source category as the target",
             "must-not",
             [("depends-on", "ACT-019.a", "the category-to-category transfer action behind the dialog")]),
    "E087": ("Open: month picker jumps forward at most 60 months, enough to reach every budget month",
             "at-most must-not",
             [("depends-on", "ACT-016.a", "budget months are capped at 60 months after the current month")]),
    "E094": ("Open: budget months are never created more than 24 months after the current month",
             "at-most must-not",
             [("questions", "ACT-016.a", "says the range extends with allocations up to 60 months after the current month")]),
    "E099": ("Open: hovering the To Budget amount shows a breakdown with four lines", "must",
             [("depends-on", "ACT-004.a", "the operands of the To Budget formula")]),
    # discovery: immich
    "E008": ("Open: sidecar is removed with the original on permanent delete of a non-offline asset",
             "must only-if",
             [("refines", "IMM-022.a", "which files are queued for deletion when deleteOnDisk was requested and the asset is not offline")]),
    "E013": ("Open: admin page shows the earliest automatic deletion date as today plus trash.days",
             "must is-defined-as",
             [("depends-on", "IMM-015.a", "the trash.days retention period"),
              ("depends-on", "IMM-017.a", "when the deletion check actually runs after the retention period")]),
    "E018": ("Open: with trash disabled the server turns every DELETE /assets into a permanent deletion",
             "must only-if",
             [("questions", "IMM-020.a", "says the server obeys the client-supplied force flag and does not consult trash.enabled"),
              ("depends-on", "IMM-016.a", "what a disabled trash means on the server")]),
    "E038": ("Open: system configuration is rejected unless trash.days is between 0 and 60 inclusive",
             "must at-least at-most only-if",
             [("depends-on", "IMM-015.a", "the trash.days setting and its default")]),
    "E039": ("Open: DELETE /assets accepts at most 1000 asset ids; more gives 400 before access checks",
             "at-most must",
             [("refines", "IMM-001.a", "request validation of the same endpoint"),
              ("depends-on", "IMM-003.a", "the access check that this validation precedes, which also answers 400")]),
    "E051": ("Open: an expired asset's files are removed at the latest about one day after retention",
             "must eventually at-most",
             [("depends-on", "IMM-017.a", "the sweep schedule that gives the 'about one day' bound, and its gates"),
              ("depends-on", "IMM-015.a", "the retention period"),
              ("depends-on", "IMM-023.a", "how files are actually removed from disk")]),
    "E078": ("Open: DELETE /assets is best-effort: not-owned ids are skipped and listed in the response",
             "must",
             [("questions", "IMM-003.a", "says bulk delete is all-or-nothing: any id not owned fails the whole request with 400"),
              ("questions", "IMM-001.a", "says the response is 204 with no body")]),
    "E084": ("Open: only the owner's explicit restore stops a trashed asset's retention countdown",
             "only-if must-not",
             [("depends-on", "IMM-015.a", "the retention period that counts from deletedAt"),
              ("depends-on", "IMM-032.a", "the library scan, a background process that writes and clears deletedAt"),
              ("depends-on", "IMM-031.a", "trashing an already-trashed asset restarts its retention window")]),
    "E102": ("Open: the original file is always removed on permanent delete, also for offline assets",
             "must",
             [("questions", "IMM-022.a", "says for an offline asset the original and the sidecar are left on disk"),
              ("questions", "IMM-034.a", "states the requirement that an offline asset's original file must not be deleted")]),
    "E103": ("Open: an offline external-library asset leaves the trash view in only two ways",
             "only-if must-not",
             [("depends-on", "IMM-011.a", "restore does not change an offline asset"),
              ("depends-on", "IMM-014.a", "emptying the trash does not remove an offline asset"),
              ("depends-on", "IMM-019.a", "the retention sweep expires offline assets"),
              ("depends-on", "IMM-032.a", "the scan brings the asset back online when the file returns")]),
    # discovery: pocketbase
    "E015": ("Open: after 'A different authentication method is required.' the same mfaId stays usable",
             "may must",
             [("depends-on", "PB-024.a", "the same-method failure and what it does to the MFA record"),
              ("depends-on", "PB-027.a", "MFA duration, and the other events that invalidate an MFA record")]),
    "E026": ("Open: auth response returns emailVisibility as stored and always the record's own email",
             "must",
             [("refines", "PB-035.a", "the successful auth response shape")]),
    "E037": ("Open: the successful auth response includes the record's tokenKey next to the token",
             "must",
             [("questions", "PB-035.a", "says hidden fields such as tokenKey are never included in the auth response"),
              ("depends-on", "PB-029.a", "tokenKey rotation is what invalidates tokens")]),
    "E042": ("Open: CLI client sends the bare auth token in the Authorization header, no scheme prefix",
             "must",
             [("depends-on", "PB-031.a", "the server accepts the raw token without the 'Bearer ' prefix"),
              ("depends-on", "PB-032.a", "auth-refresh requires a valid auth token")]),
    "E066": ("Open: request-otp response time must not depend on whether the email belongs to a record",
             "must-not must",
             [("depends-on", "PB-002.a", "the unknown-email path that must not be distinguishable"),
              ("depends-on", "PB-003.a", "the existing-record path and when it answers relative to the email send")]),
    "E077": ("Open: at the issuance cap the request-otp response body contains only the otpId field",
             "must",
             [("refines", "PB-004.a", "the response given when the per-record issuance cap is reached"),
              ("depends-on", "PB-003.a", "the response for a newly created OTP")]),
    "E082": ("Open: 'Sign out other devices' calls auth-refresh once; earlier tokens stop being accepted",
             "must must-not",
             [("depends-on", "PB-032.a", "auth-refresh and the token it returns"),
              ("depends-on", "PB-029.a", "tokens are stateless; only a tokenKey or secret rotation invalidates them"),
              ("contrasts-with", "PB-033.q", "records that refreshing does not revoke the previous auth token")]),
    "E085": ("Open: OTP length must be between 4 and 6 digits when OTP is enabled; default 6",
             "must at-least at-most only-if",
             [("questions", "PB-006.a", "says length must be at least 4 with no upper bound, default 8")]),
    "E096": ("Open: the dashboard lets a superuser view an auth record's stored login origins", "may",
             [("depends-on", "PB-028.a", "the stored origins (fingerprints) kept per record")]),
    # discovery: temporal
    "E009": ("Open: a Workflow Task carries at most 10 Update messages; maxInFlightUpdates capped at 10",
             "at-most must-not",
             [("depends-on", "TMP-023.a", "history.maxInFlightUpdates, the limit this bound relies on"),
              ("depends-on", "TMP-037.a", "reapplied Updates may exceed history.maxInFlightUpdates"),
              ("depends-on", "TMP-022.a", "resurrection does not check the in-flight limit")]),
    "E012": ("Open: every rejected Update is recorded as a WorkflowExecutionUpdateRejected history event",
             "must",
             [("questions", "TMP-001.a", "says a rejected Update leaves no trace in history and there is no 'Update Rejected' event"),
              ("questions", "TMP-004.a", "says rejected Updates are not stored anywhere")]),
    "E019": ("Open: a Workflow may reject any number of Updates without being refused for too many",
             "may must-not",
             [("depends-on", "TMP-025.a", "whether rejected Updates count toward the total Updates limit"),
              ("depends-on", "TMP-023.a", "a rejection frees an in-flight slot")]),
    "E032": ("Open: UpdateWorkflowExecution response has the handling run's ID in its Update reference",
             "must",
             [("depends-on", "TMP-031.a", "the UpdateWorkflowExecution request handling this response belongs to"),
              ("depends-on", "TMP-015.a", "a retried request can land on a new run")]),
    "E036": ("Open: Updates sent one after another are handled in the order sent, even on one task",
             "must",
             [("depends-on", "TMP-027.a", "the order in which Updates are delivered to the worker")]),
    "E058": ("Open: in-flight limit refuses only when strictly greater; an eleventh Update is admitted",
             "only-if at-most",
             [("questions", "TMP-023.a", "says a new Update is refused when the count is >= history.maxInFlightUpdates")]),
    "E067": ("Open: a worker rejection increments a rejection counter metric; nothing goes to history",
             "must must-not",
             [("refines", "TMP-001.a", "a rejected Update leaves no trace in the Workflow history")]),
    "E073": ("Open: Registry Update count and history.maxInFlightUpdates are exported as gauges",
             "must",
             [("depends-on", "TMP-023.a", "the in-flight count and the history.maxInFlightUpdates limit")]),
    "E076": ("Open: after an empty ADMITTED response the client can poll; the Update survives a restart",
             "may must",
             [("questions", "TMP-003.a", "says admitted Updates are not durable and are lost with the Registry"),
              ("questions", "TMP-012.a", "says the client should retry when the reached stage is ADMITTED"),
              ("depends-on", "TMP-011.a", "the empty soft-timeout response with stage ADMITTED")]),
}


def build():
    edits = [json.loads(l) for l in open(EDITS, encoding="utf-8")]
    bases = {"discovery": {}}
    for l in open(DISCOVERY, encoding="utf-8"):
        u = json.loads(l)
        bases["discovery"][u["id"]] = u
    bases["evolution-actual"] = encode_base("actual")
    bases["evolution-pocketbase"] = encode_base("pocketbase")
    out, report = {}, {}
    for e in edits:
        eid, units = e["eid"], bases[e["dataset"]]
        obs = e["obs_id"]
        fam = [u for u in units.values() if obs in u.get("obs", [])]
        prim = [u for u in fam if u["kind"] in ("assertion", "question")]
        changes = []
        if e["op"] == "modify":
            spec, p = MOD[eid], prim[0]
            st = {"text": e["new_claim"]}
            if spec.get("title"):
                assert len(spec["title"]) <= 90, (eid, len(spec["title"]))
                st["title"] = spec["title"]
            if spec.get("modality"):
                mods = spec["modality"].split()
                assert all(m in MODALITY for m in mods), eid
                st["modality"] = mods
            if spec.get("notes"):
                notes = list(p.get("notes") or [])
                for old, new in spec["notes"].items():
                    assert old in notes, (eid, old)
                    i = notes.index(old)
                    notes[i:i + 1] = [new] if new else []
                st["notes"] = notes
            ch = {"op": "modify", "observation": obs, "set": st}
            if spec.get("add_links"):
                ch["add_links"] = [{"rel": r, "to": t, "why": w} for r, t, w in spec["add_links"]]
                assert all(l["to"] in units for l in ch["add_links"]), eid
            changes.append(ch)
            sats = {u["id"] for u in fam if u["id"] != p["id"]}
            done = spec.get("sat") or {}
            assert set(done) <= sats, (eid, set(done) - sats)
            for sid, act in done.items():
                if act == RP:
                    changes.append({"op": "repin", "id": sid})
                elif act == RM:
                    changes.append({"op": "remove", "id": sid})
                else:
                    changes.append({"op": "modify", "id": sid, **act, "repin": True})
            report[eid] = {"left_stale_on_purpose": sorted(sats - set(done))}
        elif e["op"] == "add":
            title, mods, links = ADD[eid]
            assert title.startswith("Open:") and len(title) <= 90, (eid, len(title))
            mods = ["unknown"] + mods.split()
            assert all(m in MODALITY for m in mods), eid
            assert not fam, (eid, "observation id already in base")
            for _, to, _ in links:
                assert to in units, (eid, to)
            changes.append({"op": "add", "unit": {
                "id": f"{obs}.q", "kind": "question", "title": title, "text": e["new_claim"],
                "modality": mods, "epistemic": "unknown", "intent": "unclear", "obs": [obs],
                "links": [{"rel": r, "to": t, "why": w} for r, t, w in links], "evidence": []}})
        elif e["op"] == "remove":
            changes.append({"op": "remove", "observation": obs})
            gone = {u["id"] for u in fam}
            for u in units.values():          # dangling links -> drop them (guide: remove)
                if u["id"] in gone:
                    continue
                rl = [{"rel": l["rel"], "to": l["to"]} for l in u.get("links", []) if l["to"] in gone]
                if rl:
                    changes.append({"op": "modify", "id": u["id"], "remove_links": rl})
        else:
            raise AssertionError(e["op"])
        out[eid] = changes
    assert len(out) == len(edits) == 105
    with open(os.path.join(HERE, "edits.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    with open(os.path.join(HERE, "build_report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=1)
    print("edits:", len(out), "changes:", sum(len(v) for v in out.values()))


if __name__ == "__main__":
    build()
