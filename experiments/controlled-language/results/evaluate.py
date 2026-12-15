#!/usr/bin/env python3
"""Independent evaluator: recompute every reported metric of the controlled-language experiment
from the raw output files and write results/summary.json.

Run from the repository root:  .venv/bin/python experiments/controlled-language/results/evaluate.py

Stdlib only. Reads everything, writes only results/summary.json. Makes no LLM call and re-runs no
experiment; the only subprocess is the frozen linter rules/lint.py (read-only, prints counts).

Conventions in summary.json
- every ratio is {"n": numerator, "d": denominator, "pct": percentage or null}
- top-level sections `mechanical` and `llm_judged`; every metric group carries `_meta`:
  set, judgment_by (who produced the underlying judgment), identical_cases (is the cross-variant
  comparison on the same test items), source (raw files used), recomputed (true = from raw rows,
  false = copied from an aggregate file because the raw rows do not exist on disk)
- `discrepancies`: machine-found differences between this recomputation and existing aggregates/logs
"""
import collections
import glob
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
E = HERE.parent                      # experiments/controlled-language
ROOT = E.parents[1]                  # repository root
OUT = HERE / "summary.json"

DISC_REPOS = ["actual", "immich", "pocketbase", "temporal"]
HELD_REPOS = ["calcom", "fastapi", "medusa", "outline", "redis", "sentry"]
MODEL_DIR = {"B": "syntax-only", "C": "ubiquitous-language", "D": "typed-extensions"}
DISCREPANCIES = []


# ----------------------------------------------------------------------------- helpers
def jl(p):
    with open(p) as f:
        return [json.loads(l) for l in f if l.strip()]


def jload(p):
    with open(p) as f:
        return json.load(f)


def fr(n, d):
    return {"n": n, "d": d, "pct": (round(100.0 * n / d, 1) if d else None)}


def wilson(n, d, z=1.96):
    if not d:
        return None
    p = n / d
    den = 1 + z * z / d
    c = (p + z * z / (2 * d)) / den
    h = z * math.sqrt(p * (1 - p) / d + z * z / (4 * d * d)) / den
    return [round(100 * max(0, c - h), 1), round(100 * min(1, c + h), 1)]


def frw(n, d):
    x = fr(n, d)
    x["wilson95_pct"] = wilson(n, d)
    return x


def mcnemar_exact(b, c):
    """two-sided exact binomial p for discordant counts b, c"""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = sum(math.comb(n, i) for i in range(0, k + 1)) / 2 ** n
    return round(min(1.0, 2 * p), 4)


def mean(xs, nd=1):
    xs = list(xs)
    return round(sum(xs) / len(xs), nd) if xs else None


def meta(set_, judgment_by, identical_cases, source, recomputed=True, note=None):
    m = {"set": set_, "judgment_by": judgment_by, "identical_cases": identical_cases, "source": source, "recomputed": recomputed}
    if note:
        m["note"] = note
    return m


def disc(where, mine, theirs, what, note=""):
    DISCREPANCIES.append({"where": where, "what": what, "recomputed": mine, "reported": theirs, "note": note})


CHECKS = {"run": 0, "passed": 0}


def check(where, what, mine, theirs, note=""):
    CHECKS["run"] += 1
    CHECKS["passed"] += mine == theirs
    if mine != theirs:
        disc(where, mine, theirs, what, note)
        return False
    return True


def rel(p):
    return os.path.relpath(str(p), str(ROOT))


# ----------------------------------------------------------------------------- 1. baseline reproduction
def baseline_reproduction():
    out = {"_meta": meta("discovery + held-out", "none (deterministic harness)", True,
                         "evaluations/baseline/stored_*.json vs evaluations/baseline/rerun/*/natural-language/harness.json")}
    for s in ("discovery", "heldout"):
        stored = jload(E / f"evaluations/baseline/stored_{s}.json")
        rerun = jload(E / f"evaluations/baseline/rerun/{s}/natural-language/harness.json")
        diffs, same = [], 0

        def walk(a, b, path):
            nonlocal same
            if isinstance(a, dict) and isinstance(b, dict):
                for k in sorted(set(a) | set(b)):
                    if k not in a or k not in b:
                        diffs.append({"path": path + "/" + k, "stored": a.get(k, "<absent>") if not isinstance(a.get(k), (dict, list)) else "<object>",
                                      "rerun": b.get(k, "<absent>") if not isinstance(b.get(k), (dict, list)) else "<object>"})
                    else:
                        walk(a[k], b[k], path + "/" + k)
            elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
                for i, (x, y) in enumerate(zip(a, b)):
                    walk(x, y, f"{path}[{i}]")
            else:
                if a == b:
                    same += 1
                else:
                    diffs.append({"path": path, "stored": a if not isinstance(a, (dict, list)) else "<object>", "rerun": b if not isinstance(b, (dict, list)) else "<object>"})
        walk(stored, rerun, "")
        timing = re.compile(r"seconds|_ms|/data$|/tag$|search_ms")
        nondet = [d for d in diffs if timing.search(d["path"])]
        real = [d for d in diffs if not timing.search(d["path"])]
        out[s] = {"leaves_identical": same, "leaves_differing_timing_or_path": len(nondet), "leaves_differing_other": len(real),
                  "other_differences": real[:40],
                  "retrieval_stored": stored["retrieval"]["summary"], "retrieval_rerun": rerun["retrieval"]["summary"],
                  "contradictions_stored": (stored.get("contradictions") or {}).get("summary"),
                  "scenarios_merge_only_stored": ((stored.get("scenarios") or {}).get("summary") or {}).get("merge_only")}
        if real:
            disc(f"baseline/{s}", len(real), 0, "non-timing leaves that differ between stored and rerun harness output")
    return out


# ----------------------------------------------------------------------------- 2. normalization
def load_norm(base, repos):
    d = {}
    for r in repos:
        p = E / base / r
        rec = {"obs": jl(p / "observations.jsonl"), "B": jl(p / "statements.jsonl")}
        for v, fn in (("C", "statements_C.jsonl"), ("D", "statements_D.jsonl")):
            rec[v] = jl(p / fn) if (p / fn).exists() else None
        rec["map"] = jload(p / "mapping_report.json") if (p / "mapping_report.json").exists() else None
        rec["vocab"] = jl(p / "local_vocabulary.jsonl") if (p / "local_vocabulary.jsonl").exists() else []
        rec["failures"] = jl(p / "failures.jsonl") if (p / "failures.jsonl").exists() else None
        rec["dir"] = p
        d[r] = rec
    return d


def obs_strings(o):
    parts = {"claim": [o.get("claim") or ""], "uncertainty": [], "conflicts": [], "detail": []}

    def strs(x, acc):
        if isinstance(x, str):
            acc.append(x)
        elif isinstance(x, dict):
            for v in x.values():
                strs(v, acc)
        elif isinstance(x, list):
            for v in x:
                strs(v, acc)
    strs(o.get("uncertainty"), parts["uncertainty"])
    strs(o.get("conflicts"), parts["conflicts"])
    strs(o.get("detail"), parts["detail"])
    return parts


def lint(stm, obsrec, src):
    try:
        r = subprocess.run([sys.executable, str(E / "rules/lint.py"), str(stm), str(obsrec), str(src), "--subset", "--quiet"],
                           capture_output=True, text=True, timeout=300)
        m = re.search(r"errors:\s*(\d+)\s+warnings:\s*(\d+)", r.stdout)
        return {"errors": int(m.group(1)), "warnings": int(m.group(2))} if m else {"errors": None, "warnings": None, "note": "linter output not parsed"}
    except Exception as ex:  # pragma: no cover
        return {"errors": None, "warnings": None, "note": f"linter not run: {ex}"}


def normalization(set_, base, repos, srcfile, team):
    N = load_norm(base, repos)
    src = {o["id"]: o for o in jl(ROOT / srcfile)}
    obs = [o for r in repos for o in N[r]["obs"]]
    B = [s for r in repos for s in N[r]["B"]]
    C = [s for r in repos for s in (N[r]["C"] or [])]
    D = [s for r in repos for s in (N[r]["D"] or [])]
    nobs = len(obs)
    cnt = collections.Counter(o["normalizable"] for o in obs)
    per_obs = collections.Counter(s["obs_id"] for s in B)
    # provenance
    span_ok = span_tot = 0
    st_claim_only = st_no_claim = st_no_span = 0
    for s in B:
        parts = obs_strings(src[s["obs_id"]])
        allstr = [x for v in parts.values() for x in v]
        in_claim = False
        for sp in s.get("source_spans") or []:
            span_tot += 1
            if any(sp in x for x in allstr):
                span_ok += 1
            if sp in parts["claim"][0]:
                in_claim = True
        if not s.get("source_spans"):
            st_no_span += 1
        if not in_claim:
            st_no_claim += 1
    obs_in_src = sum(1 for o in obs if o["obs_id"] in src)
    lint_tot = {"errors": 0, "warnings": 0}
    for r in repos:
        lr = lint(N[r]["dir"] / "statements.jsonl", N[r]["dir"] / "observations.jsonl", ROOT / srcfile)
        for k in lint_tot:
            lint_tot[k] = None if (lint_tot[k] is None or lr[k] is None) else lint_tot[k] + lr[k]
    out = {
        "team": team,
        "source_observations": len([o for o in src.values() if o.get("repo") in repos]) if any("repo" in o for o in src.values()) else len(src),
        "observation_records": nobs,
        "observations_with_statements": fr(sum(1 for o in obs if per_obs.get(o["obs_id"], 0) > 0), nobs),
        "normalizable_full": fr(cnt["full"], nobs), "normalizable_partial": fr(cnt["partial"], nobs), "normalizable_none": fr(cnt["none"], nobs),
        "observations_with_residual_text": fr(sum(1 for o in obs if o.get("residual")), nobs),
        "residual_passages": sum(len(o.get("residual") or []) for o in obs),
        "observations_with_dropped_text": fr(sum(1 for o in obs if o.get("dropped")), nobs),
        "dropped_passages": sum(len(o.get("dropped") or []) for o in obs),
        "detail_field_not_normalized": fr(sum(1 for o in obs if o.get("detail_normalized") is False), nobs),
        "source_observations_with_nonempty_detail": fr(sum(1 for o in obs if src[o["obs_id"]].get("detail")), nobs),
        "statements": len(B),
        "statements_per_observation": {"mean": round(len(B) / nobs, 2), "min": min(per_obs.get(o["obs_id"], 0) for o in obs), "max": max(per_obs.values())},
        "n_statements_field_matches_file": fr(sum(1 for o in obs if o["n_statements"] == per_obs.get(o["obs_id"], 0)), nobs),
        "source_spans_exact_substring": fr(span_ok, span_tot),
        "statements_without_any_span_in_claim": fr(st_no_claim, len(B)),
        "statements_without_span": fr(st_no_span, len(B)),
        "lint_frozen_linter": lint_tot,
        "decisions_self_reported_normalization": {"total": sum(o.get("decisions") or 0 for o in obs), "per_observation_mean": round(sum(o.get("decisions") or 0 for o in obs) / nobs, 1),
                                                  "max": max(o.get("decisions") or 0 for o in obs), "per_statement": round(sum(o.get("decisions") or 0 for o in obs) / max(1, len(B)), 2)},
        "statements_with_assumptions": fr(sum(1 for s in B if s.get("assumptions")), len(B)),
        "statements_with_ambiguities": fr(sum(1 for s in B if s.get("ambiguities")), len(B)),
        "assumption_strings": sum(len(s.get("assumptions") or []) for s in B), "ambiguity_strings": sum(len(s.get("ambiguities") or []) for s in B),
        "confidence": dict(collections.Counter(s.get("confidence") for s in B)),
        "modality": dict(collections.Counter(s.get("modality") for s in B)),
        "modality_MUST_or_MUST_NOT": fr(sum(1 for s in B if s.get("modality") in ("MUST", "MUST NOT")), len(B)),
        "modality_OBSERVED_or_OBSERVED_NOT": fr(sum(1 for s in B if s.get("modality") in ("OBSERVED", "OBSERVED NOT")), len(B)),
        "pattern": dict(collections.Counter(s.get("pattern") for s in B)),
        "pattern_EARS(ubiquitous,event,state,conditional)": fr(sum(1 for s in B if s.get("pattern") in ("ubiquitous", "event", "state", "conditional")), len(B)),
        "statements_from_voice_of_a_source(status_basis=voice)": fr(sum(1 for s in B if s.get("status_basis") == "voice"), len(B)),
        "conflicts_with_relations_inside_base": sum(1 for s in B for r in s.get("relations") or [] if r.get("type") == "conflicts-with"),
        "epistemic": dict(collections.Counter(s.get("epistemic") for s in B)),
        "relations": sum(len(s.get("relations") or []) for s in B),
        "local_vocabulary_concepts": sum(len(N[r]["vocab"]) for r in repos),
        "per_repo": {r: {"observations": len(N[r]["obs"]), "statements": len(N[r]["B"]), "decisions": sum(o.get("decisions") or 0 for o in N[r]["obs"]),
                         "normalizable": dict(collections.Counter(o["normalizable"] for o in N[r]["obs"]))} for r in repos},
    }
    if C:
        mp = collections.Counter(t.get("mapping") for s in C for t in s.get("terms") or [])
        tot = sum(mp.values())
        by_sid_B = {s["sid"]: s for s in B}
        out["variant_C"] = {
            "statements": len(C), "same_sids_as_B": fr(sum(1 for s in C if s["sid"] in by_sid_B), len(C)),
            "statements_text_rewritten_vs_B": fr(sum(1 for s in C if s["sid"] in by_sid_B and s["text"] != by_sid_B[s["sid"]]["text"]), len(C)),
            "term_mentions": tot, "by_mapping": {k: fr(v, tot) for k, v in sorted(mp.items(), key=lambda kv: -kv[1])},
            "firm_mentions(exact,alias,subtype)": fr(mp["exact"] + mp["alias"] + mp["subtype"], tot),
            "unmapped_mentions": fr(mp["unmapped"], tot),
            "statements_without_firm_term": fr(sum(1 for s in C if not any(t.get("mapping") in ("exact", "alias", "subtype") for t in s.get("terms") or [])), len(C)),
            "distinct_glossary_terms_used": len({t["concept"] for s in C for t in s.get("terms") or [] if not str(t["concept"]).startswith("new:")}),
            "distinct_new_terms_proposed": len({t["concept"] for s in C for t in s.get("terms") or [] if str(t["concept"]).startswith("new:")}),
            "decisions_self_reported_mapping": {"total": sum((N[r]["map"] or {}).get("decisions") or 0 for r in repos if isinstance((N[r]["map"] or {}).get("decisions"), int)),
                                                "per_repo": {r: (N[r]["map"] or {}).get("decisions") for r in repos},
                                                "note": "mappers used different counting rules (distinct vs instances); totals are not comparable across mappers"},
            "glossary_problems_reported_by_mappers": sum(len((N[r]["map"] or {}).get("glossary_problems") or []) for r in repos),
        }
    if D:
        kinds = collections.Counter(a.get("kind") for s in D for a in s.get("typed") or [])
        jc = {}
        for r in repos:
            p = N[r]["dir"] / "TYPED_NOTES.md"
            if p.exists():
                t = p.read_text()
                m = re.search(r"Judgment calls[:* ]*\s*(\d+)", t) or re.search(r"Judgment calls\s*\n+\s*(\d+) in total", t)
                jc[r] = int(m.group(1)) if m else None
        out["variant_D"] = {
            "statements": len(D), "statements_with_typed": fr(sum(1 for s in D if s.get("typed")), len(D)),
            "typed_assertions": sum(len(s.get("typed") or []) for s in D), "typed_by_kind": dict(kinds),
            "judgment_calls_self_reported_typed_notes": jc,
            "judgment_calls_note": "parsed from TYPED_NOTES.md headings; null = the notes list calls without a count",
        }
    if any(N[r]["failures"] is not None for r in repos):
        fl = [f for r in repos for f in (N[r]["failures"] or [])]
        out["recorded_failures"] = {"total": len(fl), "by_severity": dict(collections.Counter(f.get("severity") for f in fl)),
                                    "observations_with_lossy_failure": fr(len({f["obs_id"] for f in fl if f.get("severity") == "lossy"}), nobs),
                                    "observations_with_any_failure": fr(len({f["obs_id"] for f in fl}), nobs),
                                    "per_repo": {r: dict(collections.Counter(f.get("severity") for f in (N[r]["failures"] or []))) for r in repos}}
    return out, N


