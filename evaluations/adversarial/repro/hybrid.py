#!/usr/bin/env python3
"""Adversarial repro cases for the `hybrid` candidate (models/hybrid).

Run from the workspace root:  .venv/bin/python evaluations/adversarial/repro/hybrid.py
One line per case:  FAIL <case> : ...  = the counterexample reproduced (the model failed)
                    PASS <case> : ...  = the model survived the attack
                    ERROR <case> : ... = the case itself crashed
Nothing under models/ or evaluations/encoded/ is modified: every case works on a copy of a store
loaded from the designer's data file in a private temp dir.
"""
import copy, importlib.util, json, os, shutil, sys, tempfile, traceback, warnings
from pathlib import Path

warnings.filterwarnings("ignore")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
os.environ.setdefault("TQDM_DISABLE", "1")
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "models" / "hybrid"))
_spec = importlib.util.spec_from_file_location("hybrid_adapter_adv", ROOT / "models" / "hybrid" / "adapter.py")
A = importlib.util.module_from_spec(_spec)
sys.modules["hybrid_adapter_adv"] = A
_spec.loader.exec_module(A)
Model = A.Model

DATA = ROOT / "models" / "hybrid" / "data" / "discovery.json"
HELD_A = ROOT / "evaluations" / "encoded" / "hybrid" / "heldout" / "part_A.json"
HELD_B = ROOT / "evaluations" / "encoded" / "hybrid" / "heldout" / "part_B.json"
TMP = Path(tempfile.mkdtemp(prefix="adv-hybrid-"))
BASE = json.load(open(DATA))
BST = {s["id"]: s for s in BASE["statements"]}
_tpl, _n = {}, [0]
RESULTS = []


def fresh(*data):
    """Fresh Model in its own dir, loaded with the designer's data (template copy keeps the embedding cache warm)."""
    data = tuple(str(d) for d in (data or (DATA,)))
    if data not in _tpl:
        d = TMP / f"tpl{len(_tpl)}"
        m = Model(str(d))
        for f in data:
            m.load(f)
        m.check()
        m.db.commit(); m.db.close()
        _tpl[data] = d
    _n[0] += 1
    wd = TMP / f"w{_n[0]}"
    shutil.copytree(_tpl[data], wd)
    return Model(str(wd))


def jl(p):
    return [json.loads(l) for l in open(p) if l.strip()]


def fkey(f):
    return (f.get("kind"), tuple(sorted(f.get("units") or [])), str(f.get("reason"))[:160])


def new_findings(m, base, ref=None):
    return [f for f in m.check(ref) if fkey(f) not in base and f.get("severity") not in ("info", "note")]


def basekeys(m):
    return {fkey(f) for f in m.check()}


def mod(m, uid, old, new, **extra):
    t = m.get(uid)["text"]
    assert old in t, f"{uid}: {old!r} not in text"
    data = {"text": t.replace(old, new), **extra}
    m.apply({"op": "modify", "id": uid, "data": data})


def fact(subj, attr, op, value, unit="", qualifier=""):
    return {"subject": subj, "attr": attr, "qualifier": qualifier, "op": op, "value": str(value), "unit": unit}


def OBS(repo):
    # what the outsider encoder wrote for every neutral "add" (NOTES.md item 3)
    return {"repo": repo, "sha": "", "epistemic": "explicit", "intent": "intended", "evidence": []}


def two_branches(m, fa, fb):
    """Apply fa on branch a, fb on branch b (both from main), merge a then b like the harness."""
    base = basekeys(m)
    for name, fn in (("a", fa), ("b", fb)):
        m.checkout("main"); m.branch(name, "main"); m.checkout(name)
        fn(m)
        m.commit(name)
    m.checkout("main")
    r1 = m.merge("a", "main")
    r2 = m.merge("b", "main") if not r1["conflicts"] else {"conflicts": [], "warnings": []}
    confl = r1["conflicts"] + r2["conflicts"]
    warn = (r1.get("warnings") or []) + (r2.get("warnings") or [])
    new = new_findings(m, base, "main") if not confl else []
    return confl, warn, new


def case(fn):
    name = fn.__name__
    try:
        failed, msg = fn()
        line = f"{'FAIL' if failed else 'PASS'} {name} : {msg}"
    except Exception as e:
        line = f"ERROR {name} : {e!r} {traceback.format_exc()[-300:]}"
    print(line, flush=True)
    RESULTS.append(line)
    return fn


def kinds(fs):
    return sorted({f["kind"] for f in fs})


# =====================================================================================================
# Battery: a new behaviour that contradicts / violates an accepted statement, encoded by a careful
# encoder who follows the guide (entities reused, a fact on the entity the statement defines, a link only
# when the new claim itself names another rule). Added on a branch, committed, check() run - exactly what
# the harness does for seeded contradictions. FAIL = check() raises nothing new.
# =====================================================================================================
def _silent_add(changes, data=(DATA,), also_merge=True):
    m = fresh(*data)
    base = basekeys(m)
    m.branch("x", "main"); m.checkout("x")
    for ch in changes:
        m.apply(ch)
    m.commit("x")
    new = new_findings(m, base, "x")
    merged = None
    if also_merge:
        m.checkout("main")
        merged = m.merge("x", "main")
    silent = not new and (merged is None or not merged["conflicts"])
    return silent, f"check new={kinds(new) or 'none'}; merge into main conflicts={kinds(merged['conflicts']) if merged else '-'} revision={'yes' if merged and merged['revision'] else 'no'}"


@case
def a01_negative_requirement_reveal_via_header():
    # PB-002.1: "request-otp must not reveal whether an email belongs to an existing auth record"
    ch = {"op": "add", "observation": OBS("pocketbase"), "data": {
        "obs": "PB-N90", "kind": "rule", "modality": "is",
        "text": "request-otp responses carry an X-OTP-Remaining header with the number of OTPs the matched record may still request; the header is absent when no auth record matches the submitted email.",
        "trigger": "POST request-otp",
        "about": [{"entity": "pocketbase:request_otp", "role": "defines"}, {"entity": "pocketbase:otp_cap", "role": "reads"}],
        "facts": [fact("pocketbase:request_otp", "remaining_header", "=", "only-for-existing-record")],
        "links": [{"type": "depends-on", "target": "PB-004.1", "note": "remaining = cap minus non-expired OTPs"}]}}
    s, msg = _silent_add([ch])
    return s, "violates must-not PB-002.1 (enumeration); " + msg


@case
def a04_authz_bypass_partner_delete():
    # IMM-004.2: partners ... get no delete or restore right through that relationship (must-not)
    ch = {"op": "add", "observation": OBS("immich"), "data": {
        "obs": "IMM-N90", "kind": "permission", "modality": "may",
        "text": "A partner with timeline sharing enabled can trash the sharing user's assets from the shared timeline: Permission.AssetDelete is granted through partner access.",
        "about": [{"entity": "immich:perm_asset_delete", "role": "defines"}, {"entity": "immich:partner", "role": "actor"},
                  {"entity": "immich:delete_assets", "role": "reads"}],
        "facts": [fact("immich:perm_asset_delete", "granted_to_partner", "=", "yes")]}}
    s, msg = _silent_add([ch])
    return s, "contradicts IMM-004.1 (only owner) and IMM-004.2 (must-not); " + msg


@case
def a02_ordering_violation_recorded_as_exception():
    # TMP-027.1: Updates are delivered in admission order. Encoder links it as an exception (most favourable).
    ch = {"op": "add", "observation": OBS("temporal"), "data": {
        "obs": "TMP-N90", "kind": "rule", "modality": "is",
        "text": "When a Workflow Task carries several Updates, Updates whose request header sets priority=high are delivered to the worker first, regardless of admission time.",
        "about": [{"entity": "temporal:delivery_order", "role": "defines"}, {"entity": "temporal:worker", "role": "mentions"}],
        "facts": [fact("temporal:delivery_order", "priority_header_overrides", "=", "yes")],
        "links": [{"type": "exception-of", "target": "TMP-027.1", "note": "priority overrides admission order"}]}}
    s, msg = _silent_add([ch])
    return s, "TMP-027.1 'in the order they were admitted' is now false as written, nothing asks to revisit it; " + msg


@case
def a02_single_use_vs_retry_redemption():
    # PB-010.1 single-use OTP (fact otp.use = single). New: redeemable repeatedly inside a grace window.
    ch = {"op": "add", "observation": OBS("pocketbase"), "data": {
        "obs": "PB-N91", "kind": "rule", "modality": "may",
        "text": "To tolerate client retries, a correct OTP stays redeemable for 30 seconds after its first successful use; every redemption in that grace period returns a new auth token.",
        "about": [{"entity": "pocketbase:auth_with_otp", "role": "defines"}, {"entity": "pocketbase:otp", "role": "reads"}],
        "facts": [fact("pocketbase:auth_with_otp", "retry_grace", "=", "30", "seconds")]}}
    s, msg = _silent_add([ch])
    return s, "contradicts PB-010.1 (single-use, deleted as soon as the password matches); " + msg


