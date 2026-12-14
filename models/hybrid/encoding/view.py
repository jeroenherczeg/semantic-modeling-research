import json,sys
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split import sentences
repo=sys.argv[1]
for l in open(sys.argv[2] if len(sys.argv) > 2 else 'observations/_combined/discovery.jsonl'):
    r=json.loads(l)
    if r['repo']!=repo: continue
    kinds=','.join(sorted(set(e['kind'] for e in r['evidence'])))
    print(f"@ {r['id']} [{r['epistemic']}/{r['intent']}] ev={len(r['evidence'])}:{kinds}")
    for i,s in enumerate(sentences(r['claim'])): print(f"  {i}: {s}")
    for k,t in (('U','uncertainty'),('C','conflicts'),('H','hard_to_model')):
        if r.get(t): print(f"  {k}: {r[t]}")
    if r.get('detail'): print("  D: "+json.dumps(r['detail'],ensure_ascii=False))
