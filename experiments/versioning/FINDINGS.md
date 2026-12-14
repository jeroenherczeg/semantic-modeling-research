# Versioning functional knowledge — findings (researcher D1, Phase 5)

Status: **completed experiment** for Part 1 (two real evolutions, one pure and one contested bug fix) and for the prototype (`vstore.py`, 36 tests). Everything about what Atlas *should* do is a **proposal** derived from that evidence. Nothing upstream was executed; "verification evidence" in the replays is **simulated**. I did not read `models/` or `evaluations/fixtures/`.

One caveat applies to every number below: the statements, their identities and the expected diff were all written by me. The replay proves the store reproduces *my* ground truth exactly; it does not prove the ground truth is right.

## 1. Immutable revisions: what is the immutable, content-addressed unit?

Four kinds of object are write-once and addressed by the hash of their canonical content; one thing is mutable.

| Object | Content | Why it is its own unit |
|---|---|---|
| **Statement version** | the opaque statement body | two revisions can share an unchanged statement and prove it is unchanged |
| **Revision** | parents + a complete map `identity → statement version, dependency links, lineage` including tombstones + the change sets it realises + metadata (git links, the verification evidence that justified a merge) | "the accepted specification at a point in history"; reconstruction needs no replay |
| **Change set** | ordered operations (add / modify / remove / supersede) + rationale + links | the unit of review; survives a rebase unchanged while revisions get new ids |
| **Attestation** | "statement versions X of revision R were verified pass/fail against git commit C by system V" | evidence that arrives after a revision exists must not alter it |
| *Branch (mutable)* | name → revision id | the only thing that moves |

The **identity** of a statement is not content-addressed. It is a name minted once and never reused, also not after removal (`test_synthetic_remove_leaves_tombstone_and_identity_is_never_reused`). Content addressing answers "is this byte-identical?"; identity answers "is this the same behavior?". They must be two different keys.

**Evidence citations must not be part of what makes a statement version "the same".**
- In the replay every statement body contains its citations (sha, path, lines, quote).
- One upstream commit therefore changed the content hash of every statement, 16/16 and 12/12, although only 12 and 5 changed functionally.
- With the default (identity) projection the store reports 11/11 shared actual statements as modified (`test_real_without_projector_everything_is_modified`).
- Only when the caller declares which part of a body is functional (`projector`) does the diff come out as 7 modified + 4 re-pinned.
- So a representation must expose a functional projection that is hashable separately from provenance, or keep provenance outside the revision entirely (section 8 argues for the latter).

Smaller observations:
- An independent, identical change on two branches yields the same revision id (`test_synthetic_same_split_on_both_sides_merges_cleanly`). That is good for deduplication, but it means wall-clock time and reviewer identity must be deliberately placed inside or outside the hash.
- A revision stores a full manifest, not a delta, so exact historical reconstruction is a lookup. That is free at 16 statements; at 10^5 it needs a tree structure (not explored).

## 2. Stable behavioral identity

### What the real data forces

- **Text cannot be the key.** PB-E09 before: "Authenticating with a valid OTP never changes the record's verified state…"; after: "…marks the record as verified when … sentTo equals the record's current email…". Almost no shared wording, opposite polarity, same behavior slot.
- **Evidence location cannot be the key.** ACT-E04 (reset hold) is functionally modified while its action code is byte-identical at both commits. Conversely PB-E05 is functionally unchanged and lost 2/2 citations in one commit.
- **The implementation concept cannot be the key.** ACT-E14 (automatic hold) is driven by the very field ACT-E08 (rollover overspending) is about. One field, two behaviors; E08 is unchanged.
- **Re-extraction does not reproduce statement boundaries.** Discovery ACT-012 covers what I wrote as ACT-E05, E06, E16 and E17; PB-002 covers PB-E01 + PB-E02; PB-005 covers PB-E05 + PB-E11. Identity cannot be recomputed from source; it has to be assigned once, stored, and every later extraction matched against existing identities.

### Decision procedure (proposal)

A statement's identity stands for **the question it answers**: subject + situation/trigger + observable ("what does resetting the hold do to the held amount?"). Given a before-statement S and the after-state:

1. Is that question still answered? **No → removed** (tombstone, no successors).
2. Answered by exactly one statement that answers no other pre-existing question? **Same identity.** Any difference in condition, number, modality, polarity or outcome → **modified**; else unchanged.
3. Answered by several statements (**split**)? If exactly one still has S's full trigger and observable, it keeps the identity and the others are new, `derived_from` S. Otherwise S is superseded by all of them.
4. Several before-statements answered by one after-statement (**merge**)? New identity superseding all, unless the others were special cases of one survivor, which keeps its identity.
5. Never decide by wording similarity, evidence location, or which code changed.
6. When "modify" versus "remove + add" is genuinely unclear, choose **modify**: history stays connected and dependents are flagged rather than orphaned. Record the doubt.

