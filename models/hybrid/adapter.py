"""Hybrid semantic-graph model (candidate B3).

Authoritative content: statement / entity / observation records (JSON, content-addressed in SQLite).
Derived, rebuildable indexes: BM25 index, embedding matrix (cached per text hash), graph adjacency.
No graph database, no vector database: SQLite + numpy.

Unit = statement (id "<OBS-ID>.<n>").  Entities ("entity:<id>") and observation records
("obs:<id>") are versioned alongside and show up in diff/fingerprint, but are not units.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import sqlite3
from collections import defaultdict

import numpy as np

KINDS = ["rule", "formula", "invariant", "transition", "limit", "permission", "nonguarantee",
         "sideeffect", "definition", "absence", "obligation", "open", "conflict"]
MODALITIES = ["is", "must", "must-not", "may", "only-if", "at-most", "at-least", "eventually", "unknown"]
ROLES = ["defines", "limits", "governed-by", "writes", "triggers", "reads", "actor", "mentions"]
LINK_TYPES = ["depends-on", "exception-of", "refines", "contradicts", "same-term", "jointly-imply", "contrasts"]
INVERSE = {"depends-on": "depended-on-by", "exception-of": "has-exception", "refines": "refined-by",
           "contradicts": "contradicts", "same-term": "same-term", "jointly-imply": "premise-of",
           "contrasts": "contrasts"}
STRONG_ROLES = {"defines", "limits", "writes", "governed-by"}
ROLE_W = {"defines": 1.0, "limits": 1.0, "governed-by": 0.8, "writes": 0.7, "triggers": 0.6,
          "reads": 0.5, "actor": 0.4, "mentions": 0.3}
CONTENT_FIELDS = ("text", "kind", "modality", "trigger", "conditions", "facts")
GRAPH_FIELDS = ("about", "links")
STATUS_FIELDS = ("epistemic", "intent", "uncertainty")
STMT_DEFAULTS = {"kind": "rule", "modality": "is", "epistemic": "explicit", "intent": "intended",
                 "trigger": "", "conditions": [], "facts": [], "about": [], "links": [], "uncertainty": ""}
OBS_DEFAULTS = {"repo": "", "sha": "", "researcher": "", "epistemic": "explicit", "intent": "intended",
                "uncertainty": "", "conflicts": "", "hard_to_model": "", "detail": {}, "evidence": []}
EMB_MODEL = "BAAI/bge-small-en-v1.5"
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
# Kinds of merge finding that block a merge (see DESIGN.md, experiment c for why the others only warn).
BLOCKING = {"same-unit", "add-add", "modify-remove", "fact-mismatch", "dangling-link", "unknown-entity",
            "missing-observation", "linked-statements"}
DEFAULT_SEARCH_MODE = "bm25_ent+emb"      # chosen by experiments/ablation_retrieval.py
NEAR_DUP_COS = 0.93                       # chosen by experiments/conflict_detection.py

_STOP = set("a an the of to in on for and or is are was be by with as at it its this that from not no if "
            "then than when what which who how does do can will would should there their they them i my "
            "we you your s t has have had been being into out up so such only also any all each every".split())
_TOK = re.compile(r"[a-z0-9]+")
_CAMEL = re.compile(r"(?<=[a-z0-9])(?=[A-Z])")
_NUM = re.compile(r"(?<![A-Za-z_])-?\d+(?:\.\d+)?")


def _stem(t: str) -> str:
    for suf in ("ing", "ed", "es", "s"):
        if len(t) > len(suf) + 3 and t.endswith(suf):
            return t[: -len(suf)]
    return t


def tokenize(text: str) -> list[str]:
    text = _CAMEL.sub(" ", text).lower()
    return [_stem(t) for t in _TOK.findall(text) if t not in _STOP]


def canon(obj) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def sha(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def numbers_in(text: str) -> list[str]:
    return sorted(_NUM.findall(text))


_NEG = re.compile(r"\b(not|no|never|cannot|without|neither|nor|none)\b|n't", re.I)


def negations_in(text: str) -> int:
    return len(_NEG.findall(text))


class _BM25:
    """Minimal Okapi BM25 (k1=1.5, b=0.75); kept local so index build/query cost is measurable."""

    def __init__(self, docs: list[list[str]]):
        self.n = len(docs)
        self.dl = np.array([len(d) for d in docs], dtype=np.float32) if docs else np.zeros(0, np.float32)
        self.avg = float(self.dl.mean()) if self.n else 0.0
        self.post: dict[str, list[tuple[int, int]]] = defaultdict(list)
        for i, d in enumerate(docs):
            tf: dict[str, int] = defaultdict(int)
            for t in d:
                tf[t] += 1
            for t, c in tf.items():
                self.post[t].append((i, c))
        self.idf = {t: math.log(1 + (self.n - len(p) + 0.5) / (len(p) + 0.5)) for t, p in self.post.items()}

    def scores(self, q: list[str]) -> np.ndarray:
        s = np.zeros(self.n, dtype=np.float32)
        for t in set(q):
            for i, c in self.post.get(t, ()):
                s[i] += self.idf[t] * c * 2.5 / (c + 1.5 * (0.25 + 0.75 * self.dl[i] / (self.avg or 1.0)))
        return s


_EMBEDDER = None


def _embedder():
    global _EMBEDDER
    if _EMBEDDER is None:
        try:
            os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
            import torch
            from sentence_transformers import SentenceTransformer
            dev = "cuda" if torch.cuda.is_available() else "cpu"
            _EMBEDDER = SentenceTransformer(EMB_MODEL, device=dev)
        except Exception as ex:  # embeddings are a derived index: degrade, never fail exact access
            _EMBEDDER = ex
    return None if isinstance(_EMBEDDER, Exception) else _EMBEDDER


class _Index:
    """Derived indexes for one tree (identified by its fingerprint). Rebuildable from records alone."""

    def __init__(self, model: "Model", tree: dict):
        self.stmts = [model._obj(h) for k, h in sorted(tree.items()) if k.startswith("s/")]
        self.ids = [s["id"] for s in self.stmts]
        self.pos = {i: n for n, i in enumerate(self.ids)}
        self.ents = {k[2:]: model._obj(h) for k, h in tree.items() if k.startswith("e/")}
        self.obs = {k[2:]: model._obj(h) for k, h in tree.items() if k.startswith("o/")}
        self.by_ent: dict[str, list[tuple[int, str]]] = defaultdict(list)
        self.adj: dict[int, list[tuple[int, str, str, bool]]] = defaultdict(list)  # (other, type, note, outgoing)
        for n, s in enumerate(self.stmts):
            for a in s.get("about", []):
                self.by_ent[a["entity"]].append((n, a["role"]))
            for l in s.get("links", []):
                m = self.pos.get(l["target"])
                if m is not None:
                    self.adj[n].append((m, l["type"], l.get("note", ""), True))
                    self.adj[m].append((n, l["type"], l.get("note", ""), False))
        self._bm25 = self._bm25_ent = self._ent_bm25 = self._emb = None
        self._model = model

    def ent_text(self, s) -> str:
        out = []
        for a in s.get("about", []):
            e = self.ents.get(a["entity"])
            if e and a["role"] != "mentions":
                out.append(e["label"] + " " + " ".join(e.get("aliases", [])))
        return " ".join(out)

    def bm25(self, with_entities=False) -> _BM25:
        if with_entities:
            if self._bm25_ent is None:
                self._bm25_ent = _BM25([tokenize(s["text"] + " " + s.get("trigger", "") + " " + self.ent_text(s))
                                        for s in self.stmts])
            return self._bm25_ent
        if self._bm25 is None:
            self._bm25 = _BM25([tokenize(s["text"]) for s in self.stmts])
        return self._bm25

    def ent_index(self):
        if self._ent_bm25 is None:
            ids = sorted(self.ents)
            self._ent_bm25 = (ids, _BM25([tokenize(self.ents[i]["label"] + " " + " ".join(self.ents[i].get("aliases", [])))
                                          for i in ids]))
        return self._ent_bm25

    def emb(self):
        if self._emb is None:
            self._emb = self._model._embed([s["text"] for s in self.stmts])
        return self._emb


class Model:
    def __init__(self, workdir: str):
        os.makedirs(workdir, exist_ok=True)
        self.workdir = workdir
        self.db = sqlite3.connect(os.path.join(workdir, "store.db"))
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS objects(hash TEXT PRIMARY KEY, body TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS trees(hash TEXT PRIMARY KEY, body TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS revisions(id TEXT PRIMARY KEY, seq INTEGER, parents TEXT, tree TEXT,
                                                 message TEXT, meta TEXT);
            CREATE TABLE IF NOT EXISTS branches(name TEXT PRIMARY KEY, head TEXT, work TEXT);
            CREATE TABLE IF NOT EXISTS state(key TEXT PRIMARY KEY, value TEXT);
            CREATE TABLE IF NOT EXISTS emb(hash TEXT PRIMARY KEY, vec BLOB NOT NULL);
        """)
        if not self.db.execute("SELECT 1 FROM branches WHERE name='main'").fetchone():
            self.db.execute("INSERT INTO branches VALUES('main', NULL, NULL)")
            self.db.execute("INSERT OR REPLACE INTO state VALUES('head', 'branch:main')")
            self.db.commit()
        self._ocache: dict[str, dict] = {}
        self._icache: dict[str, _Index] = {}
        self.embeddings_available = None  # set on first use
        self.stats = {"embedded_texts": 0}

    # ------------------------------------------------------------------ storage primitives
    def _put(self, obj: dict) -> str:
        body = canon(obj)
        h = sha(body)[:24]
        self.db.execute("INSERT OR IGNORE INTO objects VALUES(?,?)", (h, body))
        self._ocache[h] = obj
        return h

    def _obj(self, h: str) -> dict:
        o = self._ocache.get(h)
        if o is None:
            o = json.loads(self.db.execute("SELECT body FROM objects WHERE hash=?", (h,)).fetchone()[0])
            self._ocache[h] = o
        return o

    @staticmethod
    def _tree_hash(tree: dict) -> str:
        return sha(canon(tree))

    def _rev(self, rid: str):
        r = self.db.execute("SELECT parents, tree, message, meta FROM revisions WHERE id=?", (rid,)).fetchone()
        if not r:
            raise KeyError(f"unknown revision {rid}")
        return {"id": rid, "parents": json.loads(r[0]), "tree": r[1], "message": r[2], "meta": json.loads(r[3])}

    def _tree_of_rev(self, rid) -> dict:
        if rid is None:
            return {}
        th = self._rev(rid)["tree"]
        return json.loads(self.db.execute("SELECT body FROM trees WHERE hash=?", (th,)).fetchone()[0])

    def _head(self):
        v = self.db.execute("SELECT value FROM state WHERE key='head'").fetchone()[0]
        kind, name = v.split(":", 1)
        return kind, name

    def _branch(self, name):
        r = self.db.execute("SELECT head, work FROM branches WHERE name=?", (name,)).fetchone()
        return None if r is None else {"head": r[0], "work": json.loads(r[1]) if r[1] else None}

    def _resolve(self, ref) -> str | None:
        """ref -> revision id (None = empty history)."""
        if ref is None:
            kind, name = self._head()
            return self._branch(name)["head"] if kind == "branch" else name
        b = self._branch(ref)
        if b is not None:
            return b["head"]
        self._rev(ref)
        return ref

    def _tree(self, ref=None) -> dict:
        """Tree at ref. ref=None -> working tree of the checked-out branch (includes uncommitted changes)."""
        if ref is None:
            kind, name = self._head()
            if kind == "branch":
                b = self._branch(name)
                return b["work"] if b["work"] is not None else self._tree_of_rev(b["head"])
            return self._tree_of_rev(name)
        return self._tree_of_rev(self._resolve(ref))

    def _set_work(self, tree: dict):
        kind, name = self._head()
        if kind != "branch":
            raise RuntimeError("detached at a revision: checkout a branch before changing anything")
        self.db.execute("UPDATE branches SET work=? WHERE name=?", (canon(tree), name))
        self.db.commit()

    def _index(self, ref=None) -> _Index:
        tree = self._tree(ref)
        th = self._tree_hash(tree)
        ix = self._icache.get(th)
        if ix is None:
            if len(self._icache) > 8:
                self._icache.pop(next(iter(self._icache)))
            ix = self._icache[th] = _Index(self, tree)
        return ix

    # ------------------------------------------------------------------ embeddings (derived, cached by text hash)
    def _embed(self, texts: list[str], query=False):
        if not texts:
            return np.zeros((0, 384), np.float32)
        keys = [sha(EMB_MODEL + ("|q|" if query else "|d|") + t)[:32] for t in texts]
        have = {}
        for i in range(0, len(keys), 500):
            chunk = keys[i:i + 500]
            for h, v in self.db.execute(f"SELECT hash, vec FROM emb WHERE hash IN ({','.join('?' * len(chunk))})", chunk):
                have[h] = np.frombuffer(v, dtype=np.float32)
        missing = [(k, t) for k, t in dict(zip(keys, texts)).items() if k not in have]
        if missing:
            m = _embedder()
            if m is None:
                self.embeddings_available = False
                return None
            vecs = m.encode([(QUERY_PREFIX + t) if query else t for _, t in missing],
                            normalize_embeddings=True, batch_size=64, show_progress_bar=False)
            vecs = np.asarray(vecs, dtype=np.float32)
            self.stats["embedded_texts"] += len(missing)
            for (k, _), v in zip(missing, vecs):
                have[k] = v
                if not query:
                    self.db.execute("INSERT OR REPLACE INTO emb VALUES(?,?)", (k, v.tobytes()))
            self.db.commit()
        self.embeddings_available = True
        return np.stack([have[k] for k in keys])

    # ------------------------------------------------------------------ load
    def load(self, encoded_path: str) -> str:
        data = json.load(open(encoded_path))
        tree = dict(self._tree())
        for e in data.get("entities", []):
            tree["e/" + e["id"]] = self._put(e)
        for o in data.get("observations", []):
            tree["o/" + o["id"]] = self._put({**OBS_DEFAULTS, **o})
        for s in data.get("statements", []):
            tree["s/" + s["id"]] = self._put(self._normalize_stmt(s))
        self._set_work(tree)
        return self.commit(f"load {os.path.basename(encoded_path)}")

    @staticmethod
    def _normalize_stmt(s: dict) -> dict:
        out = {**json.loads(json.dumps(STMT_DEFAULTS)), **s}
        if out["kind"] not in KINDS:
            raise ValueError(f"{out.get('id')}: unknown kind {out['kind']!r}")
        if out["modality"] not in MODALITIES:
            raise ValueError(f"{out.get('id')}: unknown modality {out['modality']!r}")
        for a in out["about"]:
            if a.get("role") not in ROLES:
                raise ValueError(f"{out.get('id')}: unknown role {a.get('role')!r}")
        for l in out["links"]:
            if l.get("type") not in LINK_TYPES:
                raise ValueError(f"{out.get('id')}: unknown link type {l.get('type')!r}")
            l.setdefault("note", "")
        for f in out["facts"]:
            for key in ("subject", "attr", "op", "value"):
                if key not in f:
                    raise ValueError(f"{out.get('id')}: fact needs {key}")
            f.setdefault("qualifier", ""); f.setdefault("unit", "")
            f["value"] = str(f["value"])
        if "obs" not in out or "id" not in out or not out.get("text"):
            raise ValueError("statement needs id, obs and text")
        return out

    # ------------------------------------------------------------------ exact access
    def unit_ids(self, ref=None) -> list[str]:
        return sorted((k[2:] for k in self._tree(ref) if k.startswith("s/")), key=_unit_sort)

    def _stmt(self, unit_id, ref=None) -> dict:
        tree = self._tree(ref)
        h = tree.get("s/" + unit_id)
        if h is None:
            raise KeyError(f"no unit {unit_id} at {ref or 'working tree'}")
        return self._obj(h)

    def get(self, unit_id: str, ref=None) -> dict:
        tree = self._tree(ref)
        if unit_id.startswith("entity:"):
            return json.loads(canon(self._obj(tree["e/" + unit_id[7:]])))
        if unit_id.startswith("obs:"):
            return json.loads(canon(self._obj(tree["o/" + unit_id[4:]])))
        s = json.loads(canon(self._stmt(unit_id, ref)))
        oh = tree.get("o/" + s["obs"])
        if oh:
            o = self._obj(oh)
            s["source"] = {k: o.get(k) for k in ("id", "repo", "sha", "researcher", "epistemic", "intent",
                                                 "uncertainty", "conflicts", "hard_to_model", "detail")}
        return s

    def units_for_observation(self, obs_id: str, ref=None) -> list[str]:
        tree = self._tree(ref)
        return sorted((k[2:] for k, h in tree.items() if k.startswith("s/") and self._obj(h)["obs"] == obs_id),
                      key=_unit_sort)

    def observations_for_unit(self, unit_id: str, ref=None) -> list[str]:
        return [self._stmt(unit_id, ref)["obs"]]

    def provenance(self, unit_id: str, ref=None) -> list[dict]:
        """Evidence is recorded per observation; every statement cut from it shares the full list."""
        s = self._stmt(unit_id, ref)
        oh = self._tree(ref).get("o/" + s["obs"])
        if not oh:
            return []
        o = self._obj(oh)
        return [{"observation": o["id"], "repo": o.get("repo", ""), "sha": o.get("sha", ""), **e}
                for e in o.get("evidence", [])]

    # ------------------------------------------------------------------ retrieval
    def search_scored(self, query: str, k: int = 10, ref=None, mode: str | None = None, expand: float = 0.0,
                      expand_seeds: int = 5):
        """Ranked [(unit_id, fused_score)] plus per-arm top scores. mode: '+'-joined arms out of
        bm25 | bm25_ent | emb | graph."""
        ix = self._index(ref)
        if not ix.ids:
            return [], {}
        arms = (mode or DEFAULT_SEARCH_MODE).split("+")
        qtok = tokenize(query)
        ranked, tops = [], {}
        for arm in arms:
            if arm in ("bm25", "bm25_ent"):
                sc = ix.bm25(arm == "bm25_ent").scores(qtok)
            elif arm == "emb":
                dm = ix.emb()
                qv = self._embed([query], query=True) if dm is not None else None
                if qv is None:
                    continue
                sc = dm @ qv[0]
            elif arm == "graph":
                sc = self._graph_scores(ix, qtok)
            else:
                raise ValueError(f"unknown search arm {arm}")
            order = np.argsort(-sc, kind="stable")
            order = [int(i) for i in order if sc[i] > (-1.0 if arm == "emb" else 0.0)]
            ranked.append(order)
            tops[arm] = float(sc[order[0]]) if order else 0.0
        fused: dict[int, float] = defaultdict(float)
        if len(ranked) == 1:
            for r, i in enumerate(ranked[0]):
                fused[i] = 1.0 / (1 + r)
        else:
            for order in ranked:
                for r, i in enumerate(order[:100]):
                    fused[i] += 1.0 / (60 + r)
        if expand and fused:  # graph expansion: neighbours of the top seeds get a share of the seed score
            seeds = sorted(fused, key=lambda i: -fused[i])[:expand_seeds]
            bonus: dict[int, float] = defaultdict(float)
            for i in seeds:
                for j, _, _, _ in ix.adj.get(i, ()):
                    bonus[j] += float(expand) * fused[i]
            for j, v in bonus.items():
                fused[j] += v
        out = sorted(fused.items(), key=lambda kv: (-kv[1], kv[0]))[:k]
        return [(ix.ids[i], sc) for i, sc in out], tops

    @staticmethod
    def _graph_scores(ix: _Index, qtok: list[str]) -> np.ndarray:
        """Graph-only arm: link the query to entities by their label/aliases, score statements by
        entity role, then spread half of the score over one hop of typed statement links."""
        ids, ebm = ix.ent_index()
        es = ebm.scores(qtok)
        sc = np.zeros(len(ix.ids), dtype=np.float32)
        if es.size == 0 or es.max() <= 0:
            return sc
        for ei in np.argsort(-es)[:6]:
            if es[ei] <= 0:
                break
            members = ix.by_ent.get(ids[ei], ())
            w = float(es[ei] / es.max()) / math.log(2 + len(members))
            for n, role in members:
                sc[n] += w * ROLE_W[role]
        base = sc.copy()
        for n in np.nonzero(base)[0]:
            for m, _, _, _ in ix.adj.get(int(n), ()):
                sc[m] += 0.5 * base[n] / max(1, len(ix.adj[int(n)]))
        return sc

    def search(self, query: str, k: int = 10, ref=None) -> list[str]:
        res, _ = self.search_scored(query, k, ref)
        return [u for u, _ in res]

    def related(self, unit_id: str, k: int = 10, ref=None) -> list[dict]:
        """Typed links first (asserted), then shared entities in a strong role, then nearest text
        neighbours by embedding (labelled as such: similarity is not a statement about behavior)."""
        ix = self._index(ref)
        n = ix.pos[unit_id]
        out, seen = [], {n}
        for m, typ, note, outgoing in ix.adj.get(n, ()):
            if m in seen:
                continue
            seen.add(m)
            out.append({"unit_id": ix.ids[m], "relation": typ if outgoing else INVERSE[typ],
                        "why": note or f"asserted link {typ}", "source": "typed-link"})
        mine = {a["entity"]: a["role"] for a in ix.stmts[n].get("about", [])}
        cand: dict[int, list] = defaultdict(lambda: [0.0, []])
        for e, role in mine.items():
            if role not in STRONG_ROLES:
                continue
            members = ix.by_ent[e]
            for m, r2 in members:
                if m in seen or r2 not in STRONG_ROLES:
                    continue
                cand[m][0] += ROLE_W[role] * ROLE_W[r2] / math.log(2 + len(members))
                cand[m][1].append(f"{e} ({role}/{r2})")
        for m, (score, why) in sorted(cand.items(), key=lambda kv: (-kv[1][0], kv[0])):
            if len(out) >= k:
                break
            seen.add(m)
            out.append({"unit_id": ix.ids[m], "relation": "shared-entity", "why": "; ".join(why), "source": "entity"})
        if len(out) < k:
            dm = ix.emb()
            if dm is not None:
                sims = dm @ dm[n]
                for m in np.argsort(-sims):
                    m = int(m)
                    if len(out) >= k:
                        break
                    if m in seen or sims[m] < 0.6:
                        continue
                    seen.add(m)
                    out.append({"unit_id": ix.ids[m], "relation": "similar-text",
                                "why": f"embedding cosine {sims[m]:.2f}", "source": "embedding"})
        return out[:k]

    # ------------------------------------------------------------------ projection
    def render(self, unit_ids: list[str], view: str, ref=None) -> str:
        ix = self._index(ref)
        stmts = [ix.stmts[ix.pos[u]] for u in sorted(set(unit_ids), key=_unit_sort) if u in ix.pos]
        if view == "spec":
            return _render_spec(ix, stmts)
        if view == "scenarios":
            return _render_scenarios(ix, stmts)
        if view == "agent_context":
            return _render_agent(ix, stmts)
        raise ValueError("view must be spec, scenarios or agent_context")

    # ------------------------------------------------------------------ versioning
    def current(self) -> str:
        return self._resolve(None)

    def branch(self, name: str, from_ref: str = "main") -> None:
        if self._branch(name) is not None:
            raise ValueError(f"branch {name} exists")
        self.db.execute("INSERT INTO branches VALUES(?,?,NULL)", (name, self._resolve(from_ref)))
        self.db.commit()

    def checkout(self, ref: str) -> None:
        if self._branch(ref) is not None:
            v = "branch:" + ref
        else:
            self._rev(ref)
            v = "rev:" + ref
        self.db.execute("INSERT OR REPLACE INTO state VALUES('head', ?)", (v,))
        self.db.commit()

    def apply(self, change: dict) -> list[str]:
        tree = dict(self._tree())
        affected: list[str] = []
        for ch in change.get("changes", [change]):
            affected += self._apply_one(tree, ch)
        self._set_work(tree)
        return sorted(set(affected), key=_unit_sort)

    def _apply_one(self, tree: dict, ch: dict) -> list[str]:
        op, kind, data = ch["op"], ch.get("kind", "statement"), dict(ch.get("data") or {})
        uid = ch.get("id") or data.get("id")
        if op not in ("add", "modify", "remove"):
            raise ValueError(f"unknown op {op}")
        if kind == "statement":
            if op == "add":
                obs = data.get("obs")
                if not obs:
                    raise ValueError("add statement needs data.obs")
                if not uid:
                    seqs = [self._obj(h)["seq"] for k, h in tree.items() if k.startswith("s/") and self._obj(h)["obs"] == obs]
                    data["seq"] = max(seqs, default=0) + 1
                    uid = f"{obs}.{data['seq']}"
                if "s/" + uid in tree:
                    raise ValueError(f"unit {uid} exists")
                data.setdefault("seq", int(uid.rsplit(".", 1)[1]) if uid.rsplit(".", 1)[-1].isdigit() else 1)
                if "o/" + obs not in tree:
                    o = {**OBS_DEFAULTS, **(ch.get("observation") or {}), "id": obs}
                    o["repo"] = o["repo"] or data.get("repo", "")
                    tree["o/" + obs] = self._put(o)
                o = self._obj(tree["o/" + obs])
                data.setdefault("repo", o.get("repo", ""))
                data.setdefault("epistemic", o.get("epistemic", "explicit"))
                data.setdefault("intent", o.get("intent", "intended"))
                data["id"] = uid
                tree["s/" + uid] = self._put(self._normalize_stmt(data))
            elif op == "modify":
                old = self._obj(tree["s/" + uid])
                data.pop("id", None)
                tree["s/" + uid] = self._put(self._normalize_stmt({**old, **data}))
            else:
                del tree["s/" + uid]
            return [uid]
        prefix = {"entity": "e/", "observation": "o/"}[kind]
        key = prefix + uid
        if op == "add":
            if key in tree:
                raise ValueError(f"{kind} {uid} exists")
            tree[key] = self._put({**(OBS_DEFAULTS if kind == "observation" else {"kind": "concept", "label": uid, "aliases": [], "repo": ""}), **data, "id": uid})
        elif op == "modify":
            tree[key] = self._put({**self._obj(tree[key]), **data, "id": uid})
        else:
            del tree[key]
        users = []
        for k, h in list(tree.items()):
            if not k.startswith("s/"):
                continue
            s = self._obj(h)
            if (kind == "observation" and s["obs"] == uid) or \
               (kind == "entity" and any(a["entity"] == uid for a in s["about"])):
                users.append(s["id"])
                if kind == "observation" and op == "remove":
                    del tree[k]
        return users

    def _commit_tree(self, tree: dict, parents: list, message: str, meta: dict | None) -> str:
        th = self._tree_hash(tree)
        self.db.execute("INSERT OR IGNORE INTO trees VALUES(?,?)", (th, canon(tree)))
        meta = meta or {}
        rid = sha(canon({"tree": th, "parents": parents, "message": message, "meta": meta}))[:16]
        seq = self.db.execute("SELECT COALESCE(MAX(seq),0)+1 FROM revisions").fetchone()[0]
        self.db.execute("INSERT OR IGNORE INTO revisions VALUES(?,?,?,?,?,?)",
                        (rid, seq, canon(parents), th, message, canon(meta)))
        return rid

    def commit(self, message: str, meta: dict | None = None) -> str:
        kind, name = self._head()
        if kind != "branch":
            raise RuntimeError("detached at a revision: checkout a branch before committing")
        b = self._branch(name)
        tree = b["work"] if b["work"] is not None else self._tree_of_rev(b["head"])
        rid = self._commit_tree(tree, [b["head"]] if b["head"] else [], message, meta)
        self.db.execute("UPDATE branches SET head=?, work=NULL WHERE name=?", (rid, name))
        self.db.commit()
        return rid

    def log(self, ref=None) -> list[dict]:
        out, rid = [], self._resolve(ref)
        while rid:
            r = self._rev(rid)
            out.append(r)
            rid = r["parents"][0] if r["parents"] else None
        return out

    def fingerprint(self, ref=None) -> str:
        return self._tree_hash(self._tree(ref))

    # ------------------------------------------------------------------ diff
    def diff(self, ref_a: str, ref_b: str) -> list[dict]:
        return self._diff_trees(self._tree(ref_a), self._tree(ref_b))

    def _diff_trees(self, a: dict, b: dict) -> list[dict]:
        out = []
        for key in sorted(set(a) | set(b), key=lambda k: (k[:2] != "s/", _unit_sort(k[2:]))):
            if a.get(key) == b.get(key):
                continue
            uid = {"s/": "", "e/": "entity:", "o/": "obs:"}[key[:2]] + key[2:]
            if key not in a:
                o = self._obj(b[key])
                out.append({"unit_id": uid, "kind": "added", "summary": _short(o)})
            elif key not in b:
                o = self._obj(a[key])
                out.append({"unit_id": uid, "kind": "removed", "summary": _short(o)})
            else:
                oa, ob = self._obj(a[key]), self._obj(b[key])
                parts = []
                for f in sorted(set(oa) | set(ob)):
                    if oa.get(f) != ob.get(f):
                        parts.append(f"{f}: {_val(oa.get(f))} -> {_val(ob.get(f))}")
                out.append({"unit_id": uid, "kind": "modified", "summary": "; ".join(parts),
                            "fields": [p.split(":", 1)[0] for p in parts]})
        return out

    # ------------------------------------------------------------------ merge
    def _ancestors(self, rid) -> list[str]:
        seen, order, todo = set(), [], [rid] if rid else []
        while todo:
            r = todo.pop(0)
            if r in seen:
                continue
            seen.add(r); order.append(r)
            todo += self._rev(r)["parents"]
        return order

    def _merge_base(self, a, b):
        anc = set(self._ancestors(a))
        for r in self._ancestors(b):
            if r in anc:
                return r
        return None

    def merge_preview(self, source: str, target: str = "main") -> dict:
        """Three-way merge without committing: {'tree', 'conflicts', 'warnings'}."""
        rs, rt = self._resolve(source), self._resolve(target)
        base = self._tree_of_rev(self._merge_base(rs, rt))
        ts, tt = self._tree_of_rev(rs), self._tree_of_rev(rt)
        merged, conflicts = {}, []
        for key in set(base) | set(ts) | set(tt):
            b, s, t = base.get(key), ts.get(key), tt.get(key)
            uid = key[2:] if key.startswith("s/") else {"e/": "entity:", "o/": "obs:"}[key[:2]] + key[2:]
            if s == t or t == b:
                pick = s
            elif s == b:
                pick = t
            elif s is None or t is None:
                conflicts.append({"units": [uid], "kind": "modify-remove",
                                  "reason": f"{uid} removed on one side and modified on the other"})
                pick = s if s is not None else t
            else:
                os_, ot = self._obj(s), self._obj(t)
                ob = self._obj(b) if b else None
                groups = (CONTENT_FIELDS, GRAPH_FIELDS, STATUS_FIELDS) if key.startswith("s/") else \
                    tuple((f,) for f in sorted(set(os_) | set(ot)))
                res, bad = dict(os_), []
                for g in groups:
                    gs, gt = [os_.get(f) for f in g], [ot.get(f) for f in g]
                    gb = [ob.get(f) for f in g] if ob else None
                    if gs == gt or gt == gb:
                        continue
                    if gs == gb:
                        for f in g:
                            if f in ot: res[f] = ot[f]
                            else: res.pop(f, None)
                    else:
                        bad.append("/".join(g))
                if bad:
                    conflicts.append({"units": [uid], "kind": "add-add" if ob is None else "same-unit",
                                      "reason": f"both sides changed {uid} differently in: {', '.join(bad)}"})
                pick = self._put(res)
            if pick is not None:
                merged[key] = pick
        self.db.commit()
        warnings = []
        if not conflicts:
            sem = self._semantic_conflicts(base, ts, tt, merged)
            conflicts += [c for c in sem if c["kind"] in BLOCKING]
            warnings += [c for c in sem if c["kind"] not in BLOCKING]
        return {"tree": merged, "conflicts": conflicts, "warnings": warnings, "source_rev": rs, "target_rev": rt}

    def _content_changed(self, base: dict, side: dict) -> dict[str, str]:
        """statement ids whose behavioral content (not just status/graph fields) differs from base."""
        out = {}
        for key in set(base) | set(side):
            if not key.startswith("s/") or base.get(key) == side.get(key):
                continue
            if key not in base:
                out[key[2:]] = "added"
            elif key not in side:
                out[key[2:]] = "removed"
            else:
                a, b = self._obj(base[key]), self._obj(side[key])
                if any(a.get(f) != b.get(f) for f in CONTENT_FIELDS):
                    out[key[2:]] = "modified"
        return out

    def _semantic_conflicts(self, base, ts, tt, merged) -> list[dict]:
        """Conflicts between changes to DIFFERENT units."""
        out = []
        sig = lambda f: (f["kind"], tuple(sorted(f["units"])), f.get("key", ""), f["reason"])
        before = {sig(f) for tr in (ts, tt) for f in self._check_tree(tr, structural_only=True)}
        for f in self._check_tree(merged, structural_only=True):
            if sig(f) not in before:
                out.append({**f, "reason": "merge result is inconsistent although each side was not: " + f["reason"]})
        cs, ct = self._content_changed(base, ts), self._content_changed(base, tt)
        only_s = {u: k for u, k in cs.items() if u not in ct}
        only_t = {u: k for u, k in ct.items() if u not in cs}

        def stmt(u):
            for tr in (merged, base):
                if "s/" + u in tr:
                    return self._obj(tr["s/" + u])

        flagged = {tuple(sorted(c["units"])) for c in out}
        for a in sorted(only_s):
            sa = stmt(a)
            for b in sorted(only_t):
                sb = stmt(b)
                pair = tuple(sorted((a, b)))
                if pair in flagged:
                    continue
                link = [l for l in sa["links"] if l["target"] == b] + [l for l in sb["links"] if l["target"] == a]
                if link:
                    out.append({"units": list(pair), "kind": "linked-statements",
                                "reason": f"{a} ({only_s[a]} in source) and {b} ({only_t[b]} in target) are joined by "
                                          f"'{link[0]['type']}': one cannot be changed without re-reading the other"})
                    flagged.add(pair)
                    continue
                ea = {x["entity"] for x in sa["about"] if x["role"] in STRONG_ROLES}
                eb = {x["entity"] for x in sb["about"] if x["role"] in STRONG_ROLES}
                da = {x["entity"] for x in sa["about"] if x["role"] in ("defines", "limits")}
                db = {x["entity"] for x in sb["about"] if x["role"] in ("defines", "limits")}
                if da & db:
                    out.append({"units": list(pair), "kind": "shared-defined-entity",
                                "reason": f"both changes define/limit {sorted(da & db)}"})
                elif ea & eb:
                    out.append({"units": list(pair), "kind": "shared-entity",
                                "reason": f"both changes touch {sorted(ea & eb)} in a strong role"})
        return out

    def merge(self, source: str, target: str = "main") -> dict:
        tb = self._branch(target)
        if tb is None:
            raise ValueError("merge target must be a branch")
        if tb["work"] is not None or (self._branch(source) or {}).get("work") is not None:
            raise RuntimeError("uncommitted changes: commit before merging")
        p = self.merge_preview(source, target)
        if p["conflicts"]:
            return {"revision": None, "conflicts": p["conflicts"], "warnings": p["warnings"]}
        rs, rt = p["source_rev"], p["target_rev"]
        if rs == rt or rs in self._ancestors(rt):
            return {"revision": rt, "conflicts": [], "warnings": []}
        if rt is None or rt in self._ancestors(rs):  # fast-forward: target has nothing of its own
            self.db.execute("UPDATE branches SET head=?, work=NULL WHERE name=?", (rs, target))
            self.db.commit()
            return {"revision": rs, "conflicts": [], "warnings": []}
        rid = self._commit_tree(p["tree"], [r for r in (rt, rs) if r], f"merge {source} into {target}",
                                {"merge": {"source": rs, "target": rt}})
        self.db.execute("UPDATE branches SET head=?, work=NULL WHERE name=?", (rid, target))
        self.db.commit()
        return {"revision": rid, "conflicts": [], "warnings": p["warnings"]}

    # ------------------------------------------------------------------ consistency
    def check(self, ref=None) -> list[dict]:
        return self._check_tree(self._tree(ref))

    def _check_tree(self, tree: dict, structural_only: bool = False) -> list[dict]:
        out = []
        stmts = {k[2:]: self._obj(h) for k, h in tree.items() if k.startswith("s/")}
        contradict_pairs = set()
        for s in stmts.values():
            for l in s["links"]:
                if l["type"] == "contradicts":
                    contradict_pairs.add(frozenset((s["id"], l["target"])))
        facts = defaultdict(list)
        for uid in sorted(stmts, key=_unit_sort):
            s = stmts[uid]
            if "o/" + s["obs"] not in tree:
                out.append({"units": [uid], "kind": "missing-observation", "severity": "error",
                            "reason": f"{uid} refers to observation {s['obs']} which has no record (no provenance)"})
            for a in s["about"]:
                if "e/" + a["entity"] not in tree:
                    out.append({"units": [uid], "kind": "unknown-entity", "severity": "error", "key": a["entity"],
                                "reason": f"{uid} is about entity {a['entity']} which does not exist"})
            for l in s["links"]:
                if l["target"] not in stmts:
                    out.append({"units": [uid], "kind": "dangling-link", "severity": "error", "key": l["target"],
                                "reason": f"{uid} {l['type']} {l['target']}, which does not exist"})
            for f in s["facts"]:
                facts[(f["subject"], f["attr"], f.get("qualifier", ""))].append((uid, f))
        for (subj, attr, qual), items in sorted(facts.items()):
            vals = defaultdict(list)
            for uid, f in items:
                vals[(f["op"], f["value"], f.get("unit", ""))].append(uid)
            if len(vals) > 1:
                units = sorted({u for us in vals.values() for u in us}, key=_unit_sort)
                desc = " vs ".join(f"{op} {v}{(' ' + un) if un else ''} ({', '.join(us)})" for (op, v, un), us in sorted(vals.items()))
                recorded = all(frozenset((a, b)) in contradict_pairs for a in units for b in units
                               if a != b and not any(a in us and b in us for us in vals.values()))
                out.append({"units": units, "kind": "recorded-conflict" if recorded else "fact-mismatch",
                            "severity": "info" if recorded else "error", "key": f"{subj}.{attr}[{qual}]",
                            "reason": f"{subj}.{attr}{'[' + qual + ']' if qual else ''}: {desc}"})
        if structural_only:
            return out
        for pair in sorted(contradict_pairs, key=lambda p: sorted(p)):
            a, b = sorted(pair, key=_unit_sort)
            if a in stmts and b in stmts:
                note = next((l["note"] for x, y in ((a, b), (b, a)) for l in stmts[x]["links"]
                             if l["target"] == y and l["type"] == "contradicts"), "")
                out.append({"units": [a, b], "kind": "recorded-conflict", "severity": "info",
                            "reason": f"sources disagree (asserted 'contradicts' link): {note}"})
        linked = {frozenset((s["id"], l["target"])) for s in stmts.values() for l in s["links"]}
        for o_key, h in sorted(tree.items()):
            if o_key.startswith("o/"):
                o = self._obj(h)
                us = sorted((u for u, s in stmts.items() if s["obs"] == o["id"]), key=_unit_sort)
                if o.get("conflicts") and us:
                    out.append({"units": us, "kind": "recorded-source-conflict", "severity": "info",
                                "reason": f"{o['id']} records a conflict between sources: {o['conflicts']}"})
        out += self._near_duplicates(stmts, linked)
        return out

    def _near_duplicates(self, stmts: dict, linked: set) -> list[dict]:
        """Embedding finds candidate pairs (near-identical wording); the exact stored text decides:
        a finding is raised only if numbers, negations or modality differ. Skipped without embeddings."""
        ids = sorted(stmts, key=_unit_sort)
        if len(ids) < 2:
            return []
        em = self._embed([stmts[i]["text"] for i in ids])
        if em is None:
            return []
        out = []
        sims = em @ em.T
        for a, b in zip(*np.where(np.triu(sims, 1) >= NEAR_DUP_COS)):
            sa, sb = stmts[ids[a]], stmts[ids[b]]
            if frozenset((sa["id"], sb["id"])) in linked:
                continue
            why = []
            if numbers_in(sa["text"]) != numbers_in(sb["text"]):
                why.append(f"numbers differ ({numbers_in(sa['text'])} vs {numbers_in(sb['text'])})")
            if negations_in(sa["text"]) != negations_in(sb["text"]):
                why.append("negation differs")
            if sa["modality"] != sb["modality"]:
                why.append(f"modality differs ({sa['modality']} vs {sb['modality']})")
            if why:
                out.append({"units": [sa["id"], sb["id"]], "kind": "near-duplicate-divergence", "severity": "warning",
                            "reason": f"almost the same wording (cosine {sims[a, b]:.3f}) but " + "; ".join(why)})
        return out


