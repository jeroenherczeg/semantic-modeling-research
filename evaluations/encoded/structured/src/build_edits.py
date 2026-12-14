"""Turn src/edits_src.py into ../edits.json (native change lists), then report what check() says per edit.

Mechanical steps done here (all results are written out explicitly in edits.json; nothing is implicit at apply time):
 1. unit-id spelling for observations whose id schema.ID_RE rejects (h.mangle);
 2. ep / intent on added units whose id prefix is not their observation id (Model._inherit cannot find the envelope);
 3. reference repair after `remove`: other units' about / of / rules / rel entries naming a removed unit are dropped
    with a `modify`; an example or caveat left with an empty of / about is removed (ENCODING_GUIDE section 6 step 3).
"""
import copy, json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)
ROOT = os.path.abspath(os.path.join(OUT, "..", "..", ".."))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, "models", "structured"))
from h import mangle
from adapter import Model
import edits_src, schema

BASE = {"discovery": os.path.join(ROOT, "models/structured/data/discovery.json"),
        "evolution-actual": os.path.join(OUT, "evolution/actual/before.json"),
        "evolution-pocketbase": os.path.join(OUT, "evolution/pocketbase/before.json")}
EDITS = {}
for line in open(os.path.join(ROOT, "evaluations/blind/edits.jsonl")):
    e = json.loads(line); EDITS[e["eid"]] = e

def base_model(ds):
    m = Model(tempfile.mkdtemp(prefix="enc_")); m.load(BASE[ds]); return m

def finish(eid, changes):
    ed = EDITS[eid]
    changes = mangle(copy.deepcopy(changes))
    m = base_model(ed["dataset"])
    obs = {o["id"]: o for o in json.load(open(BASE[ed["dataset"]]))["observations"]}
    for c in changes:
        if c["op"] == "observe":
            obs[c["observation"]["id"]] = c["observation"]
    removed = set()
    for c in changes:
        if c["op"] == "add":
            u = c["unit"]; home = obs[u["obs"][0]]
            if u["id"].split(".")[0] != u["obs"][0]:
                u.setdefault("ep", home["epistemic"]); u.setdefault("intent", home["intent"])
        if c["op"] == "remove":
            removed.add(c["id"])
    if removed:
        touched = {c["id"]: c for c in changes if c["op"] == "modify"}
        for uid in m.unit_ids():
            if uid in removed:
                continue
            u = m.get(uid); st = {}
            for f in ("about", "of", "rules"):
                if isinstance(u.get(f), list) and any(t in removed for t in u[f]):
                    st[f] = [t for t in u[f] if t not in removed]
            if any(r["to"] in removed for r in u.get("rel", []) or []):
                st["rel"] = [r for r in u["rel"] if r["to"] not in removed]
            if u["kind"] == "constraint" and u.get("form") == "ordering" and any(t in removed for t in u.get("seq", [])):
                st["seq"] = [t for t in u["seq"] if t not in removed]
            if not st:
                continue
            if (u["kind"] == "example" and st.get("of") == []) or (u["kind"] == "caveat" and st.get("about") == []):
                changes.append({"op": "remove", "id": uid, "_auto": "reference repair"}); continue
            unset = [f for f, v in st.items() if v == [] and f in ("rel",)]
            st = {f: v for f, v in st.items() if f not in unset}
            if uid in touched:
                touched[uid].setdefault("set", {}).update(st)
                if unset: touched[uid]["unset"] = sorted(set(touched[uid].get("unset", []) + unset))
            else:
                c = {"op": "modify", "id": uid, "_auto": "reference repair"}
                if st: c["set"] = st
                if unset: c["unset"] = unset
                changes.append(c)
    return changes

def main():
    out, report = {}, {}
    for eid in sorted(EDITS):
        if eid not in edits_src.E:
            print("NOT ENCODED", eid); continue
        ch = finish(eid, edits_src.E[eid])
        for c in ch:
            if c["op"] == "add":
                assert len(c["unit"].get("label", "")) <= 70, (eid, c["unit"]["id"])
                for sy in schema.unit_symbols(schema.validate(dict(c["unit"]))):
                    assert sy.count(".") <= 3, (eid, c["unit"]["id"], sy)
            if c["op"] == "modify":
                assert len((c.get("set") or {}).get("label", "")) <= 70, (eid, c["id"])
        auto = sum(1 for c in ch if c.pop("_auto", None))
        out[eid] = ch
        # dry run + check
        m = base_model(EDITS[eid]["dataset"])
        base_find = {json.dumps(f, sort_keys=True) for f in m.check()}
        m.branch("edit"); m.checkout("edit")
        try:
            for c in ch: m.apply(c)
            m.commit(eid)
            new = [f for f in m.check() if json.dumps(f, sort_keys=True) not in base_find]
            report[eid] = {"n": len(ch), "auto_ref_repairs": auto, "diff": len(m.diff("main", "edit")),
                           "new_findings": new}
        except Exception as ex:  # noqa: BLE001
            report[eid] = {"n": len(ch), "error": f"{type(ex).__name__}: {ex}"}
    json.dump(out, open(os.path.join(OUT, "edits.json"), "w"), ensure_ascii=False, indent=1)
    for eid, r in report.items():
        if r.get("error") or r.get("new_findings"):
            print(eid, r.get("error") or "")
            for f in r.get("new_findings", []): print("    ", f["kind"], f["units"], "|", f["reason"][:230])
    print(len(out), "edits written;", sum(1 for r in report.values() if r.get("error")), "errors;",
          sum(r["n"] for r in report.values()), "changes")

if __name__ == "__main__":
    main()