### Test against Part 1 (17 identity decisions)

| Case | Rule | Outcome | Confidence |
|---|---|---|---|
| ACT-E01, E02, E11 (operand/binding redefined) | 2 | modified | clear |
| ACT-E04 (consequence changed, code identical) | 2 | modified | clear once the dependency on E01 is seen |
| ACT-E05 (condition replaced + side effect), E06 (condition narrowed) | 2 | modified | clear |
| ACT-E09 (click opens a menu instead of transactions) | 2 / 6 | modified | **borderline**: the trigger persists, the outcome was replaced |
| ACT-E06 → E06 + E17 | 3 considered | modify E06 + add E17 (`derived_from` E06) | **borderline**: the old condition space is partitioned, but the actions differ |
| ACT-E13..E16 | – | added | clear |
| PB-E01 (narrowed, new 500), PB-E02 (widened) | 2 | modified | clear |
| PB-E09 (never → conditionally) | 2 / 6 | modified | **borderline**: defensible as remove + add |
| PB-E11, E12 | – | added | clear |

14 clear, 3 borderline, 0 where the procedure gave no answer. Every borderline case is modify versus supersede, so rule 6 was needed in 3 of 10 modifications. That is the rate at which a reviewer has to confirm identity; it cannot be mechanised.

### Test against splitting and merging (synthetic, in `test_vstore.py`)

- **1 → 2 and 2 → 1 with lineage.** Old identities are tombstoned with `by` links; `successors()` resolves an old identity to whatever is live now; each successor records `from`.
- **Split where one part keeps the identity** (the E06/E17 shape). The survivor's history reads `added, modified`; the carved-out part records `from`.
- **A split is an edit to every dependent.** Splitting ACT-E07 on the real after-state is refused because ACT-E15 declares a dependency on it (`test_synthetic_split_is_refused_while_dependents_still_point_at_the_old_identity`). The splitting change set must re-point each dependent, and choosing which successor a dependent now means is judgment.
- **Granularity pressure is real.** Had the accepted spec contained the discovery-style PB-002, the pocketbase change would have forced a split, because it narrows one half (E01) and widens the other (E02).

## 3. One change, several statements: the change set

Observed size of one upstream commit: actual = 12 functional operations (7 modify, 5 add) + 4 statements that only need citations moved; pocketbase = 5 (3 modify, 2 add) + 7.

- **The change set is the smallest consistent unit.** ACT-E01-after says the held amount is the selected hold and depends on ACT-E13, which the same change adds. Applying the E01 modification alone is rejected (`test_real_change_cannot_be_applied_partially_when_refs_are_declared`). Statement-by-statement acceptance would produce a specification that describes no version of the software.
- **Reviewed as a unit:** one change set = operations + rationale + links + the attention list (section 5).
- **Merged as a unit:** a branch = ordered change sets + verification evidence. The prototype applies a change set atomically and records on the merge revision which change sets it realised.
- **Keep the functional change set apart from the citation re-pin.** In the replay these are two change sets; branch revision 1 already has the new behavior with the old citations. A pocketbase reviewer then reads 5 operations, not 12.
- **Change sets and commits are n:m.** The pocketbase commit bundles three separable concerns (hook fires for unknown email; `sentTo`; verified upgrade) under a message ending in "etc.".
- **A functional diff exposes unintended edits.** The actual squash commit contains one concern plus a probably unintended change: "Hold for next month" (ACT-E05) lost its `To Budget > 0` condition, and per discovery ACT-012 the condition is back at the discovery SHA. In a functional change set that edit is an explicit modify operation someone must approve. This was the clearest practical benefit I found.

## 4. Deletion and supersession

- **Neither real change removed a behavior** (0 removals in 21 before-statements). Everything that disappeared was replaced by a changed answer. Pure removal exists only in synthetic tests, so I cannot report how it behaves on real data.
- **Proposal:** a removed identity stays in every later revision as a tombstone carrying the last statement version, a reason and `by` (successor identities; empty = plain removal). It is needed because:
  - the identity must never be reused;
  - merge must distinguish "they removed it" from "it never existed" to detect modify-vs-remove;
  - "both sides split it differently" is only visible if successors are recorded on the tombstone.
