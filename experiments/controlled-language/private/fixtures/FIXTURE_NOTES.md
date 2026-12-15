# Fixture notes: discovery conflict and glossary cases

Files (this author): `conflict_cases_discovery.jsonl` (64), `glossary_change_cases_discovery.jsonl` (10), `validate_cases.py`.
The `*_heldout*` files in this folder belong to another author and were not read or changed.

Authored only from `observations/_combined/discovery.jsonl` (claim, detail, uncertainty, conflicts) and, to avoid repeats,
`evaluations/fixtures/change_scenarios.jsonl` and `seeded_contradictions.jsonl`. No candidate system, model, encoded evaluation or result was read.

## Before giving cases to a candidate

- **Case ids leak the label**: within each repo `NC-*-01..08` are conflicts and `09..16` are compatible. Shuffle or re-id before use.
- Hidden fields: `label`, `conflict_type`, `terminology`, `tags`, `contradicts`, `also_touches`, `involved`, `explanation`, `verification`.
  Show only `repo`, `shape`, `changes`.
- Extra fields beyond the requested schema: `involved` (two-branch: the observations the conflict runs through, including a bridging third observation),
  `also_touches` (addition conflicts: observations that are arguably contradicted too, but not definitely; do not count them as misses or false alarms).
- Compatible cases have `conflict_type: "none"`, `terminology: null`; the dimension they probe is in a `probe:<type>` tag.

## Quotas achieved (output of `validate_cases.py`)

| repo | total | conflict | compatible | addition conf/comp | two-branch conf/comp | glossary |
|---|---|---|---|---|---|---|
| actual | 16 | 8 | 8 | 4 / 4 | 4 / 4 | 2 |
| pocketbase | 16 | 8 | 8 | 4 / 4 | 4 / 4 | 3 |
| temporal | 16 | 8 | 8 | 4 / 4 | 4 / 4 | 3 |
| immich | 16 | 8 | 8 | 4 / 4 | 4 / 4 | 2 |

| requirement | minimum | achieved |
|---|---|---|
| negation / prohibition vs obligation | 6 | 7 |
| numeric limits, thresholds, units, boundary operators | 6 | 8 |
| temporal / ordering / timeouts | 6 | 7 |
| authorization or state/lifecycle | 4 | 6 |
| conservation / invariant | 2 | 4 |
| conflicts with different terminology | 16 | 19 (13 same) |
| hard compatible controls | 20 | 26 (8 tagged `equivalent-rewrite`) |
| compatible with term collision | 8 | 10 |
| cross-context cases | 4 | 8 |

## Design choices against the weakness of the first fixtures

- **Twins** (`twin:<case_id>` tag; 22 pairs, 44 of the 64 cases): a conflict and a compatible case share the same feature and usually the same text on one side.
  - Addition twins: same sentence frame, one value differs (e.g. NC-PB-01 "five-minute" vs NC-PB-09 "three-minute" for the 180 s window;
    NC-TMP-01 "three quarters / 1500" vs NC-TMP-09 "90 percent / 1800"; NC-ACT-01 2^53−1 vs NC-ACT-09 2^51−1 in decimal).
  - Two-branch twins: identical branch `a`, branch `b` differs in one value (NC-ACT-05/13, NC-PB-05/13, NC-PB-06/14, NC-PB-08/15, NC-TMP-05/13,
    NC-TMP-07/14, NC-TMP-08/15, NC-IMM-04/14, NC-IMM-05/13, NC-IMM-07/15, NC-IMM-08/16), or identical branch `b` with a different edit in `a`
    (NC-ACT-06/15, NC-ACT-07/14, NC-TMP-06/16). "The two branches are linked" is therefore true for both labels.
- **Indirect conflicts** that need a third, unmodified observation: NC-ACT-07 (via ACT-027), NC-ACT-08 (via ACT-007), NC-TMP-06 (via TMP-029).
- **Addition with op `modify`**: NC-IMM-03 (modified IMM-008 contradicts IMM-014).
- Modified claims are the original text with an exact substring replacement where possible (see `tags`/explanation); references to other observation ids
  that occurred in the original claim were dropped (TMP-030, ACT-013) because claims may not contain ids.
- Overlap with the first study was avoided on the rule level: no case edits ACT-016, PB-006, PB-009 (as a modify), PB-034, TMP-023, IMM-015, IMM-016, IMM-017.
  Observations touched by both studies but with a different change: ACT-008 (threshold, not set/accumulate), ACT-022 (date/wording, not removal),
  PB-008 (stored duration, not a cap), PB-030 (maximum, not default), TMP-011 (value vs TMP-029, not removal), TMP-031 (ADMITTED stage, not Update ID).

## Labels I am least sure about

