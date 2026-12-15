#!/usr/bin/env python3
"""Shared helpers for the versioning / identity experiments (researcher: versioning and identity).

Units
  variant A  one unit per observation: the natural-language `claim`
  variant B  one unit per normalized statement (statements.jsonl): controlled text, pattern, modality, own concept ids
  variant C  one unit per normalized statement (statements_C.jsonl): text with glossary names, glossary term ids + mapping

Blinding: a matcher only ever sees `uid` (a per-run opaque token), `text`, `pattern`, `modality`, `terms`, `trigger`.
The real `obs` / `sid` are carried for SCORING only. Cross references to other observations inside texts
("ACT-E13", "PB-E04") are masked, because in the D1 files those ids are shared between before and after.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import threading
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
CL = HERE.parents[1]                      # experiments/controlled-language
ROOT = CL.parents[1]                      # semantic-modeling-research
VERS = CL.parent / "versioning"
EXTR = HERE / "extractions"
NORM = CL / "normalized" / "evolution"
PARTS = HERE / "results_parts"
PARTS.mkdir(exist_ok=True)
LLM_CACHE = HERE / "llm_cache"
LLM_CACHE.mkdir(exist_ok=True)
EMB_CACHE = HERE / "emb_cache.json"

REPOS = ("actual", "pocketbase")
FILES = {
    "actual": {"D1b": "D1_actual_before", "D1a": "D1_actual_after", "Xb": "X1_actual_before", "Xa": "X2_actual_after"},
    "pocketbase": {"D1b": "D1_pocketbase_before", "D1a": "D1_pocketbase_after", "Xb": "X2_pocketbase_before",
                   "Xa": "X1_pocketbase_after"},
}
FIRM = ("exact", "alias", "subtype")       # mappings that license "same concept" (terminology.md section 7)

jl = lambda p: [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]


def wjl(path, rows):
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def wjson(path, obj):
    Path(path).write_text(json.dumps(obj, indent=1, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


ID_RE = re.compile(r"\b(?:X\d-)?(?:ACT|PB)-E?\d+(?:\.n\d+)?\b")


def mask(text: str) -> str:
    return ID_RE.sub("REF", text)


TRIG_RE = re.compile(r"\b(WHEN|IF|WHILE|IN|UNLESS|ONLY IF|EVEN IF|AFTER|BEFORE)\b")
MODAL_RE = re.compile(r"\b(IS OBSERVED NOT TO|ARE OBSERVED NOT TO|IS OBSERVED TO|ARE OBSERVED TO|MUST NOT|MUST NEVER|MUST|MAY|CAN|"
                      r"it is NOT GUARANTEED THAT|MEANS|UNKNOWN:)")


def trigger_of(text: str) -> str:
    """Crude, deterministic 'trigger': the leading clauses (IN/WHILE/WHEN/IF ...) before the main clause's modal keyword,
    provided the statement starts with a clause keyword; plus trailing ONLY IF / UNLESS / EVEN IF clauses."""
    lead = ""
    m = MODAL_RE.search(text)
    head = text[: m.start()] if m else text
    if re.match(r"\s*(WHEN|IF|WHILE|IN)\b", head):
        # keep everything up to the last comma of the head (the subject follows the last comma)
        lead = head.rsplit(",", 1)[0] if "," in head else head
    tail = " ".join(x.group(0) for x in re.finditer(r"\b(ONLY IF|UNLESS|EVEN IF)\b[^.;]*", text[m.end():] if m else ""))
    return (lead + " " + tail).strip()


def load_obs(fname):
    return jl(EXTR / f"{fname}.jsonl")


def load_units(fname: str, variant: str, side: str):
    """Return blinded units of one extraction file for a variant. Order is shuffled deterministically so that
    position carries no identity either."""
    units = []
    if variant == "A":
        for o in load_obs(fname):
            units.append({"obs": o["id"], "sid": o["id"], "text": mask(o["claim"]), "pattern": None, "modality": None,
                          "terms": [], "trigger": ""})
    else:
        f = NORM / fname / ("statements.jsonl" if variant == "B" else "statements_C.jsonl")
        for s in jl(f):
            terms = [(t["concept"], t.get("mapping", "own")) for t in s.get("terms", [])]
            text = mask(s["text"])
            units.append({"obs": s["obs_id"], "sid": s["sid"], "text": text, "pattern": s["pattern"],
                          "modality": s["modality"], "terms": terms, "trigger": trigger_of(text)})
    units.sort(key=lambda u: hashlib.sha256((side + fname + variant + u["sid"]).encode()).hexdigest())
    for i, u in enumerate(units):
        u["uid"] = f"{side}{i:03d}"
    return units


# ---------------------------------------------------------------------------------------------- similarity
STOP = set("the a an of to in is are be for and or that it its as by on with this at from".split())
tok = lambda s: [t for t in re.findall(r"[a-z0-9]+", s.lower()) if t not in STOP]


def jaccard(a, b):
    a, b = set(a), set(b)
    return len(a & b) / len(a | b) if (a or b) else 1.0


_enc = None
_emb = None
_emb_lock = threading.Lock()


def embed(texts):
    """bge-small-en-v1.5, normalized; cached on disk by text hash so reruns are deterministic and fast."""
    global _enc, _emb
    with _emb_lock:
        if _emb is None:
            _emb = json.loads(EMB_CACHE.read_text()) if EMB_CACHE.exists() else {}
        keys = [hashlib.sha256(t.encode()).hexdigest()[:24] for t in texts]
        miss = sorted({(k, t) for k, t in zip(keys, texts) if k not in _emb})
        if miss:
            if _enc is None:
                from sentence_transformers import SentenceTransformer
                _enc = SentenceTransformer("BAAI/bge-small-en-v1.5")
            vecs = _enc.encode([t for _, t in miss], normalize_embeddings=True, batch_size=32, show_progress_bar=False)
            for (k, _), v in zip(miss, vecs):
                _emb[k] = [round(float(x), 5) for x in v]
            EMB_CACHE.write_text(json.dumps(_emb))
        return np.array([_emb[k] for k in keys])


def text_sim_matrix(L, R):
    """0.5 * token Jaccard + 0.5 * embedding cosine."""
    el, er = embed([u["text"] for u in L]), embed([u["text"] for u in R])
    cos = el @ er.T
    tl, tr = [tok(u["text"]) for u in L], [tok(u["text"]) for u in R]
    jac = np.array([[jaccard(a, b) for b in tr] for a in tl])
    return 0.5 * jac + 0.5 * cos


def concept_set(u, firm_only=False):
    if firm_only:
        return frozenset(c for c, m in u["terms"] if m in FIRM)
    return frozenset(c for c, m in u["terms"])


def sig_sim_matrix(L, R, variant):
    """B: (pattern equal + Jaccard(trigger tokens) + Jaccard(own concept ids)) / 3
       C: Jaccard(firm glossary term ids)  (pattern and trigger deliberately not used: 'term-id signature')"""
    M = np.zeros((len(L), len(R)))
    for i, a in enumerate(L):
        for j, b in enumerate(R):
            if variant == "B":
                M[i, j] = ((a["pattern"] == b["pattern"]) + jaccard(tok(a["trigger"]), tok(b["trigger"]))
                           + jaccard(concept_set(a), concept_set(b))) / 3
            else:
                ca, cb = concept_set(a, True), concept_set(b, True)
                M[i, j] = jaccard(ca, cb) if (ca and cb) else 0.0
    return M


def strict_sig(u, variant):
    if variant == "B":
        return (u["pattern"], " ".join(tok(u["trigger"])), concept_set(u))
    return concept_set(u, True)


def assign(M, thr):
    """One-to-one assignment maximising total similarity; pairs below `thr` are dropped. Returns [(i, j, sim)]."""
    from scipy.optimize import linear_sum_assignment
    if M.size == 0:
        return []
    r, c = linear_sum_assignment(-M)
    return [(int(i), int(j), float(M[i, j])) for i, j in zip(r, c) if M[i, j] >= thr]


# ---------------------------------------------------------------------------------------------- LLM
_llm_lock = threading.Lock()
LLM_LOG = HERE / "llm_calls.log"


def llm(task: str, prompt: str, model: str = "sonnet"):
    """One `claude -p` call, no tools, prompt on stdin, cached by (task, model, prompt)."""
    h = hashlib.sha256(json.dumps([task, model, prompt]).encode()).hexdigest()[:32]
    f = LLM_CACHE / f"{task}_{h}.json"
    if f.exists():
        return json.loads(f.read_text())["result"]
    last = ""
    for _ in range(3):
        r = subprocess.run(["claude", "-p", "--model", model, "--output-format", "json", "--tools", ""],
                           input=prompt, capture_output=True, text=True, timeout=900, cwd="/tmp")
        last = r.stdout[:300] + r.stderr[:300]
        with _llm_lock:
            with open(LLM_LOG, "a") as lg:
                lg.write(f"{task} {h}\n")
        try:
            d = json.loads(r.stdout)
            if d.get("result"):
                f.write_text(json.dumps({"task": task, "result": d["result"], "usage": d.get("usage"),
                                         "model": list(d.get("modelUsage", {}))}))
                return d["result"]
        except Exception:
            pass
    raise RuntimeError("llm failed: " + last)


def parse_json(s: str):
    s = re.sub(r"^```(?:json)?|```$", "", s.strip(), flags=re.M)
    m = re.search(r"[\[{].*[\]}]", s, re.S)
    return json.loads(m.group(0))


def pmap(fn, items, workers=5):
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(workers) as ex:
        return list(ex.map(fn, items))
