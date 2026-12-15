#!/usr/bin/env python3
"""Validate the discovery conflict / glossary fixtures (stdlib only).

Run from anywhere:  .venv/bin/python experiments/controlled-language/private/fixtures/validate_cases.py
Exit code 0 when every check passes, 1 otherwise.
"""
import collections
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OBS_FILE = ROOT / 'observations' / '_combined' / 'discovery.jsonl'
CASES_FILE = HERE / 'conflict_cases_discovery.jsonl'
GLOSS_FILE = HERE / 'glossary_change_cases_discovery.jsonl'

PREFIX = {'actual': 'ACT', 'pocketbase': 'PB', 'temporal': 'TMP', 'immich': 'IMM'}
OBS_ID_RE = re.compile(r'\b(?:ACT|PB|TMP|IMM)-(?:\d{3}|[A-Z]\d+)\b')
TYPES = {'negation', 'numeric', 'temporal', 'authorization-lifecycle', 'invariant'}
TYPE_MIN = {'negation': 6, 'numeric': 6, 'temporal': 6, 'authorization-lifecycle': 4, 'invariant': 2}

errors = []


def err(msg):
    errors.append(msg)


def load(path):
    rows = []
    for n, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as e:
            err(f'{path.name}:{n}: invalid JSON ({e})')
    return rows


obs = {o['id']: o for o in load(OBS_FILE)}
cases = load(CASES_FILE)
gloss = load(GLOSS_FILE)

