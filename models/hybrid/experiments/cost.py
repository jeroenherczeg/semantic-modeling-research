"""Experiment (e): storage, build time, query time per component, and size of the hand-made layer."""
import json, os, re, time, sqlite3, shutil, tempfile, statistics
from collections import Counter
import numpy as np
import common  # noqa: F401 (puts the model directory on sys.path)
import adapter
from common import DATA, HERE, save
from adapter import Model, tokenize

def timed(fn, n=1):
    t = time.perf_counter()
    for _ in range(n): r = fn()
    return (time.perf_counter() - t) / n, r

def main():
    data = json.load(open(DATA))
    src = [json.loads(l) for l in open(os.path.join(HERE, "..", "..", "..", "observations", "_combined", "discovery.jsonl"))]
    d = tempfile.mkdtemp(prefix="hybrid-cost-")
    m = Model(d)
    t_load, _ = timed(lambda: m.load(DATA))
    ix = m._index()
    t_bm25, _ = timed(lambda: ix.bm25(False)); t_bm25e, _ = timed(lambda: ix.bm25(True)); t_ent, _ = timed(lambda: ix.ent_index())
    t_model, _ = timed(adapter._embedder)
    t_emb, em = timed(ix.emb)
    qs = [q for _, q, _ in json.load(open(os.path.join(HERE, "selftest_questions.json")))["questions"]]
    lat = {}
    for arm in ("bm25", "bm25_ent", "graph", "emb", "bm25_ent+emb"):
        m.search_scored(qs[0], 10, mode=arm)
        ts = []
        for q in qs:
            t = time.perf_counter(); m.search_scored(q, 10, mode=arm); ts.append(time.perf_counter() - t)
        lat[arm] = {"mean_ms": round(1000 * statistics.mean(ts), 2), "p95_ms": round(1000 * sorted(ts)[int(0.95 * len(ts))], 2)}
    t_rel, _ = timed(lambda: [m.related(u, 10) for u in ix.ids[:100]])
    t_check, findings = timed(m.check)
    t_fp, _ = timed(m.fingerprint, 20)
    t_render, txt = timed(lambda: m.render(ix.ids, "spec"))
    # one-statement edit cycle
    m.branch("x"); m.checkout("x")
    t_edit, _ = timed(lambda: (m.apply({"op": "modify", "id": "PB-009.1", "data": {"text": m.get("PB-009.1")["text"] + " Edited."}}), m.commit("e")))
    t_reidx, _ = timed(lambda: m.search("otp attempts", 5))
    t_merge, r = timed(lambda: m.merge("x", "main"))
    con = sqlite3.connect(os.path.join(d, "store.db"))
    sz = lambda q: con.execute(q).fetchone()[0] or 0
    storage = {"encoded_data_file_bytes": os.path.getsize(DATA),
               "source_jsonl_bytes": os.path.getsize(os.path.join(HERE, "..", "..", "..", "observations", "_combined", "discovery.jsonl")),
               "hand_written_annotation_bytes": sum(os.path.getsize(os.path.join(HERE, "..", "encoding", f)) for f in os.listdir(os.path.join(HERE, "..", "encoding")) if f.endswith((".ann", ".ent"))),
               "sqlite_objects_bytes": sz("SELECT SUM(LENGTH(body)) FROM objects"), "sqlite_trees_bytes": sz("SELECT SUM(LENGTH(body)) FROM trees"),
               "sqlite_embeddings_bytes": sz("SELECT SUM(LENGTH(vec)) FROM emb"), "sqlite_file_bytes_total": os.path.getsize(os.path.join(d, "store.db")),
               "embedding_dim": int(em.shape[1]), "bytes_per_revision_tree": len(adapter.canon(m._tree()))}
    S, E = data["statements"], data["entities"]
    idre = re.compile(r"\b(?:ACT|PB|TMP|IMM)-\d{3}\b")
    mentions = {o["id"]: set(idre.findall(" ".join([o["claim"], o["uncertainty"], o["conflicts"], o["hard_to_model"], json.dumps(o.get("detail") or {})]))) for o in src}
    backed = intra = judged = 0
    for s in S:
        for l in s["links"]:
            t = l["target"].rsplit(".", 1)[0]
            if t == s["obs"]: intra += 1
            elif t in mentions[s["obs"]] or s["obs"] in mentions[t]: backed += 1
            else: judged += 1
    ent_use = Counter(a["entity"] for s in S for a in s["about"])
    fact_keys = Counter((f["subject"], f["attr"], f["qualifier"]) for s in S for f in s["facts"])
    layer = {"observations": len(data["observations"]), "statements_units": len(S),
             "statements_per_observation": {"mean": round(len(S) / len(data["observations"]), 2), "max": max(Counter(s["obs"] for s in S).values()),
                                            "observations_split": sum(1 for v in Counter(s["obs"] for s in S).values() if v > 1)},
             "entities": len(E), "entities_by_kind": dict(Counter(e["kind"] for e in E)),
             "statement_entity_edges": sum(len(s["about"]) for s in S), "statement_entity_edges_by_role": dict(Counter(a["role"] for s in S for a in s["about"])),
             "entities_used_by_one_statement_only": sum(1 for e in E if ent_use[e["id"]] == 1),
             "statement_links": sum(len(s["links"]) for s in S), "statement_links_by_type": dict(Counter(l["type"] for s in S for l in s["links"])),
             "links_between_observations_named_by_the_source": backed, "links_between_observations_by_encoder_judgment_only": judged,
             "links_inside_one_observation_by_encoder_judgment": intra,
             "facts": sum(len(s["facts"]) for s in S), "distinct_fact_keys": len(fact_keys), "fact_keys_used_more_than_once": sum(1 for v in fact_keys.values() if v > 1),
             "statements_with_conditions": sum(1 for s in S if s["conditions"]), "statements_with_trigger": sum(1 for s in S if s["trigger"]),
             "kind_distribution": dict(Counter(s["kind"] for s in S)), "modality_distribution": dict(Counter(s["modality"] for s in S)),
             "statement_level_epistemic_overrides": sum(1 for s in S if s["epistemic"] != next(o for o in data["observations"] if o["id"] == s["obs"])["epistemic"]),
             "hand_asserted_items_total": "see DESIGN.md: every kind, modality, role, link, fact, condition and trigger is an encoder judgment; only text, evidence and the envelope fields are copied"}
    out = {"storage": storage,
           "build_seconds": {"load_153_observations_into_sqlite": round(t_load, 4), "bm25_index": round(t_bm25, 4), "bm25_with_entity_text_index": round(t_bm25e, 4),
                             "entity_label_index": round(t_ent, 4), "embedding_model_load": round(t_model, 2), "embed_310_statements_gpu": round(t_emb, 3)},
           "query": lat, "other_ms": {"related_per_unit": round(1000 * t_rel / 100, 3), "check_whole_revision": round(1000 * t_check, 1),
                                      "fingerprint": round(1000 * t_fp, 2), "render_spec_all_units": round(1000 * t_render, 1),
                                      "apply_plus_commit_one_statement": round(1000 * t_edit, 2), "first_search_after_edit_reindex": round(1000 * t_reidx, 1),
                                      "three_way_merge": round(1000 * t_merge, 1)},
           "entity_edge_layer": layer, "check_findings_on_loaded_data": dict(Counter(f["kind"] for f in findings))}
    save("e_cost", out)
    print(json.dumps(out, indent=1))
    shutil.rmtree(d, ignore_errors=True)

if __name__ == "__main__":
    main()
