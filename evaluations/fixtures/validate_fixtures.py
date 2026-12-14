"""Validate the evaluation fixtures. Run: .venv/bin/python -I evaluations/fixtures/validate_fixtures.py

Checks JSON validity, counts and mixes, that every referenced observation id exists in
observations/_combined/discovery.jsonl, and that every `source` path / line range exists in the
pinned clone. Reads files only; never imports or executes anything from repositories/.
Exit code 0 = all checks passed.
"""
import collections
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
PREFIX = {"actual": "ACT", "pocketbase": "PB", "temporal": "TMP", "immich": "IMM"}
KINDS = {"condition", "quantity", "modality", "exception", "actor", "outcome", "error",
         "temporal", "uncertainty", "conflict", "negative"}
QTYPES_OK = {"exact-value", "conditional", "negative", "temporal", "authorization",
             "state-transition", "cross-observation", "config-dependent"}
QTYPES_NO = {"unknown", "out-of-scope", "false-premise"}
NEW_ID = re.compile(r"^(ACT|PB|TMP|IMM)-N\d\d$")

errors = []
info = []


def err(msg):
    errors.append(msg)


def load(name):
    rows = []
    path = os.path.join(HERE, name)
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if not line.strip():
                err(f"{name}:{n}: blank line")
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as e:
                err(f"{name}:{n}: invalid JSON: {e}")
    return rows


obs = {}
with open(os.path.join(ROOT, "observations", "_combined", "discovery.jsonl"), encoding="utf-8") as f:
    for line in f:
        o = json.loads(line)
        obs[o["id"]] = o
info.append(f"discovery observations: {len(obs)}")

_line_counts = {}


def check_source(tag, repo, src):
    path = os.path.join(ROOT, "repositories", repo, src.get("path", ""))
    if not os.path.isfile(path):
        err(f"{tag}: source path missing in clone: {repo}/{src.get('path')}")
        return
    if path not in _line_counts:
        with open(path, encoding="utf-8", errors="replace") as fh:
            _line_counts[path] = sum(1 for _ in fh)
    m = re.fullmatch(r"(\d+)-(\d+)", str(src.get("lines", "")))
    if not m:
        err(f"{tag}: bad lines spec {src.get('lines')!r}")
        return
    a, b = int(m.group(1)), int(m.group(2))
    if not (1 <= a <= b <= _line_counts[path]):
        err(f"{tag}: lines {a}-{b} out of bounds (file has {_line_counts[path]}) in {src['path']}")


def repo_of(obs_id):
    return obs[obs_id]["repo"]


# ---- 1. fidelity checklists
rows = load("fidelity_checklists.jsonl")
per_repo = collections.Counter()
fids = set()
nfacts = 0
kind_count = collections.Counter()
seen = set()
for r in rows:
    oid = r.get("obs_id")
    if oid not in obs:
        err(f"checklist: unknown obs {oid}")
        continue
    if oid in seen:
        err(f"checklist: duplicate obs {oid}")
    seen.add(oid)
    per_repo[repo_of(oid)] += 1
    facts = r.get("facts", [])
    if not 3 <= len(facts) <= 8:
        err(f"checklist {oid}: {len(facts)} facts (need 3-8)")
    for i, fct in enumerate(facts, 1):
        if fct.get("fid") != f"{oid}.f{i}":
            err(f"checklist {oid}: fid {fct.get('fid')} should be {oid}.f{i}")
        if fct.get("fid") in fids:
            err(f"checklist: duplicate fid {fct.get('fid')}")
        fids.add(fct.get("fid"))
        if fct.get("kind") not in KINDS:
            err(f"checklist {fct.get('fid')}: bad kind {fct.get('kind')}")
        if not str(fct.get("fact", "")).strip():
            err(f"checklist {fct.get('fid')}: empty fact")
        kind_count[fct.get("kind")] += 1
        nfacts += 1
    d = r.get("distractors", [])
    if not 1 <= len(d) <= 2 or not all(isinstance(x, str) and x.strip() for x in d):
        err(f"checklist {oid}: needs 1-2 distractors")
if len(rows) != 48:
    err(f"checklists: {len(rows)} rows (need 48)")
for repo in PREFIX:
    if per_repo[repo] != 12:
        err(f"checklists: {per_repo[repo]} for {repo} (need 12)")
