#!/usr/bin/env python3
"""Validate the held-out conflict and glossary-change fixtures (stdlib only).

Run from anywhere:  .venv/bin/python experiments/controlled-language/private/fixtures/validate_cases_heldout.py
Exit code 0 = all checks pass.
"""
import collections
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[3]
SAMPLE = ROOT / "observations" / "_heldout" / "sample.jsonl"
CASES = HERE / "conflict_cases_heldout.jsonl"
GLOSS = HERE / "glossary_change_cases_heldout.jsonl"

REPOS = {"calcom": "CAL", "outline": "OUT", "medusa": "MED", "redis": "RED", "fastapi": "FA", "sentry": "SEN"}
OBS_ID_RE = re.compile(r"\b(?:CAL|OUT|MED|RED|FA|SEN)-X?\d{1,3}\b")
HINTS = ["contrary to", "instead of the current", "unlike the existing", "in contrast to the existing",
         "no longer", "as opposed to the current", "overrides the rule", "contradict"]
TYPE_GROUPS = {
    "negation": {"negation"},
    "numeric": {"numeric"},
    "temporal": {"temporal"},
    "authz_or_state": {"authorization", "state-lifecycle"},
}
MIN_TYPES = {"negation": 5, "numeric": 5, "temporal": 5, "authz_or_state": 4}

errors = []


def err(msg):
    errors.append(msg)


def load(path):
    rows = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as e:
            err(f"{path.name}:{n}: invalid JSON: {e}")
    return rows


obs = {o["id"]: o for o in load(SAMPLE)}
by_repo = collections.defaultdict(set)
for o in obs.values():
    by_repo[o["repo"]].add(o["id"])
if len(obs) != 90 or any(len(by_repo[r]) != 15 for r in REPOS):
    err(f"sample.jsonl: expected 90 observations, 15 per repo; got {len(obs)}")

# ---------------------------------------------------------------- conflict cases
cases = load(CASES)
REQUIRED = ["case_id", "repo", "shape", "changes", "label", "conflict_type", "terminology", "tags",
            "contradicts", "explanation", "verification", "synthetic"]
seen = set()
new_ids = set()
for c in cases:
    cid = c.get("case_id", "?")
    for k in REQUIRED:
        if k not in c:
            err(f"{cid}: missing field {k}")
    if errors and any(e.startswith(f"{cid}: missing") for e in errors):
        continue
    if cid in seen:
        err(f"{cid}: duplicate case_id")
    seen.add(cid)
    repo = c["repo"]
    if repo not in REPOS:
        err(f"{cid}: unknown repo {repo}")
        continue
    pre = REPOS[repo]
    if not re.fullmatch(rf"NH-{pre}-\d\d", cid):
        err(f"{cid}: case_id does not match NH-{pre}-NN")
    if c["synthetic"] is not True:
        err(f"{cid}: synthetic must be true")
    if c["shape"] not in ("addition", "two-branch"):
        err(f"{cid}: bad shape")
    if c["label"] not in ("conflict", "compatible"):
        err(f"{cid}: bad label")
    if not c["explanation"].strip() or not c["verification"].strip():
        err(f"{cid}: empty explanation/verification")
    if not isinstance(c["tags"], list) or not c["tags"]:
        err(f"{cid}: tags must be a non-empty list")

    ch = c["changes"]
    branches = [x.get("branch") for x in ch]
    if c["shape"] == "addition" and (len(ch) != 1 or branches != ["a"]):
        err(f"{cid}: addition needs exactly one change on branch a")
    if c["shape"] == "two-branch":
        if sorted(branches) != ["a", "b"]:
            err(f"{cid}: two-branch needs exactly branches a and b")
        elif ch[0]["obs_id"] == ch[1]["obs_id"]:
            err(f"{cid}: both branches target the same observation")
    targets = set()
    for x in ch:
        op, oid, claim = x.get("op"), x.get("obs_id"), x.get("new_claim", "")
        targets.add(oid)
        if op == "modify":
            if oid not in by_repo[repo]:
                err(f"{cid}: modify target {oid} is not an observation of {repo}")
            elif claim.strip() == obs[oid]["claim"].strip():
                err(f"{cid}: modify of {oid} does not change the claim")
        elif op == "add":
            if not re.fullmatch(rf"{pre}-X\d\d", str(oid)):
                err(f"{cid}: add id {oid} must look like {pre}-XNN")
            if oid in obs:
                err(f"{cid}: add id {oid} already exists")
            if oid in new_ids:
                err(f"{cid}: add id {oid} reused in another case")
            new_ids.add(oid)
        else:
            err(f"{cid}: bad op {op}")
        if len(claim.strip()) < 30:
            err(f"{cid}: claim too short")
        m = OBS_ID_RE.search(claim)
        if m:
            err(f"{cid}: claim contains an observation id ({m.group(0)})")
        low = claim.lower()
        for h in HINTS:
            if h in low and not (op == "modify" and h in obs.get(oid, {}).get("claim", "").lower()):
                err(f"{cid}: claim contains hint phrase '{h}'")

    for oid in c["contradicts"]:
        if oid not in by_repo[repo]:
            err(f"{cid}: contradicts {oid} which is not an observation of {repo}")
        if oid in targets:
            err(f"{cid}: contradicts lists the modified observation {oid}")
    if c["label"] == "conflict":
        if c["shape"] == "addition" and not c["contradicts"]:
            err(f"{cid}: addition conflict must list contradicted observations")
        if c["conflict_type"] not in {t for g in TYPE_GROUPS.values() for t in g}:
            err(f"{cid}: bad conflict_type {c['conflict_type']}")
        if c["terminology"] not in ("same", "different"):
            err(f"{cid}: conflict needs terminology same|different")
    else:
        if c["contradicts"]:
            err(f"{cid}: compatible case must have empty contradicts")
        if c["conflict_type"] != "none":
            err(f"{cid}: compatible case must have conflict_type 'none'")

