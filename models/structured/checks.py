"""Mechanical consistency checks over one tree (a View). No heuristics on prose: only typed leaves are used.

Finding kinds
  dangling_ref          about/of/rules/rel points at a unit or observation that does not exist
  undeclared_config     a `config.*` symbol is used but no term declares it
  term_conflict         two terms with the same name disagree on type/unit/default/min/max/values (same `when`)
  term_bounds           a term's default lies outside its own min/max
  def_conflict          two defs of the same name, scopes not provably disjoint, different expressions, not linked
  contradictory_rules   same event, identical condition sets, contradictory effects
  unordered_overlap     same event, one condition set contains the other, contradictory effects, and neither
                        `seq` order nor an exception_of relation says which one wins
  equivalence_broken    rules listed by an equivalence constraint differ on an observable aspect
  absence_contradicted  an absence constraint (guard / transition / effect) is contradicted by a rule
  invariant_violated    an invariant evaluates to false under term defaults or under an example's values
  example_mismatch      an example's expected value differs from what its def / rule computes
  ordering_violated     an ordering constraint over rule ids disagrees with their seq numbers
"""
import itertools

import schema
import xl


def _atoms(u, field="if"):
    out = []
    for c in u.get(field, []) or []:
        out += xl.conjuncts(c)
    return out


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _term_value(t, f):
    v = t.get(f)
    if _num(v) and t.get("unit") in xl.TIME_UNITS:
        return v * xl.TIME_UNITS[t["unit"]]
    return v


def _eq(a, b):
    if _num(a) and _num(b):
        return abs(a - b) < 1e-9
    return a == b


def _linked(a, b, types):
    for x, y in ((a, b), (b, a)):
        for r in x.get("rel", []) or []:
            if r["type"] in types and (r["to"] == y["id"] or r["to"] in y["obs"]):
                return True
    return False


def _effect_key(e):
    d = e["do"]
    if d == "set":
        return ("set", xl.norm(e["target"]))
    if d in ("create", "delete", "emit"):
        return (d, e["what"])
    return (d,)


def _effects(u):
    """(effect, negated) for unconditional effects of a rule; must_not negates all."""
    neg_all = u.get("mod", "must") == "must_not"
    return [(e, bool(e.get("neg")) != neg_all) for e in u["then"] if not e.get("if")]


def _contradiction(a, b):
    """Reason string when two rules' unconditional effects cannot both be true, else None."""
    for (ea, na), (eb, nb) in itertools.product(_effects(a), _effects(b)):
        if ea["do"] != eb["do"]:
            continue
        if ea["do"] == "respond":
            if na or nb:
                continue
            for f in ("status", "error"):
                if ea.get(f) is not None and eb.get(f) is not None and ea[f] != eb[f]:
                    return f"respond {f} {ea[f]!r} vs {eb[f]!r}"
        elif _effect_key(ea) == _effect_key(eb):
            if ea["do"] == "set" and na != nb and xl.norm(ea["value"]) != xl.norm(eb["value"]):
                continue                      # "must not set X := V1" does not contradict "set X := V2"
            if ea["do"] == "emit" and ea.get("to") and eb.get("to") and ea["to"] != eb["to"]:
                continue
            if na != nb:
                return f"{' '.join(_effect_key(ea))} happens in one and must not happen in the other"
            if ea["do"] == "set" and not na and xl.norm(ea["value"]) != xl.norm(eb["value"]):
                return f"set {ea['target']} := {ea['value']} vs {eb['value']}"
    return None


class Env:
    """Evaluation environment: explicit bindings, then term defaults, then evaluable defs."""

    def __init__(self, v, bindings):
        self.v = v
        self.b = {}
        for k, val in bindings.items():
            try:
                self.b[xl.norm(k)] = val
            except xl.XError:
                self.b[k] = val
        self.terms = {}
        for t in v.units.values():
            if t["kind"] == "term" and "default" in t and not t.get("when"):
                self.terms.setdefault(xl.norm(t["name"]), _term_value(t, "default"))
        self.defs = {}
        for d in v.units.values():
            if d["kind"] == "def":
                self.defs.setdefault(xl.norm(d["name"]), []).append(d)

    def eval(self, expr, depth=0):
        env = dict(self.terms)
        env.update(self.b)
        for _ in range(40):
            try:
                return xl.evaluate(expr, env)
            except xl.Unbound as ub:
                key = str(ub.args[0])
                val = self._define(key, depth)
                env[key] = self.b[key] = val
        raise xl.Unbound("too deep")

    def _define(self, key, depth):
        if depth > 12 or key not in self.defs:
            raise xl.Unbound(key)
        for d in self.defs[key]:
            try:
                if all(self.eval(c, depth + 1) for c in d.get("if", []) or []):
                    return self.eval(d["expr"], depth + 1)
            except xl.Unbound:
                continue
        raise xl.Unbound(key)


