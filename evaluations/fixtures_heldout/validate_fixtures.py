"""Validate the held-out evaluation fixtures.

Run: .venv/bin/python -I evaluations/fixtures_heldout/validate_fixtures.py

Checks JSON validity, counts and mixes, that every referenced observation id exists in
observations/_heldout/sample.jsonl (and belongs to the stated repo), and that every `source`
path / line range exists in the pinned clone. Reads files only; never imports or executes
anything from repositories/. Exit code 0 = all checks passed.
It does NOT check that a source range supports an answer.
"""
import collections
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
PREFIX = {"calcom": "CAL", "outline": "OUT", "medusa": "MED", "redis": "RED",
          "fastapi": "FA", "sentry": "SEN"}
KINDS = {"condition", "quantity", "modality", "exception", "actor", "outcome", "error",
         "temporal", "uncertainty", "conflict", "negative"}
QTYPES_OK = {"exact-value", "conditional", "negative", "temporal", "authorization",
             "state-transition", "cross-observation", "config-dependent"}
QTYPES_NO = {"unknown", "out-of-scope", "false-premise"}
LINES = re.compile(r"^(\d+)-(\d+)$")

errors = []
info = []


def err(msg):
    errors.append(msg)


def load(name):
    rows = []
    path = os.path.join(HERE, name)
    if not os.path.isfile(path):
        err(f"{name}: file missing")
        return rows
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if not line.strip():
                err(f"{name}:{n}: blank line")
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as e:
                err(f"{name}:{n}: invalid JSON: {e}")
                continue
            if not isinstance(row, dict):
                err(f"{name}:{n}: not a JSON object")
                continue
            rows.append(row)
    return rows


obs = {}
with open(os.path.join(ROOT, "observations", "_heldout", "sample.jsonl"), encoding="utf-8") as f:
    for line in f:
        if line.strip():
            o = json.loads(line)
            obs[o["id"]] = o
info.append(f"sample observations: {len(obs)}")
per_repo_obs = collections.Counter(o["repo"] for o in obs.values())
for repo in PREFIX:
    if per_repo_obs.get(repo) != 15:
        err(f"sample: expected 15 observations for {repo}, found {per_repo_obs.get(repo)}")

_line_counts = {}


def check_source(tag, repo, src):
    if not isinstance(src, dict) or set(src) != {"path", "lines"}:
        err(f"{tag}: source entry must be {{path, lines}}: {src!r}")
        return
    rel = src["path"]
    if not isinstance(rel, str) or not rel or rel.startswith("/") or ".." in rel.split("/"):
        err(f"{tag}: bad source path {rel!r}")
        return
    path = os.path.join(ROOT, "repositories", repo, rel)
    if not os.path.isfile(path):
        err(f"{tag}: source path missing in clone: {repo}/{rel}")
        return
    m = LINES.match(str(src["lines"]))
    if not m:
        err(f"{tag}: bad line range {src['lines']!r} (want 'a-b')")
        return
    a, b = int(m.group(1)), int(m.group(2))
    if path not in _line_counts:
        with open(path, "rb") as fh:
            data = fh.read()
        _line_counts[path] = data.count(b"\n") + (0 if data.endswith(b"\n") or not data else 1)
    n = _line_counts[path]
    if not (1 <= a <= b <= n):
        err(f"{tag}: line range {a}-{b} out of bounds for {repo}/{rel} ({n} lines)")


def check_obs(tag, oid, repo=None):
    if oid not in obs:
        err(f"{tag}: observation id not in sample: {oid}")
        return False
    if repo is not None and obs[oid]["repo"] != repo:
        err(f"{tag}: {oid} belongs to {obs[oid]['repo']}, not {repo}")
        return False
    return True


# ---------------------------------------------------------------- fidelity checklists
fid_rows = load("fidelity_checklists.jsonl")
if len(fid_rows) != 36:
    err(f"fidelity: expected 36 rows, found {len(fid_rows)}")
