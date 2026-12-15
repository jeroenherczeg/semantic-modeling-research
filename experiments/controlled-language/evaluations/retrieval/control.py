#!/usr/bin/env python3
"""Shared-retriever control for the controlled-language experiment (modelled on evaluations/control_retrieval.py).

The SAME retriever code (BM25Okapi over [a-z0-9]+ tokens, bge-small-en-v1.5 embeddings, reciprocal-rank fusion)
is run over different stored surfaces, so differences come from the text and not from any model's search code.
The gold is always an observation id; hit@k is counted over DISTINCT observations.

Surfaces
  a  raw-claim              one document per observation: the observation's claim
  b  natural-language       one document per observation: first-study model render(units_for_observation, spec)
  c  B  syntax-only         controlled-language statements, no glossary
  d  C  ubiquitous-language statements with governed vocabulary (text only)
  e  C  + alias expansion   d + glossary names/aliases of the mapped terms appended to each statement
  f  D  typed-extensions    C text + the typed assertion lines
For c-f two granularities are reported:
  *.statements   one document per statement; an observation is ranked by its best statement
  *.concat       one document per observation: its statement texts joined in order
and, as the like-for-like counterpart of (b), *.render-spec = the variant's own render(spec) per observation.

usage: control.py [--set discovery] [--questions F] [--observations F] [--nl-data F] [--out F]
"""
import argparse
import importlib.util
import json
import os
import re
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")
import numpy as np
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer

EXP = Path(__file__).resolve().parents[2]
ROOT = EXP.parents[1]
VARIANTS = (("B", "syntax-only"), ("C", "ubiquitous-language"), ("D", "typed-extensions"))
KS = (1, 3, 5, 10)
tok = lambda s: re.findall(r"[a-z0-9]+", s.lower())


def jl(p):
    return [json.loads(l) for l in Path(p).read_text().splitlines() if l.strip()]


