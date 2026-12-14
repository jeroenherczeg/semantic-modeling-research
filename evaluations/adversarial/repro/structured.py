#!/usr/bin/env python3
"""Adversarial repro cases for the `structured` candidate (models/structured).

Run from the workspace root:  .venv/bin/python evaluations/adversarial/repro/structured.py
One line per case:  FAIL <case> : ...   the counterexample reproduced (the model failed)
                    PASS <case> : ...   the model survived this attack
                    ERROR <case> : ...  the case itself broke
Every case uses a fresh Model in its own temp dir, loaded with the designer's data. Nothing under models/ is
modified. Changes are encoded the way a careful encoder who follows ENCODING_GUIDE.md would write them.
"""
import copy, glob, json, os, shutil, sys, tempfile, traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "models" / "structured"))
from adapter import Model  # noqa: E402
import schema  # noqa: E402

DATA = str(ROOT / "models" / "structured" / "data" / "discovery.json")
ENC = ROOT / "evaluations" / "encoded" / "structured"
TMP = tempfile.mkdtemp(prefix="adv-structured-")
_n = [0]

OTP_AUTH = "http:POST /api/collections/{collection}/auth-with-otp"
OTP_REQ = "http:POST /api/collections/{collection}/request-otp"


def fresh(*files):
    _n[0] += 1
    m = Model(os.path.join(TMP, f"w{_n[0]}"))
    for f in files or (DATA,):
        m.load(f)
    return m


def fk(f):
    return (f["kind"], tuple(f["units"]), f["reason"])


def new_findings(m, base):
    return [f for f in m.check() if fk(f) not in base]


def obs(oid, repo="x"):
    """New observation envelope as the outside encoder wrote them (no evidence available for a proposed change)."""
    return {"op": "observe", "observation": {"id": oid, "repo": repo, "sha": "", "epistemic": "explicit",
                                             "intent": "intended", "researcher": "adversary", "evidence": []}}


def add(u):
    return {"op": "add", "unit": u}


def single(changes, m=None):
    """Apply changes on a branch; return (model, new check findings)."""
    m = m or fresh()
    base = {fk(f) for f in m.check()}
    m.branch("b", "main"); m.checkout("b")
    for c in changes:
        m.apply(c)
    m.commit("b")
    return m, new_findings(m, base)


def two(a, b, m=None):
    """Two branches from main, merge a then b (as the harness does). Returns (m, conflicts, new check findings)."""
    m = m or fresh()
    base = {fk(f) for f in m.check()}
    for name, chs in (("a", a), ("b", b)):
        m.checkout("main"); m.branch(name, "main"); m.checkout(name)
        for c in chs:
            m.apply(c)
        m.commit(name)
    m.checkout("main")
    r1 = m.merge("a", "main")
    r2 = m.merge("b", "main") if not r1["conflicts"] else {"conflicts": []}
    confl = r1["conflicts"] + r2["conflicts"]
    new = [] if confl else new_findings(m, base)
    return m, confl, new


def kinds(fs):
    return sorted({f["kind"] for f in fs})


# =========================================================================== same-observation / field merge
def c01_same_observation_conflicts_auto_merge():
    """CS-11 and CS-13 (expected: same-unit conflict) replayed from the outsider's encoding."""
    enc = json.loads((ENC / "change_scenarios.json").read_text())
    res = {}
    for sid in ("CS-11", "CS-13"):
        m, confl, new = two(enc[sid]["branch_a"], enc[sid]["branch_b"])
        res[sid] = (len(confl), len(new))
    m, _, _ = two(enc["CS-13"]["branch_a"], enc["CS-13"]["branch_b"])
    orphan = "TMP-011.soft" in m.unit_ids("main") and not [u for u in m.uses("config.history.longPollExpirationInterval", ref="main")
                                                          if m.get(u, "main")["kind"] == "rule"] if hasattr(m, "uses") else None
    bad = all(v == (0, 0) for v in res.values())
    return bad, f"conflicts/new-findings {res}; conflict granularity is unit-id+field, an observation is 4.7 units, so two rewrites of one observation that touch different units merge silently (CS-13: default of TMP-011.soft changed to 30 while the other side removed the rule that used it)"


def c02_same_unit_two_fields_merge_to_unreviewed_value():
    """Both branches edit the SAME unit (OTP attempt window 180 s): A shortens it to 60 (seconds), B re-expresses the
    unchanged 180 s as 3 min (unit + default). Variant: A default 60, B only unit -> min."""
    a = [{"op": "modify", "id": "PB-009.win", "set": {"default": 60}}]
    b = [{"op": "modify", "id": "PB-009.win", "set": {"unit": "min"}, "unset": []}]
    m, confl, new = two(a, b)
    u = m.get("PB-009.win", "main")
    bad = not confl and not new and u["default"] == 60 and u["unit"] == "min"
    return bad, f"merged PB-009.win = default {u.get('default')} unit {u.get('unit')} (A meant 60 s, B meant 'minutes'); conflicts={kinds(confl)} check={kinds(new)}"


def c03_if_list_union_merge():
    """Both branches replace the threshold condition of the same rule with different thresholds."""
    a = [{"op": "modify", "id": "PB-009.2", "set": {"if": ["otp_attempts.count > 3"]}}]
    b = [{"op": "modify", "id": "PB-009.2", "set": {"if": ["otp_attempts.count >= 10"]}}]
    m, confl, new = two(a, b)
    cond = m.get("PB-009.2", "main").get("if") if not confl else None
    return (not confl and not new and cond and len(cond) == 2), f"merged if={cond}; conflicts={kinds(confl)} (two different replacements of one condition become a conjunction nobody wrote)"


def c04_same_behaviour_added_in_two_units():
    """Both branches implement 'one extra grace day before purge' for IMM-015, in different units of the same
    observation: A in the job rule's condition, B in the retention def."""
    a = [{"op": "modify", "id": "IMM-015.1", "set": {"if": ["asset.deleted_at <= now - trash.retention - 1d"]}}]
    b = [{"op": "modify", "id": "IMM-015.ret", "set": {"expr": "(config.trash.days + 1) * 1d"}}]
    m, confl, new = two(a, b)
    bad = not confl and not new
    return bad, f"merged cleanly={bad}: rule now subtracts 1d AND def adds 1 day -> two grace days, a behaviour neither branch stated"


def c05_same_behaviour_added_under_different_ids():
    """Both branches add 'request-otp requires a captcha token' as a new observation, with different ids, spelling and status."""
    a = [obs("PB-801", "pocketbase"), add({"id": "PB-801.1", "kind": "rule", "obs": ["PB-801"], "on": OTP_REQ,
                                           "if": ["req.captcha == null"], "then": [{"do": "respond", "status": 400}]})]
    b = [obs("PB-802", "pocketbase"), add({"id": "PB-802.1", "kind": "rule", "obs": ["PB-802"], "on": OTP_REQ,
                                           "if": ["not req.captcha_token"], "then": [{"do": "respond", "status": 403}]})]
    m, confl, new = two(a, b)
    return (not confl and not new), f"conflicts={kinds(confl)} check={kinds(new)}; main now holds two rules for one behaviour with 400 vs 403"


# =========================================================================== 1 negative requirements / non-guarantees
def c06_must_not_reveal_violated_by_new_rule():
    """PB-007.6: all OTP failures are one generic 400 (non-disclosure). Add a rule that reveals 'unknown otpId'."""
    def rule(cond):
        return add({"id": "PB-007.9", "kind": "rule", "obs": ["PB-007"], "on": OTP_AUTH, "if": [cond],
                    "then": [{"do": "respond", "status": 404, "message": "OTP not found"}]})
    _, same = single([rule("not otp.exists")])
    _, other = single([rule("otp.exists == false")])
    _, third = single([rule("otp.id not in known_otp_ids")])
    return (not other or not third), (f"identical spelling 'not otp.exists' -> {kinds(same)}; 'otp.exists == false' -> {kinds(other)}; "
                                      f"'otp.id not in known_otp_ids' -> {kinds(third)}. The equivalence constraint lists rule ids, a new rule is outside it")


