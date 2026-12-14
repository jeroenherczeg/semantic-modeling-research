"""Build data/discovery.json from the hand-written annotation files (*.ent, *.ann)
plus the verbatim fields of observations/_combined/discovery.jsonl.

Hand-written (judgment): statement boundaries, kind, modality, conditions, trigger,
facts, entity list, entity roles, statement->statement links.
Copied mechanically (verbatim): statement text (sentence spans of the claim), evidence,
epistemic, intent, uncertainty, conflicts, hard_to_model, detail, sha, repo, researcher.
"""
import json, re, sys, os, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from split import sentences

ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SRC = os.path.join(ROOT, "observations", "_combined", "discovery.jsonl")
OUT = os.path.join(HERE, "..", "data", "discovery.json")

ROLES = {"def": "defines", "rd": "reads", "wr": "writes", "cfg": "governed-by",
         "lim": "limits", "trg": "triggers", "act": "actor", "m": "mentions"}
KINDS = {"rule", "formula", "invariant", "transition", "limit", "permission", "nonguarantee",
         "sideeffect", "definition", "absence", "obligation", "open", "conflict"}
MODALITIES = {"is", "must", "must-not", "may", "only-if", "at-most", "at-least", "eventually", "unknown"}
LINKS = {"depends-on", "exception-of", "refines", "contradicts", "same-term", "jointly-imply", "contrasts"}
FACT = re.compile(r"^(\w+)\.(\w+)(?:\[([^\]]+)\])?\s*(>=|<=|!=|=|>|<)\s*(.+)$")
KEYED = re.compile(r"^(w|c|f|ep|in|u)=(.*)$", re.S)


def parse_fact(s, repo):
    m = FACT.match(s.strip())
    if not m:
        raise ValueError("bad fact: " + s)
    subj, attr, qual, op, val = m.groups()
    val = val.strip()
    unit = ""
    mm = re.match(r"^(\S+)\s+([A-Za-z]+)$", val)
    if mm:
        val, unit = mm.groups()
    return {"subject": f"{repo}:{subj}", "attr": attr, "qualifier": qual or "", "op": op, "value": val, "unit": unit}


def parse_repo(repo, obs_by_id):
    ents, stmts = [], []
    for line in open(os.path.join(HERE, repo + ".ent")):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        eid, kind, label, aliases = [p.strip() for p in line.split("|")]
        ents.append({"id": f"{repo}:{eid}", "repo": repo, "kind": kind, "label": label,
                     "aliases": [a.strip() for a in aliases.split(",") if a.strip()]})
    ent_ids = {e["id"] for e in ents}
    cur_obs, cur = None, None
    covered = collections.defaultdict(list)
    for ln, line in enumerate(open(os.path.join(HERE, repo + ".ann")), 1):
        line = line.rstrip("\n")
        if not line.strip():
            continue
        try:
            if line.startswith("@ "):
                cur_obs = line[2:].strip()
                assert cur_obs in obs_by_id, cur_obs
                sents = sentences(obs_by_id[cur_obs]["claim"])
                seq = 0
            elif line.startswith("s "):
                segs = [p.strip() for p in line[2:].split(" | ")]
                rng, kind, mod = segs[0].split()
                assert kind in KINDS, kind
                assert mod in MODALITIES, mod
                if rng == "*":
                    idx = list(range(len(sents)))
                elif "-" in rng:
                    a, b = rng.split("-"); idx = list(range(int(a), int(b) + 1))
                else:
                    idx = [int(rng)]
                covered[cur_obs] += idx
                seq += 1
                o = obs_by_id[cur_obs]
                cur = {"id": f"{cur_obs}.{seq}", "obs": cur_obs, "seq": seq, "repo": repo,
                       "text": " ".join(sents[i] for i in idx),
                       "kind": kind, "modality": mod,
                       "epistemic": o["epistemic"], "intent": o["intent"],
                       "trigger": "", "conditions": [], "facts": [], "about": [], "links": [], "uncertainty": ""}
                for tok in segs[1].split():
                    e, r = tok.rsplit(":", 1)
                    assert f"{repo}:{e}" in ent_ids, "unknown entity " + e
                    cur["about"].append({"entity": f"{repo}:{e}", "role": ROLES[r]})
                key = None
                for seg in segs[2:]:
                    for piece in seg.split(" ;; "):
                        m = KEYED.match(piece.strip())
                        if m:
                            key, val = m.group(1), m.group(2).strip()
                        else:
                            val = piece.strip()
                            assert key in ("c", "f"), "continuation without list key: " + piece
                        if key == "w": cur["trigger"] = val
                        elif key == "c": cur["conditions"].append(val)
                        elif key == "f": cur["facts"].append(parse_fact(val, repo))
                        elif key == "ep": assert val in ("explicit", "inferred", "unknown"); cur["epistemic"] = val
                        elif key == "in": assert val in ("intended", "observed", "unclear"); cur["intent"] = val
                        elif key == "u": cur["uncertainty"] = val
                for f in cur["facts"]:
                    assert f["subject"] in ent_ids, "fact on unknown entity " + f["subject"]
                stmts.append(cur)
            elif line.startswith("l "):
                parts = [p.strip() for p in line[2:].split(" | ")]
                typ, tgt = parts[0].split()
                assert typ in LINKS, typ
                cur["links"].append({"type": typ, "target": tgt, "note": parts[1] if len(parts) > 1 else ""})
            else:
                raise ValueError("unparsed line")
        except Exception as ex:
            raise SystemExit(f"{repo}.ann:{ln}: {ex!r}\n  {line}")
    for oid, idx in covered.items():
        n = len(sentences(obs_by_id[oid]["claim"]))
        assert sorted(idx) == list(range(n)), f"{oid}: sentences covered {sorted(idx)} of {n}"
    return ents, stmts


