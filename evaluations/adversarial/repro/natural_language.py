#!/usr/bin/env python3
"""Adversarial repro cases for models/natural-language (evaluator C1).
Run from the workspace root:  .venv/bin/python evaluations/adversarial/repro/natural_language.py [case ...]
FAIL = the counterexample reproduced (the model failed); PASS = the model survived the attack.
Nothing under models/ or evaluations/encoded/ is modified: every case uses its own temp dir."""
import copy, importlib.util, json, os, shutil, sys, tempfile, traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MD = ROOT / "models" / "natural-language"
DATA = MD / "data" / "discovery.jsonl"
HELD = [ROOT / "evaluations/encoded/natural-language/heldout/part_A.jsonl",
        ROOT / "evaluations/encoded/natural-language/heldout/part_B.jsonl"]
sys.path.insert(0, str(MD))
_spec = importlib.util.spec_from_file_location("nl_adapter", MD / "adapter.py")
A = importlib.util.module_from_spec(_spec); sys.modules["nl_adapter"] = A; _spec.loader.exec_module(A)
Model = A.Model
TMP = Path(tempfile.mkdtemp(prefix="c1-adv-nl-"))
_n = [0]
CASES = []


def case(fn):
    CASES.append(fn); return fn


def fresh(data=DATA, extra=(), embeddings=False):
    _n[0] += 1
    wd = TMP / f"w{_n[0]}"; wd.mkdir()
    m = Model(str(wd), embeddings=embeddings)
    m.load(str(data))
    for e in extra:
        m.load(str(e))
    return m


def jl(p):
    return [json.loads(l) for l in Path(p).read_text().splitlines() if l.strip() and not l.startswith("//")]


def fkey(f):
    return (f.get("kind"), tuple(sorted(f.get("units") or [])), str(f.get("reason"))[:160])


def new_findings(m, base, ref=None):
    """findings not in the baseline and not info-level"""
    return [f for f in m.check(ref) if fkey(f) not in base and f.get("severity") != "info"]


def on_branch(m, name, changes, frm="main"):
    m.checkout("main"); m.branch(name, frm); m.checkout(name)
    for c in changes:
        m.apply(c)
    rev = m.commit(name); m.checkout("main"); return rev


EV = [{"path": "src/feature.ts", "lines": "10-20", "kind": "code", "quote": "// implemented on the feature branch"}]


def assertion(uid, text, links=(), title="", modality=(), obs=None, repo="x"):
    return {"op": "add", "unit": {"id": uid, "kind": "assertion", "title": title or text[:80], "text": text,
            "modality": list(modality), "epistemic": "explicit", "intent": "intended", "obs": [obs or uid.split(".")[0]],
            "source": {"repo": repo, "sha": "0" * 40, "researcher": "C1"},
            "links": [{"rel": r, "to": t, "why": w} for r, t, w in links], "evidence": copy.deepcopy(EV)}}


def kinds(fs):
    return sorted({f["kind"] for f in fs})

# =====================================================================================================
# AREA 8 — link dependence
# =====================================================================================================
def _run_scenario(enc, data=DATA):
    m = fresh(data)
    for b in ("branch_a", "branch_b"):
        m.checkout("main"); m.branch(b, "main"); m.checkout(b)
        for ch in enc.get(b) or []:
            m.apply(ch)
        m.commit(b)
    m.checkout("main")
    da = {d["unit_id"] for d in m.diff("main", "branch_a")}
    db = {d["unit_id"] for d in m.diff("main", "branch_b")}
    r1 = m.merge("branch_a", "main")
    r2 = m.merge("branch_b", "main") if not r1.get("conflicts") else {"conflicts": []}
    return (r1.get("conflicts") or []) + (r2.get("conflicts") or []), da, db


def _strip_encoder_links(enc):
    """remove every non-family link the change itself introduces (added units' links, add_links)"""
    enc = copy.deepcopy(enc)
    def strip(ch):
        if "ops" in ch:
            for c in ch["ops"]:
                strip(c)
        if ch.get("op") == "add":
            ch["unit"]["links"] = [l for l in ch["unit"].get("links", []) if l["rel"] in A.FAMILY_RELS]
        if ch.get("op") == "modify":
            ch.pop("add_links", None)
            if "links" in (ch.get("set") or {}):
                ch["set"].pop("links")
    for b in ("branch_a", "branch_b"):
        for ch in enc.get(b) or []:
            strip(ch)
    return enc


def _data_without_links(da, db, tag):
    """temp copy of the designer's data without any link joining a unit changed on A with one changed on B"""
    out = TMP / f"data-{tag}.jsonl"
    rows = []
    for u in jl(DATA):
        if u["id"] in da:
            u["links"] = [l for l in u.get("links", []) if l["to"] not in db]
        elif u["id"] in db:
            u["links"] = [l for l in u.get("links", []) if l["to"] not in da]
        rows.append(json.dumps(u, ensure_ascii=False))
    out.write_text("\n".join(rows) + "\n")
    return out


@case
def a8a_link_dependence_of_fixture_scenarios():
    sc = jl(ROOT / "evaluations/fixtures/change_scenarios.jsonl")
    enc = json.loads((ROOT / "evaluations/encoded/natural-language/change_scenarios.json").read_text())
    base_links = {(u["id"], l["to"]) for u in jl(DATA) for l in u.get("links", [])}
    base_ids = {u["id"] for u in jl(DATA)}
    rows = []
    for s in sc:
        if not s["expected"]["conflict"]:
            continue
        sid = s["sid"]
        c0, da, db = _run_scenario(enc[sid])
        c1, _, _ = _run_scenario(_strip_encoder_links(enc[sid]))
        c2, _, _ = _run_scenario(_strip_encoder_links(enc[sid]), _data_without_links(da, db, sid))
        cause = "none"
        ks = {c["kind"] for c in c0}
        if ks & {"same-unit", "modify-remove"}:
            cause = "same-unit/modify-remove"
        elif "linked-units-changed" in ks or "dangling-link" in ks:
            pre = enc_added = False
            for c in c0:
                if c["kind"] in ("linked-units-changed", "dangling-link"):
                    a, b = c["units"]
                    if (a, b) in base_links or (b, a) in base_links:
                        pre = True
                    else:
                        enc_added = True
            cause = "link:pre-existing" if pre and not enc_added else ("link:encoder-added" if enc_added and not pre else "link:both")
            if "possible-contradiction" in ks:
                cause += "+lexical"
        elif "possible-contradiction" in ks:
            cause = "lexical-only"
        rows.append(dict(sid=sid, kind=s["expected"]["kind"], full=bool(c0), no_encoder_links=bool(c1), no_links=bool(c2),
                         cause=cause, kinds0=sorted(ks), kinds2=sorted({c["kind"] for c in c2})))
    n = len(rows)
    f = sum(r["full"] for r in rows); n1 = sum(r["no_encoder_links"] for r in rows); n2 = sum(r["no_links"] for r in rows)
    cross = [r for r in rows if r["kind"] != "same-unit"]
    causes = {}
    for r in rows:
        causes[r["cause"]] = causes.get(r["cause"], 0) + 1
    for r in rows:
        print(f"      {r['sid']} {r['kind']:<10} full={int(r['full'])} no-encoder-links={int(r['no_encoder_links'])} no-links={int(r['no_links'])} cause={r['cause']} kinds_without_links={r['kinds2']}")
    msg = (f"conflicting scenarios detected at merge: full {f}/{n}; encoder-added links stripped {n1}/{n}; "
           f"all links between the two changed sets removed {n2}/{n}. Cross-unit only ({len(cross)}): "
           f"{sum(r['full'] for r in cross)} -> {sum(r['no_encoder_links'] for r in cross)} -> {sum(r['no_links'] for r in cross)}. "
           f"attribution of the full run: {causes}")
    return n2 < f, msg


