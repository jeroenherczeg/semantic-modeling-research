"""SELF-TEST (author-written questions, see questions.py). Run from the workspace root:
   .venv/bin/python models/natural-language/experiments/selftest_retrieval.py [--embeddings]
Compares: family BM25 (the adapter), unit-level BM25, sentence-level BM25, and optionally
bge-small embeddings / reciprocal-rank fusion. A hit = any unit of an expected observation in top k."""
import json, os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
import adapter
from adapter import Model, tokens
from questions import ANSWERABLE, UNANSWERABLE

m = Model(tempfile.mkdtemp(), embeddings=False)
m.load(os.path.join(HERE, "..", "data", "discovery.jsonl"))
ix = m._index()
obs_of = {uid: set(u.get("obs", [])) for uid, u in ix.units.items()}


def rank_family(q):
    return [r["unit_id"] for r in m.search_scored(q, 10, abstain=False)]


def rank_units(q):
    qt = list(dict.fromkeys(tokens(q)))
    sc = sorted(((ix.bm25(qt, b, ix.unit_avg_len), u) for u, b in ix.bags.items()), key=lambda x: (-x[0], x[1]))
    return [u for s, u in sc if s > 0][:10]


_sent_bags = None
def rank_sentences(q):
    global _sent_bags
    from collections import Counter
    if _sent_bags is None:
        _sent_bags = [(u, Counter(tokens(s))) for u, ss in ix.sents.items() for s in ss]
    qt = list(dict.fromkeys(tokens(q)))
    avg = sum(sum(b.values()) for _, b in _sent_bags) / len(_sent_bags)
    sc = sorted(((ix.bm25(qt, b, avg), u) for u, b in _sent_bags), key=lambda x: (-x[0], x[1]))
    out = []
    for s, u in sc:
        if s > 0 and u not in out:
            out.append(u)
    return out[:10]


def evaluate(name, rank):
    res = {"n": len(ANSWERABLE)}
    for k in (1, 3, 10):
        res[f"hit@{k}"] = 0
    by_style = {"lex": [0, 0], "para": [0, 0]}
    misses = []
    for q, exp, style in ANSWERABLE:
        r = rank(q)
        for k in (1, 3, 10):
            if any(obs_of[u] & set(exp) for u in r[:k]):
                res[f"hit@{k}"] += 1
        by_style[style][1] += 1
        if any(obs_of[u] & set(exp) for u in r[:3]):
            by_style[style][0] += 1
        else:
            misses.append((q, exp, r[:3]))
    res["hit@3_lex"] = f"{by_style['lex'][0]}/{by_style['lex'][1]}"
    res["hit@3_para"] = f"{by_style['para'][0]}/{by_style['para'][1]}"
    print(f"{name:28s} " + "  ".join(f"{k}={v}" for k, v in res.items()))
    return res, misses


results = {}
results["bm25_family (adapter)"], misses = evaluate("bm25_family (adapter)", rank_family)
for q, exp, got in misses:
    print("   miss@3:", q, exp, got)
results["bm25_unit"], _ = evaluate("bm25_unit", rank_units)
results["bm25_sentence"], _ = evaluate("bm25_sentence", rank_sentences)

# abstention: sweep the coverage threshold
print("\nabstention sweep (coverage of the query's IDF mass by the best family)")
cov_a = [(m.search_scored(q, 1, abstain=False) or [{"coverage": 0}])[0]["coverage"] for q, _, _ in ANSWERABLE]
cov_u = [((m.search_scored(q, 1, abstain=False) or [{"coverage": 0}])[0]["coverage"], kind) for q, kind in UNANSWERABLE]
sweep = []
for th in (0.2, 0.34, 0.5, 0.6, 0.7, 0.8):
    wrong = sum(c < th for c in cov_a)
    near = sum(c < th for c, k in cov_u if k == "near"); far = sum(c < th for c, k in cov_u if k == "far")
    sweep.append({"threshold": th, "answerable_wrongly_abstained": f"{wrong}/{len(cov_a)}",
                  "near_domain_abstained": f"{near}/{sum(k == 'near' for _, k in cov_u)}",
                  "far_domain_abstained": f"{far}/{sum(k == 'far' for _, k in cov_u)}"})
    print("  ", sweep[-1])
