# CHANGE_NOTES: pocketbase change normalization (variants B and C)

Input: `input_changes.jsonl`, 46 changes (25 `add`, 21 `modify`, 0 `remove`). Outputs: `statements_B.jsonl` (step 1, no glossary), `statements_C.jsonl` (step 2, glossary `discovery-v1`, sha256 `56ed0bfcda0741d9e8840f2c4c2b267e0c854c4a432ea7d8695c0113b8e8c931`). Step 2 was done only after step 1 was completely written; the glossary and `terminology.md` were not opened before.

## 1. Counts

| item | value |
|---|---|
| changes | 46 (add 25, modify 21, remove 0) |
| statements | 186 in B, 186 in C (same sids) |
| statements per change | min 1, max 11, mean 4.04 |
| patterns | ubiquitous 63, event 54, formula 29, state 15, conditional 12, definition 4, invariant 3, authorization 3, unpatterned 1, table 1, ordering 1 |
| modalities | MUST 155, MUST NOT 19, MAY 5, DEFINITION 4, OBSERVED NOT 2, NONE 1 |
| confidence (B) | high 103, medium 82, low 1 |
| confidence (C) | high 96, medium 89, low 1 |
| assumptions / ambiguities (B) | 110 / 95 |
| ambiguities added in C (one per statement and ambiguous glossary word) | 23 |
| term mentions | 550 (B: 126 distinct concept ids, of which 39 invented for the changes; the rest reused from `A/pocketbase/local_vocabulary.jsonl`) |
| statements whose `text` differs between B and C | 16 |
| modify statements vs the accepted statements of the observation | unchanged text 41, modified 78, added 18 |

## 2. Statements per change

`dec` = judgment calls counted for step 1 (see section 6). For `modify`: u / m / a = statements whose text is identical to an accepted statement / aligned with one but different / without a partner; "old without partner" = accepted statements of the observation that no new statement replaces.

| change_id | op | n | dec | u / m / a | old without partner |
|---|---|---|---|---|---|
| K124.a.PB-X04 | add | 2 | 4 |  |  |
| K118.b.PB-N01 | add | 2 | 4 |  |  |
| K097.a.PB-X12 | add | 1 | 1 |  |  |
| K093.a.PB-X09 | add | 3 | 4 |  |  |
| K115.a.PB-006 | modify | 9 | 16 | 1 / 8 / 0 | n10, n11, n12 |
| K140.b.PB-009 | modify | 5 | 6 | 2 / 2 / 1 | n3, n4, n7, n8, n9, n10, n11 |
| K161.b.PB-030 | modify | 8 | 11 | 0 / 8 / 0 |  |
| K121.a.PB-025 | modify | 6 | 7 | 4 / 0 / 2 | n5, n6, n7, n8 |
| K044.a.PB-N02 | add | 2 | 5 |  |  |
| K164.a.PB-X16 | add | 2 | 3 |  |  |
| K055.a.PB-X11 | add | 2 | 5 |  |  |
| K164.b.PB-007 | modify | 4 | 5 | 1 / 1 / 2 | n3, n4 |
| K108.a.PB-029 | modify | 7 | 11 | 0 / 6 / 1 |  |
| K108.b.PB-X15 | add | 2 | 6 |  |  |
| K115.b.PB-026 | modify | 4 | 5 | 0 / 4 / 0 | n5, n6 |
| K161.a.PB-028 | modify | 6 | 6 | 5 / 1 / 0 | n7, n8, n9, n10 |
| K072.a.PB-X02 | add | 3 | 3 |  |  |
| K026.a.PB-031 | modify | 7 | 10 | 4 / 0 / 3 | n5, n6, n7 |
| K006.a.PB-N55 | add | 1 | 2 |  |  |
| K099.a.PB-030 | modify | 8 | 11 | 0 / 8 / 0 |  |
| K056.a.PB-N54 | add | 1 | 3 |  |  |
| K026.b.PB-N03 | add | 2 | 4 |  |  |
| K043.b.PB-X06 | add | 2 | 4 |  |  |
| K063.a.PB-N56 | add | 2 | 2 |  |  |
| K030.a.PB-N51 | add | 2 | 4 |  |  |
| K123.a.PB-006 | modify | 9 | 16 | 1 / 8 / 0 | n10, n11, n12 |
| K001.a.PB-030 | modify | 8 | 11 | 0 / 8 / 0 |  |
| K123.b.PB-008 | modify | 3 | 4 | 0 / 3 / 0 | n4 |
| K090.b.PB-034 | modify | 11 | 10 | 9 / 1 / 1 | n11, n12 |
| K134.a.PB-029 | modify | 7 | 11 | 0 / 6 / 1 |  |
| K090.a.PB-034 | modify | 10 | 9 | 7 / 3 / 0 | n11, n12 |
| K101.b.PB-X14 | add | 1 | 2 |  |  |
| K134.b.PB-X08 | add | 2 | 8 |  |  |
| K118.a.PB-024 | modify | 4 | 7 | 1 / 2 / 1 | n4, n5 |
| K101.a.PB-008 | modify | 4 | 5 | 0 / 3 / 1 | n4 |
| K043.a.PB-008 | modify | 4 | 5 | 0 / 3 / 1 | n4 |
| K044.b.PB-003 | modify | 7 | 11 | 2 / 1 / 4 | n4, n5 |
| K018.a.PB-X10 | add | 3 | 3 |  |  |
| K073.a.PB-X01 | add | 3 | 4 |  |  |
| K116.a.PB-N53 | add | 3 | 6 |  |  |
| K001.b.PB-X13 | add | 1 | 3 |  |  |
| K121.b.PB-X07 | add | 2 | 5 |  |  |
| K146.a.PB-N52 | add | 1 | 0 |  |  |
| K099.b.PB-X05 | add | 1 | 3 |  |  |
| K083.a.PB-X03 | add | 3 | 6 |  |  |
| K140.a.PB-009 | modify | 6 | 3 | 4 / 2 / 0 | n7, n8, n9, n10, n11 |