seen_obs = set()
seen_fid = set()
fid_per_repo = collections.Counter()
kind_counts = collections.Counter()
n_facts = n_distr = 0
for i, r in enumerate(fid_rows, 1):
    tag = f"fidelity:{i}:{r.get('obs_id')}"
    if set(r) != {"obs_id", "facts", "distractors"}:
        err(f"{tag}: keys must be obs_id, facts, distractors; got {sorted(r)}")
        continue
    oid = r["obs_id"]
    if oid in seen_obs:
        err(f"{tag}: duplicate obs_id")
    seen_obs.add(oid)
    if check_obs(tag, oid):
        fid_per_repo[obs[oid]["repo"]] += 1
    facts = r["facts"]
    if not isinstance(facts, list) or not (3 <= len(facts) <= 8):
        err(f"{tag}: needs 3-8 facts, has {len(facts) if isinstance(facts, list) else facts!r}")
        continue
    for n, fct in enumerate(facts, 1):
        if not isinstance(fct, dict) or set(fct) != {"fid", "fact", "kind"}:
            err(f"{tag}: fact {n} must be {{fid, fact, kind}}")
            continue
        if fct["fid"] != f"{oid}.f{n}":
            err(f"{tag}: fid {fct['fid']!r} should be {oid}.f{n}")
        if fct["fid"] in seen_fid:
            err(f"{tag}: duplicate fid {fct['fid']}")
        seen_fid.add(fct["fid"])
        if fct["kind"] not in KINDS:
            err(f"{tag}: unknown kind {fct['kind']!r}")
        if not isinstance(fct["fact"], str) or len(fct["fact"].strip()) < 10:
            err(f"{tag}: fact {n} text too short")
        kind_counts[fct["kind"]] += 1
        n_facts += 1
    d = r["distractors"]
    if not isinstance(d, list) or not (1 <= len(d) <= 2) or not all(
            isinstance(x, str) and len(x.strip()) >= 10 for x in d):
        err(f"{tag}: needs 1-2 distractor strings")
    else:
        n_distr += len(d)
        fact_texts = {f["fact"].strip().lower() for f in facts if isinstance(f, dict) and "fact" in f}
        for x in d:
            if x.strip().lower() in fact_texts:
                err(f"{tag}: distractor equals a fact")
for repo in PREFIX:
    if fid_per_repo.get(repo) != 6:
        err(f"fidelity: expected 6 checklists for {repo}, found {fid_per_repo.get(repo, 0)}")
info.append(f"fidelity: {len(fid_rows)} checklists, {n_facts} facts, {n_distr} distractors")
info.append("fidelity kinds: " + ", ".join(f"{k} {v}" for k, v in kind_counts.most_common()))

# ---------------------------------------------------------------- questions
q_rows = load("questions.jsonl")
if len(q_rows) != 54:
    err(f"questions: expected 54 rows, found {len(q_rows)}")
Q_KEYS = {"qid", "repo", "question", "answerable", "answer", "gold_obs", "qtype",
          "paraphrased", "source", "note"}
