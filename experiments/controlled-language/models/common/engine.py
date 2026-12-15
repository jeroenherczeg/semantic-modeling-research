"""Shared adapter for variants B, C, D of the controlled-language experiment.

Storage, versioning, diff, merge, check, BM25 + bge-small search are the first study's natural-language
engine, imported by path and subclassed (never copied, never modified). What is added here:
  * rendering per source observation (the engine renders per unit),
  * natural ordering of sibling statements,
  * search_observations(),
  * optional glossary alias expansion of the search index (C, D),
  * term definitions (C, D) and typed assertion lines (D) in the rendered text.
Everything is deterministic code over stored unit data; no LLM.
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[4]
_ENGINE_PATH = REPO_ROOT / "models" / "natural-language" / "adapter.py"


def load_engine():
    name = "nl_engine_adapter"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, _ENGINE_PATH)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


nl = load_engine()
_tag = nl._tag
_SID_N = re.compile(r"\.n(\d+)$")

# glossary mappings whose concept name/aliases are added to the search index
EXPAND_MAPPINGS = ("exact", "alias", "subtype")


def sid_key(uid: str):
    m = _SID_N.search(uid)
    return (uid[: m.start()], 0, int(m.group(1)), "") if m else (uid.rsplit(".", 1)[0], 1, 0, uid)


def _one_line(s) -> str:
    return " ".join(str(s).split())


# ------------------------------------------------------------------ typed assertions (variant D)
def _cond(c) -> str:
    if not isinstance(c, dict):
        return _one_line(json.dumps(c, ensure_ascii=False))
    lhs = ".".join(str(c[k]) for k in ("subject", "attr") if c.get(k) is not None)
    out = f"{lhs} {c.get('op', 'eq')} {json.dumps(c.get('value'), ensure_ascii=False)}"
    if c.get("unit"):
        out += f" {c['unit']}"
    extra = {k: v for k, v in c.items() if k not in ("subject", "attr", "op", "value", "unit")}
    if extra:
        out += " " + json.dumps(extra, ensure_ascii=False, sort_keys=True)
    return out


def _conds(cs) -> str:
    if not isinstance(cs, list):
        cs = [cs]
    return " AND ".join(_cond(c) for c in cs) if cs else "(none)"


def typed_line(t: dict) -> str:
    """One deterministic line per typed assertion; every stored field is printed."""
    if not isinstance(t, dict):
        return _one_line(json.dumps(t, ensure_ascii=False))
    kind = t.get("kind", "?")
    used = {"kind"}
    parts = []
    if kind == "quantity":
        parts.append(_cond({k: t[k] for k in ("subject", "attr", "op", "value", "unit") if k in t}))
        used |= {"subject", "attr", "op", "value", "unit"}
        if "modality" in t:
            parts.append(f"modality={t['modality']}")
            used.add("modality")
    elif kind == "transition":
        allowed = t.get("allowed", True)
        parts.append(f"{t.get('entity')}: {t.get('from')} --{t.get('event')}--> {t.get('to', '(none)')}"
                     f" [{'allowed' if allowed else 'NOT allowed'}]")
        used |= {"entity", "from", "event", "to", "allowed"}
    elif kind in ("precondition", "postcondition"):
        parts.append(f"action={t.get('action')}")
        used.add("action")
        for f in ("requires", "ensures"):
            if f in t:
                parts.append(f"{f}: {_conds(t[f])}")
                used.add(f)
    if "when" in t:
        parts.append(f"when: {_conds(t['when'])}")
        used.add("when")
    rest = {k: v for k, v in t.items() if k not in used}
    if rest:
        parts.append(json.dumps(rest, ensure_ascii=False, sort_keys=True))
    return f"{kind}: " + "; ".join(parts)


# ------------------------------------------------------------------ the model
class CLModel(nl.Model):
    VARIANT = "B"
    EXPAND_BM25 = True       # C, D: add glossary names/aliases of mapped terms to the BM25 bag
    EXPAND_DENSE = True      # C, D: ... and to the text that is embedded
    EXPANSION_WEIGHT = nl.FIELD_WEIGHTS["notes"]

    def __init__(self, workdir: str, embeddings: bool | None = None):
        super().__init__(workdir, embeddings)
        for f in ("CL_EXPAND_BM25", "CL_EXPAND_DENSE"):       # ablation switches
            if os.environ.get(f) is not None:
                setattr(self, f[3:], os.environ[f] != "0")

    # ---------------------------------------------------------------- index
    def _index(self, ref=None):
        ix = super()._index(ref)
        if self.EXPAND_BM25 and not getattr(ix, "_cl_expanded", False):
            touched = False
            for uid, u in ix.units.items():
                for s in u.get("search_expansion") or []:
                    for t in nl.tokens(s):
                        ix.bags[uid][t] += self.EXPANSION_WEIGHT
                        ix.fam_bags[ix.family_of[uid]][t] += self.EXPANSION_WEIGHT
                        touched = True
            if touched:     # recompute the corpus statistics exactly as Index.__init__ does
                ix.df = nl.Counter()
                for bag in ix.fam_bags.values():
                    ix.df.update(bag.keys())
                ix.avg_len = (sum(sum(b.values()) for b in ix.fam_bags.values()) / ix.n) or 1.0
                ix.unit_avg_len = (sum(sum(b.values()) for b in ix.bags.values()) / max(1, len(ix.bags))) or 1.0
            ix._cl_expanded = True
        return ix

    def _fuse_dense(self, ix, query, scored):
        if self.EXPAND_DENSE and getattr(ix, "dense", None) is None:
            roots = sorted(ix.fam_bags)
            if any(ix.units[r].get("search_expansion") for r in roots):
                try:
                    texts = []
                    for r in roots:
                        u = ix.units[r]
                        t = u.get("title", "") + ". " + u["text"]      # the engine's own text
                        if u.get("search_expansion"):
                            t += " (" + "; ".join(u["search_expansion"]) + ")"
                        texts.append(t)
                    ix.dense = self._dense(texts)
                except Exception:
                    pass        # engine falls back to lexical in super()
        return super()._fuse_dense(ix, query, scored)

    # ---------------------------------------------------------------- exact access
    def units_for_observation(self, obs_id: str, ref=None) -> list[str]:
        return sorted(super().units_for_observation(obs_id, ref), key=sid_key)

    # ---------------------------------------------------------------- retrieval
    def search_observations(self, query: str, k: int = 5, ref=None, with_hits: bool = False):
        """Top-k distinct observation ids, each ranked by its best-ranked statement (engine search).
        with_hits=True returns [(obs_id, [statement ids of that observation among the first 10 ranked
        statements, or its single best statement])]."""
        ix = self._index(ref)
        ranked = [r["unit_id"] for r in self.search_scored(query, k=max(1, len(ix.units)), ref=ref)]
        order, hits = [], defaultdict(list)
        for pos, uid in enumerate(ranked):
            for o in ix.units[uid].get("obs", []):
                if o not in hits:
                    if len(order) >= k:
                        continue
                    order.append(o)
                if o in order and (pos < 10 or not hits[o]):
                    hits[o].append(uid)
        return [(o, hits[o]) for o in order] if with_hits else order

    # ---------------------------------------------------------------- projection
    def render(self, unit_ids: list[str], view: str, ref=None) -> str:
        """Per source observation: ALL statements of every observation that a requested unit belongs to,
        in reading order, each with modality, epistemic/intent status and its recorded notes.
        Only stored text and fixed labels are emitted; every content line ends with the unit id(s)."""
        if view not in ("spec", "scenarios", "agent_context"):
            raise nl.ModelError("view must be spec | scenarios | agent_context")
        ix = self._index(ref)
        missing = [u for u in unit_ids if u not in ix.units]
        if missing:
            raise KeyError(missing)
        by_obs = defaultdict(list)
        for uid, u in ix.units.items():
            for o in u.get("obs", []) or ["(no observation)"]:
                by_obs[o].append(uid)
        obs_order = []
        for uid in unit_ids:
            for o in ix.units[uid].get("obs", []) or ["(no observation)"]:
                if o not in obs_order:
                    obs_order.append(o)
        groups = [(o, sorted(by_obs[o], key=sid_key)) for o in obs_order]
        requested = set(unit_ids)
        if view == "agent_context":
            return _render_agent(ix, groups, requested)
        return _render_spec(ix, groups, scenarios=(view == "scenarios"))


# ------------------------------------------------------------------ rendering helpers
def _flags(u: dict) -> str:
    flag = ""
    if u.get("intent") == "observed":
        flag = " (implementation behaviour; no source states it is intended)"
    elif u.get("intent") == "unclear":
        flag = " (intent unclear)"
    if u.get("epistemic") == "inferred":
        flag += " (inferred, not stated by a source)"
    return flag


def _status(u: dict) -> str:
    cl = u.get("cl") or {}
    parts = []
    if cl.get("modality"):
        parts.append(str(cl["modality"]))
    elif u.get("modality"):
        parts.append(", ".join(u["modality"]))
    parts.append(f"{u.get('epistemic', '-')}, {u.get('intent', '-')}")
    if cl.get("source_voice"):
        parts.append(f"voice of: {cl['source_voice']}")
    if cl.get("confidence"):
        parts.append(f"normalizer confidence {cl['confidence']}")
    return "; ".join(parts)


_NOTE_FIELDS = (("uncertainty_notes", "uncertainty (source)"), ("source_conflict", "sources disagree (source)"),
                ("rationale", "rationale (source)"), ("examples", "example (source)"),
                ("assumptions", "assumption (added by the normalizer, not stated by the source)"),
                ("ambiguities", "ambiguity (unresolved)"))


def _note_lines(ix, uid: str, typed: bool = True) -> list[tuple[str, str]]:
    """(label, text) pairs for everything recorded on one statement besides its sentence."""
    u = ix.units[uid]
    cl = u.get("cl") or {}
    out = []
    if typed:
        for t in u.get("typed") or []:
            out.append(("typed", typed_line(t)))
    for f, label in _NOTE_FIELDS:
        v = cl.get(f) or []
        for x in ([v] if isinstance(v, str) else v):
            out.append((label, _one_line(x)))
    if "cl" in u:
        rels = [(r.get("type"), r.get("to"), r.get("note") or "") for r in cl.get("relations") or []]
    else:       # unit added through apply() in the engine's native format
        rels = [(ln.get("rel"), ln.get("to"), ln.get("why") or "") for ln in u.get("links", [])]
        for n in u.get("notes", []):
            out.append(("detail", _one_line(n)))
    for typ, to, note in rels:
        out.append(("relation", f"{typ} {to}" + (f": {_one_line(note)}" if note else "")))
    return out


def _obs_record(ix, uids: list[str]) -> dict:
    for uid in uids:
        rec = ix.units[uid].get("cl_obs")
        if rec:
            return rec
    return {}


def _obs_tail(ix, uids: list[str]) -> list[tuple[str, str]]:
    rec = _obs_record(ix, uids)
    out = []
    for r in rec.get("residual") or []:
        out.append(("NOT NORMALIZED (verbatim from the observation, no status of its own)",
                    _one_line(r if isinstance(r, str) else json.dumps(r, ensure_ascii=False))))
    dropped = rec.get("dropped") or []
    if dropped:
        reasons = sorted({_one_line(d.get("reason", "")) if isinstance(d, dict) else "" for d in dropped} - {""})
        out.append(("not carried", f"{len(dropped)} passage(s) of the observation deliberately left out by the "
                                   f"normalizer" + (f" (reason: {'; '.join(reasons)})" if reasons else "")))
    return out


def _obs_head(ix, obs: str, uids: list[str]) -> str:
    rec = _obs_record(ix, uids)
    repo = (ix.units[uids[0]].get("source") or {}).get("repo") or "unscoped"
    head = f"{obs} [{repo}]: {len(uids)} statement(s)"
    if rec.get("normalizable"):
        head += f"; normalizable: {rec['normalizable']}"
    return head


def _render_spec(ix, groups, scenarios: bool = False) -> str:
    if scenarios:
        lines = ["# Acceptance scenarios (projection)",
                 "# No authored scenarios are stored: each statement is restated as one item to verify (DERIVED).", ""]
    else:
        lines = ["# Functional specification (projection; statements grouped by source observation)", ""]
    for obs, uids in groups:
        lines += [f"## {_obs_head(ix, obs, uids)}", ""]
        for i, uid in enumerate(uids, 1):
            u = ix.units[uid]
            if u.get("epistemic") == "unknown" or u.get("kind") == "question":
                lead = "OPEN QUESTION, not established"
            else:
                lead = "Verify" if scenarios else "Statement"
            lines.append(f"{i}. {lead} [{_status(u)}]{_flags(u)}: {u['text']}{_tag(uid)}")
            for label, text in _note_lines(ix, uid):
                lines.append(f"   - {label}: {text}{_tag(uid)}")
        tail = _obs_tail(ix, uids)
        if tail:
            lines.append("")
            for label, text in tail:
                lines.append(f"- {label}: {text}{_tag(*uids)}")
        if not scenarios:
            ev = []
            for uid in uids:
                for e in ix.units[uid].get("evidence", []):
                    key = (e.get("kind"), e.get("path"), e.get("lines"), e.get("test_id"))
                    hit = next((x for x in ev if x[0] == key), None)
                    if hit:
                        hit[1].append(uid)
                    else:
                        ev.append((key, [uid]))
            if ev:
                lines.append("")
            for (kind, path, lns, tid), us in ev:
                who = _tag(obs + ".*") if len(us) == len(uids) and len(us) > 1 else _tag(*us)
                lines.append(f"- Evidence [{kind}] {path}:{lns}{f' ({tid})' if tid else ''}{who}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _render_agent(ix, groups, requested: set) -> str:
    mark = any(set(uids) - requested for _, uids in groups)
    lines = ["# Behaviour context (projection; statements grouped by source observation; each line cites its unit)"]
    if mark:
        lines.append("# '>>' marks the statements that were requested (search hits); the other statements of the "
                     "same observation are shown for context.")
    lines.append("")
    terms = {}
    for obs, uids in groups:
        lines.append(f"## {_obs_head(ix, obs, uids)}")
        for uid in uids:
            u = ix.units[uid]
            pre = (">> " if uid in requested else "   ") if mark else ""
            pad = " " * len(pre)
            if u.get("epistemic") == "unknown" or u.get("kind") == "question":
                lines.append(f"{pre}OPEN QUESTION, not established, do not assume an answer ({_status(u)}): "
                             f"{u['text']}{_tag(uid)}")
            else:
                lines.append(f"{pre}STATEMENT ({_status(u)}){_flags(u)}: {u['text']}{_tag(uid)}")
            for label, text in _note_lines(ix, uid):
                lines.append(f"{pad}  {label}: {text}{_tag(uid)}")
            for t in u.get("terms") or []:
                c = t.get("concept")
                if not c:
                    continue
                e = terms.setdefault(c, {"t": t, "surfaces": [], "mappings": [], "units": [], "notes": []})
                if t.get("mapping") in ("subtype", "related", "ambiguous") and t.get("note"):
                    n = _one_line(t["note"])
                    if n not in e["notes"]:
                        e["notes"].append(n)
                if t.get("surface") and t["surface"] not in e["surfaces"]:
                    e["surfaces"].append(t["surface"])
                if t.get("mapping") and t["mapping"] not in e["mappings"]:
                    e["mappings"].append(t["mapping"])
                e["units"].append(uid)
        for label, text in _obs_tail(ix, uids):
            lines.append(f"  {label}: {text}{_tag(*uids)}")
        lines.append("")
    defined = {c: e for c, e in terms.items() if e["t"].get("definition")}
    undefined = {c: e for c, e in terms.items() if c not in defined and e["mappings"]}
    if defined or undefined:
        gv = []
        for e in terms.values():
            for u in e["units"]:
                v = (ix.units[u].get("cl") or {}).get("glossary_version")
                v = v.get("version") if isinstance(v, dict) else v
                if v and str(v) not in gv:
                    gv.append(str(v))
        lines.append("## Terms used above (glossary" + (f" {', '.join(sorted(gv))}" if gv else "") +
                     "; each term listed once)")
        if any(set(e["mappings"]) - {"exact", "alias"} for e in defined.values()):
            lines.append("# Mapping is stated when it is not exact/alias: subtype = the wording names something narrower "
                         "than the term; related = the wording is a different thing and must not be substituted by the "
                         "term; ambiguous = the meaning could not be determined, the term is only a candidate.")
        for c in sorted(defined):
            e = defined[c]
            t = e["t"]
            head = f"- {c}"
            if t.get("name"):
                head += f" = {t['name']}"
            meta = [str(t[k]) for k in ("kind",) if t.get(k)]
            if t.get("status") and t["status"] != "approved":
                meta.append(f"glossary status: {t['status']}")
            if meta:
                head += f" ({'; '.join(meta)})"
            body = f": {_one_line(t['definition'])}"
            if t.get("aliases"):
                body += f" Aliases: {', '.join(map(str, t['aliases']))}."
            body += " Written above as: " + ", ".join(f"'{s}'" for s in e["surfaces"]) + "."
            if set(e["mappings"]) - {"exact", "alias"}:
                body += f" Mapping: {', '.join(e['mappings'])}."
                for n in e["notes"]:
                    body += f" Mapping note: {n}"
            lines.append(head + body + _tag(*list(dict.fromkeys(e["units"]))))
        if undefined:
            lines.append("- Not in the glossary (no definition): " + "; ".join(
                f"'{s}'" for c in sorted(undefined) for s in undefined[c]["surfaces"])
                + _tag(*list(dict.fromkeys(u for c in sorted(undefined) for u in undefined[c]["units"]))))
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"
