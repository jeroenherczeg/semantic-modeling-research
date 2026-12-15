#!/usr/bin/env python3
"""Thin wrapper around the lead's detect.py (imported unmodified). Two deviations, both forced by the rule that
nothing outside evaluations/adversarial/ may be written:
  1. the LLM/embedding cache directory is evaluations/adversarial/cache (detect.CACHE), not conflicts/cache;
  2. case metadata (case_id, repo, shape) is read from <views-dir>/cases_public.jsonl when that file exists,
     because detect.py hard-wires conflicts/cases_public.jsonl, which does not know the adversary's case ids.
Retrieval, prompts, judge, verification, deterministic methods and params.json are the lead's code and values."""
import os, sys
from pathlib import Path
ADV = Path(__file__).resolve().parents[1]
CONF = ADV.parent / "conflicts"
sys.path.insert(0, str(CONF))
import detect
detect.CACHE = str(ADV / "cache")
os.makedirs(detect.CACHE, exist_ok=True)
_init = detect.View.__init__
def _patched(self, variant, views_dir=None):
    _init(self, variant, views_dir)
    p = os.path.join(views_dir or "", "cases_public.jsonl")
    if views_dir and os.path.exists(p):
        self.cases = {c["case_id"]: c for c in detect.read_jsonl(p)}
detect.View.__init__ = _patched
if __name__ == "__main__":
    detect.main()