- **Tombstones and supersedes links are not alternatives.** Removal = tombstone without successors. Split / merge / replacement = tombstone with successors plus `from` on each successor. Old → new resolves stale references; new → old explains where a statement came from.
- **History queries** (all in the prototype):
  - state as of a revision (`checkout`, exact), optionally with tombstones;
  - per-identity event list (`added, modified, modified-nonsemantic, removed, superseded`) with change sets and, for merge revisions, the merged branch;
  - `successors(identity, revision)` and `body_at` for a tombstoned identity.
  - A query on a superseded identity should answer "superseded by X, Y at revision R", never "not found".
- **Negative statements make "remove" ambiguous.** PB-E09-before is "OTP login never changes `verified`". Removing it does not say the behavior was removed; it leaves the question unanswered. For negative requirements and non-guarantees, modification should be the default. This is another reason for rule 6.

## 5. Semantic diff: what should a reviewer see?

**actual #4778** (proposed review view)
1. *New concept:* automatic hold (E14) and the selection rule manual-if-non-zero-else-automatic (E13).
2. *Redefined quantities:* To Budget (E01), from-last-month (E02) and the displayed "for next month" (E11) now use the selected hold, shown before → after with the changed operand highlighted.
3. *Changed actions and menus:*
   - reset hold no longer releases an automatic hold (E04);
   - "Hold for next month" no longer requires To Budget > 0 and now clears income flags (E05);
   - "Reset next month's buffer" is offered only for manual holds (E06);
   - the income cell click opens a menu (E09);
   - new items and actions (E15, E16, E17).
4. *Not changed but affected:* E10 — the API still reports the manual hold, so UI and API can disagree. E03 — the hold action still refuses when To Budget ≤ 0 although the menu now offers it.
5. *Unchanged:* E07, E08 (re-pinned only).

**pocketbase**
1. Hook contract widened (E02; upstream marks it ⚠️ breaking).
2. Non-disclosure narrowed, new 500 path (E01).
3. Verified-state rule flipped (E09), with its dependency on the new `sentTo` (E11, E12).
4. Source text changed, behavior judged the same: E05, E07, E08, E10.
5. Untouched: E03, E04, E06.

| Part of the diff | Mechanical? | Result on the real data |
|---|---|---|
| added / removed / same identity | yes, given stored identities | 5/0/11 and 2/0/10, equal to ground truth |
| functional vs citation-only change | yes, given a functional projection | 7 vs 4; 3 vs 7, equal to ground truth |
| citation-only: "re-pinned" vs "source text changed" | yes (compare quotes) | pocketbase: 5 flagged; 4 are my textual-only cases, the 5th (E03) is a test count that changed because of another, added statement |
| "unchanged statement depends on a changed one" | yes, given declared dependencies | actual: 2 flags — E10 → E01 is the real inconsistency (ACT-014); E03 → E01 is benign. pocketbase: 0 |
| word-level before → after of a claim | yes | not evaluated |
| kind of modification (narrowed, widened, polarity flip, operand redefined) | no | assigned by hand in `expected_diff.json` |
| that E04 had to change at all | no; nothing in its code changed | found by reading; the dependency flag finds it only if the author forgot it (`test_synthetic_counterfactual_forgotten_statement_is_flagged`) |
| "source text changed but behavior equal" | no | 2 of 4 certain (comment, test rename); 2 are judgment (`originalApp`, removed nil guard) I could not settle by reading |
| new interactions among changed statements | no | E09 reads `sentTo` at redemption while E11 writes it in a background routine after the response; whether a fast redemption can miss the upgrade is not established |
| identity, splits, merges | no | 3 of 10 modifications borderline |

Two cautions:
- **The agreement is partly circular.** The functional projection is the claim text, which I wrote identically on both sides when I judged the behavior unchanged. With independently re-extracted claims every statement would differ textually and the mechanical diff would say "all modified". A wording-only change is structurally indistinguishable from a functional one.
- **A code diff is a poor proxy in both directions.** E04 changed with its action citations intact; PB-E05 is unchanged with all citations gone.

## 6. Three-way merge and conflict detection

Every row with a named type was exercised in `test_vstore.py`; scenarios with an invented side are named `synthetic`. The base is always the real actual `before` state, and one side is usually the real change.