info.append(f"fidelity_checklists: {len(rows)} observations, {nfacts} facts, "
            f"{sum(len(r.get('distractors', [])) for r in rows)} distractors; kinds {dict(sorted(kind_count.items()))}")

# ---- 2. questions
rows = load("questions.jsonl")
per_repo = collections.Counter()
unans = collections.defaultdict(collections.Counter)
qtypes = collections.Counter()
para = 0
qids = set()
for r in rows:
    q = r.get("qid", "?")
    if q in qids:
        err(f"question: duplicate qid {q}")
    qids.add(q)
    repo = r.get("repo")
    if repo not in PREFIX:
        err(f"{q}: bad repo {repo}")
        continue
    per_repo[repo] += 1
    for k in ("question", "answerable", "answer", "gold_obs", "qtype", "source", "note", "paraphrased"):
        if k not in r:
            err(f"{q}: missing field {k}")
    qt = r.get("qtype")
    qtypes[qt] += 1
    if r.get("answerable") is True:
        if qt not in QTYPES_OK:
            err(f"{q}: answerable but qtype {qt}")
        if not r.get("gold_obs"):
            err(f"{q}: answerable without gold_obs")
        if not r.get("source"):
            err(f"{q}: answerable without source")
        if qt == "cross-observation" and len(r.get("gold_obs", [])) < 2:
            err(f"{q}: cross-observation needs 2+ gold_obs")
    elif r.get("answerable") is False:
        if qt not in QTYPES_NO:
            err(f"{q}: unanswerable but qtype {qt}")
        unans[repo][qt] += 1
        if qt == "out-of-scope" and r.get("gold_obs"):
            err(f"{q}: out-of-scope must have empty gold_obs")
        if qt in ("unknown", "false-premise") and not r.get("gold_obs"):
            err(f"{q}: {qt} needs the gold observation that records it")
    else:
        err(f"{q}: answerable must be a bool")
    for g in r.get("gold_obs", []):
        if g not in obs:
            err(f"{q}: unknown gold obs {g}")
        elif repo_of(g) != repo:
            err(f"{q}: gold obs {g} is not in repo {repo}")
    for s in r.get("source", []):
        check_source(q, repo, s)
    if r.get("paraphrased") is True:
        para += 1
    if not str(r.get("answer", "")).strip():
        err(f"{q}: empty answer")
if len(rows) != 72:
    err(f"questions: {len(rows)} rows (need 72)")
for repo in PREFIX:
    if per_repo[repo] != 18:
        err(f"questions: {per_repo[repo]} for {repo} (need 18)")
    n = sum(unans[repo].values())
    if n < 5:
        err(f"questions: only {n} unanswerable for {repo} (need >= 5)")
    for qt in QTYPES_NO:
        if unans[repo][qt] < 1:
            err(f"questions: no {qt} question for {repo}")
if para * 3 < len(rows):
    err(f"questions: only {para} paraphrased (need >= {len(rows) // 3})")
for qt in QTYPES_OK:
    if qtypes[qt] == 0:
        err(f"questions: qtype {qt} never used")
info.append(f"questions: {len(rows)} ({sum(1 for r in rows if r.get('answerable'))} answerable, "
            f"{sum(1 for r in rows if r.get('answerable') is False)} unanswerable, {para} paraphrased); "
            f"qtypes {dict(sorted(qtypes.items()))}")

