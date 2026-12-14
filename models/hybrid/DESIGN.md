# B3 — hybrid semantic graph: design and findings

Status: experiment completed on the 153 discovery observations. All numbers below come from
`experiments/results.json` (regenerate with `sh models/hybrid/experiments/run_all.sh`). Questions, conflict
scenarios and their labels were written by the model author and are **self-tests**, not independent evaluation.

## 1. The idea in one paragraph

Behavior is stored as **statements**: verbatim spans of the source claim. Around the statements sits a hand-made
graph: **entities** the statements talk about (with a role per statement–entity edge), **typed links** between
statements, and optional **facts** (`entity.attribute[qualifier] OP value`). On top of that sit derived indexes
(BM25, embeddings) that are rebuilt from the records. The statement text and the observation record are the only
authority; everything else is an index or an assertion about the text.

## 2. Records (the authoritative content)

Three record types, each a JSON object, content-addressed (sha256 of canonical JSON) in SQLite.

**Observation record** `obs:<ID>` — copied from the evidence envelope, never interpreted:
`id, repo, sha, researcher, epistemic, intent, uncertainty, conflicts, hard_to_model, detail, evidence[]`.

**Statement** `<OBS-ID>.<n>` — the unit:

| field | content |
|---|---|
| `id`, `obs`, `seq`, `repo` | identity; `obs` points at the observation record |
| `text` | one or more consecutive sentences of the claim, verbatim. The statements of an observation, in `seq` order, reproduce the claim exactly (checked by the build and by a test) |
| `kind` | `rule formula invariant transition limit permission nonguarantee sideeffect definition absence obligation open conflict` |
| `modality` | `is must must-not may only-if at-most at-least eventually unknown` |
| `epistemic`, `intent` | inherited from the observation, overridable per statement |
| `trigger`, `conditions[]` | short phrases for the scenario view (encoder-written, see limits) |
| `facts[]` | `{subject (entity id), attr, qualifier, op, value, unit}` |
| `about[]` | `{entity, role}`, role in `defines limits governed-by writes triggers reads actor mentions` |
| `links[]` | `{type, target (statement id), note}`, type in `depends-on exception-of refines contradicts same-term jointly-imply contrasts` |
| `uncertainty` | statement-level uncertainty (the observation-level text stays in the observation record) |

**Entity** `entity:<repo>:<name>` — `id, repo, kind, label, aliases[]`; kind in
`setting endpoint action state actor term concept quantity field job`.

The hypothesis's edge list maps as follows: depends-on, exception-of, refines, contradicts, jointly-imply are
statement→statement links; same-term-different-meaning is a `same-term` link plus a `term` entity;
governed-by-config is the `governed-by` role on a statement→setting edge.

Data file: `data/discovery.json` = `{format, entities[], observations[], statements[]}`.

## 3. Storage and versioning

One SQLite file per workdir, no other service:

- `objects(hash, body)` — every record version, content-addressed.
- `trees(hash, body)` — a revision's full map `key → object hash` (27 KB per revision for 310 statements).
- `revisions(id, parents, tree, message, meta)` — id = hash of (tree, parents, message, meta); deterministic, so the same history gives the same ids in any store.
- `branches(name, head, work)` — `work` is the uncommitted tree of that branch; `apply()` writes there, `commit()` turns it into a revision.
- `emb(hash, vec)` — embedding cache keyed by hash of (model name, text). Derived; can be dropped at any time.

`fingerprint(ref)` is the hash of the tree, i.e. of every statement, entity and observation record at that ref.
Indexes and embeddings are not part of it. `diff` compares two trees and lists changed fields. `checkout(revision id)`
gives read-only access to any historical state.

**Merge** is three-way against the nearest common ancestor, per record. When both sides changed the same statement,
three field groups are merged independently: content (`text kind modality trigger conditions facts`), graph
(`about links`), status (`epistemic intent uncertainty`). After a textually clean merge, changes to **different**
units are compared:

| finding | rule | effect |
|---|---|---|
| `fact-mismatch`, `dangling-link`, `unknown-entity`, `missing-observation` | present in the merged state, absent on both sides | blocks |
| `linked-statements` | one side changed/removed A, the other changed B, and a typed link joins A and B | blocks |
| `shared-defined-entity`, `shared-entity` | both changed statements define/limit (or strongly touch) the same entity | returned under `warnings`, merge proceeds |