# ----------------------------------------------------------------------------- 3. agreement
def agreement(NA, NC):
    A = {s["sid"]: s for r in DISC_REPOS for s in NA[r]["B"]}
    C = {s["sid"]: s for r in DISC_REPOS for s in NC[r]["B"]}
    AC = {s["sid"]: s for r in DISC_REPOS for s in NA[r]["C"]}
    CC = {s["sid"]: s for r in DISC_REPOS for s in NC[r]["C"]}
    oa = collections.Counter(s["obs_id"] for s in A.values())
    oc = collections.Counter(s["obs_id"] for s in C.values())
    obs_ids = sorted(set(oa) | set(oc) | {o["obs_id"] for r in DISC_REPOS for o in NA[r]["obs"]})
    norm = lambda t: re.sub(r"[\'\"`‘’“”]", "", t).lower().strip()
    same_sid = sorted(set(A) & set(C))
    mech = {
        "_meta": meta("discovery (all 153 observations)", "none (mechanical comparison of two teams' files)", True,
                      "normalized/discovery/{A,C}/*/statements.jsonl",
                      note="team A is the rule designer's side and could see the 32-observation pilot; both teams share rules with worked examples"),
        "statements": {"A": len(A), "C": len(C)},
        "observations_same_statement_count": fr(sum(1 for o in obs_ids if oa.get(o, 0) == oc.get(o, 0)), len(obs_ids)),
        "observations_statement_count_within_one": fr(sum(1 for o in obs_ids if abs(oa.get(o, 0) - oc.get(o, 0)) <= 1), len(obs_ids)),
        "same_sid_statements_identical_text": fr(sum(1 for s in same_sid if A[s]["text"] == C[s]["text"]), len(same_sid)),
        "same_sid_statements_identical_text_ignoring_quotes_case": fr(sum(1 for s in same_sid if norm(A[s]["text"]) == norm(C[s]["text"])), len(same_sid)),
        "statements_A_with_identical_text_anywhere_in_C": fr(len({norm(s["text"]) for s in A.values()} & {norm(s["text"]) for s in C.values()}), len(A)),
        "same_sid_same_modality_field": fr(sum(1 for s in same_sid if A[s]["modality"] == C[s]["modality"]), len(same_sid)),
        "same_sid_same_pattern_field": fr(sum(1 for s in same_sid if A[s]["pattern"] == C[s]["pattern"]), len(same_sid)),
        "normalizable_label_same": fr(sum(1 for r in DISC_REPOS for o in NA[r]["obs"]
                                          if {x["obs_id"]: x["normalizable"] for x in NC[r]["obs"]}.get(o["obs_id"]) == o["normalizable"]), len(obs_ids)),
        "note": "same sid does not imply same rule when the cut differs; positional pairing is a crude proxy",
    }
    # judge alignment (LLM-judged)
    V = jl(E / "evaluations/agreement/alignment_verdicts.jsonl")
    cat_a = collections.Counter()
    cat_c = collections.Counter()
    relc = collections.Counter()
    for v in V:
        for p in v["pairs"]:
            relc[p["relation"]] += 1
            key = {"equivalent": "equivalent_1to1", "equivalent-different-split": "in_different_split_group",
                   "same-rule-different-meaning": "different_meaning", "same-rule-different-status": "different_status"}[p["relation"]]
            cat_a[key] += len(p["a"])
            cat_c[key] += len(p["c"])
        cat_a["unmatched"] += len(v.get("only_a") or [])
        cat_c["unmatched"] += len(v.get("only_c") or [])
    na = sum(v["n_a"] for v in V)
    nc = sum(v["n_c"] for v in V)
    zero = [v["obs_id"] for v in V if all(p["relation"] == "equivalent" for p in v["pairs"]) and not v.get("only_a") and not v.get("only_c") and not v.get("meaning_differences")]
    only_split = [v["obs_id"] for v in V if all(p["relation"] in ("equivalent", "equivalent-different-split") for p in v["pairs"]) and not v.get("only_a") and not v.get("only_c") and not v.get("meaning_differences")]
    md = [m for v in V for m in v.get("meaning_differences") or []]
    judge = {
        "_meta": meta("discovery (80 sampled non-pilot observations, 20 per repository)", "one judge agent (lead's model family), single pass, no second rater", True,
                      "evaluations/agreement/alignment_verdicts.jsonl"),
        "observations": len(V),
        "statements": {"A": na, "C": nc},
        "sum_of_categories_equals_statement_total": {"A": sum(cat_a.values()) == na, "C": sum(cat_c.values()) == nc},
        "observations_same_statement_count": fr(sum(1 for v in V if v["n_a"] == v["n_c"]), len(V)),
        "equivalent_1to1_share_of_A": frw(cat_a["equivalent_1to1"], na), "equivalent_1to1_share_of_C": frw(cat_c["equivalent_1to1"], nc),
        "statements_by_category": {"A": dict(cat_a), "C": dict(cat_c)},
        "pairs_by_relation": dict(relc),
        "observations_zero_differences": frw(len(zero), len(V)),
        "observations_only_split_differences_or_none": fr(len(only_split), len(V)),
        "meaning_differences": {"n": len(md), "by_type": dict(collections.Counter(m.get("type") for m in md)),
                                "which_matches_source": dict(collections.Counter(m.get("which_matches_source") for m in md))},
    }
    rep = jload(E / "evaluations/agreement/alignment_summary.json")
    w = "evaluations/agreement/alignment_summary.json"
    check(w, "statements_total", {"A": na, "C": nc}, rep["statements_total"])
    check(w, "observations_same_statement_count", judge["observations_same_statement_count"]["n"], rep["observations_same_statement_count"])
    check(w, "statements_by_category.A", dict(cat_a), rep["statements_by_category"]["A"])
    check(w, "statements_by_category.C", dict(cat_c), rep["statements_by_category"]["C"])
    check(w, "observations_zero_differences", len(zero), rep["observations_zero_differences"])
    check(w, "observations_only_split_differences_or_none", len(only_split), rep["observations_only_split_differences_or_none"])
    check(w, "pairs_by_relation", dict(relc), rep["pairs_by_relation"])

    # term agreement
    FIRM = {"exact", "alias", "subtype"}
    pairs = [(p["a"][0], p["c"][0]) for v in V for p in v["pairs"]
             if p["relation"] in ("equivalent", "same-rule-different-status") and len(p["a"]) == 1 and len(p["c"]) == 1]
    pairs_eq = [(p["a"][0], p["c"][0]) for v in V for p in v["pairs"] if p["relation"] == "equivalent" and len(p["a"]) == 1 and len(p["c"]) == 1]
    ident_text_pairs = [(s, s) for s in same_sid if A[s]["text"] == C[s]["text"]]

    def jac(a, b):
        return len(a & b) / len(a | b) if (a | b) else 1.0

    def term_stats(X, Y, prs, firm=False):
        js, ident, ssm, ssc = [], 0, 0, 0
        for a_, c_ in prs:
            ta = [t for t in X[a_].get("terms") or [] if not firm or t.get("mapping") in FIRM]
            tc = [t for t in Y[c_].get("terms") or [] if not firm or t.get("mapping") in FIRM]
            a = {t["concept"] for t in ta}
            c = {t["concept"] for t in tc}
            js.append(jac(a, c))
            ident += a == c
            ma = {t["surface"].lower(): t["concept"] for t in X[a_].get("terms") or []}
            mc = {t["surface"].lower(): t["concept"] for t in Y[c_].get("terms") or []}
            for k in ma:
                if k in mc:
                    ssm += 1
                    ssc += ma[k] == mc[k]
        return {"statement_pairs": len(prs), "mean_concept_set_jaccard": round(sum(js) / len(js), 3) if js else None,
                "identical_concept_sets": fr(ident, len(prs)), "same_surface_same_concept": fr(ssc, ssm)}

    def ident_flags(X, Y, prs, firm=False):
        fl = []
        for a_, c_ in prs:
            a = {t["concept"] for t in X[a_].get("terms") or [] if not firm or t.get("mapping") in FIRM}
            c = {t["concept"] for t in Y[c_].get("terms") or [] if not firm or t.get("mapping") in FIRM}
            fl.append(a == c)
        return fl

    def block(prs):
        fb, fc, ff = ident_flags(A, C, prs), ident_flags(AC, CC, prs), ident_flags(AC, CC, prs, firm=True)

        def paired(x, y):
            xo = sum(1 for i, j in zip(x, y) if i and not j)
            yo = sum(1 for i, j in zip(x, y) if j and not i)
            return {"identical_only_without_glossary": xo, "identical_only_with_glossary": yo, "mcnemar_exact_p": mcnemar_exact(xo, yo)}
        return {"B_local_ids_no_glossary": term_stats(A, C, prs), "C_glossary_all_labels": term_stats(AC, CC, prs),
                "C_glossary_firm_only": term_stats(AC, CC, prs, firm=True),
                "paired_identical_concept_sets_B_vs_C_all_labels": paired(fb, fc), "paired_identical_concept_sets_B_vs_C_firm_only": paired(fb, ff)}
    la = {x["concept"] for r in DISC_REPOS for x in NA[r]["vocab"]}
    lc = {x["concept"] for r in DISC_REPOS for x in NC[r]["vocab"]}
    ga = {t["concept"] for s in AC.values() for t in s["terms"] if not t["concept"].startswith("new:")}
    gc = {t["concept"] for s in CC.values() for t in s["terms"] if not t["concept"].startswith("new:")}
    nwa = {t["concept"] for s in AC.values() for t in s["terms"] if t["concept"].startswith("new:")}
    nwc = {t["concept"] for s in CC.values() for t in s["terms"] if t["concept"].startswith("new:")}
    gterms = sum(len(jload(E / f"glossary/discovery/{r}.json")["terms"]) for r in DISC_REPOS)
    term = {
        "_meta": meta("discovery", "term ids: mechanical. Pair selection: the judge agent's alignment (80 sampled observations) for the first two blocks; none for the third",
                      True, "normalized/discovery/{A,C}/*/statements*.jsonl + alignment_verdicts.jsonl",
                      note="Both teams mapped to the SAME glossary (glossary/discovery). B ids are invented per team but follow a shared naming rule "
                           "(<repo>/<kebab-case surface>), so id identity in B largely reflects identical surface wording, not independent convergence."),
        "on_judge_pairs_equivalent_or_status_only": block(pairs),
        "on_judge_pairs_equivalent_only": block(pairs_eq),
        "on_same_sid_identical_text_pairs_all_153_obs": block(ident_text_pairs),
        "local_vocabulary_ids": {"A": len(la), "C": len(lc), "identical": len(la & lc), "jaccard": round(len(la & lc) / len(la | lc), 3)},
        "glossary_terms_used": {"A": len(ga), "C": len(gc), "both": len(ga & gc), "glossary_size": gterms},
        "new_terms_proposed": {"A": len(nwa), "C": len(nwc), "identical": len(nwa & nwc), "jaccard": round(len(nwa & nwc) / max(1, len(nwa | nwc)), 3)},
        "mapping_labels": {"A": dict(collections.Counter(t.get("mapping") for s in AC.values() for t in s["terms"])),
                           "C": dict(collections.Counter(t.get("mapping") for s in CC.values() for t in s["terms"]))},
    }
    rep = jload(E / "evaluations/agreement/term_agreement.json")["summary"]
    w = "evaluations/agreement/term_agreement.json"
    mine = term["on_judge_pairs_equivalent_or_status_only"]
    for key, lab in (("exp1_no_glossary_local_ids", "B_local_ids_no_glossary"), ("exp2_glossary_all_labels", "C_glossary_all_labels"),
                     ("exp2_glossary_firm_only(exact,alias,subtype)", "C_glossary_firm_only")):
        check(w, key + ".pairs", mine[lab]["statement_pairs"], rep[key]["pairs"])
        check(w, key + ".mean_concept_set_jaccard", mine[lab]["mean_concept_set_jaccard"], rep[key]["mean_concept_set_jaccard"])
        check(w, key + ".identical_concept_sets", mine[lab]["identical_concept_sets"]["n"], rep[key]["identical_concept_sets"])
        check(w, key + ".same_surface (same concept / mentions)", [mine[lab]["same_surface_same_concept"]["n"], mine[lab]["same_surface_same_concept"]["d"]],
              [rep[key]["same_surface_same_concept"], rep[key]["same_surface_mentions"]],
              "difference of one mention: a surface that occurs twice in one statement is counted once here")
    check(w, "local_vocab", [len(la), len(lc), len(la & lc)], [rep["local_vocab"]["A"], rep["local_vocab"]["C"], rep["local_vocab"]["identical"]])
    check(w, "glossary_terms_used", [len(ga), len(gc), len(ga & gc), gterms], [rep["glossary_terms_used"][k] for k in ("A", "C", "both", "of")])
    check(w, "new_terms_proposed", [len(nwa), len(nwc), len(nwa & nwc)], [rep["new_terms_proposed"][k] for k in ("A", "C", "identical")])
    return mech, judge, term


