# Alignment of team A and team C: the 10 most instructive disagreements

Sample: 80 observations (20 per repository), 420 statements from A and 402 from C.
Verdicts per observation are in `alignment_verdicts.jsonl`, counts in `alignment_summary.json`.

## Headline numbers

| | A | C |
|---|---|---|
| statements | 420 | 402 |
| equivalent 1:1 | 343 (81.7%) | 343 (85.3%) |
| in a different-split group | 33 | 23 |
| same rule, different meaning | 9 | 9 |
| same rule, different status or modality | 23 | 23 |
| unmatched | 12 | 4 |

- Same number of statements in 53 of 80 observations.
- No difference of any kind in 40 of 80 observations; 49 of 80 if a different cut with the same content is not counted.
- 31 distinct disagreements: modality 9, status 8, negation placement 5, scope 3, other 3, exception 2, actor 1.
- Judged against the observation text: A matches in 6, C matches in 4, both readings defensible in 21, neither in 0.

## Caveats on these numbers

- One judge, one pass. There is no second rater and so no reliability estimate for the verdicts themselves.
- 158 of the 343 equivalent pairs have the same text apart from quote style and letter case, and many assumption and ambiguity notes are near-identical.
  The shared rules, their worked examples and the "keep the observation's wording" principle explain much of this.
  The outputs alone do not show how independent the teams were, so the agreement level may overstate what unrelated writers would reach.
- Not counted as differences: the choice of leading clause for the same condition (WHEN, IF, WHILE or none), subject choice ("the System" or passive), EACH versus ALL inside a sum, relations, and the content of the assumptions and ambiguities lists.
  A stricter judge who counted pattern differences would report lower agreement.
- Five pairs are logically equal but differ in the modality keyword because the negation sits in a different place.
  They are classed as "different status", type `negation`, because a machine comparison of the `modality` field would see them as different.
- "Which matches the source" was judged against the claim, uncertainty and conflicts text only. Repository evidence was not opened.

## The 10 disagreements

### 1. PB-033: a flat negative claim that rests on "I found no ..."

Source: "Refreshing does not revoke the previous auth token: I found no token store, blacklist or logout endpoint in the API" (observation status unknown/unclear).

- A.n1: `Refreshing IS OBSERVED NOT TO revoke the previous auth token.`
- C.n1: `IN the API, it is NOT GUARANTEED THAT refreshing revokes the previous auth token.`

Why the rules allowed both: section 3 says "keep the polarity of the source", and "does not revoke" is a flat fact, which gives `IS OBSERVED NOT TO`.
The same section says a negative finding ("found none") gives `NOT GUARANTEED`, and the only support for the claim is such a finding.
The rules do not say which wins when a factual sentence is justified by a search result.
A asserts an absence of behavior; C asserts only that nothing ensures it. These are different requirements for a test writer.
The same split appears in PB-006.n12 ("no validator prevents that combination": A `OBSERVED NOT`, C `NOT GUARANTEED`).

### 2. TMP-037: source word "may"

Source: "Reapplied Updates all become in-flight and may exceed history.maxInFlightUpdates."

- A.n6: `Reapplied Updates CAN exceed history.maxInFlightUpdates.`
- C.n6: `The number of reapplied Updates MAY exceed history.maxInFlightUpdates.`

Why the rules allowed both: the modal table lists "may" under `MAY` ("source says may / optional / is allowed") and "may happen" under `CAN`.
The word "may" alone does not select a row. Each team flagged the other reading as a MODALITY ambiguity and then picked a different default.
`MAY` says the limit is deliberately not enforced here; `CAN` says only that the overshoot is reachable.

### 3. IMM-001: "X is a soft delete" as obligation or as definition, and "sees" inside a permission

Source: "DELETE /assets with a list of asset ids and force absent or false is a soft delete: ... the owner can still fetch the asset and sees isTrashed: true."

- A.n1: `WHEN DELETE /assets is called with a list of asset ids and force absent or false, the System MUST perform a soft delete.`
- C.n1: `soft delete MEANS a DELETE /assets call with a list of asset ids and force absent or false.`
- A.n5 + A.n6: `the owner MAY still fetch the asset.` and `the owner MUST see isTrashed: true on fetching the asset.`
- C.n5: `the owner MAY still fetch the asset and see isTrashed: true.`

Why the rules allowed both: "X is a Y" is neither listed as a definition trigger nor excluded from one, so a copula sentence can become `MUST` or `MEANS`.
For the second pair, the "one main clause, one modal keyword" principle does not say what to do when one source clause mixes a permission ("can fetch") with an outcome ("sees").
C kept one clause and one keyword, which makes the `isTrashed: true` content optional. A split it, which makes it required.
A is closer to the source here: "sees" is stated as a fact of the response, not as something the owner is allowed to do.