results["abstention_sweep"] = sweep
results["abstention_at_adapter_threshold"] = {
    "threshold": adapter.ABSTAIN_COVERAGE,
    "answerable_returned": sum(bool(m.search(q, 10)) for q, _, _ in ANSWERABLE),
    "unanswerable_abstained": sum(not m.search(q, 10) for q, _ in UNANSWERABLE), "unanswerable_n": len(UNANSWERABLE)}
print(results["abstention_at_adapter_threshold"])

if "--embeddings" in sys.argv:
    try:
        os.environ.setdefault("HF_HUB_OFFLINE", "1")
        import numpy as np
        from sentence_transformers import SentenceTransformer
        t = time.time()
        st = SentenceTransformer("BAAI/bge-small-en-v1.5")
        roots = sorted(ix.fam_bags)
        docs = [(ix.units[r].get("title", "") + ". " + ix.units[r]["text"]) for r in roots]
        E = st.encode(docs, normalize_embeddings=True, show_progress_bar=False)
        enc_time = time.time() - t

        def rank_emb(q):
            v = st.encode(["Represent this sentence for searching relevant passages: " + q], normalize_embeddings=True, show_progress_bar=False)[0]
            return [roots[i] for i in np.argsort(-(E @ v))[:10]]

        def rank_rrf(q):
            sc = {}
            for r in (rank_family(q), rank_emb(q)):
                fams = list(dict.fromkeys(ix.family_of[u] for u in r))
                for i, root in enumerate(fams):
                    sc[root] = sc.get(root, 0) + 1 / (60 + i)
            return sorted(sc, key=lambda u: (-sc[u], u))[:10]
        results["bge_small_family"], _ = evaluate("bge_small_family", rank_emb)
        results["rrf_bm25+bge"], _ = evaluate("rrf_bm25+bge", rank_rrf)
        results["embedding_encode_seconds"] = round(enc_time, 1)
        sims_a = [float(max(E @ st.encode(["Represent this sentence for searching relevant passages: " + q], normalize_embeddings=True, show_progress_bar=False)[0])) for q, _, _ in ANSWERABLE]
        sims_u = [float(max(E @ st.encode(["Represent this sentence for searching relevant passages: " + q], normalize_embeddings=True, show_progress_bar=False)[0])) for q, _ in UNANSWERABLE]
        results["embedding_top_similarity"] = {"answerable_min": round(min(sims_a), 3), "answerable_median": round(sorted(sims_a)[len(sims_a) // 2], 3),
                                               "unanswerable_max": round(max(sims_u), 3), "unanswerable_median": round(sorted(sims_u)[len(sims_u) // 2], 3)}
        for th in (0.66, 0.68, 0.70):
            results["embedding_top_similarity"][f"abstain_below_{th}"] = {
                "answerable_wrongly_abstained": f"{sum(x < th for x in sims_a)}/{len(sims_a)}",
                "unanswerable_abstained": f"{sum(x < th for x in sims_u)}/{len(sims_u)}"}
        print(results["embedding_top_similarity"])
        mh = Model(tempfile.mkdtemp(), embeddings=True)
        mh.load(os.path.join(HERE, "..", "data", "discovery.jsonl"))
        t = time.time(); mh.search("warm up")
        results["hybrid_first_search_seconds"] = round(time.time() - t, 2)
        t = time.time(); mh.search("how many attempts")
        results["hybrid_later_search_seconds"] = round(time.time() - t, 3)
        results["adapter_hybrid (default)"], hm = evaluate("adapter hybrid (default)", lambda q: [r["unit_id"] for r in mh.search_scored(q, 10, abstain=False)])
        for q, exp, got in hm:
            print("   hybrid miss@3:", q, exp, got)
        results["adapter_hybrid_abstention"] = {
            "threshold": adapter.DENSE_ABSTAIN,
            "answerable_returned": f"{sum(bool(mh.search(q, 10)) for q, _, _ in ANSWERABLE)}/{len(ANSWERABLE)}",
            "unanswerable_abstained": f"{sum(not mh.search(q, 10) for q, _ in UNANSWERABLE)}/{len(UNANSWERABLE)}"}
        print(results["adapter_hybrid_abstention"], results["hybrid_first_search_seconds"], results["hybrid_later_search_seconds"])
    except Exception as e:  # model not cached / offline
        results["embeddings"] = f"not measured: {type(e).__name__}: {str(e)[:200]}"
        print(results["embeddings"])
json.dump(results, open(os.path.join(HERE, "results_retrieval.json"), "w"), indent=1)
