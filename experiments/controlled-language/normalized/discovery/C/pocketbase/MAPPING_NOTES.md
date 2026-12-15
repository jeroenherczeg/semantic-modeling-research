# MAPPING_NOTES — team C, repo `pocketbase`, glossary discovery-v1

Statements: 225; term mentions: 810; by mapping: exact 390, alias 223, subtype 17, related 50, ambiguous 11, unmapped 119; rewritten statements: 64; unmapped concepts (distinct `new:` ids): 67; decisions: 190 (distinct surface/concept/label choices that needed a note).

## How the mapping was made

- Every (normalizer concept, surface) pair was decided by reading the statements that use it and the glossary
  definition; statement-specific overrides were made where the same word means different things in different
  statements. A script only applied the decision tables, checked that ids exist, compared `exact`/`alias` surfaces
  with the listed names/aliases, and produced the counts. No mapping was chosen by string similarity.
- `text_b` is the normalizer's sentence; `text` differs only where a noun phrase was rewritten (see below).
  Each term entry keeps the normalizer's concept id in `concept_b` and, when the surface changed, the old surface
  in `surface_b`. Entries added by me carry `added_by_mapper: true` and `added-by-mapper` in `note`.
- `glossary_version` is `{"version": "discovery-v1", "sha256": "56ed0bfcda0741d9e8840f2c4c2b267e0c854c4a432ea7d8695c0113b8e8c931"}` (hash recomputed from the file and equal
  to VERSION.json).
- Mandatory flags (section 7): every `ambiguous` mapping and every mapping to a `conflicting` term has an entry in
  the statement's `ambiguities` (prefix `TERM:` / `CONFLICTING TERM:`, or an existing `CONFLICT:` entry of the
  normalizer); every `related`, `subtype` and flagged `unmapped` mapping is listed in `mapping_report.json`
  under `flagged_for_human` and in the tables at the end of this file.

## Rule gaps met in both repos (terminology-rules-v1)

1. **Elliptical / anaphoric mentions have no label.** "the flag", "the target", "the configured length", "the check"
   denote a glossary term through an antecedent, but the surface is not a listed alias, and rule 2 forbids
   treating an unlisted paraphrase as an alias. The six labels are defined by surface form, not by reference.
   What I did: (a) if the head word is overloaded in the repo by R4.1 (two meanings that fail substitution), I
   treated it like a declared overloaded word: candidate selected by the observation -> noun phrase rewritten to
   the name/alias, mapping `exact`/`alias`; not selected -> `ambiguous` with the candidates in `note`
   (rule 3b by analogy, because there is no disambiguation entry to point at); (b) if the head word is not
   overloaded and the full form is in the same observation, `alias` with the note "anaphoric short form" and no
   rewrite; (c) otherwise `related` plus an alias proposal. Another mapper can defensibly choose differently in
   all three cases; expect inter-team disagreement exactly here.
2. **"Unlisted paraphrase" produces `related` for mentions that DO denote the term.** Rule 5 defines `related` as
   "no term denotes the mention", but rule 2 sends unlisted paraphrases there. So `related` now mixes "same thing,
   spelling not listed" with "different thing, needs the term to be understood", and R7's "never licenses
   substitution" throws away the first kind. A seventh label (`paraphrase`, pending alias) would separate them.
3. **Grammatical variants are underdefined.** "the hold is reset" (alias "resetting the hold"), "a category is
   deleted" (alias "deleting a category"), "X is enabled" (name "X enabled"), "nil AuthRule" (name "AuthRule nil"),
   "OTP expiry" (name "OTP expired") were accepted as `exact`/`alias` (voice, word order, nominalisation).
   Rule 1 lists only case, plural, inflection, hyphenation.
4. **R7.4 vs constant terms.** Numbers are "not linked", yet constants are terms whose only natural mention is the
   number ("12 months", "5 ... per 180-second"). I did not add entries for bare numbers; I mapped only number
   phrases the normalizer had tagged as noun phrases, as `related` (they name the constant by its value, which is
   not a listed surface). Constants therefore have almost no links from the statements that state their value.
5. **Verbs.** "held", "budgeted", "rolls", "transfer(red)", "refreshing" use overloaded stems. I linked a verb only
   when it is a (variant of a) listed surface; otherwise not at all. R4.5 speaks of "the bare word" without
   saying whether verb forms count.
6. **Negation aliases.** Glossary aliases such as "non-deleted category", "non-expired OTP", "unverified" make the
   negation an alias of the term. Mapping them `alias` follows the rule but makes the concept link say the
   opposite of the mention; a consumer that groups statements by concept cannot see the polarity.
7. **R7.3 and quoted literals.** UI labels, JSON member names and quoted meanings ("auto hold", `{token, record,
   meta?}`) contain overloaded words but cannot be rewritten without falsifying the quote. I never rewrote inside
   quotes or tuples; the link carries the disambiguation.
8. **R7.3 when the candidate is not substitutable.** A `may_mean` candidate of another kind (an operation for the
   noun "transfer", an actor for the status "401") cannot replace the word in the sentence. The rule assumes
   candidates are drop-in names.
9. **Mentions that are a part / step / value / performer of a term** ("AuthRule check", "the handler of X",
   "activity cell", "filter expression") all end as `related`; this was by far the most frequent non-exact case
   and the label says nothing about which relation holds.
10. **Implementation identifiers tagged by the normalizer** (Math.round, checkRateLimit, batchMessages ...) had to
    get a `new:` id because every term entry needs a concept; R7.4 would rather not link them. Their notes say
    "proposal: reject". They inflate the unmapped count.

## Repo-specific decisions (pocketbase)

- **`record` -> "auth record" (54 statements rewritten for this).** `auth:Record` is a disambiguation entry.
  In every observation except PB-024 the bare word is the record that has email / verified / password / tokenKey /
  tokens or that is looked up by email or identity, and OTP / MFA records are always written with their
  qualifier, so I judged that "the observation itself decides" (R4.5) and applied R7.3. This is one judgment
  applied per observation (reason per observation in each term note), not 54 independent ones. A mapper who reads
  R4.5 strictly ("a qualifier, an identifier, a formula") would instead produce 56 `ambiguous` links. The
  JSON member `record` in `{token, record, meta?}` (PB-035.n1) and the tuple `(collection, record, method)`
  (PB-022.n2) were not rewritten.
- **PB-024.n1 "an expired record is deleted"** rewritten to "an expired MFA record is deleted" (terminology.md section 8
  names this sentence); flagged in `ambiguities` for confirmation.
- **`password`**: OTP sense rewritten to "OTP password" (PB-003.n1/n5, PB-006.n10, PB-007.n1, PB-010.n3/n4); record
  sense rewritten to "record password" (PB-012.n3 "random password", PB-027.n6, PB-035.n4); "the record's password"
  kept (possessive of the name); the submitted password of password login is `ambiguous` (PB-014.n3, PB-016.n7).
- **`duration`, `expiry`**: PB-008.n2 -> "OTP expiry", "OTP duration setting"; PB-030.n2 -> "token duration";
  PB-033.n5 -> "token expiry"; PB-033.n3 "the old token's own expiry" kept (already qualified); the effective
  durations in PB-033.n4 and PB-034.n7 are `ambiguous`.
- **`rule`**: PB-019.n3 "a nil rule" -> "a nil AuthRule"; PB-036.n1 "rules labelled" -> "rate limit rules labelled".
- **`MFA`** bare: not mapped to the listed alias target MFAEnabled when it means the protocol (7 x `unmapped`);
  "MFA is (NOT) enabled", "MFA disabled", "without MFA" are the setting. PB-010.n3 "401 (MFA second factor
  required)" is mapped as one mention to `mfa:MFARequired`.
- **`generic 400`** in PB-007.n1 mapped to `otp:InvalidOrExpiredOTP` by the quoted message, against the listed alias.
- **`token`** bare stays on `auth:RecordToken` (listed alias) in all 16 cases; no rewrite to "auth token".
- **`correct OTP` / `correctly presented OTP`** (PB-010, PB-012): `subtype` of `otp:OTP` in two observations with two
  wordings; by the section 7 flag rule this should become a term (e.g. the OTP after a successful code match).
- **`client`** follows the listed alias to `auth:Caller` in all four mentions although the definition fits badly
  (see glossary problems); `related` would have been the more cautious label.
- **Endpoint paths** ("POST /api/collections/{collection}/request-otp", ".../impersonate/{id}") were added as `exact`
  mentions of RequestOTP / Impersonate (the path contains the name and is the definition).
- **Not linked**: enumerations "(password, OTP, OAuth2)", status codes without a term (400, 403, 404, 500, 200),
  numbers that are values of constants (10, 5, 180, 71, 15 s) unless the normalizer had tagged the phrase, verbs.

## Glossary problems (also in mapping_report.json)