def glossaries():
    def surf(t):
        return {t["name"].lower()} | {a.lower() for a in t.get("aliases") or [] if isinstance(a, str)}
    sizes = {}
    for set_, repos in (("discovery", DISC_REPOS), ("discovery_second", ["immich", "pocketbase"]), ("heldout", HELD_REPOS)):
        per = {}
        for r in repos:
            g = jload(E / f"glossary/{set_}/{r}.json")
            T = g["terms"]
            per[r] = {"contexts": len(g.get("contexts") or []), "terms": len(T), "aliases": sum(len(t.get("aliases") or []) for t in T),
                      "status": dict(collections.Counter(t.get("status") for t in T)), "relations": sum(len(t.get("relations") or []) for t in T),
                      "file_bytes": os.path.getsize(E / f"glossary/{set_}/{r}.json")}
        sizes[set_] = {"per_repo": per, "contexts_total": sum(p["contexts"] for p in per.values()), "terms_total": sum(p["terms"] for p in per.values()), "aliases_total": sum(p["aliases"] for p in per.values()),
                       "non_approved_terms": fr(sum(v for p in per.values() for k, v in p["status"].items() if k != "approved"), sum(p["terms"] for p in per.values())),
                       "bytes_total": sum(p["file_bytes"] for p in per.values())}
    agree = {"_meta": meta("discovery (2 of 4 repositories: pocketbase, immich)", "none (mechanical); partner = shares a lower-cased name or alias",
                           True, "glossary/discovery vs glossary/discovery_second",
                           note="the lead's matching rule is undocumented; this is the evaluator's own definition, so small differences to glossary_agreement.json are expected. "
                                "Second author read rules/terminology.md, which contains worked examples from the first author's repositories.")}
    rep = jload(E / "evaluations/agreement/glossary_agreement.json")
    for r in ("pocketbase", "immich"):
        g1 = jload(E / f"glossary/discovery/{r}.json")["terms"]
        g2 = jload(E / f"glossary/discovery_second/{r}.json")["terms"]
        s1 = [surf(t) for t in g1]
        s2 = [surf(t) for t in g2]

        def side(X, SX, Y, SY):
            wp = one = kind = status = 0
            ej = []
            for t, s in zip(X, SX):
                ps = [u for u, su in zip(Y, SY) if s & su]
                if ps:
                    wp += 1
                    one += len(ps) == 1
                    kind += any(u.get("kind") == t.get("kind") for u in ps)
                    status += any(u.get("status") == t.get("status") for u in ps)
                    ea = set(t.get("evidence") or [])
                    eb = set().union(*[set(u.get("evidence") or []) for u in ps])
                    ej.append(len(ea & eb) / len(ea | eb) if ea | eb else 1.0)
            return {"terms": len(X), "with_partner": fr(wp, len(X)), "exactly_one_partner": fr(one, len(X)), "partner_same_kind": fr(kind, wp),
                    "partner_same_status": fr(status, wp), "mean_evidence_jaccard_with_partners": round(sum(ej) / len(ej), 3) if ej else None}
        a1, a2 = set().union(*s1), set().union(*s2)
        agree[r] = {"first_vs_second": side(g1, s1, g2, s2), "second_vs_first": side(g2, s2, g1, s1),
                    "surfaces": {"first": len(a1), "second": len(a2), "shared": len(a1 & a2), "jaccard": round(len(a1 & a2) / len(a1 | a2), 3)},
                    "names_identical_case_insensitive": len({t["name"].lower() for t in g1} & {t["name"].lower() for t in g2}),
                    "ids_identical": fr(len({t["id"] for t in g1} & {t["id"] for t in g2}), len({t["id"] for t in g1} | {t["id"] for t in g2})),
                    "context_ids": {"first": [c["id"] for c in jload(E / f"glossary/discovery/{r}.json")["contexts"]],
                                    "second": [c["id"] for c in jload(E / f"glossary/discovery_second/{r}.json")["contexts"]]}}
        w = "evaluations/agreement/glossary_agreement.json"
        check(w, f"{r}.first_vs_second.terms / second terms", [len(g1), len(g2)], [rep[r]["first_vs_second"]["terms"], rep[r]["second_vs_first"]["terms"]])
        check(w, f"{r}.ids_identical", agree[r]["ids_identical"]["n"], rep[r]["ids_identical"])
        check(w, f"{r}.names_identical", agree[r]["names_identical_case_insensitive"], rep[r]["names_identical"], "matching rule of the lead not documented")
        check(w, f"{r}.with_partner (first, second)", [agree[r]["first_vs_second"]["with_partner"]["n"], agree[r]["second_vs_first"]["with_partner"]["n"]],
              [rep[r]["first_vs_second"]["with_partner"], rep[r]["second_vs_first"]["with_partner"]], "matching rule of the lead not documented")
    return sizes, agree


