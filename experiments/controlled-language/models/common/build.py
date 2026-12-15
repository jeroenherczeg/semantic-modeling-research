#!/usr/bin/env python3
"""Convert normalized controlled-language statements into the natural-language engine's unit format (JSONL).

One unit per statement (id = sid). Nothing is authored here: every stored value is copied from the
statement, its observation record, the source observation (evidence, repo, sha) or the glossary.

usage: build.py --variant B|C|D --set discovery|heldout [--team A]
                [--in-dir DIR] [--observations FILE] [--glossary-dir DIR] [--repos a,b] [--out FILE]
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

EXP = Path(__file__).resolve().parents[2]
ROOT = EXP.parents[1]
VARIANT_DIR = {"B": "syntax-only", "C": "ubiquitous-language", "D": "typed-extensions"}
STATEMENT_FILE = {"B": "statements.jsonl", "C": "statements_C.jsonl", "D": "statements_D.jsonl"}
DISCOVERY_REPOS = ["actual", "pocketbase", "temporal", "immich"]
# statement modality -> the engine's modality vocabulary, only where the meaning is the same
ENGINE_MODALITY = {"MUST": "must", "MUST NOT": "must-not", "MAY": "may", "NOT GUARANTEED": "not-guaranteed",
                   "DEFINITION": "is-defined-as", "UNKNOWN": "unknown"}
EXPAND_MAPPINGS = ("exact", "alias", "subtype")
SOURCE_NOTE_FIELDS = ("uncertainty_notes", "source_conflict", "rationale", "examples")   # verbatim source text
CORE = {"sid", "obs_id", "repo", "text", "epistemic", "intent", "relations", "terms", "typed"}


def die(msg):
    sys.exit(f"build.py: ERROR: {msg}")


def jl(p):
    return [json.loads(l) for l in Path(p).read_text(encoding="utf-8").splitlines() if l.strip()]


def as_list(v):
    return [] if v is None else ([v] if isinstance(v, str) else list(v))


def defaults(set_, team):
    if set_ == "discovery":
        return (EXP / "normalized" / "discovery" / team, ROOT / "observations" / "_combined" / "discovery.jsonl",
                EXP / "glossary" / "discovery")
    return (EXP / "normalized" / "heldout", ROOT / "observations" / "_heldout" / "sample.jsonl",
            EXP / "glossary" / "heldout")


def build(variant, set_, team="A", in_dir=None, observations=None, glossary_dir=None, repos=None, out=None,
          strict_coverage=True):
    d_in, d_obs, d_gl = defaults(set_, team)
    in_dir, observations, glossary_dir = Path(in_dir or d_in), Path(observations or d_obs), Path(glossary_dir or d_gl)
    fname = STATEMENT_FILE[variant]
    if not in_dir.is_dir():
        die(f"input directory does not exist: {in_dir}")
    if not repos:
        repos = sorted(p.name for p in in_dir.iterdir() if p.is_dir() and (p / "observations.jsonl").exists())
        if set_ == "discovery":
            repos = [r for r in DISCOVERY_REPOS if r in repos] + [r for r in repos if r not in DISCOVERY_REPOS]
            missing_repos = [r for r in DISCOVERY_REPOS if r not in repos]
            if missing_repos:
                die(f"discovery repos without observations.jsonl under {in_dir}: {missing_repos}")
    if not repos:
        die(f"no repository folders with observations.jsonl under {in_dir}")
    missing = [str(in_dir / r / f) for r in repos for f in (fname, "observations.jsonl") if not (in_dir / r / f).exists()]
    if missing:
        die(f"variant {variant} needs these input files, which do not exist:\n  " + "\n  ".join(missing))
    if not observations.exists():
        die(f"source observations not found: {observations}")
    source = {o["id"]: o for o in jl(observations)}

    glossary, gl_version = {}, None
    if variant in ("C", "D"):
        gmiss = [str(glossary_dir / f"{r}.json") for r in repos if not (glossary_dir / f"{r}.json").exists()]
        if gmiss:
            die("glossary files missing:\n  " + "\n  ".join(gmiss))
        for r in repos:
            for t in json.loads((glossary_dir / f"{r}.json").read_text(encoding="utf-8"))["terms"]:
                glossary[t["id"]] = t
        vf = glossary_dir / "VERSION.json"
        if vf.exists():
            gl_version = json.loads(vf.read_text(encoding="utf-8")).get("version")

    units, problems, stats = [], [], dict(statements=0, observations=0, relations=0, relations_to_units=0,
                                           relations_to_non_units=0, residual_observations=0, terms=0,
                                           terms_in_glossary=0, terms_expanded=0, typed_assertions=0,
                                           statements_with_typed=0)
    all_sids = set()
    per_repo = {}
    for r in repos:
        per_repo[r] = (jl(in_dir / r / fname), {o["obs_id"]: o for o in jl(in_dir / r / "observations.jsonl")})
        all_sids |= {s["sid"] for s in per_repo[r][0]}
    for r in repos:
        stmts, orec = per_repo[r]
        stats["observations"] += len(orec)
        first_of_obs = {}
        for s in stmts:
            first_of_obs.setdefault(s["obs_id"], s["sid"])
        for o in orec:
            if o not in first_of_obs and orec[o].get("n_statements"):
                problems.append(f"{o}: observation record says {orec[o]['n_statements']} statements, none found in {fname}")
        for s in stmts:
            sid, obs_id = s["sid"], s["obs_id"]
            src = source.get(obs_id)
            if src is None:
                problems.append(f"{sid}: observation {obs_id} not in {observations.name}")
                src = {}
            rec = orec.get(obs_id)
            if rec is None:
                problems.append(f"{sid}: no observation record for {obs_id}")
                rec = {}
            epi = s.get("epistemic")
            cl = {k: v for k, v in s.items() if k not in CORE}       # everything else, verbatim
            cl["relations"] = s.get("relations") or []
            if variant == "B":      # the normalizer's own concept ids: stored, never rendered or searched
                cl["local_terms"] = s.get("terms") or []
            links = []
            for rel in cl["relations"]:
                stats["relations"] += 1
                if rel.get("to") in all_sids:
                    stats["relations_to_units"] += 1
                    links.append({"rel": rel.get("type"), "to": rel["to"], "why": rel.get("note") or ""})
                else:       # points at an observation id or outside the set: kept in cl.relations, no engine link
                    stats["relations_to_non_units"] += 1
            notes = []
            for f in SOURCE_NOTE_FIELDS:
                notes += [str(x) for x in as_list(s.get(f))]
            if first_of_obs.get(obs_id) == sid:
                notes += [x if isinstance(x, str) else json.dumps(x, ensure_ascii=False) for x in rec.get("residual") or []]
            u = {
                "id": sid, "kind": "question" if epi == "unknown" else "assertion",
                "title": "", "text": s["text"],
                "epistemic": epi, "intent": s.get("intent"),
                "modality": [ENGINE_MODALITY[s["modality"]]] if s.get("modality") in ENGINE_MODALITY else [],
                "obs": [obs_id],
                "links": links, "notes": notes,
                "evidence": [dict(e, repo=src.get("repo"), sha=src.get("sha")) for e in src.get("evidence") or []],
                "source": {"repo": s.get("repo") or src.get("repo"), "sha": src.get("sha"), "variant": variant,
                           "set": set_, "team": team},
                "cl": cl,
                "cl_obs": {k: v for k, v in rec.items() if k != "obs_id"},
            }
            if variant in ("C", "D"):
                terms, expansion = [], []
                low = s["text"].lower()
                for t in s.get("terms") or []:
                    stats["terms"] += 1
                    e = dict(t)
                    g = glossary.get(t.get("concept"))
                    if g:
                        stats["terms_in_glossary"] += 1
                        for k in ("name", "context", "kind", "definition", "aliases", "status"):
                            e[k] = g.get(k)
                        if t.get("mapping") in EXPAND_MAPPINGS:
                            stats["terms_expanded"] += 1
                            for w in [g.get("name")] + list(g.get("aliases") or []):
                                if w and w.lower() not in low and w not in expansion:
                                    expansion.append(w)
                    elif t.get("mapping") != "unmapped" and not str(t.get("concept", "")).startswith("new:"):
                        problems.append(f"{sid}: term concept {t.get('concept')!r} not in glossary")
                    terms.append(e)
                u["terms"] = terms
                u["search_expansion"] = expansion
                cl.setdefault("glossary_version", gl_version)
            if variant == "D":
                u["typed"] = list(s.get("typed") or [])
                stats["typed_assertions"] += len(u["typed"])
                stats["statements_with_typed"] += bool(u["typed"])
            units.append(u)
        stats["residual_observations"] += sum(1 for o in orec.values() if o.get("residual"))
    stats["statements"] = len(units)
    if len({u["id"] for u in units}) != len(units):
        die("duplicate statement ids")
    covered = {u["obs"][0] for u in units}
    not_covered = sorted(set(source) - covered)
    stats["source_observations"] = len(source)
    stats["source_observations_without_statements"] = not_covered
    out = Path(out) if out else EXP / "models" / VARIANT_DIR[variant] / "data" / f"{set_}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    body = "".join(json.dumps(u, ensure_ascii=False, sort_keys=True) + "\n" for u in units)
    out.write_text(body, encoding="utf-8")
    stats.update(variant=variant, set=set_, team=team, repos=repos, out=str(out), bytes=len(body.encode()),
                 sha256=hashlib.sha256(body.encode()).hexdigest(), glossary_version=gl_version,
                 problems=problems)
    out.with_suffix(".build.json").write_text(json.dumps(stats, indent=1))
    return stats


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", required=True, choices=["B", "C", "D"])
    ap.add_argument("--set", required=True, choices=["discovery", "heldout"])
    ap.add_argument("--team", default="A")
    ap.add_argument("--in-dir")
    ap.add_argument("--observations")
    ap.add_argument("--glossary-dir")
    ap.add_argument("--repos", help="comma separated; default: every sub-folder with observations.jsonl")
    ap.add_argument("--out")
    a = ap.parse_args()
    st = build(a.variant, a.set, a.team, a.in_dir, a.observations, a.glossary_dir,
               a.repos.split(",") if a.repos else None, a.out)
    print(json.dumps(st, indent=1))
    if st["problems"]:
        print(f"build.py: {len(st['problems'])} problem(s) recorded in the .build.json", file=sys.stderr)