# ---------------------------------------------------------------------- helpers and renderers
def _unit_sort(uid: str):
    m = re.match(r"^(.*?)-?(\d+)\.(\d+)$", uid)
    return (m.group(1), int(m.group(2)), int(m.group(3))) if m else (uid, 0, 0)


def _val(v):
    s = v if isinstance(v, str) else canon(v)
    return s if len(s) <= 160 else s[:157] + "..."


def _short(o: dict) -> str:
    return _val(o.get("text") or o.get("label") or o.get("id", ""))


def _fact_str(ix: _Index, f: dict) -> str:
    e = ix.ents.get(f["subject"])
    subj = e["label"] if e else f["subject"]
    q = f"[{f['qualifier']}]" if f.get("qualifier") else ""
    return f"{subj} . {f['attr']}{q} {f['op']} {f['value']}{(' ' + f['unit']) if f.get('unit') else ''}"


def _primary(ix: _Index, s: dict) -> str:
    for role in ROLES:
        for a in s.get("about", []):
            if a["role"] == role:
                return a["entity"]
    return ""


def _status(s: dict) -> str:
    return f"{s['kind']}; {s['modality']}; {s['epistemic']}/{s['intent']}"


def _links_by_type(ix: _Index, s: dict, shown: set | None = None):
    out = defaultdict(list)
    for m, typ, note, outgoing in ix.adj.get(ix.pos[s["id"]], ()):
        out[typ if outgoing else INVERSE[typ]].append((ix.ids[m], note))
    return out