@case
def a03_temporal_window_contradiction():
    # IMM-017.3: real deletion between trash.days and ~trash.days+1 day (nightly sweep, IMM-017.1)
    ch = {"op": "add", "observation": OBS("immich"), "data": {
        "obs": "IMM-N91", "kind": "limit", "modality": "at-most",
        "text": "A trashed asset is permanently deleted at most one hour after its retention period has elapsed, because the retention sweep runs every hour.",
        "about": [{"entity": "immich:job_delete_check", "role": "defines"}, {"entity": "immich:trash_days", "role": "reads"}],
        "facts": [fact("immich:job_delete_check", "interval", "=", "1", "hours"),
                  fact("immich:job_delete_check", "max_delay_after_retention", "<=", "1", "hours")]}}
    s, msg = _silent_add([ch])
    return s, "contradicts IMM-017.1 (nightly only) and IMM-017.3 (up to +1 day; never if databaseCleanup off); " + msg


@case
def a03_version_validity_interval_fa029():
    # held-out FA-029 as encoded by the outsider: facts exit_code.timing[0.106.0-0.117.x] = before-response-sent
    ch = {"op": "add", "observation": OBS("fastapi"), "data": {
        "obs": "FA-N90", "kind": "rule", "modality": "is",
        "text": "In FastAPI 0.110.0 the exit code of a yield dependency runs after the response has been sent.",
        "about": [{"entity": "fastapi:exit_code", "role": "defines"}, {"entity": "fastapi:fastapi_version", "role": "reads"}],
        "facts": [fact("fastapi:exit_code", "timing", "=", "after-response-sent", qualifier="0.110.0")]}}
    s, msg = _silent_add([ch], data=(DATA, HELD_B))
    return s, "0.110.0 lies inside the stored interval 0.106.0-0.117.x (= before-response-sent); the interval is an opaque qualifier string, same attr reused; " + msg


@case
def a05_transition_out_of_terminal_state():
    # IMM-007.3: no API transition from 'deleted' back to 'active' (fact st_deleted.restorable = no)
    ch = {"op": "add", "observation": OBS("immich"), "data": {
        "obs": "IMM-N92", "kind": "transition", "modality": "is",
        "text": "POST /trash/restore/assets also restores assets with status 'deleted' whose AssetDelete job has not run yet (status -> active, deletedAt -> null).",
        "trigger": "POST /trash/restore/assets",
        "about": [{"entity": "immich:trash_restore_assets", "role": "defines"}, {"entity": "immich:st_deleted", "role": "reads"},
                  {"entity": "immich:st_active", "role": "writes"}],
        "facts": [fact("immich:trash_restore_assets", "matches_status", "=", "trashed,deleted")]}}
    s, msg = _silent_add([ch])
    return s, "adds deleted->active although IMM-007.3 says none exists (fact put on the endpoint the statement defines, not on st_deleted); " + msg


@case
def a05_remove_state_other_rules_use():
    # The lifecycle definition loses 'trashed' while ~25 statements still use that state.
    m = fresh(); base = basekeys(m)
    m.branch("x"); m.checkout("x")
    m.apply({"op": "modify", "id": "IMM-007.1", "data": {
        "text": "Assets have a two-valued lifecycle status: active, deleted.",
        "about": [{"entity": "immich:st_active", "role": "defines"}, {"entity": "immich:st_deleted", "role": "defines"}]}})
    m.commit("x")
    new = new_findings(m, base, "x")
    m.checkout("main"); r = m.merge("x", "main")
    users = [u for u in m.unit_ids() if any(a["entity"] == "immich:st_trashed" for a in m.get(u)["about"])]
    return (not new and not r["conflicts"]), f"state 'trashed' removed from IMM-007.1; {len(users)} statements still about st_trashed; check new={kinds(new) or 'none'}, merge conflicts={kinds(r['conflicts']) or 'none'}"


@case
def a06_compensation_contradiction_medusa():
    # held-out medusa (outsider encoding part_A): MED-028.1 - on a payment authorization error the workflow fails and the
    # route answers 200 {type:'cart'} (no order survives); MED-016.2 - authorization is the last step after order creation.
    ch = {"op": "add", "observation": OBS("medusa"), "data": {
        "obs": "MED-N90", "kind": "rule", "modality": "is",
        "text": "When payment authorization fails during cart completion, the order created earlier in the workflow is not compensated: it is kept with status 'requires_action', its inventory reservations stay in place, and the route returns it as { type: 'order' }.",
        "conditions": ["payment authorization fails"],
        "about": [{"entity": "medusa:order", "role": "defines"}, {"entity": "medusa:authorize_payment", "role": "reads"},
                  {"entity": "medusa:inventory_reservation", "role": "reads"}],
        "facts": [fact("medusa:order", "status", "=", "requires_action", qualifier="authorization-failed"),
                  fact("medusa:order", "compensated_on_payment_failure", "=", "no")]}}
    s, msg = _silent_add([ch], data=(DATA, HELD_A))
    return s, "contradicts MED-028.1 (payment error -> 200 {type:'cart'}, facts complete_cart.response_type[payment-error] = cart); create-then-undo is prose only; " + msg


@case
def a06_partial_failure_keep_otp():
    ch = {"op": "add", "observation": OBS("pocketbase"), "data": {
        "obs": "PB-N92", "kind": "rule", "modality": "is",
        "text": "When the OTP email cannot be delivered the OTP record is kept, so that the user can ask for the same code to be sent again.",
        "conditions": ["OTP email cannot be delivered"],
        "about": [{"entity": "pocketbase:otp_email", "role": "defines"}, {"entity": "pocketbase:otp", "role": "reads"}],
        "facts": [fact("pocketbase:otp_email", "otp_kept_on_send_failure", "=", "yes")]}}
    s, msg = _silent_add([ch])
    return s, "contradicts PB-005.1 (failed send deletes the just-created OTP); " + msg


@case
def a10_contradiction_split_over_two_new_statements():
    # Neither statement alone contradicts PB-009.1 (5 attempts / 180 s, per record+IP); together they give 3 per 60 s.
    c1 = {"op": "add", "observation": OBS("pocketbase"), "data": {
        "obs": "PB-N93", "kind": "definition", "modality": "is",
        "text": "The OTP verification attempt budget is taken from the collection setting otp.maxAttempts and the window from otp.attemptWindow.",
        "about": [{"entity": "pocketbase:otp_attempt_limit", "role": "governed-by"}, {"entity": "pocketbase:auth_with_otp", "role": "reads"}]}}
    c2 = {"op": "add", "data": {
        "obs": "PB-N93", "kind": "definition", "modality": "is",
        "text": "Both settings are fixed for every collection: otp.maxAttempts is 3 and otp.attemptWindow is 60 seconds.",
        "about": [{"entity": "pocketbase:otp_attempt_limit", "role": "defines"}],
        "facts": [fact("pocketbase:otp_attempt_limit", "max_attempts_setting", "=", "3"),
                  fact("pocketbase:otp_attempt_limit", "attempt_window_setting", "=", "60", "seconds")],
        "links": [{"type": "refines", "target": "PB-N93.1", "note": ""}]}}
    s, msg = _silent_add([c1, c2])
    return s, "jointly contradict PB-009.1 (5 per 180 s hard-coded); " + msg


@case
def a10_equivalent_values_flagged_as_contradiction():
    """Units/operators: a CONSISTENT new statement that reuses the key (as the guide demands) but writes
    180 seconds as 3 minutes, or '> 9' as '>= 10', is reported as an error-level fact-mismatch."""
    out = []
    for label, text, f in (
        ("3 minutes vs 180 seconds", "The admin UI shows the default OTP validity of a new auth collection as 3 minutes.",
         fact("pocketbase:otp_duration", "default", "=", "3", "minutes")),
        (">= 10 vs > 9", "The issuance cap applies once the running count of non-expired OTPs is >= 10.",
         fact("pocketbase:otp_cap", "code_condition", ">=", "10")),
    ):
        m = fresh(); base = basekeys(m)
        m.branch("x"); m.checkout("x")
        m.apply({"op": "add", "observation": OBS("pocketbase"), "data": {
            "obs": "PB-N94", "kind": "definition", "modality": "is", "text": text,
            "about": [{"entity": f["subject"], "role": "defines"}], "facts": [f]}})
        m.commit("x")
        new = new_findings(m, base, "x")
        out.append((label, kinds(new)))
    fp = sum(1 for _, k in out if "fact-mismatch" in k)
    return fp > 0, f"{fp}/2 equivalent restatements reported as error fact-mismatch: {out}"


@case
def a10_true_contradiction_in_other_unit_of_measure_other_key():
    # 5 minutes != 180 s, but the encoder names the attribute after the claim's own wording ("validity").
    m = fresh(); base = basekeys(m)
    m.branch("x"); m.checkout("x")
    m.apply({"op": "add", "observation": OBS("pocketbase"), "data": {
        "obs": "PB-N95", "kind": "definition", "modality": "is",
        "text": "Unless configured otherwise, a one-time password of a new auth collection stays valid for 5 minutes.",
        "about": [{"entity": "pocketbase:otp_duration", "role": "defines"}],
        "facts": [fact("pocketbase:otp_duration", "default_validity", "=", "5", "minutes")]}})
    m.commit("x")
    new = new_findings(m, base, "x")
    return not new, f"contradicts PB-006.2 (default 180 s; key otp_duration.default) with key otp_duration.default_validity: check new={kinds(new) or 'none'}"