# ------------------------------------------------------------------ conflict cases
seen = set()
stats = collections.Counter()
per_repo = collections.defaultdict(collections.Counter)
new_ids = collections.Counter()
for c in cases:
    cid = c.get('case_id', '?')
    if cid in seen:
        err(f'{cid}: duplicate case_id')
    seen.add(cid)
    repo = c.get('repo')
    if repo not in PREFIX:
        err(f'{cid}: unknown repo {repo!r}')
        continue
    pre = PREFIX[repo]
    if not re.fullmatch(rf'NC-{pre}-\d\d', cid):
        err(f'{cid}: case_id does not match NC-{pre}-NN')
    for key in ('shape', 'changes', 'label', 'conflict_type', 'terminology', 'tags', 'explanation', 'verification', 'synthetic'):
        if key not in c:
            err(f'{cid}: missing field {key}')
    if c.get('synthetic') is not True:
        err(f'{cid}: synthetic must be true')
    for key in ('explanation', 'verification'):
        if not str(c.get(key, '')).strip():
            err(f'{cid}: empty {key}')
    shape, label, changes = c.get('shape'), c.get('label'), c.get('changes', [])
    tags = c.get('tags', [])
    if shape not in ('addition', 'two-branch'):
        err(f'{cid}: bad shape {shape!r}')
    if label not in ('conflict', 'compatible'):
        err(f'{cid}: bad label {label!r}')
    # changes
    want = 1 if shape == 'addition' else 2
    if len(changes) != want:
        err(f'{cid}: shape {shape} needs {want} change(s), has {len(changes)}')
    branches = [ch.get('branch') for ch in changes]
    if shape == 'two-branch' and sorted(branches) != ['a', 'b']:
        err(f'{cid}: two-branch needs one change on branch a and one on branch b')
    if shape == 'addition' and branches != ['a']:
        err(f'{cid}: addition must use branch a')
    targets = []
    for ch in changes:
        op, oid, claim = ch.get('op'), ch.get('obs_id', ''), ch.get('new_claim', '')
        targets.append(oid)
        if op not in ('add', 'modify'):
            err(f'{cid}: bad op {op!r}')
        if not oid.startswith(pre + '-'):
            err(f'{cid}: obs_id {oid} is not of repo {repo}')
        if op == 'modify':
            if oid not in obs:
                err(f'{cid}: modify target {oid} does not exist')
            elif claim.strip() == obs[oid]['claim'].strip():
                err(f'{cid}: modify of {oid} does not change the claim')
        if op == 'add':
            if oid in obs:
                err(f'{cid}: add uses existing id {oid}')
            new_ids[oid] += 1
        if len(claim.strip()) < 40:
            err(f'{cid}: new_claim too short')
        m = OBS_ID_RE.search(claim)
        if m:
            err(f'{cid}: claim contains an observation id ({m.group(0)})')
    if len(set(targets)) != len(targets):
        err(f'{cid}: both branches target the same observation')
    # label-dependent fields
    if label == 'conflict':
        if c.get('conflict_type') not in TYPES:
            err(f'{cid}: conflict_type {c.get("conflict_type")!r} not in {sorted(TYPES)}')
        if c.get('terminology') not in ('same', 'different'):
            err(f'{cid}: conflict needs terminology same|different')
        if shape == 'addition':
            con = c.get('contradicts') or []
            if not con:
                err(f'{cid}: addition conflict needs a non-empty contradicts list')
            for oid in con:
                if oid not in obs:
                    err(f'{cid}: contradicts unknown observation {oid}')
                elif obs[oid]['repo'] != repo:
                    err(f'{cid}: contradicts {oid} of another repo')
                if oid in targets:
                    err(f'{cid}: contradicts lists the modified observation {oid}')
        stats['type:' + str(c.get('conflict_type'))] += 1
        stats['terminology:' + str(c.get('terminology'))] += 1
    else:
        if c.get('contradicts'):
            err(f'{cid}: compatible case must not list contradicts')
        if c.get('conflict_type') != 'none':
            err(f'{cid}: compatible case must have conflict_type "none"')
        if c.get('terminology') is not None:
            err(f'{cid}: compatible case must have terminology null')
        if 'hard-control' in tags:
            stats['hard-control'] += 1
        if 'term-collision' in tags:
            stats['term-collision'] += 1
        if 'equivalent-rewrite' in tags:
            stats['equivalent-rewrite'] += 1
    for key in ('contradicts', 'also_touches', 'involved'):
        for oid in c.get(key) or []:
            if oid not in obs:
                err(f'{cid}: {key} references unknown observation {oid}')
    if 'cross-context' in tags:
        stats['cross-context'] += 1
    for t in tags:
        if t.startswith('twin:') and t[5:] not in {x.get('case_id') for x in cases}:
            err(f'{cid}: twin tag points at unknown case {t[5:]}')
    stats['label:' + str(label)] += 1
    stats['shape:' + str(shape)] += 1
    per_repo[repo][label] += 1
    per_repo[repo][shape] += 1
    per_repo[repo][f'{shape}/{label}'] += 1
    per_repo[repo]['total'] += 1

for oid, n in new_ids.items():
    if n > 1:
        err(f'new observation id {oid} used {n} times')

# quotas
if len(cases) != 64:
    err(f'expected 64 cases, found {len(cases)}')
for repo in PREFIX:
    r = per_repo[repo]
    if r['total'] != 16:
        err(f'{repo}: expected 16 cases, found {r["total"]}')
    if r['conflict'] != 8 or r['compatible'] != 8:
        err(f'{repo}: expected 8 conflict / 8 compatible, found {r["conflict"]} / {r["compatible"]}')
    if not 6 <= r['addition'] <= 10:
        err(f'{repo}: shapes not about half/half (addition {r["addition"]}, two-branch {r["two-branch"]})')
for t, n in TYPE_MIN.items():
    if stats['type:' + t] < n:
        err(f'conflict_type {t}: need >= {n}, found {stats["type:" + t]}')
if stats['terminology:different'] < 16:
    err(f'terminology different: need >= 16, found {stats["terminology:different"]}')
if stats['hard-control'] < 20:
    err(f'hard controls: need >= 20, found {stats["hard-control"]}')
if stats['term-collision'] < 8:
    err(f'term collisions: need >= 8, found {stats["term-collision"]}')
