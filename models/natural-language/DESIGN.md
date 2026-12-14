# B1 — natural-language model: design

Status: experiment, completed for the discovery set (153 observations). Everything under "Measurements" was
run on this dataset only; numbers marked *self-test* come from questions and seeded changes that I wrote
myself after reading the data, so they are optimistic. Nothing here has seen the evaluation fixtures.

## 1. Hypothesis and verdict in one paragraph

Hypothesis: versioned prose assertions, prose scenarios and lightly typed links between them are a sufficient
authoritative representation of functional behaviour.

What I found: prose is sufficient to **store, read, cite, retrieve and version** all 153 observations without
losing a condition, number or doubt (trivially so, because the prose is kept verbatim). It is **not sufficient
to check or reason**: without an LLM the store cannot tell whether two differently worded sentences disagree,
cannot evaluate a formula or a decision table, and cannot generate a scenario. The part of consistency and
merge safety that does work comes from the small amount of structure I added (identity, links with a text
pin), not from the prose. Section 8 lists the failures with observation ids.

## 2. The representation

One stored item, the **unit**: a JSON object whose content is a piece of prose. There is no other structure
for behaviour: no actors, triggers, states or quantities as fields.

| field | required | meaning |
|---|---|---|
| `id` | yes | stable identity, never reused, never changed. Convention `<OBS>.<letter><n>` (`PB-009.a`, `PB-009.u`, `PB-009.c`, `PB-009.s1`, `PB-011.q`); any unique string works |
| `kind` | yes | `assertion` (a behaviour), `question` (an open question; the behaviour is not established), `caveat` (doubt about a unit), `conflict` (sources disagree), `scenario` (Given/When/Then prose) |
| `text` | yes | **the authoritative content**, plain prose. For a scenario: one step per line |
| `title` | no | short label used for headings and search |
| `modality` | no | tags from a fixed list: `must`, `must-not`, `may`, `only-if`, `at-most`, `at-least`, `at-most-once`, `eventually`, `not-guaranteed`, `is-defined-as`, `unknown` |
| `epistemic` | assertion/question | `explicit` \| `inferred` \| `unknown` (`unknown` ⇔ kind `question`) |
| `intent` | assertion/question | `intended` \| `observed` \| `unclear` |
| `obs` | no | observation ids this unit encodes (the unit ↔ observation mapping) |
| `source` | no | `{repo, sha, researcher}`; `repo` is the grouping used by the spec view |
| `links` | no | `[{rel, to, why, pin}]`, see below |
| `notes` | no | list of prose lines with supplementary detail (formula text, table rows, constants) |
| `modeling_note` | no | why the behaviour resists a plain sentence (kept from the observation) |
| `evidence` | assertion | `[{path, lines, kind, quote, test_id?, repo, sha}]`. A unit with no evidence must be `unknown` |

**Links** are the only relationships. `rel` is lightly typed; `why` is a prose reason and is mandatory by
convention; `pin` is a 12-hex hash of the *target's text at the time the link was written*.

| rel | from → to | strong? |
|---|---|---|
| `about` | caveat/conflict → the unit it qualifies | yes |
| `verifies` | scenario → assertion | yes |
| `exception-of`, `refines`, `depends-on`, `contrasts-with`, `together-imply`, `same-term` | assertion → assertion | yes |
| `questions` | question → assertion | yes |
| `involves` | caveat/conflict → another unit its text names | yes |
| `see-also` (or any other word) | anything | no |

"Strong" means: if the two ends are changed on different branches, the merge stops (section 5).
A primary unit (assertion/question) together with the caveats, conflicts and scenarios attached to it by
`about`/`verifies` is called a **family**; search and rendering work on families.

Decisions the brief left open, and what I chose:

- **Granularity: one assertion per observation, not atomic sentences.** The paragraph is stored verbatim;
  sentences are *derived* deterministically (`_derived.sentences`) and used for diff, three-way merge and
  contradiction heuristics. Reason: splitting by hand loses anaphora ("it", "the same failure", "otherwise")
  and I would have had to rewrite 327 sentences, each a chance to drop a condition. Cost: coarse identity
  (section 8, L7). Sentence-level retrieval was measured and is not better (section 7).
- **Uncertainty and source conflict are separate units**, not fields, so they can be added, resolved
  (removed), versioned and linked independently, and so that a conflict can point at several assertions.
- **Controlled modality vocabulary: kept as tags, benefit not demonstrated.** See section 7: marker words in
  the verbatim prose agree poorly with my hand tags, and no operation of the adapter depends on the tags
  except rendering and vocabulary validation.