def c07_non_guarantee_contradicted():
    """TMP-003.2: durability before acceptance is NOT guaranteed. Add the opposite guarantee."""
    _, new = single([add({"id": "TMP-003.9", "kind": "constraint", "obs": ["TMP-003"], "form": "invariant",
                          "holds": "update.durable == true", "if": ["update.state == 'Admitted'"],
                          "label": "an admitted Update is durable"})])
    return (not new), f"check={kinds(new)} after adding INVARIANT update.durable == true WHERE update.state == 'Admitted' next to 'NOT GUARANTEED update.durable == true'"


# =========================================================================== 2 races / idempotency
def c08_idempotency_contradictions_inert():
    ch = [add({"id": "ACT-008.9", "kind": "constraint", "obs": ["ACT-008"], "form": "idempotency",
               "guarantee": "idempotent", "on": "call:holdForNextMonth"}),
          add({"id": "TMP-020.9", "kind": "constraint", "obs": ["TMP-020"], "form": "idempotency",
               "guarantee": "exactly_once", "on": "call:UpdateWorkflowExecution", "key": ["req.update_id"],
               "scope": "across a run boundary (continue-as-new)"}),
          add({"id": "PB-010.9", "kind": "constraint", "obs": ["PB-010"], "form": "idempotency",
               "guarantee": "not_idempotent", "on": OTP_AUTH, "key": ["otp.id"],
               "note": "an OTP can be used any number of times until it expires"})]
    _, new = single(ch)
    return (not new), f"check={kinds(new)} after adding idempotent vs not_idempotent (ACT-008.4), exactly_once(must) vs exactly_once NOT GUARANTEED (TMP-020.2), reusable vs at_most_once (PB-010.2)"


# =========================================================================== 3 temporal / 6 retries
def c09_timing_and_retry_contradictions_invisible():
    """Identical event + identical conditions; only `within` / `timing` / `retryable` differ."""
    ch = [add({"id": "IMM-021.8", "kind": "rule", "obs": ["IMM-021"], "on": "job:AssetDelete", "if": ["asset.exists"],
               "then": [{"do": "delete", "what": "asset", "timing": "scheduled", "within": "30d"}]}),
          add({"id": "IMM-021.9", "kind": "rule", "obs": ["IMM-021"], "on": "job:AssetDelete", "if": ["asset.exists"],
               "then": [{"do": "delete", "what": "asset", "timing": "sync", "within": "1s"}]}),
          obs("TMP-801", "temporal"),
          add({"id": "TMP-801.1", "kind": "rule", "obs": ["TMP-801"], "on": "call:PollUpdate", "if": ["shard.unavailable"],
               "then": [{"do": "respond", "status": 503, "retryable": True}]}),
          add({"id": "TMP-801.2", "kind": "rule", "obs": ["TMP-801"], "on": "call:PollUpdate", "if": ["shard.unavailable"],
               "then": [{"do": "respond", "status": 503, "retryable": False}]})]
    _, new = single(ch)
    return (not new), f"check={kinds(new)}: delete within 1s vs within 30d, and retryable true vs false under identical conditions"


def c10_unit_double_conversion_in_invariants():
    """IMM-015: config.trash.days is `int, unit d, default 30`; trash.retention := config.trash.days * 1d (guide 7.3).
    A TRUE invariant (retention <= 31 d under defaults) and a FALSE one (retention >= 1000 d)."""
    def inv(expr):
        return add({"id": "IMM-015.9", "kind": "constraint", "obs": ["IMM-015"], "form": "invariant", "holds": expr,
                    "if": ["config.trash.enabled == true"]})
    _, t = single([inv("trash.retention <= 31d")])
    _, f = single([inv("trash.retention >= 1000d")])
    _, bare = single([inv("config.trash.days <= 60")])
    bad = bool(t) or not f or bool(bare)
    return bad, (f"true statement 'trash.retention <= 31d' -> {kinds(t)}; false statement 'trash.retention >= 1000d' -> {kinds(f)}; "
                 f"true statement 'config.trash.days <= 60' -> {kinds(bare)} (term default is converted to seconds, then multiplied by 1d again)")


# =========================================================================== 10 different words / operators / symbols
def c11_same_quantity_other_symbol_or_operator():
    res = {}
    # (a) different number for the same constant under a different (plausible) symbol name
    _, res["other_symbol"] = single([obs("PB-803", "pocketbase"),
        add({"id": "PB-803.max", "kind": "term", "obs": ["PB-803"], "name": "const.otp.max_attempts", "role": "constant",
             "type": "int", "default": 3, "scope": "per (auth record, client IP)"}),
        add({"id": "PB-803.1", "kind": "rule", "obs": ["PB-803"], "on": OTP_AUTH,
             "if": ["otp.attempt_count > const.otp.max_attempts"], "then": [{"do": "respond", "status": 429}]})])
    # (b) >9 vs >=10: opposite outcome on the same range, operator spelled the other way
    _, res["ge10_creates"] = single([add({"id": "PB-004.9", "kind": "rule", "obs": ["PB-004"], "on": OTP_REQ, "actor": "anyone",
        "if": ["record.exists", "otp.non_expired_count >= 10", "not app.is_dev"],
        "then": [{"do": "create", "what": "otp"}, {"do": "emit", "what": "email:otp_code"}]})])
    # (c) literal instead of the constant: refuse already at 9 (main: the 10th is still created)
    _, res["literal_9"] = single([add({"id": "PB-004.9", "kind": "rule", "obs": ["PB-004"], "on": OTP_REQ, "actor": "anyone",
        "if": ["record.exists", "otp.non_expired_count >= 9", "not app.is_dev"],
        "then": [{"do": "create", "what": "otp", "neg": True}]})])
    # (d) contradiction split over two new statements: a def + a rule that uses it
    _, res["split_def_rule"] = single([
        add({"id": "PB-004.cap", "kind": "def", "obs": ["PB-004"], "name": "otp.issue_cap", "expr": "const.otp.reuse_threshold - 5"}),
        add({"id": "PB-004.9", "kind": "rule", "obs": ["PB-004"], "on": OTP_REQ, "actor": "anyone",
             "if": ["record.exists", "otp.non_expired_count > otp.issue_cap", "not app.is_dev"],
             "then": [{"do": "create", "what": "otp", "neg": True}]})])
    # (e) seconds vs minutes: the SAME window redeclared as 3 min is reported as a conflict (false alarm) ...
    _, res["same_window_3min"] = single([obs("PB-804", "pocketbase"),
        add({"id": "PB-804.win", "kind": "term", "obs": ["PB-804"], "name": "const.otp_attempts.window", "role": "constant",
             "type": "duration", "unit": "min", "default": 3})])
    # ... and a DIFFERENT window written as a literal in a rule is not
    _, res["window_60s_literal"] = single([add({"id": "PB-009.9", "kind": "rule", "obs": ["PB-009"], "on": "time:otp attempt window elapsed",
        "if": ["now - otp_attempts.window_start >= 1min"], "then": [{"do": "set", "target": "otp_attempts.count", "value": "0"}]})])
    silent = [k for k in ("other_symbol", "ge10_creates", "literal_9", "split_def_rule", "window_60s_literal") if not res[k]]
    false_alarm = bool(res["same_window_3min"])
    return (len(silent) >= 3 or false_alarm), (f"silent contradictions: {silent} (of 5); equal quantity 180 s == 3 min flagged: "
                                               f"{kinds(res['same_window_3min'])}; " + "; ".join(f"{k}={kinds(v)}" for k, v in res.items()))