if stats['cross-context'] < 4:
    err(f'cross-context: need >= 4, found {stats["cross-context"]}')

# ------------------------------------------------------------------ glossary cases
g_repo = collections.Counter()
g_seen = set()
for g in gloss:
    cid = g.get('case_id', '?')
    if cid in g_seen:
        err(f'{cid}: duplicate case_id')
    g_seen.add(cid)
    repo = g.get('repo')
    if repo not in PREFIX:
        err(f'{cid}: unknown repo {repo!r}')
        continue
    if not re.fullmatch(rf'GC-{PREFIX[repo]}-\d\d', cid):
        err(f'{cid}: case_id does not match GC-{PREFIX[repo]}-NN')
    g_repo[repo] += 1
    for key in ('term', 'current_meaning', 'new_definition', 'explanation'):
        if not str(g.get(key, '')).strip():
            err(f'{cid}: empty {key}')
    for key in ('established_by', 'affected', 'mentions_unaffected'):
        if not isinstance(g.get(key), list):
            err(f'{cid}: {key} must be a list')
            continue
        for oid in g[key]:
            if oid not in obs:
                err(f'{cid}: {key} references unknown observation {oid}')
            elif obs[oid]['repo'] != repo:
                err(f'{cid}: {key} references {oid} of another repo')
        if len(set(g[key])) != len(g[key]):
            err(f'{cid}: duplicates in {key}')
    if not g.get('established_by'):
        err(f'{cid}: established_by is empty')
    if not g.get('affected'):
        err(f'{cid}: affected is empty')
    both = set(g.get('affected') or []) & set(g.get('mentions_unaffected') or [])
    if both:
        err(f'{cid}: ids both affected and unaffected: {sorted(both)}')
    for key in ('current_meaning', 'new_definition'):
        m = OBS_ID_RE.search(str(g.get(key, '')))
        if m:
            err(f'{cid}: {key} contains an observation id ({m.group(0)})')
if len(gloss) != 10:
    err(f'expected 10 glossary cases, found {len(gloss)}')
for repo in PREFIX:
    if not 2 <= g_repo[repo] <= 3:
        err(f'{repo}: expected 2-3 glossary cases, found {g_repo[repo]}')

# ------------------------------------------------------------------ summary
print(f'observations: {len(obs)}   conflict cases: {len(cases)}   glossary cases: {len(gloss)}')
print()
print(f'{"repo":<11}{"total":>6}{"conflict":>9}{"compat":>7}{"add/conf":>9}{"add/comp":>9}{"2br/conf":>9}{"2br/comp":>9}{"glossary":>9}')
for repo in PREFIX:
    r = per_repo[repo]
    print(f'{repo:<11}{r["total"]:>6}{r["conflict"]:>9}{r["compatible"]:>7}{r["addition/conflict"]:>9}{r["addition/compatible"]:>9}'
          f'{r["two-branch/conflict"]:>9}{r["two-branch/compatible"]:>9}{g_repo[repo]:>9}')
print()
print('conflict types (minimum):')
for t, n in TYPE_MIN.items():
    print(f'  {t:<26}{stats["type:" + t]:>3}  (>= {n})')
print(f'terminology different     {stats["terminology:different"]:>3}  (>= 16)   same {stats["terminology:same"]}')
print(f'compatible hard controls  {stats["hard-control"]:>3}  (>= 20)   of which equivalent-rewrite {stats["equivalent-rewrite"]}')
print(f'compatible term collision {stats["term-collision"]:>3}  (>= 8)')
print(f'cross-context cases       {stats["cross-context"]:>3}  (>= 4)')
print(f'shapes: addition {stats["shape:addition"]}, two-branch {stats["shape:two-branch"]}')
print()
if errors:
    print(f'FAILED: {len(errors)} problem(s)')
    for e in errors:
        print('  -', e)
    sys.exit(1)
print('OK: all checks passed')
