#!/usr/bin/env python3
"""Build the adversary's cases and views from repro/cases_data.py.

Writes (all inside evaluations/adversarial/):
  cases/cases.jsonl, cases/labels.jsonl
  cases/views/{A,B,C,D}/...            base copied unchanged from the lead's views; changes = my cases
  cases/views/cases_public.jsonl
  cases/views_pooled/A/...             dilution 1: the four discovery repositories pooled into one specification
  cases/views_distract/A/...           dilution 2: the case's repository + ~500 distractor units
                                       (other discovery repos' claims, held-out claims, held-out atomic statements)
Also lints every B unit with the lead's rules/lint.py (classify + modality_of: exactly one pattern/modality)."""
import json, random, shutil, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
ADV = HERE.parent
E = ADV.parents[1]
CONF = E / "evaluations" / "conflicts"
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(E / "rules"))
import cases_data
import lint

jl = lambda p: [json.loads(l) for l in open(p) if l.strip()]
def wl(p, rows):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))

CASES = cases_data.CASES
base = {v: jl(CONF / "views" / v / "base_discovery.jsonl") for v in "ABCD"}
by_obs = {v: {} for v in "ABCD"}
for v in "ABCD":
    for u in base[v]:
        by_obs[v].setdefault(u["obs_id"], []).append(u)

V = ADV / "cases" / "views"
changes = {v: [] for v in "ABCD"}
lint_rows = []
for c in CASES:
    for ch in c["changes"]:
        cid, br, obs = c["case_id"], ch["branch"], ch["obs_id"]
        changes["A"].append(dict(case_id=cid, branch=br, op=ch["op"], obs_id=obs,
                                 units=[dict(uid=obs + "'", text=ch["claim"])]))
        if ch["op"] == "add":
            units = {v: [] for v in "BCD"}
            for k, text in enumerate(ch["B"], 1):
                uid = f"{cid}.{br}.{obs}.n{k}"
                lint_rows.append((uid, text))
                units["B"].append(dict(uid=uid, obs_id=obs, repo=c["repo"], text=text))
                if ch.get("C"):
                    terms = sorted(ch["C"][k - 1])
                    units["C"].append(dict(uid=uid, obs_id=obs, repo=c["repo"], text=text, terms=terms))
                    d = dict(uid=uid, obs_id=obs, repo=c["repo"], text=text, terms=terms)
                    if ch["D"][k - 1]:
                        d["typed"] = ch["D"][k - 1]
                    units["D"].append(d)
        else:  # modify: restate every base unit of the observation, replacing the named ones
            units = {v: [] for v in "BCD"}
            for v in "BCD":
                for u in by_obs[v][obs]:
                    n = dict(u); n["uid"] = f"{cid}.{br}.{u['uid']}"
                    if u["uid"] in ch["B_replace"]:
                        n["text"] = ch["B_replace"][u["uid"]]
                        if v == "D":
                            n.pop("typed", None)
                            if ch["D_replace"].get(u["uid"]):
                                n["typed"] = ch["D_replace"][u["uid"]]
                    units[v].append(n)
            for uid, text in ch["B_replace"].items():
                lint_rows.append((f"{cid}.{br}.{uid}", text))
        changes["B"].append(dict(case_id=cid, branch=br, op=ch["op"], obs_id=obs, units=units["B"]))
        if units["C"] and (ch["op"] == "modify" or ch.get("C")):
            changes["C"].append(dict(case_id=cid, branch=br, op=ch["op"], obs_id=obs, units=units["C"]))
            changes["D"].append(dict(case_id=cid, branch=br, op=ch["op"], obs_id=obs, units=units["D"]))

# C/D subset = cases in which every 'add' change has terms
cd_ids = [c["case_id"] for c in CASES if all(ch.get("C") for ch in c["changes"] if ch["op"] == "add")]
for v in "CD":
    changes[v] = [x for x in changes[v] if x["case_id"] in cd_ids]