- **Scenarios are authored prose units**, not generated. Without an LLM I found no honest way to generate
  Given/When/Then from a paragraph; the fallback is a checklist of the unit's own sentences, labelled DERIVED.
- **Detail** (the observations' free-form `detail` objects) is flattened mechanically into `notes` lines
  (`label: value`). This is the one place where the "prose only" claim is bent: 493 note lines on 105 units
  are key/value fragments, not sentences.

## 3. Storage and versioning

sqlite (`store.sqlite` in the workdir), stdlib only.

- `blobs(hash, body)`: canonical JSON of one unit version, content-addressed (sha256).
- `revisions(id, parents, tree, message, meta)`: `tree` maps unit id → blob hash (full map per revision,
  about 25 kB for 320 units). The revision id is a hash of tree, parents, message and meta: immutable and
  reproducible (two stores loaded with the same file get the same revision id).
- `branches(name, rev)`; `working(branch, unit_id, hash)` holds uncommitted changes per branch.
- `fingerprint(ref)` = sha256 over the sorted (unit id, blob hash) pairs.

Reads with `ref=None` see the checked-out branch *including* uncommitted changes; a branch name or revision
id reads committed state. A checked-out revision id is read-only.

**Modified vs new.** Identity is the id and nothing else. Same id, different text = modified, however much
the text changed. A rewrite stored under a new id is remove + add; `diff` only *hints* at it ("resembles
removed unit X") when a sentence of the added unit is lexically close to one of a removed unit. Splitting or
merging units has no lineage. This is a convention the encoder must follow, not something the store can know.

**Diff** of a modified unit names the fields and, for `text`, which sentences were rewritten / removed /
inserted, which numbers disappeared or appeared, and which modality marker words were lost or gained.

## 4. Retrieval (no LLM)

- Exact: `get`, `units_for_observation`, `observations_for_unit`, `provenance` (caveats, conflicts and
  scenarios return the evidence of the unit they are attached to, marked `inherited_from`).
- `search`: BM25 (own implementation, k1 1.2, b 0.75) over one weighted bag per family: title ×3, text ×2,
  notes ×1, evidence quote/path/test id ×0.5, modeling note ×0.3; attached caveats, conflicts and scenarios
  are added at half weight. Tokens are lower-cased, stop-word filtered, suffix-stripped; identifiers also yield a
  joined token so `requestOTP`, `request-otp` match. The result is the family's primary unit, followed by an
  attached unit when that unit alone matches the query better than the primary.
- Dense ranker, **on by default because I measured a benefit** (section 7): `BAAI/bge-small-en-v1.5` over
  title + text of each primary unit, fused with BM25 by reciprocal rank; vectors are a cache keyed by text
  hash. `Model(workdir, embeddings=False)` or `NL_EMBEDDINGS=0` gives the purely lexical model; if the
  encoder cannot be loaded the adapter silently stays lexical.
- Abstention ("the dataset cannot answer this"): `search` returns `[]` when the best cosine similarity is
  below 0.65 (hybrid) or the best family covers less than 25 % of the query's IDF mass (lexical). Both
  thresholds were set on my own questions.
- `related`: outgoing links, incoming links (`inverse:<rel>`), units of the same observation, then lexical
  neighbours labelled `lexically-similar` with the shared rare terms as the reason.

## 5. Merge: how incompatible changes to *different* units are detected

Three-way, per unit, base = nearest common ancestor.

Same unit changed on both sides: fields are merged independently; list fields set-wise; `text` by a
sentence-level diff3. Different sentences changed → merged mechanically with a `sentence-level-automerge`
warning (the result is not checked for meaning). Same sentence changed → `same-unit` conflict.

Different units. Prose gives no way to decide compatibility, so the merge uses two proxies and stops
(`revision: None`) when either fires:

1. **Linked units** (`linked-units-changed`): unit A's meaning (text, modality, epistemic, intent) changed on
   one side and unit B's on the other, and a strong link joins them (in the base or in the merged state).
   This includes: an assertion reworded while its caveat or scenario was edited or newly added on the other
   branch. The claim is not "these contradict" but "neither author saw the other's text; a reader must look".
2. **Lexical signals** (`possible-contradiction`): for every pair (changed on source) × (changed on target),
   sentences that are similar (IDF-weighted containment ≥ 0.60) and give different numbers for the same
   following word (`5 attempts` / `3 attempts`); or near-identical sentences that differ by a negation, an
   antonym from a small fixed list, or a modal word.

Also: `modify-remove`, and `dangling-link` when one side removed the target of a link in a unit the other
side touched. Non-blocking `warnings` report weakly linked or merely similar concurrent changes.

Consequences, stated plainly: (1) fires on harmless concurrent rewordings of linked units (false positive by
design), and is only as good as the hand-made links; (2) only sees contradictions that reuse wording. Two
contradictory changes to unlinked units in different words merge cleanly (section 8, L1).

## 6. Consistency check (`check`)

Each finding: `units`, `kind`, `reason`, `severity`.

| kind | severity | what it means |
|---|---|---|
| `dangling-link`, `orphan`, `missing-evidence`, `invalid-field` | error | structurally broken |
| `stale-link` | review | the target's prose changed after the link was written (pin mismatch). After any modification this lists every caveat, scenario and dependent assertion written against the old text; `{"op":"repin"}` records that someone re-read them |
| `possible-contradiction` | warning (info if the two units are joined by `exception-of`/`contrasts-with`) | the lexical signals of section 5, over all assertion/scenario sentence pairs that share ≥ 3 uncommon stems |
| `near-duplicate` | review | two assertions contain almost the same sentence |
| `recorded-conflict` | info | a `conflict` unit: the sources disagree and the data says so |
| `open-question` | info | a `question` unit |

`info` findings are not defects of the encoding; they are listed so that recorded disagreement is not
mistaken for settled behaviour. A harness that counts false positives should filter on `severity`.

## 7. Measurements

Encoding (by me): 153 observations → **320 units** (142 assertions, 11 questions, 107 caveats, 35 conflicts,
25 scenarios), 451 links. `data/discovery.jsonl` is **420,649 bytes**, of which prose text 90,869, evidence
143,470, links 46,639, notes 24,452. Hand work: 153 titles, 153 modality tag sets, 241 typed links with
reasons, 25 scenarios. Copied verbatim by `tools/build_data.py`: every claim, uncertainty, conflict text and
evidence entry; `detail` flattened to notes. Nothing left out, so there is no `NOT_ENCODED.md`.

Run times (lexical mode, this machine): load 0.01 s, first search 0.06 s (builds the index), later searches
0.4 ms, `check` 0.09 s, render of all units 2 ms. Hybrid mode: first search in a fresh process 3.5 s (loads the encoder and embeds 153 texts), then
5.6 ms per search.
Sqlite file after load 720,896 bytes; each further revision stores a 25 kB tree plus the changed blobs.

Granularity: primary units have 2.14 sentences on average (max 5), 388 characters on average (max 759);
31 are a single sentence, 8 of them longer than 400 characters (e.g. TMP-031: 651 characters, about eight
rules joined by semicolons).

Retrieval, *self-test*, 56 answerable questions (31 reusing source vocabulary, 25 reworded), 16
unanswerable (12 near-domain, 4 far). Hit = a unit of an expected observation in the top k.

| ranker | hit@1 | hit@3 | hit@10 | hit@3 reworded |
|---|---|---|---|---|
| BM25 over families (lexical adapter) | 41/56 | 48/56 | 54/56 | 18/25 |
| BM25 over single units | 43/56 | 49/56 | 54/56 | 19/25 |
| BM25 over sentences | 33/56 | 48/56 | 52/56 | 19/25 |
| bge-small alone | 42/56 | 51/56 | 55/56 | 21/25 |
| adapter default (BM25 + bge-small, RRF) | 45/56 | 54/56 | 55/56 | 23/25 |

Abstention, *self-test*: lexical rule 7/16 unanswerable refused, 1/56 answerable wrongly refused; hybrid rule
10/16 refused, 0/56 wrongly refused. Every far-domain question is refused; near-domain questions ("What is the
retention period of a closed workflow's history?", "What is the minimum password length for new users?")
mostly are not: 6 of 12 answered in hybrid mode, 9 of 12 lexically. The lexical coverage threshold cannot be raised: at 0.5 it
refuses 13/56 answerable questions.

Controlled modality vocabulary: agreement between my hand tags and marker words found in the verbatim prose
(153 primary units): `must` recall 0.24 (declarative prose says "returns", not "must return"), `is-defined-as`
0.22, `not-guaranteed` 0.33, `must-not` recall 0.75 / precision 0.48, `only-if` 0.79 / 0.58, `eventually`
0.67 / 0.28. So a lexicon cannot recover modality from free prose, and the tags are an unverified human
judgement. A controlled vocabulary would only help if encoders *rewrote* sentences to use the marker words,
which I did not do because it conflicts with keeping the source wording.

Consistency, *self-test* (`experiments/selftest_consistency.py`): 15 contradicting sentences added as new,
unlinked units: **6/15 found** — numbers with near-identical wording 3/3, reworded numbers 0/3, negation of a
near-identical sentence 3/3, paraphrased contradictions 0/6. 6 harmless additions: 0 flagged. Baseline on the
untouched dataset: 0 errors, 1 false warning (TMP-005.s1 vs TMP-028.a), 1 info (IMM-015 "30 days" vs IMM-016
"0 days", a real tension already recorded as `exception-of`). The thresholds were tuned until this baseline
was clean, i.e. on the same data.

Merge, *self-test*, 11 hand-made two-branch cases: 8 behave as intended (clean unrelated merge, sentence-level
automerge, same-sentence conflict, linked-unit conflict, assertion vs caveat, assertion vs newly added
scenario, removed dependency, unlinked number contradiction with shared wording). 1 false conflict (harmless
rewording of PB-003 and PB-004 on two branches). 2 missed contradictions (ACT-025 "two decimal places" vs
ACT-026 "integers"; IMM-028 vs a paraphrased new unit).

Tests: `tests/test_model.py`, 33 tests, all pass; `demo.py` runs the 8 demonstrations.

## 8. Known limits (with counterexamples from the dataset)

**L1. A contradiction in different words is invisible.** `check` found 0/6 paraphrased seeds. Adding "Album
editors are permitted to move other members' photos to the trash" next to IMM-004 ("only the asset owner can
trash…") raises nothing. On merge, ACT-026 (all arithmetic on integers) and a changed ACT-025 ("the mean is
kept with two decimal places") merge cleanly: the units are not linked (ACT-026 is one of 4 primary units
with no link to another primary unit: ACT-026, PB-001, PB-035, TMP-036) and share no near-identical sentence.

**L2. Decision tables are flattened and cannot be inspected.** TMP-013..018 form an abort-reason × Update-
state matrix; here they are six paragraphs. The store cannot answer "which state/reason cells are
unspecified", cannot notice that TMP-016 and TMP-017 assign different outcomes to "workflow task failure" (it
is recorded only because the researcher wrote a conflict unit), and a change of one cell shows up as
"sentence 1 rewritten". Same for PB-024 (cause → status/message/effect) whose table survives only as `notes`
lines like `table[2].status: 400`.

**L3. Formulas and derived values are text.** ACT-001, ACT-004, ACT-005 are recurrences; ACT-003's
conservation property (a deficit is counted exactly once) exists only as a `together-imply` link with a prose
reason. Nothing can recompute ACT-038's fixture (February To Budget = −90) or notice a sign flipped in an
edit. The lexical number check does not understand operators: PB-004 says "10 or more" and "> 9" for the same
threshold and the test names say "< 9"; to the code these are just the numbers 10 and 9.

**L4. Configuration-dependent behaviour is spread over units and cannot be evaluated.** The effective
retention of an Immich trashed asset depends on `trash.days`, `trash.enabled`, `nightlyTasks.startTime`,
`nightlyTasks.databaseCleanup` and a lock (IMM-015..018). A question such as "what is the retention when
trash.days is 7 and database cleanup is off" retrieves the right four units and no answer; "never" is in
the last clause of IMM-017.

**L5. Overloaded terms are not disambiguated.** "Trashed" means `deletedAt` set, `status = trashed`, or
`deletedAt <= cutoff` (IMM-008, 011, 014, 019, 032); `carryover` means rollover on expense categories and
auto hold on income categories (ACT-003, ACT-007). Search for "trashed" ranks all of them by word overlap;
the only handle is five hand-made `same-term` links. Nothing stops a new unit from using the word in a
fourth sense.

**L6. Linked-unit conflict detection over-reports and depends on hand links.** Two harmless rewordings of
PB-003 and PB-004 on different branches block the merge. Conversely the mechanism is blind where I did not
draw a link; 241 links for 153 observations were my judgement and were not reviewed by anyone.

**L7. Coarse identity.** TMP-031 is one 651-character sentence carrying about eight independent rules
(ID length, generated UUID, defaulted stage, unsupported ADMITTED, two feature flags); TMP-035 is 759
characters. Two branches editing different clauses conflict as `same-unit`, and the diff says "sentence 1
rewritten". Sentence splitting is a regex: it splits TMP-021 inside a quoted error message ("…processed by
worker. Probably, …"). Evidence is attached to the unit, not the sentence: ACT-001 has four quotes for three
sentences and nothing records which supports which, nor flags evidence that no longer supports an edited
sentence.

**L8. Scenarios are not generated and are a second copy.** 25 of 153 observations have an authored scenario;
the rest render as a checklist of their own sentences, which is not a scenario. An authored scenario repeats
values from its assertion (PB-009.s1 repeats 5 and 180); when the assertion changes the pin marks the
scenario STALE, but nothing can tell whether it is still correct.

**L8b. Notes duplicate numbers from the text and can drift silently.** PB-004.a says "10 or more" in the text
and `limit.max non expired otps per record: 10` in a note. Changing the text to 5 leaves the note at 10 and no
check reports it (text and notes of one unit are never compared).

**L9. Rules by omission, absent transitions and non-guarantees are storable but not checkable.** IMM-037
(no transition out of `deleted`), ACT-019 (no overdraft check), ACT-033 (hold never re-validated), TMP-003
(admitted Updates are not durable) are plain sentences and read well. But "there is no X" has no formal
counterpart, so adding "a force-deleted asset can be restored within 5 minutes" contradicts IMM-007/IMM-037
without any signal.

**L10. Order and precedence.** PB-021 ("the check precedes the AuthRule and MFA checks") and TMP-030 (four
guards in a fixed order) state order in prose; a unit that states a different order is not detected.

**L11. Abstention is weak.** Near-domain unanswerable questions return plausible units (6/12 in hybrid mode,
9/12 lexical, *self-test*). The store has no notion of coverage: it cannot say "OAuth2 is out of scope",
although the PocketBase report says so, because scope boundaries were not part of the observations.

**L12. The modality tags are unverified and unused by any check** (section 7). I cannot show they are needed.

**L13. Information preservation was not really tested here.** I kept every claim verbatim, so preservation on
this dataset is 100 % by construction (a test asserts it). The representation does nothing to *stop* a
different encoder from paraphrasing a condition away; only the guide asks them not to.

**L14. Thresholds** (sentence similarity 0.60 / 0.72 / 0.55, abstention 0.25 / 0.65) were tuned on these four
repositories and on my own questions. Expect them to be off elsewhere.

## 9. What the representation cannot express (explicit list)

It can *state* anything a sentence can state. It cannot express, in a form code can use:

- a condition as something evaluable (no truth value for "To Budget > 0" given a state);
- a quantity with unit, operator and the setting it comes from (only digits near words);
- a state machine: states, allowed transitions, and therefore *absent* transitions;
- a decision table with its dimensions, so gaps and overlaps cannot be found;
- a formula or recurrence that can be computed or compared;
- which actor a rule binds (server, client, worker) as a queryable field — TMP-012 and TMP-036 are
  obligations on other actors and look like any other assertion;
- the scope of a guarantee (per run, per record + IP, in-memory only) as a field;
- that two words mean the same thing, or one word means two things, beyond a hand-made link;
- which sentence a piece of evidence supports;
- coverage: what the specification deliberately does not talk about.

## 10. Self-evaluation

| criterion | assessment |
|---|---|
| Readability | Good. Units read as the researcher wrote them; the spec view is the stored text plus fixed labels. Long single-sentence units (TMP-031, TMP-035) are hard to read and a table would be better. |
| Expressiveness | Everything can be said; nothing can be computed. Awkward: ACT-001/004/005 (formulas), TMP-013..018, PB-024 (matrices), IMM-007 (state machine), IMM-015..018 (interval from settings). |
| Retrieval | Adequate: 54/56 hit@3 hybrid, 48/56 lexical (*self-test*). Reworded questions are where lexical fails (18/25). Weak at knowing what is not there. |
| Consistency checking | Weak. Reliable only for structure (links, evidence, stale pins) and for contradictions that reuse the wording. 0/6 on paraphrases. |
| Versioning | Good mechanically: exact reconstruction, branch isolation, sentence-level diff and merge. The meaning of a change is not understood: "numbers removed ['5'] added ['3']" is the deepest the diff goes. |

## 11. Not done

- No unit was split below observation level; atomic assertions were not tried as a stored form, only as
  derived sentences.
- Scenarios exist for 25 observations only.
- Links were authored once and not reviewed; no inter-annotator check.
- No lineage for splitting/merging units; no per-sentence evidence.
- Revision trees are stored in full per revision (fine at 320 units, not designed for 100k).
- Nothing was evaluated on held-out repositories.

## 12. Files

`adapter.py` (class `Model`), `demo.py`, `tests/test_model.py`, `data/discovery.jsonl`,
`tools/annotations.py` (the hand-written metadata), `tools/build_data.py` (assembles the data file),
`experiments/` (self-tests and their `results_*.json`), `ENCODING_GUIDE.md`.

```
.venv/bin/python models/natural-language/demo.py
.venv/bin/python -m unittest discover -s models/natural-language/tests
.venv/bin/python models/natural-language/experiments/selftest_retrieval.py --embeddings
.venv/bin/python models/natural-language/experiments/selftest_consistency.py
.venv/bin/python models/natural-language/experiments/measure.py
```
