"""The 8 required demonstrations, end to end, on a fresh store.  Run from the workspace root:

    .venv/bin/python models/structured/demo.py
"""
import json
import os
import shutil
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from adapter import Model  # noqa: E402
import checks  # noqa: E402

DATA = os.path.join(HERE, "data", "discovery.json")


def h(n, title):
    print(f"\n{'=' * 100}\n{n}. {title}\n{'=' * 100}")


def show(obj):
    print(json.dumps(obj, indent=1, ensure_ascii=False))


def main():
    work = tempfile.mkdtemp(prefix="b2-demo-")
    try:
        m = Model(work)

        h(1, "STORE A BEHAVIOR")
        t = time.time()
        rev = m.load(DATA)
        print(f"loaded {len(m.unit_ids())} units from {os.path.getsize(DATA)} bytes in {time.time() - t:.3f}s -> revision {rev}")
        m.apply({"op": "observe", "observation": {
            "id": "DEMO-001", "repo": "demo", "sha": "0" * 40, "epistemic": "explicit", "intent": "intended",
            "researcher": "demo", "evidence": [{"path": "docs/x.md", "lines": "1-1", "kind": "doc",
                                               "quote": "Accounts are locked after 3 failed logins within 10 minutes."}]}})
        ids = m.apply({"ops": [
            {"op": "add", "unit": {"id": "DEMO-001.max", "kind": "term", "obs": ["DEMO-001"],
                                   "name": "const.login.max_failures", "role": "constant", "type": "int", "default": 3}},
            {"op": "add", "unit": {"id": "DEMO-001.win", "kind": "term", "obs": ["DEMO-001"],
                                   "name": "const.login.window", "role": "constant", "type": "duration", "unit": "min",
                                   "default": 10}},
            {"op": "add", "unit": {"id": "DEMO-001.1", "kind": "rule", "obs": ["DEMO-001"], "on": "http:POST /login",
                                   "if": ["login.failures_in_window >= const.login.max_failures"],
                                   "then": [{"do": "set", "target": "account.locked", "value": "true"},
                                            {"do": "respond", "status": 423}]}}]})
        rev2 = m.commit("add DEMO-001 (account lock)")
        print("added units", ids, "-> revision", rev2)

        h(2, "RETRIEVE IT EXACTLY")
        show(m.get("DEMO-001.1"))
        print("provenance:", m.provenance("DEMO-001.1"))
        print("units_for_observation('PB-009'):", m.units_for_observation("PB-009"))
        print("\nget('PB-009.2') (stored unit + derived _caveats join):")
        show(m.get("PB-009.2"))
        print("\nexact structural queries (code, not text search):")
        print(" rules_on('http:POST /trash/empty'):", m.rules_on("http:POST /trash/empty"))
        print(" guarded_by('config.trash.') (incl. through defs):")
        for g in m.guarded_by("config.trash."):
            print("   ", g["unit_id"], "| via:", g["via"] or "direct")
        print(" transitions('asset.status', from_state='trashed'):")
        for tr in m.transitions("asset.status", "trashed"):
            print("   ", tr["unit_id"], tr["from"], "->", tr["to"], "on", tr["on"], "| mod", tr["mod"])
        print(" transitions out of 'deleted':",
              [(tr["unit_id"], tr["to"], tr["mod"]) for tr in m.transitions("asset.status", "deleted") if tr["from"] != ["*"]])
        print(" overloaded names (first 6):", dict(list(m.overloaded().items())[:6]))

        h(3, "RETRIEVE RELATED BEHAVIORS")
        q = "how many wrong OTP codes can be tried before the user is blocked"
        hits = m.search(q, k=5)
        print("search:", q, "->", hits)
        print("search (no answer expected): 'kubernetes pod autoscaling threshold' ->",
              m.search("kubernetes pod autoscaling threshold"))
        for r in m.related("PB-009.2", k=8):
            print("  related:", r["unit_id"], "|", r["relation"], "|", r["why"])

        h(4, "RECONSTRUCT A READABLE SPECIFICATION")
        print(m.render(m.units_for_observation("PB-009") + m.units_for_observation("IMM-015"), "spec"))

        h(5, "GENERATE ACCEPTANCE SCENARIOS")
        print(m.render(["PB-001.1", "PB-001.2", "ACT-018.1", "ACT-018.e1", "ACT-018.e2", "PB-007.6", "IMM-007.3"],
                       "scenarios"))
        print("boundary cases generated from a comparison against a declared constant (DEMO-001.1):")
        for b in m.boundary_cases("DEMO-001.1"):
            print("   ", b["lhs"], "=", b["value"], "-> condition", b["atom"], "is", b["condition_holds"])
        print("examples checked against evaluable defs/rules:", checks.example_coverage(m._view()))

        h(6, "EXPRESS CONDITIONAL RULES (decision table + completeness)")
        for row in m.table("tmp.abort_matrix"):
            print("  ", row["unit_id"], "| IF", " AND ".join(row["if"]), "| THEN", "; ".join(row["then"])[:120])
        gaps = m.table_gaps("tmp.abort_matrix")
        print("dimensions:", {k: len(v) for k, v in gaps["dimensions"].items()}, "rows:", gaps["rows"])
        print("uncovered cells:", len(gaps["uncovered"]), gaps["uncovered"][:6])
        print("cells matched by more than one row:", len(gaps["multiply_covered"]))

        h(7, "RECORD UNCERTAINTY")
        print(m.render([u for u in m.units_for_observation("PB-010")], "agent_context"))
        print(m.render(m.units_for_observation("PB-011"), "spec"))
        st = m.stats()
        print("epistemic status is per unit; uncertainty prose is stored as caveat units:",
              {"caveat_units": st["caveat_units"], "caveat_text_chars": st["chars"]["caveat_text"]})

        h(8, "VERSION AND MODIFY A BEHAVIOR")
        base = m.current()
        fp_base = m.fingerprint()
        m.branch("lower-otp-limit")
        m.checkout("lower-otp-limit")
        m.apply({"op": "modify", "id": "PB-009.max", "set": {"default": 3}})
        r_a = m.commit("OTP attempts 5 -> 3", {"git": "example-commit-link"})
        print("branch lower-otp-limit:", r_a, "diff vs main:")
        show(m.diff("main", "lower-otp-limit"))
        print("branch isolation: main still has default", m.get("PB-009.max", ref="main")["default"],
              "| branch has", m.get("PB-009.max")["default"])
        m.checkout("main")
        m.branch("longer-window")
        m.checkout("longer-window")
        m.apply({"op": "modify", "id": "PB-009.win", "set": {"default": 300}})
        m.commit("OTP attempt window 180s -> 300s")
        m.checkout("main")
        print("merge lower-otp-limit ->", m.merge("lower-otp-limit"))
        print("merge longer-window   ->", m.merge("longer-window"), "(different units, no conflict)")
        print("historical reconstruction: fingerprint(base) unchanged:", m.fingerprint(base) == fp_base,
              "| PB-009.max at base:", m.get("PB-009.max", ref=base)["default"], "| now:", m.get("PB-009.max")["default"])

        print("\n-- same field changed on two branches -> structural conflict")
        m.branch("a"); m.branch("b")
        m.checkout("a"); m.apply({"op": "modify", "id": "IMM-015.days", "set": {"default": 60}}); m.commit("60 days")
        m.checkout("b"); m.apply({"op": "modify", "id": "IMM-015.days", "set": {"default": 7}}); m.commit("7 days")
        m.checkout("main")
        print("merge a ->", m.merge("a")["revision"] is not None)
        print("merge b ->", m.merge("b"))

        print("\n-- changes to DIFFERENT units that contradict -> semantic conflict found by check() on the merge result")
        m.apply({"ops": [
            {"op": "add", "unit": {"id": "DEMO-001.2", "kind": "rule", "obs": ["DEMO-001"], "on": "http:POST /login",
                                   "if": ["not user.exists"], "then": [{"do": "respond", "status": 401}]}},
            {"op": "add", "unit": {"id": "DEMO-001.3", "kind": "rule", "obs": ["DEMO-001"], "on": "http:POST /login",
                                   "if": ["user.exists", "not password.matches"],
                                   "then": [{"do": "respond", "status": 401}]}}]})
        m.commit("login failures")
        m.branch("c"); m.branch("d")
        m.checkout("c")
        m.apply({"op": "modify", "id": "DEMO-001.2", "set": {"then": [{"do": "respond", "status": 404}]}})
        m.commit("unknown user -> 404")
        m.checkout("d")
        m.apply({"op": "add", "unit": {"id": "DEMO-001.4", "kind": "constraint", "obs": ["DEMO-001"],
                                       "form": "equivalence", "cases": ["not user.exists", "not password.matches"],
                                       "observable": ["status"], "rules": ["DEMO-001.2", "DEMO-001.3"]}})
        m.commit("pin non-disclosure of account existence")
        m.checkout("main")
        print("check(c):", len(m.check("c")), "findings; check(d):", len(m.check("d")), "findings (each branch alone is consistent)")
        print("merge c ->", m.merge("c")["revision"] is not None)
        print("merge d ->", m.merge("d"))

        print("\n-- consistency check on a seeded contradiction")
        m.branch("seed"); m.checkout("seed")
        m.apply({"op": "add", "unit": {"id": "IMM-900.1", "kind": "rule", "obs": ["IMM-007"],
                                       "on": "http:POST /trash/restore", "if": ["asset.status == 'deleted'"],
                                       "then": [{"do": "set", "target": "asset.status", "value": "'active'"}]}})
        m.apply({"op": "add", "unit": {"id": "IMM-900.2", "kind": "term", "obs": ["IMM-015"], "name": "config.trash.days",
                                       "role": "config", "type": "int", "unit": "d", "default": 14}})
        for f in m.check():
            print("  ", f["kind"], f["units"], "|", f["reason"])
        print("\nbaseline check() on main:", len(m.check("main")), "findings")
        print("\nstats:")
        show(m.stats("main"))
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