def _render_spec(ix: _Index, stmts: list[dict]) -> str:
    lines = []
    groups = defaultdict(list)
    for s in stmts:
        groups[(s.get("repo", ""), _primary(ix, s))].append(s)
    last_repo = None
    for (repo, ent), ss in sorted(groups.items(), key=lambda kv: (kv[0][0], _unit_sort(kv[1][0]["id"]))):
        tag = " ".join(f"[{s['id']}]" for s in ss)
        if repo != last_repo:
            lines.append(f"# {repo}")
            last_repo = repo
        e = ix.ents.get(ent)
        lines.append(f"## {e['label'] if e else '(no entity)'} {tag}")
        for s in ss:
            u = f"[{s['id']}]"
            lines.append(f"- {u} ({_status(s)}) {s['text']}")
            if s["trigger"]:
                lines.append(f"  - trigger: {s['trigger']} {u}")
            for c in s["conditions"]:
                lines.append(f"  - condition: {c} {u}")
            for f in s["facts"]:
                lines.append(f"  - fact: {_fact_str(ix, f)} {u}")
            for typ, items in sorted(_links_by_type(ix, s).items()):
                for other, note in items:
                    lines.append(f"  - {typ}: {other}{(' - ' + note) if note else ''} {u}")
            if s["uncertainty"]:
                lines.append(f"  - uncertainty: {s['uncertainty']} {u}")
            o = ix.obs.get(s["obs"])
            if o:
                if o.get("uncertainty"):
                    lines.append(f"  - uncertainty (whole observation {o['id']}): {o['uncertainty']} {u}")
                if o.get("conflicts"):
                    lines.append(f"  - source conflict (whole observation {o['id']}): {o['conflicts']} {u}")
                kinds = sorted({ev.get("kind", "") for ev in o.get("evidence", [])})
                lines.append(f"  - evidence: {len(o.get('evidence', []))} entries ({', '.join(kinds)}) at {o.get('sha', '')[:12]} {u}")
    return "\n".join(lines) + "\n"


