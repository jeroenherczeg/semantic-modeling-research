# Typed assertions (variant D) – pocketbase

Outputs: `statements_D.jsonl` (specification, this directory), `../../changes/pocketbase/statements_D.jsonl` (changes), `typed_registry.json`.
Method: one rule table (statement text -> assertions) applied to both files, so a statement with the same wording always receives the same assertions regardless of the file or change it sits in. Only the wording `IS/ARE OBSERVED (NOT) TO` was normalised to `MUST (NOT)` for rule lookup; the epistemic status is carried separately. No change was compared with another change or with the specification.

## Counts

| | statements | with >= 1 assertion | assertions | quantity | postcondition | precondition | transition | assertions carrying `status` |
|---|---|---|---|---|---|---|---|---|
| specification | 230 | 132 | 166 | 91 | 63 | 4 | 8 | 54 |
| changes | 186 | 145 | 188 | 138 | 41 | 4 | 5 | 2 |

Registry: 158 (subject, attr, unit) entries (148 first used in the specification, 10 added by changes), 5 (entity, event) entries, 10 action spellings. All subjects, entities and actions are glossary concept ids; the 5 transition events and all state names are own spellings (no glossary id exists).
`status` (`<epistemic>/<intent>`) was added to every assertion of a statement that is not `explicit/intended`.

## Deliberately untyped

| category | spec | changes | why |
|---|---|---|---|
| procedure or formula (lookup order, dummy hash comparison, signing-key formula, rule-label matching, counter storage, "drop the oldest", "start again") | 27 | 11 | an algorithm, not a fixed value |
| doubtful or no fixed value (covered by a sibling statement, vague wording such as `[[care]]`, "process normally", response-body shape) | 17 | 12 | prefer no assertion over a doubtful one |
| ordering (BEFORE / AFTER / EVENTUALLY, response timing) | 12 | 0 | no temporal logic in the schema |
| qualitative disclosure / NOT GUARANTEED / "can never be submitted" | 11 | 2 | not a checkable fixed value |
| logging, hook invocation, internal error values | 11 | 2 | internal side effects, left out uniformly |
| definition or scoping statement (MEANS, PER collection and PER token type, "outcomes MUST differ") | 11 | 9 | meta-level |
| UNKNOWN questions and SOURCE NOTES | 9 | 0 | no claim |
| no glossary subject (command-line client, dashboard, emails in general, client-side obligations) | 0 | 5 | no concept id and nothing it could be compared with |
| total | 98 | 41 | |

## Where the schema could not express a checkable property

- Ordering: PB-001.n3, PB-010.n2, PB-010.n7, PB-013.n6, PB-015.n2, PB-021.n2, PB-028.n9, K044.b.PB-003.n5 (only the "waits for acceptance" part is typed).
- Equal-latency / non-disclosure: PB-002.n1, PB-002.n6, K044.a.PB-N02.n1, K044.a.PB-N02.n2.
- Arithmetic between quantities: K123.b.PB-008.n1 (hard cap 300 s on OTP lifetime, typed as `OTP.lifetime <= 300 s`; cannot be related to `OTPDuration.value`, whose default or range it overrides), PB-006.n11 (OTP length above the 71-char submit limit), K090.b.PB-034.n8 (lifetime equal to "the maximum" of token duration), PB-033.n5.
- Dependency on behaviour of another statement: K026.b.PB-N03.n1/n2 (a client relying on raw tokens being accepted), K116.a.PB-N53.n1/n2 ("sign out other devices" relying on refresh revoking older tokens; only n3 is typed), PB-028.n8.
- Disjunctions in conditions: `when` is a conjunction, so "A OR B" statements were split into one assertion per alternative (PB-001.n1, PB-012.n4, PB-014.n2, PB-014.n3, PB-025.n2, PB-029.n6, PB-032.n3, PB-034.n7, K090.a.PB-034.n7).
- Exceptions (UNLESS) were encoded as negative `when` conditions (PB-004.n1-n3 dev mode, PB-029.n6 same-save, PB-036.n3/n4); PB-036.n1/n2/n5 were left untyped.
- Subtype relations: "EACH token duration" (PB-030.n2 and its modified versions) is not matched against the five specific duration settings by the method, so it was expanded into six quantities (generic + the five glossary subtypes).
- Refusal versus success outcomes: rejections (4xx) are typed as postconditions; the precondition-vs-postcondition rule cannot tell them from successful outcomes. Affected pairs if either side is changed: PB-032.n1 vs PB-032.n2/n3, PB-034.n1 vs PB-034.n3. For this reason input constraints such as "The custom duration MUST be >= 0" (PB-034.n6 and versions) were typed as quantities, not preconditions, and MFA/OTP failure cases use a `failure` attribute instead of negating the PB-023.n1 preconditions.
- Scope "IN auth-with-otp" (K164.a.PB-X16.n1/n2) was encoded as an extra `when` condition (`AuthWithOTP.called = true`), so against the general rule it can only yield a weak finding.
- "email alone changes" (K108.a/K134.a PB-029.n7) is typed with `Email.changed = true AND RecordPassword.changed = false`; the `when` list is therefore not identical to the single-condition case of PB-029.n6.

