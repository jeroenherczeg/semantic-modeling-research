# 04 — Evaluation results

Status: **completed experiments**. All numbers are numerator / denominator from files in `results/` and `evaluations/`;
`results/summary.json` aggregates them. Thresholds from the brief are targets and are marked met or not met; none is claimed beyond what was measured.

## How to read these numbers

- **Who did what.** Models were built by three independent agents on 153 discovery observations and frozen (git tag `freeze-v1`).
  Fixtures were written by agents that never saw a model and verified against source. Edits and held-out data were encoded by *outside* agents using only each model's frozen documents.
  Judges and graders saw models as M1–M3 / H1–H3. Everything is LLM-authored and LLM-judged, same model family, no human review.
- **Sample sizes are small.** Discovery: 4 repositories, 48 fact checklists, 72 questions, 30 two-branch scenarios, 24 seeded contradictions. Held-out: 6 repositories, 90 of 230 observations sampled, 36 checklists, 54 questions.
  One question is about 2–3 percentage points. Differences of one or two items between the two prose models are not meaningful.
- **Not measured on held-out data:** conflict detection and seeded contradictions (discovery only).
- **No schema revision was made after the held-out run**, so there are no post-revision results; every number is pre-revision.

## A. Extraction fidelity (independent of model)

| Measure | Result | Target |
|---|---|---|
| Quotes found verbatim at cited lines | 1,498 / 1,498 | — |
| Observations fully supported by cited source (random sample) | 75 / 84 = 89.3% (discovery 44/48, held-out 31/36) | ≥95%: **not met** |
| Unsupported or contradicted | 0 / 84 | — |
| Single intent label correct | 79 / 84 (43/48, 36/36) | — |

## B. Information preservation: regenerated specification versus fact checklist

| | Natural language | Hybrid | Structured |
|---|---|---|---|
| Discovery: facts preserved (of 291) | 290 | 291 | 281 (9 weakened, 1 missing) |
| Held-out: facts preserved (of 251) | 248 | 248 | 249 |
| Contradicted facts | 0 | 0 | 0 |
| Distractors supported (of 96 + 72) | 0 | 0 | 0 |
| Invented additions | 0 | 0 | 2 + 1 |
| Observations with every fact preserved | 47/48, 33/36 | 48/48, 33/36 | 40/48, 35/36 |
| Readability 1–5 (discovery, held-out) | 4.98, 4.86 | 4.19, 3.89 | 3.04, 2.97 |
| Held-out: preserved facts carried by prose only / structure only / both | 162 / 0 / 86 | 134 / 0 / 114 | 69 / 38 / 142 |

