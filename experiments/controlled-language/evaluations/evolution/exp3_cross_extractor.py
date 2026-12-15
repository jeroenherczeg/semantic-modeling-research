#!/usr/bin/env python3
"""Experiment 3 - evolution ACROSS extractors: X(before) -> the other X(after). No shared ids exist at all.
The expected picture is the D1 ground truth mapped through my reference alignments (reference_alignment_x_<repo>.jsonl):
upstream, nothing was removed; actual has 12 functional changes (7 modified, 5 added), pocketbase 5 (3 modified, 2 added)."""
from collections import Counter

from common import FILES, HERE, PARTS, REPOS, jl, load_units, wjson
from matchers import det_diff, llm_diff, obs_pairs, unit_tally


def ref_x(repo):
    rows = jl(HERE / f"reference_alignment_x_{repo}.jsonl")
    meta = rows[-1]
    return {r["x_before_obs"]: r for r in rows[:-1]}, set(meta["after_truly_new"]), set(meta["after_new_by_scope_only"])


def score(op, L, R, ref, new, scope_new):
    bo, ao = sorted({u["obs"] for u in L}), sorted({u["obs"] for u in R})
    pb = {b: (a, s) for (b, a), s in op.items()}
    paired_a = {a for (_, a) in op}
    s = Counter()
    cls = Counter()
    for b in bo:
        r = ref[b]
        if b in pb:
            a, st = pb[b]
            if a in r["x_after_obs"]:
                s["pairs_correct"] += 1
                cls[f"{r['expected']}->{st}"] += 1
            else:
                s["pairs_wrong"] += 1
        else:
            s["reported_removed"] += 1
            s["removed_where_reference_has_counterpart"] += bool(r["x_after_obs"])
            s["removed_where_other_extractor_did_not_describe_it"] += not r["x_after_obs"]
    s["pairs_missed"] = sum(1 for b in bo if ref[b]["x_after_obs"] and not (b in pb and pb[b][0] in ref[b]["x_after_obs"]))
    added = [a for a in ao if a not in paired_a]
    s["reported_added"] = len(added)
    s["added_truly_new_behavior"] = sum(1 for a in added if a in new)
    s["added_spurious"] = sum(1 for a in added if a not in new)
    s["added_spurious_scope_only"] = sum(1 for a in added if a in scope_new)
    s["truly_new_obs_total"] = len(new)
    s["reported_modified"] = sum(1 for v in op.values() if v == "modified")
    s["reported_unchanged"] = sum(1 for v in op.values() if v == "unchanged")
    s["spurious_removed"] = s["reported_removed"]          # upstream removed nothing
    out = {k: int(v) for k, v in sorted(s.items())}
    out["pair_classification_expected->reported"] = dict(sorted(cls.items()))
    out["obs_before"], out["obs_after"] = len(bo), len(ao)
    return out


def certainly_spurious(L, R, pairs, ref, new):
    """Statement level, conservative: a removed statement of an observation whose behavior I expect unchanged; an added
    statement of an observation that is neither new nor a counterpart of a modified observation."""
    li, rj = {i for i, _, _ in pairs}, {j for _, j, _ in pairs}
    mod_after = {a for r in ref.values() if r["expected"] == "modified" for a in r["x_after_obs"]}
    return {"removed_statements_of_expected_same_obs": sum(1 for i, u in enumerate(L) if i not in li and ref[u["obs"]]["expected"] == "same"),
            "removed_statements_total": len(L) - len(li),
            "added_statements_of_obs_not_new_not_modified": sum(1 for j, u in enumerate(R) if j not in rj and u["obs"] not in new and u["obs"] not in mod_after),
            "added_statements_total": len(R) - len(rj),
            "modified_statements_in_expected_same_obs": sum(1 for i, j, s in pairs if s == "modified" and ref[L[i]["obs"]]["expected"] == "same"),
            "modified_statements_total": sum(1 for _, _, s in pairs if s == "modified")}


def main():
    out = {"repos": {}, "d1_truth": {"actual": {"modified": 7, "added": 5, "removed": 0, "unchanged": 4},
                                     "pocketbase": {"modified": 3, "added": 2, "removed": 0, "unchanged": 7}}}
    for repo in REPOS:
        ref, new, scope_new = ref_x(repo)
        rr = {"expected_from_reference": dict(Counter(r["expected"] for r in ref.values())),
              "expected_basis": dict(Counter(r["basis"] for r in ref.values())),
              "after_truly_new": sorted(new), "after_new_by_scope_only": sorted(scope_new), "variants": {}}
        for v in "ABC":
            L, R = load_units(FILES[repo]["Xb"], v, "L"), load_units(FILES[repo]["Xa"], v, "R")
            res = {"text/thr": det_diff(L, R, v, "text")}
            if v in "BC":
                res["sigtext"] = det_diff(L, R, v, "sigtext")
            res["llm"], bad = llm_diff(L, R, v, f"exp3_{repo}_{v}")
            vr = {"llm_unusable_pairs": bad, "matchers": {}}
            for name, pairs in res.items():
                m = {"unit_level": unit_tally(L, R, pairs), "obs_level": score(obs_pairs(L, R, pairs, v), L, R, ref, new, scope_new)}
                if v in "BC":
                    m["unit_level_certainly_spurious"] = certainly_spurious(L, R, pairs, ref, new)
                if name == "llm":
                    m["unit_level"]["removed_if_n_to_1_claims_are_not_counted_as_removed"] = (
                        m["unit_level"]["removed"] - bad["right_unit_already_claimed"])
                vr["matchers"][name] = m
            rr["variants"][v] = vr
        out["repos"][repo] = rr
    wjson(PARTS / "exp3.json", out)
    for repo, rr in out["repos"].items():
        print("==", repo, rr["expected_from_reference"])
        for v, vr in rr["variants"].items():
            for m, s in vr["matchers"].items():
                o, u = s["obs_level"], s["unit_level"]
                print(f"  {v} {m:9s} obs: pairs ok/wrong/missed {o.get('pairs_correct',0)}/{o.get('pairs_wrong',0)}/{o['pairs_missed']} "
                      f"unch {o['reported_unchanged']} mod {o['reported_modified']} added {o['reported_added']} (new {o['added_truly_new_behavior']}, spurious {o['added_spurious']}) "
                      f"removed {o.get('reported_removed',0)} | {o['pair_classification_expected->reported']}")
                print(f"      units: {u}", s.get("unit_level_certainly_spurious", ""))


if __name__ == "__main__":
    main()
