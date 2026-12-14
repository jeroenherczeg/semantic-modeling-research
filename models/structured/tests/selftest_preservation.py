"""SELF-TEST: mechanical proxies for information preservation and for how much of the structure code can use.

1. number recall: every numeric token in a source claim should appear in the spec rendering of that observation's
   HAND-encoded units (auto-copied caveat text is excluded, so this measures the encoding, not the copy).
2. quoted-string recall: same for 'single-quoted' strings of >= 8 chars in the claim (error messages, UI labels;
   the regex also catches a few quoted phrases that are not literals).
3. live constraints: how many constraint units the checker can actually evaluate against other units.
A token being present does not prove the fact is right; a token missing is a real loss candidate (listed).
Run:  .venv/bin/python models/structured/tests/selftest_preservation.py
"""
import json
import os
import re
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
from adapter import Model  # noqa: E402
import checks  # noqa: E402
import xl  # noqa: E402

SOURCE = os.path.join(os.path.dirname(os.path.dirname(ROOT)), "observations", "_combined", "discovery.jsonl")


def main():
    work = tempfile.mkdtemp(prefix="b2-pres-")
    m = Model(work)
    m.load(os.path.join(ROOT, "data", "discovery.json"))
    num_total = num_hit = q_total = q_hit = 0
    lost_n, lost_q = [], []
    for line in open(SOURCE):
        o = json.loads(line)
        ids = [i for i in m.units_for_observation(o["id"]) if not m.get(i).get("auto")]
        text = m.render(ids, "spec")
        for i in m.units_for_observation(o["id"]):          # hand-written `sides` live on the auto conflict caveat
            for sd in m.get(i).get("sides", []) or []:
                text += " " + json.dumps(sd, ensure_ascii=False)
        text_n = re.sub(r"\[[A-Z]+-\d+\.[^\]]*\]|## \S+", " ", text)
        claim = re.sub(r"\b[A-Z]{2,4}-\d{3}\b", " ", o["claim"])
        for n in set(re.findall(r"(?<![\w.])\d+(?:\.\d+)?(?![\w])", claim)):
            num_total += 1
            if re.search(r"(?<![\d.])" + re.escape(n) + r"(?!\d)", text_n):
                num_hit += 1
            else:
                lost_n.append((o["id"], n))
        for q in set(re.findall(r"(?<![A-Za-z])'([A-Za-z<*][^']{7,}?)'(?![A-Za-z])", claim)):
            q_total += 1
            if q in text or q.rstrip(".") in text:
                q_hit += 1
            else:
                lost_q.append((o["id"], q[:60]))
    v = m._view()
    live = {"equivalence": [0, 0], "absence": [0, 0], "ordering": [0, 0], "invariant": [0, 0], "idempotency": [0, 0]}
    env = checks.Env(v, {})
    for u in v.units.values():
        if u["kind"] != "constraint":
            continue
        f = u["form"]
        live[f][1] += 1
        if f == "equivalence":
            ok = len([r for r in u.get("rules", []) if r in v.units]) >= 2 and \
                any(a in ("status", "error", "message", "body") for a in u["observable"])
        elif f == "absence":
            ok = (u["of"] in ("guard", "effect") and bool(u.get("on")) and not xl.prose_atoms(u.get("expr", "x"))
                  and any(r.get("on") == u["on"] for r in v.units.values() if r["kind"] == "rule")) or u["of"] == "transition"
        elif f == "ordering":
            ok = len([i for i in u["seq"] if isinstance(i, str) and i in v.units and "seq" in v.units[i]]) >= 2
        elif f == "invariant":
            try:
                env.eval(u["holds"])
                ok = True
            except Exception:  # noqa: BLE001
                ok = any(u["id"] in e["of"] for e in v.units.values() if e["kind"] == "example")
        else:
            ok = False
        live[f][0] += bool(ok)
    print(f"number recall in hand-encoded units: {num_hit}/{num_total}")
    print(f"quoted-string recall in hand-encoded units: {q_hit}/{q_total}")
    print("numbers not found:", lost_n)
    print("quoted strings not found:", lost_q)
    print("constraints the checker can evaluate against other units (live/total):",
          {k: f"{a}/{b}" for k, (a, b) in live.items()})
    print("examples:", checks.example_coverage(v))
    m.close()
    shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
