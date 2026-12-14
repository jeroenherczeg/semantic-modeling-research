"""Tiny dict builders (same shapes as models/structured/data/src/_dsl.py; nothing here adds meaning)."""
def _c(d):
    return {k: v for k, v in d.items() if v is not None}
def U(id, kind, **kw):
    u = {"id": id, "kind": kind, "obs": kw.pop("obs", None) or [id.split(".")[0]]}
    for k, v in kw.items():
        k = {"if_": "if", "from_": "from", "when_": "when"}.get(k, k)
        if v is None:
            continue
        if k in ("if", "not_required", "cases") and isinstance(v, str):
            v = [v]
        u[k] = v
    return u
def term(id, name, role, type, **kw): return U(id, "term", name=name, role=role, type=type, **kw)
def defn(id, name, expr, **kw): return U(id, "def", name=name, expr=expr, **kw)
def rule(id, on, then, **kw): return U(id, "rule", on=on, then=then, **kw)
def cons(id, form, **kw): return U(id, "constraint", form=form, **kw)
def example(id, of, given=None, expect=None, **kw):
    return U(id, "example", of=of if isinstance(of, list) else [of], given=given or {}, expect=expect or {}, **kw)
def caveat(id, aspect, text, **kw): return U(id, "caveat", aspect=aspect, text=text, **kw)
def rel(type, to, why=None): return _c({"type": type, "to": to, "why": why})
def _e(do, kw):
    d = {"do": do}
    for k, v in kw.items():
        if v is not None:
            d["if" if k == "if_" else k] = v
    return d
def respond(status=None, **kw): return _e("respond", dict(status=status, **kw))
def set_(target, value, **kw): return _e("set", dict(target=target, value=value, **kw))
def create(what, **kw): return _e("create", dict(what=what, **kw))
def delete(what, **kw): return _e("delete", dict(what=what, **kw))
def emit(what, **kw): return _e("emit", dict(what=what, **kw))
def none(**kw): return _e("none", kw)
# change builders
def add(u): return {"op": "add", "unit": u}
def mod(id, set=None, unset=None):
    c = {"op": "modify", "id": id}
    if set: c["set"] = set
    if unset: c["unset"] = unset
    return c
def rm(id): return {"op": "remove", "id": id}
REPO = {"ACT": "actual", "PB": "pocketbase", "TMP": "temporal", "IMM": "immich"}
def observe(obs_id):
    # the neutral edit carries no envelope; see NOTES.md (guide gap G1)
    return {"op": "observe", "observation": {"id": obs_id, "repo": REPO[obs_id.split("-")[0]], "sha": "",
            "epistemic": "explicit", "intent": "intended", "researcher": "blind-encoder", "evidence": []}}

import json as _json, re as _re
_MANGLE = _re.compile(r"\b(ACT|PB|TMP|IMM)-([EN])(\d+)\.(?=[A-Za-z0-9_])")
def mangle(obj):
    """schema.ID_RE only accepts <letters/digits>-<digits>.<local>; observation ids such as ACT-E01 / ACT-N54 are
    rejected as unit-id prefixes. Unit ids for those observations are therefore spelled ACTE-01.x / ACTN-54.x.
    Observation ids themselves (obs lists, rel targets without a dot, envelopes) are left untouched."""
    return _json.loads(_MANGLE.sub(r"\1\2-\3.", _json.dumps(obj, ensure_ascii=False)))