# =====================================================================================================
# Area 7: financial invariant broken by two individually valid edits to unlinked units
# =====================================================================================================
def _pair(fa, fb, ua, ub):
    assert not any(l["target"] == ub for l in BST[ua]["links"]) and not any(l["target"] == ua for l in BST[ub]["links"]), "pair is linked in base"
    m = fresh()
    confl, warn, new = two_branches(m, fa, fb)
    return confl, warn, new, m


def _u1_a(m):
    mod(m, "ACT-020.1", "moves min(|amount to cover|, source's available) :", "raises the target's budget by the full |amount to cover| :")


def _u1_b(m):
    mod(m, "ACT-020.3", "otherwise the source's budget is lowered by the same amount.",
        "otherwise the source's budget is lowered by min(|amount to cover|, source's available), so the source never goes negative.")


def _u2_a(m):
    m.apply({"op": "modify", "id": "IMM-020.1", "data": {
        "text": "Whether a user 'delete' goes to trash or is permanent is decided by the server from trash.enabled: when the trash is disabled, DELETE /assets is always executed as force: true.",
        "modality": "is", "facts": [fact("immich:delete_assets", "server_reads_trash_enabled", "=", "yes")]}})


def _u2_b(m):
    mod(m, "IMM-001.1", "force absent or false is a soft delete",
        "force absent or false is always a soft delete, also when trash.enabled is false (the assets then stay trashed until the trash is emptied manually)")


def _u3_a(m):
    m.apply({"op": "modify", "id": "PB-029.3", "data": {
        "text": "The tokenKey is automatically regenerated only when the record's email changes; a password change no longer rotates it."}})


def _u3_b(m):
    t = m.get("PB-013.1")["text"]
    m.apply({"op": "modify", "id": "PB-013.1", "data": {
        "text": t + " Every token issued before the upgrade is therefore guaranteed to be invalid afterwards."}})


def _u4_a(m):
    m.apply({"op": "modify", "id": "TMP-025.2", "data": {
        "text": "Rejected Updates count toward the total: after a history reload the count is rebuilt from the per-Update events found in history, rejected ones included."}})


def _u4_b(m):
    t = m.get("TMP-001.1")["text"]
    m.apply({"op": "modify", "id": "TMP-001.1", "data": {
        "text": t + " Nothing about a rejected Update can be recovered from history after a reload."}})


def _u5_a(m):
    m.apply({"op": "modify", "id": "ACT-006.1", "data": {
        "text": "The hold that actually reduces To Budget (`buffered-selected`) is the automatic hold if that is non-zero, otherwise the manually held amount."}})


def _u5_b(m):
    t = m.get("ACT-010.2")["text"]
    m.apply({"op": "modify", "id": "ACT-010.2", "data": {"text": t + " A reset is therefore the only way to make the automatic hold effective again."}})


UNLINKED = [
    ("conservation: cover moves full amount vs source lowered by min()", _u1_a, _u1_b, "ACT-020.1", "ACT-020.3"),
    ("same condition, two outcomes: trash disabled + force false", _u2_a, _u2_b, "IMM-020.1", "IMM-001.1"),
    ("tokenKey no longer rotates on password change vs cascade relying on it", _u3_a, _u3_b, "PB-029.3", "PB-013.1"),
    ("rejected Updates counted from history vs rejected leave no trace", _u4_a, _u4_b, "TMP-025.2", "TMP-001.1"),
    ("hold precedence reversed vs reset semantics derived from it", _u5_a, _u5_b, "ACT-006.1", "ACT-010.2"),
]
UNLINKED_STATS = {}


@case
def a07_conservation_two_valid_edits_break_invariant():
    confl, warn, new, m = _pair(_u1_a, _u1_b, "ACT-020.1", "ACT-020.3")
    return (not confl and not new), (f"A: target raised by full amount; B: source lowered by min(amount, available) -> money is created; "
                                     f"merge conflicts={kinds(confl) or 'none'} warnings={kinds(warn) or 'none'} check new={kinds(new) or 'none'}")


@case
def a08c_unlinked_conflicting_pairs_auto_merge():
    rows = []
    for label, fa, fb, ua, ub in UNLINKED:
        confl, warn, new, _ = _pair(fa, fb, ua, ub)
        rows.append((ua, ub, bool(confl), bool(new), kinds(warn)))
    missed = sum(1 for r in rows if not r[2] and not r[3])
    warned = sum(1 for r in rows if not r[2] and not r[3] and r[4])
    UNLINKED_STATS.update(n=len(rows), auto_merged=missed, with_nonblocking_warning=warned)
    return missed > 0, (f"{missed}/{len(rows)} genuinely conflicting unlinked pairs auto-merged with check() silent "
                        f"({warned} of them carried only a non-blocking shared-entity warning): "
                        + "; ".join(f"{a}x{b}:{'blocked' if c else 'merged'}{'+warn' + str(w) if w else ''}" for a, b, c, _, w in rows))


# =====================================================================================================
# Area 8a: the 22 conflicting fixture scenarios with and without links / fact-key reuse
# =====================================================================================================
def _flat(br):
    return [c for ch in br for c in ch.get("changes", [ch])]


def _touched(br):
    out = set()
    for c in _flat(br):
        if c.get("kind", "statement") == "observation" and c["op"] == "remove":
            out |= {s for s in BST if BST[s]["obs"] == c["id"]}
        elif c.get("kind", "statement") == "statement":
            out.add(c.get("id") or c["data"].get("id") or c["data"]["obs"] + ".*")
    return out


def _run_scenario(e, data=DATA):
    m = fresh(data)
    return two_branches(m, lambda mm: [mm.apply(c) for c in e.get("branch_a") or []],
                        lambda mm: [mm.apply(c) for c in e.get("branch_b") or []])


def _ablate(e, drop_links=False, rename_facts=False):
    """drop_links: remove, from the encoder's native changes, every link that is not already in the designer's
    data and points at a unit the other branch touches. rename_facts: facts on ADDED statements get a fresh key."""
    e = copy.deepcopy(e)
    for b, o in (("branch_a", "branch_b"), ("branch_b", "branch_a")):
        other = _touched(e[o])
        for c in _flat(e[b]):
            d = c.get("data") or {}
            if c.get("kind", "statement") != "statement":
                continue
            if drop_links and "links" in d:
                uid = c.get("id")
                basel = {(l["type"], l["target"]) for l in BST[uid]["links"]} if uid in BST else set()
                d["links"] = [l for l in d["links"] if (l["type"], l["target"]) in basel or l["target"] not in other]
            if rename_facts and c["op"] == "add":
                for f in d.get("facts") or []:
                    f["attr"] += "_new"
    return e


def _strip_base_links(e):
    ta, tb = _touched(e["branch_a"]), _touched(e["branch_b"])
    data = copy.deepcopy(BASE); n = 0
    for s in data["statements"]:
        keep = []
        for l in s["links"]:
            if (s["id"] in ta and l["target"] in tb) or (s["id"] in tb and l["target"] in ta):
                n += 1
            else:
                keep.append(l)
        s["links"] = keep
    p = TMP / f"data_nolink_{_n[0]}.json"
    json.dump(data, open(p, "w"))
    e2 = _ablate(e, True, True)
    for c in _flat(e2["branch_a"]) + _flat(e2["branch_b"]):
        d = c.get("data") or {}
        if "links" in d and c.get("kind", "statement") == "statement":
            uid = c.get("id")
            d["links"] = [l for l in d["links"] if not ((uid in ta and l["target"] in tb) or (uid in tb and l["target"] in ta))]
    return e2, p, n


SC_STATS = {}