# ----------------------------------------------------------------------------- 4. retrieval + storage
def retrieval_and_storage():
    ret = {"_meta": meta("discovery (52 answerable of 72 questions) and held-out (36 of 54)", "none (deterministic search; gold observations from the first study's question fixtures)",
                         True, "evaluations/retrieval/summary_*.json rows[], evaluations/retrieval/harness/*/*/harness.json rows[], evaluations/baseline/rerun",
                         note="All four variants answer the same questions. Engine search is variant-specific (A has hand-written titles, detail notes and links; "
                              "B-D have none); thresholds tuned on A. Differences of 1-2 questions are within tie-break noise.")}
    sto = {"_meta": meta("discovery and held-out", "none (measured by harness / file sizes)", True,
                         "harness.json core, summary_*.json, models/*/data/*.jsonl",
                         note="B-D copy the observation record and the whole evidence list onto every statement and (C, D) the glossary definition onto every mention; "
                              "byte sizes mostly measure that repetition. Timings are single runs on one machine.")}
    names = {"A": "natural-language", "B": "syntax-only", "C": "ubiquitous-language", "D": "typed-extensions"}
    for s in ("discovery", "heldout"):
        ret[s] = {}
        sto[s] = {}
        for v, m in names.items():
            S = jload(E / f"evaluations/retrieval/summary_{s}_{m}.json")
            rows = [r for r in S["rows"] if r["answerable"]]
            para = [r for r in rows if r.get("paraphrased")]
            multi = [r for r in rows if r.get("n_gold", 1) > 1]
            r_ = {}
            for label, key in (("ranked_units", "rank_units"), ("distinct_observations", "rank_obs")):
                r_[label] = {f"hit@{k}": frw(sum(1 for r in rows if r[key] is not None and r[key] <= k), len(rows)) for k in (1, 3, 5, 10)}
                r_[label + "_paraphrased"] = {f"hit@{k}": fr(sum(1 for r in para if r[key] is not None and r[key] <= k), len(para)) for k in (1, 3, 5, 10)}
            r_["multi_gold_all_in_top5_observations"] = fr(sum(1 for r in multi if r["all_gold_in_top5_obs"]), len(multi))
            r_["multi_gold_all_in_top10_observations"] = fr(sum(1 for r in multi if r["all_gold_in_top10_obs"]), len(multi))
            r_["mean_distinct_observations_in_top10_units"] = mean((r["distinct_obs_in_top10_units"] for r in rows), 2)
            # compare with summary aggregates
            w = f"evaluations/retrieval/summary_{s}_{m}.json"
            for label, key in (("ranked_units", "ranked_statements_like_harness"), ("distinct_observations", "distinct_observations")):
                for k in (1, 3, 5, 10):
                    check(w, f"{key}.all.hit@{k}", [r_[label][f"hit@{k}"]["n"], r_[label][f"hit@{k}"]["d"]], S["retrieval"][key]["all"][f"hit@{k}"])
                    check(w, f"{key}.paraphrased.hit@{k}", [r_[label + "_paraphrased"][f"hit@{k}"]["n"], r_[label + "_paraphrased"][f"hit@{k}"]["d"]], S["retrieval"][key]["paraphrased"][f"hit@{k}"])
            # harness rows
            hp = (E / f"evaluations/retrieval/harness/{s}/{m}/harness.json") if v != "A" else (E / f"evaluations/baseline/rerun/{s}/natural-language/harness.json")
            H = jload(hp)
            hrows = [r for r in H["retrieval"]["rows"] if r["answerable"]]
            r_["harness_ranked_units"] = {f"hit@{k}": fr(sum(1 for r in hrows if r["first_gold_rank"] is not None and r["first_gold_rank"] <= k), len(hrows)) for k in (1, 3, 5, 10)}
            for k in (1, 3, 5, 10):
                check(rel(hp), f"retrieval.summary.hit_at_{k}", [r_["harness_ranked_units"][f"hit@{k}"]["n"], len(hrows)], H["retrieval"]["summary"][f"hit_at_{k}"])
                check(rel(hp) + " vs " + w, f"harness hit@{k} vs export ranked-units hit@{k}", r_["harness_ranked_units"][f"hit@{k}"]["n"], r_["ranked_units"][f"hit@{k}"]["n"])
            hm = [r for r in hrows if r.get("n_gold", 1) > 1]
            r_["harness_multi_gold_all_found_at_10_units"] = fr(sum(1 for r in hm if r["all_gold_at_10"]), len(hm))
            r_["unanswerable_empty_result"] = fr(*H["retrieval"]["summary"]["unanswerable_empty_result"])
            if "ablation" in S:
                r_["ablation_copied"] = {k: {"ranked_units": {h: fr(*x) for h, x in a["ranked_statements_like_harness"]["all"].items()},
                                             "distinct_observations": {h: fr(*x) for h, x in a["distinct_observations"]["all"].items()}} for k, a in S["ablation"].items()}
            r_["rank_rows"] = {r["qid"]: r["rank_obs"] for r in rows}
            ret[s][v] = r_
            core = H["core"]
            dfile = E / f"models/{m}/data/{s}.jsonl" if v != "A" else None
            sto[s][v] = {"units": core["units"], "data_file_bytes": core["data_file_bytes"], "store_bytes_after_load": core["store_bytes"],
                         "store_bytes_after_embedding": S.get("store_bytes_after_embedding"), "load_seconds": core["load_seconds"],
                         "first_search_seconds_incl_embedding": S.get("first_search_seconds_incl_embedding_all_units"), "check_seconds": core["check_seconds"],
                         "engine_check_findings_non_info": core.get("baseline_check_non_info"),
                         "mean_search_ms": H["retrieval"]["summary"].get("mean_search_ms"),
                         "qa_context_mean_chars_top5_observations": S["qa_context"]["mean_chars"], "harness_context_mean_chars_top5_units": H["retrieval"]["summary"].get("mean_context_chars"),
                         "fidelity_render_mean_chars": (S.get("fidelity_renders") or {}).get("mean_chars")}
            if dfile is not None and dfile.exists():
                sz = os.path.getsize(dfile)
                sto[s][v]["data_file_bytes_on_disk_now"] = sz
                check(rel(hp), "core.data_file_bytes vs file on disk", sz, core["data_file_bytes"], "the built data file changed after the harness ran" )
                b = jload(E / f"models/{m}/data/{s}.build.json")
                sto[s][v]["build"] = {k: b.get(k) for k in ("statements", "observations", "relations", "terms", "terms_in_glossary", "terms_expanded", "typed_assertions", "statements_with_typed", "bytes")}
        # paired comparison vs A on identical questions
        ret[s]["paired_vs_A_distinct_observations"] = {}
        for v in "BCD":
            pr = {}
            for k in (1, 5, 10):
                a = ret[s]["A"]["rank_rows"]
                b = ret[s][v]["rank_rows"]
                aw = sorted(q for q in a if (a[q] is not None and a[q] <= k) and not (b[q] is not None and b[q] <= k))
                bw = sorted(q for q in a if (b[q] is not None and b[q] <= k) and not (a[q] is not None and a[q] <= k))
                pr[f"hit@{k}"] = {"A_only": len(aw), f"{v}_only": len(bw), "mcnemar_exact_p": mcnemar_exact(len(aw), len(bw)), "A_only_ids": aw, f"{v}_only_ids": bw}
            ret[s]["paired_vs_A_distinct_observations"][v] = pr
        for v in "ABCD":
            del ret[s][v]["rank_rows"]
        ctl = jload(E / f"evaluations/retrieval/control_{s}.json")
        ret[s]["shared_retriever_control_copied"] = {
            "_meta": meta(s, "none (deterministic)", True, f"evaluations/retrieval/control_{s}.json", recomputed=False,
                          note="aggregates only; per-question rows are not on disk, so this block is copied, not recomputed"),
            **{k: {"documents": v.get("documents"), "mean_chars": v.get("mean_chars"),
                   **{rk: {f"hit@{h}": fr(v[rk][f"hit{h}"], v[rk]["n"]) for h in (1, 3, 5, 10) if f"hit{h}" in v[rk]} for rk in ("bm25", "embed", "rrf") if rk in v}}
               for k, v in ctl.items() if k != "_meta"}}
    return ret, sto


# ----------------------------------------------------------------------------- 5. fidelity (LLM judged)
ADD_EVID = re.compile(r"^\s*(typed:\s*)?Evidence\b", re.I)
ADD_LINK = re.compile(r"^\s*(relation:\s*)?([a-z]+(?:-[a-z]+)*)\s+([A-Z]{2,4}-[A-Z]?\d+)(\.[a-z]\d*|\.n\d+)?\s*:")
ADD_META = re.compile(r"^\s*(Modality|Status|Kind|Confidence|Pattern)\s*:", re.I)
ADD_TYPED = re.compile(r"^\s*(typed:|quantity:|transition:|precondition:|postcondition:|temporal:|invariant:|table:|when:)|^[a-z0-9_]+:[a-z0-9_]+:[A-Za-z0-9_]+\.[a-z_]+\s", re.I)


def classify_addition(text, obs_id):
    t = str(text or "")
    if ADD_EVID.search(t):
        return "evidence_citation"
    m = ADD_LINK.search(t)
    if m:
        return "cross_observation_link" if m.group(3).upper() != obs_id.upper() else "intra_observation_relation"
    if ADD_META.search(t):
        return "metadata_tag"
    if ADD_TYPED.search(t):
        return "typed_assertion"
    return "statement_text"


def fidelity():
    out = {"_meta": meta("discovery (48 observations, 291 facts, 96 distractors) and held-out (36 observations, 251 facts, 72 distractors)",
                         "scripted judge Claude Opus (evaluations/llm_eval.py, one call per observation, single pass); checklists from the first study (model-written)",
                         True, "evaluations/fidelity/runs/{set}/{A,B,C,D}.jsonl + evaluations/fixtures*/fidelity_checklists.jsonl",
                         note="Same observations, same checklist items for A-D. The rendering judged is render(spec): A = first study's hand-encoded model (carries the "
                              "observation's `detail`), B-D = team A's statements (the `detail` field was not normalized; residual text is rendered verbatim). "
                              "Additions are classified by this script with regular expressions on the quoted text: lines starting 'Evidence' = evidence_citation; "
                              "'<relation-name> <OBS-ID>' whose target is another observation = cross_observation_link, same observation = intra_observation_relation; "
                              "'Modality:' etc. = metadata_tag; typed lines / '<repo>:<ctx>:<Name>.<attr> ...' = typed_assertion; everything else = statement_text. "
                              "real_additions = statement_text + typed_assertion + intra_observation_relation (things asserted about the behaviour itself). "
                              "A single source observation cannot confirm evidence line ranges or links to other observations, and a modality tag list is engine metadata; "
                              "those three classes are counted separately and are neither confirmed nor refuted by this judge. The classification is the evaluator's "
                              "heuristic, not a second judgment; every item kept as real or metadata is listed under real_additions_listed for inspection.")}
    for s, fx in (("discovery", "evaluations/fixtures/fidelity_checklists.jsonl"), ("heldout", "evaluations/fixtures_heldout/fidelity_checklists.jsonl")):
        FX = jl(ROOT / fx)
        kind = {f["fid"]: f.get("kind") for c in FX for f in c["facts"]}
        nfacts = sum(len(c["facts"]) for c in FX)
        ndis = sum(len(c["distractors"]) for c in FX)
        out[s] = {"observations": len(FX), "facts": nfacts, "distractors": ndis}
        verdicts = {}
        for v in "ABCD":
            R = jl(E / f"evaluations/fidelity/runs/{s}/{v}.jsonl")
            facts = [(i["id"], i["verdict"], i.get("carrier")) for r in R for i in r["items"] if i["kind"] == "fact"]
            dis = [i["verdict"] for r in R for i in r["items"] if i["kind"] == "distractor"]
            verdicts[v] = {f: vd for f, vd, _ in facts}
            fc = collections.Counter(vd for _, vd, _ in facts)
            bykind = collections.defaultdict(collections.Counter)
            for f, vd, _ in facts:
                bykind[kind.get(f)][vd] += 1
            adds = [(r["obs_id"], a) for r in R for a in r.get("unsupported_additions") or []]
            cls = collections.Counter(classify_addition(a.get("text") if isinstance(a, dict) else a, o) for o, a in adds)
            real = cls["statement_text"] + cls["typed_assertion"] + cls["intra_observation_relation"]
            real_items = [{"obs_id": o, "class": classify_addition(a.get("text") if isinstance(a, dict) else a, o), "text": (a.get("text") if isinstance(a, dict) else str(a))[:240]}
                          for o, a in adds if classify_addition(a.get("text") if isinstance(a, dict) else a, o) in ("statement_text", "typed_assertion", "intra_observation_relation", "metadata_tag")]
            real_obs = {x["obs_id"] for x in real_items if x["class"] != "metadata_tag"}
            out[s][v] = {
                "observations_judged": len(R),
                "facts_judged": fr(len(facts), nfacts),
                "facts_preserved_P": frw(fc["P"], len(facts)), "facts_weakened_W": fr(fc["W"], len(facts)), "facts_missing_M": fr(fc["M"], len(facts)),
                "facts_contradicted_X": fr(fc["X"], len(facts)), "facts_no_verdict": fr(fc[None], len(facts)),
                "facts_P_by_kind": {str(k): fr(c["P"], sum(c.values())) for k, c in sorted(bykind.items(), key=lambda kv: str(kv[0]))},
                "carrier_of_P_or_W": dict(collections.Counter(c for _, vd, c in facts if vd in ("P", "W"))),
                "observations_all_facts_P": fr(sum(1 for r in R if all(i["verdict"] == "P" for i in r["items"] if i["kind"] == "fact")), len(R)),
                "distractors_judged_stated_P_or_W": fr(sum(1 for d in dis if d in ("P", "W")), len(dis)),
                "distractors_verdicts": dict(collections.Counter(dis)),
                "unsupported_additions_total_as_judged": len(adds),
                "unsupported_additions_by_class": dict(cls),
                "unsupported_additions_real(statement_text+typed_assertion+intra_observation_relation)": real,
                "unsupported_additions_statement_text_only": cls["statement_text"],
                "observations_with_real_addition": fr(len(real_obs), len(R)),
                "real_additions_listed": real_items,
                "status_errors": sum(len(r.get("status_errors") or []) for r in R),
                "observations_with_status_error": fr(sum(1 for r in R if r.get("status_errors")), len(R)),
                "readability_mean_1to5": mean((r["readability"] for r in R if r.get("readability") is not None), 2),
                "render_chars_mean": mean((r["render_chars"] for r in R), 0),
            }
        out[s]["paired_vs_A_per_fact"] = {}
        for v in "BCD":
            a, b = verdicts["A"], verdicts[v]
            common = sorted(set(a) & set(b))
            a_only = [f for f in common if a[f] == "P" and b[f] != "P"]
            b_only = [f for f in common if b[f] == "P" and a[f] != "P"]
            out[s]["paired_vs_A_per_fact"][v] = {"facts_compared": len(common), "P_in_A_not_in_variant": len(a_only), "P_in_variant_not_in_A": len(b_only),
                                                 "mcnemar_exact_p": mcnemar_exact(len(a_only), len(b_only)),
                                                 "lost_by_kind": dict(collections.Counter(kind.get(f) for f in a_only)),
                                                 "lost_verdict_in_variant": dict(collections.Counter(b[f] for f in a_only))}
        for x, y in (("B", "C"), ("C", "D")):
            a, b = verdicts[x], verdicts[y]
            out[s][f"paired_{x}_vs_{y}_per_fact"] = {"P_in_%s_only" % x: sum(1 for f in a if a[f] == "P" and b.get(f) != "P"), "P_in_%s_only" % y: sum(1 for f in a if b.get(f) == "P" and a[f] != "P")}
    # compare with lead's logs
    for s in ("discovery", "heldout"):
        log = (E / f"evaluations/llm_eval_{s}.log").read_text()
        for m in re.finditer(r"^([ABCD]) facts (\{.*?\}) distractors (\{.*?\}) additions (\d+) status_errors (\d+) readability ([\d.]+) obs all P (\d+) / (\d+)", log, re.M):
            v = m.group(1)
            fc = eval(m.group(2), {"__builtins__": {}})
            mine = out[s][v]
            w = f"evaluations/llm_eval_{s}.log ({v} fidelity)"
            check(w, "facts P", mine["facts_preserved_P"]["n"], fc.get("P", 0))
            check(w, "facts W", mine["facts_weakened_W"]["n"], fc.get("W", 0))
            check(w, "facts M", mine["facts_missing_M"]["n"], fc.get("M", 0))
            check(w, "additions", mine["unsupported_additions_total_as_judged"], int(m.group(3 + 1)))
            check(w, "status_errors", mine["status_errors"], int(m.group(5)))
            check(w, "readability", mine["readability_mean_1to5"], float(m.group(6)))
            check(w, "obs all P", mine["observations_all_facts_P"]["n"], int(m.group(7)))
        out[s]["log_has_fidelity_line_for"] = sorted(set(re.findall(r"^([ABCD]) facts", log, re.M)))
    fs = jload(ROOT / "results/summary.json")["natural-language"]
    out["first_study_reference_A"] = {"_meta": meta("discovery, held-out", "first study's judging protocol (different judge prompt, different render inputs)", False, "results/summary.json", recomputed=False),
                                      "discovery": fs["discovery"].get("facts"), "heldout": fs["heldout"].get("facts")}
    return out


