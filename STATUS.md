# Workstream status

Actual state only. `done` = artifacts exist and were validated by the lead; `running` = agent launched, no results yet.

| # | Workstream | Phase | State | Output |
|---|---|---|---|---|
| 0 | Workspace, manifest (10 repos pinned), evidence envelope, validator | 0 | done | `repositories/manifest.json`, `observations/EVIDENCE_FORMAT.md`, `scripts/validate_observations.py` |
| A1 | Extraction: actual | 1 | running | `observations/actual/` |
| A2 | Extraction: pocketbase | 1 | running | `observations/pocketbase/` |
| A3 | Extraction: temporal | 1 | running | `observations/temporal/` |
| A4 | Extraction: immich | 1 | running | `observations/immich/` |
| L1 | Lead: validate evidence, independent support-check sample, preliminary taxonomy | 1b | pending | `reports/02-behavioral-primitives.md` (draft) |
| B1 | Model: natural language | 2 | pending | `models/natural-language/` |
| B2 | Model: structured | 2 | pending | `models/structured/` |
| B3 | Model: graph / hybrid | 2 | pending | `models/hybrid/` |
| E1 | Evaluation fixtures + harness (model-blind author) | 3 | pending | `evaluations/` |
| A5–A10 | Held-out extraction: calcom, outline, medusa, redis, fastapi, sentry | 4 | pending | `observations/<repo>/` |
| D1 | Versioning research + evolution experiments | 5 | pending | `experiments/` |
| C1 | Adversarial review | 6 | pending | `evaluations/adversarial/` |
| S | Synthesis, reports 01–08 | 7 | pending | `reports/` |

## Setup notes
- `calcom/cal.com` resolves to `calcom/cal.diy` on GitHub (renamed; redirect followed, recorded in manifest).
- `pocketbase/pocketbase` is flagged archived on GitHub at capture time.
- All clones are depth-1 at the pinned SHA; Phase 5 will fetch specific commit pairs.