_SCENARIO_KINDS = {"rule", "transition", "limit", "permission", "sideeffect", "obligation"}


def _render_scenarios(ix: _Index, stmts: list[dict]) -> str:
    lines = []
    for s in stmts:
        u = f"[{s['id']}]"
        e = ix.ents.get(_primary(ix, s))
        title = e["label"] if e else s["id"]
        if s["epistemic"] == "unknown" or s["kind"] == "open":
            lines.append(f"# Open question, no scenario can be derived {u}: {s['text']}")
            lines.append("")
            continue
        if s["kind"] == "conflict":
            lines.append(f"# Sources disagree, no scenario until resolved {u}: {s['text']}")
            lines.append("")
            continue
        tags = f"@{s['epistemic']} @{s['intent']} @{s['modality']}"
        if s["kind"] in _SCENARIO_KINDS:
            lines.append(f"{tags} {u}")
            lines.append(f"Scenario: {title} ({s['kind']}) {u}")
            first = True
            for c in s["conditions"]:
                lines.append(f"  {'Given' if first else 'And'} {c} {u}")
                first = False
            if s["trigger"]:
                lines.append(f"  When {s['trigger']} {u}")
            lines.append(f"  Then {s['text']} {u}")
        else:
            lines.append(f"{tags} {u}")
            lines.append(f"Property: {title} ({s['kind']}; not an action/outcome scenario) {u}")
            for c in s["conditions"]:
                lines.append(f"  Where {c} {u}")
            lines.append(f"  Holds {s['text']} {u}")
        for f in s["facts"]:
            lines.append(f"  And fact {_fact_str(ix, f)} {u}")
        o = ix.obs.get(s["obs"])
        ex = (o or {}).get("detail", {}).get("examples")
        if isinstance(ex, list):
            for row in ex:
                if isinstance(row, dict):
                    lines.append(f"  Example (observation {o['id']}): {canon(row)} {u}")
        for typ, items in sorted(_links_by_type(ix, s).items()):
            if typ in ("has-exception", "contradicts"):
                for other, note in items:
                    lines.append(f"  # {typ}: {other}{(' - ' + note) if note else ''} {u}")
        if s["epistemic"] == "inferred" or s["intent"] != "intended":
            lines.append(f"  # caution: {s['epistemic']}/{s['intent']} - do not treat as an agreed requirement {u}")
        if o and o.get("uncertainty"):
            lines.append(f"  # uncertainty (whole observation {o['id']}): {o['uncertainty']} {u}")
        lines.append("")
    return "\n".join(lines)


