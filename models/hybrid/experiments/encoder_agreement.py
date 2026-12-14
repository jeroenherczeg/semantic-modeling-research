"""Experiment (e), consistency part: a second encoder (a separate agent that saw only ENCODING_GUIDE.md, the
claims and the existing entity list) re-encoded 16 observations. How much of the hand-made layer agrees?"""
import json, os, subprocess, sys
from collections import defaultdict
from common import HERE, DATA, save

def main():
    rd = os.path.join(HERE, "reencode")
    out = os.path.join(rd, "reencoded.json")
    src = os.path.join(HERE, "..", "..", "..", "observations", "_combined", "discovery.jsonl")
    r = subprocess.run([sys.executable, os.path.join(HERE, "..", "encoding", "build.py"), "--obs", src, "--ann-dir", rd, "--out", out, "--partial"],
                       capture_output=True, text=True)
    if r.returncode:
        print("second encoding did not validate:\n", r.stdout[-2000:], r.stderr[-2000:]); raise SystemExit(1)
    A = json.load(open(DATA)); B = json.load(open(out))
    sample = sorted({s["obs"] for s in B["statements"]})
    def by_obs(D):
        d = defaultdict(list)
        for s in D["statements"]:
            if s["obs"] in sample: d[s["obs"]].append(s)
        return d
    a, b = by_obs(A), by_obs(B)
    jac = lambda x, y: (len(x & y) / len(x | y)) if (x | y) else None   # None: neither encoder asserted anything
    rnd = lambda v: None if v is None else round(v, 2)
    STRONG = {"defines", "limits", "governed-by", "writes"}
    rows, agg = [], defaultdict(list)
    same_text = kind_ok = mod_ok = 0
    for o in sample:
        ta, tb = {s["text"]: s for s in a[o]}, {s["text"]: s for s in b[o]}
        common = set(ta) & set(tb)
        same_text += len(common)
        kind_ok += sum(ta[t]["kind"] == tb[t]["kind"] for t in common)
        mod_ok += sum(ta[t]["modality"] == tb[t]["modality"] for t in common)
        ents = lambda ss, strong=False: {x["entity"] for s in ss for x in s["about"] if not strong or x["role"] in STRONG}
        pairs = lambda ss: {(x["entity"], x["role"]) for s in ss for x in s["about"]}
        links = lambda ss, typed: {((l["type"],) if typed else ()) + (l["target"].rsplit(".", 1)[0],) for s in ss for l in s["links"] if l["target"].rsplit(".", 1)[0] != o}
        fkeys = lambda ss: {(f["subject"], f["attr"]) for s in ss for f in s["facts"]}
        fsubj = lambda ss: {(f["subject"], f["value"]) for s in ss for f in s["facts"]}
        row = {"obs": o, "statements": [len(a[o]), len(b[o])], "same_split": set(ta) == set(tb),
               "entity_jaccard": rnd(jac(ents(a[o]), ents(b[o]))) , "strong_entity_jaccard": rnd(jac(ents(a[o], True), ents(b[o], True))) ,
               "entity_role_jaccard": rnd(jac(pairs(a[o]), pairs(b[o]))) ,
               "link_target_jaccard": rnd(jac(links(a[o], False), links(b[o], False))) , "typed_link_jaccard": rnd(jac(links(a[o], True), links(b[o], True))) ,
               "links": [len(links(a[o], True)), len(links(b[o], True))],
               "fact_key_jaccard": rnd(jac(fkeys(a[o]), fkeys(b[o]))) , "fact_subject_value_jaccard": rnd(jac(fsubj(a[o]), fsubj(b[o]))) ,
               "facts": [sum(len(s["facts"]) for s in a[o]), sum(len(s["facts"]) for s in b[o])]}
        rows.append(row)
        for k, v in row.items():
            if isinstance(v, (int, float)) and not isinstance(v, bool): agg[k].append(v)
    summary = {"observations_compared": len(sample), "same_statement_split": f"{sum(r['same_split'] for r in rows)}/{len(rows)}",
               "statements_first_vs_second_encoder": [sum(r["statements"][0] for r in rows), sum(r["statements"][1] for r in rows)],
               "statements_with_identical_text": same_text, "kind_agreement_on_those": f"{kind_ok}/{same_text}", "modality_agreement_on_those": f"{mod_ok}/{same_text}",
               "links_first_vs_second_encoder": [sum(r["links"][0] for r in rows), sum(r["links"][1] for r in rows)],
               "facts_first_vs_second_encoder": [sum(r["facts"][0] for r in rows), sum(r["facts"][1] for r in rows)],
               **{"mean_" + k: round(sum(v) / len(v), 3) for k, v in agg.items()},
               "entities_added_by_second_encoder": len(B["entities"]) - sum(1 for e in A["entities"] if e["repo"] in ("pocketbase", "immich")),
               "caveat": "one second encoder, 16 observations, same model family as the first encoder; the second encoder was GIVEN the first encoder's entity list (without it, entity ids could not be compared at all) but not the existing fact keys"}
    save("e_encoder_agreement", {"summary": summary, "per_observation": rows})
    print(json.dumps(summary, indent=1))
    for r in rows: print(r)

if __name__ == "__main__":
    main()
