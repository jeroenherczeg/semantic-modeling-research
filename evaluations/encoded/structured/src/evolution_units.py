"""Hand encoding of experiments/versioning/evolution/{actual,pocketbase}/before.jsonl as structured units.
Run: .venv/bin/python evaluations/encoded/structured/src/evolution_units.py  (writes units json, then build.py builds before.json)"""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from h import *
OUT = os.path.dirname(HERE)
ROOT = os.path.abspath(os.path.join(OUT, "..", "..", ".."))

HOLD = "call:holdForNextMonth"
MENU = "ui:to_budget_menu.open"
RESET_ITEM = "ui:menu item 'Reset next month\\'s buffer'"
HOLD_ITEM = "ui:menu item 'Hold for next month'"
BOUNDARY = "time:month boundary m-1 -> m"

ACT = [
 # ACT-E01
 defn("ACT-E01.1", "to_budget[m]", "available_funds[m] + last_month_overspent[m] + total_budgeted[m] - buffered[m]",
      note="held amount = the month's manually held amount (cell `buffered`); total_budgeted is stored negated"),
 cons("ACT-E01.2", "invariant", holds="last_month_overspent[m] <= 0", label="last month's overspending is non-positive"),
 # ACT-E02
 defn("ACT-E02.1", "from_last_month[m]", "to_budget[m-1] + buffered[m-1]", rel=[rel("depends_on", "ACT-E01.1")]),
 cons("ACT-E02.2", "absence", of="guard", on=BOUNDARY, expr="to_budget[m-1] >= 0",
      label="previous To Budget is not clamped at zero"),
 # ACT-E03
 rule("ACT-E03.1", on=HOLD, if_=["to_budget[m] <= 0"], then=[none(), respond(body="false")],
      label="hold: nothing written unless To Budget > 0"),
 rule("ACT-E03.2", on=HOLD, if_=["to_budget[m] > 0"],
      then=[set_("buffered[m]", "buffered[m] + clamp(req.amount, -buffered[m], max(to_budget[m], 0))"),
            respond(body="true")],
      label="hold: clamped amount is added to the manual hold", rel=[rel("depends_on", "ACT-E01.1")]),
 # ACT-E04
 rule("ACT-E04.1", on="call:resetHold", then=[set_("buffered[m]", "0")], ep="explicit",
      label="reset hold: unconditional write of manual hold 0", note="budget/reset-hold; no precondition"),
 rule("ACT-E04.2", on="call:resetHold", then=[set_("to_budget[m]", "to_budget[m] + buffered[m]")],
      rel=[rel("derived_from", "ACT-E04.1"), rel("derived_from", "ACT-E01.1")],
      label="after reset nothing is held; held amount back in To Budget"),
 cons("ACT-E04.3", "invariant", holds="buffered[m] == 0", enforced=["call:resetHold"],
      rel=[rel("derived_from", "ACT-E04.1")], label="nothing is held for next month after a reset"),
 # ACT-E05
 rule("ACT-E05.1", on=MENU, via="desktop", if_=["to_budget[m] > 0"], then=[emit(HOLD_ITEM)]),
 rule("ACT-E05.2", on=MENU, via="desktop", if_=["to_budget[m] <= 0"], then=[emit(HOLD_ITEM, neg=True)]),
 rule("ACT-E05.3", on=MENU, via="desktop", if_=["to_budget[m] > 0"], then=[emit("ui:menu item 'Move to a category'")],
      label="same condition as 'Hold for next month'"),
 rule("ACT-E05.4", on="ui:to_budget_menu.hold_for_next_month", via="desktop", then=[emit("ui:hold amount step")],
      note="has no other effect", rel=[rel("depends_on", "ACT-E03")]),
 # ACT-E06
 rule("ACT-E06.1", on=MENU, via="desktop", if_=["ui.for_next_month[m] > 0"], then=[emit(RESET_ITEM)],
      rel=[rel("depends_on", "ACT-E04"), rel("depends_on", "ACT-E11.1")]),
 # ACT-E07
 rule("ACT-E07.1", on="call:setCategoryCarryover",
      then=[set_("carryover[k]", "req.flag", if_="req.start_month <= k and k <= latest_existing_month",
                 note="for each month k; latest_existing_month = latest budget month existing at the moment of the call")],
      label="flag written for every existing month from start", note="budget/set-carryover"),
 cons("ACT-E07.2", "absence", of="guard", on="call:setCategoryCarryover", expr="category.kind == 'expense'",
      note="the action does not check the category's type at all"),
 # ACT-E08
 defn("ACT-E08.1", "category.carried_in[m]", "if(carryover[m-1], leftover[m-1], max(0, leftover[m-1]))",
      if_=["category.kind == 'expense'"],
      note="flag of month m-1 decides what month m receives; flag set: whole balance, also when negative"),
 defn("ACT-E08.2", "last_month_overspent[m]", "sum_over(expense_categories, min(0, leftover[m-1]), not carryover[m-1])",
      note="aggregate over expense categories whose previous-month flag is off; non-positive; reduces to_budget[m]",
      rel=[rel("see", "ACT-E01.1")]),
 term("ACT-E08.kind", "category.kind", "entity", "enum", values=["expense", "income"]),
 # ACT-E09
 rule("ACT-E09.1", on="ui:click income category received amount", via="desktop",
      if_=["budget.type == 'envelope'", "category.kind == 'income'"],
      then=[emit("ui:category transactions for the month", note="opened directly")]),
 # ACT-E10
 defn("ACT-E10.1", "api.month.forNextMonth", "buffered[m]", note="public API budget-month summary; stored manual hold cell",
      rel=[rel("depends_on", "ACT-E01.1")]),
 # ACT-E11
 defn("ACT-E11.1", "ui.for_next_month[m]", "buffered[m]",
      note="desktop client: figure shown in the budget summary and used in the To Budget menu",
      rel=[rel("depends_on", "ACT-E01.1")]),
]

