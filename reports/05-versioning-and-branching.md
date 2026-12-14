# 05 — Versioning and branching of functional knowledge

Status: **completed experiments** — a representation-neutral revision store (`experiments/versioning/vstore.py`, 36 tests passing),
replay of two real upstream changes, one real bug fix, synthetic conflicts (labelled synthetic), and the same changes replayed through
all three candidate models. The design statements are **proposals** derived from those results. Full detail: `experiments/versioning/FINDINGS.md`.

## 1. What was tested

| Experiment | Data | Result |
|---|---|---|
| Real change 1 | Actual Budget #4778, auto hold for future months; `02c59d9a` → `47cb5e1e`; 11 → 16 statements | 7 modified, 5 added, 0 removed, 4 unchanged |
| Real change 2 | PocketBase OTP `sentTo` change; `10a5c685` → `9f606bde`; 10 → 12 statements | 3 modified, 2 added, 0 removed, 7 unchanged |
| Real bug fix (restores behavior) | PocketBase `846136dc` "restored mfa ErrNoRows check" | 0 specification revisions; three attestations pass / fail / pass |
| Contested "bug fix" | Actual #7272, labelled Bugfixes | changes behavior a feature had introduced deliberately; needs a branch |
| Quote validation at both commits | 189 evidence entries | 189 / 189 exact |
| Neutral store replay | both changes | `main` at before + change sets on a branch + verified merge reproduces after exactly; before still reconstructs |
| Synthetic conflicts in the neutral store | 22 tests | same-statement, modify-vs-remove, add-add, split-vs-split, dependency-removed detected; undeclared contradictions merge clean |
| Replay through each candidate model | both changes, encoded by outside encoders | all three: 7/7 + 3/3 modified found, 5/5 + 2/2 added found, 0 unchanged reported as changed, clean merge, before reconstructable |
| 30 synthetic two-branch scenarios per model | discovery data | branch isolation 30/30, history reconstruction 30/30 for all three; conflict detection in report 04 |

Caveat: the versioning researcher wrote the statements, the identities and the expected diff, so agreement between the mechanical diff and the ground truth is partly circular. Neither real change removed a behavior; removal is covered only by synthetic tests.

## 2. Findings that constrain the design

**Identity must be assigned and stored. It cannot be derived.**
- Wording fails: PB-E09 flips from "never changes the verified state" to "marks the record as verified when…" with almost no shared words; it is the same behavior slot.
- Code location fails: ACT-E04 changed functionally while its cited code is byte-identical at both commits; PB-E05 is unchanged and lost all its citations.
- Re-extraction fails: discovery ACT-012 corresponds to four statements in the second extraction.
- 3 of 10 real modifications were borderline between "modified" and "replaced" and need a reviewer.

**Evidence must live outside the functional content of a statement.**
With citations inside the statement, one upstream commit changed the hash of 16/16 and 12/12 statements, although only 12 and 5 changed functionally.
After a single commit, 27–43% of citations were still on the cited line; short quotes re-anchor to the wrong place.

**The change set is the smallest consistent unit.** Applying one statement's modification alone was rejected because it depends on a statement the same change adds.
Change sets and code commits are many-to-many: the PocketBase commit bundles three functional concerns; the Actual commit carries one probably unintended edit (ACT-E05 lost its `To Budget > 0` condition), which a functional diff makes visible as an explicit operation to approve.

**A "fix" label is not the criterion.** No specification change is needed only if the statement had evidence of intent independent of the implementation and that evidence is unchanged across the fix.
115 of the 383 extracted observations are observed-only or unclear in intent; for those a later fix cannot be classified without a human decision.

**The structural layer has a sharp limit.** With opaque statement bodies it detects exactly the conflicts expressible as two edits meeting at one identity or one declared link. Contradiction, overlap, duplication and subsumption are invisible to it.

## 3. How each candidate supports versioning (measured)

