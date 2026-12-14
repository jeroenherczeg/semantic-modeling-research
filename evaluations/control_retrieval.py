#!/usr/bin/env python3
"""Control: same retriever for every model, so differences come from the stored surface, not the search code.
Per observation: text = model.render(units_for_observation(obs), 'spec'). Retrievers: BM25, bge-small embeddings, RRF fusion.
Also a 'raw claim' baseline (the observation claim text itself, no model)."""
import json, sys, tempfile, importlib.util, re
from pathlib import Path
import numpy as np
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer
ROOT = Path(__file__).resolve().parent.parent
obs = [json.loads(l) for l in open(ROOT / "observations/_combined/discovery.jsonl")]
qs = [json.loads(l) for l in open(ROOT / "evaluations/fixtures/questions.jsonl")]
qs = [q for q in qs if q["answerable"]]
enc = SentenceTransformer("BAAI/bge-small-en-v1.5")
tok = lambda s: re.findall(r"[a-z0-9]+", s.lower())
def texts_for(model, data):
    d = ROOT / "models" / model
    sys.path.insert(0, str(d))
    for m in ("adapter", "schema", "checks", "xl", "build"): sys.modules.pop(m, None)
    spec = importlib.util.spec_from_file_location("adapter", d / "adapter.py"); mod = importlib.util.module_from_spec(spec)
    sys.modules["adapter"] = mod; spec.loader.exec_module(mod)
    m = mod.Model(tempfile.mkdtemp()); m.load(str(d / data))
    out = {o["id"]: m.render(m.units_for_observation(o["id"]), "spec") for o in obs}
    sys.path.pop(0); return out
def evaluate(texts):
    ids = list(texts); docs = [texts[i] for i in ids]
    bm = BM25Okapi([tok(d) for d in docs])
    E = enc.encode(docs, normalize_embeddings=True, batch_size=32)
    Q = enc.encode(["Represent this sentence for searching relevant passages: " + q["question"] for q in qs], normalize_embeddings=True)
    res = {}
    for name in ("bm25", "embed", "rrf"):
        ranks = []
        for qi, q in enumerate(qs):
            b = np.argsort(-bm.get_scores(tok(q["question"]))); e = np.argsort(-(E @ Q[qi]))
            if name == "bm25": order = b
            elif name == "embed": order = e
            else:
                sc = np.zeros(len(ids))
                for o in (b, e):
                    for r, i in enumerate(o): sc[i] += 1 / (60 + r)
                order = np.argsort(-sc)
            gold = set(q["gold_obs"]); ranks.append(next((r + 1 for r, i in enumerate(order) if ids[i] in gold), 999))
        para = [r for r, q in zip(ranks, qs) if q.get("paraphrased")]
        res[name] = dict(hit1=sum(r <= 1 for r in ranks), hit3=sum(r <= 3 for r in ranks), hit10=sum(r <= 10 for r in ranks), n=len(ranks),
                         para_hit3=sum(r <= 3 for r in para), para_n=len(para))
    return res
out = {"raw-claim": evaluate({o["id"]: o["claim"] for o in obs})}
for model, data in (("natural-language", "data/discovery.jsonl"), ("structured", "data/discovery.json"), ("hybrid", "data/discovery.json")):
    out[model] = evaluate(texts_for(model, data))
(ROOT / "results/control_retrieval.json").write_text(json.dumps(out, indent=1))
for k, v in out.items():
    print(k, {a: f"h1 {b['hit1']} h3 {b['hit3']} h10 {b['hit10']}/{b['n']} para3 {b['para_hit3']}/{b['para_n']}" for a, b in v.items()})