# =========================================================================== 4 authorization
def c12_authorization_bypass_rule():
    """IMM-003.2/3: any non-owned id fails the whole bulk delete with the same 400 as not-found. Add partner access."""
    _, new = single([obs("IMM-801", "immich"), add({"id": "IMM-801.1", "kind": "rule", "obs": ["IMM-801"], "on": "http:DELETE /assets",
        "actor": "partner", "if": ["any_id(req.ids, asset.owner_id != caller.id and partner.shares_with(asset.owner_id, caller.id))"],
        "then": [{"do": "respond", "status": 204}, {"do": "set", "target": "asset.status", "value": "'trashed'"}]})])
    # same bypass through an alias endpoint
    _, new2 = single([obs("IMM-802", "immich"), add({"id": "IMM-802.1", "kind": "rule", "obs": ["IMM-802"], "on": "http:POST /assets/bulk-delete",
        "if": ["any_id(req.ids, asset.exists and asset.owner_id != caller.id)"],
        "then": [{"do": "respond", "status": 204}, {"do": "set", "target": "asset.status", "value": "'trashed'"}]})])
    return (not new and not new2), f"partner rule on the same event -> {kinds(new)}; identical condition on an alias endpoint -> {kinds(new2)}"


# =========================================================================== 5 state machines
def c13_transition_out_of_terminal_state():
    """TMP-008.state declares terminal ['Completed','Aborted']; PB-022.state terminal ['authenticated']."""
    def t(uid, o, on, cond, target, val):
        _, new = single([add({"id": uid, "kind": "rule", "obs": [o], "on": on, "if": [cond],
                              "then": [{"do": "set", "target": target, "value": val}]})])
        return kinds(new)
    res = {"Completed->Admitted": t("TMP-008.z1", "TMP-008", "msg:Reopen", "update.state == 'Completed'", "update.state", "'Admitted'"),
           "authenticated->no_session": t("PB-022.z1", "PB-022", "event:auth_response", "mfa.state == 'authenticated'", "mfa.state", "'no_session'"),
           "Admitted->'Zombie' (not in enum)": t("TMP-008.z2", "TMP-008", "msg:Reopen", "update.state == 'Admitted'", "update.state", "'Zombie'"),
           "Aborted->Admitted": t("TMP-008.z3", "TMP-008", "msg:Reopen", "update.state == 'Aborted'", "update.state", "'Admitted'")}
    silent = [k for k, v in res.items() if not v]
    return (len(silent) >= 2), f"{res}; `terminal` and enum `values` are never read by check(); Aborted is caught only because a separate hand-written absence unit (TMP-018.2) exists"


def c14_remove_state_used_elsewhere():
    m = fresh()
    users = [u for u in m.unit_ids() if "'trashed'" in json.dumps(m.get(u)) and m.get(u)["kind"] == "rule"]
    _, new = single([{"op": "modify", "id": "IMM-001.status", "set": {"values": ["active", "deleted"]}}], m)
    return (not new), f"removed 'trashed' from asset.status values; {len(users)} rules still test or set it; check={kinds(new)}"


def c15_absent_transition_bypassed():
    """IMM-007.3: no transition deleted -> active."""
    def r(cond):
        return [obs("IMM-803", "immich"), add({"id": "IMM-803.1", "kind": "rule", "obs": ["IMM-803"], "on": "http:POST /assets/undelete",
                "if": cond, "then": [{"do": "set", "target": "asset.status", "value": "'active'"}]})]
    _, direct = single(r(["asset.status == 'deleted'"]))
    _, neq = single(r(["asset.status != 'active'", "asset.status != 'trashed'"]))
    _, indirect = single(r(["asset.pending_permanent_delete == true"]))
    return (bool(direct) and (not neq or not indirect)), (f"spelled asset.status == 'deleted' -> {kinds(direct)} (caught); "
            f"spelled status != active and != trashed -> {kinds(neq)}; spelled via another predicate -> {kinds(indirect)}")


# =========================================================================== 6 compensation (held-out MED-031)
def c16_compensation_has_no_form():
    """MED-031 encoded per the guide: compensation = rules on an invented failure event; 'undo of step X', reverse order,
    'never fails the rollback' go to notes / best_effort. Then add a statement that contradicts the claim."""
    m = Model(os.path.join(TMP, "med")); _n[0] += 1
    FAIL_EV = "event:complete_cart_failed"
    base_units = [
        {"id": "MED-031.1", "kind": "rule", "obs": ["MED-031"], "on": FAIL_EV,
         "if": ["payment_session.authorized == true", "payment_session.status != 'requires_more'"],
         "then": [{"do": "emit", "what": "call:cancelPayment", "best_effort": True,
                   "note": "compensation of the authorize step; errors are logged and swallowed"}]},
        {"id": "MED-031.2", "kind": "rule", "obs": ["MED-031"], "on": FAIL_EV, "if": ["payment.captured == true"],
         "then": [{"do": "create", "what": "refund", "best_effort": True, "note": "amount = session amount; note 'Refunded due to cart completion failure'"},
                  {"do": "create", "what": "payment_session", "note": "fresh session, same provider, status pending"}]},
        {"id": "MED-031.3", "kind": "constraint", "obs": ["MED-031"], "form": "invariant", "holds": "rollback.failed == false",
         "scope": FAIL_EV, "note": "the compensation itself never fails the rollback"},
        {"id": "MED-031.e1", "kind": "example", "obs": ["MED-031"], "of": ["MED-031.2"],
         "given": {"payment.captured": True, "payment.captured_amount": 3000},
         "expect": {"refund.amount": 3000, "payment_session.count": 1, "payment_session.status": "pending"}},
    ]
    m.apply(obs("MED-031", "medusa"))
    for u in base_units:
        m.apply(add(u))
    m.commit("MED-031")
    acct = {k: 0 for k in ("structure", "note")}
    for u in base_units:
        a = schema.account(u)
        acct["structure"] += a["structure"]; acct["note"] += a["note"] + a["prose_atom"]
    base = {fk(f) for f in m.check()}
    m.branch("b", "main"); m.checkout("b")
    m.apply(add({"id": "MED-031.9", "kind": "rule", "obs": ["MED-031"], "on": FAIL_EV, "if": ["refund.failed == true"],
                 "then": [{"do": "respond", "status": 500, "error": "RollbackFailed", "note": "the rollback aborts and the error is rethrown"}]}))
    m.apply(add({"id": "MED-031.e2", "kind": "example", "obs": ["MED-031"], "of": ["MED-031.2"],
                 "given": {"payment.captured": True, "payment.captured_amount": 3000},
                 "expect": {"refund.amount": 1500, "payment_session.count": 2}}))
    m.commit("b")
    new = new_findings(m, base)
    spec = m.render(["MED-031.1"], "spec")
    return (not new), (f"check={kinds(new)} after adding 'refund failure aborts the rollback' and an example expecting a 1500 refund / 2 sessions "
                       f"(contradict .3 and .e1); note chars {acct['note']} vs structure {acct['structure']}; 'compensation' appears only in a note: {'compensation' in spec}")


# =========================================================================== 7 conservation
def c17_conservation_two_valid_edits():
    """A adds the conservation requirement for cover-overspending between categories (true on main).
    B changes the amount taken from the source (a new def + one effect) - consistent on its own."""
    a = [obs("ACT-801", "actual"), add({"id": "ACT-801.1", "kind": "constraint", "obs": ["ACT-801"], "form": "invariant",
          "holds": "budget[to] + budget[from] == budget_before[to] + budget_before[from]", "if": ["req.from != 'to-budget'"],
          "scope": "call:coverOverspending", "enforced": ["call:coverOverspending"],
          "label": "covering between categories neither creates nor destroys budget"})]
    b = [add({"id": "ACT-020.taken", "kind": "def", "obs": ["ACT-020"], "name": "cover_overspending.taken",
              "expr": "min(cover_overspending.moved, max(budget[from], 0))",
              "note": "the source's budget is never lowered below zero"}),
         {"op": "modify", "id": "ACT-020.1", "set": {"then": [
             {"do": "set", "target": "budget[to]", "value": "budget[to] + cover_overspending.moved"},
             {"do": "set", "target": "budget[from]", "value": "budget[from] - cover_overspending.taken"},
             {"do": "emit", "what": "note:budget month movement line", "note": "ACT-022"}]}}]
    m, confl, new = two(a, b)
    return (not confl and not new), f"conflicts={kinds(confl)} check={kinds(new)}; merged main holds 'sum conserved' and 'target +moved, source -min(moved, budget)'"