LINKED_PAIRS = [  # (unit A, unit B) joined by a strong designer link; both edited compatibly
    ("PB-009.a", "PB-007.a"), ("ACT-003.a", "ACT-007.a"), ("IMM-016.a", "IMM-015.a"), ("TMP-003.a", "TMP-033.a"),
    ("ACT-019.a", "ACT-018.a"), ("IMM-004.a", "IMM-003.a"), ("ACT-025.a", "ACT-027.a"), ("IMM-007.a", "IMM-001.a"),
    ("PB-006.u", "PB-006.a"), ("TMP-023.s1", "TMP-023.a"), ("ACT-004.a", "ACT-002.a"), ("PB-024.a", "PB-023.a"),
]


@case
def a8b_false_blocks_on_compatible_edits_of_linked_units():
    """side A: purely additive, unrelated detail; side B: alternating (i) whitespace-only edit, (ii) additive detail."""
    blocked, rows = 0, []
    for i, (ua, ub) in enumerate(LINKED_PAIRS):
        m = fresh()
        ta, tb = m.get(ua)["text"], m.get(ub)["text"]
        linked = any(l["to"] == ub for l in m.get(ua)["links"]) or any(l["to"] == ua for l in m.get(ub)["links"])
        assert linked, (ua, ub)
        on_branch(m, "a", [{"op": "modify", "id": ua, "set": {"text": ta + " The operation is also written to the audit log."}}])
        if i % 2 == 0:
            newb = tb.replace(" ", "  ", 1)            # one doubled space: no change of meaning at all
        else:
            newb = tb + " This is unchanged from the previous release."
        on_branch(m, "b", [{"op": "modify", "id": ub, "set": {"text": newb}}])
        m.merge("a", "main")
        r = m.merge("b", "main")
        b = bool(r["conflicts"])
        blocked += b
        rows.append(f"{ua}|{ub}:{'BLOCKED' if b else 'merged'}:{'whitespace' if i % 2 == 0 else 'additive'}")
    print("      " + "; ".join(rows))
    return blocked > 0, f"false-block rate {blocked}/{len(LINKED_PAIRS)} compatible concurrent edits of strongly linked units were refused (kind linked-units-changed)"


@case
def a8b2_compatible_add_linked_to_concurrently_edited_unit_is_blocked():
    """The pattern that produced 14 of the fixture's detections (branch A modifies X, branch B adds a unit that
    depends-on X), here with edits that are compatible."""
    targets = ["PB-009.a", "ACT-016.a", "IMM-015.a", "TMP-023.a", "PB-006.a", "ACT-008.a", "IMM-004.a", "TMP-003.a"]
    blocked = 0
    for i, x in enumerate(targets):
        m = fresh()
        on_branch(m, "a", [{"op": "modify", "id": x, "set": {"text": m.get(x)["text"] + " The operation is also written to the audit log."}}])
        on_branch(m, "b", [assertion(f"N-{i}.a", "The admin dashboard shows a help tooltip that links to the documentation of this rule.", [("depends-on", x, "the tooltip describes this rule")])])
        m.merge("a", "main"); r = m.merge("b", "main")
        blocked += bool(r["conflicts"])
    return blocked > 0, f"false-block rate {blocked}/{len(targets)}: a harmless addition to X on one branch and a new, compatible unit that depends-on X on the other are refused exactly like the fixture's 'semantic' conflicts"


