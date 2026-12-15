# Mapping notes: pocketbase, team A, glossary discovery-v1

Mapper pass over `statements.jsonl` (230 statements, 730 term mentions tagged by the normalizer). Output `statements_C.jsonl`
has 799 mentions: 69 were added by the mapper (`note` starts with `added-by-mapper`). Each entry keeps the normalizer's
local concept in `concept_b`; where the surface changed because the text was rewritten, the old surface is in `surface_b`.
Method as for actual: one decision per local concept (179), per-statement overrides for overloaded words; a script only
derived `exact` vs `alias` once the target was decided.

## Counts

| label | mentions |
|---|---|
| exact | 415 |
| alias | 195 |
| subtype | 17 |
| related | 57 |
| ambiguous | 8 |
| unmapped | 107 (57 proposed concepts) |

64 statements rewritten (R7.3). 72 judgment calls.

## The main finding: R7.3 on `record`

`record` is a disambiguation entry (auth record / OTP record / MFA record). The normalizer tagged 56 bare mentions; the mapper found 2 more (PB-024.n1 'an expired record', PB-029.n5 'ALL records').
In all 58 the observation settles the meaning: 57 are the auth record, 1 is the MFA record (PB-024, the case the entry
cites). R4.5 then requires mapping to the candidate and R7.3 requires the candidate's name in the text, so 54 statements
were rewritten `record` -> `auth record` (53 tagged mentions mapped exact, 3 mapped related, see below). The alternative (leave the text and map `ambiguous`) would have been false, because
nothing is ambiguous. So one disambiguation entry rewrites 54 of 230 statements (23%). Two mappers who judge "the observation
decides" differently will differ on exactly these statements, in both `text` and label. Not rewritable: the response
body literal `{token, record, meta?}` (PB-035.n1, mapped related) and "the authenticated record" (PB-035.n3/n5,
mapped related to AuthenticatingRecord as an unlisted surface).

Same mechanism, smaller: `password` (17 mentions: 5 -> `OTP password`, 4 -> `record password`, 3 possessive
"record's password" left as is, 1 subtype "random password", 4 are the auth method name and fit no candidate);
`duration` (1 rewritten to `OTP duration setting`, 2 ambiguous); `rate limits` (PB-036.n6 -> `rate limit rules`).

## Where the glossary did not fit

- **Setting terms carrying the bare name of the mechanism.** `MFA` is an alias of the setting MFAEnabled; 8 mentions mean the
  mechanism. `login alert` is an alias of the setting AuthAlert; 8 mentions mean the alert that is sent (6 `alert` / `alert email`, 2 `login alert`). Mapped `related`
  (mechanism) or `alias` with a warning (where the listed alias matched literally, `login alert`). The difference between
  those two treatments is only whether the alias happens to be listed, which is unsatisfying.
- **Exact matches that are wrong.** `OTP` and `password` in "(password, OAuth2, OTP)" are method names; `authAlert` in
  PB-028.n7 is a function; `caller` in PB-025.n8 is calling code; `authentication` in PB-023.n1 is a credential check;
  `email` is the attribute in 9 mentions, a submitted address in 8, a message in 3 (plus 3 `background OTP email`) and a syntactic form in 1; `generic 400` in PB-007 is the OTP
  outcome, not GenericAuthFailure; `fingerprint` in PB-028 is the computed value, not the stored origin;
  `auth-with-otp attempts that fail earlier` are by the OTPAttempt definition not attempts.
- **One term, two things.** IdentityField (setting and request parameter; PB-016.n2 compares them).
- **Negations as aliases.** `non-expired OTP` (9), `unverified` (9).
- **Aliases of another kind.** `superuser token` on the actor Superuser, `refreshable token` on the claim Refreshable.
- **Disambiguation entry with an unusable candidate.** Status401: meaning 2 points to the actor Guest.
- **Missing.** MFA mechanism / check / gate / applicability; the alert itself; submitted email; OTP email; token type;
  signing key; built-in auth method; authenticated request (state); attempt counter; auth endpoint / credential endpoint;
  everything of PB-017 (identity index, collation, lookup, missing-index error).
- **Bare `token`.** Alias of RecordToken plus a prose note to "prefer AuthToken when the observation says so". I kept the
  broader term for all 18 mentions because none says "auth"; most of them are auth tokens by context (not counted one by one).
