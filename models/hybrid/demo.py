"""The 8 required demonstrations, end to end, on the encoded discovery dataset.
Run from the workspace root:  .venv/bin/python models/hybrid/demo.py"""
import json, os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from adapter import Model  # noqa: E402

DATA = os.path.join(HERE, "data", "discovery.json")


def head(n, title):
    print(f"\n{'=' * 100}\n{n}. {title}\n{'=' * 100}")


def main():
    work = tempfile.mkdtemp(prefix="hybrid-demo-")
    m = Model(work)

    head(1, "store a behavior")
    rev0 = m.load(DATA)
    print(f"loaded {len(m.unit_ids())} statements from 153 observations -> revision {rev0}, fingerprint {m.fingerprint()[:16]}")
    new = m.apply({"op": "add",
                   "data": {"obs": "DEMO-001", "repo": "pocketbase", "kind": "limit", "modality": "at-most",
                            "text": "At most 3 password-reset emails are sent per record per hour; further requests answer 204 without sending.",
                            "trigger": "request password reset", "conditions": ["3 emails already sent to the record within the hour"],
                            "about": [{"entity": "pocketbase:email_enumeration", "role": "reads"}, {"entity": "pocketbase:record_password", "role": "limits"}],
                            "facts": [{"subject": "pocketbase:record_password", "attr": "max_reset_emails_per_hour", "op": "=", "value": 3}]},
                   "observation": {"repo": "pocketbase", "sha": "0" * 40, "researcher": "demo", "epistemic": "inferred", "intent": "unclear",
                                   "uncertainty": "Invented for the demonstration; not from the repository.",
                                   "evidence": [{"path": "demo.md", "lines": "1-1", "kind": "doc", "quote": "demo"}]}})
    rev1 = m.commit("demo: add DEMO-001")
    print(f"added unit {new} -> revision {rev1}")

    head(2, "retrieve it exactly")
    got = m.get("PB-009.1")
    print(json.dumps({k: got[k] for k in ("id", "obs", "text", "kind", "modality", "epistemic", "intent", "trigger", "conditions", "facts")}, indent=1))
    print("units of PB-009:", m.units_for_observation("PB-009"), "| observation of PB-009.2:", m.observations_for_unit("PB-009.2"))
    print("provenance (first of %d):" % len(m.provenance("PB-009.1")), json.dumps(m.provenance("PB-009.1")[0]))
    print("free-text search 'how many wrong one-time codes before lockout':", m.search("how many wrong one-time codes before lockout", 5))

    head(3, "retrieve related behaviors")
    for r in m.related("PB-009.1", 8):
        print(f"  {r['unit_id']:10s} {r['relation']:16s} [{r['source']}] {r['why']}")

    head(4, "reconstruct a readable specification")
    ids = m.units_for_observation("IMM-015") + m.units_for_observation("IMM-016") + m.units_for_observation("IMM-017")
    print(m.render(ids, "spec"))

    head(5, "generate acceptance scenarios")
    print(m.render(["ACT-018.1", "ACT-021.1", "IMM-011.1", "IMM-036.1", "ACT-011.2"], "scenarios"))

    head(6, "express conditional rules")
    s = m.get("TMP-013.2")
    print("text      :", s["text"])
    print("conditions:", s["conditions"])
    print("facts     :", [(f["attr"], f["qualifier"], f["op"], f["value"]) for f in s["facts"]])
    print("exceptions to PB-003.1 (typed links):", [(r["unit_id"], r["relation"]) for r in m.related("PB-003.1", 10) if r["relation"] in ("has-exception", "exception-of")])
    print("governed-by settings of IMM-016.1   :", [a["entity"] for a in m.get("IMM-016.1")["about"] if a["role"] == "governed-by"])

    head(7, "record uncertainty")
    s = m.get("ACT-005.2")
    print("ACT-005.2 epistemic/intent:", s["epistemic"], "/", s["intent"])
    print("observation uncertainty   :", s["source"]["uncertainty"][:230], "...")
    print("open question IMM-036.1   :", m.get("IMM-036.1")["kind"], m.get("IMM-036.1")["modality"], "-", m.get("IMM-036.1")["text"][:110], "...")
    print("source conflict (TMP-015) :", m.get("TMP-015.1")["source"]["conflicts"][:200], "...")
    kinds = {}
    for f in m.check():
        kinds[f["kind"]] = kinds.get(f["kind"], 0) + 1
    print("check() on main           :", kinds)
    print(m.render(["PB-011.1"], "agent_context"))

    head(8, "version and modify a behavior")
    m.branch("raise-otp-limit"); m.branch("docs-fix")
    m.checkout("raise-otp-limit")
    old = m.get("PB-009.1")
    m.apply({"op": "modify", "id": "PB-009.1", "data": {
        "text": old["text"].replace("at most 5 auth-with-otp attempts per 180-second", "at most 3 auth-with-otp attempts per 60-second"),
        "conditions": ["more than 3 attempts in the 60-second window for (auth record, client IP)"],
        "facts": [{**f, "value": {"max_attempts": "3", "window": "60"}.get(f["attr"], f["value"])} for f in old["facts"]]}})
    rev_a = m.commit("PB-009: 3 attempts per 60 s", meta={"git": "abc1234"})
    print("branch raise-otp-limit ->", rev_a)
    for d in m.diff("main", "raise-otp-limit"):
        print("  diff:", d["unit_id"], d["kind"], "|", d["summary"][:260])
    print("main still says:", [f["value"] for f in m.get("PB-009.1", ref="main")["facts"]][:2], "| branch says:", [f["value"] for f in m.get("PB-009.1")["facts"]][:2])
    m.checkout("docs-fix")
    o = m.get("PB-037.1")
    m.apply({"op": "modify", "id": "PB-037.1", "data": {"text": o["text"].replace("the 5-per-180 s OTP attempt limit", "the 5-per-180 s OTP attempt limit (now documented in the changelog)")}})
    m.apply({"op": "modify", "id": "PB-030.2", "data": {"text": m.get("PB-030.2")["text"].replace("file 180 s", "file 120 s")}})
    m.commit("docs-fix")
    m.checkout("main")
    r1 = m.merge("raise-otp-limit", "main")
    print("merge raise-otp-limit -> main:", r1["revision"], "conflicts:", r1["conflicts"])
    r2 = m.merge("docs-fix", "main")
    print("merge docs-fix -> main: revision", r2["revision"])
    for c in r2["conflicts"]:
        print("  CONFLICT across different units:", c["kind"], c["units"], "-", c["reason"])
    print("history reconstruction: fingerprint(rev0) unchanged:", m.fingerprint(rev0)[:16], "| units at rev0:", len(m.unit_ids(rev0)),
          "| PB-009.1 at rev1 still has 5:", "at most 5" in m.get("PB-009.1", ref=rev1)["text"], "| now:", "at most 3" in m.get("PB-009.1")["text"])
    print("log of main:", [(r["id"], r["message"], r["meta"]) for r in m.log("main")])
    shutil.rmtree(work, ignore_errors=True)
    print("\nDEMO OK")


if __name__ == "__main__":
    main()
