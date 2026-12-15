#!/usr/bin/env python3
"""Lint a glossary set (experiments/controlled-language/FORMAT.md section 4, rules/terminology.md).

Usage:
  glossary_lint.py <set-dir>                 validate files and compare hashes with VERSION.json
  glossary_lint.py <set-dir> --write-version [--label discovery-v1]
                                             validate, then (re)write VERSION.json
  glossary_lint.py <set-dir> --observations <file.jsonl>
                                             also check that every evidence id exists and has the same repo
  glossary_lint.py <set-dir> --stats         print counts as JSON

Exit status 0 = no errors (warnings allowed), 1 = errors. Standard library only.
"""
import argparse
import collections
import hashlib
import json
import os
import re
import sys

KINDS = {"actor", "permission", "entity", "attribute", "state", "setting", "constant",
         "quantity", "operation", "event", "outcome"}
STATUSES = {"approved", "ambiguous", "conflicting"}
AMBIGUITY = {"overloaded", "undetermined"}
REL_TYPES = {"synonym", "alias_of", "subtype_of", "related", "state_of", "distinct_from",
             "may_mean", "homonym", "conflicts_with"}
NOTE_REQUIRED = {"related", "distinct_from", "conflicts_with", "homonym"}
TERM_FIELDS = ["id", "name", "context", "kind", "definition", "aliases", "relations", "status",
               "evidence", "notes"]
ID_RE = re.compile(r"^([a-z][a-z0-9]*):([a-z][a-z0-9]*):([A-Z][A-Za-z0-9]*)$")
OBS_RE = re.compile(r"^[A-Z]+-\d{3}$")