def load_model(adapter_dir, data):
    name = "ctl_adapter_" + re.sub(r"\W", "_", str(adapter_dir))
    spec = importlib.util.spec_from_file_location(name, Path(adapter_dir) / "adapter.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    m = mod.Model(tempfile.mkdtemp(prefix="cl-control-"), embeddings=False)
    for f in str(data).split(","):
        m.load(f)
    return m, mod


class Control:
    def __init__(self, qs):
        self.qs = qs
        self.enc = SentenceTransformer("BAAI/bge-small-en-v1.5")
        self.Q = self.enc.encode(["Represent this sentence for searching relevant passages: " + q["question"] for q in qs],
                                 normalize_embeddings=True)

    def evaluate(self, docs):
        """docs: [(obs_id, text)]; several documents may share an obs_id."""
        owners = [o for o, _ in docs]
        texts = [t for _, t in docs]
        bm = BM25Okapi([tok(t) or ["_"] for t in texts])
        E = self.enc.encode(texts, normalize_embeddings=True, batch_size=64)
        res = {}
        for name in ("bm25", "embed", "rrf"):
            ranks = []
            for qi, q in enumerate(self.qs):
                b = np.argsort(-bm.get_scores(tok(q["question"])), kind="stable")
                e = np.argsort(-(E @ self.Q[qi]), kind="stable")
                if name == "bm25":
                    order = b
                elif name == "embed":
                    order = e
                else:
                    sc = np.zeros(len(texts))
                    for o in (b, e):
                        sc[o] += 1.0 / (60 + np.arange(len(o)))
                    order = np.argsort(-sc, kind="stable")
                gold, seen, rank = set(q["gold_obs"]), [], None
                for i in order:
                    o = owners[i]
                    if o in seen:
                        continue
                    seen.append(o)
                    if o in gold:
                        rank = len(seen)
                        break
                    if len(seen) >= max(KS):
                        break
                ranks.append(rank)
            para = [r for r, q in zip(ranks, self.qs) if q.get("paraphrased")]
            row = {"n": len(ranks), "para_n": len(para)}
            for k in KS:
                row[f"hit{k}"] = sum(1 for r in ranks if r and r <= k)
                row[f"para_hit{k}"] = sum(1 for r in para if r and r <= k)
            res[name] = row
        res["documents"] = len(texts)
        res["mean_chars"] = int(sum(map(len, texts)) / max(1, len(texts)))
        return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", default="discovery")
    ap.add_argument("--questions")
    ap.add_argument("--observations")
    ap.add_argument("--nl-data", help="first-study natural-language encoding of the same observations (surface b)")
    ap.add_argument("--data-dir", default=str(EXP / "models"), help="<dir>/<model>/data/<set>.jsonl built by build.py")
    ap.add_argument("--out")
    a = ap.parse_args()
    disc = a.set == "discovery"
    questions = Path(a.questions or ROOT / "evaluations" / ("fixtures" if disc else "fixtures_heldout") / "questions.jsonl")
    observations = Path(a.observations or ROOT / "observations" / ("_combined/discovery.jsonl" if disc else "_heldout/sample.jsonl"))
    nl_default = ("models/natural-language/data/discovery.jsonl" if disc else
                  "evaluations/encoded/natural-language/heldout/part_A.jsonl,evaluations/encoded/natural-language/heldout/part_B.jsonl")
    nl_data = a.nl_data or ",".join(str(ROOT / f) for f in nl_default.split(","))
    out_path = Path(a.out or EXP / "evaluations" / "retrieval" / f"control_{a.set}.json")

    obs = jl(observations)
    qs = [q for q in jl(questions) if q["answerable"] and q.get("gold_obs")]
    ctl = Control(qs)
    out = {"_meta": dict(set=a.set, questions=str(questions), observations=str(observations), n_observations=len(obs),
                         n_questions=len(qs), n_paraphrased=sum(1 for q in qs if q.get("paraphrased")),
                         hit="first gold observation within the top-k DISTINCT observations",
                         retriever="BM25Okapi([a-z0-9]+ tokens) | bge-small-en-v1.5 cosine | RRF(k=60) of the two",
                         skipped={})}
    out["a.raw-claim"] = ctl.evaluate([(o["id"], o["claim"]) for o in obs])
    if all(Path(f).exists() for f in nl_data.split(",")):
        m, _ = load_model(ROOT / "models" / "natural-language", nl_data)
        docs = [(o["id"], m.render(m.units_for_observation(o["id"]), "spec")) for o in obs if m.units_for_observation(o["id"])]
        out["b.natural-language.render-spec"] = ctl.evaluate(docs)
    else:
        out["_meta"]["skipped"]["b.natural-language"] = f"no natural-language encoding given/found ({nl_data})"
    letters = {"B": "c", "C": "d", "D": "f"}
    for var, name in VARIANTS:
        data = Path(a.data_dir) / name / "data" / f"{a.set}.jsonl"
        if not data.exists():
            out["_meta"]["skipped"][f"{letters[var]}.{var}"] = f"not built: {data}"
            continue
        units = jl(data)
        m, mod = load_model(EXP / "models" / name, data)
        engine = sys.modules["cl_common_engine"]
        by_obs = {}
        for u in sorted(units, key=lambda u: engine.sid_key(u["id"])):
            by_obs.setdefault(u["obs"][0], []).append(u)

        def surfaces(textfn, key):
            out[f"{key}.statements"] = ctl.evaluate([(u["obs"][0], textfn(u)) for u in units])
            out[f"{key}.concat"] = ctl.evaluate([(o, "\n".join(textfn(u) for u in us)) for o, us in by_obs.items()])

        if var == "D":
            surfaces(lambda u: u["text"] + "".join("\n" + engine.typed_line(t) for t in u.get("typed") or []), "f.D")
            surfaces(lambda u: u["text"], "f.D-text-only")
        else:
            surfaces(lambda u: u["text"], f"{letters[var]}.{var}")
        if var == "C":
            surfaces(lambda u: u["text"] + (" (" + "; ".join(u["search_expansion"]) + ")" if u.get("search_expansion") else ""),
                     "e.C+alias-expansion")
        out[f"{letters[var]}.{var}.render-spec"] = ctl.evaluate(
            [(o, m.render([u["id"] for u in us], "spec")) for o, us in by_obs.items()])
    out_path.write_text(json.dumps(out, indent=1))
    cols = [f"{r}:{k}" for r in ("bm25", "embed", "rrf") for k in ("1", "3", "5")]
    print(f"{'surface':34s} docs  " + "  ".join(f"{c:>8s}" for c in cols) + "   | paraphrased rrf 1/3/5")
    for k, v in out.items():
        if k.startswith("_"):
            continue
        cells = [f"{v[r]['hit' + n]:>5d}/{v[r]['n']}" for r in ("bm25", "embed", "rrf") for n in ("1", "3", "5")]
        p = v["rrf"]
        print(f"{k:34s} {v['documents']:4d}  " + "  ".join(cells) + f"   | {p['para_hit1']}/{p['para_hit3']}/{p['para_hit5']} of {p['para_n']}")
    for k, v in out["_meta"]["skipped"].items():
        print("skipped", k, "-", v)


if __name__ == "__main__":
    main()
