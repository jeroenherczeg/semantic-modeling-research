"""Compile hand-written unit files (data/src/*.py or *.json) + the evidence envelopes into data/discovery.json.

  .venv/bin/python models/structured/build.py            # build all
  .venv/bin/python models/structured/build.py actual     # validate only one source file (no output written)
  .venv/bin/python models/structured/build.py --source observations/<repo>/observations.jsonl \
        --out models/structured/data/<repo>.json path/to/<repo>.py   # another repository (.py or .json units)

What is mechanical here (not hand-encoded): the evidence envelope of every observation (id, repo, sha, epistemic,
intent, researcher, evidence[]) is copied from observations/_combined/discovery.jsonl; and for every observation
whose `uncertainty` / `conflicts` envelope text is non-empty and for which no hand-written caveat of that aspect
exists, a caveat unit <OBS>.unc / <OBS>.conf is generated carrying that text VERBATIM (auto=true).
The observation's `claim`, `detail` and `hard_to_model` are NOT copied anywhere.
"""
import importlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "data", "src"))
import schema  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
SOURCE = os.path.join(ROOT, "observations", "_combined", "discovery.jsonl")
REPOS = ["actual", "pocketbase", "temporal", "immich"]
ALL_SIDES = {}
OBS_REF = re.compile(r"\b([A-Z]{2,5}-\d{3})\b")


def load_units(repo):
    """repo = module name in data/src, or a path to a .py (same helpers) or .json (list of unit dicts) file."""
    import _dsl
    _dsl.UNITS.clear()
    _dsl.SIDES.clear()
    if repo.endswith(".json"):
        with open(repo) as fh:
            data = json.load(fh)
        return [dict(u) for u in (data["units"] if isinstance(data, dict) else data)]
    if repo.endswith(".py"):
        sys.path.insert(0, os.path.dirname(os.path.abspath(repo)))
        repo = os.path.splitext(os.path.basename(repo))[0]
    if repo in sys.modules:
        del sys.modules[repo]
    importlib.import_module(repo)
    ALL_SIDES.update({k: list(v) for k, v in _dsl.SIDES.items()})
    return [dict(u) for u in _dsl.UNITS]


def envelopes(source=None):
    out = {}
    with open(source or SOURCE) as fh:
        for line in fh:
            if line.strip():
                o = json.loads(line)
                out[o["id"]] = o
    return out


def finish(units, env):
    """Validate, inherit ep/intent, add auto caveats. Returns (units, problems)."""
    problems, seen, bad = [], set(), set()
    by_obs = {}
    for u in units:
        try:
            schema.validate(u)
        except Exception as ex:  # noqa: BLE001
            problems.append(f"{u.get('id')}: {ex}")
            bad.add(id(u))
            continue
        if len(u.get("label", "")) > 70:
            problems.append(f"{u['id']}: label longer than 70 chars")
        if u["id"] in seen:
            problems.append(f"duplicate unit id {u['id']}")
        seen.add(u["id"])
        for o in u["obs"]:
            if o not in env:
                problems.append(f"{u['id']}: unknown observation {o}")
            by_obs.setdefault(o, []).append(u)
        home = env.get(u["id"].split(".")[0])
        if home:
            u.setdefault("ep", home["epistemic"])
            u.setdefault("intent", home["intent"])
            for i in u.get("ev", []):
                if i >= len(home["evidence"]):
                    problems.append(f"{u['id']}: ev index {i} out of range")
    auto = []
    for oid, o in env.items():
        mine = by_obs.get(oid, [])
        if not mine:
            continue
        about = [u["id"] for u in mine if u["kind"] != "caveat" and u["id"].startswith(oid + ".")]
        for field, aspect, suffix in (("uncertainty", "uncertainty", "unc"), ("conflicts", "source_conflict", "conf")):
            text = (o.get(field) or "").strip()
            if not text:
                continue
            hand = [u for u in mine if u["kind"] == "caveat" and u["aspect"] == aspect
                    and u["id"].startswith(oid + ".")]
            if hand:
                continue
            c = {"id": f"{oid}.{suffix}", "kind": "caveat", "obs": [oid], "aspect": aspect, "text": text,
                 "about": about, "auto": True, "ep": o["epistemic"], "intent": o["intent"]}
            if aspect == "source_conflict" and oid in ALL_SIDES:
                c["sides"] = ALL_SIDES[oid]
            refs = sorted(set(OBS_REF.findall(text)) - {oid})
            if refs:
                c["rel"] = [{"type": "see", "to": r} for r in refs if r in env]
            auto.append(schema.validate(c))
    units = [u for u in units if id(u) not in bad] + auto
    ids = {u["id"] for u in units}
    for u in units:
        for f in ("about", "of", "rules"):
            if f == "of" and u["kind"] != "example":
                continue
            for t in u.get(f, []) or []:
                if t not in ids:
                    problems.append(f"{u['id']}: {f} -> unknown unit {t}")
        for r in u.get("rel", []) or []:
            if r["to"] not in ids and r["to"] not in env:
                problems.append(f"{u['id']}: rel -> unknown {r['to']}")
    return units, problems


def stats(units):
    tot = dict(structure=0, literal=0, label=0, gloss=0, note=0, prose_atom=0, caveat_text=0)
    kinds, with_note, prose_units = {}, 0, 0
    for u in units:
        kinds[u["kind"]] = kinds.get(u["kind"], 0) + 1
        a = schema.account(u)
        for k, v in a.items():
            tot[k] += v
        if u["kind"] != "caveat" and (a["note"] or a["prose_atom"]):
            with_note += 1
    return {"units": len(units), "by_kind": kinds, "chars": tot, "behavioral_units_with_note_or_prose_atom": with_note}


def main(argv):
    args, source, out_path = [], None, None
    it = iter(argv[1:])
    for a in it:
        if a == "--source":
            source = next(it)
        elif a == "--out":
            out_path = next(it)
        else:
            args.append(a)
    env = envelopes(source)
    only = args or None
    custom = bool(source or out_path)
    units = []
    for repo in (only or REPOS):
        units += load_units(repo)
    units, problems = finish(units, env)
    covered = {o for u in units for o in u["obs"]}
    wanted = [o for o in env if (not only) or custom or env[o]["repo"] in only]
    missing = [o for o in wanted if o not in covered]
    st = stats(units)
    print(json.dumps(st, indent=1))
    print(f"observations covered: {len(wanted) - len(missing)}/{len(wanted)}")
    if missing:
        print("MISSING:", " ".join(missing))
    for p in problems:
        print("PROBLEM:", p)
    if only and not out_path:
        return 1 if problems else 0
    if problems:
        print("not written (problems)")
        return 1
    observations = [{k: o[k] for k in ("id", "repo", "sha", "epistemic", "intent", "researcher", "evidence")}
                    for o in env.values() if o["id"] in covered]
    out = {"format": "structured-behavior/1", "observations": observations, "units": units}
    path = out_path or os.path.join(HERE, "data", "discovery.json")
    with open(path, "w") as f:
        json.dump(out, f, ensure_ascii=False, indent=None, separators=(",", ":"))
        f.write("\n")
    print("wrote", path, os.path.getsize(path), "bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