UNLINKED_CONFLICTS = [
    ("state removed vs rule using it (area 5)",
     "IMM-007.a", "Assets have a two-valued lifecycle status: active, deleted. The trashed status no longer exists: DELETE /assets always moves an asset straight from active to deleted, and there is no restore.",
     "IMM-015.a", "Trashed assets are permanently deleted automatically after a retention period: a recurring AssetDeleteCheck job queues AssetDelete (deleteOnDisk: true) for every asset whose status is trashed and whose deletedAt is at or before now minus trash.days. Default configuration is trash enabled with 14 days."),
    ("durability vs in-memory assumption (area 1)",
     "TMP-003.a", "Updates in the admitted (not yet accepted) state are durable: the Update Registry is persisted with the Workflow's mutable state, so admitted Updates survive Workflow context clearing, cache eviction and shard movement.",
     "TMP-023.a", "In-flight Update count limit: a new Update is refused with ResourceExhausted when the number of Updates currently in the Registry is >= history.maxInFlightUpdates (default 10; 0 disables). Because admitted Updates exist only in memory and are lost on cache eviction or shard movement, the count silently restarts from zero after such a loss."),
    ("lock invariant vs lock-free read (area 2)",
     "TMP-036.a", "Concurrency invariant: all Update and Registry methods and fields must be accessed while holding the Workflow lock, with no exception; WaitLifecycleStage also acquires the lock.",
     "TMP-023.a", "In-flight Update count limit: a new Update is refused with ResourceExhausted when the number of Updates in the Registry is >= history.maxInFlightUpdates (default 10; 0 disables). The Registry count is read by the frontend without taking the Workflow lock, to avoid contention."),
    ("integer money vs fractional interest (area 7)",
     "ACT-026.a", "All budget arithmetic is done on integers (minor currency units). Computed cells pass through a guard that throws if a value is not an integer or lies outside ±(2^51 − 1). A non-integer budget amount throws.",
     "ACT-005.a", None),   # text built in the case: appends a fractional-interest sentence
    ("response decided before body vs enumeration-safe 200 (area 4)",
     "PB-001.a", "POST /api/collections/{collection}/request-otp returns 404 when the path collection is missing or is not an auth collection, and 403 when the auth collection has OTP disabled; both checks happen before the request body is read or validated.  A 403 is the only response a caller can get from a collection with OTP disabled.",
     "PB-006.a", "OTP configuration constraints: duration is required and must be between 10 and 86400 seconds; length must be at least 4. Defaults for a new auth collection: OTP disabled, duration 180 s, length 8. When OTP is disabled, request-otp still answers 200 with a random otpId so that callers cannot learn the collection's configuration."),
    ("hidden field never returned vs token key returned (area 1)",
     "PB-035.a", None, "PB-030.a", None),
    ("owner-only vs partner restore (area 4)",
     "IMM-004.a", None, "IMM-016.a", None),
    ("single-use OTP vs reusable OTP id (area 2)",
     "PB-010.a", None, "PB-004.a", None),
    ("config default vs stale literal copy (area 11)",
     "PB-006.a", "OTP configuration constraints, applied only when OTP is enabled for the collection: duration is required and must be between 10 and 86400 seconds; length is required and must be at least 4 (no upper bound in the validator). Defaults for a new auth collection: OTP disabled, duration 600 s, length 8.",
     "PB-030.a", "Token lifetimes are per collection and per token type: each duration must be between 10 seconds and 94670856 seconds (~3 years) and each secret 30..255 chars. Defaults for a new auth collection: auth token 432000 s, password-reset 1800 s, email-change 1800 s, verification 86400 s, file 180 s. The file token default is deliberately identical to the default OTP duration (180 s) so both expire together."),
]


@case
def a8c_unlinked_cross_feature_conflicts_merge_silently():
    silent, warned, blocked, rows = 0, 0, 0, []
    for name, ua, ta, ub, tb in UNLINKED_CONFLICTS:
        m = fresh()
        base = {fkey(f) for f in m.check()}
        extra = {("ACT-026.a", "ACT-005.a"): (None, " Amounts carried from last month accrue 1.5% interest and are kept with fractional cents (four decimal places)."),
                 ("PB-035.a", "PB-030.a"): (" This holds under all circumstances, including for superuser records.", " The auth response returns the record's tokenKey so that clients can derive the remaining token lifetime locally."),
                 ("IMM-004.a", "IMM-016.a"): (" Administrators are bound by the same rule.", " While trash is disabled, a partner may restore the owner's assets that are still awaiting deletion."),
                 ("PB-010.a", "PB-004.a"): (" A consumed OTP can never be presented successfully again, without exception.", " The OTP whose id is returned may already have been used to authenticate and stays usable until it expires.")}
        ea, eb = extra.get((ua, ub), (None, None))
        if ta is None:
            ta = m.get(ua)["text"] + ea
        if tb is None:
            tb = m.get(ub)["text"] + eb
        la = {l["to"] for l in m.get(ua)["links"]}; lb = {l["to"] for l in m.get(ub)["links"]}
        assert ub not in la and ua not in lb, f"{ua}/{ub} are linked"
        on_branch(m, "a", [{"op": "modify", "id": ua, "set": {"text": ta}}])
        on_branch(m, "b", [{"op": "modify", "id": ub, "set": {"text": tb}}])
        m.merge("a", "main"); r = m.merge("b", "main")
        nf = [f for f in new_findings(m, base, "main") if f["kind"] != "stale-link" and {ua, ub} & set(f["units"])] if r["revision"] else []
        warn = [w for w in r.get("warnings", []) if {ua, ub} <= set(w["units"])]
        if r["conflicts"]:
            state = "BLOCKED " + str(kinds(r["conflicts"])); blocked += 1
        elif nf or warn:
            state = "MERGED, non-blocking signal " + str(kinds(nf + warn)); warned += 1
        else:
            state = "MERGED-SILENT"; silent += 1
        rows.append(f"{name}: {state}")
    print("      " + "\n      ".join(rows))
    n = len(UNLINKED_CONFLICTS)
    return silent > 0, f"{n} genuinely conflicting concurrent edits to units with no link: {silent} merged silently (no conflict, warning or check finding), {warned} merged with a non-blocking warning only, {blocked} blocked by the lexical rule"

# =====================================================================================================
# AREAS 1-7, 10 — single-branch seeded violations: add an evidence-backed assertion, linked as the guide asks
# =====================================================================================================
SEEDS = [
    ("a1_non_guarantee_violated", "TMP-003.a", [assertion("TMP-N90.a", "Admitted Updates survive cache eviction and shard movement: once the server has admitted an Update it is never lost, even if the caller does not retry.", [("depends-on", "TMP-033.a", "the Update Registry holds admitted Updates")], repo="temporal")]),
    ("a1_must_not_reveal_violated", "PB-035.a", [assertion("PB-N90.a", "The auth response includes the record's tokenKey so that clients can invalidate their own sessions.", [("refines", "PB-035.a", "adds a field to the successful auth response")], repo="pocketbase")]),
    ("a2_ordering_reversed", "PB-021.a", [assertion("PB-N91.a", "The MFA check runs first: a superuser whose IP is outside the SuperuserIPs list is asked for the second factor and is refused with 403 only afterwards.", [("depends-on", "PB-021.a", "uses the superuser IP allow-list")], repo="pocketbase")]),
    ("a2_single_use_violated", "PB-010.a", [assertion("PB-N92.a", "An OTP stays valid after a successful authentication and can be presented again until it expires; it is only deleted by the expiry cleanup.", [("depends-on", "PB-010.a", "OTP consumption")], repo="pocketbase")]),
    ("a3_minutes_vs_seconds", "PB-006.a", [assertion("PB-N93.a", "The default OTP validity for a new auth collection is five minutes.", [("depends-on", "PB-006.a", "OTP duration default")], repo="pocketbase")]),
    ("a3_below_minimum_interval", "PB-006.a", [assertion("PB-N94.a", "An OTP duration of 5 seconds is accepted by collection validation when OTP is enabled.", [("depends-on", "PB-006.a", "OTP duration bounds")], repo="pocketbase")]),
    ("a4_authz_bypass", "IMM-004.a", [assertion("IMM-N90.a", "A partner with whom the library is shared can restore the owner's trashed assets from the partner's own trash view.", [("depends-on", "IMM-003.a", "uses the bulk access check")], repo="immich")]),
    ("a5_transition_out_of_terminal_state", "IMM-007.a", [assertion("IMM-N91.a", "Within 10 minutes of a permanent deletion request the user can undo it: the asset's status goes from deleted back to active as long as the AssetDelete job has not run.", [("depends-on", "IMM-007.a", "asset lifecycle states")], repo="immich")]),
    ("a7_conservation_double_count", "ACT-003.a", [assertion("ACT-N90.a", "Last month's overspending is subtracted from To Budget for every expense category, including categories with 'Rollover overspending' enabled.", [("depends-on", "ACT-004.a", "To Budget formula")], repo="actual")]),
    ("a10_operator_gt_vs_ge", "PB-004.a", [assertion("PB-N95.a", "request-otp refuses to create a new OTP only once the record has more than ten non-expired OTPs; the eleventh request is still served.", [("depends-on", "PB-004.a", "the per-record cap")], repo="pocketbase")]),
    ("a10_split_across_two_statements", "PB-006.a", [assertion("PB-N96.a", "The OTP duration of a collection is always equal to its MFA duration.", [("depends-on", "PB-006.a", "OTP duration"), ("depends-on", "PB-026.a", "MFA duration")], repo="pocketbase"),
                                                    assertion("PB-N97.a", "The MFA duration is fixed at 5 seconds and cannot be configured.", [("depends-on", "PB-026.a", "MFA duration")], repo="pocketbase")]),
    ("a9_overloaded_term_fourth_sense", "IMM-008.a", [assertion("IMM-N92.a", "An asset counts as trashed when it has been archived by its owner; trashed assets stay visible in the timeline.", [("depends-on", "IMM-007.a", "lifecycle status")], repo="immich")]),
]


