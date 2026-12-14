"""X: the small expression language used for every typed leaf (conditions, formulas, values).

Grammar (lowest to highest precedence):
    expr   := or ('implies' or)?
    or     := and ('or' and)*
    and    := not ('and' not)*
    not    := 'not' not | cmp
    cmp    := sum (('=='|'!='|'<'|'<='|'>'|'>='|'in'|'not in') sum)?
    sum    := prod (('+'|'-') prod)*
    prod   := unary (('*'|'/') unary)*
    unary  := '-' unary | post
    post   := atom ('[' expr ']')*
    atom   := NUMBER[UNIT] | STRING | true | false | null
            | IDENT('.'IDENT)* ['(' args ')'] | '(' expr ')' | '[' args ']'

A STRING standing where a boolean is expected (a whole condition, or an operand of and/or/not/implies)
is a *prose atom*: an uninterpreted free-text predicate. It is counted as escape hatch.
AST nodes are tuples: ('num', v, unit) ('str', s) ('const', v) ('sym', name) ('call', name, args)
('idx', base, index) ('list', items) ('un', op, x) ('bin', op, a, b).
"""
import math
import re
from functools import lru_cache

_TOK = re.compile(r"""\s*(?:
    (?P<num>\d+(?:\.\d+)?)(?P<unit>[A-Za-z%]+)?
  | (?P<str>'(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*")
  | (?P<id>[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*)
  | (?P<op>==|!=|<=|>=|[-+*/<>()\[\],])
)""", re.X)
KEYWORDS = {"and", "or", "not", "in", "implies", "true", "false", "null"}
EVALUABLE = {"max", "min", "abs", "ceil", "floor", "round", "clamp", "if", "pow", "len"}
TIME_UNITS = {"ms": 0.001, "s": 1, "min": 60, "h": 3600, "d": 86400}


class XError(ValueError):
    pass


class Unbound(Exception):
    pass


def tokenize(src):
    pos, out = 0, []
    while pos < len(src):
        if src[pos:].strip() == "":
            break
        m = _TOK.match(src, pos)
        if not m or m.end() == pos:
            raise XError(f"cannot tokenize at {pos}: {src[pos:pos+20]!r} in {src!r}")
        pos = m.end()
        if m.group("num") is not None:
            v = float(m.group("num")) if "." in m.group("num") else int(m.group("num"))
            out.append(("num", v, m.group("unit")))
        elif m.group("str") is not None:
            s = m.group("str")[1:-1]
            out.append(("str", re.sub(r"\\(.)", r"\1", s)))
        elif m.group("id") is not None:
            i = m.group("id")
            out.append(("kw", i) if i in KEYWORDS else ("id", i))
        else:
            out.append(("op", m.group("op")))
    return out