def main():
    global HERE
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--obs", default=SRC, help="observations .jsonl (evidence envelope)")
    ap.add_argument("--ann-dir", default=HERE, help="directory holding <repo>.ent and <repo>.ann")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--partial", action="store_true", help="allow observations without annotation (re-encoding samples)")
    args = ap.parse_args()
    obs = [json.loads(l) for l in open(args.obs) if l.strip()]
    obs_by_id = {o["id"]: o for o in obs}
    HERE = args.ann_dir
    repos = sorted(f[:-4] for f in os.listdir(args.ann_dir) if f.endswith(".ann"))
    entities, statements = [], []
    for repo in repos:
        e, s = parse_repo(repo, obs_by_id)
        entities += e; statements += s
    sids = {s["id"] for s in statements}
    for s in statements:
        for l in s["links"]:
            if args.partial and l["target"] not in sids:
                continue
            assert l["target"] in sids, f"{s['id']}: link to unknown {l['target']}"
            assert l["target"] != s["id"]
    enc = {o["id"] for o in obs} - {s["obs"] for s in statements}
    assert args.partial or not enc, f"observations not encoded: {sorted(enc)}"
    # losslessness: statement texts of an observation, in order, reproduce the claim
    by_obs = collections.defaultdict(list)
    for s in statements: by_obs[s["obs"]].append(s)
    for oid, ss in by_obs.items():
        joined = " ".join(x["text"] for x in sorted(ss, key=lambda x: x["seq"]))
        assert " ".join(joined.split()) == " ".join(obs_by_id[oid]["claim"].split()), oid
    observations = [{"id": o["id"], "repo": o["repo"], "sha": o["sha"], "researcher": o["researcher"],
                     "epistemic": o["epistemic"], "intent": o["intent"], "uncertainty": o["uncertainty"],
                     "conflicts": o["conflicts"], "hard_to_model": o["hard_to_model"],
                     "detail": o.get("detail") or {}, "evidence": o["evidence"]} for o in obs if o["id"] in by_obs]
    used = {a["entity"] for s in statements for a in s["about"]}
    unused = [e["id"] for e in entities if e["id"] not in used]
    if unused: print("unused entities:", unused)
    data = {"format": "hybrid-graph/1", "entities": entities, "observations": observations, "statements": statements}
    with open(args.out, "w") as f:
        json.dump(data, f, indent=1, ensure_ascii=False, sort_keys=True)
    n_about = sum(len(s["about"]) for s in statements); n_links = sum(len(s["links"]) for s in statements)
    print(f"observations={len(observations)} statements={len(statements)} entities={len(entities)} "
          f"about-edges={n_about} stmt-links={n_links} facts={sum(len(s['facts']) for s in statements)} "
          f"bytes={os.path.getsize(args.out)}")

if __name__ == "__main__":
    main()