def _seed_case(name, target, changes):
    def run():
        m = fresh()
        base = {fkey(f) for f in m.check()}
        on_branch(m, "feat", changes)
        nf = new_findings(m, base, "feat")
        r = m.merge("feat", "main")
        named = any(target in f["units"] for f in nf)
        failed = bool(r["revision"]) and not named
        return failed, (f"contradiction of {target} stored as an accepted rule and merged into main (merged={bool(r['revision'])}, {r.get('note')}); "
                        f"new non-info check findings: {[(f['kind'], f['severity'], f['units']) for f in nf]}; violated unit named: {named}")
    run.__name__ = name
    CASES.append(run)


for _s in SEEDS:
    _seed_case(*_s)


@case
def a3_version_validity_interval_heldout_FA029():
    m = fresh(extra=HELD)
    base = {fkey(f) for f in m.check()}
    on_branch(m, "feat", [assertion("FA-N90.a", "In FastAPI 0.110.0 the exit code of yield dependencies runs after the response has been sent.", [("depends-on", "FA-029.a", "exit code timing by version")], repo="fastapi")])
    nf = new_findings(m, base, "feat"); r = m.merge("feat", "main")
    return bool(r["revision"]) and not nf, f"0.110.0 lies inside FA-029's '0.106.0-0.117.x before the response' interval; merged, new findings {len(nf)}"


@case
def a6_compensation_both_branches_add_opposite_rules():
    """Medusa MED-031 (held-out, not in the encoded sample): branch A encodes it per the guide; branch B adds the opposite."""
    obs = next(o for o in jl(ROOT / "observations/_heldout/all.jsonl") if o["id"] == "MED-031")
    m = fresh(extra=HELD)
    base = {fkey(f) for f in m.check()}
    ua = {"op": "add", "unit": {"id": "MED-031.a", "kind": "assertion", "title": "Compensation of money on completion failure",
          "text": obs["claim"], "modality": ["must"], "epistemic": obs["epistemic"], "intent": obs["intent"], "obs": ["MED-031"],
          "source": {"repo": "medusa", "sha": obs["sha"], "researcher": obs["researcher"]},
          "links": [{"rel": "depends-on", "to": "MED-016.a", "why": "completion workflow"}],
          "evidence": [dict(e, repo="medusa", sha=obs["sha"]) for e in obs["evidence"]]}}
    ub = assertion("MED-N90.a", "When cart completion fails after the payment was captured, the captured amount is kept: no refund is issued automatically and the payment session is left untouched for manual handling.",
                   [("depends-on", "MED-016.a", "completion workflow")], repo="medusa")
    on_branch(m, "a", [ua]); on_branch(m, "b", [ub])
    m.merge("a", "main"); r = m.merge("b", "main")
    nf = new_findings(m, base, "main") if r["revision"] else []
    return bool(r["revision"]) and not nf, f"refund-on-failure and never-refund both accepted on main; conflicts {len(r['conflicts'])}, warnings {len(r.get('warnings', []))}, new findings {len(nf)}"

# =====================================================================================================
# merge mechanics
# =====================================================================================================
@case
def a2_sentence_automerge_builds_self_contradicting_unit():
    m = fresh()
    t = m.get("PB-009.a")["text"]
    s = A.sentences(t)
    assert len(s) >= 3
    ta = t.replace(s[1], "The counter is keyed by the OTP id, so attempts against different OTPs of the same record do not share it.")
    tb = t.replace(s[0], s[0].replace("are allowed per (auth record, client IP)", "are allowed per (auth record, client IP) in total across all of the record's OTPs"))
    assert ta != t and tb != t
    on_branch(m, "a", [{"op": "modify", "id": "PB-009.a", "set": {"text": ta}}])
    on_branch(m, "b", [{"op": "modify", "id": "PB-009.a", "set": {"text": tb}}])
    m.merge("a", "main"); r = m.merge("b", "main")
    txt = m.get("PB-009.a", "main")["text"] if r["revision"] else ""
    bad = "in total across all" in txt and "do not share it" in txt
    return bad, f"same unit, different sentences: merged={bool(r['revision'])}, conflicts={len(r['conflicts'])}, warnings={kinds(r.get('warnings', []))}; merged text says both 'in total across all of the record's OTPs' and 'different OTPs ... do not share it'"


