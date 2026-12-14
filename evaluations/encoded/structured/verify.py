"""Mechanical verification of edits.json against models/structured (run: .venv/bin/python evaluations/encoded/structured/verify.py).

For every edit: fresh Model in a temp dir, load the base data file of its dataset, branch, apply every change, commit,
require diff(main, branch) to be non-empty. Also records (informational) new check() findings and the free-text
(note / gloss / prose atom / caveat text / rel.why) strings the edit introduces. Writes verify_report.json.
"""
import collections, json, os, shutil, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "models", "structured"))
from adapter import Model  # noqa: E402
import schema, xl  # noqa: E402

BASE = {"discovery": os.path.join(ROOT, "models/structured/data/discovery.json"),
        "evolution-actual": os.path.join(HERE, "evolution/actual/before.json"),
        "evolution-pocketbase": os.path.join(HERE, "evolution/pocketbase/before.json")}


def free_text(u):
    out = set()
    for f in ("note", "gloss", "text"):
        if u.get(f): out.add((f, u[f]))
    for r in u.get("rel", []) or []:
        if r.get("why"): out.add(("rel.why", r["why"]))
    effs = list(u.get("then", []) or []) + ([u["effect"]] if isinstance(u.get("effect"), dict) else [])
    for e in effs:
        if e.get("note"): out.add(("effect.note", e["note"]))
    for where, e in schema.unit_exprs(u):
        if schema.is_boolean_field(u["kind"], where):
            for a in xl.prose_atoms(e): out.add(("prose_atom", a))
    return out


def main():
    edits = {}
    for line in open(os.path.join(ROOT, "evaluations/blind/edits.jsonl")):
        e = json.loads(line); edits[e["eid"]] = e
    enc = json.load(open(os.path.join(HERE, "edits.json")))
    rep, ok = {}, 0
    for eid in sorted(edits):
        ed = edits[eid]
        if eid not in enc:
            rep[eid] = {"status": "not_encoded"}; continue
        tmp = tempfile.mkdtemp(prefix="verify_")
        try:
            m = Model(tmp)
            m.load(BASE[ed["dataset"]])
            before = {json.dumps(f, sort_keys=True) for f in m.check()}
            ft_before = set().union(*[free_text(m.get(u)) for u in m.unit_ids()])
            m.branch("edit"); m.checkout("edit")
            for c in enc[eid]:
                m.apply(c)
            m.commit(f"{eid} {ed['op']} {ed['obs_id']}")
            d = m.diff("main", "edit")
            assert d, "empty diff"
            new = [f for f in m.check() if json.dumps(f, sort_keys=True) not in before]
            ft_after = set().union(*[free_text(m.get(u)) for u in m.unit_ids()])
            rep[eid] = {"status": "ok", "dataset": ed["dataset"], "op": ed["op"], "obs_id": ed["obs_id"],
                        "changes": len(enc[eid]), "ops": dict(collections.Counter(c["op"] for c in enc[eid])),
                        "diff": dict(collections.Counter(x["kind"] for x in d)),
                        "new_check_findings": new,
                        "new_free_text": sorted([list(x) for x in ft_after - ft_before])}
            ok += 1
            m.close()
        except Exception as ex:  # noqa: BLE001
            rep[eid] = {"status": "failed", "error": f"{type(ex).__name__}: {ex}"}
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    json.dump(rep, open(os.path.join(HERE, "verify_report.json"), "w"), ensure_ascii=False, indent=1)
    st = collections.Counter(r["status"] for r in rep.values())
    n = [r["changes"] for r in rep.values() if r["status"] == "ok"]
    print(dict(st), "| changes total", sum(n), "mean %.2f" % (sum(n) / len(n)),
          "| edits with new free text:", sum(1 for r in rep.values() if r.get("new_free_text")),
          "| edits with new check findings:", sum(1 for r in rep.values() if r.get("new_check_findings")))
    for eid, r in rep.items():
        if r["status"] != "ok": print(eid, r)
    return 0 if st.get("ok") == len(edits) else 1


if __name__ == "__main__":
    sys.exit(main())
