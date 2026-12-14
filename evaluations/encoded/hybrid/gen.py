"""Generates edits.json: the hand-made encoding of evaluations/blind/edits.jsonl for the hybrid model.

Every judgment (which statement changes, kind, modality, roles, facts, links) is written out below by hand.
The script only (a) cuts statement texts verbatim out of each edit's new_claim with the model's own sentence
splitter, so nothing is retyped, and (b) copies the untouched part of an old annotation list when a modify
replaces a single fact / role / link.

run: .venv/bin/python evaluations/encoded/hybrid/gen.py
"""
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "models", "hybrid", "encoding"))
from split import sentences          # noqa: E402  (the model's own splitter)
from build import parse_fact, ROLES  # noqa: E402  (the model's own shorthand parser)

EDITS = {}
for line in open(os.path.join(ROOT, "evaluations", "blind", "edits.jsonl")):
    if line.strip():
        e = json.loads(line)
        EDITS[e["eid"]] = e

BASE = {
    "discovery": os.path.join(ROOT, "models", "hybrid", "data", "discovery.json"),
    "evolution-actual": os.path.join(HERE, "evolution", "actual", "before.json"),
    "evolution-pocketbase": os.path.join(HERE, "evolution", "pocketbase", "before.json"),
}
DATA = {k: json.load(open(p)) for k, p in BASE.items()}
STMT = {k: {s["id"]: s for s in d["statements"]} for k, d in DATA.items()}
ENTS = {k: {x["id"]: x for x in d["entities"]} for k, d in DATA.items()}
DISC_ENT = ENTS["discovery"]

OUT = {}
CUR = {}          # the edit being encoded


def begin(eid):
    e = EDITS[eid]
    CUR.clear()
    CUR.update(e)
    CUR["repo"] = {"ACT": "actual", "PB": "pocketbase", "TMP": "temporal", "IMM": "immich"}[e["obs_id"].split("-")[0]]
    CUR["sents"] = sentences(e["new_claim"]) if e["new_claim"] else []
    CUR["first_add"] = True
    assert eid not in OUT, eid
    OUT[eid] = []


def T(a, b=None):
    """sentences a..b (inclusive) of the new claim, verbatim"""
    b = a if b is None else b
    return " ".join(CUR["sents"][a:b + 1])


def A(spec):
    out = []
    for tok in spec.split():
        ent, role = tok.rsplit(":", 1)
        out.append({"entity": f"{CUR['repo']}:{ent}", "role": ROLES[role]})
    return out


def F(*specs):
    return [parse_fact(s, CUR["repo"]) for s in specs]


def L(*links):
    return [{"type": t, "target": tg, "note": note} for t, tg, note in links]


def old(sid):
    return copy.deepcopy(STMT[CUR["dataset"]][sid])


def about_of(sid, drop=(), set=None, add=""):
    out = []
    set = dict(set or {})
    for a in old(sid)["about"]:
        short = a["entity"].split(":", 1)[1]
        if short in drop:
            continue
        if short in set:
            a["role"] = ROLES[set.pop(short)]
        out.append(a)
    assert not set, set
    return out + A(add)


def facts_of(sid, repl=None, add=()):
    """repl: {'subject.attr[qual]': 'OP value unit' | None}; keys must exist in the old statement"""
    repl = dict(repl or {})
    out = []
    for f in old(sid)["facts"]:
        key = f"{f['subject'].split(':', 1)[1]}.{f['attr']}" + (f"[{f['qualifier']}]" if f["qualifier"] else "")
        if key in repl:
            new = repl.pop(key)
            if new is not None:
                out.append(parse_fact(f"{key} {new}", CUR["repo"]))
        else:
            out.append(f)
    assert not repl, repl
    return out + F(*add)


def links_of(sid, drop=(), renote=None, add=()):
    renote = dict(renote or {})
    drop = list(drop)
    out = []
    for l in old(sid)["links"]:
        if l["target"] in drop:
            drop.remove(l["target"])
            continue
        if l["target"] in renote:
            l["note"] = renote.pop(l["target"])
        out.append(l)
    assert not renote and not drop, (renote, drop)
    return out + L(*add)


def mod(sid, **data):
    assert sid in STMT[CUR["dataset"]], sid
    OUT[CUR["eid"]].append({"op": "modify", "id": sid, "data": data})


def rm(sid):
    assert sid in STMT[CUR["dataset"]], sid
    OUT[CUR["eid"]].append({"op": "remove", "id": sid})