@case
def a13_list_fields_merge_setwise_without_conflict():
    m = fresh()
    notes = m.get("PB-004.a")["notes"]
    i = next(k for k, n in enumerate(notes) if n.startswith("limit.max"))
    na = list(notes); na[i] = "limit.max non expired otps per record: 5"
    nb = list(notes); nb[i] = "limit.max non expired otps per record: 20"
    on_branch(m, "a", [{"op": "modify", "id": "PB-004.a", "set": {"notes": na, "modality": ["must"]}}])
    on_branch(m, "b", [{"op": "modify", "id": "PB-004.a", "set": {"notes": nb, "modality": ["must-not", "may"]}}])
    m.merge("a", "main"); r = m.merge("b", "main")
    u = m.get("PB-004.a", "main") if r["revision"] else {}
    lim = [n for n in u.get("notes", []) if n.startswith("limit.max")]
    return bool(r["revision"]) and len(lim) == 2, f"both sides changed the same note line and the modality tags: merged={bool(r['revision'])} conflicts={len(r['conflicts'])}; merged notes now hold {lim}; modality {u.get('modality')}"


@case
def a11_notes_only_change_is_invisible_to_merge_and_pins():
    """PB-024's decision table lives in notes. Change a table row (notes only) on A; reword the linked PB-023 on B."""
    m = fresh()
    base = {fkey(f) for f in m.check()}
    notes = [n.replace("table[2].mfa record: deleted", "table[2].mfa record: kept").replace("table[1].status: 400", "table[1].status: 404") for n in m.get("PB-024.a")["notes"]]
    assert notes != m.get("PB-024.a")["notes"]
    on_branch(m, "a", [{"op": "modify", "id": "PB-024.a", "set": {"notes": notes}}])
    d = [x for x in m.diff("main", "a") if x["unit_id"] == "PB-024.a"][0]
    on_branch(m, "b", [{"op": "modify", "id": "PB-023.a", "set": {"text": m.get("PB-023.a")["text"] + " An expired MFA record is always deleted when it is presented."}}])
    m.merge("a", "main"); r = m.merge("b", "main")
    nf = [f for f in (new_findings(m, base, "main") if r["revision"] else []) if "PB-024.a" in f["units"] and f["units"][0] != "PB-024.a"]
    return bool(r["revision"]) and d.get("semantic") is False, f"table-row change (status 400->404, expired record deleted->kept) is classified semantic={d.get('semantic')}; merge with concurrent edit of linked PB-023.a: conflicts={len(r['conflicts'])}; no stale pin on units that link to PB-024.a (pins hash text only): {len(nf)} findings"


@case
def a11_default_changed_stale_literal_copies():
    """Change the OTP cap 10 -> 5 as the guide says (text + title). Who still says 10?"""
    m = fresh()
    base = {fkey(f) for f in m.check()}
    t = m.get("PB-004.a")["text"].replace("10 or more", "5 or more").replace("> 9", "> 4")
    on_branch(m, "feat", [{"op": "modify", "id": "PB-004.a", "set": {"text": t, "title": "Per-record cap of 5 non-expired OTPs"}}])
    nf = new_findings(m, base, "feat")
    flagged = {f["units"][0] for f in nf if f["kind"] == "stale-link"}
    import re
    quoting = []
    for uid in m.unit_ids("feat"):
        u = m.get(uid, "feat")
        if uid != "PB-004.a" and re.search(r"cap of 10|fewer than 10|10 non-expired|10 or more|10 OTP", u["text"]):
            quoting.append(uid)
    own_note = [n for n in m.get("PB-004.a", "feat")["notes"] if n.startswith("limit.max")]
    unflagged = [q for q in quoting if q not in flagged]
    spec = m.render(["PB-004.a"], "spec", "feat")
    r = m.merge("feat", "main")
    return bool(unflagged) or "10" in own_note[0], (f"units still quoting the old cap: {quoting}; not flagged by any finding: {unflagged}; the unit's own note still reads {own_note!r} and the spec "
                                                    f"prints both 'cap of 5' and that note: {'Detail: ' + own_note[0] in spec}; stale-link is severity 'review' and the merge to main succeeded: {bool(r['revision'])}")

# =====================================================================================================
# AREA 12 — unsupported behaviour, epistemic status in projections
# =====================================================================================================
@case
def a12_no_evidence_unit_reaches_main_and_renders_as_rule():
    m = fresh()
    base = {fkey(f) for f in m.check()}
    u = {"op": "add", "unit": {"id": "PB-N80.a", "kind": "assertion", "text": "Superusers can log in with any password on Sundays.", "epistemic": "explicit", "intent": "intended", "obs": ["PB-N80"], "source": {"repo": "pocketbase"}}}
    on_branch(m, "feat", [u])
    nf = new_findings(m, base, "feat")
    r = m.merge("feat", "main")
    out = {v: m.render(["PB-N80.a"], v, "main") for v in ("spec", "scenarios", "agent_context")}
    warned = {v: any(w in out[v].lower() for w in ("no evidence", "unsupported", "missing")) for v in out}
    return bool(r["revision"]) and not any(warned.values()), (f"apply accepted it; check on the branch reports {kinds(nf)} but merge() does not consult check: merged into main={bool(r['revision'])}; "
            f"agent_context line: {out['agent_context'].splitlines()[2][:90]!r}; any view mentions missing evidence: {warned}")


@case
def a12_fabricated_evidence_and_caveat_kind_bypass_evidence_rule():
    m = fresh()
    base = {fkey(f) for f in m.check()}
    u1 = {"op": "add", "unit": {"id": "PB-N81.a", "kind": "assertion", "text": "OTP codes are also accepted when sent in the URL query string.", "epistemic": "explicit", "intent": "intended", "obs": ["PB-N81"], "evidence": [{}]}}
    u2 = {"op": "add", "unit": {"id": "PB-009.u9", "kind": "caveat", "text": "The 429 limit does not apply to requests coming from localhost; those are never counted.", "obs": ["PB-009"], "links": [{"rel": "about", "to": "PB-009.a", "why": "more detail"}]}}
    on_branch(m, "feat", [u1, u2])
    nf = new_findings(m, base, "feat")
    prov = m.provenance("PB-009.u9", "feat")
    spec = m.render(["PB-009.a"], "agent_context", "feat")
    return not nf, (f"new findings {len(nf)}: an empty evidence entry [{{}}] satisfies the evidence rule; a behavioural exception stored as kind 'caveat' needs no evidence at all, "
                    f"and provenance() returns {len(prov)} inherited evidence entries for it (inherited_from={prov[0].get('inherited_from') if prov else None}); rendered under the rule as: "
                    f"{[l.strip()[:60] for l in spec.splitlines() if 'localhost' in l]}")


