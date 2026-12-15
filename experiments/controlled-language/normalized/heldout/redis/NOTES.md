# Heldout normalization: redis (no-glossary variant, frozen rules)

Input: the 15 `redis` observations of `observations/_heldout/sample.jsonl`.
Output: 91 statements, 15 records, 113 local concepts, 13 failure records.
Linter: 0 errors, 1 warning (RED-015.n1 pronoun in the idiom "on its own", accepted and recorded as a failure).
Normalizable: full 15, partial 0, none 0.

## How the files were produced

Same procedure as for medusa: all texts, spans, flags, statuses and vocabulary lines hand-written from the
observation; a scratch script did sid numbering, computed `pattern` / `modality` with the linter's functions,
verified spans and tagged `terms` from the hand-written surfaces. Tags of short surfaces were reviewed by hand;
command names used as literals or verbs ("read", "expire", "CLIENT PAUSE") were untagged.

## Judgment calls that another normalizer could make differently

- **Node role as scope.** "On a master" / "on the replica" / "On replicas" are written `IN a master,` /
  `IN a replica,` / `IN replicas,` (RED-009, RED-015, RED-035). `WHILE the server is a master` is equally defensible
  and would change the computed pattern (event -> state).
- **RED-001**: the two test scenarios are statements with their fixture values (three keys, 500 ms, one second
  later), not `examples`, because the "stay counted in DBSIZE until a read" behavior appears nowhere else.
- **RED-002**: three statements, one per code path, not a table; `conflicts` kept in `source_conflict`, no
  `conflicts-with` relation (all three rules hold at once).
- **RED-009**: one trigger, six effects, 30-word shared prefix; "This also applies to a key that had no TTL" is a
  separate `EVEN IF` statement about the deletion only, with a REFERENT ambiguity.
- **RED-012 / RED-031 / RED-029**: three OR-joined rejection conditions are one statement; cases (a)-(d) of RED-031
  are separate rules; the four propagated forms of GETEX are one table with verbatim cells.
- **RED-014**: the rewriting relation is one table; a client-supplied PXAT/PEXPIREAT pass-through is
  `explicit` / `unclear` ("the test stream shows" a behavior, not a requirement).
- **RED-017**: "never considered expired" under a condition is `MUST NOT`, not the `invariant` pattern.
- **RED-021**: `unless` kept as `UNLESS` with two OR-joined conditions; the recurrence stays verbatim in backticks;
  each header-comment sentence in `conflicts` is a voice statement with MUST / MUST NOT.
- **RED-034**: "by default" kept as `BY DEFAULT`, not rewritten to `WHILE lazyfree-lazy-expire is no`.
- **RED-035**: the doc sentence is a voice statement with `[[every time a key expires]]`; its `conflicts-with`
  relations hold only under one reading of "expires".
- **Negative findings**: "does not itself increment ... as far as I can see" (RED-009) is `IS OBSERVED NOT TO`
  scoped `IN expireGenericCommand` with a STATUS ambiguity; "I found no stated rule" (RED-015) and "is not bounded
  in the code I read" (RED-021) are non-guarantees; "did not establish / did not verify whether" are `UNKNOWN:`.
- **Confidence** and **decisions**: as for medusa. Total 134 decisions, mean 8.9 per observation.

## Vocabulary

Not merged, "possibly the same": `master` / `primary`; `active-expire-scan` / `active-expiry` / `active-cycle`;
`per-command-time-snapshot` / `command-time-snapshot`; `expired-keys-statistic` / `expired_keys`;
`expired-key` / `logically-expired-key`; `fast-cycle-duration` / `nominal-duration`.
Merged with a recorded assumption: `EXPIRE-family command` (RED-009) and `the EXPIRE family` (RED-012, which cites
RED-009); `stale-key estimate` and `running estimate of the stale-key fraction` (same observation);
`fast expire cycle` / `fast cycle` (same observation).
Command names inside table cells and command-form lists are literals and are not tagged.

## Where the rules were unclear or did not fit (details in failures.jsonl)

1. A behavior stated only through a test scenario with fixture values (RED-001).
2. Rules that differ per code path and clock, and an inconsistency that is not a source conflict (RED-002): no
   relation type for "inconsistent although all true".
3. Node role as scope: IN or WHILE (RED-009, RED-015, RED-035).
4. Comparison between two rules as the framing of an observation (RED-012): heading dropped.
5. "I found no stated rule" gives a non-guarantee about the sources, not about behavior (RED-015).
6. Stateful rules that refer to remembered history, and a recurrence formula (RED-021).
7. A config x nesting x flag matrix does not fit the one-dimensional `BY CASE` (RED-024).
8. A necessary condition ("only if") inside a table case (RED-029).
9. Passage of time as a modification relative to a remembered state (RED-031): no trigger for WHEN.
10. A trigger after the end of a state needs AFTER, which makes the statement `ordering` (RED-025).
11. Timing tied to an internal unbounded moment (RED-035).

`detail` was not normalized; what was left there is listed per record in `detail_left`.
No residual text. Two headings were dropped (RED-012, RED-031).
