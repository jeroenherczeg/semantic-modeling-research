"""Authoring helpers. They only build plain dicts (the stored unit format); nothing here adds meaning.

Usage in data/src/<repo>.py:
    from _dsl import *
    rule("PB-001.1", on="http:POST /api/collections/{collection}/request-otp", if_=["..."], then=[respond(404)])
`if_` / `from_` / `in_` are spelled with a trailing underscore because they are Python keywords.
"""
UNITS = []
SIDES = {}
_RENAME = {"if_": "if", "from_": "from", "when_": "when"}


def _clean(d, unit=False):
    out = {}
    for k, v in d.items():
        k = _RENAME.get(k, k)
        if v is None:
            continue
        if unit and k in ("if", "not_required", "cases") and isinstance(v, str):
            v = [v]
        out[k] = v
    return out


def _unit(id, kind, **kw):
    u = {"id": id, "kind": kind, "obs": kw.pop("obs", None) or [id.split(".")[0]]}
    u.update(_clean(kw, unit=True))
    UNITS.append(u)
    return id


def term(id, name, role, type, **kw):
    return _unit(id, "term", name=name, role=role, type=type, **kw)


def defn(id, name, expr, **kw):
    return _unit(id, "def", name=name, expr=expr, **kw)


def rule(id, on, then, **kw):
    return _unit(id, "rule", on=on, then=then, **kw)


def cons(id, form, **kw):
    return _unit(id, "constraint", form=form, **kw)


def example(id, of, given=None, expect=None, **kw):
    return _unit(id, "example", of=of if isinstance(of, list) else [of], given=given or {}, expect=expect or {}, **kw)


def caveat(id, aspect, text, **kw):
    return _unit(id, "caveat", aspect=aspect, text=text, **kw)


def rel(type, to, why=None):
    return _clean({"type": type, "to": to, "why": why})


# ---- effects
def respond(status=None, **kw):
    return _clean(dict(do="respond", status=status, **kw))


def set_(target, value, **kw):
    return _clean(dict(do="set", target=target, value=value, **kw))


def create(what, **kw):
    return _clean(dict(do="create", what=what, **kw))


def delete(what, **kw):
    return _clean(dict(do="delete", what=what, **kw))


def emit(what, **kw):
    return _clean(dict(do="emit", what=what, **kw))


def none(**kw):
    return _clean(dict(do="none", **kw))


def sides(obs, *entries):
    """Structured positions of a source conflict, attached to the (auto-generated, verbatim) <obs>.conf caveat.
    Each entry: side(src, says, value=None, field=None, ev=None)."""
    SIDES.setdefault(obs, []).extend(entries)


def side(src, says, **kw):
    return _clean(dict(src=src, says=says, **kw))
