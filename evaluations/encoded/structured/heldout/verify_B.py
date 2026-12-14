"""Verification + measurements for the held-out sample B encoding (structured model, frozen).
Run from the workspace root: .venv/bin/python evaluations/encoded/structured/heldout/verify_B.py
"""
import collections, json, os, statistics, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
MODEL = os.path.join(ROOT, "models", "structured")
sys.path.insert(0, MODEL)
SRC = os.path.join(ROOT, "observations", "_heldout", "sample_B.jsonl")
PART = os.path.join(HERE, "part_B.json")

if "--build" in sys.argv:
    r = subprocess.run([sys.executable, os.path.join(MODEL, "build.py"), "--source", SRC, "--out", PART] +
                       [os.path.join(HERE, "src_B", f) for f in ("redis_B.py", "fastapi_B.py", "sentry_B.py")],
                       capture_output=True, text=True)
    print(r.stdout[-400:], r.stderr[-2000:])
    assert r.returncode == 0

import adapter, schema, xl  # noqa: E402

obs = [json.loads(l) for l in open(SRC) if l.strip()]
ids = [o["id"] for o in obs]
assert len(ids) == 45
with tempfile.TemporaryDirectory() as tmp:
    m = adapter.Model(tmp)
    m.load(PART)
    per_obs, per_obs_hand, bad = {}, {}, []
    for oid in ids:
        us = m.units_for_observation(oid)
        if not us:
            bad.append((oid, "no units"))
            continue
        per_obs[oid] = len(us)
        per_obs_hand[oid] = len([u for u in us if not m.get(u).get("auto")])
        for view in ("spec", "scenarios"):
            try:
                out = m.render(us, view)
                assert isinstance(out, str) and out.strip(), "empty"
            except Exception as ex:  # noqa: BLE001
                bad.append((oid, view, repr(ex)))
    findings = m.check()
    st = m.stats()
    voc = m.vocabulary()
    units = json.load(open(PART))["units"]
    assert sorted(u["id"] for u in units) == m.unit_ids()
    import checks
    cov = checks.example_coverage(m._view(None))
    # seeded-fault sanity: the checker must notice a wrong example expectation
    m.apply({"op": "modify", "id": "RED-002.e1", "set": {"expect": {"key.expired": True}}})
    seeded = [f for f in m.check() if "RED-002.e1" in f["units"]]

print("observations with >=1 unit:", len(per_obs), "/ 45; render/lookup problems:", bad)
print("units:", st["units"], "by kind:", st["by_kind"], "forms:", st["constraint_forms"])
hand = [u for u in units if not u.get("auto")]
print("hand-written units:", len(hand), "auto caveats:", len(units) - len(hand))
v = list(per_obs.values()); h = list(per_obs_hand.values())
print("units per observation (all, incl. shared + auto caveats): mean %.2f median %s min %d max %d" %
      (statistics.mean(v), statistics.median(v), min(v), max(v)))
print("hand units per observation: mean %.2f median %s min %d max %d" %
      (statistics.mean(h), statistics.median(h), min(h), max(h)))
by_repo = collections.defaultdict(list)
for o in obs:
    by_repo[o["repo"]].append(per_obs_hand[o["id"]])
print("hand units per obs by repo:", {r: round(statistics.mean(x), 2) for r, x in by_repo.items()})
c = st["chars"]
esc = sum(c[k] for k in schema.ESCAPE_CLASSES); allc = esc + c["structure"] + c["literal"]
print("chars:", c)
print("free-text share of stored unit chars: %.1f%% (excl. labels %.1f%%; behavioral units only %.1f%%)" %
      (100 * esc / allc, 100 * st["escape_share_chars_excl_labels"], 100 * st["escape_share_chars_behavioral_only"]))
hc = collections.Counter()
for u in hand:
    for k, n in schema.account(u).items():
        hc[k] += n
hesc = sum(hc[k] for k in schema.ESCAPE_CLASSES)
print("hand-written units only: free text %.1f%% of %d chars" % (100 * hesc / (hesc + hc["structure"] + hc["literal"]),
                                                               hesc + hc["structure"] + hc["literal"]))
print("behavioral units with note or prose atom: %d / %d" % (st["behavioral_units_with_note_or_prose_atom"], st["behavioral_units"]))
print({k: st[k] for k in st if k not in ("chars", "by_kind", "constraint_forms", "units")})

# vocabulary / invented identifiers
declared = set()
for u in units:
    if u["kind"] in ("term", "def"):
        declared.add(xl.norm(u["name"]))
syms = voc["symbols"]
opaque, whats, mods, prose = collections.Counter(), collections.Counter(), collections.Counter(), 0
for u in units:
    for where, e in schema.unit_exprs(u):
        for f in xl.opaque_functions(e):
            opaque[f] += 1
        if schema.is_boolean_field(u["kind"], where):
            prose += len(xl.prose_atoms(e))
    for e in u.get("then", []) or []:
        if e["do"] in ("create", "delete"):
            whats[e["what"]] += 1
    if u["kind"] in ("rule", "constraint"):
        mods[u.get("mod", "must")] += 1
disc = json.load(open(os.path.join(MODEL, "data", "discovery.json")))
dsyms, devents = set(), set()
for u in disc["units"]:
    dsyms.update(schema.unit_symbols(u))
    for ev in [u.get("on")] + [e["what"] for e in u.get("then", []) or [] if e["do"] == "emit"]:
        if ev:
            devents.add(ev)
print("distinct symbols:", len(syms), "| declared by a term/def:", len([s for s in syms if s in declared]),
      "| used by exactly one unit:", len([s for s, n in syms.items() if n == 1]),
      "| already in the discovery vocabulary:", len(set(syms) & dsyms))
print("distinct events (on + emit):", len(voc["events"]), "| used once:", len([e for e, n in voc["events"].items() if n == 1]),
      "| already in discovery:", len(set(voc["events"]) & devents))
print("distinct opaque functions:", len(opaque), sorted(opaque))
print("distinct create/delete entity ids:", len(whats), "| groups:", len(voc["groups"]), "| prose atoms:", prose)
print("invented identifiers total (symbols + events + opaque fns + entity ids + groups, minus reused):",
      len(set(syms) - dsyms) + len(set(voc["events"]) - devents) + len(opaque) + len(whats) + len(voc["groups"]))
print("modalities (rules+constraints):", dict(mods))
neg = sum(1 for u in units for e in (u.get("then") or []) if e.get("neg"))
print("negated effects:", neg, "| units whose ep differs from home obs:",
      sum(1 for u in units if u.get("ep") != {o["id"]: o["epistemic"] for o in obs}[u["id"].split(".")[0]]),
      "| intent differs:", sum(1 for u in units if u.get("intent") != {o["id"]: o["intent"] for o in obs}[u["id"].split(".")[0]]))
print("example coverage:", cov if not isinstance(cov, (list, dict)) or len(str(cov)) < 600 else str(cov)[:600])
print("seeded wrong example detected by check():", bool(seeded))
print("check() findings:", len(findings))
for f in findings:
    print("  ", f["kind"], f["units"], "-", f["reason"])
fails = [json.loads(l) for l in open(os.path.join(HERE, "failures_B.jsonl"))] if os.path.exists(os.path.join(HERE, "failures_B.jsonl")) else []
print("failures recorded:", len(fails), dict(collections.Counter(f["severity"] for f in fails)))
assert not bad