# ----------------------------------------------------------------------------- 6. question answering (LLM judged)
def qa():
    out = {"_meta": meta("discovery (72 questions: 52 answerable, 20 unanswerable) and held-out (54: 36 + 18)",
                         "answerer Claude Sonnet, grader Claude Opus (evaluations/llm_eval.py; one call each, single pass); questions/reference answers from the first study (model-written)",
                         True, "evaluations/retrieval/qa_runs/{set}/{A,B,C,D}.jsonl",
                         note="Same questions for A-D, but NOT the same amount of context: context = render(agent_context) of the top-5 distinct observations, "
                              "B about 2.5x, C about 5x, D about 6x the characters of A; C/D contexts include glossary definitions written from all observations.")}
    for s, fx in (("discovery", "evaluations/fixtures/questions.jsonl"), ("heldout", "evaluations/fixtures_heldout/questions.jsonl")):
        Q = {q["qid"]: q for q in jl(ROOT / fx)}
        out[s] = {"questions": len(Q)}
        grades = {}
        for v in "ABCD":
            R = jl(E / f"evaluations/retrieval/qa_runs/{s}/{v}.jsonl")
            grades[v] = {r["qid"]: r["grade"] for r in R}
            ans = [r for r in R if r["answerable"]]
            un = [r for r in R if not r["answerable"]]
            para = [r for r in ans if r.get("paraphrased")]
            byq = collections.defaultdict(lambda: [0, 0])
            for r in ans:
                qt = Q[r["qid"]].get("qtype")
                byq[qt][1] += 1
                byq[qt][0] += r["grade"] == "correct"
            out[s][v] = {
                "all_correct": frw(sum(1 for r in R if r["grade"] == "correct"), len(R)),
                "answerable_correct": frw(sum(1 for r in ans if r["grade"] == "correct"), len(ans)),
                "answerable_grades": dict(collections.Counter(r["grade"] for r in ans)),
                "answerable_incorrect": fr(sum(1 for r in ans if r["grade"] == "incorrect"), len(ans)),
                "unanswerable_correct": fr(sum(1 for r in un if r["grade"] == "correct"), len(un)),
                "unanswerable_grades": dict(collections.Counter(r["grade"] for r in un)),
                "paraphrased_answerable_correct": fr(sum(1 for r in para if r["grade"] == "correct"), len(para)),
                "answerable_correct_by_qtype": {str(k): fr(a, b) for k, (a, b) in sorted(byq.items(), key=lambda kv: str(kv[0]))},
                "context_chars": {"mean": mean((r["context_chars"] for r in R), 0), "min": min(r["context_chars"] for r in R), "max": max(r["context_chars"] for r in R)},
            }
        base = out[s]["A"]["context_chars"]["mean"]
        for v in "ABCD":
            out[s][v]["context_chars"]["ratio_to_A"] = round(out[s][v]["context_chars"]["mean"] / base, 2)
        out[s]["paired_vs_A_correct"] = {}
        for v in "BCD":
            a, b = grades["A"], grades[v]
            ao = sorted(q for q in a if a[q] == "correct" and b.get(q) != "correct")
            bo = sorted(q for q in a if b.get(q) == "correct" and a[q] != "correct")
            out[s]["paired_vs_A_correct"][v] = {"questions_compared": len(set(a) & set(b)), "A_only_correct": len(ao), f"{v}_only_correct": len(bo),
                                                "mcnemar_exact_p": mcnemar_exact(len(ao), len(bo)), "A_only_ids": ao, f"{v}_only_ids": bo}
        log = (E / f"evaluations/llm_eval_{s}.log").read_text()
        for m in re.finditer(r"^([ABCD]) answerable (\{.*?\}) unanswerable (\{.*?\}) paraphrased correct (\d+) / (\d+)", log, re.M):
            v = m.group(1)
            w = f"evaluations/llm_eval_{s}.log ({v} qa)"
            check(w, "answerable grades", out[s][v]["answerable_grades"], eval(m.group(2), {"__builtins__": {}}))
            check(w, "unanswerable grades", out[s][v]["unanswerable_grades"], eval(m.group(3), {"__builtins__": {}}))
            check(w, "paraphrased correct", [out[s][v]["paraphrased_answerable_correct"]["n"], out[s][v]["paraphrased_answerable_correct"]["d"]], [int(m.group(4)), int(m.group(5))])
        out[s]["log_has_qa_line_for"] = sorted(set(re.findall(r"^([ABCD]) answerable", log, re.M)))
    fs = jload(ROOT / "results/summary.json")["natural-language"]
    out["first_study_reference_A"] = {"_meta": meta("discovery, held-out", "first study's protocol (different answerer/grader setup, top-5 units context)", False, "results/summary.json", recomputed=False),
                                      "discovery": fs["discovery"].get("qa"), "heldout": fs["heldout"].get("qa")}
    return out


# ----------------------------------------------------------------------------- 7. conflicts
def least_certain_ids():
    ids = set()
    t = (E / "private/fixtures/FIXTURE_NOTES.md").read_text()
    sec = t.split("## Labels I am least sure about")[1].split("Glossary cases")[0]
    ids |= set(re.findall(r"N[CH]-[A-Z]+-\d+", sec))
    t = (E / "private/fixtures/FIXTURE_NOTES_HELDOUT.md").read_text()
    sec = t.split("## Least-certain labels")[1].split("Glossary cases")[0]
    ids |= set(re.findall(r"N[CH]-[A-Z]+-\d+", sec))
    return ids


def cm(rows):
    """rows: list of (label, verdict)"""
    tp = sum(1 for l, v in rows if l == "conflict" and v == "conflict")
    fn = sum(1 for l, v in rows if l == "conflict" and v != "conflict")
    fp = sum(1 for l, v in rows if l != "conflict" and v == "conflict")
    tn = sum(1 for l, v in rows if l != "conflict" and v != "conflict")
    p = tp / (tp + fp) if tp + fp else None
    r = tp / (tp + fn) if tp + fn else None
    f1 = (2 * p * r / (p + r)) if (p and r) else (0.0 if (p is not None and r is not None) else None)
    return {"n": len(rows), "TP": tp, "FP": fp, "TN": tn, "FN": fn,
            "precision": frw(tp, tp + fp), "recall": frw(tp, tp + fn), "f1": None if f1 is None else round(f1, 3),
            "false_positive_rate_on_compatible": frw(fp, fp + tn), "accuracy": fr(tp + tn, len(rows))}