def add(text, kind, modality, about, trigger="", conditions=(), facts=(), links=()):
    """add a statement to the edit's observation; the first add of a NEW observation carries its record"""
    data = {"obs": CUR["obs_id"], "text": text, "kind": kind, "modality": modality, "about": A(about)}
    if trigger:
        data["trigger"] = trigger
    if conditions:
        data["conditions"] = list(conditions)
    if facts:
        data["facts"] = F(*facts)
    if links:
        data["links"] = L(*links)
    ch = {"op": "add", "data": data}
    known = any(o["id"] == CUR["obs_id"] for o in DATA[CUR["dataset"]]["observations"])
    if CUR["first_add"] and not known:
        # the neutral edit carries no sha, evidence, epistemic or intent: see NOTES.md
        ch["observation"] = {"repo": CUR["repo"], "sha": "", "epistemic": "explicit", "intent": "intended",
                             "evidence": []}
    CUR["first_add"] = False
    OUT[CUR["eid"]].append(ch)


def ent(short, kind=None, label=None, aliases=()):
    """add an entity; without kind/label it is copied from the discovery entity list of the same repo"""
    eid = f"{CUR['repo']}:{short}"
    assert eid not in ENTS[CUR["dataset"]], eid + " exists in base"
    if kind is None:
        src = DISC_ENT[eid]
        data = {"repo": src["repo"], "kind": src["kind"], "label": src["label"], "aliases": list(src["aliases"])}
    else:
        data = {"repo": CUR["repo"], "kind": kind, "label": label, "aliases": list(aliases)}
    OUT[CUR["eid"]].append({"op": "add", "kind": "entity", "id": eid, "data": data})


# =====================================================================================================
# evolution-actual
# =====================================================================================================
begin("E001")   # ACT-E02: from last month uses the selected hold
ent("selected_hold")
mod("ACT-E02.1", text=T(0), about=about_of("ACT-E02.1", drop=["manual_hold"], add="selected_hold:rd"))

begin("E069")   # ACT-E01: held amount is the selected hold (names ACT-E13, which does not exist in the base)
ent("selected_hold")
mod("ACT-E01.1", text=T(0), about=about_of("ACT-E01.1", drop=["manual_hold"], add="selected_hold:rd"))

begin("E079")   # add ACT-E13
ent("selected_hold")
ent("auto_hold")
add(T(0), "rule", "is", "selected_hold:def manual_hold:rd auto_hold:rd",
    conditions=["manual hold non-zero => manual, otherwise automatic hold"],
    links=[("depends-on", "ACT-E01.1", "the To Budget formula that subtracts the held amount")])
add(T(1), "rule", "must-not", "manual_hold:def auto_hold:rd", conditions=["manual hold of exactly 0"],
    links=[("refines", "ACT-E13.1", "")])

begin("E006")   # add ACT-E14
ent("auto_hold")
add(T(0), "formula", "is", "auto_hold:def income_category:m carryover_flag:rd spent:rd")
add(T(1), "definition", "is", "carryover_flag:def auto_hold:m income_category:m expense_category:m",
    links=[("same-term", "ACT-E08.1",
            "carryover on expense = rollover (read from previous month); on income = auto hold (read from current month)")])

begin("E025")   # add ACT-E16
ent("auto_hold")
add(T(0), "rule", "is", "carryover_flag:wr auto_hold:wr income_category:m", trigger="budget/reset-income-carryover",
    links=[("contrasts", "ACT-E07.1", "set-carryover fans out to the latest existing month; this clears exactly one month")])

begin("E031")   # add ACT-E17 (names ACT-E16, which does not exist in the base)
ent("auto_hold")
add(T(0), "rule", "is", "auto_hold:wr carryover_flag:wr ui:act manual_hold:rd income_category:m",
    trigger="'Disable current auto hold'",
    conditions=["amount held for next month greater than 0", "manual hold is 0"],
    links=[("contrasts", "ACT-E06.1", "sibling To Budget menu item for the same held amount"),
           ("depends-on", "ACT-E11.1", "'amount held for next month' is the figure defined there")])

begin("E047")   # ACT-E06
mod("ACT-E06.1", text=T(0), modality="only-if",
    conditions=["amount held for next month greater than 0", "manual hold non-zero"])

begin("E055")   # ACT-E05 (names ACT-E03: existing link kept; names ACT-E16: not in the base)
ent("auto_hold")
mod("ACT-E05.1", text=T(0), modality="is", conditions=["automatic hold is 0"],
    about=A("hold_action:def ui:act to_budget:m auto_hold:rd"))
mod("ACT-E05.2", text=T(1), kind="sideeffect",
    about=A("hold_action:trg carryover_flag:wr auto_hold:wr ui:act income_category:m"),
    facts=facts_of("ACT-E05.2", {"hold_action.menu_side_effect": "= clears-auto-hold-flags"}))