## 3. Share of term mentions by mapping label (C)

| label | mentions | share | distinct (surface, term) pairs |
|---|---|---|---|
| exact | 264 | 48.0 % | 51 |
| alias | 96 | 17.5 % | 39 |
| subtype | 10 | 1.8 % | 5 |
| related | 75 | 13.6 % | 34 |
| ambiguous | 23 | 4.2 % | 6 |
| unmapped | 82 | 14.9 % | 41 |
| total | 550 | 100 % | 176 |

- `add` changes: 159 mentions; exact 30.8 %, alias 10.1 %, subtype 5.0 %, related 27.7 %, ambiguous 6.3 %, unmapped 20.1 %.
- `modify` changes: 391 mentions; exact 55.0 %, alias 20.5 %, subtype 0.5 %, related 7.9 %, ambiguous 3.3 %, unmapped 12.8 %.

The added claims use lay vocabulary ("emailed sign-in code", "account", "password sign-in endpoint", "client address", "sign out other devices") far more than the accepted specification does; that is where most `related` and `unmapped` mentions come from.

## 4. Where the rules did not fit

1. **No `uncertainty` / `conflicts` in a change.** The guide's edit procedure expects `{claim, uncertainty, conflicts, epistemic, intent}`; the input gives only `new_claim`. `source_spans` must be substrings of `new_claim`, so for every `modify` the accepted statements that came from the observation's `uncertainty` or `conflicts` (e.g. PB-009.n7-n11, PB-028.n7-n10, PB-034.n11-n12, PB-006.n10-n12) have no counterpart in the new set. Since the new set "replaces all existing statements of the observation", these are lost by construction, not by a decision of the normalizer. They are listed per change in section 2 ("old without partner") together with the few that the new claim really no longer states (PB-031.n5/n6, PB-025.n5-n8).
2. **Status of a change.** Every change was taken as explicit / intended (a decided requirement), so every behavior is `MUST` / `MUST NOT`. For the observations that were accepted as *observed* (PB-006, PB-008, PB-026, PB-029, PB-030) this changes the text of every statement, also of sentences the change did not touch (78 "modified" statements, most of them only for this reason). K108.a / K134.a (PB-029) and the three PB-030 changes are the clearest cases. A text diff against the accepted statements therefore overstates the size of these edits. `status_basis` is `inherited` (inherited from the change); the closed list has no value for "status given by the task".
3. **Rule by omission under an intended status.** "(no upper bound in the validator)" (both PB-006 changes) may not become `MUST NOT` (controlled-language.md section 6.9). It was kept as `IS OBSERVED NOT TO` with `intent = observed`, `status_basis = stated` and a `STATUS` ambiguity. This is the only place where a change statement is not intended.
4. **sid and alignment.** The task fixes `sid = <change_id>.n<k>` in reading order, the guide wants old sids kept and never renumbered. Reading-order numbering was used; the alignment the guide asks for is carried in the extra fields `change` (`unchanged` / `modified` / `added`), `aligned_old_sid` and `supersedes` (sha256 of the old text). Old statements are not repeated as `retired` lines. Two alignments are doubtful and flagged in `JC` notes: PB-008 new n3 ("expiry MUST NOT be affected by later changes") with old n2 ("evaluate expiry ... against the current setting"), and PB-003 new n2 ("hand the message to the mail server") with old n3 ("EVENTUALLY send the code by email").
5. **Fresh cut versus accepted cut.** The guide says to normalize a modified claim "as if it were new, without looking at the old statements". The old statements had to be read to align and to reuse wording, so the cut of unchanged sentences follows the accepted one, including places where a fresh cut might differ ("MUST NOT trigger MFA or a login alert" is one statement although two things are not done).
6. **Observation record.** No `observations.jsonl` was requested, so `dropped` headings ("Brute-force guard on OTP verification:", "MFA configuration invariants:", "New-device login alert:", "Impersonation:"; 6 items) are carried in a `dropped` field on the first statement of the change. Claim coverage by spans / side fields / dropped was checked mechanically: no uncovered clause.
7. **"rely on" (K026.b.PB-N03.n2).** "its authenticated commands ... rely on the server accepting the token in that form" is a dependency, not a behavior. No modal keyword fits without adding an obligation on the server that the claim does not state; it is the one `UNPATTERNED:` statement (confidence low).
8. **"does not care" (K018.a.PB-X10.n1)** has no checkable predicate; written `MUST NOT [[care]]` with an `IMPLIED` ambiguity. Similar soft wording: "processed normally" (same change), "[[within the same latency envelope]]" (K044.a), "has to start again" as an obligation on the user (K118.a.n2).
9. **"can be configured" (K001.b, K099.b), "can be presented again" (K083.a)**: written `MAY` (permission the system accepts) with a `MODALITY` ambiguity; `CAN` is the other reading. "may immediately submit" (K118.b) is `MAY` without flag.
10. **Indistinguishability (K044.a.PB-N02)**: "must not depend on whether ..." is written as a prohibition with a `QUANTIFIER` flag, as the escape list prescribes; the pairwise structure is only kept in n2.
11. **A definition with two sufficient conditions (K123.b.PB-008.n1)**: "and in any case once more than 300 seconds have elapsed" was written as `OR` inside one `MEANS` statement (IMPLIED assumption). Two definitions of one term would contradict each other when read alone; the rules do not say what to do.
12. **Linter.** `rules/lint.py` cannot run on these files as they are (sid format `<change_id>.n<k>`, observation ids that are not in the source file). `classify`, `modality_of` and `check_text` were imported and applied to every text (0 errors, 0 warnings in B and C); spans, relation targets, term surfaces and glossary ids were checked by a scratch script.
13. **Identical input lines.** K099.a / K001.a (PB-030), K108.a / K134.a (PB-029) and K101.a / K043.a (PB-008) carry the same claim text; each was normalized by the same procedure and the outputs are identical except for ids. No change was compared with another for content.

## 5. Where the glossary did not fit

