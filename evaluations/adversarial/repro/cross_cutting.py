#!/usr/bin/env python3
"""Cross-cutting adversarial cases (all three candidates) + attacks on the evaluation procedure.

run from the workspace root:  .venv/bin/python evaluations/adversarial/repro/cross_cutting.py [model ...]
FAIL = the counterexample reproduced (the model / the evaluation failed), PASS = survived.

Cases
  XC-order    : the harness merges branch_a then branch_b. Re-run the 22 conflicting fixture scenarios with
                the merge order reversed. Detection must not depend on order.
  XC-linear   : apply branch_a's changes, commit, apply branch_b's changes, commit -- on ONE branch, no merge.
                The resulting functional state is the one the merge was supposed to block. Does check() on
                that state report anything new (non-info)? If not, the inconsistency is not a property of the
                stored state; it is only visible while two branches happen to be open at the same time.
  XC-fp-proc  : fingerprint of the designer's data in fresh processes with different PYTHONHASHSEED.
  XC-controls : the 8 non-conflicting scenarios, same three procedures (false blocks).
"""
import importlib.util, json, os, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DATA = {"natural-language": "models/natural-language/data/discovery.jsonl",
        "hybrid": "models/hybrid/data/discovery.json",
        "structured": "models/structured/data/discovery.json"}