begin("E059")   # ACT-E09
ent("auto_hold")
mod("ACT-E09.1", text=T(0), about=about_of("ACT-E09.1", add="auto_hold:m"))

begin("E060")   # add ACT-E15
ent("auto_hold")
add(T(0), "rule", "is",
    "auto_hold:wr carryover_flag:wr manual_hold:wr ui:act reset_hold:trg month_range:rd income_category:m",
    trigger="enable auto hold on an income category from the desktop income menu",
    links=[("depends-on", "ACT-E04.1", "the manual-hold reset it performs first"),
           ("depends-on", "ACT-E07.1", "flag written from the viewed month through the latest existing month")])
add(T(1), "rule", "must-not", "auto_hold:wr carryover_flag:wr ui:act manual_hold:m",
    links=[("contrasts", "ACT-E15.1", "mobile never resets the manual hold")])

begin("E083")   # ACT-E11
ent("selected_hold")
ent("auto_hold")
mod("ACT-E11.1", text=T(0), about=A("selected_hold:def manual_hold:rd auto_hold:rd ui:act"))

begin("E086")   # ACT-E04 (names ACT-E13, not in the base)
ent("auto_hold")
mod("ACT-E04.2", text=T(1), about=A("reset_hold:def auto_hold:rd manual_hold:rd"))

# =====================================================================================================
# evolution-pocketbase
# =====================================================================================================
begin("E017")   # add PB-E12
ent("otp_sent_to")
ent("superuser")
add(T(0, 1), "definition", "may", "otp_sent_to:def otp:rd superuser:act")

begin("E041")   # add PB-E11
ent("otp_sent_to")
add(T(0), "sideeffect", "only-if", "otp_sent_to:wr otp_email:trg otp:rd", trigger="OTP email actually sent",
    conditions=["OTP still exists", "sentTo still empty"],
    links=[("depends-on", "PB-E03.1", "the OTP email that request-otp sends in the background")])
add(T(1), "rule", "is", "otp_sent_to:def otp_email:rd hooks:rd",
    conditions=["send intercepted by an OnMailerRecordOTPSend handler", "send fails"],
    links=[("exception-of", "PB-E11.1", ""),
           ("depends-on", "PB-E05.1", "on a failed send the just-created OTP is deleted")])
add(T(2), "rule", "is", "otp_sent_to:wr otp:m")

begin("E023")   # PB-E02
mod("PB-E02.1", text=T(0), modality="may",
    conditions=["no auth record matches the submitted email => event's Record is nil"],
    links=links_of("PB-E02.1", add=[("depends-on", "PB-E03.1",
                                     "the existing-record path the request continues on after a handler assigns a record")]))

begin("E074")   # PB-E01 (names PB-E02)
mod("PB-E01.1", text=T(0),
    conditions=["no record matches the submitted email", "no OnRecordRequestOTPRequest handler supplies one"],
    about=about_of("PB-E01.1", add="hooks:rd"),
    facts=facts_of("PB-E01.1", {"request_otp.status[lookup-error]": None}),
    links=L(("depends-on", "PB-E02.1", "the hook through which a handler can supply a record")))
add(T(1), "rule", "is", "request_otp:def email_enumeration:m",
    conditions=["record lookup error other than 'not found'"],
    facts=["request_otp.status[lookup-error] = 500"],
    links=[("exception-of", "PB-E01.1", "")])

begin("E075")   # PB-E09: 2 sentences became 4
ent("otp_sent_to")
mod("PB-E09.1", text=T(0), kind="sideeffect", modality="is",
    conditions=["record is not yet verified", "OTP's sentTo is non-empty", "sentTo equals the record's current email"],
    about=A("verified:wr auth_with_otp:trg otp_sent_to:rd"),
    facts=facts_of("PB-E09.1", {"verified.changed_by_otp_login": "= if-sentTo-equals-email"}))
mod("PB-E09.2", text=T(1), about=A("verified:wr auth_response:rd mfa:m"),
    links=links_of("PB-E09.2", renote={"PB-E09.1": "when the upgrade happens"}))
add(T(2), "rule", "is", "verified:def otp_sent_to:rd", conditions=["sentTo empty or different"],
    links=[("exception-of", "PB-E09.1", "")])
add(T(3), "rule", "is", "verified:wr")

# =====================================================================================================
# discovery: modify / remove
# =====================================================================================================
begin("E002")   # ACT-008: 3 sentences became 2; the 'stated intent' sentence is gone
mod("ACT-008.1", text=T(0), modality="may", conditions=[],
    facts=facts_of("ACT-008.1", {"hold_action.requires_to_budget": "= none"}))
