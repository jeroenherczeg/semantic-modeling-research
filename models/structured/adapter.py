"""Structured behavioral model (B2) — adapter implementing evaluations/INTERFACE.md.

Store: sqlite (content-addressed unit objects, immutable revisions holding a full tree, branch refs).
Everything here is deterministic code over stored data; there are no LLM calls and no embeddings.
"""
import copy
import hashlib
import itertools
import json
import math
import os
import re
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import schema  # noqa: E402
import xl  # noqa: E402

LIST_MERGE_FIELDS = ("if", "rel", "obs", "about", "not_required", "rules", "of", "topic", "looked_at")
STOP = set("a an the of to in on at by for from with and or not is are was were be been it its this that these those "
           "as if then than when what which who whom how why does do did can could should would may might must will "
           "has have had there their they them he she we you i any all some no into out up down over under again "
           "also only so such both each other s t happen happens get gets after before while during about".split())
MOD_WORD = {"must": "THEN", "must_not": "THEN MUST NOT", "may": "THEN MAY", "should": "THEN SHOULD",
            "not_guaranteed": "NOT GUARANTEED"}


def _canon(o):
    return json.dumps(o, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _hash(o):
    return hashlib.sha256(_canon(o).encode()).hexdigest()


def _short(v, n=90):
    s = v if isinstance(v, str) else _canon(v)
    return s if len(s) <= n else s[: n - 1] + "…"


def tokens(text):
    """Lexical tokens for search: lowercased, camelCase / dotted / snake split, light plural+suffix stemming."""
    text = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", text)
    out = []
    for w in re.findall(r"[A-Za-z]+|\d+", text.lower()):
        if w in STOP:
            continue
        for suf in ("ing", "ed", "es", "s"):
            if len(w) > len(suf) + 3 and w.endswith(suf) and not w.endswith("ss"):
                w = w[: -len(suf)]
                break
        if len(w) > 4 and w.endswith("e"):
            w = w[:-1]
        out.append(w)
    return out


# =============================================================================== rendering
def fx(e):
    """One effect -> text."""
    d = e["do"]
    if d == "respond":
        parts = ["respond"]
        if e.get("status") is not None:
            parts.append(str(e["status"]))
        if e.get("error"):
            parts.append(str(e["error"]))
        if e.get("message"):
            parts.append(json.dumps(e["message"], ensure_ascii=False))
        if e.get("body") is not None:
            parts.append("body " + (e["body"] if isinstance(e["body"], str) else _canon(e["body"])))
        if e.get("retryable") is not None:
            parts.append("(retryable)" if e["retryable"] else "(non-retryable)")
        s = " ".join(parts)
    elif d == "set":
        s = f"set {e['target']} := {e['value']}"
    elif d in ("create", "delete"):
        s = f"{d} {e['what']}" + (f" where {e['where']}" if e.get("where") else "")
    elif d == "emit":
        s = f"emit {e['what']}" + (f" to {e['to']}" if e.get("to") else "")
    else:
        s = "do nothing"
    if e.get("neg"):
        s = "NOT " + s
    if e.get("if"):
        s += f" when {e['if']}"
    tags = []
    if e.get("timing") and e["timing"] != "sync":
        tags.append(e["timing"])
    if e.get("within"):
        tags.append(f"within {e['within']}")
    if e.get("best_effort"):
        tags.append("best effort: failure only logged")
    if tags:
        s += " [" + "; ".join(tags) + "]"
    if e.get("note"):
        s += f" (note: {e['note']})"
    return s


def _lst(v):
    return [v] if isinstance(v, str) else list(v or [])


def _and(conds):
    """Join conjuncts; a conjunct that is itself an or/implies is parenthesised so the line stays unambiguous."""
    out = []
    for c in conds:
        n = xl.parse(c)
        out.append(f"({c})" if n[0] == "bin" and n[1] in ("or", "implies") else c)
    return " AND ".join(out)


class _Track(dict):
    """dict that records which keys a renderer looked at, so no stored field can be dropped silently."""

    def __init__(self, d):
        super().__init__(d)
        self.seen = set()

    def __getitem__(self, k):
        self.seen.add(k)
        return super().__getitem__(k)

    def get(self, k, default=None):
        self.seen.add(k)
        return super().get(k, default)

    def __contains__(self, k):
        self.seen.add(k)
        return super().__contains__(k)


_BOOKKEEPING = {"id", "kind", "obs", "ep", "intent", "ev", "label", "auto"}


def spec_line(u):
    """Deterministic one-line statement of a unit, built only from its stored fields.
    Every stored field is rendered: fields without a phrase template are appended as {field: value}."""
    u = _Track(u)
    k = u["kind"]
    if k == "rule":
        s = f"WHEN {u['on']}"
        if u.get("actor"):
            s += f" by {u['actor']}"
        if u.get("via"):
            s += f" via {u['via']}"
        if u.get("if"):
            s += " IF " + _and(u["if"])
        s += f" {MOD_WORD[u.get('mod', 'must')]} " + "; ".join(fx(e) for e in u["then"])
        if u.get("not_required"):
            s += " — NOT REQUIRED: " + " ; ".join(u["not_required"])
        if u.get("group"):
            s += f" {{table {u['group']}" + (f", order {u['seq']}" if "seq" in u else "") + "}"
    elif k == "def":
        s = f"DEFINE {u['name']} := {u['expr']}"
        if u.get("if"):
            s += " WHERE " + _and(u["if"])
    elif k == "term":
        s = f"TERM {u['name']}: {u['role']} {u['type']}"
        for f in ("values", "unit", "default", "min", "max", "initial", "terminal", "scope"):
            if f in u:
                s += f", {f} {u[f] if isinstance(u[f], str) else _canon(u[f])}"
        if u.get("when"):
            s += f", applies when {u['when']}"
        if u.get("gloss"):
            s += f" — {u['gloss']}"
    elif k == "constraint":
        f, mod = u["form"], u.get("mod", "must")
        m = {"must": "", "must_not": "MUST NOT HOLD ", "may": "MAY ", "should": "SHOULD ",
             "not_guaranteed": "NOT GUARANTEED "}[mod]
        if f == "invariant":
            s = f"INVARIANT {m}{u['holds']}"
            if u.get("if"):
                s += " WHERE " + _and(u["if"])
            if u.get("scope"):
                s += f" (scope {u['scope']})"
            if "enforced" in u:
                s += " — enforced only at: " + (", ".join(u["enforced"]) if u["enforced"] else "nowhere")
        elif f == "equivalence":
            s = f"INDISTINGUISHABLE {m}on {', '.join(u['observable'])}: cases " + " | ".join(u["cases"])
            if u.get("rules"):
                s += " (rules " + ", ".join(u["rules"]) + ")"
        elif f == "absence":
            s = f"ABSENT {m}{u['of']}"
            if u.get("on"):
                s += f" on {u['on']}"
            if u.get("expr"):
                s += f": {u['expr']}"
            if u.get("target"):
                s += f": {u['target']} from {u['from']}" + (f" to {u['to']}" if u.get("to") is not None else " to any")
            if u.get("effect"):
                s += ": " + fx(u["effect"])
            if u.get("searched"):
                s += " (searched: " + ", ".join(u["searched"]) + ")"
        elif f == "ordering":
            s = f"ORDER {m}" + (" < " if u.get("strict") else " <= ").join(map(str, u["seq"]))
            if u.get("key"):
                s += f" by {u['key'] if isinstance(u['key'], str) else ', '.join(u['key'])}"
            if u.get("on"):
                s += f" on {u['on']}"
        else:
            s = f"{u['guarantee'].upper()} {m}"
            if u.get("on"):
                s += f" {u['on']}"
            if u.get("key"):
                s += f" key ({', '.join(_lst(u['key']))})"
            if u.get("scope"):
                s += f" scope {u['scope']}"
            if u.get("if"):
                s += " WHERE " + _and(u["if"])
        if "if" not in u.seen and u.get("if"):
            s += " WHERE " + _and(u["if"])
        if "scope" not in u.seen and u.get("scope"):
            s += f" (scope {u['scope']})"
        if "on" not in u.seen and u.get("on"):
            s += f" on {u['on']}"
    elif k == "example":
        s = "EXAMPLE of " + ", ".join(u["of"])
        if u.get("given"):
            s += ": given " + ", ".join(f"{a} = {_canon(b)}" for a, b in u["given"].items())
        if u.get("when"):
            s += f"; when {u['when']}"
        if u.get("expect"):
            s += "; expect " + ", ".join(f"{a} = {_canon(b)}" for a, b in u["expect"].items())
    else:
        s = {"uncertainty": "UNCERTAIN", "source_conflict": "SOURCE CONFLICT", "open_question": "OPEN QUESTION"}[
            u["aspect"]] + ": " + u["text"]
        if u.get("about"):
            s += " (about " + ", ".join(u["about"]) + ")"
        if u.get("topic"):
            s += " (topic " + ", ".join(u["topic"]) + ")"
        for sd in u.get("sides", []) or []:
            s += f" | {sd.get('src')} says: {sd.get('says')}"
            if sd.get("field") is not None:
                s += f" [{sd['field']} = {sd.get('value')}]"
        if u.get("looked_at"):
            s += " (looked at: " + ", ".join(u["looked_at"]) + ")"
    for r in u.get("rel", []) or []:
        s += f" — {r['type']} {r['to']}" + (f" ({r['why']})" if r.get("why") else "")
    if u.get("note"):
        s += f" — note: {u['note']}"
    for f in dict.keys(u):
        if f not in u.seen and f not in _BOOKKEEPING:
            v = dict.get(u, f)
            s += f" {{{f}: {v if isinstance(v, str) else _canon(v)}}}"
    return s


# =============================================================================== view of one tree
class View:
    """Decoded units of one tree plus lazily built indexes."""

    def __init__(self, units, obs):
        self.units, self.obs = units, obs
        self.by_obs = {}
        for uid, u in units.items():
            for o in u["obs"]:
                self.by_obs.setdefault(o, []).append(uid)
        self._sym = self._bm = None

    # ---- symbol index
    def sym(self):
        if self._sym is None:
            usyms, by = {}, {}
            for uid, u in self.units.items():
                usyms[uid] = set(schema.unit_symbols(u))
                for s in usyms[uid]:
                    by.setdefault(s, set()).add(uid)
            self._sym = (usyms, by)
        return self._sym

    def named(self, kind):
        out = {}
        for uid, u in self.units.items():
            if u["kind"] == kind:
                out.setdefault(xl.norm(u["name"]), []).append(uid)
        return out

    # ---- text index (BM25 over two fields: statement text and evidence quotes)
    def doc_text(self, uid):
        u = self.units[uid]
        main = spec_line(u) + " " + u.get("label", "") + " " + " ".join(u["obs"])
        quotes = []
        for o in u["obs"]:
            env = self.obs.get(o)
            if env:
                ev = env["evidence"]
                idx = u.get("ev") if (u.get("ev") is not None and uid.startswith(o + ".")) else range(len(ev))
                quotes += [ev[i]["quote"] + " " + ev[i]["path"] for i in idx if i < len(ev)]
        return main, " ".join(quotes)

    def bm(self, qw=0.4):
        if self._bm is None or self._bm[4] != qw:
            docs, df = {}, {}
            for uid in self.units:
                main, q = self.doc_text(uid)
                tm, tq = tokens(main), tokens(q)
                tf = {}
                for t in tm:
                    tf[t] = tf.get(t, 0) + 1.0
                for t in (tq if qw else []):
                    tf[t] = tf.get(t, 0) + qw
                docs[uid] = (tf, len(tm) + qw * len(tq))
                for t in tf:
                    df[t] = df.get(t, 0) + 1
            n = max(1, len(docs))
            avg = sum(d[1] for d in docs.values()) / n
            idf = {t: math.log(1 + (n - c + 0.5) / (c + 0.5)) for t, c in df.items()}
            self._bm = (docs, idf, avg, math.log(1 + (n + 0.5) / 0.5), qw)
        return self._bm


class Model:
    def __init__(self, workdir: str):
        os.makedirs(workdir, exist_ok=True)
        self.path = os.path.join(workdir, "store.sqlite")
        self.db = sqlite3.connect(self.path)
        self.db.executescript(
            "CREATE TABLE IF NOT EXISTS objects(hash TEXT PRIMARY KEY, json TEXT NOT NULL);"
            "CREATE TABLE IF NOT EXISTS revisions(id TEXT PRIMARY KEY, parents TEXT NOT NULL, tree TEXT NOT NULL,"
            " message TEXT NOT NULL, meta TEXT NOT NULL, n INTEGER);"
            "CREATE TABLE IF NOT EXISTS refs(name TEXT PRIMARY KEY, rev TEXT NOT NULL);"
            "CREATE TABLE IF NOT EXISTS state(key TEXT PRIMARY KEY, value TEXT NOT NULL);")
        self._views = {}
        self.quote_weight = 0.4      # weight of evidence quotes in the search index; 0 = structure-only retrieval
        if not self.db.execute("SELECT 1 FROM refs").fetchone():
            root = self._write_rev([], {"u": {}, "o": {}}, "root", {})
            self.db.execute("INSERT INTO refs VALUES('main', ?)", (root,))
            self._set_state("head", "branch:main")
            self._set_state("work", _canon({"u": {}, "o": {}}))
            self.db.commit()
        self._head = self._get_state("head")
        self._work = json.loads(self._get_state("work"))

    def close(self):
        self.db.close()

    # ------------------------------------------------------------------ low level
    def _get_state(self, k):
        return self.db.execute("SELECT value FROM state WHERE key=?", (k,)).fetchone()[0]

    def _set_state(self, k, v):
        self.db.execute("INSERT OR REPLACE INTO state VALUES(?,?)", (k, v))

    def _put(self, obj):
        h = _hash(obj)
        self.db.execute("INSERT OR IGNORE INTO objects VALUES(?,?)", (h, _canon(obj)))
        return h

    def _obj(self, h):
        return json.loads(self.db.execute("SELECT json FROM objects WHERE hash=?", (h,)).fetchone()[0])

    def _write_rev(self, parents, tree, message, meta):
        rid = _hash({"parents": parents, "tree": tree, "message": message, "meta": meta or {}})[:16]
        n = self.db.execute("SELECT COALESCE(MAX(n),0)+1 FROM revisions").fetchone()[0]
        self.db.execute("INSERT OR IGNORE INTO revisions VALUES(?,?,?,?,?,?)",
                        (rid, _canon(parents), _canon(tree), message, _canon(meta or {}), n))
        return rid

    def _rev(self, rid):
        r = self.db.execute("SELECT parents, tree, message, meta FROM revisions WHERE id=?", (rid,)).fetchone()
        if not r:
            raise KeyError(f"unknown revision {rid}")
        return {"id": rid, "parents": json.loads(r[0]), "tree": json.loads(r[1]), "message": r[2],
                "meta": json.loads(r[3])}

    def _resolve(self, ref):
        """ref -> revision id (branch name, revision id, or unique revision id prefix)."""
        r = self.db.execute("SELECT rev FROM refs WHERE name=?", (ref,)).fetchone()
        if r:
            return r[0]
        r = self.db.execute("SELECT id FROM revisions WHERE id=?", (ref,)).fetchone()
        if r:
            return r[0]
        raise KeyError(f"unknown ref {ref!r}")

    def _tree(self, ref=None):
        if ref is None:
            return self._work
        return self._rev(self._resolve(ref))["tree"]

    def _view(self, ref=None) -> View:
        tree = self._tree(ref)
        fp = _hash(tree)
        if fp not in self._views:
            hashes = list(tree["u"].values()) + list(tree["o"].values())
            objs = {}
            for i in range(0, len(hashes), 500):
                chunk = hashes[i:i + 500]
                q = "SELECT hash, json FROM objects WHERE hash IN (%s)" % ",".join("?" * len(chunk))
                for h, j in self.db.execute(q, chunk):
                    objs[h] = json.loads(j)
            self._views[fp] = View({k: objs[h] for k, h in tree["u"].items()},
                                   {k: objs[h] for k, h in tree["o"].items()})
            if len(self._views) > 40:
                self._views.pop(next(iter(self._views)))
        return self._views[fp]

    def _head_rev(self):
        kind, name = self._head.split(":", 1)
        return self._resolve(name) if kind == "branch" else name

    def _dirty(self):
        return _hash(self._work) != _hash(self._rev(self._head_rev())["tree"])

    def _save_work(self):
        self._set_state("work", _canon(self._work))
        self._set_state("head", self._head)
        self.db.commit()

    # ------------------------------------------------------------------ ingest
    def load(self, encoded_path: str) -> str:
        with open(encoded_path) as fh:
            data = json.load(fh)
        for o in data.get("observations", []):
            self._work["o"][o["id"]] = self._put(o)
        for u in data["units"]:
            schema.validate(u)
            self._work["u"][u["id"]] = self._put(u)
        return self.commit(f"load {os.path.basename(encoded_path)}",
                           {"format": data.get("format"), "units": len(data["units"])})

    # ------------------------------------------------------------------ exact access
    def unit_ids(self, ref=None) -> list:
        return sorted(self._tree(ref)["u"])

    def get(self, unit_id: str, ref=None) -> dict:
        """Stored unit, plus derived joins under keys starting with '_' (not stored, not hashed):
        _caveats = uncertainty / source-conflict / open-question units whose `about` names this unit."""
        v = self._view(ref)
        u = copy.deepcopy(v.units[unit_id])
        cav = [{"id": c["id"], "aspect": c["aspect"], "text": c["text"], **({"sides": c["sides"]} if c.get("sides") else {})}
               for c in v.units.values() if c["kind"] == "caveat" and unit_id in (c.get("about") or [])]
        if cav:
            u["_caveats"] = sorted(cav, key=lambda c: c["id"])
        return u

    def units_for_observation(self, obs_id: str, ref=None) -> list:
        return sorted(self._view(ref).by_obs.get(obs_id, []))

    def observations_for_unit(self, unit_id: str, ref=None) -> list:
        return list(self._view(ref).units[unit_id]["obs"])

    def provenance(self, unit_id: str, ref=None) -> list:
        v = self._view(ref)
        u = v.units[unit_id]
        out = []
        for o in u["obs"]:
            env = v.obs.get(o)
            if not env:
                continue
            ev = env["evidence"]
            idx = u["ev"] if (u.get("ev") is not None and unit_id.startswith(o + ".")) else range(len(ev))
            for i in idx:
                if i < len(ev):
                    e = dict(ev[i])
                    e.update(sha=env["sha"], repo=env["repo"], observation=o, index=i)
                    out.append(e)
        return out

    # ------------------------------------------------------------------ exact structural queries
    def rules_on(self, event: str, ref=None) -> list:
        v = self._view(ref)
        return sorted(uid for uid, u in v.units.items() if u.get("on") == event)

    def uses(self, symbol: str, ref=None) -> list:
        """Units whose typed leaves reference `symbol` (exact, or as dotted prefix when it ends with '.')."""
        usyms, by = self._view(ref).sym()
        if symbol.endswith("."):
            return sorted({uid for s, ids in by.items() if s.startswith(symbol) for uid in ids})
        return sorted(by.get(symbol, ()))

    def guarded_by(self, symbol: str, ref=None, transitive=True) -> list:
        """Rules/constraints/defs whose conditions depend on `symbol`, directly or through `def` units.
        Returns [{unit_id, via}] where via is the chain of def names ('' = direct)."""
        v = self._view(ref)
        usyms, _ = v.sym()

        def match(s):
            return s == symbol or (symbol.endswith(".") and s.startswith(symbol))

        dep = {}  # symbol -> chain
        frontier = True
        defs = [(uid, u) for uid, u in v.units.items() if u["kind"] == "def"]
        while frontier and transitive:
            frontier = False
            for uid, u in defs:
                name = xl.norm(u["name"])
                base = name.split("[")[0]
                if base in dep:
                    continue
                refs = set()
                for _, e in schema.unit_exprs(u):
                    refs.update(xl.symbols(e))
                for s in refs:
                    if match(s) or s in dep:
                        dep[base] = (dep.get(s, "") + " <- " if s in dep else "") + f"{s} in {uid}"
                        frontier = True
                        break
        out = []
        for uid, u in sorted(v.units.items()):
            if u["kind"] not in ("rule", "constraint", "def"):
                continue
            cond = set()
            for where, e in schema.unit_exprs(u):
                cond.update(xl.symbols(e))
            direct = sorted(s for s in cond if match(s))
            if direct:
                out.append({"unit_id": uid, "via": ""})
            else:
                ind = sorted(s for s in cond if s in dep)
                if ind:
                    out.append({"unit_id": uid, "via": f"{ind[0]} ({dep[ind[0]]})"})
        return out

    def transitions(self, target: str, from_state=None, ref=None) -> list:
        """All rules that set `target`; from-states are read from the rule's conditions on `target`."""
        v = self._view(ref)
        t = xl.norm(target)
        out = []
        for uid, u in sorted(v.units.items()):
            if u["kind"] != "rule":
                continue
            for e in u["then"]:
                if e["do"] != "set" or xl.norm(e["target"]) != t:
                    continue
                frm = []
                for c in itertools.chain.from_iterable(xl.conjuncts(x) for x in u.get("if", [])):
                    k = xl.constraints(c)
                    if k and k[0] == t and k[1] in ("==", "in"):
                        frm += k[2] if isinstance(k[2], list) else [k[2]]
                try:
                    to = xl.lit(xl.parse(e["value"]))
                except xl.Unbound:
                    to = e["value"]
                row = {"unit_id": uid, "from": frm or ["*"], "to": to, "on": u["on"], "guard": u.get("if", []),
                       "mod": u.get("mod", "must"), "neg": bool(e.get("neg"))}
                if from_state is None or from_state in row["from"] or row["from"] == ["*"]:
                    out.append(row)
        return out

    def table(self, group: str, ref=None) -> list:
        v = self._view(ref)
        rows = [u for u in v.units.values() if u["kind"] == "rule" and u.get("group") == group]
        return [{"unit_id": u["id"], "seq": u.get("seq"), "on": u["on"], "if": u.get("if", []),
                 "then": [fx(e) for e in u["then"]]} for u in sorted(rows, key=lambda u: (u.get("seq", 1e9), u["id"]))]

    def table_gaps(self, group: str, ref=None) -> dict:
        """Decision-table completeness over the enum terms the group's rules test.
        A combination is covered when some rule's enum atoms all admit it (non-enum atoms are ignored, so
        'covered' means 'some row can apply', not 'always applies')."""
        v = self._view(ref)
        enums = {}
        for u in v.units.values():
            if u["kind"] == "term" and u["type"] == "enum":
                enums[xl.norm(u["name"])] = list(u["values"])
        rows = [u for u in v.units.values() if u["kind"] == "rule" and u.get("group") == group]
        dims, row_cons = [], []
        for u in rows:
            cons = {}
            for c in itertools.chain.from_iterable(xl.conjuncts(x) for x in u.get("if", [])):
                k = xl.constraints(c)
                if k and k[0] in enums:
                    cons.setdefault(k[0], []).append((k[1], k[2]))
                    if k[0] not in dims:
                        dims.append(k[0])
            row_cons.append((u["id"], cons))
        gaps, multi = [], []
        for combo in itertools.product(*[enums[d] for d in dims]) if dims else []:
            assign = dict(zip(dims, combo))
            hit = []
            for uid, cons in row_cons:
                ok = True
                for d, cs in cons.items():
                    for op, val in cs:
                        vals = val if isinstance(val, list) else [val]
                        if (op in ("==", "in") and assign[d] not in vals) or (op in ("!=", "not in") and assign[d] in vals):
                            ok = False
                if ok:
                    hit.append(uid)
            if not hit:
                gaps.append(assign)
            elif len(hit) > 1:
                multi.append({"cell": assign, "rules": sorted(hit)})
        return {"group": group, "dimensions": {d: enums[d] for d in dims}, "rows": len(rows),
                "uncovered": gaps, "multiply_covered": multi}

    def overloaded(self, ref=None) -> dict:
        """Names defined by more than one def/term unit."""
        v = self._view(ref)
        names = {}
        for kind in ("def", "term"):
            for n, ids in v.named(kind).items():
                names.setdefault(n, []).extend(ids)
        return {n: sorted(ids) for n, ids in sorted(names.items()) if len(ids) > 1}

    def vocabulary(self, ref=None) -> dict:
        v = self._view(ref)
        _, by = v.sym()
        events = {}
        for u in v.units.values():
            for ev in [u.get("on")] + [e["what"] for e in u.get("then", []) if e["do"] == "emit"]:
                if ev:
                    events[ev] = events.get(ev, 0) + 1
        return {"events": dict(sorted(events.items())),
                "symbols": {s: len(ids) for s, ids in sorted(by.items())},
                "terms": {u["name"]: uid for uid, u in sorted(v.units.items()) if u["kind"] == "term"},
                "groups": sorted({u["group"] for u in v.units.values() if u.get("group")})}

    def boundary_cases(self, unit_id: str, ref=None) -> list:
        """For numeric comparisons against a declared term with a numeric default: values just below, at, above."""
        v = self._view(ref)
        u = v.units[unit_id]
        terms = {xl.norm(t["name"]): t for t in v.units.values() if t["kind"] == "term"}
        out = []
        for c in itertools.chain.from_iterable(xl.conjuncts(x) for x in u.get("if", [])):
            n = xl.parse(c)
            if n[0] != "bin" or n[1] not in ("<", "<=", ">", ">="):
                continue
            rhs = xl.unparse(n[3])
            t = terms.get(rhs)
            if not t or not isinstance(t.get("default"), (int, float)) or isinstance(t.get("default"), bool):
                continue
            d = t["default"]
            for val in (d - 1, d, d + 1):
                holds = xl.evaluate(n, {xl.unparse(n[2]): val, rhs: d})
                out.append({"unit_id": unit_id, "atom": c, "term": t["id"], "lhs": xl.unparse(n[2]), "value": val,
                            "default": d, "condition_holds": holds})
        return out

    # ------------------------------------------------------------------ retrieval
    def search(self, query: str, k: int = 10, ref=None, min_coverage: float = 0.34) -> list:
        """BM25 over each unit's rendered statement (+label, +evidence quotes at 0.4 weight).
        Exact unit/observation ids in the query are returned first. Returns [] when the best unit matches
        less than `min_coverage` of the query's idf mass (the 'dataset cannot answer' signal)."""
        v = self._view(ref)
        first = []
        for m in re.findall(r"[A-Za-z]{2,5}-\d{3}(?:\.[A-Za-z0-9_\-]+)?", query):
            if m in v.units:
                first.append(m)
            elif m in v.by_obs:
                first += sorted(v.by_obs[m])
        docs, idf, avg, max_idf, _ = v.bm(self.quote_weight)
        q = [t for t in dict.fromkeys(tokens(query))]
        if not q or not docs:
            return first[:k]
        total = sum(idf.get(t, max_idf) for t in q)
        scored = []
        for uid, (tf, dl) in docs.items():
            s, cov = 0.0, 0.0
            for t in q:
                f = tf.get(t)
                if f:
                    s += idf[t] * f * 2.5 / (f + 1.5 * (0.25 + 0.75 * dl / avg))
                    cov += idf[t]
            if s > 0:
                scored.append((s, cov / total, uid))
        scored.sort(key=lambda x: (-x[0], x[2]))
        if not first and (not scored or max(c for _, c, _ in scored[:5]) < min_coverage):
            return []
        out = list(dict.fromkeys(first + [uid for _, _, uid in scored]))
        return out[:k]

    def related(self, unit_id: str, k: int = 10, ref=None) -> list:
        v = self._view(ref)
        u = v.units[unit_id]
        usyms, by = v.sym()
        cand = {}

        def add(uid, score, relation, why):
            if uid == unit_id or uid not in v.units:
                return
            if uid not in cand or cand[uid][0] < score:
                cand[uid] = (score, relation, why)

        def targets(t):
            return [t] if t in v.units else v.by_obs.get(t, [])

        for r in u.get("rel", []) or []:
            for t in targets(r["to"]):
                add(t, 10, r["type"], f"{unit_id} {r['type']} {r['to']}")
        for f in ("about", "of", "rules"):
            for t in (u.get(f) if isinstance(u.get(f), list) else []) or []:
                add(t, 9, f, f"{unit_id}.{f} names {t}")
        for oid, o in v.units.items():
            for r in o.get("rel", []) or []:
                if r["to"] == unit_id or r["to"] in u["obs"] and r["to"] == unit_id.split(".")[0]:
                    add(oid, 9 if r["to"] == unit_id else 6, "inverse:" + r["type"], f"{oid} {r['type']} {r['to']}")
            for f in ("about", "of", "rules"):
                if isinstance(o.get(f), list) and unit_id in o[f]:
                    add(oid, 9, "inverse:" + f, f"{oid}.{f} names {unit_id}")
            if u.get("on") and o.get("on") == u["on"]:
                add(oid, 7, "same_event", f"both on {u['on']}")
            if u.get("group") and o.get("group") == u["group"]:
                add(oid, 7.5, "same_table", f"both in table {u['group']}")
        n = len(v.units)
        for s in usyms[unit_id]:
            ids = by[s]
            if len(ids) > max(12, n // 8):
                continue
            w = 3 + 3 * (1 - math.log(len(ids)) / math.log(max(3, n)))
            for oid in ids:
                rel = "defines_symbol" if v.units[oid]["kind"] in ("term", "def") and v.units[oid].get("name") == s \
                    else "shared_symbol"
                add(oid, w + (1.5 if rel == "defines_symbol" else 0), rel, f"both reference {s}")
        for o in u["obs"]:
            for oid in v.by_obs.get(o, []):
                add(oid, 2, "same_observation", f"both encode {o}")
        ranked = sorted(cand.items(), key=lambda x: (-x[1][0], x[0]))[:k]
        return [{"unit_id": uid, "relation": rel, "why": why} for uid, (_, rel, why) in ranked]

    # ------------------------------------------------------------------ projection
    def render(self, unit_ids: list, view: str, ref=None) -> str:
        v = self._view(ref)
        units = [v.units[i] for i in unit_ids]
        if view == "spec":
            return self._render_spec(v, units)
        if view == "scenarios":
            return self._render_scenarios(v, units)
        if view == "agent_context":
            return self._render_agent(v, units)
        raise ValueError("view must be spec | scenarios | agent_context")

    @staticmethod
    def _status(u):
        return f"{u.get('ep', 'explicit')}/{u.get('intent', 'intended')}"

    def _render_spec(self, v, units):
        out, sections = [], {}
        for u in units:
            sections.setdefault(u["id"].split(".")[0], []).append(u)
        order = {"term": 0, "def": 1, "rule": 2, "constraint": 3, "example": 4, "caveat": 5}
        for oid, us in sections.items():
            env = v.obs.get(oid)
            out.append(f"## {oid}" + (f" ({env['repo']})" if env else ""))
            for u in sorted(us, key=lambda u: (order[u["kind"]], u.get("group", ""),
                                              u["seq"] if isinstance(u.get("seq"), (int, float)) else 0, u["id"])):
                head = f"- [{u['id']}]" + (f" {u['label']}:" if u.get("label") else "")
                out.append(f"{head} {spec_line(u)} ({self._status(u)})")
            out.append("")
        return "\n".join(out).rstrip() + "\n"

    def _render_scenarios(self, v, units):
        out = []
        for u in units:
            k, uid = u["kind"], u["id"]
            title = u.get("label") or u.get("on") or u.get("name") or u.get("form") or k
            if k == "rule":
                out.append(f"Scenario: {title}  [{uid}]")
                for c in u.get("if", []):
                    out.append(f"  Given {c}  [{uid}]")
                who = f" by {u['actor']}" if u.get("actor") else ""
                via = f" via {u['via']}" if u.get("via") else ""
                out.append(f"  When {u['on']}{who}{via}  [{uid}]")
                lead = {"must": "Then", "must_not": "Then it must not", "may": "Then possibly",
                        "should": "Then the actor should", "not_guaranteed": "Then it is not guaranteed that"}[
                    u.get("mod", "must")]
                for i, e in enumerate(u["then"]):
                    out.append(f"  {lead if i == 0 else 'And'} {fx(e)}  [{uid}]")
                for c in u.get("not_required", []):
                    out.append(f"  # holds even when NOT ({c})  [{uid}]")
            elif k == "example":
                out.append(f"Scenario: example of {', '.join(u['of'])}  [{uid}]")
                for a, b in (u.get("given") or {}).items():
                    out.append(f"  Given {a} = {_canon(b)}  [{uid}]")
                ons = [v.units[t].get("on") for t in u["of"] if t in v.units and v.units[t].get("on")]
                when = u.get("when") or (ons[0] if ons else "the value is computed")
                out.append(f"  When {when}  [{uid}]")
                for i, (a, b) in enumerate((u.get("expect") or {}).items()):
                    out.append(f"  {'Then' if i == 0 else 'And'} {a} = {_canon(b)}  [{uid}]")
            elif k == "constraint" and u["form"] == "equivalence":
                out.append(f"Scenario Outline: indistinguishable outcomes  [{uid}]")
                out.append(f"  Given <case>  [{uid}]")
                out.append(f"  Then {', '.join(u['observable'])} are identical across all cases  [{uid}]")
                out.append(f"  Examples: | case |  [{uid}]")
                for c in u["cases"]:
                    out.append(f"    | {c} |  [{uid}]")
            elif k == "constraint" and u["form"] == "invariant":
                out.append(f"Scenario: invariant  [{uid}]")
                for c in u.get("if", []):
                    out.append(f"  Given {c}  [{uid}]")
                when = ("after " + " / ".join(u["enforced"])) if u.get("enforced") else "after any operation"
                out.append(f"  When {when}  [{uid}]")
                out.append(f"  Then {u['holds']}  [{uid}]")
            elif k == "constraint" and u["form"] == "absence" and u["of"] == "transition":
                out.append(f"Scenario: no transition  [{uid}]")
                out.append(f"  Given {u['target']} == {json.dumps(u['from'])}  [{uid}]")
                out.append(f"  When any operation  [{uid}]")
                out.append(f"  Then {u['target']} never becomes {json.dumps(u.get('to', 'any other value'))}  [{uid}]")
            elif k == "def":
                out.append(f"Scenario: derived value {u['name']}  [{uid}]")
                for c in u.get("if", []):
                    out.append(f"  Given {c}  [{uid}]")
                out.append(f"  Then {u['name']} = {u['expr']}  [{uid}]")
            else:
                out.append(f"# [{uid}] no scenario form for {k}" + (f"/{u.get('form')}" if k == "constraint" else "")
                           + f": {spec_line(u)}")
            out.append("")
        return "\n".join(out).rstrip() + "\n"

    def _render_agent(self, v, units):
        out = ["# Behavior facts (structured records; each line: [unit] statement | status | evidence kinds)"]
        for u in units:
            kinds = sorted({e["kind"] for e in self.provenance_from_view(v, u)})
            flag = ""
            if u.get("ep") == "inferred":
                flag = " !INFERRED"
            elif u.get("ep") == "unknown":
                flag = " !UNKNOWN"
            if u.get("intent") == "observed":
                flag += " !IMPLEMENTATION-ONLY"
            cav = sorted(c["id"] for c in v.units.values()
                         if c["kind"] == "caveat" and u["id"] in (c.get("about") or []))
            out.append(f"[{u['id']}] {spec_line(u)} | {self._status(u)}{flag} | ev: {','.join(kinds) or 'none'}"
                       + (f" | caveats: {','.join(cav)}" if cav else ""))
        return "\n".join(out) + "\n"

    @staticmethod
    def provenance_from_view(v, u):
        out = []
        for o in u["obs"]:
            env = v.obs.get(o)
            if env:
                ev = env["evidence"]
                idx = u["ev"] if (u.get("ev") is not None and u["id"].startswith(o + ".")) else range(len(ev))
                out += [ev[i] for i in idx if i < len(ev)]
        return out

    # ------------------------------------------------------------------ versioning
    def current(self) -> str:
        return self._head_rev()

    def branch(self, name: str, from_ref: str = "main") -> None:
        if self.db.execute("SELECT 1 FROM refs WHERE name=?", (name,)).fetchone():
            raise ValueError(f"branch {name} exists")
        if self.db.execute("SELECT 1 FROM revisions WHERE id=?", (name,)).fetchone():
            raise ValueError("branch name collides with a revision id")
        self.db.execute("INSERT INTO refs VALUES(?,?)", (name, self._resolve(from_ref)))
        self.db.commit()

    def branches(self) -> dict:
        return dict(self.db.execute("SELECT name, rev FROM refs ORDER BY name"))

    def checkout(self, ref: str) -> None:
        if self._dirty():
            raise RuntimeError("uncommitted changes on the current branch; commit first")
        if self.db.execute("SELECT 1 FROM refs WHERE name=?", (ref,)).fetchone():
            self._head = "branch:" + ref
        else:
            self._head = "rev:" + self._resolve(ref)
        self._work = copy.deepcopy(self._rev(self._head_rev())["tree"])
        self._save_work()

    def apply(self, change: dict) -> list:
        """Native change: {"op": "add", "unit": {...}} | {"op": "modify", "id": ..., "set": {...}, "unset": [...]}
        | {"op": "modify", "id": ..., "unit": {...}} | {"op": "remove", "id": ...}
        | {"op": "observe", "observation": {...}} | {"ops": [change, ...]}. Staged on the current branch."""
        if self._head.startswith("rev:"):
            raise RuntimeError("detached at a revision; checkout a branch before applying changes")
        if "ops" in change:
            out = []
            for c in change["ops"]:
                out += self.apply(c)
            return list(dict.fromkeys(out))
        op = change.get("op")
        tree = self._work
        if op == "observe":
            o = change["observation"]
            tree["o"][o["id"]] = self._put(o)
            self._save_work()
            return []
        if op == "add":
            u = copy.deepcopy(change["unit"])
            if u.get("id") in tree["u"]:
                raise ValueError(f"unit {u['id']} already exists")
            self._inherit(u)
            schema.validate(u)
        elif op == "modify":
            uid = change["id"]
            if uid not in tree["u"]:
                raise KeyError(f"no unit {uid}")
            if "unit" in change:
                u = copy.deepcopy(change["unit"])
                if u.get("id") != uid:
                    raise ValueError("replacement unit must keep its id")
                self._inherit(u)
            else:
                u = self._obj(tree["u"][uid])
                for f, val in (change.get("set") or {}).items():
                    if f in ("id", "kind"):
                        raise ValueError("id and kind cannot be modified; remove and add instead")
                    u[f] = copy.deepcopy(val)
                for f in change.get("unset") or []:
                    u.pop(f, None)
            schema.validate(u)
        elif op == "remove":
            uid = change["id"]
            if uid not in tree["u"]:
                raise KeyError(f"no unit {uid}")
            del tree["u"][uid]
            self._save_work()
            return [uid]
        else:
            raise ValueError(f"unknown op {op!r}")
        tree["u"][u["id"]] = self._put(u)
        self._save_work()
        return [u["id"]]

    def _inherit(self, u):
        home = self._work["o"].get(str(u.get("id", "")).split(".")[0])
        if home:
            env = self._obj(home)
            u.setdefault("ep", env["epistemic"])
            u.setdefault("intent", env["intent"])

    def commit(self, message: str, meta: dict | None = None) -> str:
        if self._head.startswith("rev:"):
            raise RuntimeError("detached at a revision; checkout a branch before committing")
        name = self._head.split(":", 1)[1]
        rid = self._write_rev([self._resolve(name)], self._work, message, meta or {})
        self.db.execute("UPDATE refs SET rev=? WHERE name=?", (rid, name))
        self._save_work()
        return rid

    def log(self, ref=None) -> list:
        rid = self._resolve(ref) if ref else self._head_rev()
        out, seen, queue = [], set(), [rid]
        while queue:
            r = queue.pop(0)
            if r in seen:
                continue
            seen.add(r)
            rev = self._rev(r)
            out.append({"id": r, "parents": rev["parents"], "message": rev["message"], "meta": rev["meta"]})
            queue += rev["parents"]
        return out

    def diff(self, ref_a: str, ref_b: str) -> list:
        ta, tb = self._tree(ref_a), self._tree(ref_b)
        out = []
        for uid in sorted(set(ta["u"]) | set(tb["u"])):
            ha, hb = ta["u"].get(uid), tb["u"].get(uid)
            if ha == hb:
                continue
            if ha is None:
                u = self._obj(hb)
                out.append({"unit_id": uid, "kind": "added", "summary": _short(spec_line(u), 200)})
            elif hb is None:
                u = self._obj(ha)
                out.append({"unit_id": uid, "kind": "removed", "summary": _short(spec_line(u), 200)})
            else:
                a, b = self._obj(ha), self._obj(hb)
                ch = []
                for f in sorted(set(a) | set(b)):
                    if a.get(f) != b.get(f):
                        ch.append(f"{f}: {_short(a[f]) if f in a else '(absent)'} -> {_short(b[f]) if f in b else '(absent)'}")
                out.append({"unit_id": uid, "kind": "modified", "summary": "; ".join(ch), "fields":
                            sorted(f for f in set(a) | set(b) if a.get(f) != b.get(f))})
        for oid in sorted(set(ta["o"]) | set(tb["o"])):
            ha, hb = ta["o"].get(oid), tb["o"].get(oid)
            if ha != hb:
                out.append({"unit_id": "obs:" + oid, "kind": "added" if ha is None else "removed" if hb is None
                            else "modified", "summary": "observation envelope (evidence / classification)"})
        return out

    def _ancestors(self, rid):
        dist, queue = {rid: 0}, [rid]
        while queue:
            r = queue.pop(0)
            for p in self._rev(r)["parents"]:
                if p not in dist:
                    dist[p] = dist[r] + 1
                    queue.append(p)
        return dist

    def merge_base(self, a: str, b: str) -> str:
        da, db_ = self._ancestors(self._resolve(a)), self._ancestors(self._resolve(b))
        common = [r for r in da if r in db_]
        return min(common, key=lambda r: (da[r] + db_[r], r))

    @staticmethod
    def _merge_list(b, s, t):
        b, s, t = b or [], s or [], t or []
        key = _canon
        kb, ks, kt = [key(x) for x in b], [key(x) for x in s], [key(x) for x in t]
        out = [x for x in t if not (key(x) in kb and key(x) not in ks)]   # drop what source removed
        have = {key(x) for x in out}
        for x in s:
            if key(x) not in kb and key(x) not in have:                   # add what source added
                out.append(x)
        return out

    def merge(self, source: str, target: str = "main", allow_semantic: bool = False) -> dict:
        """Three-way merge of `source` into `target`.
        Structural conflicts: add_add, modify_remove, field (same field changed differently on both sides).
        Semantic conflicts: findings of check() on the merged state that exist on neither side ('semantic:<kind>');
        these are how conflicting changes to *different* units are detected. Any conflict -> no revision.
        Findings that the source branch already had on its own do not block; they are returned as
        "warnings" with kind 'inherited:<kind>'."""
        if not self.db.execute("SELECT 1 FROM refs WHERE name=?", (target,)).fetchone():
            raise ValueError("merge target must be a branch")
        if self._head == "branch:" + target and self._dirty():
            raise RuntimeError("uncommitted changes on the target branch")
        rs, rt = self._resolve(source), self._resolve(target)
        base = self.merge_base(rs, rt)
        if base == rs:
            return {"revision": rt, "conflicts": [], "note": "already merged"}
        tb, ts, tt = (self._rev(r)["tree"] for r in (base, rs, rt))
        merged, conflicts, warnings = {"u": {}, "o": {}}, [], []
        for oid in set(tb["o"]) | set(ts["o"]) | set(tt["o"]):
            b, s, t = tb["o"].get(oid), ts["o"].get(oid), tt["o"].get(oid)
            pick = t if s == b or s == t else s if t == b else "CONFLICT"
            if pick == "CONFLICT":
                conflicts.append({"units": ["obs:" + oid], "kind": "observation",
                                  "reason": "observation envelope changed on both sides"})
            elif pick is not None:
                merged["o"][oid] = pick
        for uid in sorted(set(tb["u"]) | set(ts["u"]) | set(tt["u"])):
            b, s, t = tb["u"].get(uid), ts["u"].get(uid), tt["u"].get(uid)
            if s == t or s == b:
                pick = t
            elif t == b:
                pick = s
            elif s is None or t is None:
                conflicts.append({"units": [uid], "kind": "modify_remove",
                                  "reason": f"{uid} removed on {'source' if s is None else 'target'} and modified on the other side"})
                continue
            else:
                ub = self._obj(b) if b else {}
                us, ut = self._obj(s), self._obj(t)
                if not b and us != ut:
                    conflicts.append({"units": [uid], "kind": "add_add", "reason": f"{uid} added differently on both sides"})
                    continue
                mu, bad = {}, []
                for f in list(dict.fromkeys(list(ut) + list(us) + list(ub))):
                    fb, fs, ft = ub.get(f), us.get(f), ut.get(f)
                    if fs == ft or fs == fb:
                        val = ft
                    elif ft == fb:
                        val = fs
                    elif f in LIST_MERGE_FIELDS and all(isinstance(x, list) or x is None for x in (fb, fs, ft)):
                        val = self._merge_list(fb, fs, ft)
                    else:
                        bad.append(f"{f}: base {_short(fb, 50)} | source {_short(fs, 50)} | target {_short(ft, 50)}")
                        continue
                    if val is not None:
                        mu[f] = val
                if bad:
                    conflicts.append({"units": [uid], "kind": "field", "reason": "; ".join(bad)})
                    continue
                try:
                    schema.validate(mu)
                except schema.SchemaError as ex:
                    conflicts.append({"units": [uid], "kind": "invalid_merge", "reason": str(ex)})
                    continue
                pick = self._put(mu)
            if pick is not None:
                merged["u"][uid] = pick
        if not conflicts:
            key = lambda f: (f["kind"], tuple(f["units"]), f["reason"])  # noqa: E731
            in_source = {key(f) for f in self.check(rs)}
            in_target = {key(f) for f in self.check(rt)}
            self.db.commit()
            for f in self._check_tree(merged):
                if key(f) in in_target:
                    continue
                if key(f) in in_source:      # the source branch was already inconsistent on its own
                    warnings.append({"units": f["units"], "kind": "inherited:" + f["kind"], "reason": f["reason"]})
                else:                        # exists on neither side: produced by combining the two
                    conflicts.append({"units": f["units"], "kind": "semantic:" + f["kind"], "reason": f["reason"]})
            if allow_semantic:
                conflicts = [c for c in conflicts if not c["kind"].startswith("semantic:")]
        if conflicts:
            return {"revision": None, "conflicts": conflicts, "warnings": warnings}
        if _hash(merged) == _hash(tt):
            return {"revision": rt, "conflicts": [], "warnings": warnings, "note": "nothing to merge"}
        rid = self._write_rev([rt, rs], merged, f"merge {source} into {target}", {"merge_base": base})
        self.db.execute("UPDATE refs SET rev=? WHERE name=?", (rid, target))
        if self._head == "branch:" + target:
            self._work = copy.deepcopy(merged)
        self._save_work()
        return {"revision": rid, "conflicts": [], "warnings": warnings}

    def fingerprint(self, ref=None) -> str:
        return _hash(self._tree(ref))

    # ------------------------------------------------------------------ consistency checking
    def check(self, ref=None) -> list:
        return self._check_view(self._view(ref))

    def _check_tree(self, tree):
        fp = _hash(tree)
        if fp not in self._views:
            self._views[fp] = View({k: self._obj(h) for k, h in tree["u"].items()},
                                   {k: self._obj(h) for k, h in tree["o"].items()})
        return self._check_view(self._views[fp])

    def _check_view(self, v) -> list:
        import checks
        return checks.run(v)

    # ------------------------------------------------------------------ measurements
    def stats(self, ref=None) -> dict:
        v = self._view(ref)
        tot = dict(structure=0, literal=0, label=0, gloss=0, note=0, prose_atom=0, caveat_text=0)
        kinds, forms, touched = {}, {}, 0
        atoms = prose = opaque = 0
        for u in v.units.values():
            kinds[u["kind"]] = kinds.get(u["kind"], 0) + 1
            if u["kind"] == "constraint":
                forms[u["form"]] = forms.get(u["form"], 0) + 1
            a = schema.account(u)
            for k_, val in a.items():
                tot[k_] += val
            if u["kind"] != "caveat" and (a["note"] or a["prose_atom"]):
                touched += 1
            for where, e in schema.unit_exprs(u):
                opaque += len(xl.opaque_functions(e))
                if schema.is_boolean_field(u["kind"], where):
                    atoms += len(xl.conjuncts(e))
                    prose += len(xl.prose_atoms(e))
        esc = sum(tot[c] for c in schema.ESCAPE_CLASSES)
        allc = esc + tot["structure"] + tot["literal"]
        beh = sum(n for k_, n in kinds.items() if k_ != "caveat")
        return {"units": len(v.units), "observations": len(v.obs), "by_kind": kinds, "constraint_forms": forms,
                "chars": tot, "escape_share_chars": round(esc / allc, 4) if allc else 0,
                "escape_share_chars_excl_labels": round((esc - tot["label"]) / (allc - tot["label"]), 4) if allc else 0,
                "escape_share_chars_behavioral_only": round(
                    (tot["note"] + tot["prose_atom"] + tot["gloss"]) /
                    max(1, tot["note"] + tot["prose_atom"] + tot["gloss"] + tot["structure"] + tot["literal"]), 4),
                "behavioral_units": beh, "behavioral_units_with_note_or_prose_atom": touched,
                "share_behavioral_units_with_escape": round(touched / beh, 4) if beh else 0,
                "caveat_units": kinds.get("caveat", 0),
                "condition_atoms": atoms, "prose_atoms": prose, "opaque_function_calls": opaque}
