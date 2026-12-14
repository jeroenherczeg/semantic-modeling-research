# 02 — Behavioral primitives: what recurs, and what does not

Status: **analysis by the research lead** of 383 observations from ten repositories, checked against three measured facts:
how free-form researchers structured the data, what three independent model designers needed, and what outside encoders
could not express on held-out repositories. Category counts in this report are the lead's hand classification and are
indicative, not measured; measured numbers are marked as such.

## 1. The headline: content does not converge, the envelope does

**Measured.** The four discovery researchers were free to structure each observation's `detail` however it wanted.
They used 33, 87, 83 and 27 distinct top-level keys per repository; almost every key appears once or twice.
Independent researchers did not converge on a shape for behavior, even inside one repository.

**Measured.** The structured model's designer derived six unit kinds and still needed free text for 40.1% of all stored
characters; 300 of its 426 symbols were undeclared and 170 occurred in a single unit. On held-out repositories two outside
encoders invented about 680 identifiers, of which 4 already existed in the designer's vocabulary, and free text rose to 41–44%.

**Measured.** Every observation in all ten repositories could be held by all three candidates (90/90 held-out observations each),
and what the candidates had in common is small: a prose statement, an identity, evidence, an epistemic status, and relations to other statements.

So the evidence supports a split:

- **Universal and cheap to make structural:** identity, provenance, epistemic status, intent status, recorded disagreement, relations between statements, scope.
- **Recurring but not universal:** a dozen content shapes (below). Each is real, none covers more than a minority, and they compose inside single observations.
- **Not reducible to a fixed record:** the remainder, which is where each new repository added something the previous nine had not shown.

## 2. Universal concepts (present in all ten repositories)

| Concept | Evidence it is universal | Evidence it must be structural rather than prose |
|---|---|---|
| **Statement**: one addressable behavioral claim | all 383 | versioning needs a unit of identity (report 05) |
| **Evidence link** to source at a commit | 1,498 entries; every non-unknown observation | citation drift: after one upstream commit only 27–43% of citations were still on the cited line; citations inside the statement changed the hash of every statement |
| **Epistemic status**: explicit / inferred / unknown | 289 / 70 / 24 | questions about recorded unknowns were answered correctly (8/8 discovery, 2/2 held-out for the prose models) only because the "open question" marker travelled with the retrieved text; no search score separated answerable from unanswerable questions |
| **Intent status**: intended / observed only / unclear | 268 / 69 / 46 | decides whether a later bug fix changes the specification; 115 of 383 could not be classified as "restores specified behavior" without a human |
| **Recorded disagreement** between sources | 78 observations | must survive every projection; the natural-language model's hand-written scenarios dropped it in 6 of 12 cases |
| **Relation between statements** | every designer added them; 451, 169 and typed relations in the three models | the only mechanism that detected cross-statement merge conflicts in the prose models (report 04) |
| **Scope**: which product, which entry point, which mode | all ten | retrieval returned other products' items for some questions; UI and API differ for the same feature (Actual, Immich) |

Two refinements the held-out encoders forced:

- **Status is per clause, not per statement.** One claim often has a tested core and a code-only clause. A single label was wrong on 5/48 discovery observations, and was the largest failure group for the natural-language model on Redis, FastAPI and Sentry (15 entries).
- **"Unknown" is at least three things.** Behavior not established; behavior established but intent unknown (OUT-036); a question nobody could answer from the sources (RED-022). The prose model had one slot and rendered the second kind as "behavior not established".

## 3. Recurring content shapes

Seen in at least 8 of 10 repositories unless noted. One observation usually combines several.

