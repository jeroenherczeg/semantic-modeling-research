# 03 — Model comparison

Status: **completed experiments** on three runnable prototypes (`models/natural-language`, `models/structured`, `models/hybrid`),
each built by an independent agent on the same 153 observations against the same contract (`evaluations/INTERFACE.md`), then frozen.
Measured results are in report 04; this report explains them. A pure latent model was assessed by experiment inside the hybrid prototype rather than built separately.

## 1. The three candidates in one screen

| | Natural language | Structured | Graph / hybrid |
|---|---|---|---|
| Authoritative content | Prose claim, verbatim, one unit per observation | Typed units: `term`, `def`, `rule`, `constraint`, `example`, `caveat`, with an expression language for conditions and quantities | Verbatim sentences of the claim, one statement each |
| Around it | Title, modality tags, status, evidence, notes, links with a hash pin of the target | 6 effect verbs, 5 modalities, 5 constraint forms, relations | Entities with roles, typed links (7 types), facts `entity.attr OP value`, derived BM25 and embedding indexes |
| Units for 153 observations | 320 | 864 | 310 statements, 163 entities, 169 links, 147 facts |
| Retrieval | BM25 + embeddings (default) | BM25 | BM25 with entity aliases + embeddings; graph not used in ranking |
| Cross-unit conflict rule | both ends of a strong link changed; near-identical sentences differing in a number or negation | re-run evaluated checks on the merge result | typed link between changed statements; fact-key mismatch |
| Storage | SQLite, content-addressed | SQLite, content-addressed | SQLite + numpy, content-addressed |

All three designers converged, independently, on the same storage and versioning mechanics (content-addressed units, immutable revisions, branches as pointers, three-way merge per unit) and on keeping uncertainty and source conflict as verbatim prose. They diverged on what the *content* is.

## 2. One behavior in three forms

PB-004 (PocketBase), as each prototype actually stores and renders it (abridged from `render(..., "spec")`).

**Natural language** — 4 units (assertion, caveat, conflict, scenario):

```
Per-record OTP issuance cap: if the record already has 10 or more non-expired OTPs (code condition: running count
of non-expired > 9), request-otp does not create a new OTP and does not send an email; it responds 200 with the id
of the most recently issued existing OTP and logs a warning. The cap is skipped entirely when the app runs in dev mode.
- Status: explicit, intended          - Modality: at-most, must-not, only-if
- Detail: limit.max non expired otps per record: 10      (the number again, as a note line)
- Uncertainty: Boundary only tested at 8 ... and 10 ...; with exactly 9 ... that boundary is untested.
- Sources disagree: Test scenario names say '< 9' and '> 9' while the fixtures insert 8 and 10 ...
- exception-of PB-003.a   - depends-on PB-008.a
```

**Hybrid** — 2 statements (the two sentences of the claim), plus entities, facts and links:

```
[PB-004.1] (limit; at-most; explicit/intended)  <first sentence, verbatim>
  - trigger: POST request-otp        - condition: record already has 10 or more non-expired OTPs
  - fact: per-record OTP issuance cap . max_non_expired_per_record = 10
  - fact: per-record OTP issuance cap . code_condition > 9
  - exception-of: PB-003.1   - has-exception: PB-004.2   - contrasts: PB-027.2
[PB-004.2] (rule; is; explicit/intended)  The cap is skipped entirely when the app runs in dev mode.
```

**Structured** — 9 units (2 terms, 1 rule, 1 constraint, 3 examples, 2 caveats):

```
TERM otp.non_expired_count: state int, scope per auth record
TERM const.otp.reuse_threshold: constant int, default 9
[PB-004.1] WHEN http:POST /api/collections/{collection}/request-otp by anyone
           IF record.exists AND otp.non_expired_count > const.otp.reuse_threshold AND not app.is_dev
           THEN NOT create otp; NOT emit email:otp_code; respond 200 body {"otpId":"string"}; emit log:warn
[PB-004.2] INDISTINGUISHABLE on status, body: cases count > threshold | count <= threshold
EXAMPLE given otp.non_expired_count = 10 ... expect otp.created = false, resp.status = 200
```

What the example shows:
- The prose model holds the number three times (sentence, note line, and its hand-written scenario); nothing ties the copies together.
- The hybrid's two facts encode the same bound twice under two keys (`= 10` and `> 9`), which is exactly the pair a mismatch check cannot unify.
- The structured form is the only one from which code can produce the boundary example, and the only one in which "which OTP id is returned" survives only as a note.