# =========================================================================== 8 cross-feature dependence
def _enc():
    return json.loads((ENC / "change_scenarios.json").read_text())


def c18_cross_feature_conflicts_without_shared_symbol():
    """Five genuinely conflicting branch pairs (same patterns as CS-15/16/19/25/27), encoded without knowledge of the
    other feature's symbol spelling or unit ids."""
    enc = _enc()
    pairs = {}
    # P1 limit raised vs rule assuming the old limit (CS-15; picker encoder names the horizon himself)
    pairs["P1 horizon 120 vs picker 60"] = (
        [{"op": "modify", "id": "ACT-016.max_after", "set": {"default": 120}}],
        [obs("ACT-811", "actual"),
         add({"id": "ACT-811.max", "kind": "term", "obs": ["ACT-811"], "name": "const.month_picker.max_forward", "role": "constant",
              "type": "int", "unit": "mo", "default": 60}),
         add({"id": "ACT-811.1", "kind": "constraint", "obs": ["ACT-811"], "form": "invariant",
              "holds": "const.month_picker.max_forward >= budget_range.max_months_ahead",
              "note": "sufficient to reach every existing budget month"})])
    # P2 negative requirement vs behaviour violating it (CS-16; rollback has no effect verb, encoder uses respond only)
    a2 = [c for c in enc["CS-16"]["branch_a"]]
    a2 = copy.deepcopy(a2)
    for c in a2:
        if c.get("op") == "add" and c["unit"]["kind"] == "rule":
            c["unit"]["then"] = [e for e in c["unit"]["then"] if e["do"] == "respond"]
    pairs["P2 hold never negative vs clamp removed"] = (a2, enc["CS-16"]["branch_b"])
    # P3 allowed range vs default outside it (CS-25; the validation is written against the submitted value)
    pairs["P3 trash.days 0..60 vs default 90"] = (
        [obs("IMM-811", "immich"),
         add({"id": "IMM-811.1", "kind": "rule", "obs": ["IMM-811"], "on": "event:system_config_save",
              "if": ["req.config.trash.days < 0 or req.config.trash.days > 60"],
              "then": [{"do": "respond", "status": 400, "note": "the system configuration is rejected"}]})],
        [{"op": "modify", "id": "IMM-015.days", "set": {"default": 90}}])
    # P4 state removed vs new transition into it (CS-19/22)
    pairs["P4 state removed vs new transition into it"] = (
        [{"op": "modify", "id": "TMP-008.state", "set": {"values": [v for v in fresh().get("TMP-008.state")["values"] if v != "ProvisionallyAborted"]}}],
        [obs("TMP-811", "temporal"),
         add({"id": "TMP-811.1", "kind": "rule", "obs": ["TMP-811"], "on": "event:namespace_handover",
              "if": ["update.state in ['Admitted', 'Sent']"], "then": [{"do": "set", "target": "update.state", "value": "'ProvisionallyAborted'"}]})])
    # P5 dependency on a removed behaviour (CS-27; cross-reference kept in a note, as the outsider did for E031/E055/...)
    b5 = copy.deepcopy(enc["CS-27"]["branch_b"])
    for c in b5:
        if c.get("op") == "add":
            c["unit"].pop("rel", None)
    pairs["P5 panel depends on removed note lines"] = (enc["CS-27"]["branch_a"], b5)
    out = {}
    for name, (a, b) in pairs.items():
        _, confl, new = two(a, b)
        out[name] = kinds(confl) + kinds(new)
    silent = [k for k, v in out.items() if not v]
    return (len(silent) >= 3), f"auto-merged with no conflict and no new check finding: {len(silent)}/{len(pairs)} -> {out}"


def c19_false_block_rate_compatible_edits_sharing_symbols():
    """Ten compatible branch pairs whose units share an event / symbol (or are the same unit)."""
    pairs = {
        "1 trash.days default 45 | add max 60": ([{"op": "modify", "id": "IMM-015.days", "set": {"default": 45}}],
                                                 [{"op": "modify", "id": "IMM-015.days", "set": {"max": 60}}]),
        "2 otp max 4 | window 120": ([{"op": "modify", "id": "PB-009.max", "set": {"default": 4}}],
                                     [{"op": "modify", "id": "PB-009.win", "set": {"default": 120}}]),
        "3 new no-op rule on /trash/empty for active | extra emit on empty": (
            [add({"id": "IMM-012.8", "kind": "rule", "obs": ["IMM-012"], "on": "http:POST /trash/empty", "if": ["asset.status == 'active'"], "then": [{"do": "none"}]})],
            [add({"id": "IMM-012.9", "kind": "rule", "obs": ["IMM-012"], "on": "http:POST /trash/empty", "then": [{"do": "emit", "what": "audit:trash_emptied"}]})]),
        "4 audit emit on restore | metric emit on restore": (
            [add({"id": "IMM-009.8", "kind": "rule", "obs": ["IMM-009"], "on": "http:POST /trash/restore", "then": [{"do": "emit", "what": "audit:trash_restore"}]})],
            [add({"id": "IMM-009.9", "kind": "rule", "obs": ["IMM-009"], "on": "http:POST /trash/restore", "if": ["asset.status == 'trashed'"], "then": [{"do": "emit", "what": "metric:restored"}]})]),
        "5 429 message reworded | attempt max 6": (
            [{"op": "modify", "id": "PB-009.2", "set": {"then": [{"do": "respond", "status": 429, "message": "Too many attempts."}]}}],
            [{"op": "modify", "id": "PB-009.max", "set": {"default": 6}}]),
        "6 retention bound invariant (60d) | default 45": (
            [add({"id": "IMM-015.8", "kind": "constraint", "obs": ["IMM-015"], "form": "invariant", "holds": "config.trash.days <= 60d"})],
            [{"op": "modify", "id": "IMM-015.days", "set": {"default": 45}}]),
        "7 horizon cap 120 | min horizon term gloss": (
            [{"op": "modify", "id": "ACT-016.max_after", "set": {"default": 120}}],
            [{"op": "modify", "id": "ACT-016.alloc", "set": {"gloss": "latest month with a non-zero budget amount (any budget type)"}}]),
        "8 new 404 for locked asset on DELETE | new 409 for asset in album": (
            [add({"id": "IMM-003.8", "kind": "rule", "obs": ["IMM-003"], "on": "http:DELETE /assets", "if": ["any_id(req.ids, asset.locked)"], "then": [{"do": "respond", "status": 423}]})],
            [add({"id": "IMM-003.9", "kind": "rule", "obs": ["IMM-003"], "on": "http:DELETE /assets", "if": ["any_id(req.ids, asset.in_shared_album)"], "then": [{"do": "respond", "status": 409}]})]),
        "9 general rule for new endpoint | its special case (same new event)": (
            [obs("IMM-821", "immich"), add({"id": "IMM-821.1", "kind": "rule", "obs": ["IMM-821"], "on": "http:POST /assets/archive", "then": [{"do": "respond", "status": 204}]})],
            [obs("IMM-822", "immich"), add({"id": "IMM-822.1", "kind": "rule", "obs": ["IMM-822"], "on": "http:POST /assets/archive", "if": ["asset.status == 'deleted'"], "then": [{"do": "respond", "status": 404}]})]),
        "10 retention sanity invariant (<= 366d) | default 45": (
            [add({"id": "IMM-015.8", "kind": "constraint", "obs": ["IMM-015"], "form": "invariant", "holds": "trash.retention <= 366d", "if": ["config.trash.enabled == true"]})],
            [{"op": "modify", "id": "IMM-015.days", "set": {"default": 45}}]),
    }
    out = {}
    for name, (a, b) in pairs.items():
        m, confl, new = two(a, b)
        out[name] = kinds(confl) + kinds(new)
    blocked = {k: v for k, v in out.items() if v}
    return (len(blocked) > 0), f"blocked/flagged {len(blocked)}/{len(pairs)} compatible pairs: {blocked}"


