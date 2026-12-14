"""Deterministic sentence splitter used to cut a claim into verbatim spans."""
import re
_SPLIT = re.compile(r'(?<=[.!?])\s+(?=[A-Z`\'"(\[])')

def sentences(claim: str) -> list[str]:
    return [s for s in _SPLIT.split(claim.strip()) if s]
