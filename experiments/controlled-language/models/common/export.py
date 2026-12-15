#!/usr/bin/env python3
"""Steps 3 and 4 for one variant, plus retrieval counted two ways.

  * qa contexts:      evaluations/retrieval/qa_context/<model>/<set>/<qid>.txt
                      = render(agent_context) of the top-5 DISTINCT observations (hit statements marked)
  * fidelity renders: evaluations/fidelity/renders/<model>/<set>/<obs_id>.txt = render(spec)
  * retrieval:        evaluations/retrieval/summary_<set>_<model>.json
                      hit@k over ranked statements (the harness's way) and over distinct observations
With --model natural-language the first study's model is measured the same way (read-only, nothing is
written except the summary json; its qa contexts and renders already exist in results/).

usage: export.py --model syntax-only|ubiquitous-language|typed-extensions|natural-language --set discovery
                 --data FILE [--fixtures DIR] [--ablate-expansion]
"""
import argparse
import importlib.util
import json
import os
import sys
import tempfile
import time
from pathlib import Path

EXP = Path(__file__).resolve().parents[2]
ROOT = EXP.parents[1]
KS = (1, 3, 5, 10)


def jl(p):
    p = Path(p)
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


def load_class(model):
    d = (ROOT / "models" / model) if model == "natural-language" else (EXP / "models" / model)
    spec = importlib.util.spec_from_file_location(f"adapter_{model.replace('-', '_')}", d / "adapter.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod.Model


def hits(ranks, k):
    return [sum(1 for r in ranks if r and r <= k), len(ranks)]


def obs_ranking(m, query, k):
    """[(obs, [hit unit ids])] by best-ranked unit; works for the natural-language model too."""
    if hasattr(m, "search_observations"):
        return m.search_observations(query, k, with_hits=True)
    order, hit = [], {}
    for pos, uid in enumerate(m.search(query, k=len(m.unit_ids()))):
        for o in m.observations_for_unit(uid):
            if o not in hit:
                if len(order) >= k:
                    continue
                order.append(o)
                hit[o] = []
            if o in order and (pos < 10 or not hit[o]):
                hit[o].append(uid)
    return [(o, hit[o]) for o in order]


def measure(m, qs):
    rows = []
    for q in qs:
        gold = set(q.get("gold_obs") or [])
        units = m.search(q["question"], k=10)
        r_unit = next((i + 1 for i, u in enumerate(units) if gold & set(m.observations_for_unit(u))), None)
        ranked = obs_ranking(m, q["question"], 10)
        obs = [o for o, _ in ranked]
        r_obs = next((i + 1 for i, o in enumerate(obs) if o in gold), None)
        rows.append(dict(qid=q["qid"], answerable=q["answerable"], paraphrased=bool(q.get("paraphrased")),
                         n_gold=len(gold), n_units=len(units), rank_units=r_unit, rank_obs=r_obs,
                         distinct_obs_in_top10_units=len({o for u in units for o in m.observations_for_unit(u)}),
                         all_gold_in_top5_obs=bool(gold) and gold <= set(obs[:5]),
                         all_gold_in_top10_obs=bool(gold) and gold <= set(obs), top5=ranked[:5]))
    return rows


def summarize(rows):
    ans = [r for r in rows if r["answerable"]]
    para = [r for r in ans if r["paraphrased"]]
    multi = [r for r in ans if r["n_gold"] > 1]
    un = [r for r in rows if not r["answerable"]]
    out = {}
    for name, key in (("ranked_statements_like_harness", "rank_units"), ("distinct_observations", "rank_obs")):
        out[name] = {"all": {f"hit@{k}": hits([r[key] for r in ans], k) for k in KS},
                     "paraphrased": {f"hit@{k}": hits([r[key] for r in para], k) for k in KS}}
    out["multi_gold_all_in_top5_observations"] = [sum(r["all_gold_in_top5_obs"] for r in multi), len(multi)]
    out["multi_gold_all_in_top10_observations"] = [sum(r["all_gold_in_top10_obs"] for r in multi), len(multi)]
    out["unanswerable_empty_result"] = [sum(1 for r in un if r["n_units"] == 0), len(un)]
    out["mean_distinct_observations_in_top10_units"] = round(
        sum(r["distinct_obs_in_top10_units"] for r in rows) / max(1, len(rows)), 2)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--set", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--fixtures", default=None)
    ap.add_argument("--ablate-expansion", action="store_true",
                    help="also measure with alias expansion off / BM25-only / dense-only (C, D)")
    a = ap.parse_args()
    fixtures = Path(a.fixtures) if a.fixtures else ROOT / "evaluations" / ("fixtures" if a.set == "discovery" else "fixtures_heldout")
    qs = jl(fixtures / "questions.jsonl")
    checklists = jl(fixtures / "fidelity_checklists.jsonl")
    Model = load_class(a.model)
    is_nl = a.model == "natural-language"

    def fresh():
        wd = tempfile.mkdtemp(prefix=f"cl-export-{a.model}-")
        m = Model(wd)
        t = time.perf_counter()
        for f in a.data.split(","):
            m.load(str(Path(f).resolve()))
        return m, wd, time.perf_counter() - t

    m, wd, load_s = fresh()
    t = time.perf_counter()
    m.search("warm up the index and the embedding cache", k=1)
    first_search_s = time.perf_counter() - t
    res = dict(model=a.model, set=a.set, data=str(a.data), fixtures=str(fixtures), units=len(m.unit_ids()),
               load_seconds=round(load_s, 3), first_search_seconds_incl_embedding_all_units=round(first_search_s, 2),
               store_bytes_after_embedding=sum(f.stat().st_size for f in Path(wd).rglob("*") if f.is_file()),
               embeddings_active=bool(m.embeddings), questions=len(qs))
    rows = measure(m, qs)
    res["retrieval"] = summarize(rows)

    # ---- QA contexts (top-5 distinct observations)
    lens = []
    qa_dir = EXP / "evaluations" / "retrieval" / "qa_context" / a.model / a.set
    if not is_nl:
        qa_dir.mkdir(parents=True, exist_ok=True)
        for f in qa_dir.glob("*.txt"):
            f.unlink()
    for q, r in zip(qs, rows):
        if is_nl:       # same selection, for the length comparison only: every unit of the top-5 observations
            us = [u for o, _ in r["top5"] for u in m.units_for_observation(o)]
        else:
            us = [u for _, hs in r["top5"] for u in hs]
        ctx = m.render(us, "agent_context") if us else "(the store returned no results for this question)"
        lens.append(len(ctx))
        if not is_nl:
            (qa_dir / f"{q['qid']}.txt").write_text(ctx)
    if lens:
        res["qa_context"] = dict(dir=None if is_nl else str(qa_dir), n=len(lens), mean_chars=int(sum(lens) / len(lens)),
                                 max_chars=max(lens), min_chars=min(lens), cap_chars=None,
                                 selection="top-5 distinct observations" + (" (all units of each; not written)" if is_nl else ", all sibling statements"))
    # ---- fidelity renders
    if not is_nl:
        rd = EXP / "evaluations" / "fidelity" / "renders" / a.model / a.set
        rd.mkdir(parents=True, exist_ok=True)
        for f in rd.glob("*.txt"):
            f.unlink()
        no_units, chars = [], 0
        for c in checklists:
            us = m.units_for_observation(c["obs_id"])
            txt = m.render(us, "spec") if us else "(no stored units for this observation)"
            if not us:
                no_units.append(c["obs_id"])
            chars += len(txt)
            (rd / f"{c['obs_id']}.txt").write_text(txt)
        res["fidelity_renders"] = dict(dir=str(rd), observations=len(checklists), no_units=no_units,
                                       mean_chars=int(chars / max(1, len(checklists))))
    # ---- ablations of the search text (same store, switches only)
    if a.ablate_expansion and not is_nl:
        res["ablation"] = {}
        for name, env in (("expansion_off", dict(CL_EXPAND_BM25="0", CL_EXPAND_DENSE="0")),
                          ("expansion_bm25_only", dict(CL_EXPAND_BM25="1", CL_EXPAND_DENSE="0")),
                          ("expansion_dense_only", dict(CL_EXPAND_BM25="0", CL_EXPAND_DENSE="1"))):
            os.environ.update(env)
            m2, _, _ = fresh()
            res["ablation"][name] = summarize(measure(m2, qs))
            for k in env:
                os.environ.pop(k)
    res["rows"] = [dict(r, top5=[[o, hs] for o, hs in r["top5"]]) for r in rows]
    out = EXP / "evaluations" / "retrieval" / f"summary_{a.set}_{a.model}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != "rows"}, indent=1))


if __name__ == "__main__":
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    main()