def conflicts():
    L = {d["case_id"]: d for d in jl(E / "private/fixtures/labels_all.jsonl")}
    cases = {c["case_id"]: c for c in jl(E / "evaluations/conflicts/cases_public.jsonl")}
    lc_orig = least_certain_ids()
    lc = {c for c, l in L.items() if l.get("orig") in lc_orig}
    R = E / "evaluations/conflicts/runs"
    SETS = {"dev": lambda l: l["set"] == "dev", "test-discovery": lambda l: l["set"] == "test-discovery", "test-heldout": lambda l: l["set"] == "test-heldout",
            "hidden-all(test-discovery+test-heldout)": lambda l: l["set"] != "dev", "all-166": lambda l: True}

    def load(path):
        return {d["case_id"]: d for d in jl(path)} if Path(path).exists() else {}

    def run_rows(variant, method, trial=None):
        suf = f"_t{trial}" if trial else ""
        rows = {}
        srcs = []
        for sub in ("test", "heldout"):
            p = R / sub / f"{variant}_{method}{suf}.jsonl"
            if p.exists():
                d = load(p)
                if set(d) & set(rows):
                    disc(rel(p), sorted(set(d) & set(rows))[:5], [], "case ids present in both runs/test and runs/heldout")
                rows.update(d)
                srcs.append(rel(p))
        return rows, srcs

    def named_obs(row):
        s = set()
        for f in row.get("findings") or []:
            if f.get("obs_ids"):
                s |= set(f["obs_ids"])
            else:
                s |= {u.split("@")[0].split(".")[0].rstrip("'") for u in f.get("units") or []}
        return s

    def grounding(rows, ids):
        det = [c for c in ids if L[c]["label"] == "conflict" and L[c].get("contradicts") and c in rows and rows[c]["verdict"] == "conflict"]
        strict = sum(1 for c in det if set(L[c]["contradicts"]) & named_obs(rows[c]))
        lenient = sum(1 for c in det if (set(L[c]["contradicts"]) | set(L[c].get("also_touches") or [])) & named_obs(rows[c]))
        total = sum(1 for c in ids if L[c]["label"] == "conflict" and L[c].get("contradicts") and c in rows)
        return {"detected_addition_conflicts_naming_a_contradicted_observation": fr(strict, len(det)),
                "same_counting_also_touches_as_hit": fr(lenient, len(det)),
                "of_all_addition_conflicts_with_known_target(detected_and_grounded)": fr(strict, total)}

    def slices(verd, ids):
        out = {}
        for sh in ("addition", "two-branch"):
            out[f"shape:{sh}"] = cm([(L[c]["label"], verd[c]) for c in ids if L[c]["shape"] == sh])
        for t in ("same", "different"):
            rows = [(L[c]["label"], verd[c]) for c in ids if L[c]["label"] == "conflict" and L[c].get("terminology") == t]
            if rows:
                out[f"conflicts_with_{t}_terminology(recall)"] = frw(sum(1 for _, v in rows if v == "conflict"), len(rows))
        for t in ("hard-control", "term-collision", "equivalent-rewrite", "cross-context"):
            rows = [(L[c]["label"], verd[c]) for c in ids if t in (L[c].get("tags") or [])]
            if rows:
                c_ = cm(rows)
                out[f"tag:{t}"] = {"n": c_["n"], "TP": c_["TP"], "FP": c_["FP"], "TN": c_["TN"], "FN": c_["FN"]}
        return out

    def cost(rows, ids):
        cs = [rows[c].get("cost") or {} for c in ids]
        n = len(cs)
        return {"cases": n, "llm_calls": sum(c.get("llm_calls", 0) for c in cs),
                "input_tokens_total": sum(c.get("input_tokens", 0) for c in cs), "output_tokens_total": sum(c.get("output_tokens", 0) for c in cs),
                "input_tokens_per_case": round(sum(c.get("input_tokens", 0) for c in cs) / n) if n else None,
                "output_tokens_per_case": round(sum(c.get("output_tokens", 0) for c in cs) / n) if n else None,
                "candidates_shown_per_case": mean((len(rows[c].get("candidates_shown") or []) for c in ids), 1)}

    llm = {"_meta": meta("dev (54, first study's fixtures, used to tune the pipeline on variant A), test-discovery (64 hidden), test-heldout (48 hidden)",
                         "conflict judge Claude Sonnet (detect.py, one call per case, 3 trials); labels by two fixture-author agents of the lead's model family; no human check",
                         "per set: yes for A, A+, B, C, D (same case ids, verified below); B/C/D were run in two batches (118 discovery-dataset cases, 48 held-out), A/A+ in one run of 166",
                         "evaluations/conflicts/runs/{test,heldout,sensitivity}/*.jsonl + private/fixtures/labels_all.jsonl",
                         note="Views differ in content: A = claim only; A+ = claim + uncertainty + source-conflict text (post-hoc); B-D = team A's statements, 16% of which come from "
                              "uncertainty/conflict text. The judge prints both branches' changes, so two-branch cases do not test retrieval. Least-certain cases are taken from "
                              "the fixture authors' notes (FIXTURE_NOTES*.md, sections on least-certain labels)."),
           "least_certain_cases": {"n": len(lc), "by_set": dict(collections.Counter(L[c]["set"] for c in lc)), "ids": sorted(lc), "orig_ids": sorted(L[c]["orig"] for c in lc)},
           "label_counts": {s: dict(collections.Counter(L[c]["label"] for c in L if f(L[c]))) for s, f in SETS.items()}}
    det = {"_meta": meta("dev, test-discovery, test-heldout", "none at run time (deterministic detectors); labels by fixture-author agents",
                         "per set: yes where a run exists (see coverage)", "evaluations/conflicts/runs/{test,heldout}/*_{lex,term,typed,retrieval-only}.jsonl",
                         note="thresholds were tuned on dev with variant A only; on B-D they are untuned")}
    majority_store = {}
    for V in ("A", "Aplus", "B", "C", "D"):
        trials = {}
        srcs = []
        for t in (1, 2, 3):
            rows, s_ = run_rows(V, "llm", t)
            if rows:
                trials[t] = rows
                srcs += s_
        if not trials:
            continue
        common = set.intersection(*[set(r) for r in trials.values()])
        maj = {c: collections.Counter(trials[t][c]["verdict"] for t in trials).most_common(1)[0][0] for c in common}
        majority_store[V] = maj
        block = {"sources": srcs, "trials": sorted(trials), "cases_covered": {s: fr(sum(1 for c in common if f(L[c])), sum(1 for c in L if f(L[c]))) for s, f in SETS.items()},
                 "parse_failures": {t: sum(int(r.get("parse_failures") or 0) for r in trials[t].values()) for t in trials},
                 "findings_discarded_by_quote_check": {t: sum(len(r.get("discarded_findings") or []) for r in trials[t].values()) for t in trials},
                 "findings_kept": {t: sum(len(r.get("findings") or []) for r in trials[t].values()) for t in trials},
                 "sets": {}}
        for s, f in SETS.items():
            ids = sorted(c for c in common if f(L[c]))
            if not ids:
                continue
            want = sum(1 for c in L if f(L[c]))
            if len(ids) != want:
                continue  # partial coverage of an aggregate set is not reported
            b = {"per_trial": {}, "tokens": {}}
            for t in trials:
                b["per_trial"][f"t{t}"] = cm([(L[c]["label"], trials[t][c]["verdict"]) for c in ids])
                b["per_trial"][f"t{t}"]["explanation_proxy"] = grounding(trials[t], ids)
                b["tokens"][f"t{t}"] = cost(trials[t], ids)
            b["majority"] = cm([(L[c]["label"], maj[c]) for c in ids])
            fl = sorted(c for c in ids if len({trials[t][c]["verdict"] for t in trials}) > 1)
            b["flips_between_trials"] = {"cases": len(ids), "flipping": len(fl), "ids": fl,
                                         "flipping_labels": {c: L[c]["label"] for c in fl}}
            b["majority_slices"] = slices(maj, ids)
            b["per_trial_false_positives_by_tag"] = {f"t{t}": {tag: fr(sum(1 for c in ids if tag in (L[c].get("tags") or []) and L[c]["label"] != "conflict" and trials[t][c]["verdict"] == "conflict"),
                                                                           sum(1 for c in ids if tag in (L[c].get("tags") or []) and L[c]["label"] != "conflict"))
                                                                  for tag in ("hard-control", "term-collision", "equivalent-rewrite", "cross-context")} for t in trials}
            pooled = [(L[c]["label"], trials[t][c]["verdict"]) for t in trials for c in ids]
            b["pooled_over_trials"] = {k: cm(pooled)[k] for k in ("n", "TP", "FP", "TN", "FN")}
            g = [grounding(trials[t], ids)["detected_addition_conflicts_naming_a_contradicted_observation"] for t in trials]
            b["explanation_proxy_pooled_over_trials"] = fr(sum(x["n"] for x in g), sum(x["d"] for x in g))
            cert = [c for c in ids if c not in lc]
            b["excluding_least_certain"] = {"cases": len(cert), "majority": cm([(L[c]["label"], maj[c]) for c in cert]),
                                            "per_trial": {f"t{t}": {k: cm([(L[c]["label"], trials[t][c]["verdict"]) for c in cert])[k] for k in ("TP", "FP", "TN", "FN")} for t in trials}}
            b["errors_majority"] = {"FN": sorted(c for c in ids if L[c]["label"] == "conflict" and maj[c] != "conflict"),
                                    "FP": sorted(c for c in ids if L[c]["label"] != "conflict" and maj[c] == "conflict")}
            block["sets"][s] = b
        llm[V] = block
        # compare with lead's score files
        for sub in ("test", "heldout"):
            p = R / sub / f"{V}_llm_scores.json"
            if not p.exists():
                continue
            sc = jload(p)
            for key, val in sc.items():
                m = re.match(r"runs/(test|heldout)/%s_llm_t(\d)\.jsonl" % V, key)
                if m:
                    t = int(m.group(2))
                    for s in ("dev", "test-discovery", "test-heldout"):
                        if s in val and val[s].get("n") and s in block["sets"]:
                            mine = block["sets"][s]["per_trial"][f"t{t}"]
                            check(rel(p), f"{key} {s} TP/FP/TN/FN", [mine[k] for k in ("TP", "FP", "TN", "FN")], [val[s][k] for k in ("TP", "FP", "TN", "FN")])
                    for sk, sv in val.items():
                        mm = re.match(r"(test-discovery|test-heldout)\|(addition|two-branch)$", sk)
                        if mm and sv.get("n") and mm.group(1) in block["sets"]:
                            ids = [c for c in trials[t] if L[c]["set"] == mm.group(1) and L[c]["shape"] == mm.group(2)]
                            mine = cm([(L[c]["label"], trials[t][c]["verdict"]) for c in ids])
                            check(rel(p), f"{key} {sk} TP/FP/TN/FN", [mine[k] for k in ("TP", "FP", "TN", "FN")], [sv[k] for k in ("TP", "FP", "TN", "FN")])
                    gk = "test-all|addition conflicts detected: names a truly contradicted observation"
                    if gk in val:
                        ids = [c for c in trials[t] if L[c]["set"] != "dev" and ((sub == "heldout") == (L[c]["set"] == "test-heldout") or V in ("A", "Aplus"))]
                        g = grounding(trials[t], ids)["detected_addition_conflicts_naming_a_contradicted_observation"]
                        check(rel(p), f"{key} grounded", f"{g['n']}/{g['d']}", val[gk])
            if "flips" in sc:
                ids_in = [c for c in common if (sub == "heldout") == (L[c]["set"] == "test-heldout") or V in ("A", "Aplus")]
                mine_fl = sorted(c for c in ids_in if len({trials[t][c]["verdict"] for t in trials}) > 1)
                check(rel(p), "flips.flipping", len(mine_fl), sc["flips"]["flipping"])
            if "majority" in sc:
                for s in ("dev", "test-discovery", "test-heldout"):
                    val = sc["majority"].get(s) or {}
                    if val.get("n") and s in block["sets"]:
                        mine = block["sets"][s]["majority"]
                        check(rel(p), f"majority {s} TP/FP/TN/FN", [mine[k] for k in ("TP", "FP", "TN", "FN")], [val[k] for k in ("TP", "FP", "TN", "FN")])
        # compare with .log verdict counts
        for t in trials:
            p = R / "test" / f"{V}_llm_t{t}.log"
            if p.exists():
                m = re.search(r"(\d+) cases, (\{.*?\}), llm_calls=(\d+)", p.read_text())
                if m:
                    sub = {c: r for c, r in trials[t].items() if L[c]["set"] != "test-heldout" or V in ("A", "Aplus")}
                    check(rel(p), "verdict counts", dict(collections.Counter(r["verdict"] for r in sub.values())), eval(m.group(2), {"__builtins__": {}}))
                    check(rel(p), "llm_calls", sum((r.get("cost") or {}).get("llm_calls", 0) for r in sub.values()), int(m.group(3)))

    # pairwise comparisons on identical cases (majority verdict)
    pw = {}
    for base in ("A", "Aplus"):
        for V in ("Aplus", "B", "C", "D"):
            if V == base or base not in majority_store or V not in majority_store:
                continue
            for s, f in SETS.items():
                ids = sorted(c for c in L if f(L[c]))
                if not all(c in majority_store[base] and c in majority_store[V] for c in ids):
                    continue
                a, b = majority_store[base], majority_store[V]
                ok = lambda m, c: (m[c] == "conflict") == (L[c]["label"] == "conflict")
                ao = [c for c in ids if ok(a, c) and not ok(b, c)]
                bo = [c for c in ids if ok(b, c) and not ok(a, c)]
                pw[f"{V}_vs_{base}|{s}"] = {"cases": len(ids), "both_right": sum(1 for c in ids if ok(a, c) and ok(b, c)), "both_wrong": sum(1 for c in ids if not ok(a, c) and not ok(b, c)),
                                            f"{base}_only_right": len(ao), f"{V}_only_right": len(bo), "mcnemar_exact_p": mcnemar_exact(len(ao), len(bo)),
                                            f"{base}_only_right_ids": {c: f"{L[c]['label']}/{L[c]['shape']}" for c in ao}, f"{V}_only_right_ids": {c: f"{L[c]['label']}/{L[c]['shape']}" for c in bo}}
    for x, y in (("B", "C"), ("C", "D"), ("B", "D")):
        for s, f in SETS.items():
            ids = sorted(c for c in L if f(L[c]))
            if x in majority_store and y in majority_store and all(c in majority_store[x] and c in majority_store[y] for c in ids):
                a, b = majority_store[x], majority_store[y]
                ok = lambda m, c: (m[c] == "conflict") == (L[c]["label"] == "conflict")
                ao = [c for c in ids if ok(a, c) and not ok(b, c)]
                bo = [c for c in ids if ok(b, c) and not ok(a, c)]
                pw[f"{y}_vs_{x}|{s}"] = {"cases": len(ids), f"{x}_only_right": len(ao), f"{y}_only_right": len(bo), "mcnemar_exact_p": mcnemar_exact(len(ao), len(bo)),
                                         f"{x}_only_right_ids": ao, f"{y}_only_right_ids": bo}
    llm["pairwise_majority_on_identical_cases"] = pw

    # sensitivity k=30 (post-hoc)
    sens = {"_meta": meta("dev + test-discovery (118)", "conflict judge Claude Sonnet, 1 trial", True, "evaluations/conflicts/runs/sensitivity/*_llm_k30.jsonl",
                          note="post-hoc, not frozen: k=30 chosen after seeing k=10 results")}
    for V in ("B", "C"):
        rows = load(R / "sensitivity" / f"{V}_llm_k30.jsonl")
        t1, _ = run_rows(V, "llm", 1)
        b = {}
        for s in ("dev", "test-discovery"):
            ids = sorted(c for c in rows if L[c]["set"] == s)
            b[s] = {"k30": cm([(L[c]["label"], rows[c]["verdict"]) for c in ids]), "k10_trial1_same_cases": {k: cm([(L[c]["label"], t1[c]["verdict"]) for c in ids])[k] for k in ("TP", "FP", "TN", "FN")},
                    "verdicts_changed_vs_k10_t1": {c: f"{t1[c]['verdict']}->{rows[c]['verdict']} (label {L[c]['label']})" for c in ids if rows[c]["verdict"] != t1[c]["verdict"]},
                    "explanation_proxy": grounding(rows, ids), "tokens": cost(rows, ids)}
        sens[V] = b
    llm["sensitivity_k30_posthoc"] = sens

    # deterministic methods
    for V in ("A", "B", "C", "D"):
        for method in ("lex", "term", "typed", "retrieval-only"):
            rows, srcs = run_rows(V, method)
            if not rows:
                continue
            verd = {c: r["verdict"] for c, r in rows.items()}
            b = {"sources": srcs, "sets": {}}
            for s, f in SETS.items():
                ids = sorted(c for c in rows if f(L[c]))
                if len(ids) != sum(1 for c in L if f(L[c])) or not ids:
                    continue
                x = cm([(L[c]["label"], verd[c]) for c in ids])
                x["explanation_proxy"] = grounding(rows, ids)
                x["slices"] = slices(verd, ids)
                cert = [c for c in ids if c not in lc]
                x["excluding_least_certain"] = {k: cm([(L[c]["label"], verd[c]) for c in cert])[k] for k in ("n", "TP", "FP", "TN", "FN")}
                x["always_conflict_reference"] = {"precision": fr(sum(1 for c in ids if L[c]["label"] == "conflict"), len(ids))}
                b["sets"][s] = x
            det.setdefault(V, {})[method] = b
    # .err logs of deterministic runs
    for p in sorted(glob.glob(str(R / "test" / "*.err"))):
        m = re.search(r"(\S+) variant (\S+) trial \d+: (\d+) cases, (\{.*?\})", Path(p).read_text())
        if m:
            method, V = m.group(1), m.group(2)
            rows = load(R / "test" / f"{V}_{method}.jsonl")
            check(rel(p), "verdict counts", dict(collections.Counter(r["verdict"] for r in rows.values())), eval(m.group(4), {"__builtins__": {}}))
    # dev table of CONFLICT_PIPELINE.md (frozen dev runs in runs/*.jsonl) vs test/ A runs restricted to dev
    doc = {"lex": [25, 11, 9, 9], "term": [22, 10, 10, 12], "retrieval-only": [23, 7, 13, 11], "llm_t1": [33, 0, 20, 1], "llm_t2": [33, 0, 20, 1], "llm_t3": [33, 0, 20, 1], "llm-nocand_t1": [26, 0, 20, 8]}
    devrep = {}
    for name, want in doc.items():
        for label, p in (("frozen dev run", R / f"A_{name}{'' if '_t' in name else '_t1'}.jsonl"), ("166-case run restricted to dev", R / "test" / f"A_{name}.jsonl")):
            if p.exists():
                rows = load(p)
                ids = [c for c in rows if L[c]["set"] == "dev"]
                x = cm([(L[c]["label"], rows[c]["verdict"]) for c in ids])
                got = [x["TP"], x["FP"], x["TN"], x["FN"]]
                devrep[f"A_{name} ({label})"] = {"TP/FP/TN/FN": got, "n": len(ids)}
                check(f"evaluations/conflicts/CONFLICT_PIPELINE.md dev table vs {rel(p)}", f"A {name} TP/FP/TN/FN on dev", got, want)
    det["dev_table_reproduction_variant_A"] = devrep
    return llm, det, L, lc


