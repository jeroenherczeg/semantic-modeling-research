"""Variant C (ubiquitous-language): controlled-language statements on the first study's natural-language engine.
All behaviour is in ../common/engine.py (a subclass of models/natural-language/adapter.py:Model)."""
import importlib.util
import sys
from pathlib import Path

_p = Path(__file__).resolve().parents[1] / "common" / "engine.py"
_m = sys.modules.get("cl_common_engine")
if _m is None:
    _s = importlib.util.spec_from_file_location("cl_common_engine", _p)
    _m = importlib.util.module_from_spec(_s)
    sys.modules["cl_common_engine"] = _m
    _s.loader.exec_module(_m)


class Model(_m.CLModel):
    VARIANT = "C"