OTP_REQ = "http:POST /api/collections/{collection}/request-otp"
OTP_AUTH = "http:POST /api/collections/{collection}/auth-with-otp"
BAD = dict(status=400, message="Invalid or expired OTP")
PB = [
 # PB-E01
 term("PB-E01.rec", "record.exists", "predicate", "bool", gloss="an auth record of the path collection matches req.email"),
 rule("PB-E01.1", on=OTP_REQ, actor="anyone", group="pb.request_otp", seq=1,
      if_=["not record.exists or record.lookup_error"],
      then=[respond(200, body={"otpId": "string"}, note="otpId is a freshly generated random id"),
            create("otp", neg=True), emit("email:otp_code", neg=True)],
      label="request-otp: failed lookup still answers 200",
      note="lookup fails for ANY reason: no such record, or any other lookup error"),
 cons("PB-E01.2", "equivalence", cases=["record.exists", "not record.exists"], observable=["status", "body"],
      rules=["PB-E01.1", "PB-E03.1"], label="request-otp does not reveal whether the email exists"),
 # PB-E02
 rule("PB-E02.1", on=OTP_REQ, if_=["record.exists"], then=[emit("hook:OnRecordRequestOTPRequest")],
      label="hook fires only when a matching record was found"),
 rule("PB-E02.2", on=OTP_REQ, if_=["not record.exists"], then=[emit("hook:any", neg=True)],
      label="unknown email: no hook at all"),
 cons("PB-E02.3", "absence", of="operation", on=OTP_REQ,
      expr="'application code can intervene for an unknown email (e.g. create the user on the fly)'",
      rel=[rel("derived_from", "PB-E02.2")]),
 # PB-E03
 term("PB-E03.len", "config.otp.length", "config", "int", unit="chars", scope="per auth collection"),
 rule("PB-E03.1", on=OTP_REQ, actor="anyone", group="pb.request_otp", seq=3,
      if_=["record.exists", "otp.non_expired_count <= const.otp.reuse_threshold or app.is_dev"],
      then=[create("otp"), set_("otp.record_ref", "record.id"), set_("otp.collection_ref", "collection.id"),
            set_("otp.password", "random_digits(config.otp.length)"),
            emit("email:otp_code", to="record.email", timing="async", note="in the background"),
            respond(200, body={"otpId": "string"}, note="id of the new OTP")],
      label="request-otp: create OTP and mail it in the background", rel=[rel("depends_on", "PB-E04.1")]),
 # PB-E04
 term("PB-E04.thr", "const.otp.reuse_threshold", "constant", "int", default=9, scope="per auth record"),
 term("PB-E04.cnt", "otp.non_expired_count", "state", "int", scope="per auth record",
      gloss="non-expired OTPs the record already has"),
 rule("PB-E04.1", on=OTP_REQ, actor="anyone", group="pb.request_otp", seq=2,
      if_=["record.exists", "otp.non_expired_count > const.otp.reuse_threshold", "not app.is_dev"],
      then=[create("otp", neg=True), emit("email:otp_code", neg=True),
            respond(200, body={"otpId": "string"}, note="id of the most recently issued OTP")],
      label="request-otp: issuance cap reuses last OTP"),
 # PB-E05
 rule("PB-E05.1", on="event:otp_email_send_failed", then=[delete("otp", note="the just-created OTP"), emit("log:error")],
      label="OTP mail failure deletes the OTP"),
 cons("PB-E05.2", "ordering", seq=["PB-E03.1", "PB-E05.1"], strict=True,
      note="the client has already received 200 with that otpId"),
 # PB-E06
 rule("PB-E06.1", on=OTP_AUTH, group="pb.auth_otp", seq=1, if_=["not otp.exists"], then=[respond(**BAD)],
      label="auth-with-otp: unknown otpId"),
 rule("PB-E06.2", on=OTP_AUTH, group="pb.auth_otp", seq=2, if_=["otp.collection_ref != collection.id"],
      then=[respond(**BAD)], label="auth-with-otp: OTP of a different collection than the path"),
 rule("PB-E06.3", on=OTP_AUTH, group="pb.auth_otp", seq=3, if_=["otp.expired"], then=[respond(**BAD)],
      label="auth-with-otp: expired OTP"),
 rule("PB-E06.4", on=OTP_AUTH, group="pb.auth_otp", seq=4, if_=["not otp.record.exists"], then=[respond(**BAD)],
      label="auth-with-otp: auth record of the OTP no longer exists"),
 rule("PB-E06.5", on=OTP_AUTH, group="pb.auth_otp", seq=6, if_=["req.password != otp.password"],
      then=[respond(**BAD)], label="auth-with-otp: wrong password"),
 cons("PB-E06.6", "equivalence",
      cases=["not otp.exists", "otp.collection_ref != collection.id", "otp.expired", "not otp.record.exists",
             "req.password != otp.password"],
      observable=["status", "message"], rules=["PB-E06.1", "PB-E06.2", "PB-E06.3", "PB-E06.4", "PB-E06.5"],
      label="all OTP-specific failures are one generic 400"),
 # PB-E07
 term("PB-E07.max", "const.otp_attempts.max", "constant", "int", default=5, scope="per (auth record, client IP)"),
 term("PB-E07.win", "const.otp_attempts.window", "constant", "duration", unit="s", default=180),
 term("PB-E07.cnt", "otp_attempts.count", "state", "int", scope="per (auth record, client IP)",
      gloss="auth-with-otp attempts in the current window, including this one"),
 rule("PB-E07.1", on=OTP_AUTH, group="pb.auth_otp", seq=5, if_=["otp_attempts.count > const.otp_attempts.max"],
      not_required=["req.password != otp.password"],
      then=[respond(429, message="Too many attempts, please try again later with a new OTP.")],
      label="auth-with-otp: brute-force guard"),
 cons("PB-E07.2", "ordering", strict=True,
      seq=["PB-E06.1", "PB-E06.2", "PB-E06.3", "PB-E06.4", "PB-E07.1", "PB-E06.5"],
      label="guard after OTP+record resolved, before password compare"),
 # PB-E08
 rule("PB-E08.1", on=OTP_AUTH, if_=["req.password == otp.password", "auth_response.error == null"],
      not_required=["resp.status == 200"],
      then=[delete("otp", best_effort=True, note="a failure to delete is only logged")],
      label="correct OTP deleted after auth-response returns without error", rel=[rel("depends_on", "PB-E10")]),
 rule("PB-E08.2", on=OTP_AUTH, if_=["req.password == otp.password", "auth_response.error != null"],
      then=[delete("otp", neg=True)], note="e.g. the AuthRule check fails",
      label="auth-response step fails: OTP not deleted"),
 cons("PB-E08.3", "invariant", holds="otp.deleted",
      if_=["req.password == otp.password", "resp.status == 401", "resp.body.mfa_id != null"],
      label="OTP deleted also when MFA answers 401 with an mfaId"),
 cons("PB-E08.4", "ordering", seq=["event:auth_response", "delete otp"], strict=True),
 # PB-E09
 rule("PB-E09.1", on=OTP_AUTH, if_=["req.password == otp.password"],
      then=[set_("record.verified", "true", neg=True)],
      note="stated reason: not known whether the OTP reached the user through their email address (could be SMS or another channel)",
      label="OTP login never changes verified"),
 # PB-E10
 term("PB-E10.mfa", "config.mfa.enabled", "config", "bool", scope="per auth collection"),
 rule("PB-E10.1", on=OTP_AUTH, if_=["req.password == otp.password", "config.mfa.enabled == true"],
      then=[respond(401, body={"mfaId": "string"}), create("auth_token", neg=True)],
      label="correct OTP with MFA enabled: 401 {mfaId}, no token"),
 rule("PB-E10.2", on=OTP_AUTH, if_=["req.password == otp.password", "config.mfa.enabled == false"],
      then=[respond(200, body={"token": "string", "record": "record"})],
      label="correct OTP with MFA disabled: 200 token + record"),
 cons("PB-E10.3", "invariant", holds="'email' in resp.record.fields", if_=["resp.status == 200"],
      label="the record's own email is included"),
 cons("PB-E10.4", "invariant", holds="'password' not in resp.record.fields and 'tokenKey' not in resp.record.fields",
      if_=["resp.status == 200"], label="tokenKey and password never included"),
]