- `pocketbase:auth:Record`: the bare word is tagged 57 times in the statements, almost always for the auth record; following R4.5/R7.3 literally forced a rewrite of 'record' to 'auth record' in 54 statements. In these observations OTP and MFA records are always qualified, so the bare word is in practice not ambiguous except in PB-024 ('an expired record is deleted') (sids: PB-002.n2, PB-002.n3, PB-002.n4, PB-002.n5, PB-002.n6, PB-002.n7, PB-003.n1, PB-003.n2, PB-003.n3, PB-003.n4, PB-003.n5, PB-003.n6, PB-004.n1, PB-004.n2, PB-004.n3, PB-004.n4, PB-004.n5, PB-012.n1, PB-012.n2, PB-012.n3, PB-012.n4, PB-012.n5, PB-012.n6, PB-012.n7, PB-013.n1, PB-013.n2, PB-013.n3, PB-013.n4, PB-015.n1, PB-015.n2, PB-016.n5, PB-016.n7, PB-018.n2, PB-019.n3, PB-020.n2, PB-022.n1, PB-022.n2, PB-022.n3, PB-022.n4, PB-023.n1, PB-024.n1, PB-025.n1, PB-025.n2, PB-027.n2, PB-027.n4, PB-028.n2, PB-028.n3, PB-029.n2, PB-029.n3, PB-029.n4, PB-029.n5, PB-032.n1, PB-032.n5, PB-033.n3, PB-035.n1)
- `pocketbase:mfa:MFAEnabled`: bare 'MFA' is listed as alias of the SETTING, but 7 mentions use MFA for the protocol that is skipped / applied / triggered / completed / pending (PB-012, 025, 026, 032, 034); following the alias would be a wrong link (R7.1), so they are `unmapped` as new:pocketbase:mfa:MFA; a term for the MFA protocol is missing although the context description names it (sids: PB-012.n1, PB-025.n2, PB-025.n3, PB-025.n5, PB-026.n5, PB-032.n7, PB-034.n9)
- `pocketbase:auth:GenericAuthFailure`: alias 'generic 400' also describes otp:InvalidOrExpiredOTP (whose definition starts 'Generic 400 for every OTP-specific failure'); PB-007 says 'the same generic 400 "Invalid or expired OTP"', where the alias points to the wrong term; R4.2 does not catch it because the two terms are in different contexts (sids: PB-007.n1)
- `pocketbase:auth:Caller`: alias 'client' (called weakly supported by the glossary itself): the definition is 'the principal a request is authenticated as', the mentions are the HTTP client that receives a response (PB-005), may see internal reasons (PB-007), has an IP and User-Agent (PB-028) or holds an expired token and is therefore a guest (PB-031); substitution into the definition fails for PB-031 (sids: PB-005.n3, PB-007.n4, PB-028.n1, PB-031.n7)
- `pocketbase:auth:Superuser`: alias 'superuser token' makes a token an alias of an actor; PB-021.n3 asks whether already-issued superuser TOKENS are IP-checked, PB-032.n3 speaks of a superuser token used on another collection; both are about the token (sids: PB-019.n3, PB-021.n3, PB-032.n3)
- `pocketbase:auth:Refreshable`: alias 'refreshable token' makes a token an alias of a claim (attribute); there is a term NonRefreshableToken but no RefreshableToken (sids: PB-033.n5)
- `pocketbase:otp:OTPExpired`: alias 'non-expired OTP' is the negation of the term; 9 mentions (the issuance cap counts NON-expired OTPs) link to OTPExpired (sids: PB-003.n1, PB-003.n2, PB-003.n3, PB-003.n4, PB-004.n1, PB-004.n2, PB-004.n3, PB-004.n4, PB-004.n5)
- `pocketbase:auth:Verified`: alias 'unverified' is the negation of the term; 9 mentions (sids: PB-012.n1, PB-012.n2, PB-012.n3, PB-012.n4, PB-012.n7, PB-013.n1, PB-013.n2, PB-013.n3, PB-013.n4)
- `pocketbase:otp:OTPAttempt`: too narrow for the statements: defined as a request that REACHES the limiter, but PB-009 says 'attempts that fail earlier are not counted' and 'each attempt reaching the check is counted', i.e. uses attempt for any auth-with-otp request; PB-009.n5 was mapped `related` (sids: PB-009.n1, PB-009.n2, PB-009.n3, PB-009.n4, PB-009.n5, PB-009.n6, PB-009.n7)
- `pocketbase:auth:AuthAlert`: kind setting, but aliases 'login alert' / 'new-device login alert' and most mentions denote the alert itself (evaluated, sent, failing, triggered); 'the alert', 'alert email', `authAlert` could only be `related`; a term for the alert (event) is missing (sids: PB-028.n10, PB-028.n2, PB-028.n5, PB-028.n6, PB-028.n7, PB-028.n8, PB-028.n9, PB-032.n7, PB-034.n9)
- `pocketbase:auth:AuthOrigin`: alias 'fingerprint' merges the fingerprint computed for the current client with the origin stored on the record; PB-028.n2 compares the two ('the fingerprint is new for the record AND the record already has at least one stored origin') (sids: PB-028.n1, PB-028.n2)
- `pocketbase:auth:Status401`: may_mean candidate for 'no/invalid token' is the ACTOR auth:Guest; a status code cannot be mapped to an actor, so PB-031.n7, PB-032.n2, PB-034.n2 stay `ambiguous` although the statements themselves select the sense; an outcome term 'unauthenticated 401' is missing (sids: PB-031.n7, PB-032.n2, PB-034.n2)
- `pocketbase:auth:Password`: no candidate for the password SUBMITTED to password login (cf. auth:Identity for the submitted identity); 'the password is wrong' (PB-014, PB-016) is neither the record password nor the OTP code (sids: PB-014.n3, PB-016.n7)
- `pocketbase:auth:Duration`: all candidates are settings / parameters; the EFFECTIVE lifetime of an issued token ('the duration of the auth token for the target record falls back to ...', 'a fresh full duration') has no term (section 8: setting vs effective value) (sids: PB-033.n4, PB-034.n7)
- `pocketbase:auth:PasswordAuthEnabled`: its alias 'password auth disabled' and auth:AuthWithPassword's alias 'password auth' overlap: 'password auth is disabled/enabled for the collection' matches both terms (same context, so R4.2 is only formally satisfied because the surfaces differ by one word) (sids: PB-014.n1, PB-014.n3)
- `pocketbase:auth:RecordToken`: bare 'token' is an alias of the general term while the glossary note says most uses mean the auth token; 19 mentions (16 bare 'token', plus 'raw token', 'stateless JWTs', 'very long-lived tokens') were linked to RecordToken as listed (never wrong, since AuthToken is a subtype, but weaker than the statements: refresh, impersonate and the 200 response all concern auth tokens) (sids: PB-013.n2, PB-013.n6, PB-013.n7, PB-020.n2, PB-022.n1, PB-029.n1, PB-029.n3, PB-029.n4, PB-031.n4, PB-031.n6, PB-032.n2, PB-032.n3, PB-032.n4, PB-032.n5, PB-032.n8, PB-032.n9, PB-034.n13, PB-034.n2, PB-035.n1)
- `pocketbase:otp:AuthWithOTP`: alias 'OTP login' makes the login-as-event an alias of the endpoint; 13 mentions ('WHEN a correct OTP is presented in an OTP login', 'OTP-login does not reset the password') (sids: PB-012.n1, PB-012.n2, PB-012.n3, PB-012.n4, PB-012.n5, PB-012.n7, PB-013.n1, PB-013.n2, PB-013.n3, PB-013.n4, PB-013.n5, PB-027.n6, PB-027.n7)
- `pocketbase:auth:CredentialCheck`: alias 'first-factor authentication' overlaps mfa:MFAFirstStep's alias 'first factor'; and auth:Authentication (whole login) is used by PB-023 for what the MFASecondStep definition calls a credential check, so 'authentication' in PB-023.n1 is `ambiguous` despite matching an approved name (sids: PB-022.n1, PB-022.n2, PB-022.n3, PB-022.n4, PB-023.n1)
- `(missing) rule`: bare 'rule' / 'rules' is overloaded (AuthRule, MFA rule, rate limit rule) with no disambiguation entry; met in PB-019.n3 ('a nil rule') and PB-036.n1 ('rules labelled ...') (sids: PB-019.n3, PB-036.n1)
- `(missing) credential`: 'credential(s)' occurs in PB-016, PB-018, PB-024 and in three glossary definitions but is not a term (sids: PB-016.n6, PB-018.n4, PB-018.n5, PB-024.n4)
- `(missing) signing key`: 'the key' a token is signed with (tokenKey + token secret) is used by PB-013 and PB-029 and by the TokenKey / TokenSecret definitions ('part of the signing key') but is not a term (sids: PB-013.n7, PB-029.n2)
- `pocketbase:auth:AuthResponse`: kind operation (the shared step); 'the successful auth response MUST include ...' and 'refuse the auth response with 403' are about the response as a result; mapped `exact` by name with a kind-mismatch note; the checks inside the step (AuthRule check, SuperuserIPs check, MFA check, 'AuthRule gate', 'MFA gate') have no terms (sids: PB-018.n1, PB-018.n2, PB-018.n3, PB-018.n4, PB-018.n5, PB-021.n1, PB-032.n6, PB-035.n3, PB-035.n4)
- `pocketbase:auth:AuthRuleNil`: conflicting term: PB-018.n2 and PB-019.n4 carry reading A, PB-019.n3 reading B; the statements are individually clear, so the R7.2 flag is satisfied by naming the reading, but two statements of one observation now link the same concept with opposite content (sids: PB-018.n2, PB-019.n3, PB-019.n4)