def run(v):
    out = []
    units = v.units

    def add(kind, ids, reason):
        out.append({"units": sorted(ids), "kind": kind, "reason": reason})

    rules = [u for u in units.values() if u["kind"] == "rule"]
    terms = [u for u in units.values() if u["kind"] == "term"]
    defs = [u for u in units.values() if u["kind"] == "def"]
    cons = [u for u in units.values() if u["kind"] == "constraint"]

    # ---- references
    for u in units.values():
        for f in ("about", "of", "rules"):
            if isinstance(u.get(f), list):
                for t in u[f]:
                    if t not in units:
                        add("dangling_ref", [u["id"]], f"{u['id']}.{f} names missing unit {t}")
        for r in u.get("rel", []) or []:
            if r["to"] not in units and r["to"] not in v.by_obs and r["to"] not in v.obs:
                add("dangling_ref", [u["id"]], f"{u['id']} {r['type']} missing {r['to']}")
    declared = {xl.norm(t["name"]) for t in terms} | {xl.norm(d["name"]) for d in defs}
    usyms, _ = v.sym()
    for uid, syms in usyms.items():
        if units[uid]["kind"] in ("term", "caveat"):
            continue
        for s in sorted(syms):
            if s.startswith("config.") and s not in declared:
                add("undeclared_config", [uid], f"{uid} uses {s} but no term declares it")

    # ---- terms
    by_name = {}
    for t in terms:
        by_name.setdefault(xl.norm(t["name"]), []).append(t)
        d, lo, hi = t.get("default"), t.get("min"), t.get("max")
        if _num(d) and ((_num(lo) and d < lo) or (_num(hi) and d > hi)):
            add("term_bounds", [t["id"]], f"{t['name']} default {d} outside [{lo}, {hi}]")
        if _num(lo) and _num(hi) and lo > hi:
            add("term_bounds", [t["id"]], f"{t['name']} min {lo} > max {hi}")
        if t["type"] == "enum" and "default" in t and t["default"] not in t["values"]:
            add("term_bounds", [t["id"]], f"{t['name']} default {t['default']!r} not among its values")
    for name, ts in by_name.items():
        for a, b in itertools.combinations(ts, 2):
            if a.get("when") != b.get("when") or _linked(a, b, ("contrasts",)):
                continue
            for f in ("type", "unit", "default", "min", "max", "values"):
                if f in a and f in b and a[f] != b[f]:
                    add("term_conflict", [a["id"], b["id"]], f"{name}: {f} {a[f]!r} vs {b[f]!r}")

    # ---- defs
    dn = {}
    for d in defs:
        dn.setdefault(xl.norm(d["name"]), []).append(d)
    for name, ds in dn.items():
        for a, b in itertools.combinations(ds, 2):
            if xl.norm(a["expr"]) == xl.norm(b["expr"]) or _linked(a, b, ("contrasts", "exception_of")):
                continue
            if xl.provably_disjoint(_atoms(a), _atoms(b)):
                continue
            add("def_conflict", [a["id"], b["id"]],
                f"{name} defined as {a['expr']} and as {b['expr']} with scopes not provably disjoint")

    # ---- rules: contradictions between rules on the same event
    by_on = {}
    for r in rules:
        if r.get("mod", "must") in ("must", "must_not"):
            by_on.setdefault(r["on"], []).append(r)
    for on, rs in by_on.items():
        for a, b in itertools.combinations(rs, 2):
            if a.get("actor") and b.get("actor") and a["actor"] != b["actor"]:
                continue
            if a.get("via") and b.get("via") and a["via"] != b["via"]:
                continue
            aa, ab = set(_atoms(a)), set(_atoms(b))
            if not (aa <= ab or ab <= aa):
                continue                      # overlap not provable -> silent (documented limit)
            if xl.provably_disjoint(aa, ab):
                continue
            why = _contradiction(a, b)
            if not why:
                continue
            if aa == ab:
                add("contradictory_rules", [a["id"], b["id"]], f"on {on} under identical conditions: {why}")
                continue
            ordered = (a.get("group") and a.get("group") == b.get("group") and "seq" in a and "seq" in b
                       and a["seq"] != b["seq"])
            if ordered or _linked(a, b, ("exception_of", "derived_from")):
                continue
            add("unordered_overlap", [a["id"], b["id"]],
                f"on {on}: one condition set contains the other, {why}, and no seq/exception_of says which wins")

    # ---- constraints
    for c in cons:
        f = c["form"]
        if f == "equivalence" and c.get("rules"):
            rs = [units[i] for i in c["rules"] if i in units and units[i]["kind"] == "rule"]
            aspects = [a for a in c["observable"] if a in ("status", "error", "message", "body", "retryable")]
            for a, b in itertools.combinations(rs, 2):
                ra = [e for e in a["then"] if e["do"] == "respond"]
                rb = [e for e in b["then"] if e["do"] == "respond"]
                if not ra or not rb:
                    continue
                for asp in aspects:
                    if ra[0].get(asp) != rb[0].get(asp):
                        add("equivalence_broken", [c["id"], a["id"], b["id"]],
                            f"{c['id']} requires identical {asp}; {a['id']} has {ra[0].get(asp)!r}, "
                            f"{b['id']} has {rb[0].get(asp)!r}")
        elif f == "absence" and c.get("mod", "must") == "must":
            if c["of"] == "guard":
                want = set(xl.conjuncts(c["expr"]))
                for r in by_on.get(c["on"], []):
                    if xl.provably_disjoint(_atoms(c), _atoms(r)):
                        continue
                    if want & set(_atoms(r)) and r.get("mod", "must") == "must":
                        if c.get("via") and r.get("via") and c["via"] != r["via"]:
                            continue
                        if _linked(c, r, ("contrasts", "exception_of")):
                            continue
                        add("absence_contradicted", [c["id"], r["id"]],
                            f"{c['id']} says {c['on']} has no guard {c['expr']}, but {r['id']} requires it")
            elif c["of"] == "transition":
                t = xl.norm(c["target"])
                for r in rules:
                    if r.get("mod", "must") != "must":
                        continue
                    for e in r["then"]:
                        if e["do"] != "set" or e.get("neg") or xl.norm(e["target"]) != t:
                            continue
                        try:
                            to = xl.lit(xl.parse(e["value"]))
                        except xl.Unbound:
                            continue
                        if c.get("to") is not None and to != c["to"]:
                            continue
                        if c.get("to") is None and to == c["from"]:
                            continue
                        frm = []
                        for a in _atoms(r):
                            k = xl.constraints(a)
                            if k and k[0] == t and k[1] in ("==", "in"):
                                frm += k[2] if isinstance(k[2], list) else [k[2]]
                        if c["from"] in frm and not _linked(c, r, ("contrasts", "exception_of", "see")):
                            add("absence_contradicted", [c["id"], r["id"]],
                                f"{c['id']} says no transition of {c['target']} from {c['from']!r} to "
                                f"{c.get('to', 'anything')!r}, but {r['id']} makes it")
            elif c["of"] == "effect" and c.get("on"):
                key = _effect_key(c["effect"])
                for r in by_on.get(c["on"], []):
                    if r.get("mod", "must") != "must" or _linked(c, r, ("contrasts", "exception_of")):
                        continue
                    if xl.provably_disjoint(_atoms(c), _atoms(r)):
                        continue
                    for e in r["then"]:
                        if e.get("neg") or _effect_key(e) != key or key == ("respond",) or key == ("none",):
                            continue
                        if c["effect"].get("to") and e.get("to") and c["effect"]["to"] != e["to"]:
                            continue
                        add("absence_contradicted", [c["id"], r["id"]],
                            f"{c['id']} says {c['on']} never does {' '.join(key)}, but {r['id']} does")
        elif f == "ordering":
            seqs = [(i, units[i].get("seq"), units[i].get("group")) for i in c["seq"]
                    if isinstance(i, str) and i in units and "seq" in units[i]]
            for (ia, sa, ga), (ib, sb, gb) in zip(seqs, seqs[1:]):
                if ga == gb and (sa > sb or (c.get("strict") and sa == sb)):
                    add("ordering_violated", [c["id"], ia, ib], f"{c['id']} puts {ia} before {ib} but seq is {sa} vs {sb}")

    # ---- invariants under term defaults
    invs = [c for c in cons if c["form"] == "invariant" and c.get("mod", "must") == "must"]
    base = Env(v, {})
    for c in invs:
        try:
            if all(base.eval(x) for x in c.get("if", []) or []) and base.eval(c["holds"]) is False:
                add("invariant_violated", [c["id"]], f"{c['holds']} is false under declared term defaults")
        except (xl.Unbound, TypeError, ZeroDivisionError):
            pass

    # ---- examples against defs / rules / invariants
    for ex in units.values():
        if ex["kind"] != "example":
            continue
        given, expect = ex.get("given") or {}, ex.get("expect") or {}
        nexp = {}
        for k, val in expect.items():
            try:
                nexp[xl.norm(k)] = val
            except xl.XError:
                nexp[k] = val
        for tid in ex["of"]:
            t = units.get(tid)
            if not t:
                continue
            env = Env(v, given)
            try:
                if t["kind"] == "def":
                    name = xl.norm(t["name"])
                    if name in nexp and all(env.eval(c) for c in t.get("if", []) or []):
                        got = env.eval(t["expr"])
                        if not _eq(got, nexp[name]):
                            add("example_mismatch", [ex["id"], tid],
                                f"{tid} gives {name} = {got!r}, example {ex['id']} expects {nexp[name]!r}")
                elif t["kind"] == "rule":
                    fires = all(env.eval(c) for c in t.get("if", []) or [])
                    if fires and "resp.status" in nexp and t.get("mod", "must") == "must":
                        for e in t["then"]:
                            if e["do"] == "respond" and not e.get("neg") and not e.get("if") \
                                    and e.get("status") is not None and e["status"] != nexp["resp.status"]:
                                add("example_mismatch", [ex["id"], tid],
                                    f"{tid} responds {e['status']!r}, example {ex['id']} expects {nexp['resp.status']!r}")
                    for e in t["then"]:
                        if e["do"] != "set" or e.get("neg"):
                            continue
                        key = xl.norm(e["target"])
                        if key not in nexp:
                            continue
                        ok = fires and (not e.get("if") or env.eval(e["if"]))
                        if ok:
                            got = env.eval(e["value"])
                        elif key in env.b:
                            got = env.b[key]
                        else:
                            continue
                        if not _eq(got, nexp[key]):
                            add("example_mismatch", [ex["id"], tid],
                                f"{tid} gives {key} = {got!r}, example {ex['id']} expects {nexp[key]!r}")
                elif t["kind"] == "constraint" and t["form"] == "invariant":
                    both = dict(given)
                    both.update(expect)
                    env2 = Env(v, both)
                    if all(env2.eval(c) for c in t.get("if", []) or []) and env2.eval(t["holds"]) is False:
                        add("invariant_violated", [ex["id"], tid], f"{t['holds']} is false for example {ex['id']}")
            except (xl.Unbound, TypeError, ZeroDivisionError, KeyError, IndexError):
                continue
    out.sort(key=lambda f: (f["kind"], f["units"], f["reason"]))
    return out


def example_coverage(v):
    """How many example->target pairs could actually be evaluated (for honest reporting)."""
    done = skipped = 0
    for ex in v.units.values():
        if ex["kind"] != "example":
            continue
        for tid in ex["of"]:
            t = v.units.get(tid)
            if not t:
                continue
            env = Env(v, ex.get("given") or {})
            try:
                if t["kind"] == "def":
                    env.eval(t["expr"])
                elif t["kind"] == "rule":
                    for c in t.get("if", []) or []:
                        env.eval(c)
                    sets = [e for e in t["then"] if e["do"] == "set"]
                    if not sets:
                        raise xl.Unbound("no set effect")
                    for e in sets:
                        env.eval(e["value"])
                else:
                    env.eval(t["holds"])
                done += 1
            except (xl.Unbound, TypeError, ZeroDivisionError, KeyError, IndexError):
                skipped += 1
    return {"evaluated": done, "not_evaluable": skipped}