def norm(surface):
    """Surface normalisation of rule R4.2."""
    return re.sub(r"[\s\-_]+", " ", surface.strip().lower())


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def lint_file(path, obs, err, warn, stats):
    fname = os.path.basename(path)

    def e(msg):
        err.append(f"{fname}: {msg}")

    def w(msg):
        warn.append(f"{fname}: {msg}")

    try:
        with open(path, encoding="utf-8") as f:
            doc = json.load(f)
    except (OSError, ValueError) as ex:
        e(f"cannot parse: {ex}")
        return
    if not isinstance(doc, dict):
        e("top level must be an object")
        return
    repo = doc.get("repo")
    if not isinstance(repo, str) or fname != f"{repo}.json":
        e(f"'repo' ({repo!r}) must equal the file name without .json")
    contexts = doc.get("contexts")
    terms = doc.get("terms")
    if not isinstance(contexts, list) or not isinstance(terms, list):
        e("'contexts' and 'terms' must be lists")
        return
    ctx_ids = set()
    for c in contexts:
        if not isinstance(c, dict) or not all(isinstance(c.get(k), str) and c.get(k) for k in ("id", "name", "description")):
            e(f"context needs non-empty id, name, description: {c!r}")
            continue
        if c["id"] in ctx_ids:
            e(f"duplicate context id {c['id']}")
        ctx_ids.add(c["id"])

    ids = {}
    for i, t in enumerate(terms):
        if not isinstance(t, dict):
            e(f"term #{i} is not an object")
            continue
        tid = t.get("id")
        for k in TERM_FIELDS:
            if k not in t:
                e(f"{tid}: missing field '{k}'")
        if not isinstance(tid, str) or not ID_RE.match(tid):
            e(f"term #{i}: bad id {tid!r} (want <repo>:<context>:<Name>)")
            continue
        if tid in ids:
            e(f"duplicate term id {tid}")
        ids[tid] = t
        r, c, _ = ID_RE.match(tid).groups()
        if r != repo:
            e(f"{tid}: repo part differs from file repo {repo}")
        if c != t.get("context"):
            e(f"{tid}: context part differs from 'context' {t.get('context')!r}")
        if c not in ctx_ids:
            e(f"{tid}: context {c!r} not declared")

    used_ctx = set()
    surfaces = collections.defaultdict(dict)  # context -> normalised surface -> term id
    for tid, t in ids.items():
        used_ctx.add(t.get("context"))
        kind, status = t.get("kind"), t.get("status")
        if kind not in KINDS:
            e(f"{tid}: unknown kind {kind!r}")
        if status not in STATUSES:
            e(f"{tid}: unknown status {status!r}")
        for k in ("name", "definition"):
            if not isinstance(t.get(k), str) or not t.get(k).strip():
                e(f"{tid}: '{k}' must be a non-empty string")
        if not isinstance(t.get("notes", ""), str):
            e(f"{tid}: 'notes' must be a string")
        if not isinstance(t.get("rev"), int) or t.get("rev", 0) < 1:
            e(f"{tid}: 'rev' must be an integer >= 1")
        aliases = t.get("aliases")
        if not isinstance(aliases, list) or not all(isinstance(a, str) and a.strip() for a in aliases):
            e(f"{tid}: 'aliases' must be a list of non-empty strings")
            aliases = []
        evidence = t.get("evidence")
        if not isinstance(evidence, list) or not all(isinstance(x, str) and OBS_RE.match(x) for x in evidence):
            e(f"{tid}: 'evidence' must be a list of observation ids")
            evidence = []
        if len(set(evidence)) != len(evidence):
            e(f"{tid}: duplicate evidence ids")
        if not evidence and "repo:" not in t.get("notes", "").lower():
            e(f"{tid}: no evidence and no 'repo: <path>' source in notes (R1.3)")
        if obs is not None:
            for x in evidence:
                if x not in obs:
                    e(f"{tid}: evidence {x} is not a known observation")
                elif obs[x] != repo:
                    e(f"{tid}: evidence {x} belongs to repo {obs[x]}")

        # surfaces: R4.2
        for s in [t.get("name", "")] + list(aliases):
            if not isinstance(s, str):
                continue
            n = norm(s)
            other = surfaces[t.get("context")].get(n)
            if other and other != tid:
                e(f"surface {s!r} belongs to both {other} and {tid} in context {t.get('context')}")
            surfaces[t.get("context")][n] = tid

        # relations
        rels = t.get("relations")
        if not isinstance(rels, list):
            e(f"{tid}: 'relations' must be a list")
            rels = []
        seen = set()
        for rel in rels:
            if not isinstance(rel, dict) or "type" not in rel or "to" not in rel:
                e(f"{tid}: relation needs 'type' and 'to': {rel!r}")
                continue
            rt, to = rel["type"], rel["to"]
            if rt not in REL_TYPES:
                e(f"{tid}: unknown relation type {rt!r}")
            if to not in ids:
                e(f"{tid}: relation target {to!r} does not exist in this file")
            if to == tid:
                e(f"{tid}: relation to itself")
            if (rt, to) in seen:
                e(f"{tid}: duplicate relation {rt} -> {to}")
            seen.add((rt, to))
            if rt in NOTE_REQUIRED and not str(rel.get("note", "")).strip():
                w(f"{tid}: relation {rt} -> {to} has no note")
            if rt == "homonym" and to in ids:
                if ids[to].get("context") == t.get("context"):
                    e(f"{tid}: homonym target {to} is in the same context")
                mine = {norm(s) for s in [t.get('name', '')] + list(aliases)}
                theirs = {norm(s) for s in [ids[to].get('name', '')] + list(ids[to].get('aliases') or [])}
                shared_word = any(
                    o.get("status") == "ambiguous"
                    and {tid, to} <= {r.get("to") for r in o.get("relations") or [] if isinstance(r, dict) and r.get("type") == "may_mean"}
                    for o in ids.values())
                if not mine & theirs and not shared_word:
                    w(f"{tid}: homonym of {to} but they share no surface and no disambiguation entry")
            if rt == "may_mean" and status != "ambiguous":
                e(f"{tid}: may_mean is only allowed on ambiguous terms")
            stats["relations"][rt] += 1

        # status-specific
        if status == "ambiguous":
            amb = t.get("ambiguity")
            if amb not in AMBIGUITY:
                e(f"{tid}: ambiguous term needs 'ambiguity' in {sorted(AMBIGUITY)}")
            if amb == "overloaded" and sum(1 for r in rels if isinstance(r, dict) and r.get("type") == "may_mean") < 2:
                e(f"{tid}: overloaded term needs at least two may_mean relations")
        elif "ambiguity" in t:
            e(f"{tid}: 'ambiguity' only allowed when status is ambiguous")
        if status == "conflicting":
            if not ("A:" in t.get("definition", "") and "B:" in t.get("definition", "")):
                w(f"{tid}: conflicting term should quote both definitions as 'A: ... B: ...'")
            if not t.get("notes", "").strip() and not any(isinstance(r, dict) and r.get("type") == "conflicts_with" for r in rels):
                e(f"{tid}: conflicting term needs sources in notes or a conflicts_with relation")
        overloaded = status == "ambiguous" and t.get("ambiguity") == "overloaded"
        if kind in ("setting", "constant") and not overloaded:
            v = t.get("value")
            if not isinstance(v, dict) or not isinstance(v.get("unit"), str) or not v["unit"]:
                e(f"{tid}: {kind} needs 'value' with a 'unit' (R5.1)")
            elif v["unit"] == "unknown" and status != "ambiguous":
                e(f"{tid}: unit unknown requires status ambiguous (R5.1)")

        stats["terms"][repo] += 1
        stats["kinds"][kind] += 1
        stats["status"][status] += 1
        if status == "ambiguous":
            stats["ambiguity"][t.get("ambiguity")] += 1
        stats["aliases"][repo] += len(aliases)
    for c in ctx_ids - used_ctx:
        w(f"context {c} has no terms")
    stats["contexts"][repo] = len(ctx_ids)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("set_dir")
    ap.add_argument("--write-version", action="store_true")
    ap.add_argument("--label", default=None)
    ap.add_argument("--observations", default=None)
    ap.add_argument("--stats", action="store_true")
    a = ap.parse_args()

    obs = None
    if a.observations:
        obs = {}
        with open(a.observations, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    o = json.loads(line)
                    obs[o["id"]] = o["repo"]

    files = sorted(f for f in os.listdir(a.set_dir) if f.endswith(".json") and f != "VERSION.json")
    err, warn = [], []
    stats = {k: collections.Counter() for k in ("terms", "kinds", "status", "ambiguity", "aliases", "relations", "contexts")}
    if not files:
        err.append("no glossary files found")
    for f in files:
        lint_file(os.path.join(a.set_dir, f), obs, err, warn, stats)

    hashes = {f: sha256(os.path.join(a.set_dir, f)) for f in files}
    vpath = os.path.join(a.set_dir, "VERSION.json")
    if a.write_version:
        if err:
            print("not writing VERSION.json: errors present", file=sys.stderr)
        else:
            label = a.label
            if label is None and os.path.exists(vpath):
                with open(vpath, encoding="utf-8") as f:
                    label = json.load(f).get("version")
            with open(vpath, "w", encoding="utf-8") as f:
                json.dump({"version": label or "unlabelled", "sha256": hashes}, f, indent=1, sort_keys=True)
                f.write("\n")
            print(f"wrote {vpath}")
    else:
        try:
            with open(vpath, encoding="utf-8") as f:
                v = json.load(f)
            if not isinstance(v.get("version"), str) or not isinstance(v.get("sha256"), dict):
                err.append("VERSION.json: needs 'version' (string) and 'sha256' (object)")
            else:
                for f_, h in hashes.items():
                    if v["sha256"].get(f_) != h:
                        err.append(f"VERSION.json: hash mismatch for {f_} (recomputed {h})")
                for f_ in v["sha256"]:
                    if f_ not in hashes:
                        err.append(f"VERSION.json: lists {f_}, which is not in the set")
        except (OSError, ValueError) as ex:
            err.append(f"VERSION.json: {ex}")

    for m in warn:
        print("WARN ", m)
    for m in err:
        print("ERROR", m)
    if a.stats:
        print(json.dumps({k: dict(sorted(v.items())) for k, v in stats.items()}, indent=1))
    print(f"{len(files)} files, {sum(stats['terms'].values())} terms, {len(err)} errors, {len(warn)} warnings")
    return 1 if err else 0


if __name__ == "__main__":
    sys.exit(main())
