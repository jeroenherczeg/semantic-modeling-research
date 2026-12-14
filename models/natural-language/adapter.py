"""Natural-language model (candidate B1): versioned prose units + lightly typed links.

Stdlib + sqlite3 only. No LLM, no embeddings: everything here is deterministic
code over stored text. See DESIGN.md for the representation and its limits.
"""
from __future__ import annotations

import difflib
import hashlib
import json
import math
import os
import re
import sqlite3
from collections import Counter, defaultdict

# --------------------------------------------------------------------------
# vocabulary (the only "schema" this model has)
# --------------------------------------------------------------------------
KINDS = ("assertion", "question", "caveat", "conflict", "scenario")
PRIMARY_KINDS = ("assertion", "question")
EPISTEMIC = ("explicit", "inferred", "unknown")
INTENT = ("intended", "observed", "unclear")
MODALITY = ("must", "must-not", "may", "only-if", "at-most", "at-least", "at-most-once",
            "eventually", "not-guaranteed", "is-defined-as", "unknown")
# link relations; free-form relations are accepted but treated as weak
STRONG_RELS = ("about", "verifies", "exception-of", "depends-on", "refines", "contrasts-with",
               "together-imply", "same-term", "questions", "involves")
WEAK_RELS = ("see-also",)
FAMILY_RELS = ("about", "verifies")          # satellite -> primary
SEMANTIC_FIELDS = ("text", "modality", "epistemic", "intent")

TAG_OPEN, TAG_CLOSE = "[#", "]"


def canonical(obj) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def sha(text: str, n: int = 64) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:n]


def text_pin(text: str) -> str:
    """Hash of a unit's prose, whitespace-normalised. Links store it to detect staleness."""
    return sha(" ".join((text or "").split()), 12)


# --------------------------------------------------------------------------
# text utilities
# --------------------------------------------------------------------------
STOP = set("""a an the and or of to in on at by for from with without into onto as is are was were be been being
it its this that these those there here then than so such if when while which who whom whose what why how
do does did done has have had having can could will would shall should may might must not no nor
i you he she we they them their our your his her my me us also both each any all some only just very
about above after again against before below between during further out over under up down off own same too
s t d ll re ve m o e g ie eg cf vs etc via per
happen happens tell say says said give gives given get gets make makes made exactly actually""".split())
# words kept out of STOP on purpose: none of the modality words are searched, but
# negation is analysed separately on the raw sentence (see NEG_RE).

NEG_RE = re.compile(r"\b(not|no|never|cannot|can't|won't|doesn't|don't|isn't|aren't|without|neither|nor|none|"
                    r"nothing|non|un\w{4,})\b", re.I)
NEG_WORDS = {"not", "no", "never", "cannot", "without", "neither", "nor", "none", "nothing", "non"}
MODAL_GROUPS = {
    "must": {"must", "shall", "always", "required", "requires", "require"},
    "may": {"may", "optional", "optionally", "can", "allowed"},
    "must-not": {"never", "cannot", "forbidden", "prohibited"},
}
ANTONYMS = [("enabled", "disabled"), ("allowed", "rejected"), ("allowed", "refused"), ("allowed", "denied"),
            ("accepted", "rejected"), ("succeeds", "fails"), ("success", "failure"), ("before", "after"),
            ("retryable", "non-retryable"), ("synchronous", "asynchronous"), ("synchronously", "asynchronously"),
            ("increases", "decreases"), ("kept", "deleted"), ("kept", "removed"), ("included", "excluded"),
            ("includes", "excludes"), ("more", "fewer"), ("more", "less"), ("most", "least"),
            ("first", "last"), ("oldest", "newest"), ("with", "without"), ("always", "never"),
            ("same", "different"), ("present", "absent"), ("all", "none"), ("any", "no"),
            ("visible", "hidden"), ("required", "optional"), ("positive", "negative"),
            ("greater", "less"), ("higher", "lower"), ("raised", "lowered"), ("adds", "subtracts"),
            ("durable", "volatile"), ("persisted", "discarded"), ("owner", "partner")]
_ANT = defaultdict(set)
for _a, _b in ANTONYMS:
    _ANT[_a].add(_b)
    _ANT[_b].add(_a)

UNIT_NORM = {"s": "second", "sec": "second", "secs": "second", "seconds": "second", "second": "second",
             "ms": "millisecond", "min": "minute", "mins": "minute", "minutes": "minute", "minute": "minute",
             "h": "hour", "hr": "hour", "hours": "hour", "hour": "hour", "days": "day", "day": "day",
             "months": "month", "month": "month", "years": "year", "year": "year", "bytes": "byte"}

_CAMEL = re.compile(r"([a-z0-9])([A-Z])")
_IDENT = re.compile(r"[A-Za-z0-9]+(?:[-_.][A-Za-z0-9]+)+|[A-Za-z]+[A-Z][A-Za-z0-9]*")
_WORD = re.compile(r"[A-Za-z]+|\d+")
_SUFFIXES = ("ations", "ation", "ating", "ated", "ates", "ate", "ions", "ion", "ing", "ed", "ly")


def stem(w: str) -> str:
    """Tiny suffix stripper (not Porter). Only has to be consistent between query and store."""
    w = w.lower()
    if len(w) <= 3 or w.isdigit():
        return w
    if w.endswith("ies") and len(w) > 4:
        w = w[:-3] + "y"
    elif w.endswith("sses"):
        w = w[:-2]
    elif w.endswith(("ches", "shes", "xes", "zes")):
        w = w[:-2]
    elif w.endswith("s") and not w.endswith(("ss", "us", "is")):
        w = w[:-1]
    for suf in _SUFFIXES:
        if w.endswith(suf) and len(w) - len(suf) >= 4:
            w = w[: -len(suf)]
            break
    if len(w) > 4 and w[-1] in "ey":
        w = w[:-1]
    if len(w) > 4 and w[-1] == w[-2] and w[-1] not in "aeiouls":
        w = w[:-1]
    return w


def tokens(text: str, keep_stop: bool = False) -> list[str]:
    """Stemmed content tokens. Identifiers (camelCase, a-b, a_b, a.b) also yield a joined compound
    token so that `requestOTP`, `request-otp` and `request otp` can meet."""
    out = []
    text = text or ""
    for ident in _IDENT.findall(text):
        joined = re.sub(r"[-_.]", "", ident).lower()
        if 4 < len(joined) <= 40 and not joined.isdigit():
            out.append("=" + joined)
    for w in _WORD.findall(_CAMEL.sub(r"\1 \2", text)):
        lw = w.lower()
        if not keep_stop and lw in STOP:
            continue
        out.append(stem(lw))
    return out


_ABBR = re.compile(r"\b(e\.g|i\.e|cf|vs|etc|approx|resp|no)\.$", re.I)
_SPLIT = re.compile(r"(?<=[.!?])[\"')\]]*\s+(?=[A-Z0-9(\[\"'`])|\n+")


def split_segments(text: str) -> list[str]:
    """Sentence segments that concatenate back to exactly `text` (trailing whitespace kept)."""
    text = text or ""
    segs, start = [], 0
    for m in _SPLIT.finditer(text):
        head = text[start:m.start()]
        if "\n" not in m.group(0) and (_ABBR.search(head) or re.search(r"\(\w\)$|^\s*\(?\d+[.)]?$", head)):
            continue
        segs.append(text[start:m.end()])
        start = m.end()
    if start < len(text):
        segs.append(text[start:])
    return segs


def sentences(text: str) -> list[str]:
    return [s.strip() for s in split_segments(text) if s.strip()]


_NUM = re.compile(r"(?<![\w.])(\d+(?:[.,]\d+)*)(?:\s*-?\s*([A-Za-z]+))?")


def quantities(sentence: str) -> dict[str, set[str]]:
    """Numbers keyed by the word that follows ("5 attempts" -> attempt:{5}) and by the content word
    that precedes ("default 10" -> <default:{10}). Deliberately shallow."""
    out = defaultdict(set)
    for m in _NUM.finditer(sentence):
        val = m.group(1).replace(",", "")
        nxt = (m.group(2) or "").lower()
        if nxt and nxt not in STOP or nxt in UNIT_NORM:
            out[UNIT_NORM.get(nxt, stem(nxt))].add(val)
        prev = re.findall(r"[A-Za-z]+", sentence[: m.start()])
        prev = [p.lower() for p in prev[-3:] if p.lower() not in STOP]
        if prev:
            out["<" + stem(prev[-1])].add(val)
    return out