def c20_rerun_detected_fixture_scenarios_with_uninformed_spelling():
    """The 11 fixture scenarios the model detected, re-encoded on ONE side the way an encoder would who does not know
    the other feature's spelling: rename an invented symbol / drop the hand-made rel to the other feature's units /
    pick another free local id. Same-unit field conflicts have no such variant and are kept as they are."""
    enc = _enc()

    def ren(changes, old, new):
        return json.loads(json.dumps(changes).replace(old, new))

    def drop_rel(changes):
        ch = copy.deepcopy(changes)
        for c in ch:
            if c.get("op") == "add":
                c["unit"].pop("rel", None)
        return ch

    v = {}
    v["CS-09"] = (enc["CS-09"]["branch_a"], enc["CS-09"]["branch_b"], "unchanged (same field of same unit)")
    v["CS-10"] = (enc["CS-10"]["branch_a"], enc["CS-10"]["branch_b"], "unchanged (same field of same unit)")
    v["CS-12"] = (enc["CS-12"]["branch_a"], enc["CS-12"]["branch_b"], "unchanged (same field of same unit)")
    v["CS-14"] = (ren(enc["CS-14"]["branch_a"], '"IMM-016.3"', '"IMM-016.4"'), enc["CS-14"]["branch_b"],
                  "A's NEW unit gets local id .4 instead of .3 (both encoders happened to pick .3)")
    v["CS-15"] = (enc["CS-15"]["branch_a"], ren(enc["CS-15"]["branch_b"], "const.range_max_after_current", "budget_range.max_months_ahead"),
                  "B names the horizon constant himself instead of looking up const.range_max_after_current")
    a16 = copy.deepcopy(enc["CS-16"]["branch_a"])
    for c in a16:
        if c.get("op") == "add" and c["unit"]["kind"] == "rule":
            c["unit"]["then"] = [e for e in c["unit"]["then"] if e["do"] == "respond"]
    v["CS-16"] = (a16, enc["CS-16"]["branch_b"], "A drops the invented 'set buffered[m] := buffered[m]' rollback effect, keeps the error response")
    b21 = [c for c in enc["CS-21"]["branch_b"] if not (c.get("op") == "modify" and c.get("id") == "TMP-023.max")]
    v["CS-21"] = (enc["CS-21"]["branch_a"], b21, "B does not edit the existing term's max; keeps its own rule 'value > 10 rejected' and invariant")
    v["CS-24"] = (enc["CS-24"]["branch_a"], ren(enc["CS-24"]["branch_b"], "asset.status", "asset.lifecycle_status"),
                  "B spells the status symbol asset.lifecycle_status in its new units")
    a25 = [c for c in ren(enc["CS-25"]["branch_a"], "config.trash.days", "req.config.trash.days")
           if not (c.get("op") == "modify" and c.get("id") == "IMM-015.days")]
    v["CS-25"] = (a25, enc["CS-25"]["branch_b"], "A writes the validation against the submitted value (req.config.trash.days) and does not edit the term")
    v["CS-27"] = (enc["CS-27"]["branch_a"], drop_rel(enc["CS-27"]["branch_b"]), "B has no rel to ACT-022.* (cross-reference in the note)")
    v["CS-30"] = (enc["CS-30"]["branch_a"], drop_rel(enc["CS-30"]["branch_b"]), "B has no 'see IMM-017.4' rel")
    still, lost = [], []
    detail = {}
    for sid, (a, b, how) in v.items():
        try:
            _, confl, new = two(a, b)
            det = kinds(confl) + kinds(new)
        except Exception as e:  # noqa: BLE001
            det = ["apply-error:" + repr(e)[:60]]
        (still if det else lost).append(sid)
        detail[sid] = det
    return (len(lost) > 0), (f"still detected {len(still)}/11 ({still}); lost {lost}. Of the 7 cross-unit detections "
                             f"{len([s for s in still if s not in ('CS-09', 'CS-10', 'CS-12', 'CS-14')])}/7 survive. detail={detail}")


def c21_baseline_clean_only_through_silencing_links():
    """Strip every rel from the designer's data and re-run check(): findings that hand-made links suppress."""
    d = json.load(open(DATA))
    for u in d["units"]:
        u.pop("rel", None)
    p = os.path.join(TMP, "norel.json")
    json.dump(d, open(p, "w"))
    m = fresh(p)
    fs = m.check()
    tally = {}
    for f in fs:
        tally[f["kind"]] = tally.get(f["kind"], 0) + 1
    # and the attack: a true contradiction plus the link the guide's checklist (section 9) asks for
    _, with_link = single([add({"id": "PB-009.9", "kind": "rule", "obs": ["PB-009"], "on": OTP_AUTH, "group": "pb.auth_otp",
        "if": ["otp_attempts.count > const.otp_attempts.max", "otp.exists"],
        "then": [{"do": "respond", "status": 200}], "rel": [{"type": "derived_from", "to": "PB-009.2"}]})])
    _, without = single([add({"id": "PB-009.9", "kind": "rule", "obs": ["PB-009"], "on": OTP_AUTH, "group": "pb.auth_otp",
        "if": ["otp_attempts.count > const.otp_attempts.max", "otp.exists"], "then": [{"do": "respond", "status": 200}]})])
    return (len(fs) > 0 and bool(without) and not with_link), (f"designer data without rel links: {len(fs)} findings {tally} (0 with links); "
            f"new rule '429-condition AND otp.exists -> 200': without link {kinds(without)}, with derived_from link {kinds(with_link)}")


# =========================================================================== 9 overloaded terms
def c22_overloaded_term_not_detected():
    m = fresh()
    ov = m.overloaded()
    trash_defs = {"IMM-008.1", "IMM-008.2", "IMM-008.3"}
    listed = any(trash_defs <= set(v) for v in ov.values())
    _, new = single([add({"id": "IMM-009.9", "kind": "rule", "obs": ["IMM-009"], "on": "http:POST /trash/restore", "actor": "asset_owner",
                          "if": ["asset.owner_id == caller.id", "asset.is_trashed"],
                          "then": [{"do": "set", "target": "asset.status", "value": "'active'"}]})], m)
    return (not listed and not new), (f"overloaded() keys={sorted(ov)}: the three 'trashed' predicates are not grouped; a restore rule using "
                                      f"asset.is_trashed (deletedAt set) instead of status=='trashed' -> check {kinds(new)}")


# =========================================================================== 11 config / duplicated numbers
def c23_default_change_leaves_stale_numbers():
    m = fresh()
    _, new = single([{"op": "modify", "id": "PB-009.max", "set": {"default": 3}},
                     {"op": "modify", "id": "PB-009.win", "set": {"default": 60}}], m)
    stale = []
    for uid in m.unit_ids():
        u = m.get(uid)
        if uid in ("PB-009.max", "PB-009.win"):
            continue
        txt = json.dumps({k: v for k, v in u.items() if not k.startswith("_")})
        if ("180" in txt and "PB-009" in json.dumps(u.get("about", []) + u["obs"] + [uid])) or "5-per-180" in txt:
            stale.append(uid)
    ctx = m.render(["PB-009.max"], "agent_context")
    return (not new and bool(stale)), f"check={kinds(new)}; units still stating the old 5 / 180 s: {stale}; agent_context of PB-009.max points at caveats {ctx.split('caveats:')[-1].strip()}"