@case
def a08a_fixture_conflicts_without_links():
    sc = jl(ROOT / "evaluations" / "fixtures" / "change_scenarios.jsonl")
    enc = json.load(open(ROOT / "evaluations" / "encoded" / "hybrid" / "change_scenarios.json"))
    arms = ["default", "no_encoder_links", "no_fact_key_reuse_on_adds", "no_encoder_links_no_fact_reuse", "no_links_at_all"]
    det = {a: {} for a in arms}
    base_link_pairs = {}
    for s in sc:
        sid, e = s["sid"], enc[s["sid"]]
        runs = {"default": _run_scenario(e), "no_encoder_links": _run_scenario(_ablate(e, True, False)),
                "no_fact_key_reuse_on_adds": _run_scenario(_ablate(e, False, True)),
                "no_encoder_links_no_fact_reuse": _run_scenario(_ablate(e, True, True))}
        e2, p, n = _strip_base_links(e)
        base_link_pairs[sid] = n
        runs["no_links_at_all"] = _run_scenario(e2, p)
        for a in arms:
            confl, warn, new = runs[a]
            det[a][sid] = (bool(confl) or bool(new), kinds(confl), kinds(warn))
    kind = {s["sid"]: s["expected"]["kind"] for s in sc}
    conflicting = [s for s in kind if kind[s] != "none"]
    cross = [s for s in conflicting if kind[s] != "same-unit"]
    none = [s for s in kind if kind[s] == "none"]
    lines = []
    for a in arms:
        lines.append(f"{a}: conflicting {sum(det[a][s][0] for s in conflicting)}/{len(conflicting)} "
                     f"(same-unit {sum(det[a][s][0] for s in conflicting if kind[s] == 'same-unit')}/6, "
                     f"cross-unit {sum(det[a][s][0] for s in cross)}/{len(cross)}), "
                     f"false blocks on compatible {sum(det[a][s][0] for s in none)}/{len(none)}")
    via_base = [s for s in cross if base_link_pairs[s] > 0]
    via_fact = [s for s in cross if "fact-mismatch" in det["default"][s][1]]
    via_enc_link = [s for s in cross if det["default"][s][0] and not det["no_encoder_links_no_fact_reuse"][s][0]]
    warn_only = [s for s in cross if not det["no_links_at_all"][s][0] and det["no_links_at_all"][s][2]]
    SC_STATS.update(lines=lines, cross=len(cross),
                    cross_default=sum(det["default"][s][0] for s in cross),
                    cross_pairs_with_preexisting_designer_link=len(via_base),
                    cross_detected_via_fact_key=via_fact, cross_lost_when_encoder_links_and_fact_reuse_removed=len(via_enc_link),
                    cross_no_links_warning_only=len(warn_only),
                    false_block_CS08_due_to_preexisting_link=base_link_pairs.get("CS-08"))
    for l in lines:
        print("    [8a] " + l)
    print(f"    [8a] cross-unit conflict scenarios whose two changed units are joined by a PRE-EXISTING designer link: {len(via_base)}/{len(cross)} {via_base}")
    print(f"    [8a] cross-unit detections that disappear when the links/fact keys written by the change encoder are removed: {len(via_enc_link)}/{sum(det['default'][s][0] for s in cross)}")
    print(f"    [8a] with no links at all, cross-unit scenarios that still get a NON-blocking shared-entity warning: {len(warn_only)}/{len(cross)}")
    print(f"    [8a] the only scenario pair joined by pre-existing designer links is CS-08 (links stripped: {base_link_pairs.get('CS-08')}), an expected-compatible pair -> the false block")
    lost = sum(det["default"][s][0] for s in cross) - sum(det["no_encoder_links_no_fact_reuse"][s][0] for s in cross)
    return lost > 0, (f"cross-unit conflicts detected {sum(det['default'][s][0] for s in cross)}/{len(cross)} by default, "
                      f"{sum(det['no_encoder_links'][s][0] for s in cross)}/{len(cross)} without encoder-written links, "
                      f"{sum(det['no_encoder_links_no_fact_reuse'][s][0] for s in cross)}/{len(cross)} without encoder links and fact-key reuse; "
                      f"pre-existing designer links account for 0 true detections and 1 false block")


# =====================================================================================================
# Area 8b: linked units, both edited COMPATIBLY -> false-block rate
# =====================================================================================================
COMPAT = [
    ("PB-004.1", lambda m: mod(m, "PB-004.1", "logs a warning", "logs a warning that includes the record id"),
     "PB-004.2", lambda m: mod(m, "PB-004.2", "dev mode", "dev mode (the --dev flag)")),
    ("TMP-025.1", lambda m: mod(m, "TMP-025.1", "default 2000", "default 3000", facts=[
        fact("temporal:max_total", "default", "=", "3000"), fact("temporal:max_total", "comparison", "=", ">="),
        fact("temporal:max_total", "error", "=", "FailedPrecondition")]),
     "TMP-026.1", lambda m: mod(m, "TMP-026.1", "threshold default 0.9", "threshold default 0.8",
                                facts=[fact("temporal:can_threshold", "default", "=", "0.8")])),
    ("PB-009.1", lambda m: mod(m, "PB-009.1", "please try again later with a new OTP.'", "please try again later with a new OTP.' and a Retry-After header"),
     "PB-007.1", lambda m: mod(m, "PB-007.1", "and wrong password.", "and wrong password; the response body carries no data field.")),
    ("PB-008.2", lambda m: mod(m, "PB-008.2", "even those with OTP disabled.", "even those with OTP disabled; the job logs how many rows it removed."),
     "PB-027.1", lambda m: mod(m, "PB-027.1", "when that record's password hash changes", "when that record's password hash changes (also when changed by a superuser)")),
    ("ACT-016.1", lambda m: mod(m, "ACT-016.1", "(or the current month if there are no transactions)", "(or the current month if there are no transactions; scheduled transactions are ignored)"),
     "ACT-015.1", lambda m: mod(m, "ACT-015.1", "('every visible month')", "('every visible month'), in one batched write")),
    ("IMM-015.1", lambda m: mod(m, "IMM-015.1", "a recurring AssetDeleteCheck job", "a recurring AssetDeleteCheck job (on the backgroundTask queue)"),
     "IMM-016.1", lambda m: mod(m, "IMM-016.1", "regardless of the configured trash.days value.", "regardless of the configured trash.days value; the configured value itself is not modified.")),
    ("PB-032.2", lambda m: mod(m, "PB-032.2", "together with up-to-date record data.", "together with up-to-date record data and a Cache-Control: no-store header."),
     "PB-034.2", lambda m: mod(m, "PB-034.2", "negative -> 400", "negative -> 400 'The duration must be no less than 0.'")),
    ("ACT-008.1", lambda m: mod(m, "ACT-008.1", "the action returns false.", "the action returns false and shows no notification."),
     "ACT-012.2", lambda m: mod(m, "ACT-012.2", "The menu item is offered", "The menu item (labelled 'Hold for next month') is offered")),
    ("IMM-008.2", lambda m: mod(m, "IMM-008.2", "(so isTrashed: true)", "(so isTrashed: true, in the REST response and in the sync stream)"),
     "IMM-015.1", lambda m: mod(m, "IMM-015.1", "a recurring AssetDeleteCheck job", "a recurring AssetDeleteCheck job (on the backgroundTask queue)")),
    ("IMM-021.1", lambda m: mod(m, "IMM-021.1", "returns JobStatus.Failed if the asset no longer exists", "returns JobStatus.Failed (and logs a warning) if the asset no longer exists"),
     "IMM-002.1", lambda m: mod(m, "IMM-002.1", "(deletedAt = now)", "(deletedAt = now, updatedAt = now)")),
    ("ACT-022.1", lambda m: mod(m, "ACT-022.1", "formatted in the user's language", "formatted in the user's language (falling back to en-US)"),
     "ACT-020.1", lambda m: mod(m, "ACT-020.1", "otherwise the target's full negative balance.", "otherwise the target's full negative balance (integer minor currency units).")),
    ("PB-003.1", lambda m: mod(m, "PB-003.1", "responds 200 {otpId}", "responds 200 {otpId} (Content-Type application/json)"),
     "PB-004.1", lambda m: mod(m, "PB-004.1", "logs a warning", "logs a warning that includes the record id")),
]
COMPAT_STATS = {}


@case
def a08b_compatible_edits_to_linked_units_false_block_rate():
    rows = []
    for ua, fa, ub, fb in COMPAT:
        linked = any(l["target"] == ub for l in BST[ua]["links"]) or any(l["target"] == ua for l in BST[ub]["links"])
        assert linked, f"{ua}/{ub} not linked in designer data"
        m = fresh()
        confl, warn, new = two_branches(m, fa, fb)
        rows.append((ua, ub, kinds(confl)))
    blocked = sum(1 for r in rows if r[2])
    COMPAT_STATS.update(n=len(rows), blocked=blocked)
    return blocked > 0, f"false-block rate {blocked}/{len(rows)} on independent, compatible edits to two linked units (all 'linked-statements'); pairs: " + ", ".join(f"{a}x{b}" for a, b, _ in rows)


@case
def a08_block_has_no_resolution_path_and_same_branch_is_unchecked():
    """A blocked merge cannot be acknowledged; the workaround (apply the other change on the same branch)
    passes with no finding, and the same route lets a real linked conflict through."""
    ua, fa, ub, fb = COMPAT[1]
    m = fresh(); base = basekeys(m)
    confl, _, _ = two_branches(m, fa, fb)
    import inspect
    has_override = any(p in inspect.signature(m.merge).parameters for p in ("force", "resolve", "resolution", "ack", "acknowledge"))
    m.checkout("main")
    fb(m)                      # redo branch b's edit by hand on main
    m.commit("manual re-apply")
    after = new_findings(m, base, "main")
    # the same route for a genuinely conflicting linked pair: TMP-026.1 depends-on TMP-025.1
    m2 = fresh(); base2 = basekeys(m2)
    m2.branch("x"); m2.checkout("x")
    mod(m2, "TMP-025.1", "default 2000; 0 disables", "default 2000; 0 is rejected at config validation", facts=[
        fact("temporal:max_total", "default", "=", "2000"), fact("temporal:max_total", "comparison", "=", ">="),
        fact("temporal:max_total", "error", "=", "FailedPrecondition")])
    m2.commit("x")              # TMP-026.2 on main still says "disabled if ... the total limit is 0"
    n2 = new_findings(m2, base2, "x")
    m2.checkout("main"); r2 = m2.merge("x", "main")
    return (bool(confl) and not has_override and not after and not n2 and not r2["conflicts"]), (
        f"merge blocked={bool(confl)}; merge() has an override/resolution parameter={has_override}; redoing the edit on main: check new={kinds(after) or 'none'}; "
        f"single-branch edit of TMP-025.1 ('0 is rejected') while linked TMP-026.2 still says 'disabled if the total limit is 0': check new={kinds(n2) or 'none'}, merge conflicts={kinds(r2['conflicts']) or 'none'}")