### 4. Negation placement changes the modality field (TMP-017, IMM-003, IMM-010, TMP-031, ACT-033)

- TMP-017 A.n5: `the UpdateWorkflowExecution caller MUST NOT receive an error describing the failure.`
- TMP-017 C.n5: `the UpdateWorkflowExecution caller MUST receive no error describing the failure.`
- IMM-003 A.n3: `the System MUST trash nothing.`
- IMM-003 C.n3: `the System MUST NOT trash anything.`
- IMM-010 A.n2: `the System IS OBSERVED TO perform no access check.`
- IMM-010 C.n2: `the System IS OBSERVED NOT TO perform any access check.`

Why the rules allowed both: modality is "a function of the text" and is computed from the keyword.
Nothing tells the writer to move a negation from the object ("no error", "nothing") into the keyword.
The two forms are logically the same but give `MUST` versus `MUST NOT` in the `modality` field.
Neither team is consistent: A uses the keyword form in TMP-017 and the object form in IMM-003, and C does the reverse.
Any downstream count of prohibitions will differ between the teams for this reason alone.

### 5. Status taken from the uncertainty text (PB-005, PB-010, ACT-033, ACT-024)

Source PB-005: observation status inferred/observed; uncertainty says "The sentTo behavior for sent/intercepted mail is tested."

- A.n4: explicit/observed, `The System IS OBSERVED TO fill the OTP's sentTo field with the recipient address ONLY AFTER a successful send AND ONLY IF sentTo is still empty.`
- C.n4: inferred/observed, same text, with the note "status was NOT raised".

Source PB-010: uncertainty says the MFA-401 path "is asserted by the test's event counts" and the AuthRule-403 path "is inferred from statement order ... no test covers it".

- A.n3 explicit/intended and A.n4 `The System MUST delete the OTP record ..., EVEN IF the collection AuthRule subsequently rejects the login with 403.` (inferred/intended)
- C.n3 inferred/intended and C.n4 `The System IS OBSERVED TO delete the OTP record ..., EVEN IF the collection AuthRule subsequently rejects the login with 403.` (inferred/observed)

Why the rules allowed both: status is inherited from the observation, but the uncertainty text often gives a finer status for one clause.
The teams agree that a per-clause status is allowed. They disagree on how strong the wording must be before it is applied, and in which direction.
In PB-010 A raises one clause and keeps `MUST` on the untested one; C raises nothing and lowers the untested one to `IS OBSERVED TO`.
The result is a `MUST` versus `IS OBSERVED TO` disagreement on the same sentence.
This is the largest single source of disagreement in the sample (8 status entries plus the PB-010 modality entry).

### 6. PB-036: how far an exemption sentence reaches

Source: "... the three credential endpoints ... additionally share the generic action tag 'auth' ...; request-otp uses only 'requestOTP' ... Rate limits are skipped entirely when disabled, for superuser-authenticated requests, and for client IPs in the excluded list."

- A.n2: `WHILE rate limits are enabled in settings, the three credential endpoints (password, OAuth2, OTP) MUST additionally share the generic action tag "auth" ("<collection>:auth", "*:auth"), UNLESS the request is superuser-authenticated OR the client IP is in the excluded list.`
- C.n2: the same sentence without the `UNLESS` clause.
- A.n6 (no C counterpart): `WHILE rate limits are disabled in settings, the System MUST skip rate limits entirely.`

Why the rules allowed both: an exception is written as `UNLESS` on "the rule" it limits, but here the exemption is a separate sentence about rate limiting as a whole.
A copied it to all five statements. C attached it to the matching rule and the 429 rule only.
A also wrote the disabled case as its own statement, while C left it implicit in `WHILE ... enabled`.
The rules do not say whether the complement of a `WHILE` condition needs its own statement.

### 7. ACT-026: an overlap in the source written as an exception or flagged

Source: "Cell inputs that are not numbers are read as 0, and numeric strings are parsed."

- A.n6: `Cell inputs that are not numbers ARE OBSERVED TO be read as 0, UNLESS the cell input is a numeric string.`
- C.n5: `Cell inputs that are not numbers ARE OBSERVED TO be read as 0.` with the ambiguity "do 'cell inputs that are not numbers' include numeric strings?"

Why the rules allowed both: principle 6 says "do not pick a reading" when a phrase is ambiguous.
The exception rule says a general statement with a known exception carries `UNLESS`.
A treated the second half of the sentence as a known exception and recorded an IMPLIED assumption. C treated the overlap as an ambiguity.
Read alone, C.n5 and C.n6 contradict each other for the input "12"; A.n6 does not, but it adds a clause the source did not write.

### 8. ACT-030 and TMP-014: resolve a missing trigger from context, or leave it open