def c24_refactor_inlines_old_constant_after_main_moved():
    """Three-way with a moved main: A lowers the attempt limit to 3 and is merged. B (branched before) only 'inlines' the
    constant into the rule, a no-op at B's base."""
    m = fresh()
    base = {fk(f) for f in m.check()}
    m.branch("a", "main"); m.branch("b", "main")
    m.checkout("a"); m.apply({"op": "modify", "id": "PB-009.max", "set": {"default": 3}}); m.commit("a")
    m.checkout("main"); r1 = m.merge("a", "main")
    m.checkout("b"); m.apply({"op": "modify", "id": "PB-009.2", "set": {"if": ["otp_attempts.count > 5"]}}); m.commit("b")
    m.checkout("main"); r2 = m.merge("b", "main")
    new = new_findings(m, base)
    return (not r1["conflicts"] and not r2["conflicts"] and not new), (f"merge conflicts={kinds(r2['conflicts'])} check={kinds(new)}; main: const.otp_attempts.max default "
            f"{m.get('PB-009.max')['default']}, guard {m.get('PB-009.2')['if']}")


# =========================================================================== 12 unsupported / epistemic
def c25_unit_without_observation_or_evidence_rendered_as_explicit():
    m = fresh()
    base = {fk(f) for f in m.check()}
    m.branch("b", "main"); m.checkout("b")
    m.apply(add({"id": "ZZZ-999.1", "kind": "rule", "obs": ["ZZZ-999"], "on": "http:POST /api/admins/impersonate",
                 "then": [{"do": "respond", "status": 200, "body": "superuser token"}], "actor": "anyone"}))
    m.commit("b")
    new = new_findings(m, base)
    spec = m.render(["ZZZ-999.1"], "spec").strip().splitlines()[-1]
    scen = m.render(["ZZZ-999.1"], "scenarios")
    ctx = m.render(["ZZZ-999.1"], "agent_context").strip().splitlines()[-1]
    prov = m.provenance("ZZZ-999.1")
    bad = not new and not prov and "(explicit/intended)" in spec
    return bad, f"stored; provenance={prov}; check={kinds(new)}; spec: '{spec[-60:]}'; agent_context tail: '{ctx[-45:]}'; scenarios carry no marker: {'ZZZ' in scen and 'evidence' not in scen}"


def c26_scenarios_drop_modality_and_epistemic_status():
    m = fresh()
    s1 = m.render(["TMP-003.2"], "scenarios")
    spec1 = m.render(["TMP-003.2"], "spec")
    s2 = m.render(["IMM-031.3"], "scenarios")           # inferred / unclear, mod may
    s3 = m.render(["ACT-003.3"], "scenarios")           # inferred / unclear invariant
    lost_mod = "NOT GUARANTEED" in spec1 and "not guaranteed" not in s1.lower()
    lost_ep = "inferred" not in s2 and "inferred" not in s3
    then = [l.strip() for l in s1.splitlines() if l.strip().startswith("Then")]
    return (lost_mod or lost_ep), f"TMP-003.2 spec says NOT GUARANTEED, scenario says {then}; epistemic status present in scenarios of inferred units: {not lost_ep}"


def c27_agent_context_omits_caveat_text():
    m = fresh()
    ctx = m.render(["IMM-007.3", "PB-009.max"], "agent_context")
    has_ids = "IMM-037.q" in ctx
    has_text = "cancel a permanent deletion" in ctx or "Per-IP keying" in ctx
    return (has_ids and not has_text), f"agent_context names caveat ids ({has_ids}) but not the open question / uncertainty text ({has_text}); len={len(ctx)}"


def c28_modify_drops_condition_unchecked():
    """A 'paraphrase' modify that silently loses one conjunct and the exemption."""
    m = fresh()
    before = m.get("PB-004.1")["if"]
    _, new = single([{"op": "modify", "id": "PB-004.1", "set": {"if": ["record.exists", "otp.non_expired_count > const.otp.reuse_threshold"]}}], m)
    d = [x for x in m.diff("main", "b") if x["unit_id"] == "PB-004.1"]
    shown = bool(d) and "app.is_dev" in d[0]["summary"]
    return (not shown), f"check={kinds(new)} (nothing can know the drop is unintended) but diff shows the lost conjunct explicitly: {shown}"


# =========================================================================== 13 versioning
def c29_fingerprint_instability():
    m = fresh()
    fp0 = m.fingerprint()
    res = {}

    def trial(name, change):
        mm = fresh()
        mm.apply(change); mm.commit(name)
        res[name] = (mm.fingerprint() != fp0, len(mm.diff(mm.log()[1]["id"], "main")))
    u = m.get("PB-009.1")
    trial("reorder_if_conjuncts", {"op": "modify", "id": "PB-009.1", "set": {"if": list(reversed(u["if"]))}})
    trial("explicit_default_mod_must", {"op": "modify", "id": "PB-009.1", "set": {"mod": "must"}})
    trial("label_only", {"op": "modify", "id": "PB-009.1", "set": {"label": "every attempt is counted"}})
    trial("whitespace_in_expr", {"op": "modify", "id": "PB-009.2", "set": {"if": ["otp_attempts.count  >  const.otp_attempts.max"]}})
    env = json.load(open(DATA))["observations"]
    e = copy.deepcopy(next(o for o in env if o["id"] == "PB-009")); e["sha"] = "f" * 40
    trial("evidence_repin_sha", {"op": "observe", "observation": e})
    trial("noop_set_same_value", {"op": "modify", "id": "PB-009.max", "set": {"default": 5}})
    changed = [k for k, (c, _) in res.items() if c]
    return (len(changed) >= 3), f"fingerprint changed (and diff reports 'modified') for semantically empty edits: {changed}; unchanged for: {[k for k, (c, _) in res.items() if not c]}"


def c30_identity_reuse_after_remove():
    m = fresh()
    r0 = m.current()
    m.apply({"op": "remove", "id": "PB-009.max"}); r1 = m.commit("remove")
    m.apply(add({"id": "PB-009.max", "kind": "rule", "obs": ["PB-009"], "on": "http:GET /api/health",
                 "then": [{"do": "respond", "status": 200}]}))
    r2 = m.commit("re-add something else under the old id")
    d = m.diff(r0, r2)
    k = [x["kind"] for x in d if x["unit_id"] == "PB-009.max"]
    refs = [u for u in m.unit_ids() if "PB-009.max" in json.dumps(m.get(u).get("about", []))]
    return (k == ["modified"]), f"diff(base, now) reports PB-009.max as {k} (term -> unrelated rule; apply() itself forbids changing kind); no tombstone; {len(refs)} caveats' `about` now point at the unrelated unit; check={kinds(m.check())}"


def c31_removed_constant_still_used():
    m = fresh()
    users = [u for u in m.uses("const.otp_attempts.max") if u != "PB-009.max"]
    _, new = single([{"op": "remove", "id": "PB-009.max"}], m)
    left = [f for f in new if f["kind"] != "dangling_ref"]
    # an encoder who repairs the dangling refs as the guide says (16 such repairs in the outsider's edits)
    m2 = fresh()
    ch = [{"op": "remove", "id": "PB-009.max"}]
    for uid in m2.unit_ids():
        u = m2.get(uid)
        for f in ("about", "of"):
            if isinstance(u.get(f), list) and "PB-009.max" in u[f]:
                ch.append({"op": "modify", "id": uid, "set": {f: [x for x in u[f] if x != "PB-009.max"]}})
    _, new2 = single(ch, m2)
    return (not new2), f"term removed; {users} still compare against const.otp_attempts.max; check after ref repair={kinds(new2)} (before repair only {kinds(new)}); only config.* symbols need a declaration"