def load_model_class(name):
    d = ROOT / "models" / name
    sys.path.insert(0, str(d))
    spec = importlib.util.spec_from_file_location("adapter", d / "adapter.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["adapter"] = mod
    spec.loader.exec_module(mod)
    return mod.Model


def fkey(f):
    return (str(f.get("kind")), tuple(sorted(map(str, f.get("units") or []))), str(f.get("reason"))[:160])


def sev(f):
    return str(f.get("severity", f.get("level", ""))).lower()


def fresh(Model, name, tmp, n=[0]):
    n[0] += 1
    wd = Path(tmp) / f"w{n[0]}"
    wd.mkdir()
    m = Model(str(wd))
    m.load(str(ROOT / DATA[name]))
    return m


def apply_all(m, changes):
    errs = 0
    for ch in changes:
        try:
            m.apply(ch)
        except Exception:
            errs += 1
    return errs


def run_merge(Model, name, tmp, enc, order):
    m = fresh(Model, name, tmp)
    for b in ("branch_a", "branch_b"):
        m.checkout("main"); m.branch(b, "main"); m.checkout(b)
        apply_all(m, enc.get(b) or [])
        m.commit(b)
    m.checkout("main")
    r1 = m.merge(order[0], "main")
    if r1.get("conflicts"):
        return True
    r2 = m.merge(order[1], "main")
    return bool(r2.get("conflicts"))


def run_linear(Model, name, tmp, enc):
    m = fresh(Model, name, tmp)
    base = {fkey(f) for f in m.check()}
    m.branch("lin", "main"); m.checkout("lin")
    errs = apply_all(m, enc.get("branch_a") or []); m.commit("a")
    errs += apply_all(m, enc.get("branch_b") or []); m.commit("b")
    new = [f for f in m.check("lin") if fkey(f) not in base and sev(f) not in ("info", "note")]
    strong = [f for f in new if sev(f) in ("", "error", "conflict", "high", "blocking")]
    return bool(new), bool(strong), errs


def one_model(name):
    if name == "fp-child":
        return
    Model = load_model_class(name)
    tmp = tempfile.mkdtemp(prefix=f"atlas-adv-xc-{name}-")
    sc = [json.loads(l) for l in (ROOT / "evaluations/fixtures/change_scenarios.jsonl").read_text().splitlines() if l.strip()]
    enc = json.loads((ROOT / "evaluations/encoded" / name / "change_scenarios.json").read_text())
    res = {}
    for s in sc:
        sid = s["sid"]
        try:
            ab = run_merge(Model, name, tmp, enc[sid], ("branch_a", "branch_b"))
            ba = run_merge(Model, name, tmp, enc[sid], ("branch_b", "branch_a"))
            lin_any, lin_strong, errs = run_linear(Model, name, tmp, enc[sid])
        except Exception as e:
            print(f"ERROR {name} {sid}: {e!r}"[:300]); continue
        res[sid] = dict(expected=s["expected"]["conflict"], kind=s["expected"]["kind"], ab=ab, ba=ba, lin_any=lin_any, lin_strong=lin_strong, lin_apply_errors=errs)
    conf = {k: v for k, v in res.items() if v["expected"]}
    ctrl = {k: v for k, v in res.items() if not v["expected"]}
    n = len(conf)
    ab = sum(v["ab"] for v in conf.values()); ba = sum(v["ba"] for v in conf.values())
    la = sum(v["lin_any"] for v in conf.values()); ls = sum(v["lin_strong"] for v in conf.values())
    differ = sorted(k for k, v in conf.items() if v["ab"] != v["ba"])
    print(f"{'FAIL' if differ else 'PASS'} XC-order[{name}] : conflicts detected merge a->b {ab}/{n}, b->a {ba}/{n}; order-dependent: {differ}")
    # same-unit scenarios are excluded here: applied linearly the second modify legitimately overwrites the first
    conf_all, ab_all = conf, ab
    conf = {k: v for k, v in conf.items() if v["kind"] != "same-unit"}
    n = len(conf); ab = sum(v["ab"] for v in conf.values())
    la = sum(v["lin_any"] for v in conf.values()); ls = sum(v["lin_strong"] for v in conf.values())
    lost = sorted(k for k, v in conf.items() if v["ab"] and not v["lin_strong"])
    print(f"{'FAIL' if lost else 'PASS'} XC-linear[{name}] : (semantic+dependency scenarios only) same end state reached by two sequential commits: check() error-level {ls}/{n}, "
          f"any non-info {la}/{n} (merge detected {ab}/{n}); merge-detected conflicts that are accepted silently (no error-level finding) when applied linearly: {len(lost)} {lost}")
    fb = sorted(k for k, v in ctrl.items() if v["ab"] or v["ba"]); fl = sorted(k for k, v in ctrl.items() if v["lin_any"])
    print(f"{'FAIL' if fb else 'PASS'} XC-controls[{name}] : of {len(ctrl)} compatible scenarios, blocked at merge {fb}; new non-info check finding when applied linearly {len(fl)} {fl}")
    # cross-process fingerprint
    fps = set()
    for seed in ("0", "1", "4242"):
        env = dict(os.environ, PYTHONHASHSEED=seed)
        out = subprocess.run([sys.executable, __file__, "--fp", name], capture_output=True, text=True, env=env, cwd=ROOT)
        fps.add(out.stdout.strip().splitlines()[-1] if out.stdout.strip() else "ERR:" + out.stderr[-200:])
    print(f"{'FAIL' if len(fps) != 1 else 'PASS'} XC-fp-proc[{name}] : fingerprints over 3 processes with different PYTHONHASHSEED: {len(fps)} distinct {sorted(fps)[0][:16]}")
    (ROOT / "evaluations/adversarial/repro/parts").mkdir(parents=True, exist_ok=True)
    (ROOT / f"evaluations/adversarial/repro/parts/cross_cutting_{name}.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    os.chdir(ROOT)
    if len(sys.argv) > 2 and sys.argv[1] == "--fp":
        name = sys.argv[2]
        M = load_model_class(name)
        m = M(tempfile.mkdtemp(prefix="atlas-adv-fp-"))
        m.load(str(ROOT / DATA[name]))
        print(m.fingerprint())
        sys.exit(0)
    names = sys.argv[1:] or list(DATA)
    if len(names) > 1:      # adapters all register as module "adapter": one process per model
        for nm in names:
            r = subprocess.run([sys.executable, __file__, nm], capture_output=True, text=True, cwd=ROOT)
            sys.stdout.write(r.stdout)
            if r.returncode:
                sys.stdout.write(f"ERROR {nm}: {r.stderr[-400:]}\n")
    else:
        one_model(names[0])