## 3. Results side by side (from report 04)

| Dimension | Natural language | Hybrid | Structured |
|---|---|---|---|
| Fact preservation, discovery / held-out | 290/291, 248/251 | 291/291, 248/251 | 281/291, 249/251 |
| Readability (1–5) | 4.98 / 4.86 | 4.19 / 3.89 | 3.04 / 2.97 |
| Question accuracy, discovery / held-out | 90.4% / 83.3% | 86.5% / 77.8% | 46.2% / 25.0% |
| Reworded questions correct (of 40) | 30 | 29 | 1 |
| Real scenarios generated (16 observations) | 8 items, 8 supported | 18 items, 17 supported | 73 items, 66 supported, 1 contradicting |
| Uncertainty carried into scenarios (of 12) | 6 | 9 | 12 |
| Conflicts detected as shipped (of 22) | 21 | 21 | 11 |
| …with author-written links removed | 7 | 7 | n/a |
| Compatible edits of linked units blocked | 12/12 | 12/12 | 2/10 |
| Inconsistent state reached sequentially, flagged (of 16) | 1 | 2 | 7 |
| Seeded contradictions (of 12) | 0 | 8 | 5 |
| Reviewer sees, for 12 real functional changes | 13 units | 23 units | 32 units |
| Outsider's native changes per edit | 1.5 | 1.5 | 3.1 |
| Held-out failures logged: lossy / awkward | 16 / 71 | 27 / 72 | 6 / 68, with 41–44% of characters in free text |
| Adversarial findings (critical) | 24 (7) | 27 (9) | 27 (10) |

## 4. Natural language

**Benefits (measured).** Highest readability; best question answering; lowest authoring and review cost; loses nothing a careful author wrote; generalizes to unseen repositories with the smallest drop in retrieval (46/52 → 32/36 top 3).

**Limits (measured).**
- It cannot tell that two sentences contradict each other: 0/12 seeded contradictions, 0/9 fresh unlinked conflicts blocked, violations of "not durable", "never included" and conservation merge into `main` with no finding.
- Its merge safety is the link rule, which is not conflict detection: 15/16 → 0/16 without links, and 12/12 compatible linked edits blocked.
- Tables, formulas and state machines are text; it cannot generate scenarios (25 hand-written; the rest are sentences prefixed "Verify").
- One status per unit; duplicated numbers in title, tags, notes and scenario drift on modification (41 of 59 modifications needed the notes rewritten).
- Modality tags added nothing demonstrable: marker words matched the hand tags poorly (recall 0.24 for `must`) and no check uses them.

**Verdict.** Sufficient as the authoritative *content*. Not sufficient as a system of record by itself, because nothing in it can verify consistency.

## 5. Structured

**Benefits (measured).** The only candidate that generates acceptance scenarios (16/16 observations, branch-level, with guards and worked examples), the only one that carries uncertainty into every scenario (12/12), and the only one whose conflict detection is a property of the resulting state: 7/16 by merge or by sequence, 0/8 false blocks, findings such as `invariant_violated` and `term_bounds`. It kept exact items the prose models lost (an explicit 403; the FastAPI version timeline as expressions).

**Limits (measured).**
- Meaning leaks out of the structure: 40% of stored characters are free text on discovery, 41–44% held-out; in 45 of 105 edits part of the claim exists only in a note. On held-out data only 38 of 249 preserved facts are carried by structure alone.
- The vocabulary does not close and is not shared: 300 of 426 symbols undeclared; two outside encoders invented about 680 identifiers and reused 4. Detection depends on identical spelling, so independent encoders defeat it (5/5 re-spelled contradictions silent).
- Much of the structure is inert: 54 of 153 constraints, 2 of 39 invariants and 0 of 13 idempotency units are evaluable; on held-out data 9 of 61 example pairs.
- No aggregates, quantifiers, sets or calendar arithmetic; Cal.com's interval algebra became opaque function names. Non-guarantees, obligations and "nothing happens" get placeholder effects.
- Fine granularity backfires at merge: two incompatible edits to one observation merged silently (CS-11, CS-13); "60" plus "min" merged to 60 minutes.
- Generation invents: 6 unsupported scenario items and 1 contradiction in 73; one scenario turned a non-guarantee into a guarantee.
- Poor retrieval and readability; needs an engineer to read.