for v in "ABCD":
    d = V / v; d.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(CONF / "views" / v / "base_discovery.jsonl", d / "base_discovery.jsonl")
    if v in "CD":
        shutil.copyfile(CONF / "views" / v / "defs_discovery.json", d / "defs_discovery.json")
    wl(d / "changes.jsonl", changes[v])
public = [dict(case_id=c["case_id"], repo=c["repo"], dataset="discovery", shape=c["shape"]) for c in CASES]
wl(V / "cases_public.jsonl", public)
wl(ADV / "cases" / "cases.jsonl", CASES)
wl(ADV / "cases" / "labels.jsonl", [dict(case_id=c["case_id"], label=c["label"], contradicts=c["contradicts"],
                                          debatable=c["debatable"], cls=c["cls"], features=c["features"]) for c in CASES])
(ADV / "cases" / "cd_subset.txt").write_text(",".join(cd_ids) + "\n")

# ---- lint B units
bad = 0
for uid, text in lint_rows:
    try:
        pat, mod = lint.classify(text), lint.modality_of(text)
        errs = lint.check_text(text, pat)
    except Exception as ex:  # noqa
        pat, mod, errs = "?", "?", [repr(ex)]
    if any(errs) or pat == "unpatterned":      # check_text returns (errors, warnings)
        bad += 1; print("LINT", uid, pat, mod, errs)
print(f"B units linted: {len(lint_rows)}, with lint findings: {bad}")

# ---- dilution views (variant A, addition-shaped conflict cases only)
dil = [c for c in CASES if c["label"] == "conflict" and c["shape"] == "addition"]
(ADV / "cases" / "dilution_ids.txt").write_text(",".join(c["case_id"] for c in dil) + "\n")
ach = [x for x in changes["A"] if x["case_id"] in {c["case_id"] for c in dil}]
# 1. pooled
P = ADV / "cases" / "views_pooled"
wl(P / "A" / "base_pooled.jsonl", [dict(u, repo="pooled") for u in base["A"]])
wl(P / "A" / "changes.jsonl", ach)
wl(P / "cases_public.jsonl", [dict(case_id=c["case_id"], repo="pooled", dataset="discovery", shape=c["shape"]) for c in dil])
# 2. own repo + ~500 distractors
held_claims = jl(CONF / "views" / "A" / "base_heldout.jsonl")
held_atomic = []
for r in ["calcom", "outline", "medusa", "redis", "fastapi", "sentry"]:
    for s in jl(E / "normalized" / "heldout" / r / "statements.jsonl"):
        if s.get("text"):
            held_atomic.append(dict(uid=s["sid"], obs_id=s["obs_id"], repo=r, text=s["text"]))
rng = random.Random(20261215)
rng.shuffle(held_atomic)
rows = []
n_d = {}
for repo in ["actual", "immich", "pocketbase", "temporal"]:
    own = [u for u in base["A"] if u["repo"] == repo]
    other = [u for u in base["A"] if u["repo"] != repo]
    fill = held_atomic[: 500 - len(other) - len(held_claims)]
    dis = [dict(uid="D:" + u["uid"], obs_id="D:" + u["obs_id"], text=u["text"]) for u in other + held_claims + fill]
    n_d[repo] = len(dis)
    rows += [dict(u, repo=repo + "+distractors") for u in own] + [dict(u, repo=repo + "+distractors") for u in dis]
D2 = ADV / "cases" / "views_distract"
wl(D2 / "A" / "base_distract.jsonl", rows)
wl(D2 / "A" / "changes.jsonl", ach)
wl(D2 / "cases_public.jsonl", [dict(case_id=c["case_id"], repo=c["repo"] + "+distractors", dataset="discovery", shape=c["shape"]) for c in dil])
print(f"cases {len(CASES)}; C/D subset {len(cd_ids)}; dilution cases {len(dil)}; distractors per repo {n_d}; "
      f"held-out atomic statements available {len(held_atomic)}")
