# Evidence envelope (experimental — NOT an Atlas schema)

One observation per line in `observations/<repo>/observations.jsonl`.
Only the envelope is fixed. Everything about *how the behavior is described* is up to the researcher.

```json
{
  "id": "ACT-007",                      // <PREFIX>-<nnn>, stable, never reused
  "repo": "actual",                     // manifest key
  "sha": "<40-hex commit>",             // from repositories/manifest.json
  "claim": "free-form natural-language statement of the behavior, with every condition/exception you found",
  "evidence": [                         // >= 1 entry; an observation with no evidence must be epistemic=unknown
    {
      "path": "packages/x/src/y.ts",    // relative to the repo root
      "lines": "120-134",               // 1-based inclusive, at the pinned sha
      "kind": "test",                   // doc | test | code | api-schema | comment | changelog | config
      "test_id": "optional test name",
      "quote": "short VERBATIM excerpt (<= 200 chars, single line or contiguous lines) taken from inside that range"
    }
  ],
  "epistemic": "explicit",              // explicit = a source states/asserts it; inferred = you derived it; unknown = you could not establish it (record the open question as the claim)
  "intent": "intended",                 // intended = docs/tests/spec say it should; observed = only the implementation does it; unclear
  "researcher": "A-actual",
  "uncertainty": "free text, or empty",
  "conflicts": "free text / other observation ids, or empty",
  "hard_to_model": "why this resists a plain requirement sentence, or empty",
  "detail": { }                         // OPTIONAL and unconstrained: structure it however this behavior naturally wants (actors, triggers, states, numbers, timing ...). Different observations may use different shapes.
}
```

Rules
- `quote` is machine-checked against the file at the pinned SHA (`scripts/validate_observations.py`). Copy it, do not paraphrase.
- Do not pad. Fewer well-evidenced observations beat forty weak ones. Record `unknown` observations where you looked for a rule and could not find one.
- Keep every condition, modality (must / may / must not / only if / at most once / eventually) and number exactly as the source has it.