mod("ACT-008.2", text=T(1), modality="at-least", about=about_of("ACT-008.2", set={"to_budget": "wr"}))
mod("ACT-033.2", links=links_of("ACT-033.2", drop=["ACT-008.3"]))   # would dangle after the removal below
rm("ACT-008.3")

begin("E046")   # ACT-008
mod("ACT-008.2", text=T(1))
mod("ACT-008.3", text=T(2))

begin("E104")   # ACT-008
mod("ACT-008.2", text=T(1), facts=facts_of("ACT-008.2", {"hold_action.combines_with_existing_hold": "= replace"}))
mod("ACT-008.3", text=T(2))

begin("E005")   # ACT-016
mod("ACT-016.1", text=T(0), facts=facts_of("ACT-016.1", {"month_range.min_months_after_current": ">= 18 months"}))

for _eid, _cap in (("E045", 120), ("E071", 120), ("E068", 36)):   # ACT-016, cap changed, parenthesis dropped
    begin(_eid)
    mod("ACT-016.2", text=T(1), about=about_of("ACT-016.2", drop=["budget_type"]),
        facts=facts_of("ACT-016.2", {"month_range.max_months_after_current": f"<= {_cap} months"}))

begin("E020")   # ACT-025
mod("ACT-025.1", text=T(0))
mod("ACT-025.2", text=T(1))
mod("ACT-025.3", text=T(2))

begin("E029")   # ACT-020: new sentence 1 kept with sentence 0 in ACT-020.1
mod("ACT-020.1", text=T(0, 1), conditions=["explicit amount of 0 => no-op"],
    facts=F("cover_overspending.explicit_zero_amount = no-op"))

begin("E053")   # ACT-021: same
mod("ACT-021.1", text=T(0, 1), conditions=old("ACT-021.1")["conditions"] + ["explicit amount of 0 => no-op"],
    facts=F("cover_overbudgeted.explicit_zero_amount = no-op"))

begin("E035")   # ACT-027
mod("ACT-027.2", text=T(1), facts=facts_of("ACT-027.2", {"hidden_category.counts_in_totals[envelope]": "= no"}))

begin("E090")   # remove ACT-022
mod("ACT-020.1", links=links_of("ACT-020.1", drop=["ACT-022.1"]))   # would dangle after the removal below
OUT["E090"].append({"op": "remove", "kind": "observation", "id": "ACT-022"})

begin("E003")   # PB-031
mod("PB-031.3", text=T(2), modality="must", about=about_of("PB-031.3", add="guest:act"),
    facts=F("auth_token.bearer_prefix = required"))

begin("E004")   # PB-009
mod("PB-009.1", text=T(0), about=about_of("PB-009.1", add="otp:rd"),
    conditions=["more than 5 attempts in the 180-second window for (otpId, client IP)"])
mod("PB-009.2", text=T(1))

begin("E033")   # PB-009
mod("PB-009.1", text=T(0), conditions=["more than 3 attempts in the 180-second window for (auth record, client IP)"],
    facts=facts_of("PB-009.1", {"otp_attempt_limit.max_attempts": "= 3"}))

begin("E014")   # PB-034
mod("PB-034.2", text=T(1), facts=facts_of("PB-034.2", add=["impersonate.duration[explicit-zero] = 94670856 seconds"]),
    links=links_of("PB-034.2", add=[("depends-on", "PB-030.1",
                                     "an explicit 0 yields the maximum token lifetime (94670856 s) set there")]))

begin("E065")   # PB-034
mod("PB-034.2", text=T(1), facts=facts_of("PB-034.2", {"impersonate.duration_min": "> 0 seconds"}))

begin("E057")   # PB-006
mod("PB-006.1", text=T(0), facts=facts_of("PB-006.1", {"otp_duration.min": ">= 600 seconds"}))
mod("PB-006.2", text=T(1), facts=facts_of("PB-006.2", {"otp_duration.default": "= 600 seconds"}))

begin("E101")   # PB-006
mod("PB-006.1", text=T(0), facts=facts_of("PB-006.1", {"otp_duration.max": "<= 3600 seconds"}))

begin("E061")   # PB-003: second sentence is new
mod("PB-003.1", text=T(0), links=links_of("PB-003.1", drop=["PB-002.1"]))   # note 'async email keeps timing equal' no longer holds
add(T(1), "rule", "is", "request_otp:def otp_email:rd", conditions=["delivery failure"],
    facts=["request_otp.status[delivery-failure] = 200"],
    links=[("refines", "PB-003.1", "failure case of the awaited mail hand-off"),
           ("depends-on", "PB-005.1", "what happens to the OTP when the email fails to send")])