class _P:
    def __init__(self, src):
        self.src, self.t, self.i = src, tokenize(src), 0

    def peek(self, k=0):
        return self.t[self.i + k] if self.i + k < len(self.t) else ("eof", None)

    def take(self):
        tok = self.peek()
        self.i += 1
        return tok

    def accept(self, kind, val):
        if self.peek()[0] == kind and self.peek()[1] == val:
            self.i += 1
            return True
        return False

    def expect(self, kind, val):
        if not self.accept(kind, val):
            raise XError(f"expected {val!r} at token {self.i} in {self.src!r}")

    def expr(self):
        a = self.or_()
        if self.accept("kw", "implies"):
            a = ("bin", "implies", a, self.or_())
        return a

    def or_(self):
        a = self.and_()
        while self.accept("kw", "or"):
            a = ("bin", "or", a, self.and_())
        return a

    def and_(self):
        a = self.not_()
        while self.accept("kw", "and"):
            a = ("bin", "and", a, self.not_())
        return a

    def not_(self):
        if self.peek() == ("kw", "not") and self.peek(1) != ("kw", "in"):
            self.take()
            return ("un", "not", self.not_())
        return self.cmp()

    def cmp(self):
        a = self.sum()
        tok = self.peek()
        if tok[0] == "op" and tok[1] in ("==", "!=", "<", "<=", ">", ">="):
            self.take()
            return ("bin", tok[1], a, self.sum())
        if tok == ("kw", "in"):
            self.take()
            return ("bin", "in", a, self.sum())
        if tok == ("kw", "not") and self.peek(1) == ("kw", "in"):
            self.take(); self.take()
            return ("bin", "not in", a, self.sum())
        return a

    def sum(self):
        a = self.prod()
        while self.peek()[0] == "op" and self.peek()[1] in "+-":
            op = self.take()[1]
            a = ("bin", op, a, self.prod())
        return a

    def prod(self):
        a = self.unary()
        while self.peek()[0] == "op" and self.peek()[1] in "*/":
            op = self.take()[1]
            a = ("bin", op, a, self.unary())
        return a

    def unary(self):
        if self.accept("op", "-"):
            return ("un", "-", self.unary())
        return self.post()

    def post(self):
        a = self.atom()
        while self.accept("op", "["):
            ix = self.expr()
            self.expect("op", "]")
            a = ("idx", a, ix)
        return a

    def args(self, close):
        items = []
        if self.accept("op", close):
            return items
        while True:
            items.append(self.expr())
            if self.accept("op", close):
                return items
            self.expect("op", ",")

    def atom(self):
        tok = self.take()
        if tok[0] == "num":
            return ("num", tok[1], tok[2])
        if tok[0] == "str":
            return ("str", tok[1])
        if tok[0] == "kw" and tok[1] in ("true", "false", "null"):
            return ("const", {"true": True, "false": False, "null": None}[tok[1]])
        if tok[0] == "id":
            if self.accept("op", "("):
                return ("call", tok[1], self.args(")"))
            return ("sym", tok[1])
        if tok == ("op", "("):
            a = self.expr()
            self.expect("op", ")")
            return a
        if tok == ("op", "["):
            return ("list", self.args("]"))
        raise XError(f"unexpected token {tok!r} in {self.src!r}")


@lru_cache(maxsize=20000)
def parse(src):
    if not isinstance(src, str) or not src.strip():
        raise XError(f"empty or non-string expression: {src!r}")
    p = _P(src)
    a = p.expr()
    if p.peek()[0] != "eof":
        raise XError(f"trailing tokens at {p.i} in {src!r}")
    return a


_PREC = {"implies": 0, "or": 1, "and": 2, "==": 4, "!=": 4, "<": 4, "<=": 4, ">": 4, ">=": 4, "in": 4,
         "not in": 4, "+": 5, "-": 5, "*": 6, "/": 6}


def unparse(n, parent=-1):
    k = n[0]
    if k == "num":
        v = n[1]
        return (str(int(v)) if float(v).is_integer() and not isinstance(v, float) else repr(v)) + (n[2] or "")
    if k == "str":
        return "'" + n[1].replace("\\", "\\\\").replace("'", "\\'") + "'"
    if k == "const":
        return {True: "true", False: "false", None: "null"}[n[1]]
    if k == "sym":
        return n[1]
    if k == "call":
        return n[1] + "(" + ", ".join(unparse(a) for a in n[2]) + ")"
    if k == "idx":
        return unparse(n[1], 9) + "[" + unparse(n[2]) + "]"
    if k == "list":
        return "[" + ", ".join(unparse(a) for a in n[1]) + "]"
    if k == "un":
        if n[1] == "not":
            s = "not " + unparse(n[2], 3)
            return "(" + s + ")" if parent > 3 else s
        return "-" + unparse(n[2], 8)
    op = n[1]
    p = _PREC[op]
    s = f"{unparse(n[2], p)} {op} {unparse(n[3], p + 1)}"
    return "(" + s + ")" if p < parent else s


def norm(src):
    """Canonical text of an expression (whitespace/paren-insensitive)."""
    return unparse(parse(src))