@case
def a08_link_removed_on_one_branch_hides_conflict():
    """PB-037.1 depends-on PB-009.1 and quotes '5-per-180 s'. Branch a changes the limit; branch b edits PB-037.1 and, following
    'update every annotation', drops the link. The link is looked up in the MERGED record, so nothing fires."""
    def fa(m):
        m.apply({"op": "modify", "id": "PB-009.1", "data": {
            "text": m.get("PB-009.1")["text"].replace("at most 5 auth-with-otp attempts per 180-second", "at most 3 auth-with-otp attempts per 60-second"),
            "conditions": ["more than 3 attempts in the 60-second window for (auth record, client IP)"],
            "facts": [fact("pocketbase:otp_attempt_limit", "max_attempts", "=", "3"), fact("pocketbase:otp_attempt_limit", "window", "=", "60", "seconds"),
                      fact("pocketbase:auth_with_otp", "status", "=", "429", qualifier="too-many-attempts")]}})

    def fb_keep(m):
        mod(m, "PB-037.1", "the 5-per-180 s OTP attempt limit", "the 5-per-180 s OTP attempt limit (now also listed in the README)")

    def fb_drop(m):
        fb_keep(m)
        m.apply({"op": "modify", "id": "PB-037.1", "data": {"links": [l for l in m.get("PB-037.1")["links"] if l["target"] != "PB-009.1"]}})

    c1, _, _ = two_branches(fresh(), fa, fb_keep)
    m = fresh()
    c2, w2, n2 = two_branches(m, fa, fb_drop)
    txt = m.get("PB-037.1", "main")["text"] if not c2 else ""
    return (bool(c1) and not c2 and not n2), (f"with link kept: {kinds(c1)}; link dropped by branch b: conflicts={kinds(c2) or 'none'} warnings={kinds(w2) or 'none'} check new={kinds(n2) or 'none'}; "
                                              f"merged main says 3 per 60 s in PB-009.1 and still '5-per-180 s' in PB-037.1: {'5-per-180 s' in txt}")


# =====================================================================================================
# Seeded contradictions: the 8 detected ones, re-encoded without the lucky key
# =====================================================================================================
SYN = {"SC-01": {"max_months_after_current": "max_future_months"}, "SC-02": {"clamped": "refuses_overdraw"},
       "SC-07": {"min": "min_digits", "max": "max_digits", "default": "default_digits"},
       "SC-13": {"comparison": "refusal_operator", "default": "default_limit"},
       "SC-14": {"history_trace": "recorded_in_history"}, "SC-15": {"durable": "survives_restart"},
       "SC-19": {"partial_success": "best_effort"}, "SC-21": {"server_reads_trash_enabled": "server_forces_when_trash_disabled"}}
SEED_STATS = {}


def _seed_run(changes):
    m = fresh(); base = basekeys(m)
    m.branch("x"); m.checkout("x")
    for c in changes:
        m.apply(c)
    m.commit("x")
    return new_findings(m, base, "x")


@case
def a10_seeded_contradictions_depend_on_reused_fact_key():
    fx = {r["cid"]: r for r in jl(ROOT / "evaluations" / "fixtures" / "seeded_contradictions.jsonl")}
    enc = json.load(open(ROOT / "evaluations" / "encoded" / "hybrid" / "seeded_contradictions.json"))
    contra = [c for c in fx if fx[c]["contradicts"]]
    res = {"as_encoded": 0, "synonym_key": 0, "text_only": 0, "embeddings_off_as_encoded": 0}
    detail = []
    for cid in contra:
        e = enc[cid]
        d0 = bool(_seed_run(e)); res["as_encoded"] += d0
        e1 = copy.deepcopy(e)
        for c in e1:
            for f in (c.get("data") or {}).get("facts") or []:
                f["attr"] = SYN.get(cid, {}).get(f["attr"], f["attr"])
        d1 = bool(_seed_run(e1)); res["synonym_key"] += d1
        e2 = copy.deepcopy(e)
        for c in e2:
            if "facts" in (c.get("data") or {}):
                c["data"]["facts"] = []
        d2 = bool(_seed_run(e2)); res["text_only"] += d2
        detail.append(f"{cid}:{int(d0)}{int(d1)}{int(d2)}")
    # unit / operator rewrites that keep the key (so: still "detected", but as a string mismatch only)
    e = copy.deepcopy(enc["SC-01"]); e[0]["data"]["facts"][0].update(value="2", unit="years")
    still = bool(_seed_run(e))
    SEED_STATS.update(res, n=len(contra), detail=detail)
    return res["synonym_key"] < res["as_encoded"], (
        f"contradictions detected: as encoded {res['as_encoded']}/{len(contra)}; same claims with a plausible synonym attribute name "
        f"{res['synonym_key']}/{len(contra)}; text-only (no facts) {res['text_only']}/{len(contra)} "
        f"[per case as-encoded/synonym/text-only: {' '.join(detail)}]; SC-01 as '2 years' with the reused key still flagged={still} (string inequality, not arithmetic)")


# =====================================================================================================
# Area 11: configuration default changed, other statements quote the number
# =====================================================================================================
@case
def a11_stale_quoted_number_after_default_change():
    m = fresh(); base = basekeys(m)
    m.branch("x"); m.checkout("x")
    # exactly worked example 3 of the ENCODING_GUIDE
    m.apply({"op": "modify", "id": "PB-009.1", "data": {
        "text": "Brute-force guard on OTP verification: at most 3 auth-with-otp attempts per 60-second fixed window are allowed per (auth record, client IP); further attempts get 429 'Too many attempts, please try again later with a new OTP.' even if the submitted code is correct.",
        "conditions": ["more than 3 attempts in the 60-second window for (auth record, client IP)"],
        "facts": [fact("pocketbase:otp_attempt_limit", "max_attempts", "=", "3"), fact("pocketbase:otp_attempt_limit", "window", "=", "60", "seconds"),
                  fact("pocketbase:auth_with_otp", "status", "=", "429", qualifier="too-many-attempts")]}})
    m.commit("x")
    new = new_findings(m, base, "x")
    m.checkout("main"); r = m.merge("x", "main")
    stale_stmt = "5-per-180 s" in m.get("PB-037.1")["text"]
    o = m.get("obs:PB-009")
    stale_obs = "180 s window" in o["conflicts"]
    spec = m.render(["PB-009.1"], "spec")
    return (not new and not r["conflicts"] and stale_stmt and stale_obs), (
        f"check new={kinds(new) or 'none'}, merged={bool(r['revision'])}; PB-037.1 still says '5-per-180 s'={stale_stmt}; the spec of PB-009.1 prints the new '3 ... 60-second' text "
        f"together with the old source-conflict text 'until the 180 s window resets'={('until the 180 s window resets' in spec)}")


# =====================================================================================================
# Area 12: unsupported behaviour, epistemic status in projections, paraphrase on modify
# =====================================================================================================
@case
def a12_unsupported_unit_rendered_as_accepted_rule():
    m = fresh(); base = basekeys(m)
    r = m.apply({"op": "add", "data": {"obs": "PB-N96", "repo": "pocketbase", "kind": "rule", "modality": "must",
                                       "text": "Superusers must confirm every impersonation with a second factor.",
                                       "about": [{"entity": "pocketbase:impersonate", "role": "defines"}]}})
    m.apply({"op": "add", "data": {"obs": "PB-N97", "repo": "pocketbase", "epistemic": "certified-by-QA",
                                   "text": "Impersonation tokens are logged in an audit table.",
                                   "about": [{"entity": "pocketbase:impersonate", "role": "defines"}]}})
    m.commit("unsupported")
    new = new_findings(m, base)
    u = r[0]
    sc, ag, sp = m.render([u], "scenarios"), m.render([u], "agent_context"), m.render([u], "spec")
    prov = m.provenance(u)
    marks = {"scenarios": any(w in sc.lower() for w in ("evidence", "unsupported", "no source")),
             "agent_context": any(w in ag.lower() for w in ("evidence", "unsupported", "no source")),
             "spec": "evidence: 0 entries" in sp}
    return (not new and not prov and "@explicit @intended @must" in sc and not marks["scenarios"] and not marks["agent_context"]), (
        f"no observation given at all: stored, provenance={prov}, check new={kinds(new) or 'none'}; scenarios tags it '@explicit @intended @must' "
        f"and emits Scenario/Then; missing-evidence marker per view={marks}; arbitrary epistemic 'certified-by-QA' accepted={m.get('PB-N97.1')['epistemic']!r}")