begin("E062")   # PB-008
mod("PB-008.1", text=T(0),
    conditions=old("PB-008.1")["conditions"] + ["more than 300 seconds elapsed since creation (hard cap)"],
    facts=facts_of("PB-008.1", add=["otp_duration.effective_max <= 300 seconds"]),
    links=links_of("PB-008.1", add=[("depends-on", "PB-006.1",
                                     "the configured duration range that the 300 s hard cap overrides")]))

begin("E070")   # PB-024
mod("PB-024.1", text=T(0))

begin("E072")   # PB-030
mod("PB-030.2", text=T(1), facts=facts_of("PB-030.2", {"token_duration.default[auth]": "= 604800 seconds"}))

begin("E092")   # PB-028
mod("PB-028.3", text=T(2), facts=facts_of("PB-028.3", {"auth_alert.max_origins": "= 10"}))

begin("E095")   # PB-026
mod("PB-026.1", text=T(0), facts=facts_of("PB-026.1", {"mfa_duration.max": "<= 43200 seconds"}))

begin("E011")   # TMP-027
mod("TMP-027.1", text=T(0), about=about_of("TMP-027.1", add="update_id:rd"))

begin("E016")   # TMP-011: 3 sentences became 2
rm("TMP-011.1")
mod("TMP-011.2", text=T(0), conditions=["caller's context deadline expires or is cancelled"])
mod("TMP-011.3", text=T(1), kind="absence", modality="must-not", conditions=[],
    about=A("soft_timeout:def update_api:def wait_stage:rd"), facts=F("soft_timeout.exists = no"))

begin("E021")   # TMP-011
mod("TMP-011.3", text=T(2), facts=facts_of("TMP-011.3", {"soft_timeout.default": "= 30 seconds"}))

begin("E022")   # TMP-025
mod("TMP-025.1", text=T(0), about=about_of("TMP-025.1", drop=["registry"], add="update_id:rd"),
    conditions=["number of distinct Update IDs ever admitted in this run >= history.maxTotalUpdates"])
mod("TMP-025.2", text=T(1), facts=F("max_total.counts_rejected = yes"))

for _eid, _n in (("E024", 20), ("E105", 50)):   # TMP-023
    begin(_eid)
    mod("TMP-023.1", text=T(0), facts=facts_of("TMP-023.1", {"max_in_flight.default": f"= {_n}"}))

begin("E043")   # TMP-037
mod("TMP-037.1", text=T(0), modality="must", about=A("reset:def update:m client:act"),
    facts=F("reset.reapplies_updates = no"), links=[])
mod("TMP-037.2", text=T(1), kind="absence", modality="must-not", about=A("history:wr update:m"), links=[])

begin("E049")   # TMP-015
mod("TMP-015.1", text=T(0),
    about=A("abort_wf_continuing:def st_admitted:wr st_accepted:rd retries:rd history:wr"),
    facts=facts_of("TMP-015.1", {"abort_wf_continuing.carried_over[accepted]": "= yes"}),
    links=links_of("TMP-015.1",
                   renote={"TMP-014.1": "new-run variant of closing; accepted Updates are carried over instead of "
                                        "receiving the failure outcome"},
                   add=[("depends-on", "TMP-037.1",
                         "same durable WorkflowExecutionUpdateAdmitted event mechanism as the reset path")]))

begin("E056")   # TMP-034: new sentence 1 kept in the single statement
mod("TMP-034.1", text=T(0, 1), about=about_of("TMP-034.1", drop=["history"], set={"st_admitted": "m"}))

begin("E088")   # TMP-029
mod("TMP-029.1", text=T(0), facts=facts_of("TMP-029.1", {"speculative_wft.schedule_to_start_timeout": "= 10 seconds"}))

begin("E091")   # TMP-024
mod("TMP-024.1", text=T(0), facts=facts_of("TMP-024.1", {"max_in_flight_payloads.default": "= 41943040 bytes"}))

begin("E097")   # TMP-002: last sentence is gone
mod("TMP-002.1", text=T(0))
rm("TMP-002.4")

begin("E100")   # TMP-031
mod("TMP-031.1", text=T(0), facts=facts_of("TMP-031.1", add=["frontend_validation.empty_update_id = InvalidArgument"]))

begin("E010")   # IMM-009: the claim is now two sentences, still one statement
mod("IMM-009.1", text=T(0, 1), about=about_of("IMM-009.1", set={"notifications": "trg"}))

begin("E027")   # IMM-010: old second sentence is now two sentences, kept in IMM-010.2
mod("IMM-010.2", text=T(1, 2), facts=facts_of("IMM-010.2", {"trash_restore_assets.count": "= rows-restored"}),
    links=links_of("IMM-010.2", renote={"IMM-009.1": "sibling endpoint notifies only when rows were restored; here "
                                                     "the event is emitted even when zero rows changed"}))

