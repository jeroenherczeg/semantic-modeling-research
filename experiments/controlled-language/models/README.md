# Models for variants B, C, D (controlled-language experiment)

Three thin models that put controlled-language statements on the **first study's natural-language engine**
(`models/natural-language/adapter.py`, imported by path and subclassed; not copied, not modified).

| variant | folder | input per repo | status on 2026-12-15 |
|---|---|---|---|
| B controlled syntax only | `syntax-only/` | `statements.jsonl` | built and measured (discovery, team A) |
| C + governed vocabulary | `ubiquitous-language/` | `statements_C.jsonl` + `glossary/<set>/<repo>.json` | built and measured (discovery, team A; **the input files were still being rewritten while this ran**, last seen change 13:40:17, build taken right after) |
| D + typed assertions | `typed-extensions/` | `statements_D.jsonl` + glossary | **input did not exist**; code path tested only on synthetic input (see "Not verified") |

```
models/run_all.sh discovery        # rebuild + harness + contexts + renders + control, every variant whose input exists
models/run_all.sh heldout          # same on normalized/heldout/<repo>/, observations/_heldout/sample.jsonl, glossary/heldout/
```

Files: `common/engine.py` (the subclass `CLModel`), `common/build.py` (statements -> engine units),
`common/export.py` (QA contexts, fidelity renders, retrieval counted two ways), `common/summary.py`,
`<variant>/adapter.py` (6 lines: `class Model(CLModel)`), `<variant>/data/<set>.jsonl` + `.build.json` (built, with counts and sha256).
A variant whose input is missing is skipped with the list of missing files; an older build of it is renamed `*.stale`.

## What is identical to the natural-language engine

Inherited unchanged: SQLite content-addressed store, revisions, branches, `apply`, `commit`, `diff`, three-way `merge`,
`check`, `fingerprint`, `get`, `provenance`, `related`, `observations_for_unit`, tokenizer and stemmer, BM25 parameters and field weights
(title 3, text 2, notes 1, evidence quote/path 0.5), bge-small-en-v1.5 embeddings of `title + ". " + text`,
reciprocal-rank fusion (k = 60, top 50 of each), abstention threshold (best cosine < 0.65), all thresholds of the lexical contradiction check.
`search()` is the engine's method, not overridden.

## What differs

| | natural-language model (A) | B / C / D |
|---|---|---|
| unit | one prose unit per observation + attached caveat / conflict / scenario units ("family") | one unit per statement (`sid`); every unit is its own family |
| title | hand-written title on every unit (BM25 weight 3, also embedded) | none (the normalized data has none); the embedded text is `". " + text` |
| `notes` (searched, weight 1) | hand-encoded `detail` lines of the observation | verbatim source text attached to the statement: `uncertainty_notes`, `source_conflict`, `rationale`, `examples`; the observation's `residual` on its first statement |
| caveats / conflicts | separate units, searched as part of the family at half weight | fields of the statement (above) |
| links | cross-observation links written by the encoder | the statement's `relations` whose target is a statement (428 of 462); the 34 that point at an observation id stay in `cl.relations` and are rendered, but are not engine links. All relations are within one observation: **there are no cross-observation links** |
| engine `modality` | hand-tagged | mapped only where the vocabulary means the same (MUST, MUST NOT, MAY, NOT GUARANTEED, DEFINITION, UNKNOWN); OBSERVED, OBSERVED NOT, CAN, SHOULD, SHOULD NOT, NONE have no engine tag. The statement's own modality is stored verbatim in `cl.modality` and is what gets rendered |
| `kind` | assertion / question / caveat / conflict / scenario | `question` if the statement's epistemic status is `unknown`, else `assertion` (the engine's check requires this pairing) |
| evidence | on the primary unit | the observation's whole evidence list copied onto **each** of its statements (the normalized data does not say which statement an evidence entry supports) |
| render | per unit | **overridden**: per observation, all sibling statements, see below |
| extra | | `units_for_observation` in reading order (n1, n2, ... n10); `search_observations(query, k, with_hits=False)` |
| C, D only | | glossary names + aliases of terms mapped `exact`/`alias`/`subtype` (and not already in the text) are added to the BM25 bag with the weight of a note and appended to the embedded text; `related`, `ambiguous`, `unmapped` mappings are not expanded. Switches `CL_EXPAND_BM25=0`, `CL_EXPAND_DENSE=0` |