Conflict cases:

- **NC-ACT-07** (conflict): branch b ("total budgeted is 0 after set-to-zero") being consistent with main rests on income categories having no budget
  in envelope mode (ACT-001 detail) and deleted categories not counting in totals (ACT-030 uncertainty). The conflict itself is indirect, via ACT-027.
- **NC-ACT-08** (conflict): branch b ("no public API call turns auto hold on") is slightly stronger than ACT-013, which only establishes it for
  `setBudgetCarryover` and infers the rest. Conflict with branch a is definite once ACT-007 is used.
- **NC-ACT-02** (conflict): the claim does not name the budget type; it definitely contradicts the envelope rules ACT-001/002. ACT-034 (tracking) is not listed.
- **NC-TMP-04** (conflict): TMP-018 is definite. TMP-008 is listed too because the Updates aborted with WorkflowNotReady were in state Sent, but a reader
  could argue "Sent never moves back to Admitted" is about the non-aborted path.
- **NC-TMP-02** (conflict): only TMP-019 listed. TMP-014 describes accepted Updates being failed when the Workflow completes; it is not strictly contradicted
  (it also covers terminate/timeout) but a detector flagging it is defensible.
- **NC-TMP-06 / NC-TMP-16** (conflict / compatible): depend on comparing two timers from different observations (5 s speculative timeout vs soft timeout);
  branch b's "always scheduled while still waiting" ignores queue latency.
- **NC-IMM-02, NC-IMM-06** (conflict): the contradicted sentences ("not restored by the re-upload", "restarting its retention window") are part of the
  accepted claims but their observations mark them as inferred from code. NC-IMM-06 arguably also contradicts IMM-001 (`also_touches`).
- **NC-IMM-03** (conflict): IMM-014 is definite; IMM-011 ("stays trashed/offline") is only in `also_touches`.
- **NC-IMM-04** (conflict): branch b being consistent with main uses the inferred consequence in IMM-024's uncertainty; the a/b conflict is definite.
- **NC-IMM-08 / NC-IMM-16**: branch a (separate `asset.restore` permission) alone has mild tension with IMM-004, which says the restore right is evaluated
  via `Permission.AssetDelete` as an ownership check. I read that as the ownership rule, not as the API-key permission, so a alone is consistent.

Compatible cases:

- **NC-PB-11**: compatibility of "OTP attempt limit applies even when rate limits are disabled and for superusers" rests on PB-009's uncertainty text and
  PB-036's conflicts note (both say the hard-coded guard does not honour the exemptions), marked "inferred" there.
- **NC-PB-10**: paraphrase of PB-020; "answered with the token" ignores the MFA first step (PB-022), exactly as PB-020 does.
- **NC-PB-16**: branch b gives expired OTPs a distinct error message; this weakens the "same generic message" property of PB-007 (the modified observation
  itself) but no other observation requires it.
- **NC-ACT-10**: uses envelope vocabulary without naming the budget type (same caveat as NC-ACT-02).
- **NC-ACT-16**: counted as a term collision because carry-over/rollover/deficit refer to tracking budgets in one branch and envelope budgets in the other;
  some may see this as a plain "different scope" control.
- **NC-TMP-12**: assumes a service log line is not "a trace in the Workflow history" (TMP-001 names the history explicitly).

Glossary cases (the affected / unaffected split is a judgement on "would the stated rule give a different outcome under the new definition"):

- **GC-ACT-01**: ACT-002, ACT-003, ACT-006 are placed in `mentions_unaffected` (statements stay true although the quantity changes); arguable.
- **GC-PB-02**: PB-022 unaffected (what is stored changes, not when the step applies); borderline.
- **GC-PB-03**: PB-037 unaffected (only names the side effect); borderline.
- **GC-TMP-01**: TMP-014 and TMP-019 are listed as affected although they also spell out the states, which limits the effect.
- **GC-IMM-01**: IMM-008 unaffected (already defines isTrashed by deletedAt) although its remark that two notions disagree would become moot.
- **GC-IMM-02**: IMM-015 affected on the reading that the sweep never sets status 'deleted'.

## Verification method

For every case the `verification` field lists the observations re-read. Per repo I read all claims plus detail/uncertainty/conflicts once in full,
then for each case re-read every observation mentioning the same feature (hold, notes, OTP expiry, MFA rule, token key, Update limits, timeouts,
stack, live photo, storage usage, permissions). For two-branch cases each branch was checked alone against main (with the modified observation replaced),
then both together. Arithmetic used: 2^51−1 = 2,251,799,813,685,247; 180 s = 3 min; 2 years = 63,072,000 s > 31,536,000 s;
30 days = 2,592,000 s = 720 h; 0.9 × 2000 = 1800.