for _eid, _d in (("E028", 90), ("E098", 60)):   # IMM-015 default
    begin(_eid)
    mod("IMM-015.2", text=T(1), facts=facts_of("IMM-015.2", {"trash_days.default": f"= {_d} days"}))

begin("E044")   # IMM-015
mod("IMM-015.1", text=T(0), modality="only-if", trigger="owner opens the trash view",
    about=about_of("IMM-015.1", add="owner:act"))

begin("E034")   # IMM-014
mod("IMM-014.1", text=T(0), modality="is", about=about_of("IMM-014.1", add="deleted_at:rd st_deleted:wr"),
    links=L(("depends-on", "IMM-012.1", "same endpoint; here the selection is by deletedAt, whatever the status"),
            ("depends-on", "IMM-008.2", "offline assets have deletedAt set while their status stays active")))

begin("E054")   # IMM-017
mod("IMM-017.1", text=T(0), kind="absence", modality="is", about=A("job_delete_check:def nightly_start:m"),
    facts=F("job_delete_check.scheduled = no"))
mod("IMM-017.2", text=T(1), trigger="owner opens the trash view",
    about=A("job_delete_check:def owner:act job_asset_delete:trg"))
mod("IMM-017.3", text=T(2), modality="must-not", about=A("job_delete_check:def owner:act"),
    links=L(("refines", "IMM-015.1", "expiry happens only when the owner opens the trash view"),
            ("jointly-imply", "IMM-017.1", ""), ("jointly-imply", "IMM-017.2", "")))

begin("E064")   # IMM-026
_c = old("IMM-026.1")["conditions"]
assert "first remaining promoted" in _c[1], _c
mod("IMM-026.1", text=T(0),
    conditions=[_c[0], "deleted was primary and at least 2 remain => most recently created remaining promoted", _c[2]])

begin("E080")   # IMM-016
mod("IMM-016.1", text=T(0), facts=facts_of("IMM-016.1", {"trash_days.effective[trash-disabled]": "= not-applied"}))

begin("E093")   # IMM-016
mod("IMM-016.1", text=T(0), about=about_of("IMM-016.1", add="delete_assets:trg"),
    links=links_of("IMM-016.1", add=[("depends-on", "IMM-017.1", "the nightly run that is no longer waited for")]))

begin("E081")   # IMM-038: second sentence is gone
mod("IMM-038.1", text=T(0), about=about_of("IMM-038.1", add="trash_restore:m"))
rm("IMM-038.2")

begin("E089")   # IMM-032
mod("IMM-032.1", text=T(0), about=about_of("IMM-032.1", set={"st_active": "wr"}))

# =====================================================================================================
# discovery: add
# =====================================================================================================
begin("E007")   # ACT-N54
ent("get_budget_bounds", "endpoint", "'get budget bounds' call", ["get budget bounds", "budget bounds"])
add(T(0), "limit", "at-most", "get_budget_bounds:def month_range:lim",
    facts=["month_range.max_months_after_current <= 60 months"],
    links=[("depends-on", "ACT-016.2", "the 60-month cap on the budget month range")])

begin("E030")   # ACT-N04
add(T(0, 1), "rule", "is",
    "movement_note:def transfer_category:rd cover_overspending:rd cover_overbudgeted:rd ui:act",
    links=[("depends-on", "ACT-022.1", "the 'Reassigned' lines those actions append to the month's notes")])

begin("E040")   # ACT-N53
add(T(0), "formula", "is",
    "to_budget:def api_month_summary:rd available_funds:rd last_month_overspent:rd budgeted:rd manual_hold:rd ui:act",
    links=[("depends-on", "ACT-014.1", "what the API month summary reports as forNextMonth"),
           ("depends-on", "ACT-004.1", "the server-side To Budget formula it mirrors")])

begin("E048")   # ACT-N03
ent("archive_category", "action", "archive a category", ["archive", "archiving", "archived category"])
add(T(0), "rule", "is", "archive_category:def hidden_category:wr", trigger="archive a category")
add(T(1), "invariant", "must-not", "archive_category:def to_budget:rd budgeted:rd hidden_category:rd",
    links=[("jointly-imply", "ACT-N03.1", "archiving only marks the category hidden"),
           ("jointly-imply", "ACT-027.2", "in an envelope budget hidden categories still count in totals")])

begin("E050")   # ACT-N02
add(T(0), "invariant", "must-not", "hold_action:def to_budget:lim", facts=["to_budget.min[after-hold] >= 0"],
    links=[("depends-on", "ACT-008.2", "the clamp of the held amount to at most the current To Budget")])