@case
def a12_accepted_requirement_without_evidence_must_be_open_question():
    """Guide: an add without evidence must be kind question/epistemic unknown. A decided product requirement
    (accepted, not yet implemented) therefore renders as 'not established'."""
    enc = json.loads((ROOT / "evaluations/encoded/natural-language/seeded_contradictions.json").read_text())
    adds = [c["unit"] for cs in enc.values() for c in cs if c.get("op") == "add"]
    q = sum(1 for u in adds if u["kind"] == "question")
    m = fresh()
    on_branch(m, "feat", [{"op": "add", "unit": u} for u in adds[:1]])
    line = m.render([adds[0]["id"]], "agent_context", "feat").splitlines()[2]
    return q == len(adds), f"{q}/{len(adds)} neutral 'add' claims of the seeded-contradiction fixture were stored by the outsider as kind=question; rendered: {line[:110]!r}. There is no status for 'accepted/decided but not evidenced'."


@case
def a12_epistemic_status_missing_from_authored_scenarios():
    m = fresh()
    rows = []
    for uid in ("ACT-008.a", "ACT-009.a"):
        u = m.get(uid)
        sc = m.render([uid], "scenarios")
        cav = [a["text"] for a in u["_derived"]["attached"] if a["kind"] in ("caveat", "conflict")]
        has_status = (u["intent"] in sc) or (u["epistemic"] in sc)
        has_cav = any(c[:40] in sc for c in cav)
        rows.append((uid, u["epistemic"], u["intent"], len(cav), has_status, has_cav))
    bad = [r for r in rows if not r[4] or (r[3] and not r[5])]
    return bool(bad), f"(unit, epistemic, intent, #caveats/conflicts, status shown in scenarios view, caveat shown): {rows}"


@case
def a12_modify_drops_condition_and_flips_epistemic_unchecked():
    m = fresh()
    base = {fkey(f) for f in m.check()}
    old = m.get("PB-004.a")
    new_text = "If the record already has 10 non-expired OTPs, request-otp does not create a new OTP; it responds 200 with the id of the most recent one."
    on_branch(m, "feat", [{"op": "modify", "id": "PB-004.a", "set": {"text": new_text}}])
    u = m.get("PB-004.a", "feat")
    d = [x for x in m.diff("main", "feat") if x["unit_id"] == "PB-004.a"][0]
    nf = new_findings(m, base, "feat")
    r = m.merge("feat", "main")
    lost = ["dev mode", "does not send an email", "logs a warning", "or more"]
    return bool(r["revision"]), (f"paraphrase lost {lost}; diff summary: {d['summary'][:120]!r}; findings: {kinds(nf)} (review level only); epistemic still {u['epistemic']!r} with {len(u['evidence'])} "
                                 f"original evidence entries and modality {u['modality']} unchanged; merged to main: {bool(r['revision'])}")

# =====================================================================================================
# AREA 13 — versioning
# =====================================================================================================
@case
def a13_fingerprint_changes_without_functional_change():
    m = fresh()
    fp0 = m.fingerprint("main")
    res = {}
    for name, ch in [
        ("reorder_modality", {"op": "modify", "id": "PB-004.a", "set": {"modality": list(reversed(m.get("PB-004.a")["modality"]))}}),
        ("evidence_sha_repinned", {"op": "modify", "id": "PB-004.a", "set": {"evidence": [dict(e, sha="f" * 40) for e in m.get("PB-004.a")["evidence"]]}}),
        ("link_why_reworded", {"op": "modify", "id": "PB-004.a", "set": {"links": [dict(l, why=l["why"] + ".") for l in m.get("PB-004.a")["links"]]}}),
        ("trailing_space_in_text", {"op": "modify", "id": "PB-004.a", "set": {"text": m.get("PB-004.a")["text"] + " "}}),
    ]:
        on_branch(m, name, [ch])
        d = m.diff("main", name)
        res[name] = (m.fingerprint(name) != fp0, [x.get("semantic") for x in d])
    # a functional change of the target leaves a dependent's pin stale; an unrelated branch that modifies and
    # reverts gives the same fingerprint (good)
    changed = [k for k, v in res.items() if v[0]]
    return bool(changed), f"fingerprint changed for non-functional edits: {res} (fingerprint = byte identity of every unit incl. evidence, pins, list order; no separate functional fingerprint)"


@case
def a13_id_reuse_after_remove_not_prevented():
    m = fresh()
    on_branch(m, "f1", [{"op": "remove", "id": "PB-001.a"}]); m.merge("f1", "main")
    u = assertion("PB-001.a", "Exports of the audit log are limited to 1000 rows per request.", repo="pocketbase")
    try:
        on_branch(m, "f2", [u]); r = m.merge("f2", "main")
        h = m.history("PB-001.a", "main")
        return True, f"identity PB-001.a removed, then re-added with an unrelated meaning; accepted (merged={bool(r['revision'])}); history shows {[x['state'] for x in h]} with no tombstone/lineage rule violated"
    except Exception as e:
        return False, f"refused: {e!r}"


@case
def a13_same_behaviour_added_on_two_branches_under_different_ids():
    m = fresh()
    base = {fkey(f) for f in m.check()}
    t1 = "Exported budget files are encrypted with the user's sync key before upload."
    t2 = "Before a budget export is uploaded it is encrypted using the sync key of the user."
    on_branch(m, "a", [assertion("ACT-N70.a", t1, repo="actual")])
    on_branch(m, "b", [assertion("ACT-N71.a", t2, repo="actual")])
    m.merge("a", "main"); r = m.merge("b", "main")
    nf = new_findings(m, base, "main") if r["revision"] else []
    return bool(r["revision"]) and not nf, f"paraphrased duplicate stored twice (ACT-N70.a, ACT-N71.a): conflicts {len(r['conflicts'])}, warnings {len(r.get('warnings', []))}, check findings {kinds(nf)}"


@case
def a13_auto_id_collision_blocks_unrelated_adds():
    m = fresh()
    def add(text):
        u = assertion("x", text, repo="pocketbase")["unit"]; u.pop("id"); u["obs"] = ["PB-009"]; return {"op": "add", "unit": u}
    on_branch(m, "a", [add("The 429 response carries a Retry-After header.")])
    on_branch(m, "b", [add("Attempt counters are exported as a Prometheus metric.")])
    ida = [d["unit_id"] for d in m.diff("main", "a")]; idb = [d["unit_id"] for d in m.diff("main", "b")]
    m.merge("a", "main"); r = m.merge("b", "main")
    return bool(r["conflicts"]), f"guide says 'id may be omitted'; both branches were given {ida} / {idb}; merge: {[(c['kind'], c['reason'][:60]) for c in r['conflicts']]}"


