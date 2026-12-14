#!/usr/bin/env python3
"""Turn an encoder's flat edits.json {eid: [native changes]} into the per-scenario files the harness reads."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
model = sys.argv[1]
d = ROOT / "evaluations/encoded" / model
ed = json.loads((d / "edits.json").read_text())
mp = json.loads((ROOT / "evaluations/private/edit_map.json").read_text())
flat = lambda eids: [c for e in eids for c in ed.get(e, [])]
missing = [e for grp in list(mp["scenarios"].values()) for b in grp.values() for e in b if e not in ed] + [e for v in mp["contradictions"].values() for e in v if e not in ed]
sc = {sid: {b: flat(eids) for b, eids in br.items()} for sid, br in mp["scenarios"].items() if all(e in ed for eids in br.values() for e in eids)}
co = {cid: flat(eids) for cid, eids in mp["contradictions"].items() if all(e in ed for e in eids)}
ev = {repo: flat(eids) for repo, eids in mp["evolution"].items()}
(d / "change_scenarios.json").write_text(json.dumps(sc)); (d / "seeded_contradictions.json").write_text(json.dumps(co)); (d / "evolution_changes.json").write_text(json.dumps(ev))
print(model, "scenarios", len(sc), "contradictions", len(co), "missing edits", len(missing))