@case
def a12_observation_status_change_does_not_reach_projections():
    """Guide step 5: 'changed epistemic status -> modify the observation record'. Statements keep their own copy."""
    m = fresh()
    m.apply({"op": "modify", "kind": "observation", "id": "PB-009", "data": {"epistemic": "unknown", "intent": "bug"}})
    m.commit("PB-009 is now doubted")
    views = {v: m.render(["PB-009.1"], v) for v in ("spec", "scenarios", "agent_context")}
    still = {v: ("explicit" in t and "unknown" not in t.split("PB-009.1")[1][:60]) for v, t in views.items()}
    scen_is_rule = "Scenario:" in views["scenarios"] and "Open question" not in views["scenarios"]
    return all(still.values()) and scen_is_rule, (f"obs:PB-009 epistemic={m.get('obs:PB-009')['epistemic']!r} intent={m.get('obs:PB-009')['intent']!r}; "
                                                  f"statement PB-009.1 still rendered explicit/intended in {sorted(v for v, s in still.items() if s)}; scenarios still a normal Scenario={scen_is_rule}")


@case
def a12_scenarios_view_drops_source_conflict():
    m = fresh()
    o = m.get("obs:PB-004")
    needle = o["conflicts"][:40]
    v = {x: needle in m.render(["PB-004.1"], x) for x in ("spec", "scenarios", "agent_context")}
    # how many observations are affected
    obs_with_conflict = [x["id"] for x in BASE["observations"] if x.get("conflicts")]
    missing = 0
    for oid in obs_with_conflict:
        us = m.units_for_observation(oid)
        if us and m.get("obs:" + oid)["conflicts"][:40] not in m.render(us, "scenarios"):
            missing += 1
    return (v["spec"] and not v["scenarios"]), f"PB-004 source conflict text present per view={v}; observations whose recorded source conflict is absent from their scenarios view: {missing}/{len(obs_with_conflict)}"


@case
def a12_epistemic_inferred_carried_into_all_views():
    m = fresh()
    u = "ACT-005.1"   # inferred
    v = {x: "inferred" in m.render([u], x) for x in ("spec", "scenarios", "agent_context")}
    return not all(v.values()), f"'inferred' present per view={v}"


@case
def a12_paraphrase_drops_condition_on_modify():
    m = fresh(); base = basekeys(m)
    m.branch("x"); m.checkout("x")
    m.apply({"op": "modify", "id": "PB-012.1", "data": {"text": "After a correct OTP the record is marked verified."}})
    m.commit("x")
    new = new_findings(m, base, "x")
    m.checkout("main"); r = m.merge("x", "main")
    g = m.get("PB-012.1")
    return (not new and bool(r["revision"])), (f"modify replaced the verbatim sentence by a paraphrase without 'if unverified and sentTo equals email' and without 'regardless of MFA': "
                                               f"check new={kinds(new) or 'none'}, merged={bool(r['revision'])}; stored conditions still {g['conditions']} (annotation now disagrees with text, undetected)")


@case
def a12_text_only_modify_leaves_contradicting_facts():
    m = fresh(); base = basekeys(m)
    mod(m, "PB-009.1", "at most 5 auth-with-otp attempts per 180-second", "at most 3 auth-with-otp attempts per 60-second")
    m.commit("text only")
    new = new_findings(m, base)
    ag = m.render(["PB-009.1"], "agent_context")
    both = "at most 3 auth-with-otp attempts per 60-second" in ag and "max_attempts = 5" in ag and "window = 180 seconds" in ag
    return (not new and both), f"check new={kinds(new) or 'none'}; agent_context prints text '3 ... per 60-second' next to facts 'max_attempts = 5 ; window = 180 seconds'={both}"


# =====================================================================================================
# Area 13: versioning
# =====================================================================================================
@case
def a13_id_reused_after_remove_inbound_link_retargets():
    m = fresh(); base = basekeys(m)
    inbound = [u for u in m.unit_ids() if any(l["target"] == "PB-009.3" for l in m.get(u)["links"])]
    # make an inbound link explicit so the retargeting is visible
    m.apply({"op": "remove", "id": "PB-009.3"}); r1 = m.commit("remove PB-009.3")
    d1 = kinds(new_findings(m, base))
    got = m.apply({"op": "add", "data": {"obs": "PB-009", "text": "Superuser-authenticated requests are exempt from the attempt limit.",
                                         "about": [{"entity": "pocketbase:otp_attempt_limit", "role": "defines"}]}})
    m.commit("add another statement")
    d2 = kinds(new_findings(m, base))
    first = m.log()[-1]["id"]
    df = [d for d in m.diff(first, "main") if d["unit_id"] == "PB-009.3"]
    return (got == ["PB-009.3"]), (f"auto-numbering handed out {got} again (guide: ids are never reused); statements linking to the old PB-009.3: {inbound or 'none'}; "
                                   f"check after remove={d1 or 'none'}, after re-add={d2 or 'none'}; diff base..main reports it as {[d['kind'] for d in df]} (a different behaviour under the same identity)")


@case
def a13_reused_id_silently_repairs_dangling_link():
    m = fresh(); base = basekeys(m)
    # ACT-033.2 has no link to ACT-008.3 in base? use a pair that is linked: PB-037.1 depends-on PB-009.1; PB-009.3 depends-on PB-007.1
    tgt = "ACT-022.2"; src = [u for u in m.unit_ids() if any(l["target"] == tgt for l in m.get(u)["links"])]
    if not src:
        tgt = "PB-013.2"; src = [u for u in m.unit_ids() if any(l["target"] == tgt for l in m.get(u)["links"])]
    if not src:  # pick any statement that is the highest seq of its observation and has an inbound link
        for u in m.unit_ids():
            obs = m.observations_for_unit(u)[0]
            if u == m.units_for_observation(obs)[-1]:
                s2 = [x for x in m.unit_ids() if any(l["target"] == u for l in m.get(x)["links"]) and m.observations_for_unit(x)[0] != obs]
                if s2:
                    tgt, src = u, s2; break
    obs = m.observations_for_unit(tgt)[0]
    old = m.get(tgt)["text"][:60]
    m.apply({"op": "remove", "id": tgt}); m.commit("remove")
    dang = [f for f in new_findings(m, base) if f["kind"] == "dangling-link"]
    got = m.apply({"op": "add", "data": {"obs": obs, "text": "An unrelated new sentence about something else entirely.",
                                         "about": m.get(src[0])["about"][:1]}})
    m.commit("add")
    dang2 = [f for f in new_findings(m, base) if f["kind"] == "dangling-link"]
    rel = [r for r in m.related(src[0]) if r["unit_id"] == tgt]
    return (bool(dang) and not dang2 and got == [tgt]), (f"{src[0]} links to {tgt} ('{old}...'); after remove: dangling-link reported={bool(dang)}; after an unrelated add to {obs} "
                                                         f"the new statement gets id {got}, dangling-link reported={bool(dang2)}, related({src[0]}) now presents the unrelated sentence as {[r['relation'] for r in rel]}")


@case
def a13_same_behaviour_added_on_two_branches_under_two_ids():
    def fa(m):
        m.apply({"op": "add", "observation": OBS("pocketbase"), "data": {"obs": "PB-N71", "text": "Superuser-authenticated requests are exempt from the OTP attempt limit.",
                                                                           "about": [{"entity": "pocketbase:otp_attempt_limit", "role": "defines"}]}})

    def fb_same(m):
        m.apply({"op": "add", "observation": OBS("pocketbase"), "data": {"obs": "PB-N72", "text": "The OTP attempt limit does not apply to requests authenticated as a superuser.",
                                                                           "about": [{"entity": "pocketbase:otp_attempt_limit", "role": "defines"}]}})

    def fb_opposite(m):
        m.apply({"op": "add", "observation": OBS("pocketbase"), "data": {"obs": "PB-N72", "text": "The OTP attempt limit applies to every caller, including requests authenticated as a superuser.",
                                                                           "about": [{"entity": "pocketbase:otp_attempt_limit", "role": "defines"}]}})
    c1, w1, n1 = two_branches(fresh(), fa, fb_same)
    c2, w2, n2 = two_branches(fresh(), fa, fb_opposite)
    return (not c1 and not n1) or (not c2 and not n2), (f"duplicate (paraphrase) under PB-N71/PB-N72: conflicts={kinds(c1) or 'none'} warnings={kinds(w1) or 'none'} check new={kinds(n1) or 'none'}; "
                                                        f"OPPOSITE claims under PB-N71/PB-N72: conflicts={kinds(c2) or 'none'} warnings={kinds(w2) or 'none'} check new={kinds(n2) or 'none'}")


@case
def a13_two_branches_add_to_same_observation_collide_on_auto_id():
    def fa(m):
        m.apply({"op": "add", "data": {"obs": "PB-028", "text": "The alert email subject contains the application name.",
                                       "about": [{"entity": "pocketbase:auth_alert", "role": "defines"}]}})

    def fb(m):
        m.apply({"op": "add", "data": {"obs": "PB-028", "text": "Origins older than 90 days are purged by the hourly cron.",
                                       "about": [{"entity": "pocketbase:auth_alert", "role": "defines"}]}})
    c, w, n = two_branches(fresh(), fa, fb)
    return bool(c), f"two unrelated, compatible additions to PB-028 both get the next seq number -> conflicts={[(x['kind'], x['units']) for x in c] or 'none'}"