## Rewritten statements

- PB-002.n2
  - before: WHEN request-otp is called, IF no record matches the submitted email, the endpoint MUST answer 200 with a freshly generated random otpId.
  - after: WHEN request-otp is called, IF no auth record matches the submitted email, the endpoint MUST answer 200 with a freshly generated random otpId.
- PB-002.n3
  - before: WHEN request-otp is called, IF no record matches the submitted email, the endpoint MUST NOT create an OTP.
  - after: WHEN request-otp is called, IF no auth record matches the submitted email, the endpoint MUST NOT create an OTP.
- PB-002.n4
  - before: WHEN request-otp is called, IF no record matches the submitted email, the endpoint MUST NOT send an email.
  - after: WHEN request-otp is called, IF no auth record matches the submitted email, the endpoint MUST NOT send an email.
- PB-002.n5
  - before: WHEN request-otp is called, IF no record matches the submitted email, the System MUST trigger the OnRecordRequestOTPRequest hook (with a nil record).
  - after: WHEN request-otp is called, IF no auth record matches the submitted email, the System MUST trigger the OnRecordRequestOTPRequest hook (with a nil auth record).
- PB-002.n6
  - before: WHEN request-otp is called, IF no record matches the submitted email, the handler IS OBSERVED TO return an error internally AFTER the handler writes the 200.
  - after: WHEN request-otp is called, IF no auth record matches the submitted email, the handler IS OBSERVED TO return an error internally AFTER the handler writes the 200.
- PB-002.n7
  - before: WHEN request-otp is called, IF no record matches the submitted email, the logging/hook-visible outcome IS OBSERVED TO differ from the wire outcome.
  - after: WHEN request-otp is called, IF no auth record matches the submitted email, the logging/hook-visible outcome IS OBSERVED TO differ from the wire outcome.
- PB-003.n1
  - before: WHEN request-otp is called for an existing record, IF fewer than 10 non-expired OTPs exist, request-otp MUST create a new OTP record linked to the existing record and the collection of the existing record, with a random numeric password of the collection's configured OTP length.
  - after: WHEN request-otp is called for an existing auth record, IF fewer than 10 non-expired OTPs exist, request-otp MUST create a new OTP record linked to the existing auth record and the collection of the existing auth record, with a random numeric OTP password of the collection's configured OTP length.
- PB-003.n2
  - before: WHEN request-otp is called for an existing record, IF fewer than 10 non-expired OTPs exist, request-otp MUST respond 200 {otpId}.
  - after: WHEN request-otp is called for an existing auth record, IF fewer than 10 non-expired OTPs exist, request-otp MUST respond 200 {otpId}.
- PB-003.n3
  - before: WHEN request-otp is called for an existing record, IF fewer than 10 non-expired OTPs exist, request-otp MUST EVENTUALLY send the code by email.
  - after: WHEN request-otp is called for an existing auth record, IF fewer than 10 non-expired OTPs exist, request-otp MUST EVENTUALLY send the code by email.
- PB-003.n4
  - before: WHEN request-otp is called for an existing record, IF fewer than 10 non-expired OTPs exist, the response MUST NOT await the sending of the code by email.
  - after: WHEN request-otp is called for an existing auth record, IF fewer than 10 non-expired OTPs exist, the response MUST NOT await the sending of the code by email.
- PB-003.n5
  - before: WHEN request-otp is called for an existing record, the password IS OBSERVED TO be generated BEFORE the hook runs.
  - after: WHEN request-otp is called for an existing auth record, the OTP password IS OBSERVED TO be generated BEFORE the hook runs.
- PB-003.n6
  - before: WHEN request-otp is called for an existing record, a hook CAN replace event.Password.
  - after: WHEN request-otp is called for an existing auth record, a hook CAN replace event.Password.
- PB-004.n1
  - before: WHEN request-otp is called, IF the record already has 10 or more non-expired OTPs (code condition: running count of non-expired > 9), request-otp MUST NOT create a new OTP, UNLESS the app runs in dev mode.
  - after: WHEN request-otp is called, IF the auth record already has 10 or more non-expired OTPs (code condition: running count of non-expired > 9), request-otp MUST NOT create a new OTP, UNLESS the app runs in dev mode.
- PB-004.n2
  - before: WHEN request-otp is called, IF the record already has 10 or more non-expired OTPs (code condition: running count of non-expired > 9), request-otp MUST NOT send an email, UNLESS the app runs in dev mode.
  - after: WHEN request-otp is called, IF the auth record already has 10 or more non-expired OTPs (code condition: running count of non-expired > 9), request-otp MUST NOT send an email, UNLESS the app runs in dev mode.
- PB-004.n3
  - before: WHEN request-otp is called, IF the record already has 10 or more non-expired OTPs (code condition: running count of non-expired > 9), request-otp MUST respond 200 with the id of the most recently issued existing OTP, UNLESS the app runs in dev mode.
  - after: WHEN request-otp is called, IF the auth record already has 10 or more non-expired OTPs (code condition: running count of non-expired > 9), request-otp MUST respond 200 with the id of the most recently issued existing OTP, UNLESS the app runs in dev mode.
- PB-004.n4
  - before: WHEN request-otp is called, IF the record already has 10 or more non-expired OTPs (code condition: running count of non-expired > 9), request-otp MUST log a warning, UNLESS the app runs in dev mode.
  - after: WHEN request-otp is called, IF the auth record already has 10 or more non-expired OTPs (code condition: running count of non-expired > 9), request-otp MUST log a warning, UNLESS the app runs in dev mode.
- PB-004.n5
  - before: WHEN request-otp is called, IF the record has EXACTLY 9 non-expired existing OTPs, the System IS OBSERVED TO create a 10th OTP.
  - after: WHEN request-otp is called, IF the auth record has EXACTLY 9 non-expired existing OTPs, the System IS OBSERVED TO create a 10th OTP.
- PB-006.n10
  - before: auth-with-otp IS OBSERVED TO limit the submitted password to 71 characters.
  - after: auth-with-otp IS OBSERVED TO limit the submitted OTP password to 71 characters.
- PB-007.n1
  - before: auth-with-otp MUST answer EACH OTP-specific failure (unknown otpId, OTP belonging to a different collection than the one in the path, expired OTP, OTP whose auth record no longer exists, wrong password) with the same generic 400 "Invalid or expired OTP".
  - after: auth-with-otp MUST answer EACH OTP-specific failure (unknown otpId, OTP belonging to a different collection than the one in the path, expired OTP, OTP whose auth record no longer exists, wrong OTP password) with the same generic 400 "Invalid or expired OTP".
- PB-008.n2
  - before: The System IS OBSERVED TO evaluate expiry at use time against the collection's current duration setting (not a value stored on the OTP).
  - after: The System IS OBSERVED TO evaluate OTP expiry at use time against the collection's current OTP duration setting (not a value stored on the OTP).
- PB-010.n3
  - before: The System MUST delete the OTP record as soon as the password matches, EVEN IF the response is 401 (MFA second factor required).
  - after: The System MUST delete the OTP record as soon as the OTP password matches, EVEN IF the response is 401 (MFA second factor required).
- PB-010.n4
  - before: The System IS OBSERVED TO delete the OTP record as soon as the password matches, EVEN IF the collection AuthRule subsequently rejects the login with 403.
  - after: The System IS OBSERVED TO delete the OTP record as soon as the OTP password matches, EVEN IF the collection AuthRule subsequently rejects the login with 403.
- PB-012.n1
  - before: WHEN a correct OTP is presented in an OTP login, IF the record is unverified AND the OTP's sentTo is non-empty AND the OTP's sentTo equals the record's current email, the System MUST mark the record verified, EVEN IF the login does not then complete (e.g. MFA still pending).
  - after: WHEN a correct OTP is presented in an OTP login, IF the auth record is unverified AND the OTP's sentTo is non-empty AND the OTP's sentTo equals the auth record's current email, the System MUST mark the auth record verified, EVEN IF the login does not then complete (e.g. MFA still pending).
- PB-012.n2
  - before: WHEN a correct OTP is presented in an OTP login, IF the record is unverified AND the OTP's sentTo is non-empty AND the OTP's sentTo equals the record's current email, the System MUST mark the record verified BEFORE the login completes.
  - after: WHEN a correct OTP is presented in an OTP login, IF the auth record is unverified AND the OTP's sentTo is non-empty AND the OTP's sentTo equals the auth record's current email, the System MUST mark the auth record verified BEFORE the login completes.