# ----------------------------------------------------------------------------- 8. versioning / glossary change
def glossary_change():
    truth = {}
    for f, s in (("glossary_change_cases_discovery.jsonl", "discovery"), ("glossary_change_cases_heldout.jsonl", "heldout")):
        for c in jl(E / "private/fixtures" / f):
            c["_set"] = s
            truth[c["case_id"]] = c
    P = jl(E / "evaluations/evolution/glossary_change_predictions.jsonl")
    methods = sorted({p["method"] for p in P})

    def score(method, set_):
        tp = fn = fpu = unl = pred = outside = allf = n = 0
        for p in P:
            c = truth[p["case_id"]]
            if p["method"] != method or (set_ != "all" and c["_set"] != set_):
                continue
            a = set(c["affected"])
            u = set(c.get("mentions_unaffected") or [])
            pr = set(p["affected"])
            tp += len(a & pr)
            fn += len(a - pr)
            fpu += len(u & pr)
            unl += len(u)
            pred += len(pr)
            outside += len(pr - a - u)
            allf += a <= pr
            n += 1
        return {"cases": n, "recall_affected_observations": frw(tp, tp + fn), "precision_vs_listed(tp/(tp+fp_on_listed_unaffected))": fr(tp, tp + fpu),
                "precision_strict(tp/all_predicted)": fr(tp, pred), "false_alarms_on_listed_unaffected": fr(fpu, unl), "predicted_outside_both_lists": outside,
                "cases_with_all_affected_found": fr(allf, n), "tp": tp, "fn": fn, "fp_on_listed_unaffected": fpu, "pred": pred}
    res = {m: {s: score(m, s) for s in ("discovery", "heldout", "all")} for m in methods}
    rep = jload(E / "evaluations/evolution/glossary_change_scores.json")
    for m in methods:
        if m in rep:
            mine = res[m]["all"]
            for k in ("tp", "fn", "fp_on_listed_unaffected", "pred"):
                check("evaluations/evolution/glossary_change_scores.json", f"{m}.{k}", mine[k], rep[m][k])
            check("evaluations/evolution/glossary_change_scores.json", f"{m}.pred_outside_both_lists", mine["predicted_outside_both_lists"], rep[m]["pred_outside_both_lists"])
            check("evaluations/evolution/glossary_change_scores.json", f"{m}.cases_all_affected_found", mine["cases_with_all_affected_found"]["n"], rep[m]["cases_all_affected_found"])
    mech = {"_meta": meta("discovery (10 cases) and held-out (6 cases)", "predictions: mechanical (keyword phrases and case-to-term mapping chosen by the versioning researcher); labels: fixture-author agents, "
                          "who mark several affected/unaffected splits as arguable", True, "evaluations/evolution/glossary_change_predictions.jsonl + private/fixtures/glossary_change_cases_*.jsonl",
                          note="term-id methods exist only for variants with a glossary (C, D); keyword works on any variant; A and B have no mechanism beyond keyword search")}
    lj = {"_meta": meta("discovery (10 cases) and held-out (6 cases)", "predictions: Claude Sonnet (versioning researcher's harness); labels: fixture-author agents", True,
                        "same files")}
    for m in methods:
        (lj if m == "llm" else mech)[m] = res[m]
    return mech, lj


def versioning():
    out = {"_meta": meta("discovery repositories only (actual, pocketbase; two real upstream changes; 23 + 28 observations)",
                         "mechanical parts: none. Reference alignment and 'localization' are the versioning researcher's own reading (one agent, unchecked).",
                         "A is measured on observations, B/C on statements of the same observations (different unit, same source)",
                         "normalized/evolution/*, experiments/versioning/evolution/*, evaluations/evolution/reference_alignment_*.jsonl, results.json",
                         note="No held-out data and no variant D in any versioning experiment.")}
    # (a) own recomputation: observations whose claim is byte-identical before/after, normalized by two different normalizers
    tot = collections.Counter()
    per = {}
    for repo in ("actual", "pocketbase"):
        before = {o["id"]: o for o in jl(ROOT / f"experiments/versioning/evolution/{repo}/before.jsonl")}
        after = {o["id"]: o for o in jl(ROOT / f"experiments/versioning/evolution/{repo}/after.jsonl")}
        same = sorted(i for i in before if i in after and before[i]["claim"] == after[i]["claim"])
        c = collections.Counter()
        c["observations_with_identical_claim"] = len(same)
        for var, fn in (("B", "statements.jsonl"), ("C", "statements_C.jsonl")):
            sb = collections.defaultdict(list)
            sa = collections.defaultdict(list)
            for s in jl(E / f"normalized/evolution/D1_{repo}_before/{fn}"):
                sb[s["obs_id"]].append(s)
            for s in jl(E / f"normalized/evolution/D1_{repo}_after/{fn}"):
                sa[s["obs_id"]].append(s)
            for o in same:
                c[f"{var}_statements_before"] += len(sb[o])
                c[f"{var}_statements_after"] += len(sa[o])
                ta = [x["text"] for x in sa[o]]
                c[f"{var}_before_statements_with_identical_text_after"] += sum(1 for x in sb[o] if x["text"] in ta)
                c[f"{var}_observations_same_statement_count"] += len(sb[o]) == len(sa[o])
                c[f"{var}_observations_all_statements_identical"] += sorted(x["text"] for x in sb[o]) == sorted(ta)
                amap = {x["sid"]: x for x in sa[o]}
                c[f"{var}_same_sid_pairs"] += sum(1 for x in sb[o] if x["sid"] in amap)
                c[f"{var}_same_sid_identical_text"] += sum(1 for x in sb[o] if x["sid"] in amap and amap[x["sid"]]["text"] == x["text"])
                if var == "C":
                    firm = lambda x: frozenset(t["concept"] for t in x.get("terms") or [] if t.get("mapping") in ("exact", "alias", "subtype"))
                    c["C_same_sid_identical_firm_term_set"] += sum(1 for x in sb[o] if x["sid"] in amap and firm(amap[x["sid"]]) == firm(x))
        per[repo] = dict(c)
        tot.update(c)
    n = tot["observations_with_identical_claim"]
    out["identity_under_renormalization_of_identical_claims(recomputed)"] = {
        "A_claims_identical": fr(n, n), "A_note": "identical by construction: the first study's author copied unchanged claims byte for byte",
        "B_statements_identical_text": fr(tot["B_before_statements_with_identical_text_after"], tot["B_statements_before"]),
        "C_statements_identical_text": fr(tot["C_before_statements_with_identical_text_after"], tot["C_statements_before"]),
        "B_observations_all_statements_identical": fr(tot["B_observations_all_statements_identical"], n),
        "C_observations_all_statements_identical": fr(tot["C_observations_all_statements_identical"], n),
        "B_observations_same_statement_count": fr(tot["B_observations_same_statement_count"], n),
        "C_same_sid_identical_firm_term_set": fr(tot["C_same_sid_identical_firm_term_set"], tot["C_same_sid_pairs"]),
        "statements_after": tot["B_statements_after"], "per_repo": per}
    R = jload(E / "evaluations/evolution/results.json")
    er = R["experiment_4_identity_operations"]["equivalent_rewrite"]["total"]
    w = "evaluations/evolution/results.json (experiment_4 equivalent_rewrite.total)"
    check(w, "observations", n, er["observations"])
    check(w, "B statements before/after", [tot["B_statements_before"], tot["B_statements_after"]], [er["B_statements_before"], er["B_statements_after"]])
    check(w, "B_text_identical", tot["B_before_statements_with_identical_text_after"], er["B_text_identical"])
    check(w, "C_text_identical", tot["C_before_statements_with_identical_text_after"], er["C_text_identical"])
    check(w, "cut differs obs", n - tot["B_observations_same_statement_count"], er["B_cut_differs_obs"])
    # (b) reference alignment, recomputed from the researcher's alignment files
    ao = collections.Counter()
    st = collections.Counter()
    for f in sorted(glob.glob(str(E / "evaluations/evolution/reference_alignment_*_*.jsonl"))):
        if "_x_" in f:
            continue
        for row in jl(f):
            if "d1_obs" not in row:
                continue
            ao[row["relation"]] += 1
            for sid, x in (row.get("statements") or {}).items():
                st[x["relation"]] += 1
    out["independent_extraction_1to1_counterpart(reference alignment by the versioning researcher)"] = {
        "judgment_by": "versioning researcher agent (own alignment, not checked by a second reader)",
        "A_observations_1to1": frw(ao["1:1"], sum(ao.values())), "A_observations_no_counterpart": fr(ao["none"], sum(ao.values())),
        "BC_statements_1to1": frw(st["1:1"], sum(st.values())), "BC_statements_no_counterpart": fr(st["none"], sum(st.values())),
        "A_relations": dict(ao), "BC_relations": dict(st),
        "note": "B and C share cuts and sids, so the shares are identical for B and C by construction; units differ between A (observation) and B/C (statement)"}
    t2 = R["experiment_2_reextraction"]["totals"]
    w = "evaluations/evolution/results.json (experiment_2 totals)"
    check(w, "A 1:1 / total", [ao["1:1"], sum(ao.values())], [t2["reference_A_observations"]["1:1"], t2["reference_A_observations"]["total"]])
    check(w, "BC 1:1 / total", [st["1:1"], sum(st.values())], [t2["reference_BC_statements"]["1:1"], t2["reference_BC_statements"]["total"]])
    check(w, "BC none", st["none"], t2["reference_BC_statements"]["none"])
    # (c) copied (not recomputable without re-running matchers; LLM cache-dependent)
    e1 = R["experiment_1_one_author"]["repos"]
    cp = {}
    for repo, d in e1.items():
        cp[repo] = {"truth": d["truth_counts"]}
        for var, vd in d["variants"].items():
            for mname, md in vd["matchers"].items():
                ol, ul = md["obs_level"], md["unit_level"]
                cp[repo][f"{var}/{mname}"] = {"pairs_correct": ol["pairs_correct"], "pairs_wrong": ol["pairs_wrong"], "pairs_missed": ol["pairs_missed"],
                                              "observations_fully_correct": fr(ol["units_fully_correct"], ol["units_total"]),
                                              "observations_reported_changed": ol["obs_reported_changed"], "observations_truly_changed": ol["obs_truly_changed"],
                                              "unchanged_observations_reported_changed": ol["changed_false_positive"],
                                              "reviewer_visible_units": ul["reviewer_visible"]}
    out["evolution_one_author_copied_from_results_json"] = {"_meta": meta("discovery repositories (actual, pocketbase)", "matchers: text/signature mechanical, 'llm' = Claude Sonnet; truth = first study's expected_diff.json",
                                                                         "same two changes for A, B, C; A's 'unchanged' is circular (copied text)", "evaluations/evolution/results.json", recomputed=False), **cp}
    out["positional_sid_copied"] = R["experiment_4_identity_operations"]["positional_sid"]
    return out


