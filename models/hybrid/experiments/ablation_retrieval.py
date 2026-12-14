"""Experiment (a): retrieval ablation on the author's SELF-TEST questions."""
import json, os, time, itertools, statistics
import numpy as np
from common import fresh_model, save, obs_rank, HERE
from adapter import tokenize

ARMS = ["bm25", "bm25_ent", "emb", "graph", "bm25+emb", "bm25_ent+emb", "bm25+graph", "emb+graph",
        "bm25+emb+graph", "bm25_ent+emb+graph"]
EXPAND = ["bm25", "emb", "bm25+emb", "bm25_ent+emb"]

def main():
    qs = json.load(open(os.path.join(HERE, "selftest_questions.json")))["questions"]
    m, _ = fresh_model("abl")
    claims = {}
    for u in m.unit_ids():
        claims.setdefault(u.rsplit(".", 1)[0], []).append(m.get(u)["text"])
    m.search("warm up", 5)  # load the embedding model outside the timings
    configs = [(a, 0.0, 5) for a in ARMS] + [(a, 0.5, 5) for a in EXPAND] + [(a, 0.1, 3) for a in ("emb", "bm25_ent+emb")]
    table, per_q, tops = {}, {}, {}
    for arm, expand, seeds in configs:
        name = arm + (f"+expand(w={expand},seeds={seeds})" if expand else "")
        rows, lat = [], []
        for typ, q, gold in qs:
            t = time.perf_counter()
            res, top = m.search_scored(q, 60, mode=arm, expand=expand, expand_seeds=seeds)
            lat.append(time.perf_counter() - t)
            ranked = obs_rank(m, [u for u, _ in res])
            tops.setdefault(name, []).append((typ, top))
            if typ == "U":
                continue
            first = next((i for i, o in enumerate(ranked) if o in gold), None)
            row = {"type": typ, "q": q,
                   "r1": len(set(ranked[:1]) & set(gold)) / len(gold),
                   "r5": len(set(ranked[:5]) & set(gold)) / len(gold),
                   "r10": len(set(ranked[:10]) & set(gold)) / len(gold),
                   "hit5": float(first is not None and first < 5),
                   "mrr": 0.0 if first is None or first >= 10 else 1.0 / (first + 1)}
            rows.append(row)
        per_q[name] = rows
        agg = {}
        for grp in ("all", "L", "P", "R"):
            rs = [r for r in rows if grp == "all" or r["type"] == grp]
            agg[grp] = {"n": len(rs), **{k: round(float(np.mean([r[k] for r in rs])), 3) for k in ("r1", "r5", "r10", "mrr")}}
        agg["query_ms_mean"] = round(1000 * statistics.mean(lat), 2)
        table[name] = agg
    # lexical overlap of questions with their gold claims (shows P really shares few words)
    overlap = {}
    for grp in ("L", "P", "R"):
        vals = []
        for typ, q, gold in qs:
            if typ != grp: continue
            qt = set(tokenize(q)); ct = set(tokenize(" ".join(t for g in gold for t in claims[g])))
            vals.append(len(qt & ct) / max(1, len(qt)))
        overlap[grp] = round(float(np.mean(vals)), 3)
    # pairwise wins at hit@5
    wins = {}
    for a, b in itertools.permutations(["bm25", "emb", "graph", "bm25+emb", "bm25_ent+emb", "bm25+emb+graph"], 2):
        w = [ra["q"] for ra, rb in zip(per_q[a], per_q[b]) if ra["hit5"] and not rb["hit5"]]
        wins[f"{a} hits@5 where {b} misses"] = {"count": len(w), "examples": w[:4]}
    # abstention: can the top score separate answerable from unanswerable questions?
    abst = {}
    for name in ("bm25", "emb", "graph"):
        pos = [t.get(name, 0.0) for typ, t in tops[name] if typ != "U"]
        neg = [t.get(name, 0.0) for typ, t in tops[name] if typ == "U"]
        auc = float(np.mean([(p > n) + 0.5 * (p == n) for p in pos for n in neg]))
        best = max(((sum(p >= th for p in pos) + sum(n < th for n in neg)) / (len(pos) + len(neg)), th)
                   for th in sorted(set(pos + neg)))
        # threshold that keeps every answerable question: how many unanswerable would be refused?
        th_safe = min(pos)
        abst[name] = {"auroc": round(auc, 3), "best_accuracy": round(best[0], 3), "best_threshold": round(best[1], 3),
                      "answerable_min": round(min(pos), 3), "unanswerable_max": round(max(neg), 3),
                      "unanswerable_refused_at_zero_answerable_loss": f"{sum(n < th_safe for n in neg)}/{len(neg)}"}
    out = {"label": "SELF-TEST (questions written by the model author)", "n_questions": len(qs),
           "n_by_type": {t: sum(1 for x in qs if x[0] == t) for t in "LPRU"},
           "query_token_overlap_with_gold_claim": overlap, "arms": table, "pairwise_hit5_wins": wins,
           "abstention_by_top_score": abst,
           "misses_at_10_default": [r["q"] for r in per_q["bm25_ent+emb"] if r["r10"] < 1.0]}
    save("a_retrieval_ablation", out)
    print(f"{'arm':40s} {'R@1':>6s} {'R@5':>6s} {'R@10':>6s} {'MRR':>6s} | {'L R@5':>6s} {'P R@5':>6s} {'R R@5':>6s} | ms")
    for name, a in table.items():
        print(f"{name:40s} {a['all']['r1']:6.3f} {a['all']['r5']:6.3f} {a['all']['r10']:6.3f} {a['all']['mrr']:6.3f} | "
              f"{a['L']['r5']:6.3f} {a['P']['r5']:6.3f} {a['R']['r5']:6.3f} | {a['query_ms_mean']}")
    print("overlap", overlap); print(json.dumps(abst)); print({k: v["count"] for k, v in wins.items()})
    print("misses@10 default:", out["misses_at_10_default"])

if __name__ == "__main__":
    main()
