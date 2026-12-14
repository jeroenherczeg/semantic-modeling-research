"""Verification + measurements for part_A.json (structured model, held-out sample A)."""
import collections, json, os, statistics, sys, tempfile
ROOT = os.path.dirname(os.path.abspath(__file__))
for _ in range(4):
    ROOT = os.path.dirname(ROOT)
sys.path.insert(0, os.path.join(ROOT, "models", "structured"))
import adapter, schema, xl  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
PART = os.path.join(HERE, "part_A.json")
obs_ids = [json.loads(l)["id"] for l in open(os.path.join(ROOT, "observations", "_heldout", "sample_A.jsonl")) if l.strip()]
data = json.load(open(PART))
res = {"observations_expected": len(obs_ids)}
with tempfile.TemporaryDirectory() as tmp:
    m = adapter.Model(tmp)
    m.load(PART)
    per, bad = {}, []
    for o in obs_ids:
        ids = m.units_for_observation(o)
        per[o] = ids
        if not ids:
            bad.append((o, "no units")); continue
        for view in ("spec", "scenarios"):
            try:
                t = m.render(ids, view)
                if not isinstance(t, str) or not t.strip():
                    bad.append((o, view + " empty"))
            except Exception as ex:  # noqa: BLE001
                bad.append((o, f"{view}: {ex!r}"))
    findings = m.check()
    voc = m.vocabulary()
    st = m.stats()
    m.close()
units = data["units"]
hand = [u for u in units if not u.get("auto")]
n_all = [len(v) for v in per.values()]
home = collections.Counter(u["id"].split(".")[0] for u in hand)
n_hand = [home.get(o, 0) for o in obs_ids]
tot = collections.Counter()
for u in units:
    for k, v in schema.account(u).items():
        tot[k] += v
free = sum(tot[k] for k in schema.ESCAPE_CLASSES)
allc = sum(tot.values())
beh_free = tot["note"] + tot["gloss"] + tot["prose_atom"]
beh_all = beh_free + tot["structure"] + tot["literal"]
declared = {xl.norm(u["name"]) for u in units if u["kind"] in ("term", "def")}
syms = set(voc["symbols"])
opaque = set()
for u in units:
    for _, e in schema.unit_exprs(u):
        opaque.update(xl.opaque_functions(e))
kinds = collections.Counter(u["kind"] for u in units)
forms = collections.Counter(u["form"] for u in units if u["kind"] == "constraint")
mods = collections.Counter(u.get("mod", "must") for u in units if u["kind"] in ("rule", "constraint"))
verbs = collections.Counter(e["do"] for u in units if u["kind"] == "rule" for e in u["then"])
neg = sum(1 for u in units if u["kind"] == "rule" for e in u["then"] if e.get("neg"))
envs = {o["id"]: o for o in data["observations"]}
ep_diff = sum(1 for u in hand if u.get("ep") != envs[u["id"].split(".")[0]]["epistemic"]
              or u.get("intent") != envs[u["id"].split(".")[0]]["intent"])
res.update({
    "load_ok": True, "observations_with_units": sum(1 for v in per.values() if v), "render_problems": bad,
    "units_total": len(units), "units_hand": len(hand), "units_auto_caveats": len(units) - len(hand),
    "units_per_obs_all": {"mean": round(statistics.mean(n_all), 2), "median": statistics.median(n_all), "min": min(n_all), "max": max(n_all)},
    "units_per_obs_hand": {"mean": round(statistics.mean(n_hand), 2), "median": statistics.median(n_hand), "min": min(n_hand), "max": max(n_hand)},
    "by_kind": dict(kinds), "constraint_forms": dict(forms), "modalities": dict(mods), "effect_verbs": dict(verbs),
    "negated_effects": neg, "chars": dict(tot),
    "free_text_share_all": round(free / allc, 4),
    "free_text_share_without_labels": round((free - tot["label"]) / (allc - tot["label"]), 4),
    "free_text_share_behavioral(note+gloss+prose_atom vs structure+literal)": round(beh_free / beh_all, 4),
    "behavioral_units_with_note_or_prose_atom": st.get("behavioral_units_with_note_or_prose", st),
    "distinct_symbols": len(syms), "symbols_declared_by_term_or_def": len(syms & declared),
    "symbols_undeclared": len(syms - declared), "symbols_used_once": sum(1 for s, n in voc["symbols"].items() if n == 1),
    "distinct_events": len(voc["events"]), "events_used_once": sum(1 for n in voc["events"].values() if n == 1),
    "distinct_opaque_functions": len(opaque), "opaque_functions": sorted(opaque), "groups": voc["groups"],
    "units_with_ep_or_intent_differing_from_observation": ep_diff,
    "check_findings": len(findings), "findings": findings,
})
print(json.dumps(res, indent=1, default=str))
ok = not bad and res["observations_with_units"] == len(obs_ids)
print("VERIFY", "OK" if ok else "FAILED")
sys.exit(0 if ok else 1)
