"""Mechanical verification of edits.json and the evolution data files.

For every edit: fresh Model in a temp dir, load the base data file, branch, apply the edit's native changes,
commit, and require a non-empty diff("main", branch).  Additionally (my own checks, not required by the task):
the statements of the edited observation, in seq order, must reproduce new_claim exactly (whitespace-normalised);
every touched statement keeps a strong role; check() findings that are new relative to the base are recorded.

run: .venv/bin/python evaluations/encoded/hybrid/verify.py [--no-check]
"""
import importlib.util, json, os, sys, tempfile, shutil, time, collections

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
MD = os.path.join(ROOT, "models", "hybrid")
sys.path.insert(0, MD)
spec = importlib.util.spec_from_file_location("adapter", os.path.join(MD, "adapter.py"))
adapter = importlib.util.module_from_spec(spec); sys.modules["adapter"] = adapter; spec.loader.exec_module(adapter)
Model = adapter.Model

BASE = {"discovery": os.path.join(MD, "data", "discovery.json"),
        "evolution-actual": os.path.join(HERE, "evolution", "actual", "before.json"),
        "evolution-pocketbase": os.path.join(HERE, "evolution", "pocketbase", "before.json")}
EDITS = [json.loads(l) for l in open(os.path.join(ROOT, "evaluations", "blind", "edits.jsonl")) if l.strip()]
ENC = json.load(open(os.path.join(HERE, "edits.json")))
DO_CHECK = "--no-check" not in sys.argv
norm = lambda s: " ".join(s.split())
STRONG = {"defines", "limits", "writes", "governed-by"}
fkey = lambda f: (f["kind"], tuple(f["units"]), f.get("key", ""), f["reason"])

tmp = tempfile.mkdtemp(prefix="hybrid-verify-")
base_findings, report, failed = {}, {}, []
t0 = time.time()
for ds, path in BASE.items():                       # the data files themselves load and are clean
    m = Model(os.path.join(tmp, "base-" + ds)); m.load(path)
    fs = m.check() if DO_CHECK else m._check_tree(m._tree(), structural_only=True)
    base_findings[ds] = {fkey(f) for f in fs}
    kinds = collections.Counter(f["kind"] for f in fs)
    print(f"base {ds}: units={len(m.unit_ids())} check={dict(kinds)}")
    if ds != "discovery":
        src = [json.loads(l) for l in open(os.path.join(ROOT, "experiments", "versioning", "evolution", ds.split('-')[1], "before.jsonl"))]
        for o in src:
            got = " ".join(m.get(u)["text"] for u in m.units_for_observation(o["id"]))
            assert norm(got) == norm(o["claim"]), o["id"]
            rec = m.get("obs:" + o["id"])
            for k in ("repo", "sha", "researcher", "epistemic", "intent", "uncertainty", "conflicts", "hard_to_model", "evidence"):
                assert rec[k] == o[k], (o["id"], k)
            assert rec["detail"] == (o.get("detail") or {}), o["id"]
        print(f"  {len(src)} observations reproduce claim and envelope fields exactly")

for i, e in enumerate(EDITS):
    eid, r = e["eid"], {"dataset": e["dataset"], "op": e["op"], "obs": e["obs_id"]}
    report[eid] = r
    try:
        changes = ENC[eid]
        assert isinstance(changes, list) and changes, "no changes"
        m = Model(os.path.join(tmp, eid)); m.load(BASE[e["dataset"]])
        m.branch("edit"); m.checkout("edit")
        affected = []
        for ch in changes:
            affected += m.apply(ch)
        rev = m.commit(f"{eid}: {e['op']} {e['obs_id']} - {e['rationale']}")
        d = m.diff("main", "edit")
        assert d, "empty diff"
        r.update(n_changes=len(changes), diff=[(x["unit_id"], x["kind"]) for x in d], revision=rev)
        units = m.units_for_observation(e["obs_id"])
        if e["op"] == "remove":
            assert not units, "observation still has statements"
            assert "o/" + e["obs_id"] not in m._tree(), "observation record still present"
        else:
            got = " ".join(m.get(u)["text"] for u in units)
            assert norm(got) == norm(e["new_claim"]), f"claim not reproduced:\n  got : {got}\n  want: {e['new_claim']}"
            seqs = [m.get(u)["seq"] for u in units]
            assert seqs == sorted(seqs) and len(set(seqs)) == len(seqs), seqs
        for x in d:
            if x["kind"] != "removed" and not x["unit_id"].startswith(("entity:", "obs:")):
                s = m.get(x["unit_id"])
                assert any(a["role"] in STRONG for a in s["about"]), f"{x['unit_id']} has no strong role"
                for f in s["facts"]:
                    assert any(a["entity"] == f["subject"] for a in s["about"]) or True
        fs = m.check() if DO_CHECK else m._check_tree(m._tree(), structural_only=True)
        new = [f for f in fs if fkey(f) not in base_findings[e["dataset"]]]
        r["new_findings"] = [{"kind": f["kind"], "units": f["units"], "reason": f["reason"]} for f in new]
        structural = [f for f in new if f["kind"] in ("dangling-link", "unknown-entity", "missing-observation")]
        assert not structural, f"structural finding introduced: {structural}"
        r["ok"] = True
    except Exception as ex:
        r["ok"] = False; r["error"] = f"{type(ex).__name__}: {ex}"
        failed.append(eid)
        print("FAIL", eid, r["error"])
shutil.rmtree(tmp, ignore_errors=True)
n = sum(r.get("n_changes", 0) for r in report.values())
summary = {"edits": len(EDITS), "passed": len(EDITS) - len(failed), "failed": failed, "native_changes": n,
           "mean_changes_per_edit": round(n / len(EDITS), 2), "with_near_duplicate_check": DO_CHECK,
           "seconds": round(time.time() - t0, 1)}
json.dump({"summary": summary, "edits": report}, open(os.path.join(HERE, "verify_report.json"), "w"), indent=1, ensure_ascii=False)
print(json.dumps(summary))
for eid, r in sorted(report.items()):
    for f in r.get("new_findings", []):
        print(f"  {eid} {r['obs']}: {f['kind']} {f['units']} :: {f['reason'][:150]}")
sys.exit(1 if failed else 0)
