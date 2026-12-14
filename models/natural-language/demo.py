"""The 8 required demonstrations, end to end. Run from the workspace root:
   .venv/bin/python models/natural-language/demo.py
Uses a throw-away store; prints what the adapter returns (truncated for the screen only)."""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from adapter import Model  # noqa: E402

DATA = os.path.join(HERE, "data", "discovery.jsonl")


def head(n, title):
    print(f"\n{'=' * 78}\n{n}. {title}\n{'=' * 78}")


def clip(s, n=300):
    s = str(s)
    return s if len(s) <= n else s[:n] + " …"


def main():
    m = Model(tempfile.mkdtemp(prefix="nl-demo-"))

    head(1, "store a behavior")
    rev0 = m.load(DATA)
    print(f"loaded {DATA}\n  revision {rev0}\n  stats    {m.stats()}")
    ids = m.apply({"op": "add", "unit": {
        "id": "DEMO-001.a", "kind": "assertion",
        "title": "Demo: a trashed asset keeps its album membership",
        "text": "Trashing an asset must not remove its album membership row; only access through the album is suspended while the asset is trashed.",
        "modality": ["must-not"], "epistemic": "inferred", "intent": "unclear", "obs": ["DEMO-001"],
        "source": {"repo": "immich", "researcher": "demo"},
        "links": [{"rel": "refines", "to": "IMM-029.a", "why": "spells out the last sentence of IMM-029"}],
        "evidence": [{"path": "demo", "lines": "1-1", "kind": "comment", "quote": "demo unit, not from a source", "sha": "0" * 40}]}})
    rev1 = m.commit("demo: add DEMO-001.a")
    print(f"added {ids} -> revision {rev1}")

    head(2, "retrieve it exactly")
    u = m.get("PB-009.a")
    print("get('PB-009.a') stored fields:", sorted(k for k in u if k != "_derived"))
    print("  text      :", u["text"])
    print("  modality  :", u["modality"], "| epistemic:", u["epistemic"], "| intent:", u["intent"])
    print("  notes     :", clip(u["notes"], 200))
    print("  attached  :", [(a["unit_id"], a["kind"]) for a in u["_derived"]["attached"]])
    print("units_for_observation('PB-009') :", m.units_for_observation("PB-009"))
    print("observations_for_unit('PB-009.c'):", m.observations_for_unit("PB-009.c"))
    print("provenance('PB-009.a')[0]        :", m.provenance("PB-009.a")[0])
    print("provenance('PB-009.u') inherits  :", {e.get("inherited_from") for e in m.provenance("PB-009.c")})
    print("search('how many wrong OTP guesses are allowed') ->", m.search("how many wrong OTP guesses are allowed", 5))
    print("search('how is the Kubernetes deployment autoscaled') ->", m.search("how is the Kubernetes deployment autoscaled", 5), "(abstains)")
    print("dense ranker active:", m.embeddings)

    head(3, "retrieve related behaviors")
    for r in m.related("PB-009.a", 9):
        print(f"  {r['unit_id']:12s} {r['relation']:20s} {clip(r['why'], 90)}")

    head(4, "reconstruct a readable specification")
    spec = m.render(["IMM-015.a", "IMM-016.a", "IMM-017.a", "IMM-036.q"], "spec")
    print(clip(spec, 2600))

    head(5, "generate acceptance scenarios")
    print(m.render(["PB-004.a", "IMM-016.a"], "scenarios"))
    print("-- a unit with no authored scenario falls back to a checklist of its own sentences --")
    print(clip(m.render(["TMP-021.a"], "scenarios"), 900))

    head(6, "express conditional rules")
    u = m.get("TMP-016.a")
    print("TMP-016 (a state x cause decision table) is stored as prose plus tags:")
    print("  modality:", u["modality"])
    for i, s in enumerate(u["_derived"]["sentences"], 1):
        print(f"  s{i}: {clip(s, 230)}")
    print("  detail notes:", len(u["notes"]), "lines, e.g.", clip(u["notes"][:2], 220))
    print("conditions are not machine-evaluable; what code can do is find them:")
    print("  lexical markers in the text:", u["_derived"]["modality_markers"])
    print("  exceptions linked to PB-003:", [(r["unit_id"], r["relation"]) for r in m.related("PB-003.a", 20) if "exception" in r["relation"]])

    head(7, "record uncertainty")
    print("open question :", clip(m.get("PB-011.q")["text"], 200))
    print("caveat        :", clip(m.get("ACT-003.u")["text"], 200))
    print("source conflict:", clip(m.get("TMP-015.c")["text"], 200))
    print(clip(m.render(["ACT-003.a", "PB-011.q"], "agent_context"), 1500))
    kinds = {}
    for f in m.check():
        kinds[(f["kind"], f["severity"])] = kinds.get((f["kind"], f["severity"]), 0) + 1
    print("check() on main:", kinds)

    head(8, "version and modify a behavior")
    m.branch("proposal/otp-limit")
    m.checkout("proposal/otp-limit")
    old = m.get("PB-009.a")["text"]
    m.apply({"op": "modify", "id": "PB-009.a", "set": {"text": old.replace("at most 5 auth-with-otp attempts", "at most 3 auth-with-otp attempts")}})
    rev2 = m.commit("lower the OTP attempt limit from 5 to 3", meta={"git": "example-commit-sha"})
    print("branch proposal/otp-limit ->", rev2)
    for d in m.diff("main", "proposal/otp-limit"):
        print("  diff:", d["unit_id"], d["kind"], "|", d["summary"])
    print("  main still says      :", clip(m.get("PB-009.a", ref="main")["text"], 90))
    print("  the branch says      :", clip(m.get("PB-009.a")["text"], 90))
    stale = [f for f in m.check() if f["kind"] == "stale-link"]
    print(f"  check() on the branch lists {len(stale)} units written against the old sentence:", sorted({f['units'][0] for f in stale}))
    # a second proposal changes a DIFFERENT unit that depends on the same rule
    m.branch("proposal/otp-docs", "main")
    m.checkout("proposal/otp-docs")
    q = m.get("PB-037.q")["text"]
    m.apply({"op": "modify", "id": "PB-037.q", "set": {"text": q.replace("5-per-180 s OTP attempt limit", "5-per-180 s OTP attempt limit (now documented in the changelog)")}})
    m.commit("note documentation of the 5-per-180 s limit")
    print("  merge proposal/otp-limit ->", {k: v for k, v in m.merge("proposal/otp-limit", "main").items() if k != "warnings"})
    res = m.merge("proposal/otp-docs", "main")
    print("  merge proposal/otp-docs  -> revision", res["revision"])
    for c in res["conflicts"]:
        print("    conflict:", c["units"], c["kind"], "|", clip(c["reason"], 230))
    print("  fingerprint(rev at load) :", m.fingerprint(rev0))
    print("  fingerprint(main now)    :", m.fingerprint("main"))
    print("  historical text at rev0  :", clip(m.get("PB-009.a", ref=rev0)["text"], 90))
    print("  history('PB-009.a')      :", [(h["revision"][:8], h["message"][:40]) for h in m.history("PB-009.a", "main")])
    print("\nDEMO OK")


if __name__ == "__main__":
    main()