| Shape | Examples | What a faithful representation has to keep |
|---|---|---|
| Trigger, guard, outcome or error | PB-001, IMM-001, OUT-015, MED-007 | the exact error, and whether the guard is enforced or merely describes a case |
| Decision table over 2+ dimensions | TMP-013..018, OUT-013, RED-006, FA-032, SEN-027 | every cell, including the empty ones; flattening hides gaps |
| Lifecycle / state machine | TMP-008..010, IMM-007, OUT lifecycle, SEN status and substatus | provisional states, absent transitions, derived state that is not stored (Outline has three timestamps and no status field) |
| Quantity with operator and unit | PB-004 (`> 9`), TMP-023..026, CAL-018, RED-002 | the operator; three "already past" comparisons in Redis differ only in `>` versus `>=` |
| Time: expiry, retention, timeout, schedule | IMM-015..018, OUT-031, RED-020, SEN-030 | that it is often an interval bounded by other settings, with a lower bound and only a best-effort upper bound |
| Configuration-dependent rule | IMM-016/020, TMP-011, CAL-040, RED-028, MED-006 | who reads the setting (in Immich the client does), and the default |
| Authorization by composition | PB-018..021, OUT-021, IMM-003..006 | bypasses and vetoes; the rule is rarely one table |
| Negative requirement / non-guarantee | TMP-001/003, PB-002, MED-011, FA-041, RED-022 | that it is deliberate; a documented non-invariant is information |
| Invariant / conservation | ACT-003/026, TMP-036, MED totals | that it holds across many operations and is often stated nowhere |
| Side-effect cascade across features | PB-013, OUT-025, MED-031..033, SEN-017 | order, and what happens to the cascade on failure |
| Idempotency / dedup with a scope | TMP-004..006, MED-001/002, SEN-026 | the scope (per run, per cart link, first writer only) |
| Response before effect; best-effort | IMM-002, OUT-032, MED-031, RED-020 | that success does not imply the effect |
| Derived-value formula, recurrence (5 of 10) | ACT-001..005, CAL slot arithmetic, TMP-026 | base case and sign conventions |

The classic actor-action-outcome sentence fits roughly a third of observations cleanly, by the lead's count on the discovery set. The other shapes above cover most of the rest.

## 4. Exceptional cases: what each held-out repository added

These did not appear, or appeared once, in the four discovery repositories. They are the best evidence against freezing a content schema.

| Case | Where | Why a fixed record struggles |
|---|---|---|
| Truth indexed by version interval | FA-029 | the same statement is true, false, then optional across three releases |
| Result depends on the viewer | CAL-004/016/029 | "the slots" is not one set; it depends on the booker's time zone and cookie |
| Two notions of existence | RED-001/015/033 | a key is absent for one command and counted by another |
| Outcome depends on the observer | FA-026/027 | client sees 200 while the server records an error |
| Outcome is non-termination | FA-041 | no effect or response to record |
| Rule enforced by create-then-undo | MED-020/024 | the requirement is absence of residue after failure |
| One rule, several realizations that disagree | SEN-018/019/035 | a single statement hides the divergence |
| Inverses that are not inverses | OUT-025 | needs provenance of a cascade that the system does not store |
| Self-referential rule | CAL-030 | a limit defined over the availability it filters |
| Vacuous condition | OUT-037 | appears in ten rules, always true |
| Preserved defect pinned by a test | CAL-008/031/033 | "intended" and "correct" come apart |
| Indistinguishability over pairs of runs (discovery) | PB-002/007/015 | a property of two executions, not one |
| Rule by omission (discovery) | ACT-005/019, IMM-031 | the behavior is a missing guard |
| Overloaded term (discovery and held-out) | IMM-008 "trashed", ACT-007 `carryover`, RED "expired" | one word, several predicates |
| Obligation on another actor (discovery) | TMP-012, MED-028 | the subject is the client, not the system |

The structured model handled several of these only nominally. It typed non-guarantees and idempotency, but 2 of 39 invariants and 0 of 13 idempotency units were evaluable; on held-out data it wrote placeholder effects such as `do nothing` or `respond unspecified` and put the meaning in a note.

## 5. Is a Capability → Behavior → Requirement hierarchy necessary?

Not as the canonical structure. The evidence:

- No researcher and no model designer produced a three-level hierarchy when not asked to.
- The same behavior was cut differently by different extractors: discovery ACT-012 corresponds to four statements in the versioning researcher's extraction (ACT-E05, E06, E16, E17); PB-002 to two; PB-005 to two.
  Boundaries are an authoring decision, so a hierarchy built on them is not stable.
- The information that mattered for conflict detection ran *across* any hierarchy: a setting read by statements in different features, a term used with two meanings, an API field that no longer adds up after a UI change (ACT-E10).

A grouping such as area, feature or capability is useful as an **optional organizing view** (a label or a relation), and nothing measured here argues against that. Making it the storage structure would force early decisions about boundaries that the data shows are not stable.

## 6. Minimal set the evidence supports

Required for every statement: identity, prose content, scope, per-clause epistemic and intent status, evidence kept outside the content hash, relations to other statements, recorded disagreement.

Optional, attached where the content has that shape and someone will use it: a table, a state machine, a quantity with operator and unit, a formula, an example with concrete values.
The measured case for the optional layer is narrow but real: it gave the only scenario generation worth the name (16/16 observations with real scenarios, against 8/16 and 14/16), the only evaluated contradiction detection, and exact items the prose models lost ("non-admin gets 403").
The measured case against making it mandatory is in report 03.
