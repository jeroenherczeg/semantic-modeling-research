# Common contract for candidate representations (experimental)

Every candidate lives in `models/<name>/` and must be runnable with the workspace venv
(`.venv/bin/python`, Python 3.13; stdlib + sqlite3 always available; numpy, scikit-learn, rank-bm25,
networkx, sentence-transformers with `BAAI/bge-small-en-v1.5` are installed — use them only if you can justify the need).
No LLM calls at runtime: everything in the adapter must be deterministic code over stored data.
Turning source observations into your representation ("encoding") is done by you, by hand, and saved as data files.

## Files
- `DESIGN.md` — the representation, precise enough that a *different* person can encode a new observation or an edit with it. Include an explicit list of what it cannot express.
- `ENCODING_GUIDE.md` — step-by-step instructions + 3 worked examples for encoding a new observation and for encoding a change.
- `data/discovery.<ext>` — your encoding of ALL observations in `observations/_combined/discovery.jsonl` (153). If you leave any out, list id + reason in `data/NOT_ENCODED.md`. Record your encoding effort honestly (count of units, where you had to bend the representation).
- `adapter.py` — class `Model` below.
- `demo.py` — runs the 8 required demonstrations end to end and prints results.
- `tests/` — your own tests.

A "unit" is whatever your smallest addressable stored item is. One observation may become several units and vice versa; you must keep the mapping.

```python
class Model:
    def __init__(self, workdir: str): ...            # empty store in workdir (sqlite/file based)
    def load(self, encoded_path: str) -> str: ...    # ingest an encoded data file on the current branch, commit, return revision id
    # --- exact access (on the checked-out ref unless ref given)
    def unit_ids(self, ref=None) -> list[str]: ...
    def get(self, unit_id: str, ref=None) -> dict: ...                 # exact stored content incl. modality, conditions, uncertainty
    def units_for_observation(self, obs_id: str, ref=None) -> list[str]: ...
    def observations_for_unit(self, unit_id: str, ref=None) -> list[str]: ...
    def provenance(self, unit_id: str, ref=None) -> list[dict]: ...    # evidence entries (path, lines, sha, kind, quote)
    # --- retrieval
    def search(self, query: str, k: int = 10, ref=None) -> list[str]: ...          # free-text question -> ranked unit ids
    def related(self, unit_id: str, k: int = 10, ref=None) -> list[dict]: ...      # [{unit_id, relation, why}]
    # --- projection: deterministic rendering from stored data only, each line/section tagged with the unit ids it came from
    def render(self, unit_ids: list[str], view: str, ref=None) -> str: ...         # view in {"spec", "scenarios", "agent_context"}
    # --- versioning
    def current(self) -> str: ...                                      # current revision id
    def branch(self, name: str, from_ref: str = "main") -> None: ...
    def checkout(self, ref: str) -> None: ...                          # branch name or revision id
    def apply(self, change: dict) -> list[str]: ...                    # model-native change on current branch (add/modify/remove); returns affected unit ids
    def commit(self, message: str, meta: dict | None = None) -> str: ...  # meta may carry e.g. git commit links; returns new immutable revision id
    def diff(self, ref_a: str, ref_b: str) -> list[dict]: ...          # [{unit_id, kind: added|removed|modified, summary}]
    def merge(self, source: str, target: str = "main") -> dict: ...    # three-way; {"revision": str|None, "conflicts": [{"units": [...], "kind": str, "reason": str}]}
    def check(self, ref=None) -> list[dict]: ...                       # consistency findings on one revision: [{"units": [...], "kind": str, "reason": str}]
    def fingerprint(self, ref=None) -> str: ...                        # stable hash of the full functional state at ref (for exact historical reconstruction)
```

## The 8 demonstrations (`demo.py`)
1 store a behavior · 2 retrieve it exactly · 3 retrieve related behaviors · 4 reconstruct a readable specification ·
5 generate acceptance scenarios · 6 express conditional rules · 7 record uncertainty · 8 version and modify a behavior.

## What will be evaluated later (you will not see the fixtures in advance)
Information preservation against per-observation fact checklists; retrieval of the right units for source-grounded
questions, including questions the dataset cannot answer; projection fidelity (nothing unsupported added);
branch isolation; three-way merge; detection of conflicting changes that touch *different* units; consistency
checking of seeded contradictions; exact reconstruction of historical revisions; then all of it again on six
held-out repositories encoded by someone else using only your DESIGN.md and ENCODING_GUIDE.md.
Changes will arrive in neutral form (`op: add|modify|remove`, target observation id, new natural-language claim)
and be translated into your native change format by a separate encoder following your guide.