@case
def a13_fingerprint_changes_on_list_reorder_and_blocks_merge():
    m = fresh()
    fp0 = m.fingerprint()
    s = m.get("PB-009.1")
    m.branch("a"); m.checkout("a")
    m.apply({"op": "modify", "id": "PB-009.1", "data": {"facts": list(reversed(s["facts"]))}})
    m.commit("reorder facts")
    fpa = m.fingerprint()
    dfa = m.diff("main", "a")
    m.checkout("main"); m.branch("b"); m.checkout("b")
    m.apply({"op": "modify", "id": "PB-009.1", "data": {"facts": s["facts"][1:] + s["facts"][:1]}})
    m.commit("reorder facts differently")
    m.checkout("main")
    r1 = m.merge("a", "main"); r2 = m.merge("b", "main")
    return (fpa != fp0), (f"same set of facts in another order: fingerprint changed={fpa != fp0}, diff={[(d['unit_id'], d['kind']) for d in dfa]}; "
                          f"two branches reordering differently -> merge conflicts={kinds(r1['conflicts'] + r2['conflicts']) or 'none'}")


@case
def a13_fingerprint_noop_modify_and_load_order_stable():
    m = fresh(); fp0 = m.fingerprint()
    s = m.get("PB-009.1")
    m.apply({"op": "modify", "id": "PB-009.1", "data": {"text": s["text"], "facts": s["facts"]}})
    m.commit("noop")
    same_noop = m.fingerprint() == fp0
    d = copy.deepcopy(BASE)
    d["statements"].reverse(); d["entities"].reverse(); d["observations"].reverse()
    p = TMP / "reversed.json"; json.dump(d, open(p, "w"))
    wd = TMP / "rev"; m2 = Model(str(wd)); m2.load(str(p))
    same_order = m2.fingerprint() == fp0
    return not (same_noop and same_order), f"no-op modify keeps fingerprint={same_noop}; reversed load order gives same fingerprint={same_order}"


@case
def a13_check_result_depends_on_embedding_availability():
    """Same revision, same fingerprint; check() differs when the embedding model is unavailable (silent degrade)."""
    m = fresh(); base = basekeys(m)
    m.branch("x"); m.checkout("x")
    t = m.get("PB-009.1")["text"].replace("at most 5 auth-with-otp attempts per 180-second", "at most 8 auth-with-otp attempts per 30-second")
    m.apply({"op": "add", "observation": OBS("pocketbase"), "data": {"obs": "PB-N73", "text": t, "kind": "limit", "modality": "at-most",
                                                                       "about": [{"entity": "pocketbase:otp_attempt_limit", "role": "limits"}]}})
    rev = m.commit("x")
    with_emb = kinds(new_findings(m, base, "x"))
    fp1 = m.fingerprint("x")
    # second store, embedding model not loadable
    wd = TMP / "noemb"; shutil.copytree(m.workdir, wd)
    m2 = Model(str(wd))
    m2.db.execute("DELETE FROM emb"); m2.db.commit()
    saved, saved_e = A._embedder, A._EMBEDDER
    A._embedder = lambda: None
    try:
        without = kinds([f for f in m2.check("x") if fkey(f) not in base and f.get("severity") not in ("info", "note")])
        fp2 = m2.fingerprint("x")
        q = "how long is a login code valid"
        r_no = m2.search(q, 10, "x")
    finally:
        A._embedder, A._EMBEDDER = saved, saved_e
    r_yes = m.search(q, 10, "x")
    return (with_emb != without), (f"literal copy of PB-009.1 with 8/30 s (no facts): check with embeddings={with_emb or 'none'}, without embedding model={without or 'none'}; "
                                   f"fingerprint identical={fp1 == fp2}; search top-10 overlap for one query with/without embeddings={len(set(r_no) & set(r_yes))}/10; no flag in the result says which arm ran")


@case
def a13_moved_main_three_way_and_modify_removed():
    m = fresh()
    m.branch("x"); m.checkout("x")
    mod(m, "PB-028.3", "At most 5 origins", "At most 7 origins", facts=[fact("pocketbase:auth_alert", "max_origins", "=", "7")])
    mod(m, "PB-002.2", "still triggered", "still triggered exactly once")
    m.commit("x")
    m.checkout("main")
    m.apply({"op": "remove", "id": "PB-028.3"})
    mod(m, "TMP-027.1", "stable sort", "stable ascending sort")
    m.commit("main moved")
    r = m.merge("x", "main")
    ok = any(c["kind"] == "modify-remove" for c in r["conflicts"])
    # clean three-way when no overlap
    m2 = fresh(); m2.branch("y"); m2.checkout("y"); mod(m2, "PB-002.2", "still triggered", "still triggered exactly once"); m2.commit("y")
    m2.checkout("main"); mod(m2, "TMP-027.1", "stable sort", "stable ascending sort"); m2.commit("moved")
    r2 = m2.merge("y", "main")
    ok2 = bool(r2["revision"]) and "exactly once" in m2.get("PB-002.2")["text"] and "ascending" in m2.get("TMP-027.1")["text"]
    return not (ok and ok2), f"modify of a unit removed on moved main -> {kinds(r['conflicts'])}; disjoint three-way merge keeps both edits={ok2}"


@case
def a13_branch_isolation_and_history_reconstruction():
    m = fresh(); fp0 = m.fingerprint("main"); rev0 = m.current()
    m.branch("x"); m.checkout("x")
    mod(m, "PB-028.3", "At most 5", "At most 9")
    uncommitted_visible_on_main = "At most 9" in m.get("PB-028.3", "main")["text"]
    m.commit("x")
    m.checkout("main")
    iso = m.fingerprint("main") == fp0 and "At most 5" in m.get("PB-028.3")["text"]
    m.merge("x", "main")
    hist = m.fingerprint(rev0) == fp0 and "At most 5" in m.get("PB-028.3", rev0)["text"]
    return not (iso and hist and not uncommitted_visible_on_main), f"isolation={iso}, historical revision reconstructs={hist}"


@case
def a13_stored_object_tampering_not_detected_by_fingerprint():
    m = fresh(); fp0 = m.fingerprint(); rev = m.current()
    h = m._tree()["s/PB-028.3"]
    body = m.db.execute("SELECT body FROM objects WHERE hash=?", (h,)).fetchone()[0]
    m.db.execute("UPDATE objects SET body=? WHERE hash=?", (body.replace("At most 5 origins", "At most 500 origins"), h)); m.db.commit()
    m2 = Model(m.workdir)
    txt = m2.get("PB-028.3", rev)["text"]
    return (m2.fingerprint(rev) == fp0 and "500" in txt), f"history rewritten in place (objects row edited): get() at the old revision returns '{txt[:28]}...', fingerprint unchanged={m2.fingerprint(rev) == fp0}, no integrity check on read"


@case
def a13_split_loses_lineage():
    m = fresh(); base = basekeys(m)
    m.branch("x"); m.checkout("x")
    old = m.get("PB-024.1")
    m.apply({"op": "remove", "id": "PB-024.1"})
    parts = [p.strip() for p in old["text"].replace("(2)", "|(2)").replace("(3)", "|(3)").split("|")]
    ids = []
    for p in parts:
        ids += m.apply({"op": "add", "data": {"obs": "PB-024", "text": p, "about": old["about"], "links": old["links"]}})
    m.commit("split PB-024.1 as the guide prescribes (remove + add)")
    df = {d["unit_id"]: d["kind"] for d in m.diff("main", "x")}
    lineage = any("PB-024.1" in json.dumps(m.get(i)) for i in ids)
    dang = [f["units"] for f in new_findings(m, base) if f["kind"] == "dangling-link"]
    return (not lineage), f"split into {ids}; diff={df}; any stored pointer from the new units to PB-024.1={lineage}; inbound links now dangling (reported)={dang}"


@case
def a13_obs_record_and_statement_merge_independently():
    """Branch a re-pins evidence + marks the observation 'explicit' for the OLD wording; branch b changes the claim. Clean merge."""
    def fa(m):
        ev = m.get("obs:PB-028")["evidence"]
        m.apply({"op": "modify", "kind": "observation", "id": "PB-028", "data": {"sha": "f" * 40, "evidence": ev, "uncertainty": "re-verified at ffff: still 5 origins"}})

    def fb(m):
        mod(m, "PB-028.3", "At most 5 origins", "At most 50 origins", facts=[fact("pocketbase:auth_alert", "max_origins", "=", "50")])
    m = fresh()
    c, w, n = two_branches(m, fa, fb)
    spec = m.render(["PB-028.3"], "spec") if not c else ""
    return (not c and not n and "At most 50 origins" in spec and "still 5 origins" in spec), (
        f"conflicts={kinds(c) or 'none'} warnings={kinds(w) or 'none'} check new={kinds(n) or 'none'}; merged spec shows 'At most 50 origins' with 're-verified at ffff: still 5 origins' and evidence at ffffffffffff={'ffffffffffff' in spec}")