**Verdict.** Not viable as the sole authoritative form: it is lossy exactly where the hard behavior is, and costs about three times the authoring. Valuable as an **optional attachment** for the subset that is tabular, numeric or stateful, where it does things prose cannot.

## 6. Graph / hybrid

**Benefits (measured).** Matches the prose model on preservation and question answering, with the best raw retrieval on discovery (48/52). Its fact layer caught 8/12 seeded contradictions with no false positives and named the contradicted observation. Sentence-level statements give finer identity than one unit per observation.

**Which components earned their place** (the designer's own ablation, 78 self-written questions, plus later independent results):

| Component | Result | Verdict |
|---|---|---|
| Embeddings as a derived index | reworded-question recall@5 0.38 (keyword) → 0.73 (keyword + embeddings); confirmed independently (6/19 → 13/19) | **earned**, as a rebuildable index |
| Entity aliases in keyword search | recall@5 0.63 → 0.71 on self-written questions; not confirmed independently (control: raw claim text matched every candidate) | unproven |
| Graph expansion in ranking | lowered MRR in every configuration (0.685 → 0.629 and worse) | **rejected**; the designer removed it from search |
| Typed links for "related behaviors" | 114 of 137 linked pairs already in each other's embedding top 10; 7 found by neither | marginal |
| Typed links for merge conflicts | 15/16 as shipped, 1/16 with author-written links stripped; blocks 12/12 compatible linked edits | **not conflict detection**; useful only as "review these together" |
| Facts | 146 keys for 147 facts; key agreement between encoders 0.10; held-out 137 keys for 140 facts; 8/12 → 0/12 with a synonym key; "3 minutes" vs "180 seconds" is a false error | does not work as built; works only with a governed key registry |
| Entities | agreement 0.89 given the designer's list; 101 entities for 110 statements on new repositories, 19 used once | cheap to agree on, little demonstrated use |

**Verdict.** The useful parts are verbatim statements plus an embedding index, which is the natural-language model with finer granularity. The graph layer adds authoring cost (118 of 169 links by judgment; 140 of 144 held-out links by judgment) without a demonstrated benefit beyond grouping for review.

## 7. Pure latent representation

Tested rather than assumed (hybrid experiment d). Changing a number, an operator or a modality in a statement leaves cosine similarity to the original at 0.98–0.997, against 0.79 to the nearest *different* statement. A vector cannot distinguish "at most 5" from "at most 50", or "must" from "must not".
It also cannot be diffed, cited or reviewed. An embedding is therefore unusable as the authoritative record of a rule. As a derived index it is cheap (0.24 s for 310 statements; a branch with 10 edits re-embeds 10 texts) and measurably useful for reworded queries.

## 8. Where the candidates agree, and where the disagreement is real

**Agreement (evidence from three independent designs).**
- Content-addressed immutable revisions, branches as pointers, per-unit three-way merge. No graph database, no vector database: SQLite and a numpy array sufficed.
- Uncertainty, open questions and source conflicts stay verbatim prose attached to the statement.
- Evidence is stored per unit and none of the three keeps it out of the content hash or marks it stale after a change.

**Real disagreement, and what the data says.**
- *Granularity.* One unit per observation (coarse identity, safe merges) versus 4.7 typed units (fine identity, unsafe auto-merge, 32 changed units for 12 changes). Sentence-level is the middle; its identity was reported fragile by the outside encoder.
- *Whether structure is content or annotation.* Where structure was the content, 40% still ended up as prose and outsiders could not reproduce the vocabulary. Where it was annotation on verbatim prose (hybrid facts), preservation was perfect and the annotation was unreliable. Neither design made structure both authoritative and reproducible.
- *What a link means.* All three used links to decide merge conflicts. The adversarial review shows a link carries "related", not "incompatible".

## 9. Ranking by question

| If the question is… | Best supported by evidence |
|---|---|
| Which form should hold the accepted behavior? | Verbatim natural-language statements |
| Which form lets code check consistency? | Typed terms, quantities and invariants, for the subset where they apply and only with a governed vocabulary |
| Which retrieval? | Exact id and keyword lookup, plus an embedding index over the claim text for reworded queries |
| Is a knowledge graph needed? | Not shown. Typed relations as review hints, yes; graph traversal, no measured benefit |
| Is a vector database needed? | No. A few hundred KB of vectors in SQLite/numpy; rebuildable |
| Can any candidate safely gate merges by itself? | No |