Source ACT-030: "Transferring between an income and an expense category is rejected with '...' and nothing is deleted." The sentence stands between two sentences about deleting a category.

- A.n3: `WHEN a transfer between an income category and an expense category is requested, the System MUST reject the transfer with "Cannot transfer between income and expense categories.".`
- C.n3: `WHEN a category is deleted, IF the transfer is between an income and an expense category, the System MUST reject the transfer with "Cannot transfer between income and expense categories.".`

Source TMP-014: "The same failure is returned on later repeated requests."

- A.n5: `WHEN a request for an Update already accepted is REPEATED later, the System MUST return the same failure.`
- C.n5: `WHEN a request is REPEATED later, the System MUST return [[the same failure]].`

Why the rules allowed both: "a statement must be meaningful alone" pushes the writer to import context; "do not pick a reading" pushes the other way.
The teams are not consistent about which principle wins. In ACT-030 C imports the trigger and A keeps the sentence general with a SCOPE flag.
In TMP-014 A narrows the rule and C keeps the ambiguous segment.
In both cases the two statements have different scope, so a test derived from one would not cover the other.

### 9. PB-025: who is the subject of a quoted code comment, and premise versus conclusion

Source (uncertainty): "The helper comment says errors default to 'MFA wanted', but the caller turns any rule error into a 400, so the 'safer default' is effectively 'deny'".

- A.n7: `IF evaluating the MFA rule errors, the System MUST default to "MFA wanted".`
- C.n6: `IF evaluating the MFA rule errors, the helper MUST default to 'MFA wanted'.`
- A.n8 (only A): `The caller IS OBSERVED TO turn ANY rule error into a 400.`
- C.n7 (only C): `IF evaluating the MFA rule errors, the 'safer default' IS OBSERVED TO be effectively 'deny'.`

Why the rules allowed both: the default subject is "the System" when no actor is named, but the source names "the helper" only as the owner of the comment.
With "the System" as subject, A.n7 contradicts A.n5 (fail with 400) at the same level, and A records the conflict as a relation.
With "the helper" as subject, C.n6 is a component rule and no contradiction arises. C matches the source better.
For the last sentence the rules do not say whether to write the premise, the researcher's conclusion, or both. Each team wrote a different one, so the two statements cannot be paired.

### 10. ACT-021: a split that repairs a contradiction which the unsplit form carries

Source: "Covering an over-budgeted month (negative To Budget) from a category ... No-op if To Budget is not negative (and no amount given) or the category balance is <= 0."

- A.n5: `WHEN a month is covered from a category, IF To Budget is not negative AND no amount is given, the System MUST do nothing.`
- A.n6: `WHEN a month is covered from a category, IF the category balance is <= 0, the System MUST do nothing.`
- C.n5: `WHEN an over-budgeted month (negative To Budget) is covered from a category, IF To Budget is not negative (and no amount given) OR the category balance is <= 0, the System MUST do nothing.`

Why the rules allowed both: the atomicity rules allow an `OR` of conditions with one outcome to stay in one statement or to be split.
"Meaningful alone" led C to repeat the trigger of the first sentence, which gives a trigger (negative To Budget) that excludes its own condition (To Budget is not negative).
A generalized the trigger. That fixes the contradiction but is an edit the source does not literally support.
A also turned the parenthesis into an `AND` conjunct and flagged the scope of the parenthesis; C kept the parenthesis verbatim.
The pair was classed as a different split, with a scope difference recorded separately. A matches the source.

## Patterns across the sample

- Splitting differences (18 groups) are almost all "relative clause or participle kept" versus "separate statement": ACT-022, ACT-024, ACT-026, PB-023, PB-025, PB-026, PB-029, IMM-010, IMM-031, IMM-038. They do not change content.
  Three groups are table versus separate statements (TMP-016, TMP-028, TMP-030).
- A writes more statements from the uncertainty and conflicts text. 9 of A's 12 unmatched statements are evidence premises or negative findings that C dropped or moved into an ambiguity note: ACT-013.n4, ACT-033.n5, n6 and n8, PB-010.n7, PB-015.n3, PB-025.n8, IMM-038.n9 and n10.
  The other three are a restated exception (ACT-028.n2), the disabled case (PB-036.n6) and a closing restatement (IMM-003.n5).
- C promotes parenthetical setting scope ("per-namespace") to its own `MUST` statement (TMP-024.n3, TMP-025.n2), and "(not awaited by the response)" to a `MUST NOT` (PB-003.n4). A keeps these inline.
- Open questions taken from the uncertainty text of an intended observation get intent=unclear from A and intent=intended from C (TMP-005, TMP-025). The rules do not give the intent of an `UNKNOWN:` statement.
- No disagreement on a number, unit or comparison operator was found in the sample. Quantities and literals were copied identically by both teams.
