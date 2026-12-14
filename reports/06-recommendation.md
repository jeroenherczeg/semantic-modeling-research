# 06 — Recommendation

Status: **recommendation derived from the experiments in reports 01–05**. Each element names the evidence behind it and is labelled
**supported** (measured here), **proposed** (follows from a measured failure, not itself tested) or **open** (no candidate performed satisfactorily).

## 1. Decision in brief

Use a **relational store of versioned natural-language statements**. The verbatim statement is the authoritative content.
Around it, make structural only what the experiments showed to be universal: identity, status, evidence, recorded disagreement, relations, change sets, revisions.
Add an embedding index as a derived, rebuildable search aid. Do not adopt a knowledge graph, a vector database, a mandatory behavioral schema, or a latent representation as the source of truth.

Two parts of the Atlas concept are **not** settled by this research and should not be designed as if they were:

- **Automatic detection of semantically conflicting changes.** No candidate did this reliably (section 8).
- **Generated views beyond deterministic rendering** (journeys, scenarios, diagrams). Only one candidate generated scenarios, at 90% fidelity (section 5).

This is the simpler of the outcomes the brief allowed: a minimal relational model with natural-language assertions performed as well as the graph and hybrid model on everything except one test whose score did not survive adversarial review.

## 2. Minimal canonical data model

| Entity | Fields | Status and evidence |
|---|---|---|
| **Statement** (identity) | id minted once, never reused; system; optional grouping labels | **Supported.** Identity cannot be derived from wording, code location or re-extraction (report 05); 3 of 10 real modifications needed a reviewer to decide identity |
| **Statement version** | verbatim prose; content hash over functional content only | **Supported.** Prose preserved 99–100% of checklist facts, read best (4.9/5), answered best (90% / 83%). Evidence inside the hash changed 16/16 statements for 12 functional changes |
| **Clause status** | per clause or sentence: explicit / inferred / unknown; intended / observed-only / unclear; plus "accepted, not yet evidenced" | **Supported** as a need: one label per statement was wrong on 5/48 and was the top held-out failure group. **Proposed** as a design: no candidate implemented per-clause status |
| **Evidence** | statement version, commit SHA, path, lines, quote, kind (doc / test / code / config), re-anchoring outcome | **Supported.** After one upstream commit 27–43% of citations were still on the cited line. All three candidates kept stale evidence on modified text (adversary) |
| **Annotation** | type: uncertainty, open question, source conflict, design rationale; prose; attached to a statement version | **Supported.** 78 of 383 observations record a source conflict, 24 an unknown; all three designers independently kept these as verbatim prose |
| **Relation** | from, to, type from a small set (depends-on, exception-of, contrasts-with, derived-from, supersedes), reason | **Supported as a review aid only.** Not conflict evidence: blocks 12/12 compatible edits; 15/16 → 0/16 without author-written links |
| **Term** (glossary) | name, kind (setting, constant, state, actor, concept), unit, definition, aliases; statements reference terms | **Proposed.** Addresses overloaded terms ("trashed", `carryover`, "expired"), stale copies of a changed default, and vocabulary drift (680 invented identifiers, 4 reused). Typed terms were the one structure that detected anything (7/16; 8/12) and only when keys matched |
| **Change set** | ordered operations add / modify / remove / supersede, rationale, links to commits and pull requests | **Supported.** Smallest consistent unit; partial application rejected in the real Actual change |
| **Revision** | parents, complete map identity → statement version including tombstones with successors, change sets realised | **Supported.** Exact reconstruction 30/30 in all candidates and in the neutral store |
| **Attestation** | statement versions of a revision verified pass / fail against a code commit, by which system | **Supported** by the real PocketBase bug fix: pass / fail / pass, zero specification revisions. Verification itself was simulated |
| **Branch** | name → revision | **Supported** |

**Optional, attached to a statement, never replacing its prose (proposed):** a decision table, a state machine, a quantity with operator and unit, a formula, worked examples with concrete values.
Evidence for: the only real scenario generation (16/16 observations), uncertainty carried into every scenario (12/12), exact items prose lost.
Evidence against making it mandatory or authoritative: 40–44% of meaning ended in free text, vocabulary not reproducible by outsiders, about 3× authoring cost, 3.1 native changes per edit, silent merge of incompatible edits.

**Not in the model:** a Capability → Behavior → Requirement hierarchy (boundaries are not stable across extractors; use labels), free-form entity graph, fact triples without a registry (key agreement 0.10), modality tags (recall 0.24, used by no check).

## 3. Exact retrieval strategy

- Lookup by statement id, by term, by evidence path, by relation, by status ("all statements observed-only", "all open questions"). Plain indexed queries. **Supported** as sufficient; the adversary found the prototypes lacked id lookup and system scoping in search, both trivial.
- Keyword search (SQLite FTS / PostgreSQL full text) over the claim text. On the discovery questions keyword search over raw claims put the right observation in the top 3 for 46/52.
- Always scope retrieval to one system: cross-product confusion appeared in several retrieved contexts.

## 4. Semantic retrieval strategy

