# 08 — Executive summary

**Question.** Can the functional behavior of arbitrary software be extracted, stored, queried, versioned and projected into views without a rigid predefined hierarchy, and which representation works?

**Answer.** Partly. Storing, querying and versioning work with a simple model: verbatim natural-language statements in a relational store, with identity, status, evidence and change sets made structural.
Automatic detection of semantically conflicting changes did **not** work in any representation tested, and generated views were only partly demonstrated. Atlas should adopt the storage core and treat conflict detection as an open research item.

**Basis.** Ten open-source repositories at pinned commits; 383 behavioral observations with 1,498 source citations; three competing prototypes built independently on four repositories, frozen, then tested on six unseen ones by outside encoders; a model-blind evaluation harness; replay of two real upstream changes; an adversarial review with 147 scripted cases.
Everything was produced and judged by LLM agents of one model family; no human reviewed the data, and samples are small (report 04, section K).

## 1. What worked

- **Extraction with verifiable evidence.** All 1,498 quotes exist verbatim at the cited lines. In a random sample, 75 of 84 claims were fully supported by their source and none was fabricated.
- **Natural-language statements as the record.** They preserved 99–100% of checklist facts, were the most readable (4.9 of 5), and gave the best question answering: 47/52 on the design repositories, 30/36 on unseen ones, with no wrong value asserted anywhere.
- **Recording uncertainty.** Stored "open question" and "uncertain" markers let the system decline correctly on 20/20 and 17/18 unanswerable questions.
- **Versioning mechanics.** Immutable revisions, branches, exact historical reconstruction and branch isolation held in every prototype (30/30 each). Two real upstream changes replayed correctly in all three, and a real bug fix replayed as verification results with no specification change.
- **Embeddings as a search index.** Reworded questions found the right statement 13/19 times with embeddings against 6/19 without.
- **Generalization of the simple models.** Every one of 90 sampled observations from six unseen repositories could be stored by all three candidates.

## 2. What failed

- **Semantic conflict detection.** The two prose-based models scored 21/22, but that fell to 7/22 once links written by the person making the change were removed, and the same rule blocked 12/12 compatible edits. They caught 0 of 9 fresh conflicts with no link. The structured model caught 11/22 and missed every contradiction that was spelled differently.
- **Structure as the authoritative form.** 40–44% of its meaning still ended up in free text; outside encoders invented about 680 identifiers and reused 4; it cost about three times the authoring; its question answering was 46% and 25%.
- **The knowledge graph.** Graph expansion made search worse in every configuration; typed links found few related behaviors that embeddings had not; "facts" had 146 keys for 147 facts.
- **A latent representation as truth.** Changing a number or "must" to "must not" leaves the vector 98–99.7% similar. It cannot hold a rule.
- **The research targets.** None of the five was met cleanly on unseen repositories: evidence precision 89.3% (target 95%); question accuracy 83.3% (target 90%; 90.4% on the design repositories); generated-scenario fidelity 90.4% (target 95%); unknown handling 94.4% (target 95%; 100% on the design repositories); conflict recall not demonstrated (target 85%).
- **Safety defaults in all prototypes.** Each one accepted a statement with no evidence and rendered it as an explicit, intended rule; none refused a merge on a failed check.

## 3. What we learned

1. **Behavior has no common shape, but its bookkeeping does.** Free to structure their findings, four researchers used 33 to 87 different field names each and did not converge. What every statement needs is the same: identity, source, how sure we are, whether it is intended, and what it relates to.
2. **Only about a third of real behavior fits "actor does X, system does Y" cleanly** (our hand count on the first four repositories). The rest is invariants, non-guarantees, decision tables, timing intervals, rules that exist only as a missing check, and behavior that emerges from several rules together. Each new repository added a kind the others had not shown.
3. **A link means "related", not "incompatible".** Any merge rule built on links confuses the two.
4. **Identity has to be assigned.** The same behavior cannot be recognized across versions by its wording, its code location or by extracting it again.
5. **Evidence must sit outside the statement.** One upstream commit moved most citations; with citations inside, every statement appeared changed.
6. **"Bug fix" is not a category the system can trust.** About 30% of extracted statements have no evidence of intent beyond the code, so a later fix cannot be classified automatically.
7. **Our own best-looking number was wrong.** The 21/22 conflict score looked like success until a dedicated adversary took it apart. Independent attack was the most valuable step in the study.

## 4. Which model should Atlas use?

A relational store of versioned natural-language statements:

- **Authoritative content:** the verbatim statement.
- **Structural around it:** assigned identity; status per clause (explicit / inferred / unknown, intended / observed-only / unclear); evidence as separate records per commit; uncertainty and source conflicts as attached notes; a small set of relation types used as review prompts; a term glossary; change sets; immutable revisions; verification attestations.
- **Derived:** full-text and embedding indexes, rebuildable, never part of the record.
- **Optional attachments** where the content has that shape: a table, a state machine, a quantity, worked examples.
- **Not adopted:** a graph database, a vector database, a mandatory behavioral schema, a Capability → Behavior → Requirement hierarchy as storage, model training.

Details and the evidence for each element are in report 06.

## 5. What evidence supports that recommendation?

| Claim | Evidence |
|---|---|
| Prose is sufficient as content | Fact preservation 290/291 and 248/251; best readability; best question answering in both rounds |
| Extra structure did not improve retrieval | Searching the plain statement text (48/52) matched or beat every model's enriched index |
| A graph is not needed | Graph ranking lowered search quality; 114 of 137 linked pairs were already embedding neighbours; hybrid equalled prose on every other measure at higher authoring cost |
| Structure cannot be the record | Free-text share 40–44%; vocabulary not reproducible; silent merge of two incompatible edits |
| Structure has a narrow real use | Only source of generated scenarios (16/16 observations); only state-based conflict detection (7/16 with no false blocks) |
| The versioning design | Neutral store: 36 tests; two real changes and one real bug fix replayed exactly |
| Do not promise conflict detection | Adversarial review: 127 of 147 counterexamples reproduced across all three candidates |

## 6. What should we prototype next?

1. **The storage core** from report 06 as a thin service: statements, clause status, evidence, change sets, revisions, attestations, structural merge conflicts, a merge gate, status shown in every view.
2. **LLM-assisted conflict review** on top of it, measured against the existing scenarios plus new controls of compatible edits. This decides whether Atlas can offer conflict detection or only review prompts.
3. **A human agreement check** on a sample of the existing observations, verdicts and grades, to calibrate every number in this study.
4. **Identity under re-extraction:** keep an accepted specification in sync with a moving codebase across a real sequence of commits.
5. **A governed term glossary** with typed quantities for one repository, to test whether the one useful piece of structure becomes reproducible.

The experiment would have been informative even with no workable model. It ends with one that works for the record itself and a precise boundary where it stops: the system can keep, version and retrieve what was decided, and cannot yet tell on its own that two decisions disagree.