- PB-012.n3
  - before: WHILE MFA is NOT enabled on the collection, WHEN a correct OTP is presented in an OTP login, IF the record is unverified AND the OTP's sentTo is non-empty AND the OTP's sentTo equals the record's current email, the System MUST replace the record's password with a random password.
  - after: WHILE MFA is NOT enabled on the collection, WHEN a correct OTP is presented in an OTP login, IF the auth record is unverified AND the OTP's sentTo is non-empty AND the OTP's sentTo equals the auth record's current email, the System MUST replace the auth record's password with a random record password.
- PB-012.n4
  - before: WHEN a correct OTP is presented in an OTP login, IF the OTP's sentTo is empty OR the OTP's sentTo differs from the record's email, the record MUST stay unverified.
  - after: WHEN a correct OTP is presented in an OTP login, IF the OTP's sentTo is empty OR the OTP's sentTo differs from the auth record's email, the auth record MUST stay unverified.
- PB-012.n5
  - before: WHEN a correct OTP is presented in an OTP login, IF the OTP's sentTo is empty OR the OTP's sentTo differs from the record's email, the System MUST NOT change anything else.
  - after: WHEN a correct OTP is presented in an OTP login, IF the OTP's sentTo is empty OR the OTP's sentTo differs from the auth record's email, the System MUST NOT change anything else.
- PB-012.n6
  - before: IF saving the update of the record fails, the System MUST only log the failure.
  - after: IF saving the update of the auth record fails, the System MUST only log the failure.
- PB-012.n7
  - before: WHILE MFA is enabled on the collection, WHEN a correct OTP is presented in an OTP login, IF the record is unverified AND the OTP's sentTo is non-empty AND the OTP's sentTo equals the record's current email, the System IS OBSERVED TO keep the record's password.
  - after: WHILE MFA is enabled on the collection, WHEN a correct OTP is presented in an OTP login, IF the auth record is unverified AND the OTP's sentTo is non-empty AND the OTP's sentTo equals the auth record's current email, the System IS OBSERVED TO keep the auth record's password.
- PB-013.n1
  - before: WHILE the collection is without MFA, WHEN an OTP login upgrades an unverified record, the random password reset MUST rotate the record's tokenKey.
  - after: WHILE the collection is without MFA, WHEN an OTP login upgrades an unverified auth record, the random password reset MUST rotate the auth record's tokenKey.
- PB-013.n2
  - before: WHILE the collection is without MFA, WHEN an OTP login upgrades an unverified record, the rotation of the record's tokenKey MUST invalidate EACH previously issued token for the record.
  - after: WHILE the collection is without MFA, WHEN an OTP login upgrades an unverified auth record, the rotation of the auth record's tokenKey MUST invalidate EACH previously issued token for the auth record.
- PB-013.n3
  - before: WHILE the collection is without MFA, WHEN an OTP login upgrades an unverified record, the rotation of the record's tokenKey MUST delete ALL remaining OTPs of the record.
  - after: WHILE the collection is without MFA, WHEN an OTP login upgrades an unverified auth record, the rotation of the auth record's tokenKey MUST delete ALL remaining OTPs of the auth record.
- PB-013.n4
  - before: WHILE the collection is without MFA, WHEN an OTP login upgrades an unverified record, the verified upgrade MUST delete ALL OAuth2 external-auth links of the record.
  - after: WHILE the collection is without MFA, WHEN an OTP login upgrades an unverified auth record, the verified upgrade MUST delete ALL OAuth2 external-auth links of the auth record.
- PB-015.n1
  - before: WHEN no record matches the identity, auth-with-password MUST perform a dummy password hash comparison against an arbitrary existing record of the collection, UNLESS the collection has no records at all.
  - after: WHEN no auth record matches the identity, auth-with-password MUST perform a dummy password hash comparison against an arbitrary existing auth record of the collection, UNLESS the collection has no auth records at all.
- PB-015.n2
  - before: WHEN no record matches the identity, auth-with-password MUST perform the dummy password hash comparison BEFORE auth-with-password returns the generic failure, UNLESS the collection has no records at all.
  - after: WHEN no auth record matches the identity, auth-with-password MUST perform the dummy password hash comparison BEFORE auth-with-password returns the generic failure, UNLESS the collection has no auth records at all.
- PB-016.n5
  - before: IF identityField is not given, the first field that yields a record MUST win.
  - after: IF identityField is not given, the first field that yields an auth record MUST win.
- PB-016.n7
  - before: IF a record matches by an earlier field AND the password is wrong, the System IS OBSERVED NOT TO try later fields.
  - after: IF an auth record matches by an earlier field AND the password is wrong, the System IS OBSERVED NOT TO try later fields.
- PB-018.n2
  - before: WHEN the shared gate evaluates the collection's AuthRule against the authenticating record, the shared gate MUST decide BY CASE: CASE nil AuthRule => disallows authentication altogether; CASE empty string => allows any record; OTHERWISE => the record must satisfy the filter expression.
  - after: WHEN the shared gate evaluates the collection's AuthRule against the authenticating record, the shared gate MUST decide BY CASE: CASE nil AuthRule => disallows authentication altogether; CASE empty string => allows any auth record; OTHERWISE => the auth record must satisfy the filter expression.
- PB-019.n3
  - before: A request carrying a superuser token CAN authenticate (or impersonate) a record that the AuthRule - even a nil rule - would otherwise reject.
  - after: A request carrying a superuser token CAN authenticate (or impersonate) an auth record that the AuthRule - even a nil AuthRule - would otherwise reject.
- PB-020.n2
  - before: WHEN auth-with-password is called with a valid Authorization token of a different record/collection, auth-with-password MUST succeed (200) and return the token and record of the newly authenticated identity.
  - after: WHEN auth-with-password is called with a valid Authorization token of a different auth record/collection, auth-with-password MUST succeed (200) and return the token and auth record of the newly authenticated identity.
- PB-022.n1
  - before: WHILE the collection has MFA enabled, WHEN a first-factor authentication without an mfaId succeeds, IF the auth method name is non-empty AND the MFA rule (if any) matches the record, the System MUST NOT return a token.
  - after: WHILE the collection has MFA enabled, WHEN a first-factor authentication without an mfaId succeeds, IF the auth method name is non-empty AND the MFA rule (if any) matches the auth record, the System MUST NOT return a token.
- PB-022.n2
  - before: WHILE the collection has MFA enabled, WHEN a first-factor authentication without an mfaId succeeds, IF the auth method name is non-empty AND the MFA rule (if any) matches the record, the System MUST create an MFA record (collection, record, method).
  - after: WHILE the collection has MFA enabled, WHEN a first-factor authentication without an mfaId succeeds, IF the auth method name is non-empty AND the MFA rule (if any) matches the auth record, the System MUST create an MFA record (collection, record, method).
- PB-022.n3
  - before: WHILE the collection has MFA enabled, WHEN a first-factor authentication without an mfaId succeeds, IF the auth method name is non-empty AND the MFA rule (if any) matches the record, the System MUST respond 401 with body {mfaId}.
  - after: WHILE the collection has MFA enabled, WHEN a first-factor authentication without an mfaId succeeds, IF the auth method name is non-empty AND the MFA rule (if any) matches the auth record, the System MUST respond 401 with body {mfaId}.
- PB-022.n4
  - before: WHILE the collection has MFA enabled, WHEN a first-factor authentication without an mfaId succeeds, IF the auth method name is non-empty AND the MFA rule (if any) matches the record, the System MUST return an internal ErrMFA.
  - after: WHILE the collection has MFA enabled, WHEN a first-factor authentication without an mfaId succeeds, IF the auth method name is non-empty AND the MFA rule (if any) matches the auth record, the System MUST return an internal ErrMFA.
- PB-023.n1
  - before: WHEN a later successful authentication supplies the mfaId, the System MUST complete login ONLY IF the MFA record exists AND the MFA record is not older than the collection's MFA duration AND the MFA record belongs to the same record and collection AND the MFA record was created by a DIFFERENT auth method than the current auth method.
  - after: WHEN a later successful authentication supplies the mfaId, the System MUST complete login ONLY IF the MFA record exists AND the MFA record is not older than the collection's MFA duration AND the MFA record belongs to the same auth record and collection AND the MFA record was created by a DIFFERENT auth method than the current auth method.
- PB-024.n1
  - before: WHEN an MFA failure occurs, the System MUST respond BY CASE: CASE unknown or expired mfaId => 400 "Invalid or expired MFA session." and an expired record is deleted; CASE mfaId of another record/collection => 400 "Invalid MFA session." and that MFA record is left intact; CASE same method as the first step => 400 "A different authentication method is required." and the MFA record is kept.
  - after: WHEN an MFA failure occurs, the System MUST respond BY CASE: CASE unknown or expired mfaId => 400 "Invalid or expired MFA session." and an expired MFA record is deleted; CASE mfaId of another auth record/collection => 400 "Invalid MFA session." and that MFA record is left intact; CASE same method as the first step => 400 "A different authentication method is required." and the MFA record is kept.
- PB-025.n1
  - before: The System MUST decide MFA applicability PER record and PER request.
  - after: The System MUST decide MFA applicability PER auth record and PER request.
