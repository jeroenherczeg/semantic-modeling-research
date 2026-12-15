#!/usr/bin/env python3
"""Experiment 2 - re-extraction of the SAME commit by different extractors (D1 vs X).
Everything here is measured against reference_alignment_<pair>.jsonl, which is my own judgment."""
from collections import Counter

import numpy as np

from common import (FIRM, HERE, NORM, PARTS, concept_set, jaccard, jl, load_obs, load_units, wjson)
from matchers import PAIR_T, llm_align, sim_matrix
from common import assign

PAIRS = ["actual_before", "actual_after", "pocketbase_before", "pocketbase_after"]
REL = ("1:1", "1:n", "n:1", "n:m", "partial", "none")


def ref_of(pair):
    rows = jl(HERE / f"reference_alignment_{pair}.jsonl")
    obs = {r["d1_obs"]: r for r in rows}
    st = {sid: dict(s, obs=r["d1_obs"]) for r in rows for sid, s in r["statements"].items()}
    return rows[0]["d1_file"], rows[0]["x_file"], obs, st


def shares(rel_counter, n):
    c = {k: rel_counter.get(k, 0) for k in REL}
    c["total"] = n
    c["exact_1to1"] = c["1:1"]
    c["cut_differently"] = c["1:n"] + c["n:1"] + c["n:m"] + c["partial"]
    c["no_counterpart"] = c["none"]
    return c


def recover(L, R, ref, variant, kinds, task):
    """ref: {left sid: set(right sids)} (empty set = no counterpart)."""
    out = {}
    ridx = {u["sid"]: j for j, u in enumerate(R)}
    has = [i for i, u in enumerate(L) if ref[u["sid"]]]
    non = [i for i, u in enumerate(L) if not ref[u["sid"]]]
    for kind in kinds:
        M = sim_matrix(L, R, variant, kind)
        order = np.argsort(-M, axis=1, kind="stable")
        top1 = sum(1 for i in has if R[order[i, 0]]["sid"] in ref[L[i]["sid"]])
        top3 = sum(1 for i in has if any(R[j]["sid"] in ref[L[i]["sid"]] for j in order[i, :3]))
        ties = sum(1 for i in has if np.sum(M[i] == M[i].max()) > 1)
        pred = {i: j for i, j, _ in assign(M, PAIR_T)}
        out[kind] = {
            "with_ref": len(has), "without_ref": len(non), "top1_hit": top1, "top3_hit": top3,
            "top1_tied_best_score": ties,
            "assigned_correct": sum(1 for i in has if i in pred and R[pred[i]]["sid"] in ref[L[i]["sid"]]),
            "assigned_wrong": sum(1 for i in has if i in pred and R[pred[i]]["sid"] not in ref[L[i]["sid"]]),
            "assigned_missed": sum(1 for i in has if i not in pred),
            "no_ref_but_matched": sum(1 for i in non if i in pred),
            "no_ref_and_unmatched": sum(1 for i in non if i not in pred)}
    al = llm_align(L, R, variant, task)
    tp = fp = fn = 0
    hit = exact = none_ok = none_bad = miss = 0
    for i, u in enumerate(L):
        got = {R[j]["sid"] for j in al.get(i, ([], "none"))[0]}
        want = ref[u["sid"]]
        tp += len(got & want); fp += len(got - want); fn += len(want - got)
        if want:
            hit += bool(got & want); exact += got == want; miss += not got
        else:
            none_ok += not got; none_bad += bool(got)
    out["llm"] = {"with_ref": len(has), "without_ref": len(non), "any_hit": hit, "set_exact": exact,
                  "llm_says_none_but_ref_exists": miss, "no_ref_and_unmatched": none_ok, "no_ref_but_matched": none_bad,
                  "links_tp": tp, "links_fp": fp, "links_fn": fn, "units_answered": len(al)}
    return out


