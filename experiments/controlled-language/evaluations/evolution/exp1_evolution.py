#!/usr/bin/env python3
"""Experiment 1 - evolution with ONE author (D1 before -> D1 after), ids blinded.
Scored at observation level against experiments/versioning/evolution/<repo>/expected_diff.json."""
import json
from collections import Counter

from common import FILES, PARTS, REPOS, VERS, load_units, text_sim_matrix, tok, wjson, assign
from matchers import PAIR_T, SAME_T, det_diff, llm_diff, obs_pairs, score_same_ids, unit_tally

# My own reading of which statements of each D1-MODIFIED observation carry the change (statement cuts of variant B/C;
# before and after were normalized by different normalizers who each saw one side only).
# (before statements: changed-or-gone / total, after statements: changed-or-new / total, comment)
LOCALIZATION_OWN_READING = {
    "ACT-E01": (1, 1, 1, 1, "the formula is ONE statement; the changed operand is its WHERE clause"),
    "ACT-E02": (1, 2, 1, 2, "n1 changed, n2 (not clamped) untouched: localized"),
    "ACT-E04": (2, 3, 3, 4, "n1 (writes 0) untouched; both consequence statements replaced by three new ones"),
    "ACT-E05": (3, 4, 4, 5, "only 'opens the hold-amount step' untouched; before.n2 ('Move to a category') has no "
                            "after counterpart although nothing about it changed (the after claim no longer mentions it)"),
    "ACT-E06": (1, 1, 1, 1, "one statement; its pattern also changed (conditional -> ubiquitous) with the normalizer"),
    "ACT-E09": (1, 1, 2, 2, "one statement became two"),
    "ACT-E11": (1, 1, 2, 2, "n1 changed; n2 is new and comes from a field other than the claim"),
    "PB-E01": (3, 4, 5, 6, "ONE condition changed, but it is repeated in three atomic statements, so three are "
                           "modified; plus two new statements; only the prohibition n1 is untouched"),
    "PB-E02": (3, 3, 4, 4, "every statement changed"),
    "PB-E09": (1, 1, 8, 8, "one prohibition became eight statements"),
}


def truth_of(repo):
    e = json.load(open(VERS / "evolution" / repo / "expected_diff.json"))
    t = {x["id"]: "added" for x in e["added"]}
    t.update({x["id"]: "modified" for x in e["modified"]})
    t.update({x["id"]: "unchanged" for x in e["unchanged"] + e["textually_different_functionally_unchanged"]})
    return t, e


def run_matchers(L, R, variant, task):
    res = {"text/exact": det_diff(L, R, variant, "text", same_rule="exact"),
           "text/thr": det_diff(L, R, variant, "text", same_rule="thr")}
    if variant in "BC":
        res["sig"] = det_diff(L, R, variant, "sig")
        res["sigtext"] = det_diff(L, R, variant, "sigtext")
    pairs, bad = llm_diff(L, R, variant, task)
    res["llm"] = pairs
    return res, bad


def within_obs(L, R, ids):
    """Oracle identity at observation level: inside each id, match statements by text and count what differs."""
    rows = {}
    for oid in ids:
        l, r = [u for u in L if u["obs"] == oid], [u for u in R if u["obs"] == oid]
        if not l or not r:
            continue
        M = text_sim_matrix(l, r)
        pairs = assign(M, PAIR_T)
        ident = sum(1 for i, j, _ in pairs if tok(l[i]["text"]) == tok(r[j]["text"]))
        near = sum(1 for i, j, s in pairs if s >= SAME_T)
        rows[oid] = {"before": len(l), "after": len(r), "paired": len(pairs), "token_identical": ident,
                     "sim_ge_%.2f" % SAME_T: near, "different_pattern": sum(1 for i, j, _ in pairs if l[i]["pattern"] != r[j]["pattern"]),
                     "different_concept_set": sum(1 for i, j, _ in pairs if set(l[i]["terms"]) != set(r[j]["terms"])),
                     "visible_as_changed_exact": len(l) + len(r) - 2 * ident,
                     "visible_as_changed_thr": len(l) + len(r) - 2 * near}
    return rows


