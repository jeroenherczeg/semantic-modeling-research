"""Experiment (b): do typed links / shared entities find related behaviors that embeddings or
shared keywords miss, and vice versa?  Independent reference: cross-references between observations
written by the four extraction researchers (an observation's text fields naming another observation id)."""
import json, re, os, itertools
from collections import defaultdict
import numpy as np
from common import fresh_model, save
from adapter import tokenize, STRONG_ROLES, _BM25

K = 10
def main():
    m, _ = fresh_model("rel")
    ix = m._index()
    data = json.load(open(os.path.join(os.path.dirname(__file__), "..", "data", "discovery.json")))
    src = [json.loads(l) for l in open(os.path.join(os.path.dirname(__file__), "..", "..", "..", "observations", "_combined", "discovery.jsonl"))]
    idre = re.compile(r"\b(?:ACT|PB|TMP|IMM)-\d{3}\b")
    # ---- reference pairs from the source data (ranges like TMP-023..025 are expanded)
    ref = set()
    for o in src:
        blob = " ".join([o["claim"], o["uncertainty"], o["conflicts"], o["hard_to_model"], json.dumps(o.get("detail") or {})])
        ids = set(idre.findall(blob))
        for mm in re.finditer(r"\b(ACT|PB|TMP|IMM)-(\d{3})\.\.(?:(?:ACT|PB|TMP|IMM)-)?(\d{3})\b", blob):
            lo, hi = int(mm.group(2)), int(mm.group(3))
            ids |= {f"{mm.group(1)}-{n:03d}" for n in range(lo, hi + 1)}
        for t in ids:
            if t != o["id"] and any(t == x["id"] for x in src):
                ref.add(frozenset((o["id"], t)))
    obs_of = [s["obs"] for s in ix.stmts]
    obs_ids = sorted(set(obs_of))
    # ---- typed links at observation level
    link_pairs, link_types = set(), defaultdict(set)
    for n, s in enumerate(ix.stmts):
        for l in s["links"]:
            a, b = s["obs"], l["target"].rsplit(".", 1)[0]
            if a != b:
                link_pairs.add(frozenset((a, b))); link_types[frozenset((a, b))].add(l["type"])
    intra_links = sum(1 for s in ix.stmts for l in s["links"] if l["target"].rsplit(".", 1)[0] == s["obs"])
    # ---- shared entity (strong roles on both sides)
    ent_pairs = set()
    for e, members in ix.by_ent.items():
        strong = sorted({obs_of[n] for n, r in members if r in STRONG_ROLES})
        for a, b in itertools.combinations(strong, 2):
            ent_pairs.add(frozenset((a, b)))
    # ---- embedding and BM25 neighbours at observation level (max over statements)
    em = ix.emb(); sims = em @ em.T
    bm = ix.bm25(False)
    bsc = np.stack([bm.scores(tokenize(s["text"])) for s in ix.stmts])
    def topk_pairs(mat, k):
        pairs = set(); per_obs = {}
        for o in obs_ids:
            rows = [n for n, x in enumerate(obs_of) if x == o]
            best = defaultdict(float)
            for n in rows:
                for j in np.argsort(-mat[n])[: 6 * k]:
                    if obs_of[j] != o:
                        best[obs_of[j]] = max(best[obs_of[j]], float(mat[n, j]))
            top = sorted(best, key=lambda x: -best[x])[:k]
            per_obs[o] = top
            pairs |= {frozenset((o, t)) for t in top}
        return pairs, per_obs
    emb10, emb_per = topk_pairs(sims, K); emb5, _ = topk_pairs(sims, 5); emb3, emb3_per = topk_pairs(sims, 3)
    bm10, _ = topk_pairs(bsc, K); bm5, _ = topk_pairs(bsc, 5)
    def rec(found, truth): return {"found": len(found & truth), "of": len(truth), "recall": round(len(found & truth) / max(1, len(truth)), 3)}
    def prec(found, truth): return {"pairs_proposed": len(found), "in_reference": len(found & truth), "precision": round(len(found & truth) / max(1, len(found)), 3)}
    methods = {"typed-links(1 hop)": link_pairs, "shared-strong-entity": ent_pairs, "embedding top5": emb5,
               "embedding top10": emb10, "bm25 top5": bm5, "bm25 top10": bm10,
               "typed-links OR embedding top5": link_pairs | emb5}
    vs_ref = {k: {**rec(v, ref), **prec(v, ref)} for k, v in methods.items()}
    backed = link_pairs & ref; judged = link_pairs - ref
    ex = lambda pairs, n=6: [sorted(p) + sorted(link_types.get(p, [])) for p in sorted(pairs, key=sorted)[:n]]
    # typed links that neither embeddings nor keywords surface
    links_missed_emb = link_pairs - emb10; links_missed_bm = link_pairs - bm10; links_missed_both = link_pairs - emb10 - bm10
    # embedding neighbours with no graph connection at all (no link, no shared strong entity)
    emb_only = emb3 - link_pairs - ent_pairs
    emb_only_cross_repo = [p for p in emb_only if len({x.split("-")[0] for x in p}) > 1]
    out = {
        "reference": "cross-references written by the extraction researchers (not by the model author)",
        "reference_pairs": len(ref), "observation_pairs_with_typed_link": len(link_pairs),
        "typed_links_total": sum(len(s["links"]) for s in ix.stmts), "typed_links_intra_observation": intra_links,
        "typed_link_pairs_backed_by_source_crossref": len(backed), "typed_link_pairs_asserted_by_judgment_only": len(judged),
        "recall_and_precision_vs_reference": vs_ref,
        "typed_link_pairs_not_in_embedding_top10": {"count": len(links_missed_emb), "of": len(link_pairs), "examples": ex(links_missed_emb)},
        "typed_link_pairs_not_in_bm25_top10": {"count": len(links_missed_bm), "of": len(link_pairs)},
        "typed_link_pairs_missed_by_both": {"count": len(links_missed_both), "of": len(link_pairs), "examples": ex(links_missed_both, 10)},
        "by_link_type_missed_by_embedding_top10": {t: f"{sum(1 for p in links_missed_emb if t in link_types[p])}/{sum(1 for p in link_pairs if t in link_types[p])}" for t in sorted({t for v in link_types.values() for t in v})},
        "reference_pairs_missed_by_typed_links": {"count": len(ref - link_pairs), "found_by_embedding_top10": len((ref - link_pairs) & emb10), "examples": [sorted(p) for p in sorted(ref - link_pairs, key=sorted)[:10]]},
        "embedding_top3_pairs_without_any_graph_connection": {"count": len(emb_only), "of": len(emb3), "cross_repo": len(emb_only_cross_repo),
                                                              "examples": [sorted(p) for p in sorted(emb_only, key=sorted)[:25]]},
    }
    save("b_related_behavior", out)
    print(json.dumps(out, indent=1))

if __name__ == "__main__":
    main()