- **`collection`.** Mapped exact to Collection in all 42 mentions although many are auth collections by context (not counted); no
  disambiguation entry exists, so R7.3 does not apply. Compare with `record`, where the entry forced 54 rewrites: the two
  words are overloaded to the same degree and the glossary treats them differently.

## Flagged for human clarification

Every `ambiguous` mapping and every mapping to the conflicting term AuthRuleNil has an entry or a reading note.
`related` mappings: table below. `unmapped` whose kind would be state: `already authenticated` (PB-019, PB-020).
Subtype narrowings in two or more observations: path collection (PB-001, PB-032, PB-007); a specific hook
(PB-002, PB-005). Two terms matching the same words: `password auth` (AuthWithPassword alias) vs
`password auth disabled` (PasswordAuthEnabled alias); `first-factor authentication` (CredentialCheck) vs `first factor`
(MFAFirstStep); `generic 400` (GenericAuthFailure alias, InvalidOrExpiredOTP definition); `MFA session` inside the two
outcome names; `requestOTP` (RequestOTP alias and rate-limit tag value).

## Not linked on purpose

Numbers (rule gap 5); tag values "requestOTP" / "authRefresh" in PB-036.n3/n4; `OAuth2` in the method lists;
`password-reset` in "verified-upgrade/password-reset side effect" (PB-037.n3; could be RandomPasswordReset, could be
confused with PasswordResetTokenDuration); verbs `revoke` (PB-033.n1), `purge ... hourly` (PB-027.n3, MFACleanup has no
surface); `the target itself` (PB-034.n3).

## All `related` mappings (flag list required by rules section 7)

| surface | term | n | kind of related | sids |
|---|---|---|---|---|
| event.Password | otp:OTPCode | 1 | true related | PB-003.n5 |
| default of OTP | otp:OTPEnabled | 1 | true related | PB-006.n7 |
| expiry | otp:OTPExpired | 1 | true related | PB-008.n2 |
| auth-with-otp attempts | otp:OTPAttempt | 1 | R7.1: listed surface, meaning does not fit | PB-009.n5 |
| the check | otp:OTPAttemptLimiter | 2 | unlisted surface of the term | PB-009.n6, PB-009.n10 |
| hard-coded check | otp:OTPAttemptLimiter | 2 | unlisted surface of the term | PB-009.n8, PB-009.n9 |
| MFA | mfa:MFAEnabled | 8 | R7.1: listed surface, meaning does not fit | PB-010.n3, PB-012.n1, PB-025.n2, PB-025.n3 ... |
| 401 (MFA second factor required) | mfa:MFARequired | 1 | unlisted surface of the term | PB-010.n3 |
| without MFA | mfa:MFAEnabled | 4 | unlisted surface of the term | PB-013.n1, PB-013.n2, PB-013.n3, PB-013.n4 |
| new key | auth:TokenKey | 1 | true related | PB-013.n7 |
| email | auth:Email | 1 | true related | PB-016.n4 |
| password | auth:AuthWithPassword | 4 | true related | PB-018.n1, PB-026.n1, PB-026.n2, PB-036.n2 |
| OTP | otp:AuthWithOTP | 4 | true related | PB-018.n1, PB-026.n1, PB-026.n2, PB-036.n2 |
| 403 "The request doesn't satisfy the collection requirements to authenticate." | auth:AuthRuleRejection | 1 | unlisted surface of the term | PB-018.n3 |
| ORIGINAL request | auth:Caller | 2 | true related | PB-019.n1, PB-019.n2 |
| nil rule | auth:AuthRuleNil | 1 | true related | PB-019.n3 |
| SuperuserIPs check | auth:SuperuserIPs | 1 | true related | PB-021.n2 |
| authentication | auth:CredentialCheck | 1 | R7.1: listed surface, meaning does not fit | PB-023.n1 |
| different method | auth:AuthMethod | 1 | true related | PB-023.n7 |
| MFA step | mfa:MFASecondStep | 2 | true related | PB-024.n1, PB-024.n3 |
| client fingerprint | auth:AuthOrigin | 1 | R7.1: listed surface, meaning does not fit | PB-028.n1 |
| alert email | auth:AuthAlert | 1 | true related | PB-028.n2 |
| fingerprint | auth:AuthOrigin | 1 | R7.1: listed surface, meaning does not fit | PB-028.n2 |
| alert | auth:AuthAlert | 5 | true related | PB-028.n5, PB-028.n6, PB-028.n8, PB-028.n9 ... |
| authAlert | auth:AuthAlert | 1 | R7.1: listed surface, meaning does not fit | PB-028.n7 |
| per-collection, per-token-type secret | auth:TokenSecret | 1 | unlisted surface of the term | PB-029.n2 |
| AuthRule gate | auth:AuthRule | 1 | true related | PB-032.n6 |
| expiry | auth:TokenExpired | 1 | true related | PB-033.n3 |
| revocation semantics | auth:TokenInvalidation | 1 | true related | PB-033.n6 |
| record | auth:AuthRecord | 1 | true related | PB-035.n1 |
| authenticated record | auth:AuthenticatingRecord | 2 | unlisted surface of the term | PB-035.n3, PB-035.n5 |
| rules | ratelimit:RateLimitRule | 1 | unlisted surface of the term | PB-036.n1 |