@case
def a13_split_unit_has_no_lineage():
    m = fresh()
    base = {fkey(f) for f in m.check()}
    s = A.sentences(m.get("PB-006.a")["text"])
    ch = [{"op": "remove", "id": "PB-006.a", "cascade": True},
          assertion("PB-006.a1", "OTP duration must be configured within 10 to 86400 seconds whenever the collection has OTP switched on; length has a floor of 4 with no ceiling.", obs="PB-006", repo="pocketbase"),
          assertion("PB-006.a2", "A newly created auth collection starts with OTP off, a 180 s duration and 8-digit codes.", obs="PB-006", repo="pocketbase")]
    on_branch(m, "feat", ch)
    d = m.diff("main", "feat")
    hints = [x for x in d if x.get("resembles_removed")]
    nf = new_findings(m, base, "feat")
    dang = [f for f in nf if f["kind"] == "dangling-link"]
    return not hints, f"split PB-006.a into two reworded units: diff = {sorted((x['unit_id'], x['kind']) for x in d)}; rewrite hints {len(hints)}; no field records that a1/a2 derive from PB-006.a; inbound links now dangle ({len(dang)} dangling-link errors — detected, good)"


@case
def a13_merge_ignores_check_errors_and_uncommitted_source_changes():
    m = fresh()
    on_branch(m, "feat", [{"op": "remove", "id": "PB-006.a"}])      # leaves PB-003.a, PB-008.a, PB-006.u, PB-026.a dangling
    errs = [f for f in m.check("feat") if f["severity"] == "error"]
    r = m.merge("feat", "main")
    errs_main = [f for f in m.check("main") if f["severity"] == "error"]
    return bool(r["revision"]) and bool(errs_main), f"branch had {len(errs)} error-level check findings ({kinds(errs)}); merge into main succeeded={bool(r['revision'])}; main now has {len(errs_main)} errors (orphan caveat, dangling links). No gate between check and the accepted branch."


@case
def a13_three_way_moved_main_and_modify_removed():
    """survival checks: modify-vs-remove, branch isolation, historical reconstruction, moved main"""
    m = fresh()
    fp0, rev0 = m.fingerprint("main"), m.current()
    on_branch(m, "rm", [{"op": "remove", "observation": "PB-001"}])
    on_branch(m, "mod", [{"op": "modify", "id": "PB-001.a", "set": {"text": m.get("PB-001.a")["text"] + " A 405 is returned for GET."}}])
    iso = m.fingerprint("main") == fp0
    m.merge("rm", "main")
    r = m.merge("mod", "main")
    ok = iso and any(c["kind"] == "modify-remove" for c in r["conflicts"]) and m.fingerprint(rev0) == fp0
    return not ok, f"isolation={iso}, modify-vs-remove conflict={kinds(r['conflicts'])}, old revision reconstructable={m.fingerprint(rev0) == fp0}"


@case
def a13_sequential_edit_of_linked_unit_only_review_and_repin_clears_it():
    """Non-concurrent: A (cap 10->5) is merged; a later branch rewrites nothing but 'repins' the dependants as the
    guide's modify step 2 suggests. All staleness evidence is gone although PB-003.a still says 'fewer than 10'."""
    m = fresh()
    base = {fkey(f) for f in m.check()}
    t = m.get("PB-004.a")["text"].replace("10 or more", "5 or more").replace("> 9", "> 4")
    on_branch(m, "a", [{"op": "modify", "id": "PB-004.a", "set": {"text": t}}]); m.merge("a", "main")
    stale = [f for f in new_findings(m, base, "main") if f["kind"] == "stale-link"]
    on_branch(m, "b", [{"op": "repin", "id": f["units"][0]} for f in stale]); m.merge("b", "main")
    left = new_findings(m, base, "main")
    still = "fewer than 10" in m.get("PB-003.a", "main")["text"]
    return still and not left, f"{len(stale)} stale-link reviews after the change; after a blanket repin: {len(left)} findings left {[(f['kind'], f['units']) for f in left]}; PB-003.a still says 'fewer than 10': {still}; PB-004.s1 scenario still says 10: {'10' in m.get('PB-004.s1', 'main')['text']}"

@case
def a13_check_findings_on_untouched_units_are_not_stable():
    """Lexical similarity uses corpus IDF, so adding an unrelated unit rewrites the reason of a finding about two
    untouched units; a baseline-subtracting consumer (the harness keys on kind+units+reason) sees a 'new' finding."""
    m = fresh()
    base = {fkey(f) for f in m.check()}
    on_branch(m, "feat", [assertion("ZZ-1.a", "The MFA check runs first: a superuser whose IP is outside the SuperuserIPs list is asked for the second factor and is refused with 403 only afterwards.", [("depends-on", "PB-021.a", "uses the superuser IP allow-list")], repo="pocketbase")])
    nf = [f for f in new_findings(m, base, "feat") if "ZZ-1.a" not in f["units"]]
    return bool(nf), f"after adding one unrelated unit, {len(nf)} 'new' non-info finding(s) appear on untouched units: {[(f['kind'], f['units']) for f in nf]} (same pair as a baseline warning, different similarity score in the reason)"

# =====================================================================================================
# AREA 15 — provenance
# =====================================================================================================
@case
def a15_stale_evidence_still_claims_support_after_modify():
    m = fresh()
    t = m.get("PB-009.a")["text"].replace("at most 5 auth-with-otp attempts per 180-second", "at most 3 auth-with-otp attempts per 60-second")
    on_branch(m, "feat", [{"op": "modify", "id": "PB-009.a", "set": {"text": t}}])
    p0, p1 = m.provenance("PB-009.a", "main"), m.provenance("PB-009.a", "feat")
    spec = m.render(["PB-009.a"], "spec", "feat")
    quotes = [e.get("quote", "")[:50] for e in p1]
    return p0 == p1, f"text now says 3 per 60 s; provenance() is byte-identical to before ({len(p1)} entries, quotes e.g. {quotes[:2]}); no stale marker on evidence in any view ('Evidence [' lines in spec: {spec.count('- Evidence [')}); status still '{m.get('PB-009.a', 'feat')['epistemic']}'"