| Conflict type | Detected structurally? | What the representation must hold | Left to a reviewer / LLM-assisted check |
|---|---|---|---|
| Same statement edited on both sides | yes (`same-statement`) | stable identity + version hash | which answer is right; whether they combine |
| …both only changed citations | yes, flagged `semantic: false` | functional projection | nothing; could be auto-resolved by policy (not implemented) |
| One side modifies, other removes | yes (`modify-vs-remove`) | tombstones in the revision | whether the removal was meant to cover the modified behavior |
| Both add the same identity differently | yes (`add-add`) | identity namespace | – |
| Dependency removed (A removes Y, B adds X depending on Y) | yes (`dependency-removed`), only for declared links | explicit dependency links, checked on the merge result | finding undeclared dependencies |
| Identity: both split the same statement differently; split vs modify | yes (`identity`, with both successor sets) | supersession recorded on the tombstone | reconciling two decompositions; always manual |
| Identity: same behavior added under two ids | **no** (tested: byte-identical body, clean merge, stated twice on main) | – | duplicate detection is a content question |
| Different statements jointly inconsistent, dependency declared | flag, not conflict (`dependency-changed`) | dependency links + "was this statement functionally changed on that side" | deciding whether it really is inconsistent (1 of 2 real flags was benign) |
| Different statements jointly inconsistent, no declared dependency | **no**; merges clean, contradiction lands on main (`test_synthetic_joint_inconsistency_WITHOUT_dependency_is_invisible`) | content the layer can evaluate: shared typed terms, comparable conditions/quantities, or executable rules | reviewer or LLM-assisted consistency check over the merged neighbourhood |
| Granularity conflict: one side rewrites a statement, the other side's new statement overlaps part of it | **no** (not tested; follows from opacity) | – | same |

- **The dividing line is sharp.** With opaque bodies the structural layer detects exactly the conflicts expressible as "two edits met at one identity or one declared link". Everything about meaning — contradiction, overlap, duplication, subsumption — is invisible.
- **Dependency links are the cheapest structure that moves real cases across that line.** They caught the one real cross-statement inconsistency (E10/E01), they make partial application of a change fail, and they make splits honest.
- **But links are extra authoring work and themselves a judgment.** I declared 25 links on 16 after-statements of actual (1.6 per statement) and 7 on 12 for pocketbase; I cannot show either set is complete.
- **Links will not appear by themselves.** In the 153 discovery observations, written without any instruction to link, 48 mention another observation id somewhere and only 5 do so in the claim.
- **A trap found while building this:** a citation re-pin touches every statement, so "this side touched the statement" must mean "functionally changed". Otherwise the re-pin silences every attention flag; my first replay reported 0 flags for that reason.

## 7. Reconciling a long-lived branch with a moved main

Tested with a synthetic branch against the real change landing on main:

- **Replay (rebase)** applies the branch's change sets one by one on the new main, checking each modify/remove against the statement version its author saw. It stops at the first change set that no longer applies, names it, and leaves the branch untouched. The change set id is preserved; revision ids are new and carry `rebased_from`.
- **Merging main into the branch** gives the same statements (`test_synthetic_merge_and_rebase_agree_on_content_when_clean`) with a different history and unchanged old revision ids.
- **Neither notices semantic staleness.** A branch statement that silently assumes the old To Budget formula and declares no dependency rebases without a warning (`test_synthetic_rebase_cannot_see_dependency_staleness_without_refs`).

Proposal:
1. `main` is a linear first-parent chain of verified merges; each merge revision immutably binds its change sets and the verification evidence that justified it.
2. Reconcile by replaying change sets, because approval attaches to a change set and must be invalidated per change set, not per branch. A replayed change set keeps its approval only if every operation applied against the version its author saw and its attention list against the new base is empty.
3. Verification evidence is about a pair (specification revision, code commit). After reconciliation the pair is new, so earlier verification never carries over.
4. Old revision ids stay valid objects after a rebase, so external pointers (a PR comment, a verification record) still resolve. That comes free with content addressing and is the main argument for allowing rebase at all.

Not testable here: how often real long-lived functional branches conflict. Both real changes are single commits against a base that did not move.

## 8. Traceability to Git

**Links.** Three roles appeared in the replays:
- a revision *observed at* a commit (the extraction base);
- a change set *implemented by* commit(s) or a PR;
- a merge *verified against* a commit.

They are n:m (section 3) and belong on the change set and the merge revision, not on statements. `revisions_for_git(sha)` answers "what does this commit mean for the specification?".

**Bug fix that restores specified behavior (real, pocketbase).**
- PB-025 ("a non-matching MFA rule skips MFA") was asserted by tests that are byte-identical at good, regressed and fixed commits; only the implementation moved.
- In the replay this is three attestations on one unchanged statement version (pass, fail, pass) and zero specification revisions. The fix commit resolves to an attestation, not a revision.
- The regression is a failed verification of an unchanged statement, which is exactly what an external verifier should report.
- Caveat: that the regression was observable is inferred from reading the code; no test was run.