seen_q = set()
per_repo = collections.defaultdict(lambda: collections.Counter())
qtype_counts = collections.Counter()
for i, q in enumerate(q_rows, 1):
    tag = f"questions:{i}:{q.get('qid')}"
    if set(q) != Q_KEYS:
        err(f"{tag}: keys differ: missing {sorted(Q_KEYS - set(q))}, extra {sorted(set(q) - Q_KEYS)}")
        continue
    repo = q["repo"]
    if repo not in PREFIX:
        err(f"{tag}: unknown repo {repo!r}")
        continue
    if not re.match(rf"^Q-{PREFIX[repo]}-\d\d$", str(q["qid"])):
        err(f"{tag}: qid does not match Q-{PREFIX[repo]}-nn")
    if q["qid"] in seen_q:
        err(f"{tag}: duplicate qid")
    seen_q.add(q["qid"])
    for k in ("question", "answer"):
        if not isinstance(q[k], str) or len(q[k].strip()) < 10:
            err(f"{tag}: {k} missing or too short")
    if not isinstance(q["note"], str):
        err(f"{tag}: note must be a string")
    if not isinstance(q["answerable"], bool) or not isinstance(q["paraphrased"], bool):
        err(f"{tag}: answerable/paraphrased must be booleans")
        continue
    if not isinstance(q["gold_obs"], list) or not isinstance(q["source"], list):
        err(f"{tag}: gold_obs and source must be lists")
        continue
    for oid in q["gold_obs"]:
        check_obs(tag, oid, repo)
    if len(set(q["gold_obs"])) != len(q["gold_obs"]):
        err(f"{tag}: duplicate gold_obs")
    for s in q["source"]:
        check_source(tag, repo, s)
    qt = q["qtype"]
    qtype_counts[qt] += 1
    c = per_repo[repo]
    if q["answerable"]:
        c["answerable"] += 1
        c["paraphrased"] += int(q["paraphrased"])
        c["qt:" + str(qt)] += 1
        if qt not in QTYPES_OK:
            err(f"{tag}: answerable question has qtype {qt!r}")
        if not q["gold_obs"]:
            err(f"{tag}: answerable question needs gold_obs")
        if not q["source"]:
            err(f"{tag}: answerable question needs a source")
        if qt == "cross-observation" and len(q["gold_obs"]) < 2:
            err(f"{tag}: cross-observation needs >= 2 gold_obs")
    else:
        c["unanswerable"] += 1
        c["no:" + str(qt)] += 1
        if qt not in QTYPES_NO:
            err(f"{tag}: unanswerable question has qtype {qt!r}")
        if qt == "out-of-scope" and q["gold_obs"]:
            err(f"{tag}: out-of-scope must have empty gold_obs")
        if qt == "false-premise" and (not q["gold_obs"] or not q["source"]):
            err(f"{tag}: false-premise needs the contradicting gold_obs and a source")
        if qt == "unknown":
            if not q["gold_obs"] or not q["source"]:
                err(f"{tag}: unknown needs the observation recording the open question and a source")
            elif not any(obs.get(o, {}).get("epistemic") == "unknown" for o in q["gold_obs"]):
                err(f"{tag}: unknown question's gold_obs has no epistemic=unknown observation")

unknown_repos = {o["repo"] for o in obs.values() if o.get("epistemic") == "unknown"}
for repo in PREFIX:
    c = per_repo[repo]
    if c["answerable"] != 6 or c["unanswerable"] != 3:
        err(f"questions: {repo} has {c['answerable']} answerable / {c['unanswerable']} unanswerable, want 6 / 3")
    if c["paraphrased"] < 3:
        err(f"questions: {repo} has only {c['paraphrased']} paraphrased answerable questions (< 3)")
    if len([k for k in c if k.startswith("qt:")]) < 4:
        err(f"questions: {repo} uses fewer than 4 distinct answerable qtypes")
    if c["no:false-premise"] != 1:
        err(f"questions: {repo} needs exactly 1 false-premise, has {c['no:false-premise']}")
    if repo in unknown_repos:
        if c["no:unknown"] != 1 or c["no:out-of-scope"] != 1:
            err(f"questions: {repo} (sample has an unknown observation) needs 1 unknown + 1 out-of-scope")
    else:
        if c["no:unknown"] != 0 or c["no:out-of-scope"] != 2:
            err(f"questions: {repo} (no unknown observation in sample) needs 2 out-of-scope and 0 unknown")
info.append(f"questions: {len(q_rows)} "
            f"({sum(1 for q in q_rows if q.get('answerable') is True)} answerable, "
            f"{sum(1 for q in q_rows if q.get('answerable') is False)} not), "
            f"paraphrased {sum(1 for q in q_rows if q.get('paraphrased') is True)}")
info.append("question qtypes: " + ", ".join(f"{k} {v}" for k, v in qtype_counts.most_common()))
info.append(f"source ranges checked in {len(_line_counts)} distinct files")

for line in info:
    print(line)
if errors:
    print(f"FAILED: {len(errors)} error(s)")
    for e in errors:
        print("  " + e)
    sys.exit(1)
print("OK: all checks passed")