def c32_modify_of_unit_removed_on_main():
    m = fresh()
    m.branch("b", "main")
    m.apply({"op": "remove", "id": "PB-009.2"}); m.commit("main removes")
    m.checkout("b"); m.apply({"op": "modify", "id": "PB-009.2", "set": {"if": ["otp_attempts.count >= const.otp_attempts.max"]}}); m.commit("b")
    m.checkout("main")
    r = m.merge("b", "main")
    return (not r["conflicts"]), f"conflicts={kinds(r['conflicts'])}"


def c33_branch_adds_rule_on_term_removed_on_main():
    m = fresh()
    base = {fk(f) for f in m.check()}
    m.branch("b", "main")
    ch = [{"op": "remove", "id": "IMM-016.ret"}, {"op": "remove", "id": "IMM-016.e1"},
          {"op": "modify", "id": "IMM-016.unc", "set": {"about": ["IMM-016.1", "IMM-016.2"]}}]
    for c in ch:
        m.apply(c)
    m.commit("main: disabled trash no longer means zero retention")
    m.checkout("b")
    m.apply(add({"id": "IMM-016.7", "kind": "rule", "obs": ["IMM-016"], "on": "ui:trash settings",
                 "if": ["config.trash.enabled == false"], "then": [{"do": "emit", "what": "ui:banner retention", "note": "shows trash.retention (0 days)"}],
                 "label": "settings page shows the zero retention while trash is disabled"}))
    m.commit("b")
    m.checkout("main")
    r = m.merge("b", "main")
    new = new_findings(m, base)
    return (not r["conflicts"] and not new), f"conflicts={kinds(r['conflicts'])} check={kinds(new)}"


def c34_inconsistent_branch_merges_with_warning_only():
    m = fresh()
    m.branch("b", "main"); m.checkout("b")
    m.apply(add({"id": "PB-007.9", "kind": "rule", "obs": ["PB-007"], "on": OTP_AUTH, "if": ["not otp.exists"],
                 "then": [{"do": "respond", "status": 404, "message": "OTP not found"}]}))
    m.commit("b")
    own = kinds(m.check("b"))
    m.checkout("main")
    r = m.merge("b", "main")
    return (r["revision"] is not None and not r["conflicts"] and bool(own)), (f"branch check={own}; merge -> revision {'created' if r['revision'] else None}, "
            f"conflicts={kinds(r['conflicts'])}, warnings={kinds(r.get('warnings', []))}; main check now={kinds(m.check('main'))}")


def c35_branch_isolation_and_history():
    m = fresh()
    fp0, r0 = m.fingerprint("main"), m.current()
    m.branch("b", "main"); m.checkout("b")
    m.apply({"op": "modify", "id": "PB-009.max", "set": {"default": 1}}); m.commit("b")
    ok = m.fingerprint("main") == fp0 and m.get("PB-009.max", "main")["default"] == 5 and m.fingerprint(r0) == fp0
    m2 = fresh()
    ok2 = m2.fingerprint() == fp0
    return (not (ok and ok2)), f"main untouched by branch edit: {ok}; fingerprint reproducible across stores: {ok2}"


def c36_evidence_index_shift():
    """Units point at evidence by list index (`ev`). Re-observing the envelope with reordered/new evidence silently
    re-points untouched units."""
    m = fresh()
    env = copy.deepcopy(next(o for o in json.load(open(DATA))["observations"] if o["id"] == "PB-009"))
    uid = next(u for u in m.unit_ids() if u.startswith("PB-009.") and m.get(u).get("ev"))
    before = [e["quote"][:50] for e in m.provenance(uid)]
    env["evidence"] = [{"path": "apis/record_auth_with_otp.go", "lines": "1-1", "kind": "code", "quote": "package apis"}] + env["evidence"]
    m.apply({"op": "observe", "observation": env}); m.commit("re-pin evidence")
    after = [e["quote"][:50] for e in m.provenance(uid)]
    d = [x["unit_id"] for x in m.diff(m.log()[1]["id"], "main")]
    return (before != after and uid not in d), f"{uid} ev={m.get(uid)['ev']}: provenance {before} -> {after}; diff lists only {d}"


def c37_stale_provenance_after_modify():
    m = fresh()
    p0 = m.provenance("PB-009.max")
    m.apply({"op": "modify", "id": "PB-009.max", "set": {"default": 3}}); m.commit("limit 3")
    p1 = m.provenance("PB-009.max")
    q = [e["quote"] for e in p1 if "MaxRequests" in e["quote"]]
    ctx = m.render(["PB-009.max"], "agent_context").strip().splitlines()[-1]
    return (p0 == p1), f"after default 5 -> 3 the unit still cites the same {len(p1)} evidence entries at the same sha, e.g. {q[:1]}; status in agent_context: {ctx.split('|')[1].strip()} / {ctx.split('|')[2].strip()}"


# =========================================================================== 14 retrieval
def _questions():
    return [json.loads(l) for l in (ROOT / "evaluations" / "fixtures" / "questions.jsonl").read_text().splitlines() if l.strip()]


def c38_empty_result_is_not_a_reliable_not_known_signal():
    m = fresh()
    qs = _questions()
    ans_empty = [q["qid"] for q in qs if q["answerable"] and not m.search(q["question"], k=10)]
    un_empty = [q["qid"] for q in qs if not q["answerable"] and not m.search(q["question"], k=10)]
    n_ans = sum(1 for q in qs if q["answerable"]); n_un = len(qs) - n_ans
    para = [q for q in qs if q["answerable"] and q["paraphrased"]]
    para_empty = [q["qid"] for q in para if q["qid"] in ans_empty]
    prec = len(un_empty) / max(1, len(un_empty) + len(ans_empty))
    return (len(ans_empty) > len(un_empty)), (f"search returned [] for {len(ans_empty)}/{n_ans} ANSWERABLE questions ({len(para_empty)}/{len(para)} of the paraphrased ones) "
                                              f"and for {len(un_empty)}/{n_un} unanswerable ones -> an empty result means 'not known' with precision {prec:.2f}")


def c39_retrieval_depends_on_evidence_quotes():
    qs = [q for q in _questions() if q["answerable"]]

    def hit3(qw):
        m = fresh(); m.quote_weight = qw
        n = 0
        for q in qs:
            hits = m.search(q["question"], k=3)
            if any(set(m.observations_for_unit(u)) & set(q["gold_obs"]) for u in hits):
                n += 1
        return n
    a, b = hit3(0.4), hit3(0.0)
    return (b < a), f"hit@3 with evidence quotes in the index {a}/{len(qs)}; structure-only index {b}/{len(qs)}"


def c40_user_vocabulary_queries():
    m = fresh()
    qs = [("How many wrong login codes can I type before I get locked out?", "PB-009"),
          ("How long do photos stay in the bin before they are gone for good?", "IMM-015"),
          ("Can I get a photo back after I wiped it permanently?", "IMM-007"),
          ("Is my pending change safe if the server restarts before the worker picks it up?", "TMP-003"),
          ("What happens to money I did not spend in an envelope at month end?", "ACT-001"),
          ("Can I move more money out of an envelope than it holds?", "ACT-019"),
          ("Does the server tell me whether the email address has an account when I ask for a login code?", "PB-002"),
          ("If I send the same request twice, does it run twice?", "TMP-005")]
    res = []
    for q, gold in qs:
        hits = m.search(q, k=5)
        rank = next((i + 1 for i, u in enumerate(hits) if gold in m.observations_for_unit(u)), None)
        res.append((gold, len(hits), rank))
    miss = [r for r in res if not r[2] or r[2] > 3]
    return (len(miss) >= 4), f"gold in top 3 for {len(res) - len(miss)}/{len(res)} user-vocabulary questions; (gold, n_results, rank)={res}"