def modality_markers(text: str) -> list[str]:
    """Controlled-vocabulary markers found lexically in prose (derived, never stored)."""
    t = " " + " ".join((text or "").lower().split()) + " "
    found = []
    pats = [("must-not", r"\b(must not|must never|never|cannot|can not|is not allowed|not allowed|does not|do not|is not|are not|no longer|without)\b"),
            ("must", r"\b(must|shall|always|is required|requires|required)\b(?! not)"),
            ("may", r"\b(may|can|optional|optionally|is allowed)\b(?! not)"),
            ("only-if", r"\b(only if|only when|only while|unless|if|when|whenever|provided that|otherwise)\b"),
            ("at-most", r"\b(at most|no more than|up to|maximum|capped|cap|limit|<=|not more than)\b|<="),
            ("at-least", r"\b(at least|no fewer than|minimum|not less than)\b|>="),
            ("at-most-once", r"\b(at most once|only once|single-use|exactly once|exactly one|deduplicated|idempotent)\b"),
            ("eventually", r"\b(eventually|asynchronous|asynchronously|in the background|afterwards|later|after \w+ (seconds|minutes|hours|days)|nightly|hourly|expires?|expired|timeout|times out)\b"),
            ("not-guaranteed", r"\b(not guaranteed|no guarantee|not durable|best-effort|might be lost|may be lost|is not checked|no check|not re-validated|not exactly-once)\b"),
            ("is-defined-as", r"(\bis defined as\b|\bmeans\b| = |\bis the sum\b|\bis derived\b)"),
            ("unknown", r"\b(open question|unknown|could not establish|could not be established|not established|i could not)\b")]
    for name, pat in pats:
        if re.search(pat, t):
            found.append(name)
    return found


# --------------------------------------------------------------------------
# per-revision derived index (rebuilt from stored units; cached by fingerprint)
# --------------------------------------------------------------------------
FIELD_WEIGHTS = {"title": 3.0, "text": 2.0, "notes": 1.0, "evidence": 0.5, "modeling_note": 0.3, "satellite": 1.0}
K1, B = 1.2, 0.75


def unit_bag(u: dict, w_sat: float = 0.0) -> Counter:
    bag = Counter()

    def add(text, w):
        for t in tokens(text):
            bag[t] += w
    add(u.get("title", ""), FIELD_WEIGHTS["title"])
    add(u.get("text", ""), FIELD_WEIGHTS["text"])
    for n in u.get("notes", []) or []:
        add(n, FIELD_WEIGHTS["notes"])
    add(u.get("modeling_note", ""), FIELD_WEIGHTS["modeling_note"])
    for e in u.get("evidence", []) or []:
        add(" ".join(str(e.get(k, "")) for k in ("quote", "test_id", "path")), FIELD_WEIGHTS["evidence"])
    return bag


class Index:
    def __init__(self, units: dict[str, dict]):
        self.units = units
        self.inbound = defaultdict(list)
        for uid, u in units.items():
            for ln in u.get("links", []) or []:
                self.inbound[ln.get("to")].append((uid, ln))
        # families: a primary unit plus the caveats/conflicts/scenarios attached to it
        self.family_of = {}
        for uid, u in units.items():
            root = uid
            if u.get("kind") not in PRIMARY_KINDS:
                for ln in u.get("links", []) or []:
                    if ln.get("rel") in FAMILY_RELS and ln.get("to") in units:
                        root = ln["to"]
                        break
            self.family_of[uid] = root
        self.members = defaultdict(list)
        for uid in sorted(units):
            self.members[self.family_of[uid]].append(uid)
        self.bags = {uid: unit_bag(u) for uid, u in units.items()}
        self.fam_bags = {}
        for root, mem in self.members.items():
            bag = Counter()
            for uid in mem:
                w = 1.0 if uid == root else FIELD_WEIGHTS["satellite"] / FIELD_WEIGHTS["text"]
                for t, c in self.bags[uid].items():
                    bag[t] += c * w
            self.fam_bags[root] = bag
        self.df = Counter()
        for bag in self.fam_bags.values():
            self.df.update(bag.keys())
        self.n = max(1, len(self.fam_bags))
        self.avg_len = (sum(sum(b.values()) for b in self.fam_bags.values()) / self.n) or 1.0
        self.unit_avg_len = (sum(sum(b.values()) for b in self.bags.values()) / max(1, len(self.bags))) or 1.0
        self.sents = {uid: sentences(u.get("text", "")) for uid, u in units.items()}
        self._stok = {}
        self._last_sym = 0.0

    def idf(self, t: str) -> float:
        return math.log(1 + (self.n - self.df.get(t, 0) + 0.5) / (self.df.get(t, 0) + 0.5))

    def bm25(self, q: list[str], bag: Counter, avg: float) -> float:
        dl = sum(bag.values())
        s = 0.0
        for t in q:
            tf = bag.get(t, 0)
            if tf:
                s += self.idf(t) * tf * (K1 + 1) / (tf + K1 * (1 - B + B * dl / avg))
        return s

    def sent_tokens(self, s: str) -> frozenset:
        c = self._stok.get(s)
        if c is None:
            c = self._stok[s] = frozenset(t for t in tokens(s) if not t.isdigit() and not t.startswith("="))
        return c

    def sent_sim(self, a: str, b: str):
        """IDF-weighted containment of the shorter sentence's content stems in the other."""
        ta, tb = self.sent_tokens(a), self.sent_tokens(b)
        shared = ta & tb
        if len(shared) < 3:
            return 0.0, shared
        wa = sum(self.idf(t) for t in ta)
        wb = sum(self.idf(t) for t in tb)
        ws = sum(self.idf(t) for t in shared)
        self._last_sym = ws / max(1e-9, max(wa, wb))     # symmetric variant, used for near-duplicates
        return ws / max(1e-9, min(wa, wb)), shared


# thresholds, tuned on this dataset only (see DESIGN.md "Measurements")
SIM_NUMBER = 0.60      # sentence similarity needed before two different numbers are compared
SIM_NUMBER_PREV = 0.80 # ... when the number is keyed only by the word BEFORE it ("default 10", "returns 404")
SIM_POLARITY = 0.72    # ... before a negation / antonym / modal difference is reported
SIM_FLIP_SYM = 0.55    # symmetric similarity needed before "X is negated in one, not in the other" is reported
SIM_DUPLICATE = 0.85   # symmetric similarity above which two sentences count as near-duplicates
ABSTAIN_COVERAGE = 0.25  # lexical-only mode: return nothing if the best family covers less of the query's IDF mass
DENSE_ABSTAIN = 0.65     # hybrid mode: return nothing if the best cosine similarity is below this


def raw_words(s: str) -> list[str]:
    return [w.lower() for w in re.findall(r"[A-Za-z]+(?:-[A-Za-z]+)*|\d+(?:\.\d+)?", s)]


_NEG_TOK = NEG_WORDS | {"can't", "won't", "doesn't", "don't", "isn't", "aren't"}


def _negated_shared_word(wa: list, wb: list, shared) -> str | None:
    """A content word that both sentences share and that directly follows a negation in `wa`
    ("is not allowed", "never block") while `wb` uses it with no negation in front."""
    def negated(words):
        out = set()
        for i, w in enumerate(words):
            if w in _NEG_TOK:
                for nxt in words[i + 1:i + 4]:
                    if nxt not in STOP and nxt not in _NEG_TOK:
                        out.add(stem(nxt))
                        break
        return out
    na, nb = negated(wa), negated(wb)
    sb = {stem(w) for w in wb}
    for w in sorted(na - nb):
        if w in shared and w in sb:
            return w
    return None