- PB-025.n2
  - before: IF the collection has MFA disabled OR the auth method name is empty (auth-refresh, impersonate, custom calls) OR a non-empty MFA rule does not match the record in the current request context, the System MUST skip MFA.
  - after: IF the collection has MFA disabled OR the auth method name is empty (auth-refresh, impersonate, custom calls) OR a non-empty MFA rule does not match the auth record in the current request context, the System MUST skip MFA.
- PB-027.n2
  - before: WHEN a record's password hash changes, the System IS OBSERVED TO delete ALL MFA records of the record.
  - after: WHEN an auth record's password hash changes, the System IS OBSERVED TO delete ALL MFA records of the auth record.
- PB-027.n4
  - before: IN checkMFA, it is NOT GUARANTEED THAT a cap exists on how many pending MFA records one record may accumulate.
  - after: IN checkMFA, it is NOT GUARANTEED THAT a cap exists on how many pending MFA records one auth record may accumulate.
- PB-027.n6
  - before: WHILE MFA is enabled, OTP-login IS OBSERVED NOT TO reset the password.
  - after: WHILE MFA is enabled, OTP-login IS OBSERVED NOT TO reset the record password.
- PB-028.n2
  - before: WHILE AuthAlert is enabled, WHEN a login with a non-empty auth method completes, the System MUST send an alert email ONLY IF the fingerprint is new for the record AND the record already has AT LEAST one stored origin (i.e. not the first login) AND the record has an email.
  - after: WHILE AuthAlert is enabled, WHEN a login with a non-empty auth method completes, the System MUST send an alert email ONLY IF the fingerprint is new for the auth record AND the auth record already has AT LEAST one stored origin (i.e. not the first login) AND the auth record has an email.
- PB-028.n3
  - before: The System MUST keep AT MOST 5 origins PER record.
  - after: The System MUST keep AT MOST 5 origins PER auth record.
- PB-029.n2
  - before: Verification IS OBSERVED TO recompute the key (record.tokenKey + the per-collection, per-token-type secret) from the current record.
  - after: Verification IS OBSERVED TO recompute the key (record.tokenKey + the per-collection, per-token-type secret) from the current auth record.
- PB-029.n3
  - before: WHEN the record's tokenKey is rotated, the System IS OBSERVED TO invalidate EACH outstanding token of EACH type for the record.
  - after: WHEN the auth record's tokenKey is rotated, the System IS OBSERVED TO invalidate EACH outstanding token of EACH type for the auth record.
- PB-029.n4
  - before: WHEN a collection's token secret is rotated, the System IS OBSERVED TO invalidate the tokens of the type of the rotated token secret for ALL records.
  - after: WHEN a collection's token secret is rotated, the System IS OBSERVED TO invalidate the tokens of the type of the rotated token secret for ALL auth records.
- PB-029.n5
  - before: WHEN the record's password or email changes, the System IS OBSERVED TO automatically regenerate the tokenKey, UNLESS the tokenKey was already changed in the same save.
  - after: WHEN the auth record's password or email changes, the System IS OBSERVED TO automatically regenerate the tokenKey, UNLESS the tokenKey was already changed in the same save.
- PB-030.n2
  - before: The System IS OBSERVED TO require EACH duration to be [[between 10 seconds and 94670856 seconds (~3 years)]].
  - after: The System IS OBSERVED TO require EACH token duration to be [[between 10 seconds and 94670856 seconds (~3 years)]].
- PB-032.n1
  - before: auth-refresh MUST require a valid auth token whose record belongs to the collection in the path.
  - after: auth-refresh MUST require a valid auth token whose auth record belongs to the collection in the path.
- PB-032.n5
  - before: WHEN auth-refresh succeeds, IF the token is a non-refreshable (static/impersonation) token, auth-refresh MUST return the token unchanged together with up-to-date record data.
  - after: WHEN auth-refresh succeeds, IF the token is a non-refreshable (static/impersonation) token, auth-refresh MUST return the token unchanged together with up-to-date auth record data.
- PB-033.n3
  - before: An old token IS OBSERVED TO [[appear to remain valid]] UNTIL the old token's own expiry or UNTIL the record's tokenKey / collection secret changes.
  - after: An old token IS OBSERVED TO [[appear to remain valid]] UNTIL the old token's own expiry or UNTIL the auth record's tokenKey / collection secret changes.
- PB-033.n5
  - before: A refreshable token CAN be extended indefinitely by refreshing before expiry.
  - after: A refreshable token CAN be extended indefinitely by refreshing before token expiry.
- PB-035.n4
  - before: The successful auth response MUST NEVER include hidden fields such as tokenKey and password.
  - after: The successful auth response MUST NEVER include hidden fields such as tokenKey and record password.
- PB-036.n1
  - before: WHILE rate limits are enabled in settings, the System MUST match EACH auth endpoint against rules labelled '<collectionName>:<action>' and '*:<action>', UNLESS the request is superuser-authenticated OR the client IP is in the excluded list.
  - after: WHILE rate limits are enabled in settings, the System MUST match EACH auth endpoint against rate limit rules labelled '<collectionName>:<action>' and '*:<action>', UNLESS the request is superuser-authenticated OR the client IP is in the excluded list.

## Proposals for unmapped concepts (section 10)