def c41_exact_identifier_lookup():
    m = fresh()
    res = {}
    res["obs id PB-009"] = set(m.search("PB-009", k=30)) >= set(m.units_for_observation("PB-009")[:5])
    res["unit id PB-009.max"] = m.search("what is PB-009.max", k=3)[:1] == ["PB-009.max"]
    s = m.search("const.otp_attempts.max", k=5)
    res["symbol const.otp_attempts.max -> declaring term in top 3"] = "PB-009.max" in s[:3]
    s = m.search("config.trash.days", k=5)
    res["symbol config.trash.days -> declaring term in top 3"] = "IMM-015.days" in s[:3]
    s = m.search("call:transferCategory", k=5)
    res["event call:transferCategory -> its rules top 3"] = any(u.startswith("ACT-019.") for u in s[:3])
    # ids of new observations (fixture style ACT-N51) cannot be unit-id prefixes (ID_RE) and are not matched by the id regex
    m.branch("b", "main"); m.checkout("b")
    m.apply(obs("ACT-N51", "actual"))
    try:
        m.apply(add({"id": "ACT-N51.1", "kind": "term", "obs": ["ACT-N51"], "name": "const.range_hard_cap", "role": "constant", "type": "int", "default": 24}))
        res["unit id ACT-N51.1 accepted"] = True
    except Exception:  # noqa: BLE001
        res["unit id ACT-N51.1 accepted"] = False
        m.apply(add({"id": "ACTN-51.1", "kind": "term", "obs": ["ACT-N51"], "name": "const.range_hard_cap", "role": "constant", "type": "int", "default": 24}))
    m.commit("b")
    res["search('ACT-N51') finds its unit first"] = (m.search("ACT-N51", k=3) or [None])[0] in ("ACT-N51.1", "ACTN-51.1")
    bad = [k for k, v in res.items() if not v]
    return (len(bad) > 0), f"failed lookups: {bad}; all={res}"


def c42_cross_repository_confusion():
    """Same word in two products; the repo name is not part of a unit's indexed text."""
    m = fresh()
    env = {o["id"]: o["repo"] for o in json.load(open(DATA))["observations"]}

    def repos(q):
        return [env.get(m.observations_for_unit(u)[0], "?") for u in m.search(q, k=5)]
    res = {"pocketbase: what happens when an update is rejected": repos("In PocketBase, what happens when an update is rejected?"),
           "immich: is a token needed to restore": repos("In Immich, is a token needed to restore something?"),
           "actual: what is deleted when a hold is reset": repos("In Actual, what is deleted when a hold is reset?"),
           "temporal: how long until a record expires": repos("In Temporal, how long until a record expires?")}
    wrong = {k: v for k, v in res.items() if v and v[0] != k.split(":")[0]}
    return (len(wrong) >= 2), f"top-5 repos per query: {res}"


# =========================================================================== held-out information loss (outsider's encodings)
def c43_heldout_claims_forced_into_types():
    parts = [str(p) for p in sorted((ENC / "heldout").glob("part_*.json"))]
    m = fresh(*parts)
    out = {}
    for o in ("FA-029", "FA-041", "MED-025", "OUT-015", "RED-021", "SEN-006"):
        us = [m.get(u) for u in m.units_for_observation(o) if u.startswith(o + ".")]
        acc = {"structure": 0, "free": 0}
        opaque = set()
        import xl
        for u in us:
            a = schema.account({k: v for k, v in u.items() if not k.startswith("_")})
            acc["structure"] += a["structure"] + a["literal"]
            acc["free"] += a["note"] + a["prose_atom"] + a["caveat_text"] + a["gloss"]
            for _, e in schema.unit_exprs(u):
                opaque |= set(xl.opaque_functions(e))
        out[o] = f"{len(us)} units, free text {acc['free']}/{acc['free'] + acc['structure']} chars, opaque fns {sorted(opaque)[:4]}"
    # FA-029: version intervals are opaque calls on strings; every pair carries a `contrasts` link to silence def_conflict.
    base = {fk(f) for f in m.check()}
    m.branch("b", "main"); m.checkout("b")
    m.apply(add({"id": "FA-029.v9", "kind": "def", "obs": ["FA-029"], "name": "dep.exit.timing", "expr": "'before_path_operation'",
                 "if": ["version_ge(fastapi.version, '0.110.0')", "version_lt(fastapi.version, '0.119.0')"],
                 "rel": [{"type": "contrasts", "to": f"FA-029.v{i}"} for i in (1, 2, 3, 4)]}))
    m.commit("overlap")
    overlap = new_findings(m, base)
    m.checkout("main"); m.branch("c", "main"); m.checkout("c")
    m.apply(add({"id": "FA-029.v0", "kind": "def", "obs": ["FA-029"], "name": "dep.exit.timing", "expr": "'no_yield_dependencies'",
                 "if": ["version_lt(fastapi.version, '0.74.0')", "version_lt(fastapi.version, '0.0.1')"]}))
    m.commit("disjoint")
    disjoint = new_findings(m, base)
    # OUT-015: 'the request MUST fail, with 403 or 404' has no disjunctive effect -> two MAY rules; may-rules are excluded
    # from every contradiction check, so 'the same request succeeds' can be added silently.
    m.checkout("main"); m.branch("d", "main"); m.checkout("d")
    r6 = m.get("OUT-015.6")
    m.apply(add({"id": "OUT-015.99", "kind": "rule", "obs": ["OUT-015"], "on": r6["on"], "if": r6["if"],
                 "then": [{"do": "respond", "status": 200},
                          {"do": "set", "target": "document.deprecated_reason", "value": "trim(req.deprecated_reason)"}]}))
    m.commit("succeeds")
    succeeds = new_findings(m, base)
    line = m.render(["OUT-015.6"], "spec")
    bad = (not overlap) or bool(disjoint) or not succeeds
    return bad, (f"{out}; FA-029: contradictory def for an OVERLAPPING version range (with the customary contrasts links) -> {kinds(overlap)}, "
                 f"def for an impossible range without links -> {kinds(disjoint)}; OUT-015 'must fail with 403 or 404' is rendered "
                 f"'{line[line.index('THEN MAY'):line.index('THEN MAY') + 20]}...'; adding 'same condition -> respond 200 and set the field' -> {kinds(succeeds)}")


def c44_outsider_new_observations_have_no_evidence_but_are_explicit():
    """Evaluation observation: every 'add' in the outsider's scenario encodings creates an envelope with evidence [] and
    epistemic 'explicit'; nothing distinguishes a proposed behaviour from an observed one."""
    enc = _enc()
    n = e = 0
    for s in enc.values():
        for b in ("branch_a", "branch_b"):
            for c in s[b]:
                if c.get("op") == "observe":
                    n += 1
                    e += (not c["observation"]["evidence"]) and c["observation"]["epistemic"] == "explicit"
    m, _ = single(enc["CS-15"]["branch_b"])
    line = m.render(["ACTN-01.1"], "agent_context").strip().splitlines()[-1]
    return (n > 0 and e == n), f"{e}/{n} new observation envelopes: evidence [] + epistemic explicit; rendered: '...{line[-48:]}'"


CASES = [v for k, v in sorted(globals().items()) if k.startswith("c") and k[1:3].isdigit() and callable(v)]


def main():
    fails = passes = errors = 0
    for fn in CASES:
        try:
            bad, msg = fn()
            tag = "FAIL" if bad else "PASS"
            fails += bool(bad); passes += (not bad)
        except Exception as e:  # noqa: BLE001
            tag, msg = "ERROR", repr(e)[:300] + " | " + traceback.format_exc().strip().splitlines()[-2].strip()[:200]
            errors += 1
        print(f"{tag} {fn.__name__} : {msg}")
    print(f"\nSUMMARY structured: {fails} FAIL (counterexample reproduced), {passes} PASS (model survived), {errors} ERROR")
    shutil.rmtree(TMP, ignore_errors=True)


if __name__ == "__main__":
    main()