- One embedding per statement version, stored as a column or side table, keyed by content hash, **excluded from every fingerprint**, rebuilt on demand. **Supported:** reworded questions went from 6/19 to 13/19 in the top 3; a branch with 10 edits re-embeds 10 texts; 310 statements embed in 0.24 s.
- Fuse keyword and embedding ranks. Fused search over raw claims: 48/52.
- **Do not** use graph expansion for ranking (lowered MRR in every configuration) and do not index metadata renders instead of the claim (no candidate's metadata beat the raw claim).
- **Never treat a search score as "not known".** No threshold separated answerable from unanswerable questions (AUROC 0.75–0.78). Abstention has to come from stored status and open-question annotations travelling with the retrieved text, which is what produced 20/20 and 17/18 correct refusals.
- A vector database is not justified at any scale tested.

## 5. View generation

- **Deterministic views** (specification, agent context, diff): render statement prose with its clause status, annotations and statement ids on every line. **Supported**, with one hard rule from the adversarial review: status and uncertainty must appear in *every* view. All three prototypes rendered an unevidenced unit as an explicit, intended rule in at least one view.
- **Generated views** (acceptance scenarios, user journeys, state diagrams, change-impact analysis): treat as derived artifacts that cite the statement ids they came from and are reviewed, not as stored truth. **Open.** Measured: template generation from typed units reached 90.4% fidelity (66/73) with one contradiction; prose restated as "Verify…" is faithful and not a scenario. LLM-generated views were **not tested** in this research.
- A hand-written scenario is a second copy of the rule: in the prose model it dropped uncertainty in 6 of 12 cases and has to be re-checked on every change.

## 6. Branching and versioning

As proposed in report 05, section 4: content-addressed statement versions, immutable revisions with tombstones and successor links, change sets as the unit of review and merge, a linear verified `main`, replay of change sets onto a moved `main`, attestations for verification, functional branches linked many-to-many to Git commits.
**Supported** by the neutral prototype (36 tests, two real changes and one real bug fix replayed). **Proposed:** lineage for split and merged statements (no candidate had it), and conflict at the statement, never at a field or sentence inside it (the structured model's field-level merge silently combined incompatible edits; the prose model's sentence-level merge built a unit saying the limit is both 5 and 20).

## 7. Provenance and uncertainty

- Evidence is a fact about one commit and is never edited. On a new commit, re-anchor and record the outcome: same line, moved, lost, replaced by hand. **Supported.**
- A modification marks the statement's evidence as "supports previous version" until re-confirmed. **Proposed**; all three prototypes failed this.
- A statement may be accepted without evidence (a newly decided requirement) but must say so, and must render that way. **Proposed**; the prose model forced every unevidenced addition to be an "open question", which misstates a decided rule.
- "Unknown" is three states: behavior not established, behavior established with intent unknown, question unanswerable from sources. **Supported** by held-out failures (OUT-036, RED-022).
- Extraction quality gate: an independent support check on a sample, because 89.3% (75/84) of extracted claims were fully supported and the errors were systematic (complete-looking enumerations, caveats left in the uncertainty field). **Supported.**
- The intent status decides whether a later bug fix changes the specification; 115 of 383 extracted statements could not be classified automatically. **Supported.**

## 8. Validation and conflict detection

What can be built on evidence:

| Check | Basis | Status |
|---|---|---|
| Structural conflicts block the merge: same statement edited twice, modify versus remove, same identity added twice, split versus split, removed statement still referenced | neutral store, all detected | supported |
| Merge gate: a merge is refused while the result has error-level findings or statements rendered without status | adversary: no prototype gated `merge()` on `check()` | proposed |
| "Review together" prompt when two changed statements are related, or share a term | link rule fires on related pairs; high recall on fixtures, no precision | supported as a prompt, **not** as a verdict |
| Term change fans out: changing a term's value or definition lists every statement referencing it | stale literal copies of a changed default were silent in all three | proposed |
| Typed quantity checks where a statement carries one: bounds, unit conversion, same term with two values | structured 7/16 by merge or sequence with 0/8 false blocks; hybrid 8/12 | supported only under a governed term registry; fragile otherwise |
| Verification attestation required before merge to `main` | prototype refuses unverified merges | supported mechanically, verification simulated |

What cannot be claimed:

- **No candidate detects that two prose statements contradict each other.** Prose models: 0/12 seeded contradictions, 0/9 and 0/5 fresh unlinked conflicts. Structured: 5/5 silent when the same contradiction is spelled differently.
- The 85% conflict-recall target was reached only on a benchmark whose construction the link rule exploits.
- The obvious next mechanism, an LLM-assisted consistency review over the neighbourhood of a change (related statements plus embedding neighbours), was **not tested**. It is the main experiment to run before promising conflict detection (report 07). The retrieval half is encouraging: 114 of 137 related pairs were already in each other's embedding top 10.

Until that is measured, Atlas should present conflict detection as **structural conflicts plus review prompts**, and rely on the reviewer and on Machina's verification for semantic conflicts.

## 9. Practical storage architecture

- **One relational database.** PostgreSQL for the service; SQLite was sufficient for every prototype. Tables as in section 2. Statement versions and revisions are append-only.
- **Full-text index** on statement prose (built into both databases).
- **Embeddings** in a side table keyed by content hash (pgvector if on PostgreSQL, a plain array otherwise). A few hundred kilobytes per few hundred statements.
- **No graph database.** Relations are one table; no experiment needed traversal beyond one hop, and graph expansion hurt ranking.
- **No model training.** Nothing measured suggests a need.
- Measured footprint: about 2.3 KB per unit including evidence and history (721 KB for 320 units); load and check in hundredths of a second. **Not measured:** behavior at 10^4–10^5 statements, where a full statement map per revision needs a tree structure.

## 10. What this recommendation costs, honestly

- Consistency of the specification is not machine-guaranteed. It is a reviewed text corpus with good bookkeeping.
- Authoring discipline moves to four places: identity decisions, per-clause status, the term glossary, and relations. The glossary and relations are judgment and their completeness cannot be shown (the versioning researcher could not show his 1.6 links per statement were complete).
- Extraction from code is 89% precise per claim and covers a bounded area. It can seed Atlas; it cannot populate it unattended.
- On unseen repositories question accuracy was 83%, below the 90% target, with losses concentrated in retrieval of reworded questions.