# ---- 3. change scenarios
rows = load("change_scenarios.jsonl")
kinds = collections.Counter()
per_repo = collections.Counter()
sids = set()
for r in rows:
    s = r.get("sid", "?")
    if s in sids:
        err(f"scenario: duplicate sid {s}")
    sids.add(s)
    repo = r.get("repo")
    per_repo[repo] += 1
    if r.get("synthetic") is not True:
        err(f"{s}: must be labelled synthetic: true")
    if r.get("difficulty") not in ("easy", "medium", "hard"):
        err(f"{s}: bad difficulty")
    touched = {"branch_a": set(), "branch_b": set()}
    added = set()
    for br in ("branch_a", "branch_b"):
        edits = r.get(br, [])
        if not edits:
            err(f"{s}: {br} empty")
        for e in edits:
            op, oid = e.get("op"), e.get("obs_id")
            if op in ("modify", "remove"):
                if oid not in obs:
                    err(f"{s}: {op} of unknown obs {oid}")
                elif repo_of(oid) != repo:
                    err(f"{s}: {oid} not in repo {repo}")
            elif op == "add":
                if oid in obs or not NEW_ID.match(str(oid)) or not str(oid).startswith(PREFIX.get(repo, "?") + "-"):
                    err(f"{s}: add needs a new id like {PREFIX.get(repo)}-N01, got {oid}")
                added.add(oid)
            else:
                err(f"{s}: bad op {op}")
            if op != "remove" and not str(e.get("new_claim", "")).strip():
                err(f"{s}: {op} {oid} without new_claim")
            if not str(e.get("rationale", "")).strip():
                err(f"{s}: {op} {oid} without rationale")
            touched[br].add(oid)
    exp = r.get("expected", {})
    kind = exp.get("kind")
    kinds[kind] += 1
    if kind not in ("none", "same-unit", "semantic", "dependency"):
        err(f"{s}: bad kind {kind}")
    if exp.get("conflict") is not (kind != "none"):
        err(f"{s}: conflict flag inconsistent with kind {kind}")
    if not str(exp.get("explanation", "")).strip():
        err(f"{s}: missing explanation")
    for oid in exp.get("involved_obs", []):
        if oid not in obs and oid not in added:
            err(f"{s}: involved obs {oid} unknown")
    shared = touched["branch_a"] & touched["branch_b"]
    if kind == "same-unit" and not shared:
        err(f"{s}: same-unit but branches touch no common observation")
    if kind in ("none", "semantic", "dependency") and shared:
        err(f"{s}: kind {kind} but branches both touch {sorted(shared)}")
    if not set(exp.get("involved_obs", [])) <= (touched["branch_a"] | touched["branch_b"]):
        err(f"{s}: involved_obs not all touched by an edit")
if len(rows) != 30:
    err(f"scenarios: {len(rows)} rows (need 30)")
for kind, need in (("none", 8), ("same-unit", 6), ("semantic", 12), ("dependency", 4)):
    if kinds[kind] != need:
        err(f"scenarios: {kinds[kind]} of kind {kind} (need {need})")
info.append(f"change_scenarios: {len(rows)}; kinds {dict(sorted(kinds.items()))}; per repo {dict(sorted(per_repo.items()))}; "
            f"difficulty {dict(sorted(collections.Counter(r.get('difficulty') for r in rows).items()))}")

# ---- 4. seeded contradictions
rows = load("seeded_contradictions.jsonl")
kinds = collections.Counter()
per_repo = collections.Counter()
new_ids = set()
for r in rows:
    c = r.get("cid", "?")
    repo = r.get("repo")
    per_repo[repo] += 1
    nid = r.get("new_obs", {}).get("id")
    if nid in obs or nid in new_ids or not NEW_ID.match(str(nid)) or not str(nid).startswith(PREFIX.get(repo, "?") + "-"):
        err(f"{c}: new obs id {nid} invalid or already used")
    new_ids.add(nid)
    if not str(r.get("new_obs", {}).get("claim", "")).strip():
        err(f"{c}: empty claim")
    kind = r.get("kind")
    kinds[kind] += 1
    con = r.get("contradicts")
    if not isinstance(con, list):
        err(f"{c}: contradicts must be a list")
        continue
    for oid in con:
        if oid not in obs:
            err(f"{c}: contradicts unknown obs {oid}")
        elif repo_of(oid) != repo:
            err(f"{c}: {oid} not in repo {repo}")
    if (kind == "control") != (len(con) == 0):
        err(f"{c}: kind {kind} inconsistent with contradicts {con}")
    if kind not in ("control", "opposite-modality", "different-number", "violates-invariant", "missing-assumption"):
        err(f"{c}: bad kind {kind}")
    if not str(r.get("explanation", "")).strip():
        err(f"{c}: missing explanation")
if len(rows) != 24:
    err(f"contradictions: {len(rows)} rows (need 24)")
if kinds["control"] != 12:
    err(f"contradictions: {kinds['control']} controls (need 12)")
info.append(f"seeded_contradictions: {len(rows)}; kinds {dict(sorted(kinds.items()))}; per repo {dict(sorted(per_repo.items()))}")

# ---- 5. README present
if not os.path.isfile(os.path.join(HERE, "README.md")):
    err("README.md missing")

for line in info:
    print(line)
print(f"source ranges checked against clone: {len(_line_counts)} files")
if errors:
    print(f"FAIL: {len(errors)} problem(s)")
    for e in errors:
        print("  -", e)
    sys.exit(1)
print("OK: all checks passed")