add(T(1), "rule", "is", "hold_action:def to_budget:rd",
    conditions=["To Budget negative immediately after a hold action completes"],
    links=[("refines", "ACT-N02.1", "")])

begin("E052")   # ACT-N52
add(T(0), "rule", "must", "transfer_category:def cat_balance:rd budgeted:rd",
    trigger="move money between two categories", conditions=["amount exceeds the source category's balance"],
    facts=["transfer_category.clamped = yes"])

begin("E063")   # ACT-N56
add(T(0), "rule", "must-not", "transfer_category:def ui:act")

begin("E087")   # ACT-N01
add(T(0), "limit", "at-most", "ui:def month_range:rd", facts=["ui.month_picker_max_forward = 60 months"])
add(T(1), "rule", "must-not", "month_range:lim ui:m", facts=["month_range.max_months_after_current <= 60 months"],
    links=[("refines", "ACT-N01.1", ""),
           ("depends-on", "ACT-016.2", "the 60-month cap on the budget month range")])

begin("E094")   # ACT-N51
add(T(0), "limit", "at-most", "month_range:lim budgeted:rd", facts=["month_range.max_months_after_current <= 24 months"])

begin("E099")   # ACT-N55
add(T(0), "rule", "is", "to_budget:def ui:act available_funds:m last_month_overspent:m budgeted:m manual_hold:m",
    links=[("depends-on", "ACT-004.1", "the four operands of the To Budget formula")])

begin("E015")   # PB-N01
add(T(0), "rule", "may", "mfa_record:def mfa:rd mfa_duration:cfg auth_method:rd",
    conditions=["response 'A different authentication method is required.'"],
    links=[("depends-on", "PB-024.1", "case (3): the MFA record is kept after a same-method attempt"),
           ("depends-on", "PB-027.1", "an MFA record expires after the collection's MFA duration")])

begin("E026")   # PB-N56
add(T(0), "rule", "is", "auth_response:def",
    links=[("refines", "PB-035.2", "own email is always included regardless of emailVisibility")])

begin("E037")   # PB-N52
add(T(0), "rule", "is", "auth_response:def token_key:rd auth_token:m", facts=["auth_response.includes_token_key = yes"])

begin("E042")   # PB-N03
ent("cli_client", "actor", "command-line client", ["CLI", "CLI client"])
add(T(0), "rule", "is", "auth_token:def cli_client:act auth_refresh:m",
    links=[("depends-on", "PB-031.3", "the server accepts the raw token without the 'Bearer ' prefix")])

begin("E066")   # PB-N02
add(T(0), "nonguarantee", "must-not", "request_otp:def email_enumeration:def",
    links=[("refines", "PB-002.1", "timing counterpart of the non-disclosure rule"),
           ("depends-on", "PB-003.1", "the existing-record path sends the email in the background, not awaited by the response")])

begin("E077")   # PB-N54
add(T(0), "rule", "is", "request_otp:def otp_cap:rd", conditions=["per-record issuance cap reached"],
    links=[("refines", "PB-004.1", "response body when the cap is hit")])

begin("E082")   # PB-N53
add(T(0), "rule", "is", "token_revocation:def auth_refresh:def auth_token:wr",
    facts=["auth_refresh.revokes_previous_tokens = yes"])

begin("E085")   # PB-N51
add(T(0), "limit", "must", "otp_length:lim otp_enabled:cfg", conditions=["OTP is enabled for the collection"],
    facts=["otp_length.min >= 4", "otp_length.max <= 6", "otp_length.default = 6"])

begin("E096")   # PB-N55
add(T(0), "permission", "may", "auth_alert:def superuser:act")

begin("E009")   # TMP-N01
add(T(0), "limit", "at-most", "wft:lim update:rd", facts=["wft.max_update_messages = 10"])
add(T(1), "invariant", "must-not", "max_in_flight:lim wft:rd", facts=["max_in_flight.max <= 10"],
    links=[("depends-on", "TMP-N01.1", "the per-task message limit that must not be exceeded"),
           ("depends-on", "TMP-023.1", "the in-flight limit setting history.maxInFlightUpdates")])

begin("E012")   # TMP-N52
add(T(0), "rule", "is", "rejection:def history:wr update:m", conditions=["Workflow rejects the Update"],
    facts=["rejection.history_trace = WorkflowExecutionUpdateRejected-event"])

begin("E019")   # TMP-N02
add(T(0), "rule", "may", "rejection:def max_total:rd update:m",
    links=[("depends-on", "TMP-025.2", "rejected Updates do not count toward the total-Updates limit")])

begin("E032")   # TMP-N56
add(T(0), "rule", "is", "update_api:def update:m")