## Unsure whether two statements share subject / attr

1. K093.a.PB-X09.n1/n2, K073.a.PB-X01.n1/n2 ("guard against guessing emailed sign-in codes", "account and client address") -> `OTPAttemptLimiter` / `OTPAttemptMax` / `OTPAttemptWindow`, key `auth_record_client_ip`.
2. K083.a.PB-X03.n1/n2 ("emailed sign-in code", "used up", "stay valid") -> `OTP.consumption_point`, `OTP.deleted`; "second factor still outstanding" -> `AuthWithOTP.outcome = mfa_required` (same as PB-010.n3 "response is 401 (MFA second factor required)").
3. K072.a.PB-X02.*, K018.a.PB-X10.* ("password sign-in endpoint", "valid token of another account") -> action `AuthWithPassword`, conditions `Caller.authenticated`, `Caller.same_as_authenticating_record` (same as PB-020.n2).
4. K108.b.PB-X15.* ("user changes the user's password") -> `RecordPassword.changed`; K134.b.PB-X08.* ("the address the user signs in with") -> `Email.changed`; "sessions must not keep access / refuse each earlier token" -> `RecordToken.invalidated`. These are not spelled like `TokenKey.rotated`, so they are never compared with PB-029.n6/n7 versions.
5. K121.b.PB-X07.n1 ("broken MFA rule must never let anyone in with a single factor") -> `Authentication.mfa_skipped = false` when `MFARule.evaluation_errors`; n2 -> `Authentication.allowed = false`.
6. K118.b.PB-N01.n2 ("keep the mfaId usable") -> transition `MFASession pending --second_step_same_method--> pending`.
7. K116.a.PB-N53.n3 vs PB-033.n1 -> `AuthToken.previous_revoked` under action `AuthRefresh` (N53 says "each previously issued token", PB-033 "the previous auth token").
8. K044.b.PB-003.n7 ("a delivery failure occurs") vs PB-005.n1/n3 ("background OTP email fails to send") -> `RequestOTP.email_send_failed`.
9. K044.b.PB-003.* ("the record exists") vs PB-003.* ("the auth record exists") -> `AuthRecord.exists`.
10. PB-009.n4 / PB-009.n11 / K140.b.PB-009.n3 -> one attr `OTPAttemptLimiter.new_otp_gets_fresh_budget`.
11. PB-013.n1 "rotate" vs PB-029.n6 "regenerate" the tokenKey -> one attr `TokenKey.rotated`.
12. K001.b.PB-X13.n1, K099.b.PB-X05.n1 ("auth tokens stay valid for ...") -> `AuthTokenDuration.value`, modality `possible`.
13. K043.b.PB-X06.n1/n2 vs PB-008.n4 -> `OTP.expiry_affected_by_duration_change` (X06 with `when OTPDuration.change = shortened`).
14. K030.a.PB-N51.* ("configured OTP length") -> `OTPLength.value`.

## Judgment calls: 27

The 14 above, plus:
15. Unit `digits` for every OTP length value although only K030.a.PB-N51.n1 names the unit (glossary: "number of digits").
16. Unit `s` for the MFA duration default (text gives a bare 600; glossary: seconds).
17. Expansion of "EACH token duration" to the five glossary subtypes.
18. `value` as the attr of every setting/constant; `response_status` / `response_message` on the operation concept, always inside a postcondition of that operation.
19. PB-006.n12 typed as `possible` `OTPLength.value > 71`.
20. PB-008.n1 left untyped ("the collection's OTP duration" does not say current or at issue), while PB-008.n2 and K101.a/K043.a PB-008.n1 are typed on `OTP.expiry_duration_source`.
21. PB-013.n2 typed without its MFA/upgrade context (only `when TokenKey.rotated`).
22. PB-019.n3 typed as `possible` `Authentication.allowed = true` when caller is superuser and AuthRule not satisfied.
23. PB-025.n6 and n7 ("MUST NOT skip MFA", "default to MFA wanted") both as `mfa_skipped = false`.
24. PB-032.n7 / PB-034.n9 ("MFA and login alerts MUST NOT apply") as `mfa_skipped = true` and `AuthAlert.email_sent = false`.
25. MFA session effects (PB-024) as transitions with own event and state spellings; responses as postconditions.
26. AuthRecord verification (PB-012.n1/n2/n4) as transitions on event `correct_otp_submitted`.
27. Logging effects left untyped everywhere, including where a change makes logging the only stated effect (K121.a.PB-025.n5).

Note on independence: rule 17 (subtype expansion) and the choice of shared spellings were fixed with the full list of statement texts of both files visible, because one rule table serves both. Each rule uses only the wording of the statement it matches and the glossary.