| proposed_id | surfaces | sids | candidate definition / nearest terms |
|---|---|---|---|
| `new:pocketbase:auth:AlertFailure` | alert failure | PB-028.n5 | kind: outcome; a failure of the alert, including a 15 s send-wait timeout; it is only logged (PB-028) |
| `new:pocketbase:auth:App` | app | PB-004.n1, PB-004.n2, PB-004.n3, PB-004.n4 | kind: entity; the running application, which can run in dev mode (PB-004) |
| `new:pocketbase:auth:AuthRequiredEndpoint` | endpoints that require auth | PB-031.n3 | kind: operation; an endpoint that requires auth and rejects guest requests (PB-031) |
| `new:pocketbase:auth:AuthResponseMeta` | meta | PB-035.n1, PB-035.n2 | kind: attribute; the optional member meta of the 200 auth response (PB-035) |
| `new:pocketbase:auth:BearerPrefix` | 'Bearer ' prefix | PB-031.n5 | kind: none (implementation identifier or generic technical word, not a domain concept, R7.4); kept only because the normalizer tagged it; proposal: reject. the 'Bearer ' prefix of the Authorization header (PB-031) |
| `new:pocketbase:auth:CollectionValidation` | Collection validation | PB-017.n7 | kind: operation; validation of a collection's configuration (PB-017) |
| `new:pocketbase:auth:CollectionValidator` | validator | PB-006.n1, PB-006.n12, PB-006.n2, PB-006.n3, PB-006.n4, PB-006.n5, PB-006.n6 | kind: actor; the collection configuration validator that applies the OTP constraints (PB-006); probably the performer of new:pocketbase:auth:CollectionValidation, no source links them |
| `new:pocketbase:auth:Credential` | credential, credentials | PB-016.n6, PB-018.n4, PB-018.n5, PB-024.n4 | kind: entity; what is presented to authenticate (password, OTP, OAuth2) (PB-016, PB-018, PB-024); auth:CredentialCheck is its verification |
| `new:pocketbase:auth:CredentialEndpoint` | credential endpoints | PB-036.n2 | kind: operation; one of the three credential endpoints (password, OAuth2, OTP) that share the action tag auth (PB-036); superclass of auth:AuthWithPassword, auth:AuthWithOAuth2, otp:AuthWithOTP |
| `new:pocketbase:auth:CustomCode` | Custom code | PB-023.n5 | kind: actor; code outside the built-in auth methods that can pass arbitrary method names (PB-023) |
| `new:pocketbase:auth:DebugConfiguration` | debug configuration | PB-007.n4 | kind: setting; a debug configuration in which internal failure reasons might surface to clients; existence unknown (PB-007) |
| `new:pocketbase:auth:Device` | device | PB-028.n8 | kind: entity; the client device behind a fingerprint ('the same device') (PB-028 uncertainty); auth:AuthOrigin is its fingerprint, not the device |
| `new:pocketbase:auth:DummyPasswordHashComparison` | dummy password hash comparison | PB-015.n1, PB-015.n2 | kind: operation; a password hash comparison against an arbitrary existing record, done when no record matches the identity (PB-015) |
| `new:pocketbase:auth:EmailMessage` | email, send an email | PB-002.n4, PB-003.n3, PB-003.n4, PB-004.n2 | kind: entity; an email message sent by the system (PB-002, PB-004); not auth:Email, which is the address attribute |
| `new:pocketbase:auth:EmailVisibility` | emailVisibility flag | PB-035.n3 | kind: attribute; the record's emailVisibility flag (PB-035) |
| `new:pocketbase:auth:Expand` | expand | PB-035.n7 | kind: operation; the expansion of a relation in the auth response (PB-035) |
| `new:pocketbase:auth:ExpandFailure` | expand failure | PB-035.n7 | kind: outcome; a failure of an expand, which is only logged (PB-035) |
| `new:pocketbase:auth:ExpandQueryParameter` | ?expand query parameter | PB-035.n6 | kind: attribute; the ?expand query parameter (PB-035) |
| `new:pocketbase:auth:Field` | field, fields | PB-016.n1, PB-016.n5, PB-016.n7, PB-035.n5 | kind: attribute; a field of a record / collection (PB-016, PB-035); auth:IdentityField and auth:HiddenField are narrower |
| `new:pocketbase:auth:IdentityCaseSensitivity` | case sensitivity | PB-017.n1 | kind: attribute; whether the identity match distinguishes case; follows the collation of the unique index (PB-017) |
| `new:pocketbase:auth:IdentityLookup` | lookup | PB-017.n5 | kind: operation; the search for a record by identity (PB-017); possibly the same as new:pocketbase:auth:IdentityMatch |
| `new:pocketbase:auth:IdentityMatch` | identity match | PB-017.n1, PB-017.n3 | kind: operation; the comparison of the submitted identity with stored values (PB-017) |
| `new:pocketbase:auth:ImpersonateForm` | form | PB-034.n11 | kind: entity; the input form of the impersonate endpoint (PB-034) |
| `new:pocketbase:auth:IndexCollation` | collation | PB-017.n1 | kind: attribute; the collation of the identity field's single-column unique index (PB-017) |
| `new:pocketbase:auth:LogoutEndpoint` | logout endpoint | PB-033.n2 | kind: operation; an endpoint to log out; none is guaranteed to exist (PB-033) |
| `new:pocketbase:auth:MissingIndexError` | missing-index error | PB-017.n6 | kind: outcome; the error raised when the identity field has no single-column unique index; surfaces as a 500 (PB-017) |
| `new:pocketbase:auth:NocaseCollation` | NOCASE collation | PB-017.n2, PB-017.n3 | kind: state; a NOCASE collation of the unique index, making the identity match case-insensitive (PB-017) |
| `new:pocketbase:auth:OriginalRequest` | ORIGINAL request | PB-019.n1, PB-019.n2 | kind: entity; the ORIGINAL request, whose auth context is used for the AuthRule check (PB-019) |
| `new:pocketbase:auth:PublicEndpoint` | public endpoint | PB-031.n7 | kind: operation; an endpoint that does not require auth (PB-031) |
| `new:pocketbase:auth:QueryParameter` | query parameter | PB-023.n2 | kind: none (implementation identifier or generic technical word, not a domain concept, R7.4); kept only because the normalizer tagged it; proposal: reject. a query parameter of the request (PB-023) |
| `new:pocketbase:auth:Relation` | Relations | PB-035.n6 | kind: entity; a relation of a record that may be expanded (PB-035) |
| `new:pocketbase:auth:RequestBody` | request body | PB-001.n3, PB-023.n2 | kind: none (implementation identifier or generic technical word, not a domain concept, R7.4); kept only because the normalizer tagged it; proposal: reject. the body of the request (PB-001, PB-023) |
| `new:pocketbase:auth:RequestCredential` | request credentials | PB-031.n4 | kind: entity; a token accepted as the credential of a request; only tokens of type 'auth' (PB-031) |
| `new:pocketbase:auth:RuleEngine` | rule engine | PB-019.n2 | kind: actor; the component that evaluates rules such as the AuthRule and short-circuits to allowed for superusers (PB-019) |
| `new:pocketbase:auth:SigningKey` | key | PB-013.n7, PB-029.n2 | kind: attribute; 'the new key' the 200 response's token is signed with; either the signing key (tokenKey + secret) or the rotated auth:TokenKey itself; PB-013 does not say |
| `new:pocketbase:auth:SingleColumnUniqueIndex` | single-column unique index | PB-017.n1, PB-017.n2, PB-017.n3, PB-017.n4, PB-017.n5, PB-017.n6, PB-017.n7 | kind: entity; a unique index on exactly the identity field (PB-017) |
| `new:pocketbase:auth:TokenStore` | token store | PB-033.n2 | kind: entity; a server-side store of tokens; none is guaranteed to exist (PB-033) |
| `new:pocketbase:auth:TokenType` | token type | PB-030.n1 | kind: attribute; the type of a token: auth, file, verification, passwordReset, emailChange (PB-030) |
| `new:pocketbase:auth:TokenVerification` | Verification | PB-029.n2 | kind: operation; verification of a token, which recomputes the signing key from the current record (PB-029) |
| `new:pocketbase:auth:UserAgent` | User-Agent | PB-028.n1 | kind: attribute; the User-Agent of the client, truncated to 200 chars in the fingerprint (PB-028) |
| `new:pocketbase:mfa:CheckMFA` | checkMFA | PB-027.n4 | kind: none (implementation identifier or generic technical word, not a domain concept, R7.4); kept only because the normalizer tagged it; proposal: reject. function checkMFA (PB-027) |
| `new:pocketbase:mfa:MFA` | MFA | PB-012.n1, PB-025.n2, PB-025.n3, PB-025.n5, PB-026.n5, PB-032.n7, PB-034.n9 | kind: operation; multi-factor authentication as the two-step protocol that is skipped / applied / triggered / completed (PB-012, PB-025, PB-026, PB-032, PB-034); the glossary lists bare 'MFA' as alias of the SETTING mfa:MFAEnabled, which does not fit these mentions (R7.1) |
| `new:pocketbase:mfa:MFAApplicability` | MFA applicability | PB-025.n1 | kind: state; whether MFA applies to a record in a request (PB-025) |
| `new:pocketbase:mfa:MFACheck` | MFA checks | PB-021.n2 | kind: operation; the MFA check in the login flow, performed after the SuperuserIPs check (PB-021); a step of auth:AuthResponse |
| `new:pocketbase:mfa:MFAFailure` | MFA failure, MFA failure responses | PB-024.n1, PB-024.n4 | kind: outcome; a failure of the MFA session check in the second step (PB-024); superclass of mfa:InvalidOrExpiredMFASession, mfa:InvalidMFASession, mfa:DifferentMethodRequired |
| `new:pocketbase:mfa:MFAFailureMessage` | MFA failure messages | PB-024.n3 | kind: attribute; the message of an MFA failure response; the messages are distinguishable (PB-024) |
| `new:pocketbase:mfa:MFAGate` | MFA gate | PB-028.n9 | kind: operation; the point in the login flow where MFA is decided; the alert is evaluated after it (PB-028); possibly the same as new:pocketbase:mfa:MFACheck |
| `new:pocketbase:mfa:MFARuleHelper` | helper | PB-025.n6 | kind: none (implementation identifier or generic technical word, not a domain concept, R7.4); kept only because the normalizer tagged it; proposal: reject. the helper function whose comment says rule errors default to 'MFA wanted' (PB-025) |
| `new:pocketbase:mfa:RequestContext` | request context | PB-025.n2, PB-025.n4 | kind: entity; the context of the current request, which the MFA rule may reference (PB-025) |
| `new:pocketbase:mfa:SaferDefault` | safer default | PB-025.n7 | kind: none (quoted code-comment phrase, not a domain concept, R7.4); kept only because the normalizer tagged it; proposal: reject. what happens when evaluating the MFA rule errors (PB-025) |
| `new:pocketbase:otp:DoubleRedemptionWindow` | window | PB-011.n4, PB-011.n5 | kind: quantity; 'the window' in which two simultaneous requests could both redeem one OTP (PB-011); NOT otp:OTPAttemptWindow (the limiter's 180 s window) |
| `new:pocketbase:otp:InternalFailureReason` | distinct internal reasons | PB-007.n3, PB-007.n4 | kind: outcome; the distinct internal reason of an OTP-specific failure, attached as raw error for logs (PB-007) |
| `new:pocketbase:otp:LoggingHookVisibleOutcome` | logging/hook-visible outcome | PB-002.n7 | kind: outcome; the outcome of a request as seen by logging and hooks (an internal error) (PB-002) |
| `new:pocketbase:otp:OTPAttemptBudget` | budgets | PB-009.n7 | kind: quantity; the allowance of attempts for one key; attempts from different IPs get separate budgets (PB-009) |
| `new:pocketbase:otp:OTPAttemptCounter` | counter | PB-009.n3, PB-009.n4 | kind: quantity; the counter of auth-with-otp attempts, keyed by the auth record and shared by its OTPs (PB-009) |
| `new:pocketbase:otp:OTPConfigurationConstraint` | OTP configuration constraints | PB-006.n1 | kind: permission; the validation constraints on the OTP settings, applied only if OTP is enabled (PB-006) |
| `new:pocketbase:otp:OTPDeleteResult` | delete result | PB-011.n2 | kind: outcome; the result of deleting the OTP in the handler, which is only logged (PB-011) |
| `new:pocketbase:otp:OTPEmail` | background OTP email | PB-005.n1, PB-005.n2, PB-005.n3 | kind: entity; the email carrying the OTP code, sent in the background after the response (PB-005) |
| `new:pocketbase:otp:RawError` | raw errors | PB-007.n3 | kind: none (implementation identifier or generic technical word, not a domain concept, R7.4); kept only because the normalizer tagged it; proposal: reject. a raw error attached for logs (PB-007) |
| `new:pocketbase:otp:RecipientAddress` | recipient address | PB-005.n4 | kind: attribute; the address the OTP email was sent to, written into sentTo after a successful send (PB-005) |
| `new:pocketbase:otp:SQLiteWriteSerialization` | SQLite write serialization | PB-011.n4, PB-011.n5 | kind: none (implementation identifier or generic technical word, not a domain concept, R7.4); kept only because the normalizer tagged it; proposal: reject. SQLite's serialization of writes (PB-011) |
| `new:pocketbase:otp:SubmittedEmail` | submitted email | PB-002.n2, PB-002.n3, PB-002.n4, PB-002.n5, PB-002.n6, PB-002.n7 | kind: attribute; the email address submitted to request-otp, which may match no record (PB-002); not auth:Email, which is the auth record's own address |
| `new:pocketbase:otp:WireOutcome` | wire outcome | PB-002.n7 | kind: outcome; the outcome of a request as seen in the HTTP response (200) (PB-002) |
| `new:pocketbase:ratelimit:AuthEndpoint` | auth endpoint | PB-036.n1 | kind: operation; an endpoint of the auth API that rate-limit rules are matched against (PB-036) |
| `new:pocketbase:ratelimit:CheckRateLimit` | checkRateLimit | PB-009.n8 | kind: none (implementation identifier or generic technical word, not a domain concept, R7.4); kept only because the normalizer tagged it; proposal: reject. function checkRateLimit, called directly by the hard-coded check (PB-009) |
| `new:pocketbase:ratelimit:CollectionRateLimitBinding` | collection rate-limit binding | PB-036.n6 | kind: attribute; a binding of an endpoint to collection rate-limit labels; impersonate has none (PB-036) |
| `new:pocketbase:ratelimit:RateLimitCounter` | Counters | PB-036.n7, PB-036.n8 | kind: quantity; the in-memory, per-process, fixed-window counters of the rate limits, keyed by client IP (PB-036); related by PB-036 to PB-009, sameness with new:pocketbase:otp:OTPAttemptCounter not stated |

## Flag table: `related` mappings (each needs a human look)

| surface | concept | sids | note |
|---|---|---|---|
| `email` | `pocketbase:auth:Email` | PB-002.n1 | 'an email' here is an arbitrary address that may belong to no record; the term is the auth record's own email |
| `handler` | `pocketbase:otp:RequestOTP` | PB-002.n6 | the request handler of request-otp; the term is the endpoint as an operation; no term for the handler |
| `event.Password` | `pocketbase:otp:OTPCode` | PB-003.n6 | `event.Password` is the hook-event field that carries the generated OTP code and can be replaced by a hook; not a listed surface |
| `OTP` | `pocketbase:otp:OTPEnabled` | PB-006.n7 | 'the default of OTP ... EQUALS disabled' is about the setting otp:OTPEnabled; the surface 'OTP' is the name of the entity otp:OTP, which does not fit (R7.1) |
| `71-character limit` | `pocketbase:otp:OTPCodeMaxSubmitLength` | PB-006.n12 | the mention names the constant by its value ('71-character limit'); not a listed surface of 'OTP code max submitted length'; proposal: add alias |
| `OTP-specific failure` | `pocketbase:otp:InvalidOrExpiredOTP` | PB-007.n1, PB-007.n2 | the failure cause class (unknown otpId, other collection, expired, record missing, wrong code); the term is the 400 outcome that answers it |
| `auth-with-otp attempts` | `pocketbase:otp:OTPAttempt` | PB-009.n5 | these attempts 'fail earlier' and are NOT counted, so they fall outside the term's definition (requests that reach the attempt limiter); the statement uses 'attempt' more broadly; see glossary_problems |
| `check` | `pocketbase:otp:OTPAttemptLimiter` | PB-009.n6, PB-009.n11 | '(hard-coded) check' is an unlisted paraphrase of 'hard-coded OTP attempt limiter' (R7 rule 2: not an alias); PB-009 is the term's evidence; proposal: add alias |
| `hard-coded check` | `pocketbase:otp:OTPAttemptLimiter` | PB-009.n8, PB-009.n9, PB-009.n10 | '(hard-coded) check' is an unlisted paraphrase of 'hard-coded OTP attempt limiter' (R7 rule 2: not an alias); PB-009 is the term's evidence; proposal: add alias |
| `403` | `pocketbase:auth:AuthRuleRejection` | PB-010.n4 | 'rejects the login with 403': the 403 of an AuthRule rejection; the status code alone is not a surface of the term |
| `handler` | `pocketbase:otp:AuthWithOTP` | PB-011.n1, PB-011.n2 | the request handler of auth-with-otp; the term is the endpoint as an operation; no term for the handler |
| `double redemption` | `pocketbase:otp:OTPConsumption` | PB-011.n3 | 'redemption' is a listed alias; 'double redemption' is two successful redemptions of the same OTP, i.e. a failure of single use, not the consumption event |
| `per-record 5-attempt limiter` | `pocketbase:otp:OTPAttemptLimiter` | PB-011.n4, PB-011.n5 | bare 'limiter' is a surface of the disambiguation entry ratelimit:RateLimit; candidate selected by 'per-record 5-attempt'; text not rewritten: inserting the term name would duplicate 'attempt' and the qualifiers already disambiguate; PB-011 does not cite PB-009 |
| `email` | `pocketbase:auth:Email` | PB-016.n4 | 'not syntactically an email': an email address as a string format, not the auth record's attribute |
| `filter expression` | `pocketbase:auth:AuthRule` | PB-018.n2 | a non-empty value of the setting, which the record must satisfy; the definition lists '<filter expression>' as a value |
| `403 "The request doesn't satisfy the collection requirements to authenticate."` | `pocketbase:auth:AuthRuleRejection` | PB-018.n3 | the quoted message is the term's definition, but neither the status nor the message is a listed surface; proposal: add alias |
| `AuthRule check` | `pocketbase:auth:AuthRule` | PB-019.n1 | the evaluation of the setting, a step of auth:AuthResponse; no term for the check itself |
| `auth context` | `pocketbase:auth:Caller` | PB-019.n1 | the Caller definition is 'the ORIGINAL request's auth context', but 'auth context' is not a listed surface; proposal: add alias |
| `IPs` | `pocketbase:auth:SuperuserIPs` | PB-021.n1 | '(individual IPs or subnets)' are the entries of the SuperuserIPs list, not the request's client IP (auth:ClientIP, whose alias 'IP' matches the word) |
| `SuperuserIPs check` | `pocketbase:auth:SuperuserIPs` | PB-021.n2 | the check of the client IP against the setting, a step of auth:AuthResponse; no term for the check itself |
| `later successful authentication supplies the mfaId` | `pocketbase:mfa:MFASecondStep` | PB-023.n1 | the clause paraphrases the term definition ('a later successful credential check supplying an mfaId') without using a listed surface |
| `A different authentication method is required.` | `pocketbase:mfa:DifferentMethodRequired` | PB-024.n1 | the quoted message is in the term definition but is not a listed surface (name: 'Different method required'); proposal: add alias |
| `MFA configuration invariant` | `pocketbase:mfa:MinAuthMethodsForMFA` | PB-026.n4 | the validation rule of which the term is the constant (at least 2 of the 3 built-in auth methods) |
| `purge expired MFA records hourly` | `pocketbase:mfa:MFACleanup` | PB-027.n3 | the clause paraphrases the term definition ('hourly purge of expired MFA sessions') without using the name 'MFA cleanup' |
| `alert email` | `pocketbase:auth:AuthAlert` | PB-028.n2 | the email sent when the setting is enabled; the term definition mentions 'an alert email' but the term is the setting |
| `15 s send-wait timeout` | `pocketbase:auth:AuthAlertSendWait` | PB-028.n5, PB-028.n6 | the mention names the constant by its value ('15 s send-wait timeout'); not a listed surface of 'Auth alert send wait'; proposal: add alias |
| `alert` | `pocketbase:auth:AuthAlert` | PB-028.n5, PB-028.n6, PB-028.n8, PB-028.n9, PB-028.n10 | 'the alert' is the alert that is evaluated/sent, the term is the collection SETTING that enables it; kinds differ (2.1(2)) |
| `authAlert` | `pocketbase:auth:AuthAlert` | PB-028.n7 | the function `authAlert` that evaluates and sends the alert; the term is the setting; under R4.2 normalization 'authAlert' does not equal the name 'Auth alert' |
| `mail wait` | `pocketbase:auth:AuthAlertSendWait` | PB-028.n7, PB-028.n8 | the wait for the alert mail itself; the term is the constant that bounds it (15 s) |
| `secret` | `pocketbase:auth:TokenSecret` | PB-030.n3 | bare 'secret' is not a listed surface and PB-030 has no fuller form; the term cites PB-030 and has the same bounds (30..255 characters); proposal: add alias |
| `guest-level results` | `pocketbase:auth:Guest` | PB-031.n7 | the result a guest request gets from an endpoint; no outcome term |
| `impersonation` | `pocketbase:auth:ImpersonationToken` | PB-032.n5 | 'non-refreshable (static/impersonation) token': the glossary notes that whether static = impersonation is not stated; discontinuous 'impersonation ... token' |
| `AuthRule gate` | `pocketbase:auth:AuthResponse` | PB-032.n6 | 'AuthRule gate' is not a listed surface; 'shared gate' (alias of AuthResponse) is what PB-018 calls the gate that evaluates the AuthRule; PB-032 does not link the two |
| `collection-level ~3y maximum` | `pocketbase:auth:TokenDuration` | PB-034.n12 | the mention is the upper bound (max 94670856 s, ~3y) of the collection's duration settings, not the setting |
| `record` | `pocketbase:auth:AuthRecord` | PB-035.n1 | JSON member name `record` of the 200 response body {token, record, meta?}; a literal, not rewritten |
| `authenticated record` | `pocketbase:auth:AuthenticatingRecord` | PB-035.n3, PB-035.n5 | 'authenticated record' (after success) is not a listed surface of 'Authenticating record' (the record a request is TRYING to authenticate as); no source links the two; proposal: alias or own term |
| `password-reset` | `pocketbase:otp:RandomPasswordReset` | PB-037.n3 | 'verified-upgrade/password-reset side effect': the password reset that accompanies the verified upgrade; 'password-reset' alone is not a listed surface (alias: 'random-password reset') |

## Flag table: `subtype` mappings

| surface | concept | sids | note |
|---|---|---|---|
| `path collection` | `pocketbase:auth:Collection` | PB-001.n1, PB-001.n3 | narrowing: 'the path collection', the collection named in the request path (which may be missing or not an auth collection) |
| `OnRecordRequestOTPRequest hook` | `pocketbase:auth:Hook` | PB-002.n5 | narrowing: the named hook OnRecordRequestOTPRequest |
| `mailer hook` | `pocketbase:auth:Hook` | PB-005.n5 | narrowing: 'a mailer hook', a hook on mail sending that can suppress the send |
| `correctly presented OTP` | `pocketbase:otp:OTP` | PB-010.n1, PB-010.n2 | narrowing: 'a correctly presented OTP', an OTP presented with the matching code |
| `correct OTP` | `pocketbase:otp:OTP` | PB-012.n1, PB-012.n2, PB-012.n3, PB-012.n4, PB-012.n5, PB-012.n7 | narrowing: 'a correct OTP', an OTP presented with the matching code |
| `email field` | `pocketbase:auth:IdentityField` | PB-016.n4 | narrowing: 'the email field', the identity field named 'email' |
| `built-in auth methods` | `pocketbase:auth:AuthMethod` | PB-026.n1 | narrowing: 'the 3 built-in auth methods (password, OAuth2, OTP)' |
| `non-superuser collection` | `pocketbase:auth:AuthCollection` | PB-032.n3 | narrowing: 'a non-superuser collection', an auth collection other than the superusers collection |
| `old token` | `pocketbase:auth:AuthToken` | PB-033.n3 | narrowing: 'an old token', the auth token that was presented to a refresh (PB-033 'previous auth token') |
| `refreshed token` | `pocketbase:auth:AuthToken` | PB-033.n4 | narrowing: 'a refreshed token', the auth token issued by auth-refresh |

## Flag table: `ambiguous` mappings

| surface | concept | sids | note |
|---|---|---|---|
| `password` | `pocketbase:auth:Password` | PB-014.n3, PB-016.n7 | bare 'password' in password login: the OTP sense is excluded by auth-with-password, but the mention is the SUBMITTED value that is compared with the record password, and the glossary has no term for it (cf. auth:Identity for the submitted identity); candidates: pocketbase:auth:RecordPassword |
| `authentication` | `pocketbase:auth:Authentication` | PB-023.n1 | the word equals the name of auth:Authentication (the whole login flow), but 'a later successful authentication supplies the mfaId' is what the glossary's MFASecondStep definition calls a successful CREDENTIAL CHECK; candidates: pocketbase:auth:Authentication, pocketbase:auth:CredentialCheck; PB-023 does not distinguish |
| `MFA step` | `pocketbase:mfa:MFASecondStep` | PB-024.n2 | 'the MFA step' is neither 'MFA first step' nor 'MFA second step'; the MFA record is deleted on success, which fits the second step, but PB-024 says only 'the current step'; candidates: pocketbase:mfa:MFASecondStep, pocketbase:mfa:MFAFirstStep |
| `user` | `pocketbase:auth:User` | PB-026.n4, PB-026.n5 | term status is ambiguous (undetermined): the person, an auth record, or a non-superuser caller; candidates pocketbase:auth:AuthRecord, pocketbase:auth:RegularRecord |
| `401` | `pocketbase:auth:Status401` | PB-031.n7 | bare '401'; the sense 'no/invalid token on an endpoint that requires auth' is selected by 'a client with an expired token ... rather than a 401', but the glossary's candidate for that sense is the ACTOR auth:Guest, not an outcome, so no candidate can be linked; candidates listed: pocketbase:mfa:MFARequired (excluded), pocketbase:auth:Guest |
| `401` | `pocketbase:auth:Status401` | PB-032.n2 | bare '401'; the sense 'no/invalid token on an endpoint that requires auth' is selected by 'the request has no/invalid token', but the glossary's candidate for that sense is the ACTOR auth:Guest, not an outcome, so no candidate can be linked; candidates listed: pocketbase:mfa:MFARequired (excluded), pocketbase:auth:Guest |
| `fresh full duration` | `pocketbase:auth:Duration` | PB-033.n4 | bare 'duration' of a refreshed token; candidates: pocketbase:auth:AuthTokenDuration, pocketbase:auth:TokenDuration; PB-033 does not say which setting gives the 'full duration' |
| `401` | `pocketbase:auth:Status401` | PB-034.n2 | bare '401'; the sense 'no/invalid token on an endpoint that requires auth' is selected by 'the request has no token', but the glossary's candidate for that sense is the ACTOR auth:Guest, not an outcome, so no candidate can be linked; candidates listed: pocketbase:mfa:MFARequired (excluded), pocketbase:auth:Guest |
| `duration` | `pocketbase:auth:Duration` | PB-034.n7 | 'the duration of the auth token for the target record' is the EFFECTIVE lifetime of the issued token, not one of the settings / parameters; candidates: pocketbase:auth:ImpersonationDuration (the request parameter), pocketbase:auth:AuthTokenDuration (the fallback setting); no term for the effective value (section 8: setting vs effective value) |

## Flag table: mappings to `conflicting` terms

| surface | concept | sids | note |
|---|---|---|---|
| `nil AuthRule` | `pocketbase:auth:AuthRuleNil` | PB-018.n2 | attributive form of the name 'AuthRule nil'; conflicting term: this statement carries reading A (doc comment: disallows authentication altogether) |
| `nil AuthRule` | `pocketbase:auth:AuthRuleNil` | PB-019.n3 | 'rule' is overloaded in this repo (AuthRule, MFA rule, rate limit rule) without a disambiguation entry; selected by the antecedent 'the AuthRule' in the same clause; rewritten to 'nil AuthRule' (R7.3); conflicting term: this statement carries reading B (a superuser token is allowed) |
| `AuthRule is nil` | `pocketbase:auth:AuthRuleNil` | PB-019.n4 | predicate form of the name 'AuthRule nil'; conflicting term: this statement carries reading A (doc comment) |

## Flag table: `unmapped` mentions of kind setting / constant / state / actor / permission

| surface | concept | sids | note |
|---|---|---|---|
| `OTP configuration constraints` | `new:pocketbase:otp:OTPConfigurationConstraint` | PB-006.n1 | kind: permission; the validation constraints on the OTP settings, applied only if OTP is enabled (PB-006) |
| `validator` | `new:pocketbase:auth:CollectionValidator` | PB-006.n1, PB-006.n2, PB-006.n3, PB-006.n4, PB-006.n5, PB-006.n6, PB-006.n12 | kind: actor; the collection configuration validator that applies the OTP constraints (PB-006); probably the performer of new:pocketbase:auth:CollectionValidation, no source links them |
| `debug configuration` | `new:pocketbase:auth:DebugConfiguration` | PB-007.n4 | kind: setting; a debug configuration in which internal failure reasons might surface to clients; existence unknown (PB-007) |
| `NOCASE collation` | `new:pocketbase:auth:NocaseCollation` | PB-017.n2, PB-017.n3 | kind: state; a NOCASE collation of the unique index, making the identity match case-insensitive (PB-017) |
| `rule engine` | `new:pocketbase:auth:RuleEngine` | PB-019.n2 | kind: actor; the component that evaluates rules such as the AuthRule and short-circuits to allowed for superusers (PB-019) |
| `Custom code` | `new:pocketbase:auth:CustomCode` | PB-023.n5 | kind: actor; code outside the built-in auth methods that can pass arbitrary method names (PB-023) |
| `MFA applicability` | `new:pocketbase:mfa:MFAApplicability` | PB-025.n1 | kind: state; whether MFA applies to a record in a request (PB-025) |