def walk(n):
    yield n
    k = n[0]
    if k == "call":
        for a in n[2]:
            yield from walk(a)
    elif k == "idx":
        yield from walk(n[1]); yield from walk(n[2])
    elif k == "list":
        for a in n[1]:
            yield from walk(a)
    elif k == "un":
        yield from walk(n[2])
    elif k == "bin":
        yield from walk(n[2]); yield from walk(n[3])


def symbols(src):
    return sorted({n[1] for n in walk(parse(src)) if n[0] == "sym"})


def functions(src):
    return sorted({n[1] for n in walk(parse(src)) if n[0] == "call"})


def opaque_functions(src):
    return [f for f in functions(src) if f not in EVALUABLE]


def prose_atoms(src):
    """Free-text predicates: strings in boolean position."""
    out = []

    def rec(n, boolean):
        if n[0] == "str" and boolean:
            out.append(n[1])
        elif n[0] == "un" and n[1] == "not":
            rec(n[2], True)
        elif n[0] == "bin" and n[1] in ("and", "or", "implies"):
            rec(n[2], True); rec(n[3], True)
    rec(parse(src), True)
    return out


def conjuncts(src):
    """Flatten top-level 'and' into canonical atom strings."""
    out = []

    def rec(n):
        if n[0] == "bin" and n[1] == "and":
            rec(n[2]); rec(n[3])
        else:
            out.append(unparse(n))
    rec(parse(src))
    return out


def lit(n):
    """Literal value of a node or raise Unbound."""
    if n[0] == "num":
        return n[1] * TIME_UNITS[n[2]] if n[2] in TIME_UNITS else n[1]
    if n[0] in ("str", "const"):
        return n[1]
    if n[0] == "un" and n[1] == "-":
        return -lit(n[2])
    if n[0] == "list":
        return [lit(a) for a in n[1]]
    raise Unbound(unparse(n))


def evaluate(src_or_node, env):
    """Evaluate with env: {canonical symbol/indexed-symbol text -> python value}. Raises Unbound."""
    n = parse(src_or_node) if isinstance(src_or_node, str) else src_or_node
    k = n[0]
    if k in ("num", "str", "const"):
        return lit(n)
    if k in ("sym", "idx"):
        key = unparse(n)
        if key in env:
            return env[key]
        raise Unbound(key)
    if k == "list":
        return [evaluate(a, env) for a in n[1]]
    if k == "un":
        v = evaluate(n[2], env)
        return (not v) if n[1] == "not" else -v
    if k == "call":
        name = n[1]
        if name not in EVALUABLE:
            key = unparse(n)
            if key in env:
                return env[key]
            raise Unbound(key)
        if name == "if":
            return evaluate(n[2][1], env) if evaluate(n[2][0], env) else evaluate(n[2][2], env)
        a = [evaluate(x, env) for x in n[2]]
        if name == "max": return max(a)
        if name == "min": return min(a)
        if name == "abs": return abs(a[0])
        if name == "ceil": return math.ceil(a[0] - 1e-12)
        if name == "floor": return math.floor(a[0] + 1e-12)
        if name == "round": return math.floor(a[0] + 0.5)
        if name == "clamp": return max(a[1], min(a[2], a[0]))
        if name == "pow": return a[0] ** a[1]
        if name == "len": return len(a[0])
    op = n[1]
    if op == "and":
        return bool(evaluate(n[2], env)) and bool(evaluate(n[3], env))
    if op == "or":
        try:
            if evaluate(n[2], env):
                return True
        except Unbound:
            if evaluate(n[3], env):
                return True
            raise
        return bool(evaluate(n[3], env))
    if op == "implies":
        return (not evaluate(n[2], env)) or bool(evaluate(n[3], env))
    a, b = evaluate(n[2], env), evaluate(n[3], env)
    if op == "==": return a == b
    if op == "!=": return a != b
    if op == "in": return a in b
    if op == "not in": return a not in b
    if a is None or b is None:
        raise Unbound("null in arithmetic")
    if op == "<": return a < b
    if op == "<=": return a <= b
    if op == ">": return a > b
    if op == ">=": return a >= b
    if op == "+": return a + b
    if op == "-": return a - b
    if op == "*": return a * b
    if op == "/": return a / b
    raise XError(op)