def _render_agent(ix: _Index, stmts: list[dict]) -> str:
    lines = ["STATEMENTS"]
    ents_used = defaultdict(list)
    for s in stmts:
        u = f"[{s['id']}]"
        parts = [f"{u} {s['modality'].upper()} ({s['kind']}, {s['epistemic']}/{s['intent']}): {s['text']}"]
        if s["trigger"]:
            parts.append(f"  when: {s['trigger']} {u}")
        if s["conditions"]:
            parts.append(f"  if: {' | '.join(s['conditions'])} {u}")
        if s["facts"]:
            parts.append(f"  facts: {' ; '.join(_fact_str(ix, f) for f in s['facts'])} {u}")
        for typ, items in sorted(_links_by_type(ix, s).items()):
            parts.append(f"  {typ}: {', '.join(o for o, _ in items)} {u}")
        o = ix.obs.get(s["obs"])
        unc = "; ".join(x for x in (s["uncertainty"], (o or {}).get("uncertainty", "")) if x)
        if unc:
            parts.append(f"  uncertain: {unc} {u}")
        if o and o.get("conflicts"):
            parts.append(f"  sources-conflict: {o['conflicts']} {u}")
        lines += parts
        for a in s["about"]:
            ents_used[a["entity"]].append(s["id"])
    lines.append("GLOSSARY")
    for eid in sorted(ents_used):
        e = ix.ents.get(eid)
        if e:
            al = f" (also: {', '.join(e['aliases'])})" if e.get("aliases") else ""
            lines.append(f"{eid} = {e['kind']}: {e['label']}{al} {' '.join('[' + x + ']' for x in ents_used[eid])}")
    return "\n".join(lines) + "\n"