begin("E036")   # TMP-N03
add(T(0), "invariant", "must", "delivery_order:def client:act update_api:rd wft:rd",
    links=[("depends-on", "TMP-027.1", "Updates are delivered to the worker in the order they were admitted")])

begin("E058")   # TMP-N51
add(T(0), "limit", "only-if", "max_in_flight:cfg update_api:def registry:rd",
    conditions=["number of Updates in the Registry strictly greater than history.maxInFlightUpdates"],
    facts=["max_in_flight.comparison = >", "max_in_flight.default = 10"])

begin("E067")   # TMP-N55
add(T(0), "sideeffect", "is", "rejection:def history:rd server:act worker:act", conditions=["worker rejects an Update"],
    facts=["rejection.history_trace = none"],
    links=[("refines", "TMP-001.1", "same no-history rule; adds the rejection counter metric")])

begin("E073")   # TMP-N54
add(T(0), "rule", "is", "registry:def max_in_flight:rd server:act")

begin("E076")   # TMP-N53
add(T(0), "rule", "may", "st_admitted:def client:act wait_stage:rd update_api:rd poll_api:m",
    conditions=["empty response with stage ADMITTED"], facts=["st_admitted.durable = yes"])

begin("E008")   # IMM-N56
add(T(0), "rule", "is", "job_file_delete:def job_asset_delete:trg offline:rd",
    conditions=["asset not offline", "deleteOnDisk requested"],
    links=[("refines", "IMM-022.1", "the original-and-sidecar branch of that rule")])

begin("E013")   # IMM-N55
add(T(0), "formula", "is", "trash_days:cfg web_client:act",
    links=[("depends-on", "IMM-015.1", "eligibility for automatic deletion: deletedAt at or before now minus trash.days")])

begin("E018")   # IMM-N53
add(T(0), "rule", "is", "delete_assets:def trash_enabled:cfg force_flag:rd", conditions=["administrator has disabled the trash"],
    facts=["delete_assets.server_reads_trash_enabled = yes"])

begin("E038")   # IMM-N02
add(T(0), "limit", "must", "trash_days:lim", facts=["trash_days.min >= 0 days", "trash_days.max <= 60 days"])

begin("E039")   # IMM-N54
add(T(0), "limit", "at-most", "delete_assets:lim perm_asset_delete:m", conditions=["more than 1000 asset ids"],
    facts=["delete_assets.max_ids = 1000", "delete_assets.status[too-many-ids] = 400"],
    links=[("depends-on", "IMM-003.1", "the access check that this validation precedes")])

begin("E051")   # IMM-N04
add(T(0), "rule", "at-most", "job_delete_check:def trash_days:rd job_file_delete:trg owner:m",
    links=[("depends-on", "IMM-017.3", "real deletion happens between trash.days and roughly trash.days + 1 day"),
           ("depends-on", "IMM-017.1", "the nightly retention sweep that needs no user interaction")])

begin("E078")   # IMM-N51
add(T(0), "rule", "is", "delete_assets:def perm_asset_delete:rd owner:act st_trashed:wr",
    facts=["delete_assets.partial_success = yes"])

begin("E084")   # IMM-N03
add(T(0), "invariant", "only-if", "st_trashed:def deleted_at:rd owner:act trash_restore:m",
    links=[("depends-on", "IMM-032.1", "the library scan preserves a user-trashed asset's state and timestamp")])

begin("E102")   # IMM-N52
add(T(0), "rule", "is", "job_file_delete:def job_asset_delete:trg offline:rd")

begin("E103")   # IMM-N01
add(T(0), "invariant", "only-if", "offline:def library_scan:rd job_delete_check:rd trashed_term:m",
    links=[("depends-on", "IMM-032.1", "the scan clears deletedAt when the file comes back"),
           ("depends-on", "IMM-019.2", "the retention sweep also expires offline assets")])
add(T(1), "nonguarantee", "must-not", "offline:def trash_restore:rd trash_empty:rd",
    facts=["offline.restorable_via_api = no"],
    links=[("jointly-imply", "IMM-011.1", "restore is a silent no-op for offline assets"),
           ("jointly-imply", "IMM-014.1", "emptying the trash does not remove offline assets")])

# =====================================================================================================
missing = sorted(set(EDITS) - set(OUT))
assert not missing, missing
with open(os.path.join(HERE, "edits.json"), "w") as f:
    json.dump({k: OUT[k] for k in sorted(OUT)}, f, indent=1, ensure_ascii=False)
n = sum(len(v) for v in OUT.values())
print(f"edits={len(OUT)} native changes={n} mean={n / len(OUT):.2f}")