# quotas
if len(cases) != 48:
    err(f"expected 48 cases, got {len(cases)}")
for repo in REPOS:
    rc = [c for c in cases if c.get("repo") == repo]
    lab = collections.Counter(c["label"] for c in rc)
    if len(rc) != 8 or lab["conflict"] != 4 or lab["compatible"] != 4:
        err(f"{repo}: expected 8 cases (4 conflict / 4 compatible), got {len(rc)} {dict(lab)}")
shape = collections.Counter(c["shape"] for c in cases)
if not (20 <= shape["addition"] <= 28):
    err(f"shapes not about half/half: {dict(shape)}")
conf = [c for c in cases if c["label"] == "conflict"]
comp = [c for c in cases if c["label"] == "compatible"]
tcount = {g: sum(1 for c in conf if c["conflict_type"] in ts) for g, ts in TYPE_GROUPS.items()}
for g, n in MIN_TYPES.items():
    if tcount[g] < n:
        err(f"conflict type quota {g}: {tcount[g]} < {n}")
n_diff = sum(1 for c in conf if c["terminology"] == "different")
if n_diff < 12:
    err(f"different-terminology conflicts: {n_diff} < 12")
n_hard = sum(1 for c in comp if "hard-control" in c["tags"])
if n_hard < 15:
    err(f"hard controls: {n_hard} < 15")
n_coll = sum(1 for c in comp if "term-collision" in c["tags"])
if n_coll < 6:
    err(f"term collisions: {n_coll} < 6")
n_equiv = sum(1 for c in comp if "equivalent-rewrite" in c["tags"])

# ---------------------------------------------------------------- glossary cases
gl = load(GLOSS)
GREQ = ["case_id", "repo", "term", "current_meaning", "established_by", "new_definition", "affected",
        "mentions_unaffected", "explanation"]
if len(gl) != 6 or sorted(g.get("repo") for g in gl) != sorted(REPOS):
    err("glossary: expected exactly one case per repo")
for g in gl:
    gid = g.get("case_id", "?")
    miss = [k for k in GREQ if k not in g]
    if miss:
        err(f"{gid}: missing {miss}")
        continue
    repo = g["repo"]
    if repo not in REPOS or not re.fullmatch(rf"GH-{REPOS[repo]}-\d\d", gid):
        err(f"{gid}: bad repo/case_id")
        continue
    term = g["term"].lower()
    users = [i for i in by_repo[repo] if term in obs[i]["claim"].lower()]
    if len(users) < 2:
        err(f"{gid}: term '{g['term']}' occurs in fewer than two observations of {repo}")
    for fld in ("established_by", "affected", "mentions_unaffected"):
        for oid in g[fld]:
            if oid not in by_repo[repo]:
                err(f"{gid}: {fld} id {oid} is not an observation of {repo}")
            elif fld != "affected" and term not in obs[oid]["claim"].lower():
                # 'affected' may depend on the term indirectly (e.g. via a default) without spelling it
                err(f"{gid}: {fld} id {oid} does not contain the term '{g['term']}'")
    if not g["established_by"] or not g["affected"]:
        err(f"{gid}: established_by and affected must be non-empty")
    if set(g["affected"]) & set(g["mentions_unaffected"]):
        err(f"{gid}: affected and mentions_unaffected overlap")
    if not g["new_definition"].strip() or not g["current_meaning"].strip():
        err(f"{gid}: empty definition")

# ---------------------------------------------------------------- report
print(f"cases: {len(cases)}  shapes: {dict(shape)}  labels: {dict(collections.Counter(c['label'] for c in cases))}")
print("per repo/shape/label:")
for repo in REPOS:
    cnt = collections.Counter((c["shape"], c["label"]) for c in cases if c["repo"] == repo)
    print(f"  {repo:8s} " + "  ".join(f"{s}/{l}={n}" for (s, l), n in sorted(cnt.items())))
print(f"conflict types: {dict(collections.Counter(c['conflict_type'] for c in conf))}  grouped: {tcount}")
print(f"terminology different: {n_diff}/{len(conf)}")
print(f"compatible: hard-control={n_hard} term-collision={n_coll} equivalent-rewrite={n_equiv} (of {len(comp)})")
print(f"ops: {dict(collections.Counter(x['op'] for c in cases for x in c['changes']))}")
print(f"glossary cases: {len(gl)}")
if errors:
    print(f"\nFAILED ({len(errors)} problems):")
    for e in errors:
        print("  -", e)
    sys.exit(1)
print("\nOK")