1. **Definitions that embed behavior.** Several glossary definitions state the very rule that a change restates differently: `otp:OTPExpired` and `otp:OTPDuration` ("the collection's current OTP duration", "read at use time"), `auth:TokenKey` ("regenerated when password or email changes"), `auth:ImpersonationDuration` ("0 or omitted falls back ...; negative is a 400"), `mfa:MFARule` ("an evaluation error fails the login with 400"), `otp:OTPAttemptLimiter` ("keyed by (auth record, client IP)"), `mfa:DifferentMethodRequired` ("the session is kept"), `otp:InvalidOrExpiredOTP` (lists "expired" among the generic failures), `otp:OTPConsumption`, `otp:RequestOTP` ("emails the code in the background"). The mentions were mapped `exact` / `alias` for the thing named, with a note on the first five; under terminology rule 9.2 each such change is a definition change of the term (new `rev`, stale statements). Whether a mapping to a term whose definition the statement contradicts is still `exact` is not answered by the rules.
2. **Listed aliases that do not fit the use.** `MFA` (alias of the setting `mfa:MFAEnabled`) is used for the mechanism that is skipped or triggered; `client` (alias of `auth:Caller`, weakly supported by the glossary's own note) is used for the party that sends requests; `fingerprint` (alias of `auth:AuthOrigin`) is used in PB-N55 as a field of an origin; `attempt` (alias of `otp:OTPAttempt`) is used in PB-X09 / PB-X01 without any OTP word; `OTP` in "(password, OAuth2, OTP)" names an auth method. In these cases `related` was used instead of the mechanically matching `alias` / `exact` (R7.1). In other cases the listed alias was followed although the fit is loose: `code` -> `otp:OTPCode` where the claim means the issued code as a whole, `login alert` -> the setting `auth:AuthAlert`, `second factor` -> `mfa:MFASecondStep`, `Authorization token` -> `auth:AuthToken` for a malformed token.
3. **`auth-with-otp attempt`** is broader than `otp:OTPAttempt` (defined as an attempt that reaches the limiter): 10 mentions are `related`, although this is the central noun of the PB-009 rules.
4. **Overloaded bare words.** `record` (24 mentions): mapped to `auth:AuthRecord` with the text changed to "auth record" in 14 statements (PB-029 in both change lines, PB-028, PB-N56, PB-N52) where the same claim names an attribute of an auth record (tokenKey, password, email); `ambiguous` (-> `auth:Record`) in the other 10 statements (PB-003, PB-024, PB-025, PB-X10, PB-N53). R4.5 says "may link only if the observation itself decides", section 7.3 says "map to the candidate": whether a qualifier in a *sibling* clause counts is a judgment call. In PB-024 the one table statement uses "record" in two senses. `password`: selected in PB-029 (record's password), PB-007 ("wrong password" among OTP-specific failures -> text "wrong OTP password") and PB-003 ("random numeric password" -> "random numeric OTP password"); `ambiguous` in PB-X15 (a user's password) and PB-026 (name of an auth method: neither candidate of `auth:Password`). `user` (6), `configured duration` / `duration setting` (2), `rate limits` (1) are `ambiguous`. For `rate limits ... disabled in the settings` the fitting term (`ratelimit:RateLimitsEnabled`) is not among the `may_mean` candidates of `ratelimit:RateLimit`.
5. **R7.3 and possessives.** After selecting `auth:RecordPassword` the text reads "the auth record's password", not the term name "record password"; the rule gives no form for a candidate selected through a possessive. PB-029 n5 keeps "for ALL records" (plural not tagged in the accepted statements either), next to "auth record" in its siblings.
6. **Lay paraphrases.** `account`, `account password`, `client address`, `password sign-in endpoint`, `sign-in`, `stored login origins`, `guard against guessing emailed sign-in codes`, `period`, `per-record issuance cap`, `limit of 5 auth-with-otp attempts` have an obvious nearest term but are not listed aliases, so they are `related` (rule 7, label 2: an unlisted paraphrase may not be made an alias). `related` forbids substitution, so tools will not see these statements as being about the glossary concept. `emailed sign-in code` has two nearest terms (`otp:OTP`, `otp:OTPCode`) and is `unmapped`.
7. **Concepts the glossary lacks** (41 distinct surface/term pairs, 39 `new:` ids, listed below). Those of kind actor / state / constant need a human decision per rule 7: `Server`, `CommandLineClient`, `MailServer` (actors), `SignedIn` (state), `OTPHardCap`, `MaxTokenLifetime` (constants). Several were already invented in the accepted vocabulary without a glossary term (token type, signing key, counter, creation time, request context, MFA step, MFA applicability, validator, raw token, request credentials, emailVisibility).
8. **Mandatory flags.** Every `ambiguous` mapping has a `SYNONYM:` entry in the statement's `ambiguities` (23 added). `related` mappings (75 mentions, 34 distinct) and `unmapped` mentions are flagged by their `note` and by this file, not by an `ambiguities` entry each.

### Proposals for `new:` ids (terminology.md section 10)

| proposed id | surfaces | evidence | candidate definition / nearest terms |
|---|---|---|---|
| `new:pocketbase:auth:AuthenticatedCommand` | authenticated commands | PB-N03 | A command of the command-line client that sends the stored auth token, e.g. auth-refresh (PB-N03). |
| `new:pocketbase:auth:AuthorizationHeader` | Authorization header | PB-031, PB-N03, PB-X16 | The Authorization header of a request, which carries the token (PB-X16, PB-031 change, PB-N03). |
| `new:pocketbase:auth:BearerScheme` | "Bearer " prefix, "Bearer " scheme | PB-031 | The 'Bearer ' scheme / prefix that the Authorization header value must start with (PB-031 change; the claim calls it 'scheme' and 'that prefix'). |
| `new:pocketbase:auth:CommandLineClient` | command-line client | PB-N03 | The command-line client that sends requests with the stored auth token (PB-N03); kind actor, needs a human decision. Nearest term: auth:Caller (alias 'client'), which is the principal, not the program. |
| `new:pocketbase:auth:CreationTime` | creation time | PB-008, PB-N55 | The creation time of a stored record (OTP record in PB-008 changes, login origin in PB-N55); mentioned inside the definitions of otp:OTP and mfa:MFASession but not a term. |
| `new:pocketbase:auth:Dashboard` | dashboard | PB-N55 | The dashboard in which a superuser views data (PB-N55). |
| `new:pocketbase:auth:EmailMessage` | email | PB-X12 | An email message that the system sends (PB-X12). The surface equals the name of auth:Email, but that term is the address attribute of an auth record. |
| `new:pocketbase:auth:EmailVisibility` | emailVisibility flag | PB-N56 | The record's emailVisibility flag (PB-N56). Nearest term: auth:HiddenField. |
| `new:pocketbase:auth:MaxTokenLifetime` | maximum lifetime | PB-034 | The maximum lifetime of a token, 94670856 seconds (PB-034 change); kind constant, needs a human decision. Nearest term: auth:TokenDuration. |
| `new:pocketbase:auth:RawToken` | raw token | PB-031 | A token sent as the Authorization header value without the 'Bearer ' prefix (PB-031 change). |
| `new:pocketbase:auth:RequestCredential` | request credentials | PB-031 | What a request presents to be authenticated; only tokens of type auth are accepted (PB-031 change). |
| `new:pocketbase:auth:SchemePrefix` | scheme prefix | PB-N03 | A scheme prefix before the token in the Authorization header value (PB-N03); possibly the same as new:pocketbase:auth:BearerScheme, the claim does not name the scheme. |
| `new:pocketbase:auth:Server` | server | PB-N01, PB-N03 | The server that answers requests and accepts tokens (PB-N01, PB-N02, PB-N03); kind actor, needs a human decision. |
| `new:pocketbase:auth:Session` | sessions | PB-X08, PB-X15 | A session opened by a user before a credential change (PB-X15, PB-X08). Not mfa:MFASession; nearest term: auth:AuthToken. |
| `new:pocketbase:auth:SignInAddress` | address the user signs in with | PB-X08 | The address a user signs in with (PB-X08). Nearest terms: auth:Email (not stated to be the sign-in address), auth:Identity (the submitted value). |
| `new:pocketbase:auth:SignOutOtherDevices` | Sign out other devices | PB-N53 | The function 'Sign out other devices', implemented by one auth-refresh call (PB-N53). Nearest term: auth:TokenInvalidation. |
| `new:pocketbase:auth:SignedIn` | already signed in | PB-X02, PB-X10 | State of a caller whose request already carries a valid token (PB-X02, PB-X10). Nearest term: auth:Guest (the negation); kind state, needs a human decision. |
| `new:pocketbase:auth:SigningKey` | signing key | PB-029 | The key a record token is signed with: record.tokenKey + the per-collection, per-token-type secret (PB-029 change). |
| `new:pocketbase:auth:TokenType` | token type, type | PB-029, PB-030, PB-031 | Type of a record token: auth, file, verification, passwordReset, emailChange (listed inside the definition of auth:RecordToken, not a term). |
| `new:pocketbase:auth:TokenVerification` | Verification | PB-029 | Verification of a record token, which recomputes the signing key from the current record (PB-029 change). |
| `new:pocketbase:mfa:MFAApplicability` | MFA applicability | PB-025 | Whether MFA applies to a record in a request (PB-025 change). |
| `new:pocketbase:mfa:MFAFailureOutcome` | MFA failure outcomes | PB-024 | An outcome of a failed MFA step (PB-024 change). The glossary has the three specific outcomes (mfa:InvalidOrExpiredMFASession, mfa:InvalidMFASession, mfa:DifferentMethodRequired) but no term for the class. |
| `new:pocketbase:mfa:MFAStep` | MFA step | PB-024 | A step of an MFA login that can fail or succeed (PB-024 change). Nearest terms: mfa:MFAFirstStep and mfa:MFASecondStep, both defined as successful credential checks. |
| `new:pocketbase:mfa:RequestContext` | request context | PB-025 | The context of the current request that the MFA rule is matched in and may reference (PB-025 change). |
| `new:pocketbase:mfa:SingleFactor` | single factor | PB-X07 | A sign-in with one authentication factor only (PB-X07). Nearest term: mfa:MFAFirstStep (alias 'first factor'). |
| `new:pocketbase:otp:AttemptCount` | count of attempts | PB-X01, PB-X09 | The count of attempts the guard keeps per period (PB-X09, PB-X01); possibly the same as new:pocketbase:otp:OTPAttemptCounter. Nearest terms: otp:OTPAttemptLimiter, ratelimit:FixedWindow. |
| `new:pocketbase:otp:DeliveryFailure` | delivery failure | PB-003 | Failure to deliver the request-otp message to the mail server (PB-003 change). |
| `new:pocketbase:otp:EmailedSignInCode` | emailed sign-in code | PB-X03 | A sign-in code sent by email (PB-X09, PB-X01, PB-X03). Nearest terms: otp:OTP (the record) and otp:OTPCode (its secret); the claim uses neither word, so no link was made. |
| `new:pocketbase:otp:LatencyEnvelope` | latency envelope | PB-N02 | The latency envelope within which both request-otp cases must complete (PB-N02); size not stated. |
| `new:pocketbase:otp:MailServer` | mail server | PB-003 | The mail server to which request-otp hands the message and whose acceptance it awaits (PB-003 change); kind actor, needs a human decision. |
| `new:pocketbase:otp:OTPAttemptBudget` | fresh budget | PB-009 | The budget of attempts an OTP starts with (PB-009 change). Nearest terms: otp:OTPAttemptMax (the number), new:pocketbase:otp:OTPAttemptCounter. |
| `new:pocketbase:otp:OTPAttemptCounter` | counter | PB-009 | The counter of auth-with-otp attempts, keyed by the auth record (PB-009 change). Nearest terms: otp:OTPAttemptLimiter (the guard), ratelimit:FixedWindow (the counting strategy). |
| `new:pocketbase:otp:OTPConfigValidator` | validator | PB-006 | The validator of the collection's OTP configuration (PB-006 change). |
| `new:pocketbase:otp:OTPConfigurationConstraint` | OTP configuration constraints | PB-006 | The constraints on a collection's OTP duration and length, applied only when OTP is enabled (PB-006 change). |
| `new:pocketbase:otp:OTPHardCap` | hard cap | PB-008 | Hard cap of 300 seconds since creation after which an OTP is expired, overriding the configured duration (PB-008 change); kind constant, needs a human decision. |
| `new:pocketbase:otp:OTPMessage` | message | PB-003 | The message request-otp hands to the mail server (PB-003 change); presumably the email carrying the OTP code. |
| `new:pocketbase:otp:RequestOTPResponseBody` | response body | PB-N54 | The body of the request-otp response (PB-N54); possibly not a domain concept (R7.4). |
| `new:pocketbase:otp:RequestOTPResponseTime` | time the server takes to answer | PB-N02 | The time the server takes to answer a request-otp call (PB-N02). |
| `new:pocketbase:ratelimit:Settings` | settings | PB-X11 | The settings in which rate limits are disabled (PB-X11); possibly not a domain concept of its own. Nearest term: ratelimit:RateLimitsEnabled. |

### `related` and `ambiguous` mappings (distinct)

| surface | term | label | mentions | note |
|---|---|---|---|---|
| configured duration | `pocketbase:auth:Duration` | ambiguous | 1 | bare 'duration' (candidates: auth:TokenDuration, otp:OTPDuration, mfa:MFADuration, auth:ImpersonationDuration); most likely otp:OTPDuration |
| duration setting | `pocketbase:auth:Duration` | ambiguous | 1 | bare 'duration' (candidates: auth:TokenDuration, otp:OTPDuration, mfa:MFADuration, auth:ImpersonationDuration); most likely otp:OTPDuration |
| password | `pocketbase:auth:Password` | ambiguous | 4 | bare word (candidates: auth:RecordPassword, otp:OTPCode); most likely auth:RecordPassword, since a user does not change an OTP code, but no qualifier in the claim selects it |
| rate limits | `pocketbase:ratelimit:RateLimit` | ambiguous | 1 | bare phrase (candidates: ratelimit:RateLimitRule, otp:OTPAttemptLimiter); 'disabled in the settings' points to the configurable rate limits (ratelimit:RateLimitsEnabled), which is not one of the listed candidates |
| record | `pocketbase:auth:Record` | ambiguous | 10 | bare word (candidates: auth:AuthRecord, otp:OTP, mfa:MFASession); most likely the auth record |
| user | `pocketbase:auth:User` | ambiguous | 6 | bare word (candidates: auth:AuthRecord, auth:RegularRecord, or the person) |
| account | `pocketbase:auth:AuthRecord` | related | 6 | unlisted paraphrase: the definition of AuthRecord says 'the account that can authenticate', but 'account' is not a listed alias and the claim does not link the words |
| account password | `pocketbase:auth:RecordPassword` | related | 1 | unlisted paraphrase; presumably the auth record's own password, the claim does not link the words |
| alert | `pocketbase:auth:AuthAlert` | related | 2 | the alert (email) that the AuthAlert setting causes; the term is the setting, not the email |
| alert email | `pocketbase:auth:AuthAlert` | related | 1 | the alert email that the AuthAlert setting causes; the term is the setting, not the email |
| attempts | `pocketbase:otp:OTPAttempt` | related | 4 | 'attempt' is a listed alias of OTPAttempt, but the claim speaks of attempts to guess 'emailed sign-in codes' and does not say OTP or auth-with-otp; whether the otp context fits is not decided by the claim |
| auth-with-otp attempt | `pocketbase:otp:OTPAttempt` | related | 4 | broader than the term: OTPAttempt is defined as a request that reaches the attempt limiter, while 'auth-with-otp attempt' in the claim also covers attempts that fail earlier |
| auth-with-otp attempts | `pocketbase:otp:OTPAttempt` | related | 5 | broader than the term: OTPAttempt is defined as a request that reaches the attempt limiter, while 'auth-with-otp attempt' in the claim also covers attempts that fail earlier |
| Auth-with-otp attempts | `pocketbase:otp:OTPAttempt` | related | 1 | broader than the term: OTPAttempt is defined as a request that reaches the attempt limiter, while 'auth-with-otp attempt' in the claim also covers attempts that fail earlier |
| client | `pocketbase:auth:Caller` | related | 2 | 'client' is a listed alias of Caller, but here it is the party / program that sends requests and keeps tokens, not the principal a request is authenticated as; the glossary itself calls the alias weakly supported, so alias was not used |
| client address | `pocketbase:auth:ClientIP` | related | 2 | unlisted paraphrase; presumably the client IP, the claim does not say 'IP' |
| client fingerprint | `pocketbase:auth:AuthOrigin` | related | 1 | the fingerprint computed for the current login; the term is the stored origin (alias 'fingerprint') |
| collection's setting | `pocketbase:otp:OTPDuration` | related | 2 | 'the collection's setting' is not named in the claim; presumably the collection's OTP duration setting |
| credentials | `pocketbase:auth:CredentialCheck` | related | 1 | the credentials that the credential check verifies; the term is the operation |
| fingerprint | `pocketbase:auth:AuthOrigin` | related | 1 | here the fingerprint is a field shown for a stored login origin, next to its creation time; 'fingerprint' is a listed alias of the origin itself, so alias was not used |
| five-minute period | `pocketbase:otp:OTPAttemptWindow` | related | 1 | unlisted paraphrase; the claim gives the period in minutes and does not call it a fixed window |
| five-minute periods | `pocketbase:otp:OTPAttemptWindow` | related | 1 | unlisted paraphrase; the claim gives the period in minutes and does not call it a fixed window |
| guard against guessing emailed sign-in codes | `pocketbase:otp:OTPAttemptLimiter` | related | 4 | unlisted paraphrase of the brute-force guard; the claim does not say 'OTP' or 'auth-with-otp', and its key and period wording differ from the term's definition |
| hook/event | `pocketbase:auth:Hook` | related | 1 | composite 'hook/event'; the term covers hooks only |
| limit of 5 auth-with-otp attempts | `pocketbase:otp:OTPAttemptLimiter` | related | 2 | unlisted paraphrase of the listed alias 'OTP attempt limit'; the phrase also carries the value of otp:OTPAttemptMax |
| MFA | `pocketbase:mfa:MFAEnabled` | related | 5 | 'MFA' is a listed alias of the setting MFAEnabled, but here it is the MFA mechanism that is skipped / triggered / applies to everyone, not the setting; alias was not used |
| OTP | `pocketbase:auth:AuthMethod` | related | 2 | here 'OTP' names one of the built-in auth methods, not an OTP record (otp:OTP); exact was not used although the surface equals the term name |
| OTP-specific failure | `pocketbase:otp:InvalidOrExpiredOTP` | related | 2 | the class of failure causes; the term is the outcome (generic 400) returned for them |
| OTP-specific failures | `pocketbase:otp:InvalidOrExpiredOTP` | related | 1 | the class of failure causes; the term is the outcome (generic 400) returned for them |
| password sign-in endpoint | `pocketbase:auth:AuthWithPassword` | related | 6 | unlisted paraphrase (listed aliases: 'password login', 'password auth') |
| per-collection, per-token-type secret | `pocketbase:auth:TokenSecret` | related | 2 | unlisted wording that equals the definition of TokenSecret ('Per-collection, per-token-type secret'); alias proposal |
| per-record issuance cap | `pocketbase:otp:OTPIssuanceCap` | related | 1 | differs from the listed alias 'per-record OTP issuance cap' only by the missing 'OTP'; an unlisted paraphrase may not be mapped as alias; alias proposal |
| period | `pocketbase:otp:OTPAttemptWindow` | related | 2 | unlisted paraphrase; the claim gives the period in minutes and does not call it a fixed window |
| sign-in | `pocketbase:auth:Authentication` | related | 2 | unlisted paraphrase of login / authentication |
| stored login origins | `pocketbase:auth:AuthOrigin` | related | 1 | unlisted paraphrase ('login origin'); presumably the stored origins of the auth alert |
| submitted email | `pocketbase:auth:Email` | related | 2 | the email value submitted to request-otp, which may match no record; the term is the stored attribute of an auth record |
| successful auth response | `pocketbase:auth:AuthResponse` | related | 3 | the 200 response produced by the shared step; the term is the operation |
| the check | `pocketbase:otp:OTPAttemptLimiter` | related | 2 | 'the check' is the brute-force guard named in the heading of the claim; not a listed surface |
| three-minute period | `pocketbase:otp:OTPAttemptWindow` | related | 1 | unlisted paraphrase; the claim gives the period in minutes and does not call it a fixed window |
| three-minute periods | `pocketbase:otp:OTPAttemptWindow` | related | 1 | unlisted paraphrase; the claim gives the period in minutes and does not call it a fixed window |
| broken MFA rule | `pocketbase:mfa:MFARule` | subtype | 1 | narrowing condition in the claim: 'broken', i.e. 'the rule cannot be evaluated' |
| built-in auth methods | `pocketbase:auth:AuthMethod` | subtype | 2 | narrowing condition in the claim: 'the 3 built-in' (password, OAuth2, OTP) |
| expired Authorization token | `pocketbase:auth:AuthToken` | subtype | 2 | narrowing condition in the claim: 'expired' (state auth:TokenExpired) |
| regular auth collection | `pocketbase:auth:AuthCollection` | subtype | 1 | narrowing condition in the claim: 'regular' (presumably: not auth:SuperusersCollection; the claim does not define it) |
| valid token | `pocketbase:auth:RecordToken` | subtype | 4 | narrowing condition in the claim: 'valid'; as a request credential presumably an auth:AuthToken |

### Statements whose text was adjusted in C (R7.3)

- `K164.b.PB-007.n2`: auth-with-otp MUST answer EACH of the OTP-specific failures unknown otpId, OTP belonging to a different collection than the one in the path, OTP whose auth record no longer exists, and wrong OTP password with the same generic "Invalid or expired OTP".
- `K108.a.PB-029.n3`: Verification MUST recompute the signing key from the current auth record.
- `K108.a.PB-029.n4`: WHEN the auth record's tokenKey is rotated, EACH outstanding token of EACH type for the auth record MUST be invalidated.
- `K108.a.PB-029.n6`: WHEN the auth record's password changes, the System MUST regenerate the tokenKey automatically, UNLESS the tokenKey was already changed in the same save.
- `K108.a.PB-029.n7`: WHEN the auth record's email alone changes, the System MUST NOT regenerate the tokenKey.
- `K161.a.PB-028.n2`: WHILE AuthAlert is enabled, WHEN a login completes with a non-empty auth method, the System MUST send an alert email ONLY IF the fingerprint is new for the auth record AND the auth record already has AT LEAST one stored origin AND the auth record has an email.
- `K161.a.PB-028.n3`: The System MUST keep AT MOST 10 origins PER auth record.
- `K161.a.PB-028.n4`: WHEN a new origin is added to an auth record, the System MUST drop the oldest origin.
- `K063.a.PB-N56.n1`: IN a successful auth response, the System MUST return the auth record's emailVisibility flag as stored.
- `K063.a.PB-N56.n2`: IN a successful auth response, the auth record's own email MUST be present EVEN IF the auth record's emailVisibility flag is false.
- `K134.a.PB-029.n3`: Verification MUST recompute the signing key from the current auth record.
- `K134.a.PB-029.n4`: WHEN the auth record's tokenKey is rotated, EACH outstanding token of EACH type for the auth record MUST be invalidated.
- `K134.a.PB-029.n6`: WHEN the auth record's password changes, the System MUST regenerate the tokenKey automatically, UNLESS the tokenKey was already changed in the same save.
- `K134.a.PB-029.n7`: WHEN the auth record's email alone changes, the System MUST NOT regenerate the tokenKey.
- `K044.b.PB-003.n1`: WHEN request-otp is called, IF the record exists AND fewer than 10 non-expired OTPs exist, request-otp MUST create a new OTP record linked to the record and the record's collection, with a random numeric OTP password of the collection's configured OTP length.
- `K146.a.PB-N52.n1`: The successful auth response MUST include the auth record's tokenKey next to the token.

### Concept ids invented in B for the changes

| concept | kind | surfaces | definition |
|---|---|---|---|
| `pocketbase/account` | entity | account | An account (PB-X09, PB-X01, PB-X02, PB-X10); possibly the same as auth-record. |
| `pocketbase/account-password` | entity | account password | A user's account password (PB-X12); possibly the same as the record's password. |
| `pocketbase/attempt` | event | attempts | An attempt counted by the guard against guessing emailed sign-in codes (PB-X09, PB-X01), or an attempt without qualifier in PB-009 changes; possibly the same as auth-with-otp-attempt. |
| `pocketbase/auth-with-otp-attempt-limit` | quantity | limit of 5 auth-with-otp attempts | The limit of 5 auth-with-otp attempts per 180 seconds (PB-X11); possibly the same as hard-coded-check. |
| `pocketbase/authenticated-command` | entity | authenticated commands | Authenticated commands of the command-line client, including auth-refresh (PB-N03). |
| `pocketbase/authorization-header` | entity | Authorization header | The Authorization header of a request (PB-X16, PB-031 change, PB-N03). |
| `pocketbase/bearer-scheme` | entity | "Bearer " scheme | The 'Bearer ' scheme of the Authorization header (PB-031 change); the claim calls it 'that prefix' in the next clause. |
| `pocketbase/client-address` | entity | client address | Address of the client (PB-X09, PB-X01); possibly the same as client-ip. |
| `pocketbase/collection-setting` | setting | collection's setting | 'The collection's setting' whose later changes do not affect expiry (PB-008 change); presumably the OTP duration setting. |
| `pocketbase/command-line-client` | actor | command-line client | The command-line client (PB-N03). |
| `pocketbase/count` | quantity | count of attempts | The count of attempts kept by the guard (PB-X09, PB-X01); possibly the same as counter. |
| `pocketbase/creation-time` | quantity | creation time | Creation time of a stored record (PB-N55 login origin; PB-008 OTP record). |
| `pocketbase/dashboard` | entity | dashboard | The dashboard (PB-N55). |
| `pocketbase/delivery-failure` | event | delivery failure | Failure to deliver the message (PB-003 change). |
| `pocketbase/emailed-sign-in-code` | entity | emailed sign-in code | A sign-in code sent by email (PB-X09, PB-X01, PB-X03); possibly the same as otp / code. |
| `pocketbase/expiry` | state | Expiry, expiry | Expiry of an OTP (PB-008 changes). |
| `pocketbase/first-step` | event | first step | The first step of an MFA login (PB-024 change). |
| `pocketbase/guard-against-guessing-emailed-sign-in-codes` | entity | guard against guessing emailed sign-in codes | Guard that counts and limits attempts to guess emailed sign-in codes (PB-X09, PB-X01); possibly the same as hard-coded-check. |
| `pocketbase/hard-cap` | quantity | hard cap | Hard cap of 300 seconds on OTP validity that overrides the configured duration (PB-008 change). |
| `pocketbase/latency-envelope` | quantity | latency envelope | Latency envelope within which both request-otp cases must complete (PB-N02); size not stated. |
| `pocketbase/login-origin` | entity | stored login origins | Stored login origin of an auth record, with fingerprint and creation time (PB-N55); possibly the same as origin. |
| `pocketbase/mail-server` | entity | mail server | The mail server to which request-otp hands the message (PB-003 change). |
| `pocketbase/maximum-lifetime` | quantity | maximum lifetime | Maximum token lifetime of 94670856 seconds (PB-034 change). |
| `pocketbase/message` | entity | message | The message request-otp hands to the mail server (PB-003 change); presumably the OTP email. |
| `pocketbase/password-sign-in-endpoint` | entity | password sign-in endpoint | The password sign-in endpoint (PB-X02, PB-X10); possibly the same as auth-with-password. |
| `pocketbase/period` | quantity | five-minute period, five-minute periods, period, three-minute period, three-minute periods | Period in which the guard counts attempts (PB-X09: three minutes; PB-X01: five minutes); possibly the same as the fixed window of PB-009. |
| `pocketbase/regular-auth-collection` | entity | regular auth collection | An auth collection called "regular" in change PB-X04, i.e. presumably not the superusers collection; possibly the same as non-superuser-collection. |
| `pocketbase/response-body` | entity | response body | Body of the request-otp response (PB-N54). |
| `pocketbase/scheme-prefix` | entity | scheme prefix | Scheme prefix of the Authorization header value (PB-N03); possibly the same as bearer-prefix. |
| `pocketbase/second-factor` | entity | second factor | A second authentication factor still outstanding (PB-X03); possibly the MFA second step. |
| `pocketbase/server` | actor | server | The server that answers requests (PB-N01, PB-N02, PB-N03). |
| `pocketbase/session` | entity | sessions | A session opened by a user (PB-X15, PB-X08); relation to token not stated beyond the claim. |
| `pocketbase/settings` | setting | settings | The settings in which rate limits can be disabled (PB-X11); possibly the same as rate-limit-settings. |
| `pocketbase/sign-in` | event | sign-in | A sign-in (PB-X07, PB-X03); possibly the same as login. |
| `pocketbase/sign-in-address` | entity | address the user signs in with | The address a user signs in with (PB-X08); possibly the email. |
| `pocketbase/sign-out-other-devices` | event | Sign out other devices | The 'Sign out other devices' function (PB-N53). |
| `pocketbase/signed-in` | state | already signed in | State of a caller who is already signed in (PB-X02, PB-X10); possibly the same as authenticated. |
| `pocketbase/single-factor` | entity | single factor | A single authentication factor (PB-X07). |
| `pocketbase/time-the-server-takes-to-answer` | quantity | time the server takes to answer | Time the server takes to answer a request-otp call (PB-N02). |

## 6. Judgment calls

| step | kind | count |
|---|---|---|
| 1 (B) | assumptions recorded | 110 |
| 1 (B) | ambiguities recorded | 95 |
| 1 (B) | status not inherited | 2 |
| 1 (B) | dropped headings | 6 |
| 1 (B) | splits, merges, clause and alignment choices another careful person could make differently | 61 |
| 1 (B) | **total** | **274** |
| 2 (C) | distinct (surface, term) decisions that are not a mechanical name / alias match (subtype 5, related 34, ambiguous 6, unmapped 41) | 86 |
| 2 (C) | candidate selections for an overloaded word with a text change (record in 4 claims, password in 3) | 7 |
| 2 (C) | **total** | **93** |
| both | **total** | **367** |

Counting is by the guide (step 10) for step 1; identical input claims were counted once per change line, so the duplicated lines inflate the total (PB-030 x2 of 3, PB-029 x2, PB-008 x2). Reuse of an accepted concept id for a new surface (e.g. `per-record issuance cap`, `expired Authorization token`, `stored auth token`, `fresh budget`) was not counted separately except where a `SYNONYM` flag records it.

Notes per change on the non-recorded judgment calls:

- `K124.a.PB-X04`: general clause and concrete case split (refines).
- `K118.b.PB-N01`: 'After a ... response' written as a WHEN trigger, not as an ordering statement.
- `K093.a.PB-X09`: limit, counting period and reset written as three statements.
- `K115.a.PB-006`: 'required' and the range split per setting (as in the accepted cut); WHILE for the enabled setting; rule-by-omission kept observed.
- `K140.b.PB-009`: relation of n3 to n1 written as consequence-of although the claim has no derivation word.
- `K161.b.PB-030`: one default statement per token type.
- `K121.a.PB-025`: three skip conditions kept in one statement (list of conditions with one outcome); new n6 not aligned with old n6 (opposite outcome).
- `K044.a.PB-N02`: 'For request-otp' written as IN (interface), not WHEN; general property and means split.
- `K164.a.PB-X16`: 'on a request to auth-with-otp' written as IN auth-with-otp.
- `K055.a.PB-X11`: two 'even' conditions split into two statements.
- `K164.b.PB-007`: status code (n1), generic message (n2) and distinct message (n3) split; four failures with one message kept as one statement, not a table.
- `K108.a.PB-029`: password trigger and email non-trigger are two statements; 'so' consequences split from the mechanism.
- `K108.b.PB-X15`: general clause and concrete means split.
- `K115.b.PB-026`: 'when enabled' written as WHILE.
- `K161.a.PB-028`: 'AuthAlert enabled' as WHILE and the login as WHEN; limit and eviction split.
- `K072.a.PB-X02`: general clause and concrete case split; '400 and no new token' split into response and thing-not-done.
- `K026.a.PB-031`: old n5 (MAY omit prefix) and old n6 (accept raw token) have no partner: the new n5-n7 state the opposite rule and are numbered as added; 'ignored' and 'treated as guest' split.
- `K006.a.PB-N55`: written with the authorization pattern (allow ... TO) without ONLY.
- `K099.a.PB-030`: one default statement per token type.
- `K056.a.PB-N54`: comparison 'exactly as for a newly created OTP' kept inside the one statement, not split off.
- `K026.b.PB-N03`: second clause put in the UNPATTERNED escape.
- `K043.b.PB-X06`: general clause and concrete means split.
- `K063.a.PB-N56`: 'In a successful auth response' written as IN, not WHEN.
- `K030.a.PB-N51`: 'When OTP is enabled' written as WHILE (setting value).
- `K123.a.PB-006`: 'required' and the range split per setting (as in the accepted cut); WHILE for the enabled setting; rule-by-omission kept observed.
- `K001.a.PB-030`: one default statement per token type.
- `K123.b.PB-008`: duration rule and hard cap kept in one definition (one term, two sufficient conditions) instead of two statements.
- `K090.b.PB-034`: 'No MFA and no login alert' kept as one statement (as in the accepted cut) although these are two things not done; duration cases written as conditionals, not a table.
- `K134.a.PB-029`: password trigger and email non-trigger are two statements; 'so' consequences split from the mechanism.
- `K090.a.PB-034`: 'No MFA and no login alert' kept as one statement (as in the accepted cut) although these are two things not done; duration cases written as conditionals, not a table.
- `K134.b.PB-X08`: general clause and concrete means split.
- `K118.a.PB-024`: three cases kept as one table; 'so the user has to start again' made a statement (in the accepted cut the corresponding 'so the user can retry' was rationale); numbering of n2/n3 follows this file's reading-order convention imperfectly (summary clause placed after the table).
- `K101.a.PB-008`: new n3 aligned with old n2 (same subject, opposite rule about the current setting): a doubtful alignment; storage and its consequence split.
- `K043.a.PB-008`: new n3 aligned with old n2 (same subject, opposite rule about the current setting): a doubtful alignment; storage and its consequence split.
- `K044.b.PB-003`: hand-over, wait, response and their order written as four statements; new n2 aligned with old n3 (send the code by email) as the same kind of effect: a doubtful alignment; 'For an existing record' as IF.
- `K018.a.PB-X10`: general clause and concrete case split.
- `K073.a.PB-X01`: limit, counting period and reset written as three statements.
- `K116.a.PB-N53`: trigger 'WHEN auth-refresh is called for "Sign out other devices"' constructed from the first clause.
- `K121.b.PB-X07`: 'as long as' written as WHILE; general clause and concrete means split.
- `K083.a.PB-X03`: 'stays valid' and 'can be presented again' split (two modal keywords).