def build(repo, units):
    """Same output format as models/structured/build.py (which cannot be used here: see NOTES.md, bug B1/B2)."""
    sys.path.insert(0, os.path.join(ROOT, "models", "structured"))
    import schema
    env = {}
    for line in open(os.path.join(ROOT, "experiments/versioning/evolution", repo, "before.jsonl")):
        if line.strip():
            o = json.loads(line); env[o["id"]] = o
    units = mangle(units)
    seen = set()
    for u in units:
        home = env[u["obs"][0]]
        u.setdefault("ep", home["epistemic"]); u.setdefault("intent", home["intent"])
        schema.validate(u)
        assert len(u.get("label", "")) <= 70, u["id"]
        assert u["id"] not in seen; seen.add(u["id"])
        assert all(o in env for o in u["obs"])
        for i in u.get("ev", []): assert i < len(home["evidence"])
    for oid, o in env.items():   # verbatim uncertainty / conflict caveats, as build.py would generate them
        for field, aspect, suffix in (("uncertainty", "uncertainty", "unc"), ("conflicts", "source_conflict", "conf")):
            text = (o.get(field) or "").strip()
            if text:
                about = [u["id"] for u in units if u["obs"][0] == oid and u["kind"] != "caveat"]
                units.append(schema.validate(mangle({"id": f"{oid}.{suffix}", "kind": "caveat", "obs": [oid],
                    "aspect": aspect, "text": text, "about": about, "auto": True, "ep": o["epistemic"],
                    "intent": o["intent"]})))
    ids = {u["id"] for u in units}
    for u in units:
        for f in ("about", "of", "rules"):
            if f == "of" and u["kind"] != "example": continue
            for t in u.get(f, []) or []: assert t in ids, (u["id"], t)
        for r in u.get("rel", []) or []: assert r["to"] in ids or r["to"] in env, (u["id"], r)
    covered = {o for u in units for o in u["obs"]}
    assert covered == set(env), set(env) - covered
    obs = [{k: o[k] for k in ("id", "repo", "sha", "epistemic", "intent", "researcher", "evidence")} for o in env.values()]
    d = os.path.join(OUT, "evolution", repo); os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "before.json"), "w") as f:
        json.dump({"format": "structured-behavior/1", "observations": obs, "units": units}, f, ensure_ascii=False,
                  separators=(",", ":")); f.write("\n")
    print(repo, len(obs), "observations", len(units), "units")

if __name__ == "__main__":
    build("actual", ACT); build("pocketbase", PB)