Reading: preservation is 96.6–100% everywhere, but **this metric is satisfied by construction for a store that keeps the claim text verbatim**, and the checklists follow that wording.
It shows that no candidate loses text; it does not show that any candidate *understands* it. The informative rows are the last one (only 38 of the structured model's 249 preserved facts live in structure alone) and the discovery losses of the structured model, which cluster in meaning its rule language has no slot for ("per asset", "recurring", the non-effect half of a contrast).

## C. Retrieval (deterministic, each model's own search)

Right observation in the top 3.

| | Natural language | Hybrid | Structured |
|---|---|---|---|
| Discovery (of 52) | 46 | 48 | 33 |
| Discovery, reworded questions (of 19) | 13 | 15 | 2 |
| Held-out (of 36) | 32 | 31 | 15 |
| Held-out, reworded (of 21) | 17 | 16 | 0 |
| Mean search time | 61–75 ms | 6 ms | 2 ms |

**Control: one shared retriever over every model's rendered text** (discovery, top 3 of 52; `results/control_retrieval.json`).

| Text indexed | Keyword (BM25) | Embeddings | Fused |
|---|---|---|---|
| Raw claim text, no model | 46 | 46 | 48 |
| Natural-language render | 43 | 42 | 41 |
| Hybrid render | 41 | 40 | 45 |
| Structured render | 34 | 40 | 39 |

Reading: indexing the plain claim matches or beats every candidate, so none of the added metadata improved retrieval. Embeddings help on reworded questions (natural-language model, own search: 6/19 keyword only, 13/19 with embeddings). The structured model's collapse is partly its keyword-only search (40 with embeddings) and partly its surface of invented identifiers.

## D. Question answering (context from each model's top 5, answered by an agent, graded blind)

| | Natural language | Hybrid | Structured | Target |
|---|---|---|---|---|
| Discovery, correct (of 52) | 47 = 90.4% | 45 = 86.5% | 24 = 46.2% | ≥90%: met by one question (NL) |
| Held-out, correct (of 36) | 30 = 83.3% | 28 = 77.8% | 9 = 25.0% | ≥90%: **not met** |
| Wrong value asserted (of 88) | 0 | 0 | 0 | — |
| Discovery, unanswerable handled correctly (of 20) | 20 | 20 | 18 | ≥95%: met (NL, hybrid) |
| Held-out, unanswerable handled correctly (of 18) | 17 = 94.4% | 17 = 94.4% | 16 = 88.9% | ≥95%: **not met** |
| Reworded, correct (19 + 21) | 15 + 15 | 14 + 15 | 1 + 0 | — |

Reading: every loss is an omission, an abstention or a false premise left uncontradicted. Correct abstention is the answering agent noticing that the context lacks the fact or carries an "open question" marker; **no model's search signals "not known"** (0 empty results for the prose models; the structured model returns nothing for 15/52 answerable questions too).

## E. Projection fidelity: generated acceptance scenarios (16 discovery observations per model)

| | Natural language | Hybrid | Structured | Target |
|---|---|---|---|---|
| Real scenario items | 8 | 18 | 73 | — |
| Supported by source | 8/8 | 17/18 = 94.4% | 66/73 = 90.4% | ≥95%: met only on 8 hand-written items |
| Contradicting source | 0 | 0 | 1 | — |
| Output that is not a scenario | 18 | 18 | 1 | — |
| Observations with at least one real scenario | 8/16 | 14/16 | 16/16 | — |
| Conditions reflected | 36/47 | 47/47 | 46/47 | — |
| Uncertainty / conflict carried through (of 12) | 6 | 9 | 12 | — |
| Executability 1–5 | 3.50 | 2.88 | 3.94 | — |

Reading: only the structured model *generates* scenarios; the prose models restate sentences or rely on 25 hand-written scenarios. Generation is also where invention appears: message strings and side effects imported from neighbouring observations, and one invariant that contradicts the source (TMP-011).
The adversary additionally reproduced a scenario rendering "NOT GUARANTEED update.durable == true" as "Then update.durable == true" (ST-20).

## F. Branching, history, real evolution

| | Natural language | Hybrid | Structured |
|---|---|---|---|
| Branch isolation (30 scenarios) | 30/30 | 30/30 | 30/30 |
| Historical revision reconstructed exactly | 30/30 | 30/30 | 30/30 |
| Fingerprint reproducible on reload | yes | yes | yes |
| Real change, Actual: modified / added found | 7/7, 5/5 | 7/7, 5/5 | 7/7, 5/5 |
| Real change, PocketBase: modified / added found | 3/3, 2/2 | 3/3, 2/2 | 3/3, 2/2 |
| Unchanged statements reported changed | 0 | 0 | 0 |

Historical reconstruction and branch isolation are solved by ordinary content-addressed storage in all three. The adversary found the fingerprints of two models mix provenance with functional content and change on no-op reorderings (fixable).

## G. Conflict detection (discovery only)

**As shipped, with edits encoded by outside encoders:**

| | Natural language | Hybrid | Structured | Target |
|---|---|---|---|---|
| Conflicting branch pairs detected (of 22) | 21 = 95.5% | 21 = 95.5% | 11 = 50.0% | recall ≥85% |
| Clean pairs falsely blocked (of 8) | 1 | 1 | 0 | — |
| Same-observation conflicts (of 6) | 6 | 6 | 4 | — |
| Cross-statement conflicts (of 16) | 15 | 15 | 7 | — |
| Seeded contradictions caught (of 12) | 0 | 8 | 5 | recall ≥85%: **not met** |
| Consistent additions falsely flagged (of 12) | 0 | 0 | 0 | — |

**The 21/22 does not survive the adversarial review** (`evaluations/adversarial/`, reproduced by script):

| Measure | Natural language | Hybrid | Structured |
|---|---|---|---|
| Conflicting pairs detected with links written inside the change removed (of 22) | 7 | 7 | n/a |
| Cross-statement conflicts: as shipped → links stripped → no links (of 16) | 15 → 1 → 0 | 15 → 1 → 0 | 7; 1 when one side is spelled differently |
| Compatible edits to two linked units, blocked | 12/12 | 12/12 | 2/10 flagged |
| Fresh real conflicts with no link, blocked | 0/9 | 0/5 | 0/5 |
| Same inconsistent state reached by two sequential commits, flagged (of 16) | 1 | 2 | 7 |
| Seeded contradictions when the encoder picks a synonym key or spelling | 0/12 | 0/12 | re-spelled 5/5 silent |

Why: in 14 of 16 cross-statement fixture scenarios one branch adds a claim that names the rule the other branch edits, so a careful encoder writes a link to it, and the merge rule blocks whenever both ends of a link changed. That is "these related statements both changed", with no notion of compatibility: it catches the fixture conflicts and blocks every compatible pair too.
The rule also lives only in `merge()`; the same end state arriving as two sequential commits is accepted.

**What can be claimed.** Conflict recall of 85% was reached only on a benchmark whose construction the link rule exploits; treat it as **not demonstrated** for any candidate.
The structured model's 7/16 is the only detection that is a property of the resulting state (same result by merge or by sequence, 0/8 false blocks), and it depends on both encoders spelling symbols identically.
The hybrid's 8/12 on seeded contradictions is real but equals "the encoder recognized the related fact and reused its key".

## H. Cost

| | Natural language | Hybrid | Structured |
|---|---|---|---|
| Units for 153 discovery observations | 320 | 310 (+163 entities, 169 links, 147 facts) | 864 |
| Encoded data file | 421 KB | 563 KB | 425 KB |
| Store after load | 721 KB | 672 KB (1.36 MB including the embedding index, per its designer) | 815 KB |
| Of which evidence | 143 KB | — | 129 KB |
| Load time | 0.01–0.03 s | 0.02 s (+0.24 s to embed 310 statements) | 0.03 s |
| Hand-authored per observation | title, tags, links (241), 25 scenarios | splitting, entities, 169 links (118 by judgment), facts | 4.7 typed units; about 3× the claim text |
| Native changes per neutral edit (outsider) | 1.5 | 1.5 | 3.1 |
| Edits with part of the claim only in free text | — | — | 45/105 |
| Held-out encoder failures: lossy / awkward / cosmetic | 16 / 71 / 17 | 27 / 72 / 21 | 6 / 68 / 22 |
| Held-out free-text share of stored characters | (prose model) | (prose model) | 41% and 44% |
| Held-out identifiers invented / reused from designer | — | 189 entities / — | about 680 / 4 |

Machine cost is negligible at this scale for all three; nothing here measures 10^4–10^5 statements. **The real cost is authoring and maintenance**, which was not timed: encoders report relative effort only.
Human correction effort was therefore **not measured**; the proxies are the rows above.

## I. Adversarial review

147 scripted cases, 127 counterexamples reproduced, 20 survived. 91 findings: natural language 24 (7 critical), hybrid 27 (9), structured 27 (10), cross-cutting 13.
By class the largest groups are logical inconsistency (32) and versioning failure (19).
Of the 82 findings tagged to a single model in `findings.jsonl`, 32 are judged inherent to the representation and 50 are fixable implementation gaps; the other 9 concern the evaluation or all models.

Fixable gaps common to all three: `merge()` never consults `check()`; a unit with no evidence is accepted and rendered as an explicit, intended rule; epistemic status is missing from at least one projection; evidence is not marked stale after a modification; ids can be reused after removal; no lineage on split.

Inherent, by candidate: prose models cannot detect a contradiction between two prose statements in any tested form (negative requirement, ordering, temporal, authorization, state, conservation, units, operators);
the structured model's detection is bounded by a shared symbol vocabulary that two outside encoders did not converge on, and compensation, locks, "eventually" and version intervals have no typed form.

## J. Threshold scorecard

| Target | Best measured | Verdict |
|---|---|---|
| Evidence precision ≥95% | 89.3% (75/84) | not met |
| Question accuracy ≥90% | 90.4% discovery (47/52), 83.3% held-out (30/36) | met on discovery by one question; not met held-out |
| Projection fidelity ≥95% | 100% on 8 hand-written items; 94.4% (17/18); 90.4% (66/73) | not met where projection is actually generated |
| Conflict recall ≥85% | 95.5% on a benchmark the adversary showed to be exploitable; 6–7/22 without author-written links | not demonstrated |
| Unknown handling ≥95% | 100% discovery (20/20), 94.4% held-out (17/18) | met on discovery; one short held-out |

## K. Weaknesses of this evaluation

- Fixtures, encoders, answerers, judges and the adversary are LLM agents of one family; blinding of judges is nominal because output formats differ visibly.
- The merge benchmark's conflict label correlates with fixture shape (modify X versus add a claim about X); only 8 controls, one linked.
- Any conflict of any kind counted as a detection, and severity conventions differ per model.
- Fact preservation has no raw-text baseline and judged only the specification view.
- Seeded-contradiction scores rest on one encoder's key choices per model.
- The harness did not test sequential arrival, a moved `main`, id reuse, no-op fingerprint stability or post-modify provenance; the adversary did, on a smaller scale.
- Agents shared a scratch directory; one researcher executed another's script once and one encoder deleted two temporary stores that were not its own. No result file was affected (re-validated).