Stored per unit besides the engine fields: `cl` (every field of the statement not mapped to an engine field, verbatim: pattern, modality,
confidence, status_basis, source_spans, assumptions, ambiguities, uncertainty_notes, source_conflict, source_voice, rationale, examples,
relations, B's invented concept ids as `local_terms`), `cl_obs` (the observation record: normalizable, residual, dropped, notes, decisions),
for C/D `terms` (surface, concept id, mapping + glossary name, kind, context, definition, aliases, status), `search_expansion`,
for D `typed`. No title, tag, link or scenario is created by the builder.

### Views (`render`)

Every view prints **all** statements of each observation that a requested unit belongs to, in reading order; each statement line carries
modality, epistemic and intent status, the normalizer's confidence, and the same warning phrases the natural-language model uses
("inferred, not stated by a source", "implementation behaviour; no source states it is intended", "OPEN QUESTION, not established").
Under each statement: typed assertions (D), uncertainty, source disagreement, rationale, examples (source text), assumptions and
ambiguities (labelled as added by the normalizer), relations. Per observation: residual text verbatim, labelled as not normalized and without status.

- `spec`: the above as a numbered list + evidence locations once per observation. No glossary text (it is not in the observation).
- `agent_context`: the above; requested statements are marked `>>` when siblings were added; for C/D one closing section "Terms used above":
  per glossary term its id, name, kind, glossary status when not approved, definition, aliases, the wordings it was mapped from, and for
  `subtype` / `related` / `ambiguous` mappings the mapping and the normalizer's mapping note. Unmapped wordings are listed on one line without definition.
- `scenarios`: the same statements restated as "Verify" items, marked DERIVED. No Given/When/Then is produced.
- **Not rendered:** the text of passages the normalizer put under `dropped` (21 observations, 22 passages, mostly method notes). The render says how many passages were left out and why, not what they said. Rendering them would credit the variant with content the normalization chose not to carry. The normalizer's free-text `notes` per observation and B's invented concept ids are stored but not rendered.

## Sizes and times (discovery, team A, 153 observations)

| | natural-language (A) | B syntax-only | C ubiquitous-language | D |
|---|---|---|---|---|
| units | 320 (153 primary + 167 attached) | 837 statements | 837 statements | not built |
| encoded data file | 420,649 B | 2,368,848 B | 3,913,969 B | |
| store after load (harness `store_bytes`) | 720,896 B | 3,649,536 B | 4,677,632 B | |
| store after embedding all units | 1,011,712 B | 5,328,896 B | 6,356,992 B | |
| load (harness) | 0.013 s | 0.05 s | 0.065 s | |
| first search (loads the encoder on a GPU and embeds every unit) | 3.3 s | 3.8 s | 3.7 s | |
| `check()` | 0.087 s | 0.20 s | 0.22 s | |
| engine check findings above info level | 1 | 93 | 94 | |

Where B's bytes go: statement text 109 KB; statement metadata (`cl`) 536 KB; observation record repeated on each statement 523 KB
(92 KB if stored once); evidence repeated on each statement 858 KB (150 KB if stored once). The 5.6x data file is mostly this repetition
and says little about the representation itself. C adds 1.35 MB of term records, because the glossary definition is copied into every
mention (3,098 mentions, 2,767 of them resolved in the glossary, 331 unmapped) instead of being stored once per term.
C's text differs from B's in 123 of 837 statements. 736 statements get alias expansion, 4.5 strings on average
(61 KB of added search text against 108 KB of statement text).

The synthetic D test build was 3.03 MB; the real size is unknown.

## Results (discovery, 52 answerable questions, 19 of them paraphrased)

How the harness counts a hit: it takes `search(question, k=10)`, maps each returned **unit** to its observations and reports the first
rank at which a gold observation appears. For B several of the ten slots are statements of the same observation (on average 5.0 distinct
observations in the top ten, against 8.9 for the natural-language model), so hit@k over units is a stricter test for B. Both counts:

| engine search | hit@1 | hit@3 | hit@5 | hit@10 | paraphrased hit@1/3/5/10 |
|---|---|---|---|---|---|
| A natural-language, ranked units (harness; reproduces the stored first-study numbers) | 42 | 46 | 48 | 49 | 11 / 13 / 15 / 16 |
| A natural-language, distinct observations | 42 | 46 | 49 | 49 | 11 / 13 / 16 / 16 |
| B, ranked statements (harness) | 38 | 46 | 47 | 51 | 10 / 13 / 14 / 18 |
| B, distinct observations | 38 | 47 | 49 | 51 | 10 / 14 / 16 / 18 |
| C, ranked statements (harness) | 38 | 47 | 48 | 50 | 10 / 14 / 15 / 17 |
| C, distinct observations | 38 | 47 | 49 | 51 | 10 / 14 / 16 / 18 |
| C without alias expansion, ranked statements | 37 | 45 | 47 | 51 | 9 / 12 / 14 / 18 |
| C without alias expansion, distinct observations | 37 | 46 | 48 | 51 | 9 / 13 / 15 / 18 |
| C, expansion in BM25 only, distinct observations | 38 | 46 | 49 | 51 | 9 / 13 / 16 / 18 |
| C, expansion in embeddings only, distinct observations | 38 | 46 | 48 | 51 | 9 / 13 / 15 / 18 |

Other harness output for B and C: fingerprint reproducible; 837/837 units read back identically and with provenance; unanswerable questions
with an empty result 0/20 (A: 0/20); all gold observations of a multi-gold question among the top ten units B 8/13, C 10/13 (A: 11/13),
among the top ten distinct observations B 13/13, C 12/13 (A: 12/13), among the top five distinct observations B 7/13, C 9/13 (A: 8/13);
`scenarios` and `contradictions` sections are `null` (no encoded edits exist for these models: expected).

Shared-retriever control (`evaluations/retrieval/control.py` -> `control_discovery.json`), hits over distinct observations, n = 52:

| surface | docs | BM25 @1/3/5 | embedding @1/3/5 | fused @1/3/5 | paraphrased fused @1/3/5 (n = 19) |
|---|---|---|---|---|---|
| a raw claim | 153 | 38 / 46 / 46 | 36 / 46 / 48 | 40 / 48 / 48 | 10 / 15 / 15 |
| b natural-language render(spec) | 153 | 30 / 43 / 44 | 33 / 42 / 46 | 32 / 41 / 47 | 6 / 10 / 14 |
| c B, one document per statement | 837 | 31 / 41 / 45 | 33 / 43 / 46 | 33 / 45 / 49 | 8 / 13 / 16 |
| c B, statements joined per observation | 153 | 35 / 44 / 46 | 36 / 43 / 45 | 39 / 44 / 47 | 10 / 12 / 14 |
| c B render(spec) per observation | 153 | 34 / 43 / 46 | 23 / 36 / 38 | 34 / 41 / 45 | 5 / 11 / 14 |
| d C, one document per statement | 837 | 31 / 41 / 45 | 33 / 43 / 46 | 34 / 45 / 49 | 8 / 13 / 16 |
| d C, statements joined per observation | 153 | 35 / 45 / 47 | 36 / 42 / 46 | 39 / 44 / 49 | 10 / 12 / 16 |
| e C + alias expansion, per statement | 837 | 36 / 44 / 46 | 34 / 45 / 48 | 40 / 45 / 49 | 12 / 14 / 16 |
| e C + alias expansion, joined per observation | 153 | 34 / 43 / 47 | 35 / 41 / 44 | 36 / 46 / 50 | 8 / 16 / 17 |
| d C render(spec) per observation | 153 | 36 / 43 / 47 | 20 / 33 / 38 | 36 / 42 / 46 | 8 / 11 / 15 |
| f D | | not built | | | |

Mean document length in characters: raw claim 388; A render 1,510; B statement 127, joined 701, render 2,936; C statement 128, joined 708,
with expansion 204 / 1,122, render 3,344. The embedding model reads at most 512 tokens, so the B and C `render(spec)` rows are truncated
(their embedding columns are low for that reason) while A's render mostly fits.

The control's fused numbers for (a) and (b) differ by one question from `results/control_retrieval.json` (40 vs 39, 32 vs 33 at rank 1)
because ties are broken with a stable sort here.

Context for question answering (`evaluations/retrieval/qa_context/<model>/<set>/<qid>.txt`): `render(agent_context)` of the top five
distinct observations. The harness applies **no character cap** to any model, so none is applied here.

| mean characters per context | |
|---|---|
| A, as judged in the first study (top five units; `results/discovery/natural-language/qa/`) | 4,944 |
| A, top five distinct observations (computed, not written) | 5,351 |
| B, harness (`render` of the top five statements, on average fewer than five observations) | 7,737 |
| B, top five distinct observations (the files for the QA evaluation) | 13,325 (min 9,173, max 19,831) |
| C, harness | 16,221 |
| C, top five distinct observations (the files for the QA evaluation) | 26,925 (min 15,522, max 37,956) |

Of C's 26.9k characters, about 11.3k are the "Terms used above" section (32 terms per context on average); the statement part is 15.6k
against B's 13.3k because the C statements carry additional recorded term ambiguities.

Fidelity renders (`evaluations/fidelity/renders/<model>/discovery/<obs_id>.txt`, `render(spec)`, 48 observations, none without units):
mean 3,351 characters for B, 3,737 for C. The spec view contains no glossary definitions.

## What makes the comparison unfair, in either direction

Against B (and later C, D):
1. **No titles.** A's hand-written titles get the highest BM25 weight and are embedded. Removing them from A (scratch run, engine search)
   gives 40 / 46 / 48 / 48 over units instead of 42 / 46 / 48 / 49: about two questions at rank 1.
2. **The observation's `detail` field is not normalized** (105 of 153 observations have one; all records say `detail_normalized: false`).
   A carries it as searchable, rendered notes. Any checklist fact or answer that lives only in `detail` is absent from B by construction.
3. **No cross-observation links.** A's `related`, its link-based merge conflict (`linked-units-changed`) and the link lines in its context
   have nothing to work on in B beyond links inside one observation. Conflict results on this engine will reflect that.
4. **Evidence is not attributed to statements**, so evidence tokens are the same for all siblings and add noise: without evidence in the
   index B scores 36 / 48 / 51 / 51 over distinct observations (as built: 38 / 47 / 49 / 51). I kept the as-built configuration because it is
   the engine's own; the alternative was not chosen after seeing results.
5. **Ranked-unit metrics** (harness hit@k, multi-gold at 10) count sibling statements as separate results.
6. **The engine's check was tuned on prose.** (Counts for B; C has one finding more and was not broken down.) 85 of B's 93 findings are "possible contradiction" warnings; 74 are between statements of the
   same observation (30 of them between statements the normalizer itself linked, e.g. `alternative-of`: "flag is set" / "flag is not set").
   The engine only recognizes `exception-of` and `contrasts-with` as intended contrasts. Relation names were not renamed to silence this.
   Expect false positives in any conflict evaluation that uses `check()` on B-D.

In favour of B and C:
7. **Context is much longer**: B 2.5x to 2.7x, C 5.0x to 5.4x the natural-language model's (13.3k and 26.9k vs 4.9k-5.4k characters), and it
   includes whole observations, not only the hit. A better QA score may come from more text. A length-matched comparison would need a cap
   that the first study did not use.
7b. **C's term definitions carry knowledge from other observations.** The glossary was written from all 153 observations, so a definition
   shown in a context can contain the answer to a question whose gold observation was *not* retrieved (example: the definition of
   `actual:envelope:ToBudget` states the To Budget formula). QA on C therefore measures statements + glossary, not statements alone, and
   "answered from context" does not imply "the right observation was retrieved". The same holds for held-out data if the held-out glossary
   is built from the held-out observations.
7c. **Alias expansion adds text written by the glossary author** (names and aliases) to the index; A and B have nothing comparable. Its
   measured effect on the engine search is +1 question at ranks 1, 3 and 5 (see the table), i.e. not distinguishable from noise.
8. **The render includes material A does not have**: the normalizer's assumptions and ambiguity notes (570 strings). They are labelled, but a
   judge may count them as preserved meaning or as unsupported additions.
9. **Residual text is rendered verbatim**, so content that could not be put in controlled form still counts as preserved (1 observation, ACT-011, in this data set).
10. Thresholds (abstention 0.65, fusion depth) were tuned on A's units and not re-tuned; this could cut either way.

Neutral but worth knowing: retrieval on this engine is carried by the embeddings (B lexical-only: 30 / 35 / 39 / 39 over units).
Differences of one or two questions out of 52 are within what a tie-break changes; nothing here supports a ranking of A, B and C on
retrieval. The one consistent pattern is weak: A is ahead at rank 1 (42 vs 38), B and C are ahead at rank 10 (51 vs 49 over distinct
observations). In the shared-retriever control the raw claim is as good as or better than every modelled surface.

## Not verified

- **D has never run on real data.** `statements_D.jsonl` did not exist when this was written. The typed-line rendering and the D build
  were exercised once on a synthetic input made in scratch (B statements with made-up typed assertions attached). That shows the code runs;
  it says nothing about results. Field-name mismatches with the real files are possible.
- C was built from the `statements_C.jsonl` files as they were just after 13:40 on 2026-12-15. They changed twice between 13:32 and 13:40
  (two repos grew by about 1 KB each; retrieval numbers did not move, context lengths moved by about 25 characters). If they are revised
  again, rerun `models/run_all.sh discovery`; the sha256 of each build is in `<variant>/data/discovery.build.json`.
- No unit tests were written for the three adapters; checks were the harness (determinism, provenance, fingerprint), one manual
  branch / modify / diff / merge round trip, and a comparison of `search_observations` with a full `search` deduplicated by hand.
- `run_all.sh heldout` has not been run (no normalized held-out statements, empty `glossary/heldout/`). The default input folder is
  `normalized/heldout/<repo>/`; `changes/` is ignored because it has no `observations.jsonl`.
- The typed-line renderer covers the four kinds in `TYPED_SCHEMA.md`; any other kind is printed as its JSON.
- Neutral changes in `apply()` format (`"observation": OBS` as target) fail for multi-statement observations by the engine's own rule
  ("name the unit id"); edits must address statement ids.