def main():
    out = {"pairs": {}, "note": "reference = researcher's own alignment; B and C share statement cuts and sids, so their "
                                "reference shares are identical by construction"}
    for pair in PAIRS:
        fd, fx, robs, rst = ref_of(pair)
        pr = {"d1_file": fd, "x_file": fx}
        # ---- sanity: every referenced id exists
        xo = {o["id"] for o in load_obs(fx)}
        xs = {s["sid"] for s in jl(NORM / fx / "statements.jsonl")}
        ds = {s["sid"] for s in jl(NORM / fd / "statements.jsonl")}
        assert set(rst) == ds, (pair, set(rst) ^ ds)
        assert all(x in xo for r in robs.values() for x in r["x_obs_primary"] + r["x_obs_secondary"])
        assert all(x in xs for s in rst.values() for x in s["x_sids"]), pair
        assert [s["sid"] for s in jl(NORM / fd / "statements_C.jsonl")] == [s["sid"] for s in jl(NORM / fd / "statements.jsonl")]
        # ---- reference shares
        pr["reference_A_observations"] = shares(Counter(r["relation"] for r in robs.values()), len(robs))
        pr["reference_BC_statements"] = shares(Counter(s["relation"] for s in rst.values()), len(rst))
        cov = [s for s in rst.values() if robs[s["obs"]]["coverage"] != "none"]
        pr["reference_BC_statements_of_covered_obs"] = shares(Counter(s["relation"] for s in cov), len(cov))
        pr["reference_confidence"] = {"A": dict(Counter(r["confidence"] for r in robs.values())),
                                      "BC": dict(Counter(s["confidence"] for s in rst.values()))}
        used_o = {x for r in robs.values() for x in r["x_obs_primary"]}
        used_s = {x for s in rst.values() for x in s["x_sids"]}
        pr["x_side"] = {"x_obs": len(xo), "x_obs_with_d1_counterpart": len(used_o), "x_statements": len(xs),
                        "x_statements_with_d1_counterpart": len(used_s),
                        "x_statements_in_counterpart_obs": sum(1 for s in xs if s.rsplit(".", 1)[0] in used_o)}
        # ---- matchers
        pr["recovery"] = {}
        for v in "ABC":
            L, R = load_units(fd, v, "L"), load_units(fx, v, "R")
            if v == "A":
                ref = {k: set(r["x_obs_primary"]) for k, r in robs.items()}
                kinds = ["text"]
            else:
                ref = {k: set(s["x_sids"]) for k, s in rst.items()}
                kinds = ["text", "sig", "sigtext"]
            pr["recovery"][v] = recover(L, R, ref, v, kinds, f"exp2_{pair}_{v}")
        # ---- does the glossary give the two independent normalizers the same term ids?
        B = {s["sid"]: s for f in (fd, fx) for s in jl(NORM / f / "statements.jsonl")}
        C = {s["sid"]: s for f in (fd, fx) for s in jl(NORM / f / "statements_C.jsonl")}
        cs = lambda s, firm: frozenset(t["concept"] for t in s["terms"] if (not firm or t.get("mapping") in FIRM))
        links = [(d, x, s["relation"]) for d, s in rst.items() for x in s["x_sids"]]
        g = {}
        for name, sel in (("links_1to1", [l for l in links if l[2] == "1:1"]), ("links_all", links)):
            jc_firm = [jaccard(cs(C[d], True), cs(C[x], True)) for d, x, _ in sel]
            jc_all = [jaccard(cs(C[d], False), cs(C[x], False)) for d, x, _ in sel]
            jb = [jaccard(cs(B[d], False), cs(B[x], False)) for d, x, _ in sel]
            g[name] = {"n": len(sel),
                       "C_identical_firm_term_set": sum(1 for d, x, _ in sel if cs(C[d], True) == cs(C[x], True) and cs(C[d], True)),
                       "C_both_empty_firm_term_set": sum(1 for d, x, _ in sel if not cs(C[d], True) and not cs(C[x], True)),
                       "C_share_at_least_one_firm_term": sum(1 for d, x, _ in sel if cs(C[d], True) & cs(C[x], True)),
                       "C_firm_jaccard_ge_0.5": sum(1 for j in jc_firm if j >= 0.5),
                       "C_mean_firm_jaccard": round(float(np.mean(jc_firm)), 3) if sel else None,
                       "C_mean_all_mapping_jaccard": round(float(np.mean(jc_all)), 3) if sel else None,
                       "B_identical_own_concept_set": sum(1 for d, x, _ in sel if cs(B[d], False) == cs(B[x], False) and cs(B[d], False)),
                       "B_share_at_least_one_own_concept": sum(1 for d, x, _ in sel if cs(B[d], False) & cs(B[x], False)),
                       "B_mean_own_concept_jaccard": round(float(np.mean(jb)), 3) if sel else None}
        # background: non-linked statement pairs
        linked = {(d, x) for d, x, _ in links}
        dl = [s for s in rst]
        xl = sorted(xs)
        bg_c = [jaccard(cs(C[d], True), cs(C[x], True)) for d in dl for x in xl if (d, x) not in linked]
        bg_b = [jaccard(cs(B[d], False), cs(B[x], False)) for d in dl for x in xl if (d, x) not in linked]
        g["background_non_linked_pairs"] = {"n": len(bg_c), "C_mean_firm_jaccard": round(float(np.mean(bg_c)), 3),
                                            "C_firm_jaccard_ge_0.5": sum(1 for j in bg_c if j >= 0.5),
                                            "B_mean_own_concept_jaccard": round(float(np.mean(bg_b)), 3)}
        mp = {}
        for f in (fd, fx):
            mp[f] = dict(Counter(t.get("mapping") for s in jl(NORM / f / "statements_C.jsonl") for t in s["terms"]))
            mp[f]["statements_without_firm_term"] = sum(1 for s in jl(NORM / f / "statements_C.jsonl") if not cs(s, True))
        g["mapping_labels"] = mp
        pr["glossary_signature"] = g
        out["pairs"][pair] = pr
    # totals
    tot = {}
    for key in ("reference_A_observations", "reference_BC_statements", "reference_BC_statements_of_covered_obs"):
        c = Counter()
        for p in out["pairs"].values():
            c.update(p[key])
        tot[key] = dict(c)
    out["totals"] = tot
    wjson(PARTS / "exp2.json", out)
    for pair, p in out["pairs"].items():
        print("==", pair)
        for key in ("reference_A_observations", "reference_BC_statements", "reference_BC_statements_of_covered_obs"):
            c = p[key]
            print(f"  {key}: 1:1 {c['exact_1to1']}/{c['total']}  cut differently {c['cut_differently']}  none {c['no_counterpart']}  {dict((k, c[k]) for k in REL)}")
        for v, r in p["recovery"].items():
            for m, s in r.items():
                print("   ", v, m, s)
        print("   glossary", p["glossary_signature"]["links_1to1"], p["glossary_signature"]["background_non_linked_pairs"])
    print(tot)


if __name__ == "__main__":
    main()