| Capability | Natural language | Hybrid | Structured |
|---|---|---|---|
| Immutable, content-addressed revisions | yes | yes | yes |
| Fingerprint reproducible on reload | yes | yes | yes |
| Branch isolation (30 scenarios) | 30/30 | 30/30 | 30/30 |
| Historical revision reconstructable | 30/30 | 30/30 | 30/30 |
| Real changes replayed, observation-level diff correct | 12/12, 5/5 | 12/12, 5/5 | 12/12, 5/5 |
| Changed units a reviewer sees for Actual (12 functional changes) | 13 | 23 | 32 |
| Changed units for PocketBase (5 functional changes) | 5 | 15 | 19 |
| Native changes an outsider wrote per neutral edit | 1.5 | 1.5 | 3.1 |
| Both branches edit the same observation incompatibly (6) | 6 detected | 6 detected | 4 detected, 2 merged silently |
| Lineage for split / merged statements | none | none | none |

Points behind the table:

- **Granularity trades review cost against merge safety.** The structured model splits one observation into 4.7 units on average. Two branches that edit different fields of the same behavior auto-merge; in CS-11 and CS-13 that produced a silent merge of incompatible edits. The prose models conflict at the unit, which is safe and coarse (the natural-language designer notes TMP-031 is one 651-character sentence holding about eight rules).
- **Duplicated facts drift.** In the natural-language model a number lives in the text, the title, the tags, the notes and the scenario; 41 of 59 modifications needed the notes rewritten by hand. In the hybrid model the observation record goes stale on every modification and still renders old evidence and conflict notes.
- **No candidate records lineage.** Splitting or merging statements is modelled as remove plus add. The neutral store shows what is needed: tombstones that name successors, and a `derived_from` link on each successor.
- **Identity under outsider encoding is fragile.** The hybrid encoder reports that whether a replaced sentence keeps its id is "a coin flip that changes merge behaviour"; the structured schema rejected the observation ids used for added statements and the encoder had to respell them.

## 4. Proposed versioning model for Atlas

Derived from the neutral prototype, which is the part of this research with the strongest evidence.

1. **Objects.** Statement version (content-addressed, functional content only); revision (parents, complete map identity → statement version including tombstones, change sets realised, metadata); change set (ordered add / modify / remove / supersede operations with rationale); attestation (statement versions of a revision verified pass/fail against a code commit by a named system); branch (the only mutable thing: a name pointing at a revision).
2. **Identity.** A name minted once and never reused, standing for the question the statement answers (subject, situation, observable). On doubt between modify and remove-plus-add, modify, and record the doubt.
3. **Evidence.** An immutable fact about one commit (SHA, path, lines, quote), stored beside the statement, never inside its hash. Moving to a new commit adds evidence records with the re-anchoring outcome; a statement with no surviving citation is "unevidenced at that commit", not changed.
4. **Functional `main`.** A linear chain of verified merges. Each merge revision binds its change sets and the attestation that justified it. In the prototype a merge without passing verification is refused (the verification itself was simulated).
5. **Branches are not Git branches.** Change sets link to commits and pull requests many-to-many. A specification revision is observed at a commit, a change set is implemented by commits, a merge is verified against a commit.
6. **Reconcile by replaying change sets** onto a moved `main`, because approval attaches to a change set and must be invalidated per change set. A replayed change set keeps approval only if every operation applied against the version its author saw. Earlier verification never carries over.
7. **Bug fixes.** A fix that restores specified behavior produces attestations, not revisions. A "fix" to a statement without independent intent evidence is a functional change or a correction, and goes through a branch.
8. **Conflicts.** Structural conflicts (same identity, modify-versus-remove, add-add, split-versus-split, removed dependency) block the merge. Everything else needs content the layer can evaluate or a reviewer; see reports 04 and 06.

## 5. What remains unproven

- Real removals, real concurrent branches and real merge conflicts: none occurred in two single-commit changes.
- Whether identity survives independent re-extraction by a second extractor (expected to be the weak number).
- Cost and completeness of declared dependency links: the versioning researcher declared 1.6 links per statement and could not show the set was complete; in the discovery observations only 5 of 153 claims name another observation.
- Scale: full-manifest revisions were tested at 16 to 864 units, not at 10^4–10^5 statements.
- Who mints identities on parallel branches so that the same behavior added twice does not become two statements.
