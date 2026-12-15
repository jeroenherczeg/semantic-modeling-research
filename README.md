# Semantic modeling research (Protoku Atlas)

Isolated research workspace: which representation of software behavior actually works for a versioned
functional specification? See `methodology.md`. Not a production implementation.

- `repositories/manifest.json` — pinned URLs + SHAs (clones are git-ignored; re-create with `git clone` + `git checkout <sha>`)
- `observations/<repo>/` — raw extracted observations (`observations.jsonl`) and per-repo report
- `models/{natural-language,structured,hybrid}/` — competing runnable prototypes
- `evaluations/` — fixtures, harness, adversarial review
- `experiments/` — versioning / evolution experiments
- `results/` — machine-written results
- `reports/` — deliverables 01-08
- `STATUS.md` — actual completion state of each workstream

## Start here
`reports/08-executive-summary.md`, then `reports/06-recommendation.md` and `reports/04-evaluation-results.md`.
All measured numbers are aggregated in `results/summary.json`.

## Second experiment
`experiments/controlled-language/` tests controlled natural language, a governed glossary and typed assertions against this study's natural-language model. Start at `experiments/controlled-language/reports/08-executive-summary.md`.