## Unmapped concepts (proposals, rules section 10)

| proposed id | surfaces | n |
|---|---|---|
| new:pocketbase:auth:AuthEndpoint | auth endpoint | 1 |
| new:pocketbase:auth:AuthResponseMeta | meta | 2 |
| new:pocketbase:auth:AuthenticatedRequest | already authenticated | 2 |
| new:pocketbase:auth:BearerPrefix | prefix | 1 |
| new:pocketbase:auth:BuiltInAuthMethod | built-in auth methods; methods | 4 |
| new:pocketbase:auth:CollectionValidator | validator; validators | 2 |
| new:pocketbase:auth:Credential | valid credential | 1 |
| new:pocketbase:auth:CredentialEndpoint | credential endpoints | 1 |
| new:pocketbase:auth:CustomCode | Custom code | 1 |
| new:pocketbase:auth:DummyPasswordHashComparison | dummy password hash comparison | 3 |
| new:pocketbase:auth:EmailVisibility | emailVisibility flag | 1 |
| new:pocketbase:auth:ExpandFailure | expand failure | 1 |
| new:pocketbase:auth:ExpandQueryParameter | ?expand query parameter | 1 |
| new:pocketbase:auth:IPOrSubnet | individual IPs or subnets | 1 |
| new:pocketbase:auth:IdentityIndexCollation | collation | 3 |
| new:pocketbase:auth:IdentityLookup | lookup | 2 |
| new:pocketbase:auth:IdentityMatch | identity match | 2 |
| new:pocketbase:auth:IdentityResolution | identity resolution for password login | 7 |
| new:pocketbase:auth:IdentityUniqueIndex | single-column unique index | 5 |
| new:pocketbase:auth:LogoutEndpoint | logout endpoint | 1 |
| new:pocketbase:auth:MissingIndexError | missing-index error | 2 |
| new:pocketbase:auth:NocaseCollation | NOCASE collation | 2 |
| new:pocketbase:auth:PublicEndpoint | public endpoints | 1 |
| new:pocketbase:auth:RawToken | raw token | 1 |
| new:pocketbase:auth:Relation | relations | 1 |
| new:pocketbase:auth:RequestBody | request body | 2 |
| new:pocketbase:auth:RequestCredential | request credentials | 1 |
| new:pocketbase:auth:RuleEngine | rule engine | 1 |
| new:pocketbase:auth:SigningKey | signing key | 2 |
| new:pocketbase:auth:SqlErrNoRows | sql.ErrNoRows | 1 |
| new:pocketbase:auth:TokenBlacklist | blacklist | 1 |
| new:pocketbase:auth:TokenStore | token store | 1 |
| new:pocketbase:auth:TokenType | token type; type | 4 |
| new:pocketbase:auth:TokenVerification | Verification | 1 |
| new:pocketbase:auth:ValidationError | validation error | 1 |
| new:pocketbase:mfa:CallingFunction | caller | 1 |
| new:pocketbase:mfa:CheckMFA | checkMFA | 1 |
| new:pocketbase:mfa:MFAApplicability | MFA applicability | 1 |
| new:pocketbase:mfa:MFACheck | MFA check | 1 |
| new:pocketbase:mfa:MFAFailureOutcome | MFA failure outcomes; MFA failure responses | 2 |
| new:pocketbase:mfa:MFAGate | MFA gate | 1 |
| new:pocketbase:mfa:MFARuleError | rule error | 1 |
| new:pocketbase:mfa:QueryParameter | query parameter | 1 |
| new:pocketbase:mfa:RequestContext | request context | 2 |
| new:pocketbase:otp:DebugConfiguration | debug configuration | 1 |
| new:pocketbase:otp:HardCodedLimit | hard-coded limits | 1 |
| new:pocketbase:otp:InternalFailureReason | distinct internal reasons | 2 |
| new:pocketbase:otp:OTPAttemptBudget | budgets | 1 |
| new:pocketbase:otp:OTPAttemptCounter | counter | 3 |
| new:pocketbase:otp:OTPConfigurationConstraint | OTP configuration constraints | 1 |
| new:pocketbase:otp:OTPEmail | background OTP email; email | 6 |
| new:pocketbase:otp:OTPSpecificFailure | OTP-specific failure; OTP-specific failures | 4 |
| new:pocketbase:otp:RawError | raw errors | 1 |
| new:pocketbase:otp:RecipientAddress | recipient address | 1 |
| new:pocketbase:otp:SubmittedEmail | email; submitted email | 8 |
| new:pocketbase:ratelimit:CollectionRateLimitBinding | collection rate-limit binding | 1 |
| new:pocketbase:ratelimit:RateLimitCounter | rate-limit counters | 2 |