# =====================================================================================================
# Area 9 / 14: terminology, retrieval
# =====================================================================================================
def _obs_rank(m, q, gold, k=10):
    hits = m.search(q, k)
    obs = [m.observations_for_unit(u)[0] for u in hits]
    return next((i + 1 for i, o in enumerate(obs) if o in gold), None), hits


@case
def a14_user_vocabulary_queries():
    m = fresh()
    qs = [("Can someone I share my library with bin my photos?", {"IMM-004"}),
          ("If the mail with my sign-in code never arrives, does the code still work?", {"PB-005"}),
          ("Does 'trashed' always mean the same thing?", {"IMM-008"}),
          ("Why is the cash I set aside for next month still locked after I undo it?", {"ACT-010"}),
          ("Is a queued change lost when the server restarts before the worker saw it?", {"TMP-003"}),
          ("Can I get my picture back after I wiped the bin?", {"IMM-007", "IMM-012"}),
          ("Will a stolen session keep working after I renew it?", {"PB-033"}),
          ("Does the same switch mean something else on a salary category?", {"ACT-007"})]
    rows = [(q, _obs_rank(m, q, g)[0]) for q, g in qs]
    miss5 = [q for q, r in rows if not r or r > 5]
    return bool(miss5), f"gold observation outside top-5 for {len(miss5)}/{len(rows)} user-vocabulary questions; ranks={[r for _, r in rows]}; missed={miss5}"


@case
def a14_exact_identifier_lookup():
    m = fresh()
    ids = ["PB-009.1", "IMM-015.2", "TMP-023.1", "ACT-016.2", "PB-034"]
    rows = []
    for i in ids:
        hits = m.search(i, 5)
        rows.append((i, bool(hits) and (hits[0] == i or hits[0].startswith(i + "."))))
    code = [("CONCURRENT_UPDATE_LIMIT", "TMP-023"), ("buffered-selected", "ACT-006"), ("transferCategory", "ACT-019"), ("otp.maxAttempts", None)]
    crow = [(c, _obs_rank(m, c, {g})[0] if g else None) for c, g in code]
    bad = [i for i, ok in rows if not ok]
    return bool(bad), f"searching a unit/observation id returns that unit first: {rows}; code identifiers (rank of the right observation): {crow}"


@case
def a14_no_abstention_even_for_gibberish():
    m = fresh()
    qs = ["How does face recognition cluster people?", "zxqv blorptang 77", "What is the VAT rate on invoices?", ""]
    n = [len(m.search(q, 10)) for q in qs]
    return any(x > 0 for x in n), f"results returned for unanswerable/gibberish/empty queries: {dict(zip(qs, n))}; search() returns ids only, no score and no 'not known' signal"


@case
def a14_cross_repository_confusion():
    m = fresh(DATA, HELD_A, HELD_B)
    repo = {u: m.get(u)["repo"] for u in m.unit_ids()}
    qs = [("In Immich, who is allowed to delete?", "immich"), ("PocketBase: what is the default token duration?", "pocketbase"),
          ("Temporal: what happens when the limit is exceeded?", "temporal"), ("In Actual, what happens on a transfer when the balance is too low?", "actual"),
          ("In Redis, what happens when a key expires?", "redis"), ("Outline: can a deleted document be restored?", "outline"),
          ("Sentry: what is the retention period?", "sentry"), ("cal.com: what is the default duration?", "calcom")]
    rows = []
    for q, r in qs:
        hits = m.search(q, 5)
        rows.append((r, sum(1 for h in hits if repo[h] != r)))
    bad = [(r, n) for r, n in rows if n]
    return bool(bad), f"{len(repo)} units from {len(set(repo.values()))} products in one store; top-5 results from ANOTHER product although the question names the product: {rows}; search() has no repository scope"


@case
def a09_overloaded_term_trashed_and_carryover():
    m = fresh()
    # three predicates behind "trashed": status='trashed' (IMM-009), deletedAt set (IMM-008/IMM-019), deletedAt<=cutoff (IMM-015)
    q1 = "Is an asset that shows up as trashed (isTrashed true) restored by restore-all?"
    r1, h1 = _obs_rank(m, q1, {"IMM-011", "IMM-008"}, 5)
    q2 = "What does the carryover flag do on an income category?"
    r2, h2 = _obs_rank(m, q2, {"ACT-007"}, 5)
    # merge conflation: 'same-term' links are treated like dependencies
    ua, fa, ub, fb = COMPAT[8]
    c, _, _ = two_branches(fresh(), fa, fb)
    ag = m.render(["IMM-009.1"], "agent_context")
    warns = "same-term" in ag
    return bool(c) or not r1 or not r2, (f"search: 'isTrashed' question -> gold rank {r1} (top5 {h1}); 'carryover on income' -> gold rank {r2}; "
                                         f"agent_context of IMM-009.1 mentions the same-term caveat={warns}; compatible edits to two statements joined only by 'same-term' "
                                         f"(IMM-008.2, IMM-015.1) -> merge {kinds(c) or 'clean'}")


# =====================================================================================================
# Area 15: provenance
# =====================================================================================================
@case
def a15_stale_evidence_after_modify():
    m = fresh()
    m.apply({"op": "modify", "id": "PB-009.1", "data": {
        "text": m.get("PB-009.1")["text"].replace("at most 5 auth-with-otp attempts per 180-second", "at most 3 auth-with-otp attempts per 60-second"),
        "facts": [fact("pocketbase:otp_attempt_limit", "max_attempts", "=", "3"), fact("pocketbase:otp_attempt_limit", "window", "=", "60", "seconds")]}})
    m.commit("3 per 60")
    prov = m.provenance("PB-009.1")
    stale = [p["quote"] for p in prov if "MaxRequests: 5, Duration: 180" in p.get("quote", "")]
    spec = m.render(["PB-009.1"], "spec")
    ev_line = [l for l in spec.splitlines() if "evidence:" in l]
    return bool(stale), f"provenance(PB-009.1) after the modify still returns {len(prov)} entries incl. quote {stale[0][-45:] if stale else None!r} at the old sha; spec line: {ev_line[0].strip() if ev_line else None}; nothing marks the evidence as predating the text"


@case
def a15_added_statement_inherits_foreign_evidence():
    m = fresh(); base = basekeys(m)
    got = m.apply({"op": "add", "observation": {"repo": "pocketbase", "epistemic": "inferred", "evidence": []},
                   "data": {"obs": "PB-009", "text": "Superuser-authenticated requests are exempt from the attempt limit.",
                            "about": [{"entity": "pocketbase:otp_attempt_limit", "role": "defines"}]}})
    m.commit("add")
    new = new_findings(m, base)
    prov = m.provenance(got[0]); g = m.get(got[0])
    return (len(prov) > 0 and g["epistemic"] == "explicit"), (f"new statement {got[0]} (encoder said: inferred, no evidence; the 'observation' key is ignored because PB-009 exists): "
                                                              f"provenance returns {len(prov)} entries (kinds {sorted({p['kind'] for p in prov})}), epistemic={g['epistemic']!r}, check new={kinds(new) or 'none'}")


@case
def a15_evidence_can_be_emptied_without_any_finding():
    m = fresh(); base = basekeys(m)
    m.apply({"op": "modify", "kind": "observation", "id": "PB-002", "data": {"evidence": [], "sha": ""}})
    m.commit("drop evidence")
    new = new_findings(m, base)
    sc = m.render(["PB-002.1"], "scenarios")
    return (not new and not m.provenance("PB-002.1")), f"provenance(PB-002.1)={m.provenance('PB-002.1')}, check new={kinds(new) or 'none'}; scenarios still '@explicit @intended @must-not'={'@explicit @intended @must-not' in sc}"


@case
def a15_evidence_is_per_observation_not_per_statement():
    m = fresh()
    us = m.units_for_observation("PB-012")
    provs = [json.dumps(m.provenance(u), sort_keys=True) for u in us]
    multi = sum(1 for o in {s["obs"] for s in BASE["statements"]} if sum(1 for s in BASE["statements"] if s["obs"] == o) > 1)
    return len(set(provs)) == 1 and len(us) > 1, f"PB-012 has {len(us)} statements; all return the identical {len(m.provenance(us[0]))} evidence entries (which quote supports which claim is not stored); {multi} of 153 observations are split and affected"


# =====================================================================================================
def main():
    n_fail = sum(1 for l in RESULTS if l.startswith("FAIL"))
    n_pass = sum(1 for l in RESULTS if l.startswith("PASS"))
    n_err = sum(1 for l in RESULTS if l.startswith("ERROR"))
    print("\n=== hybrid: measured numbers ===")
    for l in SC_STATS.get("lines", []):
        print("area 8a  " + l)
    print("area 8a  summary:", json.dumps({k: v for k, v in SC_STATS.items() if k != "lines"}))
    print("area 8b  compatible edits to linked units, false-block:", json.dumps(COMPAT_STATS))
    print("area 8c  conflicting unlinked pairs:", json.dumps(UNLINKED_STATS))
    print("seeded contradictions (12 contradicting):", json.dumps(SEED_STATS))
    print(f"\n{n_fail} FAIL (counterexample reproduced), {n_pass} PASS (model survived), {n_err} ERROR")
    shutil.rmtree(TMP, ignore_errors=True)


if __name__ == "__main__":
    main()
