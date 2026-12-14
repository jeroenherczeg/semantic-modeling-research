# Phase 1 — preliminary taxonomy of behavioral structures (NOT a schema)

Source: 153 observations from four independently chosen areas (Actual: envelope-budget arithmetic; PocketBase:
record authentication; Temporal: Workflow Update lifecycle; Immich: trash/delete/restore lifecycle).
Written by the research lead from reading all 153 claims and the four reports. Counts are the lead's
hand classification of claims (one observation can sit in several rows) and are indicative only.

## Measured facts about the raw data
- 153 observations, 582 evidence entries, 582/582 quotes found verbatim in the cited line range (citation check only; support check is separate).
- Epistemic: explicit 108, inferred 34, unknown 11. Intent: intended 98, observed-only 31, unclear 24.
- Free-form `detail`: 33 / 87 / 83 / 27 distinct top-level keys per repo; almost every key is used once or twice.
  Four researchers given freedom did **not** converge on a shared structure, even inside one repository.
- 144/153 observations carry a non-empty "hard to model" note; 35/153 record a conflict between sources.

## Recurring structures (seen in >= 3 of 4 projects)
| Structure | Examples | Note |
|---|---|---|
| Trigger -> guarded outcome (request/action, conditions, result or error) | PB-001, IMM-001, TMP-007, ACT-009 | The classic actor-action-outcome shape. Roughly a third of the claims fit it cleanly. |
| Decision table / matrix (outcome depends on 2+ dimensions) | TMP-013..018 (abort reason x state), PB-024, IMM-006, ACT-020 | Flattening into sentences multiplies statements and hides gaps in the table. |
| State machine / lifecycle | TMP-008..010, IMM-007, PB-022..027 (MFA session) | Includes provisional states and *absent* transitions (IMM-037: irreversibility is evidenced only by a missing transition). |
| Quantitative limit / threshold / window | PB-004, PB-009, TMP-023..026, ACT-016, IMM-015 | Exact numbers, comparison operator (>= vs >) and unit matter. Many values are configuration defaults. |
| Time: expiry, retention, timeout, schedule, "eventually" | PB-008, IMM-015..018, TMP-011, ACT-016/017 | Often an interval bounded by other settings rather than a number (IMM-017). |
| Configuration-dependent behavior | IMM-016/020, TMP-011/023, PB-006/036, ACT-029 | The rule is a function of settings; sometimes the *client* reads the setting, not the server (IMM-020). |
| Authorization / who may | PB-018..021/034, IMM-003..006, ACT-013 | Composition of gates and bypasses, not a single role table. |
| Negative requirement / non-guarantee | TMP-001/003/004/019, PB-002/031, IMM-011/014 | "Must not", "is not durable", "is not deduplicated", "does not reveal". |
| Invariant / conservation | ACT-003/026/030, TMP-036, PB-026 | Global property over many operations; ACT-003 is stated nowhere and emerges from two formulas. |
| Side effect / cascade across features | PB-013, IMM-025/026, ACT-030/035, TMP-015 | Emergent from several rules; frequently only a test asserts the combination. |
| Idempotency / dedup / exactly-once scope | TMP-004..006/020, PB-010, IMM-021/031, ACT-010 | Always scoped (per run, per record+IP, in-memory only). |
| Async: response before effect, partial/best-effort | IMM-002/013/023, PB-005, TMP-029 | Success response does not imply the effect happened. |
| Conflict between sources / open question | TMP-015/016, ACT-011/015, IMM-034, PB-019, all 11 unknowns | The specification itself is disputed; must be first-class, not a comment. |

## Structures seen in only 1-2 projects (so far)
- Derived-value formulas and recurrences with a base case (Actual; ACT-001..005, 032).
- Indistinguishability over pairs of executions: same response / same timing for different causes (PocketBase; PB-002/007/015).
- Obligations on *other* actors: client retry protocol, locking discipline (Temporal; TMP-012/036).
- Rule by omission: behavior is the absence of a guard (Actual, Immich; ACT-005/019/033, IMM-031).
- Overloaded term: one word/field with several meanings (Actual `carryover`; Immich "trashed" = three predicates, IMM-008).
- Entry-point divergence: same feature behaves differently via UI vs API (Actual; ACT-009/013/014, IMM-020).

## Answers to the Phase 1 questions
- **Common to every project:** conditions on outcomes, exact numbers, exceptions to a general rule, disagreement between sources, and behavior that only exists as the interaction of several rules.
- **Requires state:** all four areas; explicit state machines in Temporal, Immich, PocketBase MFA/OTP; implicit month-to-month state in Actual.
- **Requires time:** all four (expiry, retention, timeouts, month horizon).
- **Requires quantities:** all four; Actual additionally needs arithmetic, not just thresholds.
- **Complex conditional logic:** all four; matrices in Temporal, PocketBase, Immich.
- **Actors and permissions:** PocketBase and Immich heavily; Temporal as client/worker/server roles; Actual barely (UI vs API only).
- **Not reducible to actor-action-outcome:** invariants, conservation, formulas, non-guarantees, indistinguishability, rules by omission, obligations on other actors, overloaded terms, open questions. By the lead's count this is more than half of the observations.
- **Explicit vs inferred:** 71% explicit, 22% inferred, 7% unknown; Immich was 42% inferred, Temporal 5% — driven by whether an architecture doc exists.

## Hypotheses to test (not conclusions)
- H1: no single record shape fits all structures; a fixed actor/action/outcome form will be lossy for the "not reducible" group.
- H2: provenance, epistemic status and source conflict are universal and cheap to make structural; behavior content is not.
- H3: relations between statements (exception-of, depends-on-config, same-term-different-meaning, jointly-imply) carry the information that single statements lose.