# ---- disjointness of conjunctions (sound but incomplete: True only when provable) -------------
class _Dom:
    def __init__(self):
        self.allowed = None      # set of literals or None
        self.excluded = set()
        self.lo = (-math.inf, False)   # (value, strict)
        self.hi = (math.inf, False)
        self.empty = False

    def add(self, op, v):
        if op == "==":
            op, v = "in", [v]
        if op == "!=":
            op, v = "not in", [v]
        if op == "in":
            s = set(_h(x) for x in v)
            self.allowed = s if self.allowed is None else self.allowed & s
        elif op == "not in":
            self.excluded |= set(_h(x) for x in v)
        elif isinstance(v, (int, float)) and not isinstance(v, bool):
            if op in (">", ">="):
                c = (v, op == ">")
                if c[0] > self.lo[0] or (c[0] == self.lo[0] and c[1]):
                    self.lo = c
            else:
                c = (v, op == "<")
                if c[0] < self.hi[0] or (c[0] == self.hi[0] and c[1]):
                    self.hi = c

    def is_empty(self):
        if self.lo[0] > self.hi[0] or (self.lo[0] == self.hi[0] and (self.lo[1] or self.hi[1])):
            return True
        if self.allowed is not None:
            ok = [x for x in self.allowed if x not in self.excluded and self._in_range(x)]
            return not ok
        return False

    def _in_range(self, x):
        if isinstance(x, bool) or not isinstance(x, (int, float)):
            return self.lo[0] == -math.inf and self.hi[0] == math.inf
        if x < self.lo[0] or (x == self.lo[0] and self.lo[1]):
            return False
        if x > self.hi[0] or (x == self.hi[0] and self.hi[1]):
            return False
        return True


def _h(x):
    return ("b", x) if isinstance(x, bool) else x


_FLIP = {"<": ">", "<=": ">=", ">": "<", ">=": "<=", "==": "==", "!=": "!="}


def constraints(atom_src):
    """Atom -> (key, op, literal) when it has the shape `<expr> op <literal>` (or bare boolean)."""
    n = parse(atom_src)
    if n[0] == "un" and n[1] == "not" and n[2][0] != "str":
        return (unparse(n[2]), "==", False)
    if n[0] in ("sym", "idx", "call"):
        return (unparse(n), "==", True)
    if n[0] == "bin" and n[1] in ("==", "!=", "<", "<=", ">", ">=", "in", "not in"):
        for lhs, rhs, op in ((n[2], n[3], n[1]), (n[3], n[2], _FLIP.get(n[1]))):
            if op is None:
                continue
            try:
                return (unparse(lhs), op, lit(rhs))
            except Unbound:
                continue
    return None


def provably_disjoint(atoms_a, atoms_b):
    """True iff the two conjunctions cannot both hold, as far as literal comparisons show."""
    doms = {}
    plain = {"a": set(), "b": set()}
    for side, atoms in (("a", atoms_a), ("b", atoms_b)):
        for a in atoms:
            c = constraints(a)
            if c is None:
                plain[side].add(norm(a))
                continue
            doms.setdefault(c[0], _Dom()).add(c[1], c[2])
    if any(d.is_empty() for d in doms.values()):
        return True
    return any(negate(x) in plain["b"] for x in plain["a"])   # syntactic negation of an uninterpreted atom


def negate(src):
    n = parse(src)
    if n[0] == "un" and n[1] == "not":
        return unparse(n[2])
    flip = {"==": "!=", "!=": "==", "<": ">=", ">=": "<", ">": "<=", "<=": ">", "in": "not in", "not in": "in"}
    if n[0] == "bin" and n[1] in flip:
        return unparse(("bin", flip[n[1]], n[2], n[3]))
    return unparse(("un", "not", n))
