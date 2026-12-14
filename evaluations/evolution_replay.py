#!/usr/bin/env python3
"""Phase 5 replay per model: main = encoded `before` (real upstream commit), branch = encoder's native changes for the
real upstream change, merge. Compares the model's own diff (lifted to observation level) with D1's expected_diff."""
import json, sys, tempfile, importlib.util, re
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
model = sys.argv[1]
d = ROOT / "models" / model
sys.path.insert(0, str(d))
spec = importlib.util.spec_from_file_location("adapter", d / "adapter.py"); mod = importlib.util.module_from_spec(spec)
sys.modules["adapter"] = mod; spec.loader.exec_module(mod)
enc = ROOT / "evaluations/encoded" / model
changes = json.loads((enc / "evolution_changes.json").read_text())
canon = lambda s: re.sub(r"[^A-Z0-9]", "", s.upper())   # ACT-E01 == ACTE-01 (one encoder had to respell ids)
out = {}
for repo in ("actual", "pocketbase"):
    exp = json.loads((ROOT / f"experiments/versioning/evolution/{repo}/expected_diff.json").read_text())
    before = next((enc / "evolution" / repo).glob("before.*"))
    m = mod.Model(tempfile.mkdtemp()); m.load(str(before))
    fp0, rev0 = m.fingerprint("main"), m.current()
    m.branch("change", "main"); m.checkout("change")
    errs = []
    for ch in changes[repo]:
        try: m.apply(ch)
        except Exception as e: errs.append(repr(e)[:200])
    m.commit("upstream change", {"git": exp["after_sha"]})
    diff = m.diff("main", "change")
    def obs_of(u, ref):
        try: o = m.observations_for_unit(u, ref=ref)
        except Exception: o = []
        return o or [u.split(".")[0]]
    kinds = {}
    for e in diff:
        for o in obs_of(e["unit_id"], "main" if e["kind"] == "removed" else "change"):
            kinds.setdefault(canon(o), set()).add(e["kind"])
    main_obs = {canon(o) for u in m.unit_ids("main") for o in obs_of(u, "main")}
    rep_added = {o for o in kinds if o not in main_obs}
    rep_changed = {o for o in kinds if o in main_obs}
    e_mod = {canon(x["id"]) for x in exp["modified"]}; e_add = {canon(x["id"]) for x in exp["added"]}
    e_unch = {canon(x["id"]) for x in exp["unchanged"]} | {canon(x["id"]) for x in exp.get("textually_different_functionally_unchanged", [])}
    res = m.merge("change", "main")
    out[repo] = dict(apply_errors=errs, unit_level_diff=len(diff),
        modified_found=[len(e_mod & rep_changed), len(e_mod)], added_found=[len(e_add & rep_added), len(e_add)],
        unchanged_reported_changed=sorted(e_unch & rep_changed), unexpected=sorted((rep_changed | rep_added) - e_mod - e_add - e_unch),
        merge_conflicts=len(res.get("conflicts") or []), merged=bool(res.get("revision")),
        main_equals_branch_after_merge=(m.fingerprint("main") == m.fingerprint("change")),
        before_reconstructable=(m.fingerprint(rev0) == fp0))
(ROOT / "results" / f"evolution_replay_{model}.json").write_text(json.dumps(out, indent=1))
print(model, json.dumps(out))