**"Labelled a bug fix" is not the criterion (real, actual #7272).** Timeline of "cover an over-budgeted month from a category":
- originally unguarded;
- #5988 (a feature) introduced a clamp on the category's budgeted amount, with a comment stating that intent;
- #7272 (release note category Bugfixes) changed it to the category's balance and added the first tests.

A specification extracted at any commit in between contains the budget-based clamp, so the "fix" changes an accepted statement and has to go through a branch.

**Proposed rule.** A code change needs no specification change iff the affected statement:
- was accepted with evidence of intent independent of the implementation (test, doc, decision), and
- that evidence is unchanged across the fix.

Otherwise the fix is a functional change, or the accepted statement was wrong. The latter is also a specification revision (a "correction") and worth distinguishing from "behavior changed". This makes the `intent` field load-bearing for versioning: in the discovery set 31/153 observations are observed-only and 24 unclear, so for 36% a later "bug fix" could not be classified without a human decision.

**Evidence citations when code moves** (measured, `results/citation_drift.json`). For each cited quote, I looked for it in the same file at a later commit:

| From → to | citations | same line | found elsewhere | gone | statements with no surviving citation |
|---|---|---|---|---|---|
| actual before → after (1 commit) | 28 | 12 | 12 | 4 | 2 of 11 |
| actual after → discovery SHA | 50 | 16 | 30 | 4 (file gone) | 1 of 16 |
| pocketbase before → after (1 commit) | 41 | 11 | 20 | 10 | 2 of 10 |
| pocketbase after → discovery SHA | 54 | 27 | 20 | 7 | 0 of 12 |

- After a single commit only 27–43% of citations are still on the cited line.
- "Found elsewhere" is optimistic, because short quotes re-anchor to the wrong place. ACT-E01 cites `'buffered',`; after the change that text still occurs in the file on a line with a different meaning, while the cited fact is gone.
- Evidence is concentrated in the discovery set: 29 files are cited by ≥5 observations and one architecture document by 30, so one edit unsettles many anchors at once.

Proposal:
- A citation is an immutable fact about one commit (sha, path, lines, quote) and is never "updated".
- Moving to a new commit produces a new evidence record for the same statement version, with the re-anchoring outcome recorded (same / moved / lost / replaced by hand).
- A statement whose citations are all lost is not thereby changed or wrong; it is unevidenced at that commit, a state the model needs.
- Keeping citations inside the statement, as the envelope does, forces a new version of every statement on every commit.

## 9. What I could not determine, and what would settle it

1. **Is the ground truth right?** Identities, claims and the expected diff are one researcher's. *Experiment:* a second, blind researcher extracts before/after for the same commit pairs and writes their own diff; measure agreement on added/modified/removed and on identity. I expect identity agreement to be the weak number, given the granularity mismatches with discovery.
2. **Can identity be maintained across independent re-extraction?** *Experiment:* give an extractor the accepted statements at `before` plus the code at `after` and ask for operations against existing identities; score against `expected_diff.json`. Repeat without showing the accepted statements and match afterwards.
3. **Wording-only versus functional change.** Not separable structurally. *Experiment:* paraphrase unchanged claims and perturb one number or condition in others; measure how each representation's diff (and an LLM judge) separates them. The three competing representations should differ most here.
4. **Completeness and cost of dependency links.** *Experiment:* have two agents independently propose links for the 153 observations; measure overlap, and how many seeded contradictions in the Phase 3 fixtures lie along a declared link.
5. **Real removals, concurrent branches and merge conflicts.** None occurred in two single-commit changes. *Experiment:* replay two upstream PRs that touched the same area close in time as two functional branches. Candidates in actual are #5239 and #5735 (both about hidden categories in bulk budget actions); whether they were open concurrently was not checked. #5988 → #7272 gives a three-step sequence.
6. **The two "equivalent by judgment" cases** (pocketbase `originalApp`, removed nil guard). Settling them requires running upstream tests with a hook that wraps the request in a transaction or clears `e.OTP`, which this phase forbids.
7. **Was dropping `To Budget > 0` in ACT-E05 intended?** The commit that restored it was not located. *Experiment:* `git log -S` on `ToBudgetMenu.tsx` plus the PR discussion (external, not consulted).
8. **Whether the pocketbase regression was observable.** It rests on reading that an empty result yields `sql.ErrNoRows`. *Experiment:* run the unchanged test `no mfa wanted (mfa rule check failure)` at `cc833ad`.
9. **Scale.** Full-manifest revisions and whole-store scans for git links are fine at 16 statements; nothing here speaks to 10^4–10^5 statements or thousands of revisions.
10. **Who mints identities on parallel branches,** so that two branches adding the same behavior do not create two identities. Not addressed; the prototype only shows that this case is invisible.