# ----------------------------------------------------------------------------- 9. adversarial review
def adversarial():
    A = E / "evaluations/adversarial"
    lab = {l["case_id"]: l for l in jl(A / "cases/labels.jsonl")}
    out_l = {"_meta": meta("discovery repositories (63 new cases by the adversary; C/D on a 22-case subset)",
                           "conflict judge Claude Sonnet, 2 trials; cases and labels by the adversarial reviewer agent (lead's model family), 8 labels marked debatable",
                           "A and B: yes (63). C and D: 22-case subset only; compare C/D with A/B on that subset only",
                           "evaluations/adversarial/runs/*.jsonl + cases/labels.jsonl")}
    out_m = {"_meta": meta("discovery repositories (63 / 22 cases)", "none at run time; labels by the adversarial reviewer agent", "see llm block",
                           "evaluations/adversarial/runs/*_{lex,term,typed,retrieval-only}.jsonl")}
    rep = jload(A / "runs/summary.json")
    sub = set((A / "cases/cd_subset.txt").read_text().replace(",", " ").split())
    for p in sorted(glob.glob(str(A / "runs/*.jsonl"))):
        name = Path(p).stem
        m = re.match(r"^([ABCD])_(lex|term|typed|retrieval-only|llm_t(\d))$", name)
        if not m:
            continue
        rows = {d["case_id"]: d for d in jl(p)}
        ids = sorted(rows)
        full = cm([(lab[c]["label"], rows[c]["verdict"]) for c in ids])
        firm = cm([(lab[c]["label"], rows[c]["verdict"]) for c in ids if not lab[c]["debatable"]])
        s22 = cm([(lab[c]["label"], rows[c]["verdict"]) for c in ids if c in sub])
        blk = {"cases": len(ids), "all": full, "firm_labels_only": {k: firm[k] for k in ("n", "TP", "FP", "TN", "FN")}, "cd_subset_22": {k: s22[k] for k in ("n", "TP", "FP", "TN", "FN")},
               "errors": {c: ("FN" if lab[c]["label"] == "conflict" else "FP") for c in ids if (rows[c]["verdict"] == "conflict") != (lab[c]["label"] == "conflict")}}
        (out_l if "llm" in name else out_m)[name] = blk
        key = name.replace("_llm_t", "/llm/t").replace("_", "/")
        if key in rep:
            check("evaluations/adversarial/runs/summary.json", f"{key} all TP/FP/TN/FN", [full[k] for k in ("TP", "FP", "TN", "FN")], [rep[key]["all"].get(k, 0) for k in ("TP", "FP", "TN", "FN")])
            check("evaluations/adversarial/runs/summary.json", f"{key} firm TP/FP/TN/FN", [firm[k] for k in ("TP", "FP", "TN", "FN")], [rep[key]["firm"].get(k, 0) for k in ("TP", "FP", "TN", "FN")])
    # flips
    for V in "ABCD":
        a, b = A / f"runs/{V}_llm_t1.jsonl", A / f"runs/{V}_llm_t2.jsonl"
        if a.exists() and b.exists():
            ra = {d["case_id"]: d["verdict"] for d in jl(a)}
            rb = {d["case_id"]: d["verdict"] for d in jl(b)}
            out_l[f"{V}_flips_t1_t2"] = fr(sum(1 for c in ra if ra[c] != rb.get(c)), len(ra))
    S = jl(A / "sample_inspection.jsonl")
    nd = sum(1 for s in S if s["verdict"] == "defect")
    deb = sum(1 for s in S if s["verdict"] != "defect" and s.get("debatable"))
    F = jl(A / "findings.jsonl")
    audit = {"_meta": meta("discovery (120 statements of team A's statements_C.jsonl, 30 per repository, seeded random sample)",
                           "adversarial reviewer agent (lead's model family), single reader", "n/a (B/C/D text only; no equivalent audit of A)", "evaluations/adversarial/sample_inspection.jsonl, findings.jsonl"),
             "defective_statements": frw(nd, len(S)), "defective_or_debatable": frw(nd + deb, len(S)),
             "defects_by_type": dict(collections.Counter(s.get("type") for s in S if s["verdict"] == "defect")),
             "defects_by_repo": dict(collections.Counter(s.get("repo") for s in S if s["verdict"] == "defect")),
             "defects_inherent_to_rules": fr(sum(1 for s in S if s["verdict"] == "defect" and s.get("inherent")), nd),
             "defects_flagged_by_normalizer": fr(sum(1 for s in S if s["verdict"] == "defect" and s.get("normalizer_flagged")), nd),
             "statements_with_term_issue": fr(sum(1 for s in S if s.get("term_issue")), len(S)),
             "findings_total": len(F), "findings_by_area_severity": {f"{a}/{sv}": n for (a, sv), n in sorted(collections.Counter((f.get("area"), f.get("severity")) for f in F).items())},
             "findings_inherent": fr(sum(1 for f in F if f.get("inherent") is True), len(F))}
    return out_l, out_m, audit


# ----------------------------------------------------------------------------- main
def main():
    mech, lj = {}, {}
    mech["baseline_reproduction"] = baseline_reproduction()
    nd_a, NA = normalization("discovery", "normalized/discovery/A", DISC_REPOS, "observations/_combined/discovery.jsonl", "A (rule designer's side; stored specification for all downstream tests)")
    nd_c, NC = normalization("discovery", "normalized/discovery/C", DISC_REPOS, "observations/_combined/discovery.jsonl", "C (independent; rules only)")
    nh, NH = normalization("heldout", "normalized/heldout", HELD_REPOS, "observations/_heldout/sample.jsonl", "held-out outsiders (frozen rules; one normalizer per repository pair, no second team)")
    mech["normalization_coverage_and_effort"] = {
        "_meta": meta("discovery (153 observations, two teams) and held-out (90 observations, one team)", "self-reported by the normalizer agents (normalizable label, decisions); spans and counts mechanical",
                      "n/a for A (not normalized); B, C, D share the same statements (same cuts and sids)",
                      "normalized/**/observations.jsonl, statements*.jsonl, mapping_report.json, failures.jsonl, TYPED_NOTES.md; rules/lint.py",
                      note="'normalizable' and 'decisions' are self-reports of the authoring agents, not measured time. The observation's `detail` field was not normalized in any set."),
        "discovery_team_A": nd_a, "discovery_team_C": nd_c, "heldout": nh}
    am, aj, at = agreement(NA, NC)
    mech["atomicity_agreement_mechanical"] = am
    lj["atomicity_agreement_judge"] = aj
    mech["term_identity_agreement"] = at
    gs, ga = glossaries()
    mech["glossary_sizes"] = {"_meta": meta("discovery, discovery_second (2 repos), held-out", "none", True, "glossary/*/*.json"), **gs}
    mech["glossary_agreement_two_authors"] = ga
    ret, sto = retrieval_and_storage()
    mech["retrieval"] = ret
    mech["storage_and_processing"] = sto
    lj["meaning_preservation_fidelity"] = fidelity()
    lj["question_answering"] = qa()
    cl, cd, L, lc = conflicts()
    lj["conflict_detection_llm_judge"] = cl
    mech["conflict_detection_deterministic"] = cd
    gm, gl = glossary_change()
    mech["glossary_change_impact"] = gm
    lj["glossary_change_impact_llm"] = gl
    mech["versioning_identity"] = versioning()
    al, amech, audit = adversarial()
    lj["adversarial_conflict_cases_llm_judge"] = al
    mech["adversarial_conflict_cases_deterministic"] = amech
    lj["adversarial_statement_audit"] = audit
    # token cost table (mechanical measurement of LLM usage)
    tok = {"_meta": meta("per set", "none (token counts reported by the CLI and stored per case)", "same cases per set; prompts differ by variant", "conflict runs cost{}")}
    for V in ("A", "Aplus", "B", "C", "D"):
        if V in cl:
            tok[V] = {s: {"input_tokens_per_case_mean_over_trials": round(sum(x["input_tokens_per_case"] for x in b["tokens"].values()) / len(b["tokens"])),
                          "output_tokens_per_case_mean_over_trials": round(sum(x["output_tokens_per_case"] for x in b["tokens"].values()) / len(b["tokens"])),
                          "candidates_shown_per_case": b["tokens"]["t1"]["candidates_shown_per_case"]} for s, b in cl[V]["sets"].items()}
    mech["conflict_review_token_cost"] = tok
    summary = {
        "meta": {
            "generated_by": "experiments/controlled-language/results/evaluate.py (independent evaluator; recomputation from raw files)",
            "human_validation": "none. No independent human validated any content, label or judgment in this experiment.",
            "models": {"authoring (rules, glossaries, normalization, mapping, typed assertions, fixtures, labels, alignment judge, adversary, versioning reference)": "subagents of the lead's model family (Claude Fable 5.2 per methodology.md)",
                       "question answerer": "Claude Sonnet (claude -p --model sonnet)", "answer grader and fidelity judge": "Claude Opus (claude -p --model opus)",
                       "conflict judge": "Claude Sonnet (claude -p --model sonnet; CLI reported claude-sonnet-5-5)", "embeddings": "BAAI/bge-small-en-v1.5"},
            "variants": {"A": "original natural language (first study's model)", "Aplus": "A's claim + the observation's uncertainty and source-conflict text (conflict review only, post-hoc)",
                         "B": "atomic controlled-language statements (team A)", "C": "B + glossary term mapping", "D": "C + optional typed assertions"},
            "ratio_format": "{n, d, pct}; wilson95_pct where given is a 95% Wilson interval in percent",
        },
        "mechanical": mech,
        "llm_judged": lj,
        "consistency_checks_against_existing_aggregates": {"run": CHECKS["run"], "passed": CHECKS["passed"], "failed": CHECKS["run"] - CHECKS["passed"],
                                                           "note": "each check compares one recomputed figure with the figure in an existing score file, summary or log"},
        "discrepancies_found_by_script": DISCREPANCIES,
    }
    OUT.write_text(json.dumps(summary, indent=1, ensure_ascii=False) + "\n")
    print(f"wrote {rel(OUT)}  ({OUT.stat().st_size} bytes); {len(DISCREPANCIES)} discrepancies")
    for d in DISCREPANCIES:
        print("  DISCREPANCY", json.dumps(d, ensure_ascii=False)[:400])


if __name__ == "__main__":
    main()