def main():
    out = {"thresholds": {"pair": PAIR_T, "same": SAME_T, "note": "fixed before scoring"}, "repos": {}}
    for repo in REPOS:
        truth, exp = truth_of(repo)
        fb, fa = FILES[repo]["D1b"], FILES[repo]["D1a"]
        rr = {"truth_counts": dict(Counter(truth.values())), "variants": {}}
        for v in "ABC":
            L, R = load_units(fb, v, "L"), load_units(fa, v, "R")
            before_ids, after_ids = sorted({u["obs"] for u in L}), sorted({u["obs"] for u in R})
            res, bad = run_matchers(L, R, v, f"exp1_{repo}_{v}")
            vr = {"units_before": len(L), "units_after": len(R), "llm_unusable_pairs": bad, "matchers": {}}
            for name, pairs in res.items():
                op = obs_pairs(L, R, pairs, v)
                vr["matchers"][name] = {"unit_level": unit_tally(L, R, pairs),
                                        "obs_level": score_same_ids(op, before_ids, after_ids, truth)}
            # sweeps for the text matcher
            sw = {}
            for pt in (0.3, 0.4, 0.5, 0.6, 0.7, 0.8):
                for st in (0.8, 0.85, 0.9, 0.95, 0.99):
                    pairs = det_diff(L, R, v, "text", pair_t=pt, same_t=st)
                    s = score_same_ids(obs_pairs(L, R, pairs, v), before_ids, after_ids, truth)
                    sw[f"pair{pt}_same{st}"] = [s["pairs_correct"], s["pairs_wrong"], s["pairs_missed"],
                                                s["units_fully_correct"]]
            vr["text_sweep_[correct,wrong,missed,units_fully_correct]"] = sw
            if v in "BC":
                kept = [i for i in before_ids if i in after_ids]
                w = within_obs(L, R, kept)
                vr["within_observation_given_identity"] = w
                for kind in ("unchanged", "modified"):
                    ids = [i for i in kept if truth[i] == kind]
                    vr[f"given_identity_{kind}_obs"] = {
                        "observations": len(ids),
                        "statements_before": sum(w[i]["before"] for i in ids),
                        "statements_after": sum(w[i]["after"] for i in ids),
                        "pairs_token_identical": sum(w[i]["token_identical"] for i in ids),
                        "pairs_sim_ge_same_t": sum(w[i]["sim_ge_%.2f" % SAME_T] for i in ids),
                        "obs_with_all_statements_token_identical": sum(
                            1 for i in ids if w[i]["token_identical"] == w[i]["before"] == w[i]["after"]),
                        "statements_visible_as_changed_exact": sum(w[i]["visible_as_changed_exact"] for i in ids),
                        "statements_visible_as_changed_thr": sum(w[i]["visible_as_changed_thr"] for i in ids)}
                added = [i for i in after_ids if truth[i] == "added"]
                vr["statements_of_added_obs"] = sum(1 for u in R if u["obs"] in added)
                # strict signature facts
                from common import strict_sig
                sl, sr = Counter(map(lambda u: strict_sig(u, v), L)), Counter(map(lambda u: strict_sig(u, v), R))
                vr["strict_signature"] = {
                    "before_units_with_unique_signature": sum(1 for u in L if sl[strict_sig(u, v)] == 1),
                    "after_units_with_unique_signature": sum(1 for u in R if sr[strict_sig(u, v)] == 1),
                    "before_units_whose_signature_occurs_exactly_once_after": sum(
                        1 for u in L if sl[strict_sig(u, v)] == 1 and sr[strict_sig(u, v)] == 1),
                    "of_those_same_observation": sum(
                        1 for u in L if sl[strict_sig(u, v)] == 1 and sr[strict_sig(u, v)] == 1
                        and [x for x in R if strict_sig(x, v) == strict_sig(u, v)][0]["obs"] == u["obs"])}
            rr["variants"][v] = vr
        rr["localization_own_reading"] = {k: dict(zip(("before_changed", "before_total", "after_changed", "after_total", "comment"), val))
                                          for k, val in LOCALIZATION_OWN_READING.items() if truth.get(k) == "modified"}
        out["repos"][repo] = rr
    wjson(PARTS / "exp1.json", out)
    for repo, rr in out["repos"].items():
        print("==", repo, rr["truth_counts"])
        for v, vr in rr["variants"].items():
            for m, s in vr["matchers"].items():
                o, u = s["obs_level"], s["unit_level"]
                print(f"  {v} {m:10s} pairs ok/wrong/missed {o['pairs_correct']}/{o['pairs_wrong']}/{o['pairs_missed']}"
                      f"  fully-correct {o['units_fully_correct']}/{o['units_total']}  class {o['classification']}"
                      f"  obs-changed {o['obs_reported_changed']} (true {o['obs_truly_changed']})  units visible {u['reviewer_visible']}"
                      f" (mod {u['modified']} add {u['added']} rem {u['removed']})")


if __name__ == "__main__":
    main()