The tiering follows experiment (c).

**check(ref)** reports: `fact-mismatch` (same fact key, different `(op, value, unit)`), `dangling-link`,
`unknown-entity`, `missing-observation`, `near-duplicate-divergence` (two statements with embedding cosine ≥ 0.93
whose numbers, negations or modality differ), and, as information, `recorded-conflict` (a `contradicts` link) and
`recorded-source-conflict` (non-empty `conflicts` text on the observation). On the loaded data: 11 + 35 recorded,
0 others.

## 4. Retrieval and projection

`search` = reciprocal-rank fusion of (a) BM25 over statement text + trigger + labels/aliases of its non-`mentions`
entities and (b) cosine over `bge-small-en-v1.5` vectors of the statement text. It always returns a ranking; it does
not abstain (see limits). If the embedding model cannot be loaded it degrades to BM25. The graph is **not** used for
ranking (experiment a).

`related` = typed links first (relation name, direction, the encoder's note), then statements sharing an entity in a
strong role, then embedding neighbours labelled `similar-text`. Every entry says which mechanism produced it.

`render` is string assembly from stored fields; every line ends with the unit id it came from.
`spec` groups statements by repository and primary entity and lists text, trigger, conditions, facts, links,
uncertainty, source conflict and an evidence count. `scenarios` emits Given/When/Then only for kinds
`rule transition limit permission sideeffect obligation`; other kinds are emitted as `Property`, open questions and
source conflicts as comments that say no scenario can be derived; `Then` is always the verbatim statement text.
`agent_context` is a compact listing plus a glossary of the entities used.

## 5. Experiments

### (a) Retrieval ablation — SELF-TEST, 90 questions (30 close wording, 43 paraphrase, 5 relational, 12 unanswerable)

Scored at observation level over the 78 answerable questions. Mean share of query tokens that occur in the gold
claim: 0.85 (close wording), 0.22 (paraphrase).

| arm | R@1 | R@5 | R@10 | MRR | paraphrase R@5 | close R@5 | relational R@5 (n=5) |
|---|---|---|---|---|---|---|---|
| BM25 (text only) | 0.423 | 0.628 | 0.795 | 0.550 | 0.384 | 0.967 | 0.7 |
| BM25 + entity labels/aliases | 0.449 | 0.712 | 0.846 | 0.593 | 0.535 | 0.967 | 0.7 |
| embeddings only | 0.449 | 0.712 | **0.923** | 0.604 | 0.593 | 0.917 | 0.5 |
| graph only (entity linking + 1 hop) | 0.295 | 0.622 | 0.712 | 0.446 | 0.395 | 0.933 | 0.7 |
| BM25 + embeddings | 0.449 | 0.827 | 0.846 | 0.622 | 0.733 | 1.0 | 0.6 |
| **BM25+entities + embeddings (default)** | **0.526** | **0.840** | 0.872 | **0.685** | **0.756** | 1.0 | 0.6 |
| BM25 + graph | 0.391 | 0.667 | 0.756 | 0.537 | 0.442 | 1.0 | 0.6 |
| embeddings + graph | 0.436 | 0.744 | 0.833 | 0.593 | 0.581 | 1.0 | 0.6 |
| BM25 + embeddings + graph | 0.462 | 0.776 | 0.859 | 0.610 | 0.640 | 1.0 | 0.6 |
| default + graph arm | 0.487 | 0.737 | 0.853 | 0.629 | 0.570 | 1.0 | 0.6 |
| default + link expansion (w 0.1, 3 seeds) | 0.340 | 0.840 | 0.891 | 0.574 | 0.744 | 1.0 | 0.7 |
| default + link expansion (w 0.5, 5 seeds) | 0.179 | 0.660 | 0.885 | 0.393 | 0.558 | 0.8 | 0.7 |

Where each arm wins or loses (hit within top 5):

- Embeddings find 16 questions BM25 misses (paraphrases: "furthest future point a spending plan can reach" → ACT-016); BM25 finds 8 that embeddings miss (questions hinging on a rare token: "note … covering overspending" → ACT-022).
- Fusion loses nothing BM25 had (0) but drops 4–5 questions embeddings alone had in the top 5; embeddings alone have the best R@10.
- The graph-only arm finds 10 questions BM25 misses and 9 embeddings miss, but only 2 that the default misses ("Does 'trashed' always mean the same thing?" → IMM-008 via the `term` entity; "After a permanent removal request returns, is the photo already gone?" → IMM-002).
- Adding the graph as a third fused arm, or expanding along links, lowers MRR in every configuration tried. Strong expansion raises relational R@10 to 1.0 (n=5) at the cost of R@1 0.526 → 0.179.
- Unanswerable questions: the top score does not separate them. AUROC 0.776 (BM25), 0.754 (embeddings), 0.755 (graph). At a threshold that loses no answerable question, 2/12, 1/12 and 0/12 unanswerable questions would be refused. In-domain unanswerable questions ("How are user accounts deleted in Immich?") score higher than many answerable ones.
- 11 answerable questions are not fully answered in the top 10 by the default (list in `results.json`).

Bias to keep in mind: the entity aliases and the questions have the same author. The +0.08 R@5 of "BM25 + entities"
over BM25 is an upper bound on what aliases written by someone else would give.

### (b) Related behaviors

Reference: 57 observation pairs that the extraction researchers cross-referenced in their own text.
The graph has 169 links (145 between observations, covering 137 observation pairs; 24 inside one observation).

| method | reference pairs found | pairs proposed | share of proposals in reference |
|---|---|---|---|
| typed links, 1 hop | 47/57 | 137 | 0.343 |
| shared entity (strong role) | 30/57 | 361 | 0.083 |
| embedding top-5 / top-10 | 37/57 / 43/57 | 550 / 1046 | 0.067 / 0.041 |
| BM25 top-5 / top-10 | 37/57 / 45/57 | 528 / 1016 | 0.070 / 0.044 |
| typed links or embedding top-5 | 52/57 | 596 | 0.087 |

This comparison is circular in favour of links: the encoder read those cross-references while writing links
(51 of the 145 inter-observation links follow one). The less flattering reading:

- Of the 137 linked pairs, 114 are already in each other's embedding top-10 and 120 in the BM25 top-10. Only **7** are found by neither: ACT-002↔ACT-027 (aggregate includes hidden categories), ACT-015↔ACT-016 (flag fan-out bounded by the month range), ACT-025↔ACT-026, ACT-005↔ACT-038, IMM-008↔IMM-015 (`same-term`), IMM-021↔IMM-031, PB-004↔PB-027 (capped vs uncapped sibling).
- Links miss 10 reference pairs; embeddings top-10 find 5 of those (e.g. IMM-016↔IMM-017).
- 192 of 344 embedding top-3 pairs have no graph connection at all (no link, no shared strong entity), e.g. ACT-001↔ACT-004 (two formulas that feed each other but were not linked).

So typed links rarely find something that similarity cannot surface. What they add is a short list (137 vs ~1000
pairs) with a stated relation and reason.

### (c) Conflicts between changes to different statements — SELF-TEST, 14 incompatible + 16 compatible pairs

Each pair was applied on two branches and merged. "Aligned" = the encoder also updated facts reusing existing keys;
"text-only" = the encoder changed only the text.

| rules active | aligned: detected / false alarms | text-only: detected / false alarms |
|---|---|---|
| facts + dangling references | 4/14 / 0/16 | 0/14 / 0/16 |
| + linked-statements (**default, blocks**) | 11/14 / 3/16 | 9/14 / 3/16 |
| + shared-defined-entity (warning) | 11/14 / 6/16 | 10/14 / 6/16 |
| + shared-entity, any strong role (warning) | 13/14 / 6/16 | 12/14 / 6/16 |

Base rate over all 11,766 statement pairs of the same repository and different observations — how often a rule
fires for two arbitrary changes: linked 1.2 %, shared-defined-entity 2.5 %, shared strong entity 5.5 %, any shared
entity 24.9 %, same fact key 0.01 % (one pair).

- Yes, the graph detects incompatible changes to different statements, mostly through links: 9 of 14 with no help from the change encoder.
- Missed at every tier: reversing hold precedence (ACT-006.1) against "reset does not release auto-held money" (ACT-010.2). The dependency runs ACT-010.2 → ACT-006.2 → ACT-006.1; detection is one hop.
- Found only as a warning: PB-029.3 (tokenKey rotation) against PB-013.1 (cascade that relies on it); IMM-016.1 against IMM-018.2.
- The three false alarms at the default tier are all linked pairs whose changes are independent: a rule's number and its still-valid exception (PB-004.1/PB-004.2), two defaults joined by `depends-on` (TMP-025.1/TMP-026.1), sibling endpoints joined by `contrasts` (IMM-009.1/IMM-010.2).
- Selection bias: the author knew the links when writing the incompatible pairs. Recall on pairs written by someone else will be lower; the base rates are the unbiased part.

### (d) Authority: can a vector reproduce a rule?

No. Embedding the same statement with one detail changed:

| change | n | mean cosine to original | min | share ≥ 0.95 |
|---|---|---|---|---|
| a number +1 | 84 | 0.982 | 0.881 | 0.94 |
| a number ×10 | 58 | 0.988 | 0.916 | 0.95 |
| comparison operator (`>=`→`>`, at most→at least, before→after) | 33 | 0.997 | 0.980 | 1.00 |
| modality / negation (must not→must, does not→does) | 141 | 0.979 | 0.832 | 0.87 |
| *for scale: nearest different statement in the dataset* | 310 | 0.786 | — | max 0.929 |

In all 316 cases the altered rule is closer to the original than any other statement is, and retrieves the original
as top-1. "≥ 10" and "> 10", "must" and "must not", "5 per 180 s" and "50 per 180 s" are the same point for
retrieval purposes. A vector cannot be decoded back into the rule; it can only be compared with vectors of texts one
already has.

What this fixes in the design:

- **Authoritative**: statement text, observation record (evidence, epistemic, intent, uncertainty, conflicts), and the hand-made annotations as assertions about the text.
- **Derived only**: embeddings and BM25. Not in the fingerprint, not versioned, never rendered.
- Versioning cost of the derived index is small because vectors are cached by text hash: a branch with 10 edited statements re-embedded 10 statement texts (0.2 s for its first search); unchanged statements share vectors across all branches and revisions. Per-branch state is one 27 KB tree. Changing the embedding model invalidates the whole cache (310 statements: 0.24 s on GPU after a 3.8 s model load). float16 storage halves the 476 KB with no change in any top-1 neighbour.
- The one place where embeddings feed a judgment is `near-duplicate-divergence`: similarity proposes the pair, the exact text decides. It caught 23/23 seeded contradictions made by editing a number in a copied statement, and **1/12** contradictions written in different words (cosine to the contradicted statement 0.75–0.95, mean 0.85; the 0.93 threshold is where the untouched data produces 0 findings, at 0.90 it produces 3, at 0.85 34). A statement as short as PB-028.3 falls below the threshold even for a literal edit (0.906). Whether a plain token-overlap test would do as well on literal edits was not measured.

### (e) Cost

| | |
|---|---|
| source observations | 283 KB JSONL |
| hand-written annotation (`encoding/*.ann`, `*.ent`) | 58 KB |
| encoded data file | 563 KB JSON |
| SQLite after load | 1.36 MB: records 451 KB, embeddings 478 KB, tree 27 KB per revision |
| load into SQLite | 0.015 s |
| BM25 index / with entity text / entity index | 6 ms / 14 ms / 1 ms |
| embedding model load; embed 310 statements (GPU) | 3.8 s; 0.24 s |
| query: BM25, graph | 0.4 ms |
| query: embeddings, default hybrid | 5.5–5.9 ms (query encoding) |
| related / check / three-way merge / spec of all units | 0.3 ms / 10 ms / 5 ms / 3 ms |
| first search after an edit (index rebuild) | 36 ms |

The machine cost is negligible at this size. The cost is the hand-made layer:

| item | count | how made |
|---|---|---|
| statements | 310 from 153 observations (111 observations split, max 4) | boundaries by judgment; text copied |
| entities | 163 (62 of them `concept`; 16 used by a single statement) | judgment |
| statement→entity edges | 962 (defines 319, reads 255, mentions 179, writes 87, governed-by 43, actor 43, triggers 27, limits 9) | judgment |
| statement→statement links | 169 (depends-on 79, jointly-imply 20, exception-of 19, contrasts 19, refines 17, contradicts 11, same-term 4) | 51 follow a cross-reference in the source; **118 by judgment** (94 between observations, 24 inside one) |
| facts | 147 with 146 distinct keys | judgment |
| conditions / triggers | on 95 / 45 statements | paraphrased by the encoder |
| kind / modality | 310 each; 185 are `rule`, 204 are `is` | judgment |

**Consistency.** A second encoder (separate agent; saw only the guide, the claims and the first encoder's entity
list) re-encoded 16 observations:

- same statement split: 12/16
- on the 21 statements with identical text: same kind 16/21, same modality 17/21
- entity set per observation: Jaccard 0.89; with roles 0.77
- link targets: Jaccard 0.32 (typed 0.29); the second encoder wrote 22 links where the first wrote 10
- fact keys: Jaccard **0.10**; 33 facts where the first wrote 11

One encoder pair, same model family, entity list given: these are upper bounds. Entities are reproducible once a
list exists; links and facts are not.

## Which components earned their place

| component | measured benefit | cost | verdict |
|---|---|---|---|
| **Verbatim statements + observation records** | lossless by construction (153/153 claims reproduced; evidence, status, uncertainty, conflicts copied) | none beyond choosing split points | Required. This is an ordinary record store; nothing graph-specific. |
| **Entities (with aliases)** | BM25 R@5 0.628 → 0.712; default hybrid MRR 0.622 → 0.685 (same-author bias); grouping in the spec view; second-encoder agreement 0.89 given the list | 163 entities, 962 edges by hand | Weakly earned, as a controlled vocabulary with aliases. The eight **roles** are not: agreement drops to 0.77 and they are used only for weights and one strong/weak split. Two roles (talks-about / merely-mentions) would do. |
| **Typed links** | the only cross-unit conflict signal that works without disciplined change encoding (9/14, 3/16 false alarms, 1.2 % base rate); exceptions and contradictions shown next to the rule in every view | 169 links, 118 by judgment; second-encoder agreement 0.32 | Earned for conflict/review triggering and for projection. Not earned for retrieval: only 7 of 137 linked pairs are invisible to embeddings and BM25. The seven link **types** are not separately justified — the code treats them alike except `contradicts`, `exception-of` and `jointly-imply` in rendering/check. |
| **Facts** | exact contradiction detection when keys are reused (4/14 scenarios, 0 false alarms) | 147 facts; 146 distinct keys; key agreement 0.10 | Not earned in this form. Without a registry of keys they almost never collide, in the base data or between encoders. Making them work means a fixed attribute schema, which is the structured candidate's territory. |
| **Embeddings** | paraphrase R@5 0.384 → 0.593 alone, 0.756 fused; best R@10 alone (0.923) | 478 KB, 5 ms/query, a model dependency, 0.24 s to rebuild | Earned as a derived retrieval index. Not an authority (experiment d). Their use in `check()` catches literal edits only. |
| **Graph expansion / graph arm in search** | lowers MRR in every setting; +0.1–0.3 R@10 on 5 relational questions | none extra | Not earned. Removed from `search`; the graph is exposed through `related`. |

Net: on this dataset the hybrid's retrieval benefit over "records + keyword search" comes almost entirely from
embeddings (which need no graph) and from aliases (which need no edges). The graph's own measurable contribution is
link-based conflict detection and typed context in projections, bought with a hand-made layer that a second encoder
reproduces poorly.

## Known limits

Specific counterexamples from the dataset.

1. **Statements cannot be cut below a sentence.** TMP-031 is one sentence holding seven rules (ID length, generated UUID, defaulted stage, refused stage ADMITTED, two feature flags); PB-024.1 holds three failure cases; ACT-035 two propagation rules. Each is one unit: a change to one clause is a diff of the whole text, and two branches editing different clauses conflict as `same-unit`.
2. **Formulas are text.** ACT-001 (recurrence with a clamp chosen by the previous month's flag), ACT-004, ACT-026: the formula in `detail.formula` is kept verbatim in the observation record and never interpreted. The stored examples of ACT-018/ACT-021 are printed, not checked against the rule.
3. **Matrices and state machines are flattened.** TMP-014/015/016 (abort reason × state) became facts with hand-chosen qualifiers (`abort_wf_completed.error[pre-accepted]`); a missing cell is invisible. TMP-008's 11 states were folded into 6 state entities (provisional states are aliases). IMM-031.2 (a path from `deleted` back to `trashed`) contradicts IMM-007.3 ("no transition out of deleted") only because the encoder linked them by hand; `check()` cannot derive it.
4. **Emergent behavior is recorded, not derived.** PB-013 (cascade of four hooks), ACT-003.2 (a deficit is counted exactly once), IMM-020 (trash disabled ⇒ permanent delete only via client + sweep): `jointly-imply` names the premises. Changing a premise raises a merge conflict only if the premise is one hop away (missed: ACT-006.1 vs ACT-010.2; warning only: PB-029.3 vs PB-013.1).
5. **Contradictions in different words are not found.** 1/12 paraphrased contradictions detected (e.g. "In-flight Updates block a Workflow from completing" against TMP-019.1 is not flagged). `check()` finds what was encoded as a colliding fact, a `contradicts` link, a dangling reference, or a near-literal copy.
6. **Facts depend on encoder discipline that was not observed.** 146 distinct keys for 147 facts; second-encoder key agreement 0.10. `>= 12 months` against `= 12 months` is reported as a mismatch (ACT-016.1) although both may be true. Text-only change encoding switches fact-based detection off (4/14 → 0/14).
7. **No abstention.** `search` returns a ranking for "How does face recognition cluster people?"; no score threshold separates unanswerable questions (AUROC 0.75–0.78).
8. **Retrieval misses.** Not in the top 10 of the default: "What is the largest monetary value the engine tolerates before raising an exception?" (ACT-026), "Does the server take equally long to respond for a nonexistent user as for a bad secret?" (PB-015), "Does 'trashed' always mean the same thing?" (IMM-008; the graph-only arm finds it), and 8 more.
9. **Evidence, uncertainty and source conflicts are per observation.** PB-012 has four statements sharing five evidence entries; nothing says which quote supports which statement. IMM-017's uncertainty ("the days-to-days+1 bound is my derivation") is printed under IMM-017.1 and IMM-017.2, to which it does not apply.
10. **Conditions and triggers are the encoder's words.** PB-009.1's condition "more than 5 attempts in the 180-second window" is not a quotation. Given/When lines in the scenario view therefore carry paraphrase; only the `Then`/`Holds` line is verbatim. Statements without them (215 of 310 have no conditions) yield a scenario that is just the claim after `Then`.
11. **Kinds that are not action/outcome get no scenario.** PB-002/PB-015 (indistinguishability, timing), TMP-012 (client obligation), TMP-036 (locking discipline), IMM-017.3 (retention as an interval) are emitted as `Property` with the text. 185 of 310 statements are the catch-all `rule`; kind agreement between encoders was 16/21.
12. **Link false alarms block merges.** Independent edits to PB-004.1 and its exception PB-004.2 cannot be merged without manual resolution (3/16 compatible pairs).
13. **Entities are per repository.** Nothing connects PocketBase's and Temporal's notion of a retryable error or a soft timeout; cross-system vocabulary is out of scope.
14. **The sentence splitter is naive.** It cut inside quotations or after "e.g." in ACT-038, PB-012, TMP-021, TMP-030, TMP-032; the encoder has to keep those sentences in one statement.

## What the representation cannot express

- Executable semantics of any kind: arithmetic, recurrences, state-transition legality, time arithmetic, precedence of guards (TMP-030 is prose).
- Tables with enforced completeness; quantification over sets ("for every category and month boundary").
- Properties over pairs of executions (same response / same timing for different causes) other than as tagged prose.
- Evidence or uncertainty attached to part of an observation.
- Negative knowledge that something is absent from the dataset (a search result is never "nothing").
- A relation among more than two statements as one object (`jointly-imply` is a set of binary links from the conclusion).
- Confidence or strength of a link; who asserted a link (links are part of the statement record and inherit its history, nothing more).
- Cross-repository entities.

## What is not claimed

- No independent evaluation was run; fixtures were not read. All questions and scenarios are the author's.
- Encoding consistency rests on one second encoder and 16 observations.
- The `depends-on`/`refines`/`contrasts` distinctions, the eight roles and the thirteen kinds were not shown to matter by any experiment here.
- Scenario output is a formatting of stored text, not test generation.
