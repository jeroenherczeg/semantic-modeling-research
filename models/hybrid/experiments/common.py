import json, os, sys, shutil, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from adapter import Model  # noqa: E402
DATA = os.path.join(HERE, "..", "data", "discovery.json")
RESULTS = os.path.join(HERE, "results.json")

def fresh_model(tag="exp"):
    d = tempfile.mkdtemp(prefix=f"hybrid-{tag}-")
    m = Model(d)
    m.load(DATA)
    return m, d

def save(section, payload):
    res = json.load(open(RESULTS)) if os.path.exists(RESULTS) else {}
    res[section] = payload
    json.dump(res, open(RESULTS, "w"), indent=1, sort_keys=True)

def obs_rank(m, unit_ids):
    out = []
    for u in unit_ids:
        o = u.rsplit(".", 1)[0]
        if o not in out:
            out.append(o)
    return out