Candidate definitions are in the `note` of each `unmapped` entry; fuller proposal records for the ones that meet rule 2.2 are in `mapping_report.json` under `proposals`.

## Rule gaps (terminology-rules-v1) met while mapping

1. **No label for "same concept, unlisted surface".** Rule 7(2) forbids declaring an unlisted paraphrase an alias and sends it to `related` or `unmapped`. But `related` is defined as "no term denotes the mention" and "never licenses substitution". Mentions that clearly denote a term (UI labels, anaphors, definitional paraphrases) therefore get the same label as mentions that are only loosely connected. In this file such mappings carry a note starting with `unlisted-surface:`; they should be counted apart from true `related`.
2. **Exact / alias is decided by the surface, R7.1 by the meaning; the order of section 7 does not say which wins.** Where a listed surface matched but the definition did not fit the mention, I let R7.1 win (`related` or `unmapped` with a note starting `R7.1:` or saying "NOT <term>"), except where the glossary lists the surface on purpose (negations "listed for lookup", `delete handler`, `horizon`, `superuser token`): those stay `alias` with a warning note and a glossary problem. A second mapper may draw this line elsewhere.
3. **R7.3 is under-specified.** (a) "bare overloaded word" is only defined for words that have a disambiguation entry; words that are just as overloaded but have none (see glossary problems) are not covered. (b) It does not say what to do when the bare word sits in a quoted label, a response-body literal, a coordination ("missing, malformed, expired or wrongly-signed token") or is a noun whose candidates are states ("expiry"): rewriting "only that noun phrase" is then impossible. (c) It does not say whether a possessive ("the target's budget", "the record's password") or an anaphor in the same statement ("the transfer target ... the target") counts as bare. My choices are in the notes of the entries.
4. **Negations listed as aliases** ("non-deleted category", "non-expired OTP", "unverified") get label `alias`, i.e. "same term", for a mention that means the opposite. Section 12 names the problem; the labels have no way to carry polarity.
5. **R7.4 vs constants and status codes.** Constants are glossary terms, but R7.4 says numbers are not linked. Numbers in the statements (3 / 12 / 60 months, 2^51 - 1, 10 OTPs, 5 per 180 s, 71 characters, 15 s, 5 origins) were NOT linked to their constant terms. Status codes were linked only where the glossary has a term for the code.
6. **Verbs.** Operations and overloaded words also occur as verbs ("roll into", "hold", "cover", "revoke", "consume"). Section 7 speaks of "a word in a statement" but all examples are noun phrases. I linked verb forms only where they are the passive or gerund of a listed surface, and noted the rest here.
7. **Conflicting terms.** R7.2 asks for an ambiguity unless the observation states the reading. The mapper can often tell which reading a statement expresses (docs vs code); there is no field for it, so it is in the note ("reading A/B").
8. **"The budget" / "a record" inside the normalizer's own scaffolding** ("WHILE the budget is an envelope budget"): the bare word is produced by the controlled-language pattern, not by the observation. R4.5 speaks of bare words "in an observation".
9. **Ambiguous mapping when the selected meaning has no candidate.** Several disambiguation entries list meanings in their definition that have no `may_mean` target; a mention with that meaning is settled by the observation and still has to be mapped `ambiguous`.