def compare_sentences(ix: Index, a: str, b: str) -> list[tuple[str, str]]:
    """Lexical incompatibility signals between two sentences. Returns [(kind, reason)]."""
    sim, shared = ix.sent_sim(a, b)
    if sim < SIM_NUMBER:
        return []
    sym = ix._last_sym
    out = []
    qa, qb = quantities(a), quantities(b)
    for key in sorted(set(qa) & set(qb)):
        if key.startswith("<") and sim < SIM_NUMBER_PREV:
            continue
        if qa[key] and qb[key] and not (qa[key] & qb[key]):
            # the word the number hangs on must itself be shared context
            label = key.lstrip("<")
            out.append(("number-mismatch", f"similar sentences (sim {sim:.2f}) give different values for "
                        f"'{label}': {sorted(qa[key])} vs {sorted(qb[key])}"))
            break
    if sim >= SIM_POLARITY:
        wa, wb = raw_words(a), raw_words(b)
        only_a = list((Counter(wa) - Counter(wb)).elements())
        only_b = list((Counter(wb) - Counter(wa)).elements())
        na = bool(NEG_RE.search(" ".join(only_a))) or bool(set(only_a) & NEG_WORDS)
        nb = bool(NEG_RE.search(" ".join(only_b))) or bool(set(only_b) & NEG_WORDS)
        small = len(only_a) + len(only_b) <= max(6, (len(wa) + len(wb)) // 5)
        flipped = None
        if sym >= SIM_FLIP_SYM:     # both sentences must be about equally long and alike, not one inside the other
            flipped = _negated_shared_word(wa, wb, shared) or _negated_shared_word(wb, wa, shared)
        if na != nb and small:
            out.append(("polarity-mismatch", f"near-identical sentences (sim {sim:.2f}) differ by a negation: "
                        f"only-in-first {only_a[:6]} / only-in-second {only_b[:6]}"))
        elif flipped:
            out.append(("polarity-mismatch", f"similar sentences (sim {sim:.2f}): '{flipped}' is negated in one "
                        f"and not in the other"))
        else:
            hit = None
            for w in only_a:
                for x in _ANT.get(w, ()):
                    if x in only_b:
                        hit = (w, x)
            if hit and small:
                out.append(("antonym-mismatch", f"near-identical sentences (sim {sim:.2f}) differ by "
                            f"'{hit[0]}' vs '{hit[1]}'"))
            else:
                ma = {g for g, ws in MODAL_GROUPS.items() if set(only_a) & ws}
                mb = {g for g, ws in MODAL_GROUPS.items() if set(only_b) & ws}
                if ma and mb and ma != mb and small:
                    out.append(("modality-mismatch", f"near-identical sentences (sim {sim:.2f}) use different "
                                f"modal words: {sorted(ma)} vs {sorted(mb)}"))
        if not out and sym >= SIM_DUPLICATE and len(shared) >= 6:
            out.append(("near-duplicate", f"sentences are near-duplicates (sim {sim:.2f})"))
    return out


# --------------------------------------------------------------------------
# the model
# --------------------------------------------------------------------------
class ModelError(Exception):
    pass


class Model:
    def __init__(self, workdir: str, embeddings: bool | None = None):
        """`embeddings` (default on; env NL_EMBEDDINGS=0 or embeddings=False turns it off) adds a dense
        ranker (bge-small) fused with BM25 by reciprocal rank and used for abstention. It is a derived
        cache over the stored prose; if the encoder cannot be loaded the model silently stays lexical."""
        os.makedirs(workdir, exist_ok=True)
        self.workdir = workdir
        self.embeddings = (os.environ.get("NL_EMBEDDINGS", "1") != "0") if embeddings is None else bool(embeddings)
        self._encoder = None
        self.db = sqlite3.connect(os.path.join(workdir, "store.sqlite"))
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS blobs(hash TEXT PRIMARY KEY, body TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS revisions(id TEXT PRIMARY KEY, seq INTEGER, parents TEXT, tree TEXT,
                                                 message TEXT, meta TEXT);
            CREATE TABLE IF NOT EXISTS branches(name TEXT PRIMARY KEY, rev TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS working(branch TEXT, unit_id TEXT, hash TEXT, PRIMARY KEY(branch, unit_id));
            CREATE TABLE IF NOT EXISTS state(key TEXT PRIMARY KEY, value TEXT);
            CREATE TABLE IF NOT EXISTS vectors(hash TEXT PRIMARY KEY, vec BLOB);
        """)
        self._ix_cache: dict[str, Index] = {}
        if not self.db.execute("SELECT 1 FROM branches WHERE name='main'").fetchone():
            root = self._write_revision({}, [], "root (empty store)", None)
            self.db.execute("INSERT INTO branches VALUES('main', ?)", (root,))
            self.db.execute("INSERT OR REPLACE INTO state VALUES('head', ?)", (canonical(["branch", "main"]),))
            self.db.commit()

    # ---------------------------------------------------------------- storage primitives
    def _put(self, unit: dict) -> str:
        body = canonical(unit)
        h = sha(body)
        self.db.execute("INSERT OR IGNORE INTO blobs VALUES(?,?)", (h, body))
        return h

    def _blob(self, h: str) -> dict:
        row = self.db.execute("SELECT body FROM blobs WHERE hash=?", (h,)).fetchone()
        return json.loads(row[0])

    def _write_revision(self, tree: dict, parents: list, message: str, meta) -> str:
        tree_c = canonical(tree)
        rid = sha(canonical({"tree": sha(tree_c), "parents": parents, "message": message, "meta": meta}), 20)
        seq = self.db.execute("SELECT COALESCE(MAX(seq),0)+1 FROM revisions").fetchone()[0]
        self.db.execute("INSERT OR IGNORE INTO revisions VALUES(?,?,?,?,?,?)",
                        (rid, seq, canonical(parents), tree_c, message, canonical(meta)))
        return rid

    def _head(self):
        return json.loads(self.db.execute("SELECT value FROM state WHERE key='head'").fetchone()[0])

    def _branch_rev(self, name: str):
        row = self.db.execute("SELECT rev FROM branches WHERE name=?", (name,)).fetchone()
        return row[0] if row else None

    def _resolve(self, ref: str) -> str:
        """branch name | revision id | unique revision-id prefix -> revision id"""
        rev = self._branch_rev(ref)
        if rev:
            return rev
        if self.db.execute("SELECT 1 FROM revisions WHERE id=?", (ref,)).fetchone():
            return ref
        rows = self.db.execute("SELECT id FROM revisions WHERE id LIKE ?", (ref + "%",)).fetchall() if len(ref) >= 6 else []
        if len(rows) == 1:
            return rows[0][0]
        raise ModelError(f"unknown ref: {ref!r}")

    def _rev_tree(self, rev: str) -> dict:
        return json.loads(self.db.execute("SELECT tree FROM revisions WHERE id=?", (rev,)).fetchone()[0])

    def _parents(self, rev: str) -> list:
        return json.loads(self.db.execute("SELECT parents FROM revisions WHERE id=?", (rev,)).fetchone()[0])

    def _tree(self, ref=None) -> dict:
        """unit id -> blob hash. ref=None is the checked-out state INCLUDING uncommitted changes."""
        if ref is not None:
            return self._rev_tree(self._resolve(ref))
        kind, val = self._head()
        if kind == "rev":
            return self._rev_tree(val)
        tree = self._rev_tree(self._branch_rev(val))
        for uid, h in self.db.execute("SELECT unit_id, hash FROM working WHERE branch=?", (val,)):
            if h is None:
                tree.pop(uid, None)
            else:
                tree[uid] = h
        return tree

    def _index(self, ref=None) -> Index:
        tree = self._tree(ref)
        fp = sha(canonical(tree))
        if fp not in self._ix_cache:
            if len(self._ix_cache) > 12:
                self._ix_cache.pop(next(iter(self._ix_cache)))
            self._ix_cache[fp] = Index({uid: self._blob(h) for uid, h in tree.items()})
        return self._ix_cache[fp]

    def _current_branch(self) -> str:
        kind, val = self._head()
        if kind != "branch":
            raise ModelError("detached at a revision: check out a branch before changing anything")
        return val

    def _stage(self, uid: str, unit: dict | None):
        br = self._current_branch()
        h = self._put(unit) if unit is not None else None
        self.db.execute("INSERT OR REPLACE INTO working VALUES(?,?,?)", (br, uid, h))

    # ---------------------------------------------------------------- unit validation
    @staticmethod
    def _normalise(unit: dict) -> dict:
        u = dict(unit)
        if not u.get("id") or not isinstance(u["id"], str):
            raise ModelError("unit needs a string id")
        if u.get("kind") not in KINDS:
            raise ModelError(f"{u['id']}: kind must be one of {KINDS}")
        if not (u.get("text") or "").strip():
            raise ModelError(f"{u['id']}: text (the prose) is required")
        u.setdefault("title", "")
        for f in ("modality", "obs", "links", "notes", "evidence"):
            u[f] = list(u.get(f) or [])
        u["links"] = [dict(ln) for ln in u["links"]]
        for ln in u["links"]:
            if not ln.get("rel") or not ln.get("to"):
                raise ModelError(f"{u['id']}: every link needs rel and to")
            ln.setdefault("why", "")
        return u

    def _pin_links(self, unit: dict, lookup, force: bool = False) -> dict:
        for ln in unit["links"]:
            if force or not ln.get("pin"):
                target = lookup(ln["to"])
                if target is not None:
                    ln["pin"] = text_pin(target.get("text", ""))
        return unit

    # ---------------------------------------------------------------- load
    def load(self, encoded_path: str) -> str:
        """Ingest a JSONL file of units (one JSON object per line) on the current branch and commit."""
        units = []
        with open(encoded_path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("//"):
                    units.append(self._normalise(json.loads(line)))
        incoming = {u["id"]: u for u in units}
        if len(incoming) != len(units):
            raise ModelError("duplicate unit ids in file")
        existing = self._index().units

        def lookup(uid):
            return incoming.get(uid) or existing.get(uid)
        for u in units:
            self._stage(u["id"], self._pin_links(u, lookup))
        return self.commit(f"load {os.path.basename(encoded_path)} ({len(units)} units)")

    # ---------------------------------------------------------------- exact access
    def unit_ids(self, ref=None) -> list[str]:
        return sorted(self._tree(ref))

    def get(self, unit_id: str, ref=None) -> dict:
        """Stored content verbatim, plus `_derived` (computed, never stored): sentence split, lexical
        modality markers, and the caveats/conflicts/scenarios attached to this unit."""
        ix = self._index(ref)
        if unit_id not in ix.units:
            raise KeyError(unit_id)
        u = json.loads(canonical(ix.units[unit_id]))
        attached = []
        for src, ln in ix.inbound.get(unit_id, []):
            if ln["rel"] in FAMILY_RELS:
                s = ix.units[src]
                attached.append({"unit_id": src, "kind": s["kind"], "rel": ln["rel"], "text": s["text"],
                                 "stale": ln.get("pin") != text_pin(u["text"])})
        u["_derived"] = {"sentences": ix.sents[unit_id], "modality_markers": modality_markers(u["text"]),
                         "attached": sorted(attached, key=lambda a: a["unit_id"])}
        return u

    def units_for_observation(self, obs_id: str, ref=None) -> list[str]:
        ix = self._index(ref)
        return sorted(uid for uid, u in ix.units.items() if obs_id in u.get("obs", []))

    def observations_for_unit(self, unit_id: str, ref=None) -> list[str]:
        return list(self._index(ref).units[unit_id].get("obs", []))

    def provenance(self, unit_id: str, ref=None) -> list[dict]:
        """Evidence of the unit. Caveats, conflicts and scenarios carry none of their own: they return the
        evidence of the unit they are about, each entry marked `inherited_from`."""
        ix = self._index(ref)
        u = ix.units[unit_id]
        out = [dict(e) for e in u.get("evidence", [])]
        if not out:
            for ln in u.get("links", []):
                if ln["rel"] in FAMILY_RELS and ln["to"] in ix.units:
                    for e in ix.units[ln["to"]].get("evidence", []):
                        out.append({**e, "inherited_from": ln["to"]})
        return out

    # ---------------------------------------------------------------- retrieval
    def search(self, query: str, k: int = 10, ref=None) -> list[str]:
        return [r["unit_id"] for r in self.search_scored(query, k, ref)]

    def search_scored(self, query: str, k: int = 10, ref=None, abstain: bool = True) -> list[dict]:
        """BM25 over families (primary unit + attached caveats/conflicts/scenarios), fused with a dense
        ranking when embeddings are available. Returns [] (abstains) when nothing is close enough:
        DENSE_ABSTAIN in hybrid mode, ABSTAIN_COVERAGE in lexical-only mode."""
        ix = self._index(ref)
        q = list(dict.fromkeys(tokens(query)))
        if not q or not ix.units:
            return []
        scored = []
        for root, bag in ix.fam_bags.items():
            s = ix.bm25(q, bag, ix.avg_len)
            if s > 0:
                scored.append((s, root))
        scored.sort(key=lambda x: (-x[0], x[1]))
        if not scored:
            return []
        qmass = sum(ix.idf(t) for t in q)
        top_bag = ix.fam_bags[scored[0][1]]
        coverage = sum(ix.idf(t) for t in q if t in top_bag) / max(1e-9, qmass)
        fused = self._fuse_dense(ix, query, scored) if self.embeddings else None
        if fused is not None:
            scored, top_sim = fused
            if abstain and top_sim < DENSE_ABSTAIN:
                return []
        elif abstain and coverage < ABSTAIN_COVERAGE:
            return []
        out = []
        for s, root in scored:
            if len(out) >= k:
                break
            own = ix.bm25(q, ix.bags[root], ix.unit_avg_len)
            out.append({"unit_id": root, "score": round(s, 4), "coverage": round(coverage, 3)})
            best = max(((ix.bm25(q, ix.bags[m], ix.unit_avg_len), m) for m in ix.members[root] if m != root),
                       default=None)
            if best and best[0] > own and len(out) < k:   # the match is mostly in a caveat/conflict/scenario
                out.append({"unit_id": best[1], "score": round(s, 4), "coverage": round(coverage, 3)})
        return out

    # optional dense ranker (derived cache only; the stored representation stays text)
    def _dense(self, texts: list[str], is_query: bool = False):
        import numpy as np
        if self._encoder is None:
            os.environ.setdefault("HF_HUB_OFFLINE", "1")
            from sentence_transformers import SentenceTransformer
            self._encoder = SentenceTransformer("BAAI/bge-small-en-v1.5")
        if is_query:
            texts = ["Represent this sentence for searching relevant passages: " + t for t in texts]
            return self._encoder.encode(texts, normalize_embeddings=True, show_progress_bar=False)
        out, todo = {}, []
        for t in texts:
            row = self.db.execute("SELECT vec FROM vectors WHERE hash=?", (sha(t),)).fetchone()
            if row:
                out[t] = np.frombuffer(row[0], dtype="float32")
            else:
                todo.append(t)
        if todo:
            for t, v in zip(todo, self._encoder.encode(todo, normalize_embeddings=True, show_progress_bar=False)):
                v = v.astype("float32")
                out[t] = v
                self.db.execute("INSERT OR REPLACE INTO vectors VALUES(?,?)", (sha(t), v.tobytes()))
            self.db.commit()
        return np.stack([out[t] for t in texts])

    def _fuse_dense(self, ix: Index, query: str, scored: list):
        try:
            import numpy as np
            roots = sorted(ix.fam_bags)
            if getattr(ix, "dense", None) is None:
                ix.dense = self._dense([(ix.units[r].get("title", "") + ". " + ix.units[r]["text"]) for r in roots])
            sims = ix.dense @ self._dense([query], is_query=True)[0]
        except Exception:           # model not installed / not cached: stay lexical from now on
            self.embeddings = False
            return None
        dense = [roots[i] for i in np.argsort(-sims)[:50]]
        rr = defaultdict(float)
        for i, (_, root) in enumerate(scored[:50]):
            rr[root] += 1.0 / (60 + i)
        for i, root in enumerate(dense):
            rr[root] += 1.0 / (60 + i)
        return sorted(((v, r) for r, v in rr.items()), key=lambda x: (-x[0], x[1])), float(sims.max())

    def related(self, unit_id: str, k: int = 10, ref=None) -> list[dict]:
        """Explicit links first (outgoing, then incoming), then units of the same observation, then
        lexical neighbours (relation 'lexically-similar', with the shared rare terms as `why`)."""
        ix = self._index(ref)
        u = ix.units[unit_id]
        out, seen = [], {unit_id}

        def add(uid, relation, why):
            if uid not in ix.units or uid == unit_id:
                return
            if uid in seen:             # already related another way: keep one entry, list every relation
                for o in out:
                    if o["unit_id"] == uid and relation not in o["relation"].split("; ") and relation != "same-observation":
                        o["relation"] += "; " + relation
                        if why and why not in o["why"]:
                            o["why"] += " | " + why
                return
            seen.add(uid)
            out.append({"unit_id": uid, "relation": relation, "why": why})
        for ln in u.get("links", []):
            stale = "" if ln.get("pin") == text_pin(ix.units.get(ln["to"], {}).get("text", "")) else " [target text changed since this link was written]"
            add(ln["to"], ln["rel"], (ln.get("why") or "") + stale)
        for src, ln in sorted(ix.inbound.get(unit_id, []), key=lambda x: x[0]):
            add(src, "inverse:" + ln["rel"], ln.get("why") or "")
        for obs in u.get("obs", []):
            for uid in sorted(ix.units):
                if obs in ix.units[uid].get("obs", []):
                    add(uid, "same-observation", obs)
        if len(out) < k:
            q = [t for t, _ in sorted(ix.bags[unit_id].items(), key=lambda x: -x[1] * ix.idf(x[0]))[:25]]
            cand = []
            for uid, bag in ix.bags.items():
                if uid in seen:
                    continue
                s = ix.bm25(q, bag, ix.unit_avg_len)
                if s > 0:
                    cand.append((s, uid))
            cand.sort(key=lambda x: (-x[0], x[1]))
            for s, uid in cand[: k - len(out)]:
                shared = sorted((t for t in q if t in ix.bags[uid]), key=lambda t: -ix.idf(t))[:5]
                add(uid, "lexically-similar", "shared terms: " + ", ".join(t.lstrip("=") for t in shared))
        return out[:k]

    # ---------------------------------------------------------------- projection
    def render(self, unit_ids: list[str], view: str, ref=None) -> str:
        """Deterministic rendering. Every content line ends with the id(s) of the unit it was copied from.
        Only stored text and fixed labels are emitted. Caveats and source conflicts attached to a requested
        unit are always included (an assertion is never shown without its recorded doubt)."""
        ix = self._index(ref)
        missing = [u for u in unit_ids if u not in ix.units]
        if missing:
            raise KeyError(missing)
        roots = list(dict.fromkeys(ix.family_of[u] if ix.family_of[u] in ix.units else u for u in unit_ids))
        if view == "spec":
            return _render_spec(ix, roots)
        if view == "scenarios":
            return _render_scenarios(ix, roots)
        if view == "agent_context":
            return _render_agent(ix, roots)
        raise ModelError("view must be spec | scenarios | agent_context")

    # ---------------------------------------------------------------- versioning
    def current(self) -> str:
        kind, val = self._head()
        return val if kind == "rev" else self._branch_rev(val)

    def current_branch(self):
        kind, val = self._head()
        return val if kind == "branch" else None

    def branch(self, name: str, from_ref: str = "main") -> None:
        if self._branch_rev(name):
            raise ModelError(f"branch exists: {name}")
        self.db.execute("INSERT INTO branches VALUES(?,?)", (name, self._resolve(from_ref)))
        self.db.commit()

    def checkout(self, ref: str) -> None:
        if self._branch_rev(ref):
            head = ["branch", ref]
        else:
            head = ["rev", self._resolve(ref)]
        self.db.execute("INSERT OR REPLACE INTO state VALUES('head', ?)", (canonical(head),))
        self.db.commit()

    def apply(self, change: dict) -> list[str]:
        """Model-native change on the current branch (uncommitted until commit()).

        {"op":"add","unit":{...}}
        {"op":"modify","id":U,"set":{field:value,...},"add_links":[...],"remove_links":[{"rel","to"}],"repin":bool}
        {"op":"remove","id":U,"cascade":bool}
        {"op":"repin","id":U}                      # "I re-read the targets of U's links; U still holds"
        {"ops":[...]}                              # batch
        `"observation": OBS` may replace "id": modify -> that observation's primary unit,
        remove -> every unit of the observation.
        """
        if "ops" in change:
            out = []
            for c in change["ops"]:
                out += [x for x in self.apply(c) if x not in out]
            return out
        self._current_branch()
        ix = self._index()
        op = change.get("op")

        def lookup(uid):
            return ix.units.get(uid)

        def target():
            if change.get("id"):
                if change["id"] not in ix.units:
                    raise KeyError(change["id"])
                return change["id"]
            obs = change.get("observation")
            prim = [uid for uid in sorted(ix.units) if obs in ix.units[uid].get("obs", [])
                    and ix.units[uid]["kind"] in PRIMARY_KINDS]
            if len(prim) != 1:
                raise ModelError(f"observation {obs!r} has {len(prim)} primary units; name the unit id")
            return prim[0]

        if op == "add":
            u = dict(change["unit"])
            if not u.get("id"):
                base = (u.get("obs") or ["N"])[0]
                letter = {"assertion": "a", "question": "q", "caveat": "u", "conflict": "c", "scenario": "s"}.get(u.get("kind"), "x")
                n = 1
                while f"{base}.{letter}{n}" in ix.units:
                    n += 1
                u["id"] = f"{base}.{letter}{n}" if base != "N" else f"N-{text_pin(u.get('text', ''))}"
            u = self._normalise(u)
            if u["id"] in ix.units:
                raise ModelError(f"unit exists: {u['id']} (use modify)")
            self._stage(u["id"], self._pin_links(u, lambda x: u if x == u["id"] else lookup(x)))
            self.db.commit()
            return [u["id"]]
        if op == "modify":
            uid = target()
            u = json.loads(canonical(ix.units[uid]))
            for f, v in (change.get("set") or {}).items():
                if f in ("id",):
                    raise ModelError("the id of a unit never changes; remove and add instead")
                u[f] = v
            for rl in change.get("remove_links") or []:
                u["links"] = [ln for ln in u["links"] if not (ln["rel"] == rl.get("rel", ln["rel"]) and ln["to"] == rl["to"])]
            for al in change.get("add_links") or []:
                u["links"].append(dict(al))
            u = self._pin_links(self._normalise(u), lookup, force=bool(change.get("repin")))
            self._stage(uid, u)
            self.db.commit()
            return [uid]
        if op == "repin":
            uid = target()
            u = self._pin_links(json.loads(canonical(ix.units[uid])), lookup, force=True)
            self._stage(uid, u)
            self.db.commit()
            return [uid]
        if op == "remove":
            if change.get("id"):
                ids = [target()]
                if change.get("cascade"):
                    ids += [m for m in ix.members.get(ids[0], []) if m != ids[0]]
            else:
                ids = [uid for uid in sorted(ix.units) if change.get("observation") in ix.units[uid].get("obs", [])]
                if not ids:
                    raise KeyError(change.get("observation"))
            for uid in ids:
                self._stage(uid, None)
            self.db.commit()
            return ids
        raise ModelError(f"unknown op: {op!r}")

    def commit(self, message: str, meta: dict | None = None) -> str:
        br = self._current_branch()
        parent = self._branch_rev(br)
        rid = self._write_revision(self._tree(), [parent], message, meta)
        self.db.execute("UPDATE branches SET rev=? WHERE name=?", (rid, br))
        self.db.execute("DELETE FROM working WHERE branch=?", (br,))
        self.db.commit()
        return rid

    def log(self, ref=None) -> list[dict]:
        rev = self._resolve(ref) if ref else self.current()
        out = []
        while rev:
            row = self.db.execute("SELECT parents, message, meta FROM revisions WHERE id=?", (rev,)).fetchone()
            parents = json.loads(row[0])
            out.append({"revision": rev, "parents": parents, "message": row[1], "meta": json.loads(row[2])})
            rev = parents[0] if parents else None
        return out

    def history(self, unit_id: str, ref=None) -> list[dict]:
        """Revisions (first-parent chain, newest first) in which the unit's stored content changed."""
        out, prev = [], None
        for entry in reversed(self.log(ref)):
            h = self._rev_tree(entry["revision"]).get(unit_id)
            if h != prev:
                out.append({"revision": entry["revision"], "message": entry["message"],
                            "state": "absent" if h is None else "present", "content_hash": h})
                prev = h
        return list(reversed(out))

    def fingerprint(self, ref=None) -> str:
        """sha256 over the sorted (unit id, content hash) pairs: equal iff every stored unit is byte-identical."""
        return sha(canonical(sorted(self._tree(ref).items())))

    # ---------------------------------------------------------------- diff
    def diff(self, ref_a: str, ref_b: str) -> list[dict]:
        ta, tb = self._tree(ref_a), self._tree(ref_b)
        ixb = self._index(ref_b)
        out = []
        removed = [uid for uid in ta if uid not in tb]
        for uid in sorted(set(ta) | set(tb)):
            if uid not in ta:
                u = self._blob(tb[uid])
                summary = f"added {u['kind']}: {_clip(u['text'])}"
                best = (0.0, None)
                for r in removed:       # a rewrite stored under a new id looks like remove + add
                    for sa in sentences(self._blob(ta[r])["text"]):
                        for sb in sentences(u["text"]):
                            s = ixb.sent_sim(sa, sb)[0]
                            if s > best[0]:
                                best = (s, r)
                entry = {"unit_id": uid, "kind": "added", "summary": summary}
                if best[0] >= SIM_POLARITY:
                    entry["summary"] += f" (resembles removed unit {best[1]}, sim {best[0]:.2f}: possibly a rewrite)"
                    entry["resembles_removed"] = best[1]
                out.append(entry)
            elif uid not in tb:
                u = self._blob(ta[uid])
                out.append({"unit_id": uid, "kind": "removed", "summary": f"removed {u['kind']}: {_clip(u['text'])}"})
            elif ta[uid] != tb[uid]:
                a, b = self._blob(ta[uid]), self._blob(tb[uid])
                fields, parts = _field_changes(a, b)
                out.append({"unit_id": uid, "kind": "modified", "summary": "; ".join(parts), "fields": fields,
                            "semantic": any(f in SEMANTIC_FIELDS for f in fields)})
        return out

    # ---------------------------------------------------------------- merge
    def _ancestors(self, rev: str) -> dict:
        dist, todo = {rev: 0}, [rev]
        while todo:
            r = todo.pop(0)
            for p in self._parents(r):
                if p not in dist:
                    dist[p] = dist[r] + 1
                    todo.append(p)
        return dist

    def merge_base(self, a: str, b: str):
        da, db_ = self._ancestors(self._resolve(a)), self._ancestors(self._resolve(b))
        common = [(da[r] + db_[r], r) for r in da if r in db_]
        return min(common)[1] if common else None

    def merge(self, source: str, target: str = "main") -> dict:
        """Three-way merge of branch/revision `source` into branch `target`.

        Blocking conflicts (revision stays None, nothing is written):
          same-unit            both sides changed the same sentence / scalar field of one unit differently
          modify-remove        one side removed a unit the other modified
          linked-units-changed two DIFFERENT units joined by a strong link had their prose changed on
                               different sides (or one side's link now points at text the other side rewrote)
          dangling-link        the merged state links to a unit the other side removed
          possible-contradiction  different units changed on different sides contain near-identical sentences
                               that differ in a number, a negation, an antonym or a modal word
        Non-blocking `warnings`: sentence-level auto-merges, lexically similar concurrent changes.
        """
        if not self._branch_rev(target):
            raise ModelError(f"target must be a branch: {target}")
        if self.db.execute("SELECT 1 FROM working WHERE branch=?", (target,)).fetchone():
            raise ModelError(f"branch {target} has uncommitted changes")
        src, tgt = self._resolve(source), self._branch_rev(target)
        base = self.merge_base(src, tgt)
        if base == src:
            return {"revision": tgt, "conflicts": [], "warnings": [], "note": "already merged"}
        if base == tgt:
            self.db.execute("UPDATE branches SET rev=? WHERE name=?", (src, target))
            self.db.commit()
            return {"revision": src, "conflicts": [], "warnings": [], "note": "fast-forward"}
        tb, ts, tt = self._rev_tree(base), self._rev_tree(src), self._rev_tree(tgt)
        conflicts, warnings, merged = [], [], {}
        staged = {}
        for uid in sorted(set(tb) | set(ts) | set(tt)):
            b, s, t = tb.get(uid), ts.get(uid), tt.get(uid)
            if s == t:
                res = s
            elif s == b:
                res = t
            elif t == b:
                res = s
            elif s is None or t is None:
                conflicts.append({"units": [uid], "kind": "modify-remove",
                                  "reason": f"{uid} was removed on one side and modified on the other"})
                res = s or t
            elif b is None:
                conflicts.append({"units": [uid], "kind": "same-unit",
                                  "reason": f"{uid} was added on both sides with different content"})
                res = t
            else:
                unit, cf, wn = _merge_unit(uid, self._blob(b), self._blob(s), self._blob(t))
                conflicts += cf
                warnings += wn
                staged[uid] = unit
                res = "staged"
            if res is not None:
                merged[uid] = res
        units = {uid: (staged[uid] if h == "staged" else self._blob(h)) for uid, h in merged.items()}
        base_units = {uid: self._blob(h) for uid, h in tb.items()}

        def changed(tree):
            out = set()
            for uid in set(tb) | set(tree):
                if tb.get(uid) == tree.get(uid):
                    continue
                if uid not in tb or uid not in tree:
                    out.add(uid)
                else:
                    a, b = base_units[uid], self._blob(tree[uid])
                    if any(a.get(f) != b.get(f) for f in SEMANTIC_FIELDS):
                        out.add(uid)
            return out
        cs, ct = changed(ts), changed(tt)
        ix = Index(units)
        seen_pairs = set()

        def pair(a, b):
            return tuple(sorted((a, b)))
        # (1) explicit links between units changed on different sides
        link_sets = [(uid, ln) for uid, u in units.items() for ln in u.get("links", [])]
        link_sets += [(uid, ln) for uid, u in base_units.items() for ln in u.get("links", [])]
        for uid, ln in link_sets:
            to = ln["to"]
            if uid == to or pair(uid, to) in seen_pairs:
                continue
            cross = (uid in cs and to in ct) or (uid in ct and to in cs)
            if cross and (uid not in units or to not in units):
                continue        # handled as dangling below
            if cross and ln["rel"] in STRONG_RELS:
                seen_pairs.add(pair(uid, to))
                conflicts.append({"units": [uid, to], "kind": "linked-units-changed",
                                  "reason": f"{uid} --{ln['rel']}--> {to} ({ln.get('why', '')}): the two units were "
                                            f"changed on different branches, so neither change was written against "
                                            f"the other's new text; a reader must confirm they still agree"})
            elif cross:
                warnings.append({"units": [uid, to], "kind": "weakly-linked-units-changed",
                                 "reason": f"{uid} --{ln['rel']}--> {to}: both changed on different branches"})
        # (2) links into removed units
        any_s = {uid for uid in set(tb) | set(ts) if tb.get(uid) != ts.get(uid)}
        any_t = {uid for uid in set(tb) | set(tt) if tb.get(uid) != tt.get(uid)}
        for uid, u in sorted(units.items()):
            for ln in u.get("links", []):
                to = ln["to"]
                if to in units or to not in tb:
                    continue
                # the target was removed on one side; conflict only if the linking unit was touched on the OTHER
                if (to not in ts and uid in any_t) or (to not in tt and uid in any_s):
                    conflicts.append({"units": [uid, to], "kind": "dangling-link",
                                      "reason": f"{uid} --{ln['rel']}--> {to}, but {to} was removed on the other "
                                                f"branch while {uid} was being changed"})
        # (3) lexical incompatibility between different units changed on different sides
        for a in sorted(cs):
            for b in sorted(ct):
                if a == b or a not in units or b not in units:
                    continue
                if units[a]["kind"] in ("caveat", "conflict") or units[b]["kind"] in ("caveat", "conflict"):
                    continue
                if units[a]["kind"] == "scenario" and units[b]["kind"] == "scenario":
                    continue
                found = _compare_units(ix, a, b)
                old = set()
                if a in base_units and b in base_units:
                    old = {k for k, _ in _compare_units(Index({a: base_units[a], b: base_units[b]}), a, b)}
                for kind, reason in found:
                    if kind in old:
                        continue
                    if kind == "near-duplicate":
                        warnings.append({"units": [a, b], "kind": kind, "reason": reason})
                    elif pair(a, b) not in seen_pairs:
                        seen_pairs.add(pair(a, b))
                        conflicts.append({"units": [a, b], "kind": "possible-contradiction",
                                          "reason": f"{kind}: {reason}"})
                if not found and pair(a, b) not in seen_pairs:
                    best = max((ix.sent_sim(x, y)[0] for x in ix.sents[a] for y in ix.sents[b]), default=0)
                    if best >= SIM_NUMBER:
                        warnings.append({"units": [a, b], "kind": "similar-units-changed",
                                         "reason": f"unlinked units changed on different branches share a similar "
                                                   f"sentence (sim {best:.2f})"})
        if conflicts:
            return {"revision": None, "conflicts": conflicts, "warnings": warnings}
        tree = {uid: (self._put(staged[uid]) if h == "staged" else h) for uid, h in merged.items()}
        rid = self._write_revision(tree, [tgt, src], f"merge {source} into {target}", None)
        self.db.execute("UPDATE branches SET rev=? WHERE name=?", (rid, target))
        self.db.commit()
        return {"revision": rid, "conflicts": [], "warnings": warnings}

    # ---------------------------------------------------------------- consistency
    def check(self, ref=None) -> list[dict]:
        """Findings on one revision. Each has units, kind, reason and a severity:
        error (structurally broken) | warning (possible contradiction found lexically) |
        review (a linked unit's prose changed after the link was written) | info (disagreement or
        open question that is RECORDED in the data, listed so it is not mistaken for settled)."""
        ix = self._index(ref)
        out = []

        def add(units, kind, severity, reason):
            out.append({"units": units, "kind": kind, "severity": severity, "reason": reason})
        for uid in sorted(ix.units):
            u = ix.units[uid]
            for m in u.get("modality", []):
                if m not in MODALITY:
                    add([uid], "invalid-field", "error", f"modality tag {m!r} is not in the vocabulary")
            if u["kind"] in PRIMARY_KINDS:
                if u.get("epistemic") not in EPISTEMIC or u.get("intent") not in INTENT:
                    add([uid], "invalid-field", "error", "assertion/question needs epistemic and intent from the vocabulary")
                if not u.get("evidence") and u.get("epistemic") != "unknown":
                    add([uid], "missing-evidence", "error", "no evidence: the unit must be epistemic=unknown or cite a source")
                if (u["kind"] == "question") != (u.get("epistemic") == "unknown"):
                    add([uid], "invalid-field", "error", "kind 'question' and epistemic 'unknown' must go together")
            elif not any(ln["rel"] in FAMILY_RELS for ln in u.get("links", [])):
                add([uid], "orphan", "error", f"{u['kind']} is not attached to any unit (needs an about/verifies link)")
            for ln in u.get("links", []):
                if ln["to"] not in ix.units:
                    add([uid, ln["to"]], "dangling-link", "error", f"{uid} --{ln['rel']}--> {ln['to']}: target does not exist")
                elif ln.get("pin") != text_pin(ix.units[ln["to"]]["text"]):
                    add([uid, ln["to"]], "stale-link", "review",
                        f"{uid} --{ln['rel']}--> {ln['to']}: the prose of {ln['to']} changed after this link was "
                        f"written ({ln.get('why', '')}); re-read both and repin, or fix {uid}")
            if u["kind"] == "conflict":
                involved = [uid] + [ln["to"] for ln in u.get("links", []) if ln["to"] in ix.units]
                add(involved, "recorded-conflict", "info", "sources disagree (recorded): " + _clip(u["text"], 160))
            if u["kind"] == "question":
                add([uid], "open-question", "info", "not established: " + _clip(u["text"], 160))
        # lexical contradiction candidates: sentences of different units that share rare terms
        cand_units = [uid for uid in sorted(ix.units) if ix.units[uid]["kind"] in ("assertion", "scenario")]
        post = defaultdict(set)
        n_sent = 0
        for uid in cand_units:
            for sent in ix.sents[uid]:
                n_sent += 1
                for t in ix.sent_tokens(sent):
                    post[t].add(uid)
        cap = max(40, len(cand_units) // 4)      # stems used by more units than this cannot select a pair
        pairs = Counter()
        for t, us in post.items():
            if len(us) <= cap:
                us = sorted(us)
                for i, a in enumerate(us):
                    for b in us[i + 1:]:
                        pairs[(a, b)] += 1
        for (a, b), n in sorted(pairs.items()):
            if n < 3:
                continue
            ka, kb = ix.units[a]["kind"], ix.units[b]["kind"]
            if ka == "scenario" and kb == "scenario":
                continue            # scenarios differ from each other by design (complementary Given lines)
            direct = [ln["rel"] for x, y in ((a, b), (b, a)) for ln in ix.units[x].get("links", []) if ln["to"] == y]
            for kind, reason in _compare_units(ix, a, b):
                if kind == "near-duplicate":
                    if "scenario" not in (ka, kb):
                        add([a, b], "near-duplicate", "review", reason)
                elif set(direct) & {"exception-of", "contrasts-with"}:
                    add([a, b], "possible-contradiction", "info",
                        f"{kind}: {reason} (the units are linked as {'/'.join(sorted(set(direct)))}, so the "
                        f"difference is presumably the recorded exception)")
                else:
                    add([a, b], "possible-contradiction", "warning", f"{kind}: {reason}")
        return out

    # ---------------------------------------------------------------- stats (for the evaluation write-up)
    def stats(self, ref=None) -> dict:
        ix = self._index(ref)
        kinds = Counter(u["kind"] for u in ix.units.values())
        return {"units": len(ix.units), "by_kind": dict(kinds),
                "links": sum(len(u.get("links", [])) for u in ix.units.values()),
                "sentences": sum(len(s) for s in ix.sents.values()),
                "stored_bytes": sum(len(canonical(u).encode()) for u in ix.units.values()),
                "text_bytes": sum(len(u["text"].encode()) for u in ix.units.values())}


# --------------------------------------------------------------------------
# helpers: diff / merge of one unit
# --------------------------------------------------------------------------
def _clip(text: str, n: int = 90) -> str:
    text = " ".join(text.split())
    return text if len(text) <= n else text[: n - 1] + "…"


def _numbers(text: str) -> Counter:
    return Counter(m.group(1) for m in _NUM.finditer(text))


def _field_changes(a: dict, b: dict):
    fields, parts = [], []
    for f in sorted(set(a) | set(b)):
        if a.get(f) == b.get(f):
            continue
        fields.append(f)
        if f == "text":
            sa, sb = sentences(a["text"]), sentences(b["text"])
            sm = difflib.SequenceMatcher(a=sa, b=sb, autojunk=False)
            ch = [op for op in sm.get_opcodes() if op[0] != "equal"]
            desc = []
            for tag, i1, i2, j1, j2 in ch:
                if tag == "replace":
                    desc.append(f"sentence {i1 + 1}{'-' + str(i2) if i2 - i1 > 1 else ''} rewritten")
                elif tag == "delete":
                    desc.append(f"sentence {i1 + 1}{'-' + str(i2) if i2 - i1 > 1 else ''} removed")
                else:
                    desc.append(f"{j2 - j1} sentence(s) inserted after sentence {i1}")
            p = "text: " + ", ".join(desc)
            na, nb = _numbers(a["text"]), _numbers(b["text"])
            if na != nb:
                p += f"; numbers removed {sorted((na - nb).elements())} added {sorted((nb - na).elements())}"
            ma, mb = set(modality_markers(a["text"])), set(modality_markers(b["text"]))
            if ma != mb:
                p += f"; modality markers lost {sorted(ma - mb)} gained {sorted(mb - ma)}"
            parts.append(p)
        elif f == "links":
            ka = {(l["rel"], l["to"]) for l in a.get("links", [])}
            kb = {(l["rel"], l["to"]) for l in b.get("links", [])}
            if ka != kb:
                parts.append(f"links: +{sorted(kb - ka)} -{sorted(ka - kb)}")
            else:
                parts.append("links: re-pinned or re-worded")
        elif isinstance(a.get(f), list) or isinstance(b.get(f), list):
            parts.append(f"{f}: {len(a.get(f) or [])} -> {len(b.get(f) or [])} entries")
        else:
            parts.append(f"{f}: {_clip(str(a.get(f)), 40)!r} -> {_clip(str(b.get(f)), 40)!r}")
    return fields, parts


def _hunks(base: list, side: list):
    sm = difflib.SequenceMatcher(a=base, b=side, autojunk=False)
    return [(i1, i2, side[j1:j2]) for tag, i1, i2, j1, j2 in sm.get_opcodes() if tag != "equal"]


def _merge_text(base: str, ours: str, theirs: str):
    """Sentence-level three-way merge. Returns (text, None) or (None, reason)."""
    sb, so, st = split_segments(base), split_segments(ours), split_segments(theirs)
    nb, no, nt = [s.strip() for s in sb], [s.strip() for s in so], [s.strip() for s in st]
    ho, ht = _hunks(nb, no), _hunks(nb, nt)
    for a1, a2, _ in ho:
        for b1, b2, _ in ht:
            if max(a1, b1) < min(a2, b2) or (a1 == a2 and b1 <= a1 <= b2) or (b1 == b2 and a1 <= b1 <= a2):
                return None, f"both sides changed sentence {max(a1, b1) + 1}"
    out = list(nb)
    for i1, i2, rep in sorted(ho + ht, key=lambda h: -h[0]):
        out[i1:i2] = rep
    sep = "\n" if "\n" in base else " "
    return sep.join(out), None


def _merge_unit(uid: str, b: dict, s: dict, t: dict):
    conflicts, warnings, m = [], [], {}
    for f in sorted(set(b) | set(s) | set(t)):
        vb, vs, vt = b.get(f), s.get(f), t.get(f)
        if vs == vt:
            v = vs
        elif vs == vb:
            v = vt
        elif vt == vb:
            v = vs
        elif f == "text":
            v, why = _merge_text(vb or "", vs or "", vt or "")
            if v is None:
                conflicts.append({"units": [uid], "kind": "same-unit", "reason": f"{uid}.text: {why}"})
                v = vt
            else:
                warnings.append({"units": [uid], "kind": "sentence-level-automerge",
                                 "reason": f"{uid}: the two sides changed different sentences of the same unit; "
                                           f"merged mechanically, not checked for meaning"})
        elif all(isinstance(x, list) for x in (vb or [], vs, vt)):
            key = canonical
            kb, ks, kt = [key(x) for x in vb or []], [key(x) for x in vs], [key(x) for x in vt]
            keep = [k for k in kt if not (k in kb and k not in ks)]
            keep += [k for k in ks if k not in kb and k not in keep]
            v = [json.loads(k) for k in keep]
        else:
            conflicts.append({"units": [uid], "kind": "same-unit",
                              "reason": f"{uid}.{f}: changed to {vs!r} on one side and {vt!r} on the other"})
            v = vt
        if v is not None:
            m[f] = v
    return m, conflicts, warnings


def _compare_units(ix: Index, a: str, b: str) -> list[tuple[str, str]]:
    out, kinds = [], set()
    for sa in ix.sents[a]:
        for sb in ix.sents[b]:
            for kind, reason in compare_sentences(ix, sa, sb):
                if kind not in kinds:
                    kinds.add(kind)
                    out.append((kind, f"{reason} — {a}: \"{_clip(sa, 110)}\" / {b}: \"{_clip(sb, 110)}\""))
    return out


# --------------------------------------------------------------------------
# projections
# --------------------------------------------------------------------------
def _tag(*ids) -> str:
    return " " + " ".join(f"{TAG_OPEN}{i}{TAG_CLOSE}" for i in ids)


def _scope(u: dict) -> str:
    return (u.get("source") or {}).get("repo") or "unscoped"


def _attached(ix: Index, root: str, kind: str) -> list[str]:
    return [m for m in ix.members.get(root, []) if m != root and ix.units[m]["kind"] == kind]


def _status(u: dict) -> str:
    return f"{u.get('epistemic', '-')}, {u.get('intent', '-')}"


def _render_spec(ix: Index, roots: list[str]) -> str:
    lines = ["# Functional specification (projection)", ""]
    by_scope = defaultdict(list)
    for r in roots:
        by_scope[_scope(ix.units[r])].append(r)
    for scope in sorted(by_scope):
        lines += [f"## {scope}", ""]
        for r in by_scope[scope]:
            u = ix.units[r]
            head = u.get("title") or _clip(u["text"], 70)
            if u["kind"] == "question":
                lines.append(f"### OPEN QUESTION: {head}{_tag(r)}")
            else:
                lines.append(f"### {head}{_tag(r)}")
            lines.append("")
            lines.append(f"{u['text']}{_tag(r)}")
            lines.append("")
            if u["kind"] in PRIMARY_KINDS:
                lines.append(f"- Status: {_status(u)}{_tag(r)}")
            if u.get("modality"):
                lines.append(f"- Modality: {', '.join(u['modality'])}{_tag(r)}")
            for n in u.get("notes", []):
                lines.append(f"- Detail: {n}{_tag(r)}")
            for c in _attached(ix, r, "caveat"):
                lines.append(f"- Uncertainty: {ix.units[c]['text']}{_tag(c)}")
            for c in _attached(ix, r, "conflict"):
                lines.append(f"- Sources disagree: {ix.units[c]['text']}{_tag(c)}")
            for ln in u.get("links", []):
                if ln["to"] in ix.units:
                    lines.append(f"- {ln['rel']} {ln['to']}: {ln.get('why', '')}{_tag(r)}")
            for e in u.get("evidence", []):
                tid = f" ({e['test_id']})" if e.get("test_id") else ""
                lines.append(f"- Evidence [{e.get('kind')}] {e.get('path')}:{e.get('lines')}{tid}{_tag(r)}")
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


_GWT = re.compile(r"^(Given|When|Then|And|But)\b", re.I)


def _render_scenarios(ix: Index, roots: list[str]) -> str:
    """Authored scenario units are printed verbatim. For a unit with no authored scenario the fallback is
    a checklist of its own sentences (marked DERIVED) — no Given/When/Then is invented."""
    lines = ["# Acceptance scenarios (projection)", ""]
    for r in roots:
        u = ix.units[r]
        if u["kind"] == "scenario":
            scen = [r]
        else:
            scen = _attached(ix, r, "scenario")
        if u["kind"] == "question":
            lines += [f"# No scenario: open question, behaviour not established{_tag(r)}", f"#   {u['text']}{_tag(r)}", ""]
            continue
        for s in scen:
            su = ix.units[s]
            target = [ln["to"] for ln in su.get("links", []) if ln["rel"] == "verifies"]
            stale = [ln["to"] for ln in su.get("links", []) if ln["rel"] == "verifies" and ln["to"] in ix.units
                     and ln.get("pin") != text_pin(ix.units[ln["to"]]["text"])]
            lines.append(f"Scenario: {su.get('title') or _clip(su['text'], 60)}{_tag(s, *target)}")
            if stale:
                lines.append(f"  # STALE: {', '.join(stale)} was reworded after this scenario was written{_tag(s)}")
            for ln in su["text"].split("\n"):
                if ln.strip():
                    lines.append(f"  {ln.strip()}{_tag(s)}")
            lines.append("")
        if not scen:
            lines.append(f"Scenario (DERIVED checklist, no authored scenario): {u.get('title') or _clip(u['text'], 60)}{_tag(r)}")
            lines.append(f"  # status: {_status(u)}{_tag(r)}")
            for i, s in enumerate(ix.sents[r], 1):
                lines.append(f"  Verify {i}: {s}{_tag(r)}")
            for e in u.get("evidence", []):
                if e.get("kind") == "test":
                    lines.append(f"  # existing test: {e.get('test_id') or ''} {e.get('path')}:{e.get('lines')}{_tag(r)}")
            for c in _attached(ix, r, "caveat"):
                lines.append(f"  # uncertain: {ix.units[c]['text']}{_tag(c)}")
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _render_agent(ix: Index, roots: list[str]) -> str:
    lines = ["# Behaviour context (projection; each line cites its source unit)", ""]
    for r in roots:
        u = ix.units[r]
        mod = ("; " + ", ".join(u["modality"])) if u.get("modality") else ""
        if u["kind"] == "question":
            lines.append(f"OPEN QUESTION — not established, do not assume an answer: {u['text']}{_tag(r)}")
        elif u["kind"] in PRIMARY_KINDS:
            flag = ""
            if u.get("intent") == "observed":
                flag = " (implementation behaviour; no source states it is intended)"
            elif u.get("intent") == "unclear":
                flag = " (intent unclear)"
            if u.get("epistemic") == "inferred":
                flag += " (inferred, not stated by a source)"
            lines.append(f"RULE ({_status(u)}{mod}){flag}: {u['text']}{_tag(r)}")
        else:
            lines.append(f"{u['kind'].upper()}: {u['text']}{_tag(r)}")
        for n in u.get("notes", []):
            lines.append(f"  detail: {n}{_tag(r)}")
        for c in _attached(ix, r, "caveat"):
            lines.append(f"  UNCERTAIN: {ix.units[c]['text']}{_tag(c)}")
        for c in _attached(ix, r, "conflict"):
            lines.append(f"  SOURCES DISAGREE: {ix.units[c]['text']}{_tag(c)}")
        for ln in u.get("links", []):
            if ln["to"] in ix.units and ln["rel"] not in FAMILY_RELS:
                lines.append(f"  {ln['rel']} {ln['to']}: {ln.get('why', '')}{_tag(r)}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"