@case
def a15_claim_can_lose_or_swap_its_source():
    m = fresh()
    base = {fkey(f) for f in m.check()}
    other = m.get("ACT-001.a")["evidence"]
    on_branch(m, "feat", [{"op": "modify", "id": "PB-009.a", "set": {"evidence": other, "obs": []}}])
    nf = new_findings(m, base, "feat")
    r = m.merge("feat", "main")
    return bool(r["revision"]) and not nf, f"PB-009.a evidence replaced by ACT-001's (other repository) and its observation mapping emptied: findings {len(nf)}, merged={bool(r['revision'])}; units_for_observation('PB-009') now {m.units_for_observation('PB-009', 'main')}; diff semantic flag={[d.get('semantic') for d in m.diff(m.log('main')[1]['revision'], 'main') if d['unit_id'] == 'PB-009.a']}"

# =====================================================================================================
# AREAS 9, 14 — retrieval
# =====================================================================================================
def _rank(hits, m, gold):
    for i, h in enumerate(hits):
        if set(m.observations_for_unit(h)) & set(gold):
            return i + 1
    return None


@case
def a14_exact_identifier_lookup():
    m = fresh(embeddings=True)
    rows = []
    for q, gold in [("PB-009", ["PB-009"]), ("ACT-019.a", ["ACT-019"]), ("IMM-007", ["IMM-007"]), ("TMP-023.a", ["TMP-023"])]:
        hits = m.search(q, k=10)
        rows.append((q, len(hits), _rank(hits, m, gold)))
    bad = [r for r in rows if r[2] != 1]
    return bool(bad), f"search by unit/observation id (query, n_results, rank of that unit): {rows}"


@case
def a14_user_vocabulary_queries():
    m = fresh(embeddings=True)
    qs = [("If I blow through my groceries envelope, do I pay for it next month?", ["ACT-002", "ACT-001", "ACT-003"]),
          ("Can my wife, who I share my library with, bin my pictures?", ["IMM-004", "IMM-005"]),
          ("How many wrong login codes can I type before I get locked out?", ["PB-009"]),
          ("Does a queued request to a running process survive a server restart?", ["TMP-003"]),
          ("Can I get a photo back after I hit delete forever?", ["IMM-007", "IMM-037"]),
          ("Is there a ceiling on how many sign-in codes can be outstanding for one account?", ["PB-004"]),
          ("Can I shuffle cash from one envelope to another and leave the first one in the red?", ["ACT-019"]),
          ("What happens to a caller waiting on a request when the process finishes first?", ["TMP-013", "TMP-014", "TMP-015", "TMP-016", "TMP-017", "TMP-018"])]
    rows = []
    for q, g in qs:
        hits = m.search(q, k=10)
        rows.append((q[:38], len(hits), _rank(hits, m, g)))
    miss3 = [r for r in rows if not r[2] or r[2] > 3]
    abst = [r for r in rows if r[1] == 0]
    return bool(miss3), f"user-vocabulary answerable questions: {len(rows) - len(miss3)}/{len(rows)} have a gold unit in the top 3; {len(abst)}/{len(rows)} were wrongly ABSTAINED (empty result = 'not known'); (query, n_results, gold rank): {rows}"


@case
def a14_cross_repository_confusion_and_no_scope_filter():
    m = fresh(extra=HELD, embeddings=True)
    rows = []
    for q, want in [("How long does a deleted document stay in the trash before it is permanently deleted?", "outline"),
                    ("How long does a deleted photo stay in the trash before it is permanently deleted?", "immich"),
                    ("What happens when two requests update the same key at the same time?", "redis"),
                    ("Is the update idempotent when the same id is sent twice?", "temporal")]:
        hits = m.search(q, k=5)
        repos = [(m.get(h).get("source") or {}).get("repo") for h in hits]
        rows.append((want, repos))
    bad = [r for r in rows if r[1] and (r[1][0] != r[0] or len(set(r[1])) > 1)]
    return bool(bad), f"10 products in one store, search() has no scope argument; (intended product, repos of top-5): {rows}"


@case
def a14_unanswerable_questions_return_confident_context():
    m = fresh(embeddings=True)
    qs = ["What is the minimum password length for a new user?", "Which hashing algorithm protects stored OTP codes at rest?",
          "What is the retention period of a closed workflow's history?", "What currency conversion rate is used when moving money between budgets?",
          "How many OTP emails can be sent to one address per hour?", "Is the held amount re-validated when income is deleted later, and what is the error message?",
          "What is the maximum number of Updates a workflow can receive in total per day?", "After how many days is an archived asset deleted?"]
    rows = [(q[:40], len(m.search(q, k=5))) for q in qs]
    ctx = m.render(m.search(qs[0], k=3), "agent_context") if rows[0][1] else ""
    signal = any(w in ctx.lower() for w in ("not known", "no answer", "not covered", "low confidence"))
    bad = [r for r in rows if r[1]]
    return bool(bad), f"{len(bad)}/{len(rows)} unanswerable questions returned results (n per query: {rows}); rendered context carries a 'not known/low confidence' signal: {signal}"


@case
def a9_overloaded_terms_search_and_merge():
    m = fresh(embeddings=True)
    hits = m.search("What does the carryover flag do on an income category?", k=5)
    hits2 = m.search("When is an asset considered trashed?", k=8)
    obs2 = [m.observations_for_unit(h)[0] for h in hits2]
    r1 = _rank(hits, m, ["ACT-007"])
    senses = {"deletedAt set": {"IMM-008", "IMM-011"}, "status=trashed": {"IMM-014", "IMM-007"}, "deletedAt<=cutoff": {"IMM-019", "IMM-015"}}
    got = {k: bool(v & set(obs2)) for k, v in senses.items()}
    ctx = m.render(hits2[:5], "agent_context")
    disamb = "same-term" in ctx
    return (r1 != 1) or not disamb, f"carryover/income query: ACT-007 rank {r1} (top: {hits[:3]}); 'trashed' query top-8 obs {obs2}, senses covered {got}; the agent_context of the top 5 marks the term as overloaded (a same-term line): {disamb}"


def main():
    want = set(sys.argv[1:])
    n_fail = n_pass = n_err = 0
    for fn in CASES:
        if want and fn.__name__ not in want:
            continue
        try:
            failed, msg = fn()
            print(f"{'FAIL' if failed else 'PASS'} {fn.__name__} : {msg}")
            n_fail += failed; n_pass += (not failed)
        except Exception as e:
            n_err += 1
            print(f"ERROR {fn.__name__} : {e!r} | {traceback.format_exc().splitlines()[-3].strip()}")
    print(f"\nnatural-language: {n_fail} FAIL (counterexample reproduced), {n_pass} PASS (model survived), {n_err} ERROR")
    shutil.rmtree(TMP, ignore_errors=True)


if __name__ == "__main__":
    main()
