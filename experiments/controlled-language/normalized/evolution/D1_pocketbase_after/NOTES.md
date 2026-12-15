# NOTES — D1_pocketbase_after (project pocketbase, one commit)

Input: `evaluations/evolution/extractions/D1_pocketbase_after.jsonl` (12 observations, PB-E01 .. PB-E12).
Files here: `statements.jsonl`, `observations.jsonl`, `local_vocabulary.jsonl` (step 1, no glossary),
`statements_C.jsonl`, `proposals.jsonl` (step 2, glossary `discovery-v1`, pocketbase.json sha256 `56ed0bfc…c931`).

## Counts

| | |
|---|---|
| observations | 12 (`full` 9, `partial` 3: PB-E01, PB-E05, PB-E08) |
| statements | 50 (1 to 8 per observation, mean 4.17) |
| patterns | event 18, ubiquitous 10, conditional 10, ordering 5, state 3, invariant 3, open-question 1 |
| modalities | MUST 32, MUST NOT 10, OBSERVED 4, OBSERVED NOT 1, MAY 2, UNKNOWN 1 |
| status | explicit 40, inferred 9, unknown 1; basis inherited 47, uncertainty-default 2, stated 1 |
| relations | refines 11, depends-on 8, alternative-of 4, consequence-of 1 |
| statements with assumptions / ambiguities | 30 / 13 |
| confidence (step 1) | high 34, medium 16 |
| local concepts | 54, term occurrences 204 |
| residual | 2 items (PB-E05, PB-E08), dropped 0 |
| self-reported judgment calls | 80 (mean 6.7, max 13 on PB-E01) |
| verbatim coverage | mean 98 %, min 95 % |

## Linter result

- Frozen `rules/lint.py`: **74 errors, 0 warnings**: 50 × `sid must be <obs_id>.n<k>` and 24 × `relation target
  must be a sid or an observation id`. Single cause: `SID_RE` / `OBS_RE` require `[A-Z]+-\d+` and the input's ids are
  `PB-E01`. Not fixable by the normalizer (ids come from the input, the linter is frozen). As a side effect the
  sid-numbering check and the relation-target-exists check are skipped.
- With the two id regexes widened in a scratch wrapper (linter otherwise unchanged, not saved in the repo):
  **0 errors, 0 warnings**.

## Step 2 mapping (statements_C.jsonl)

201 term occurrences: **exact 113, alias 33, subtype 4, related 3, ambiguous 16, unmapped 32** (12 new ids).
33 distinct glossary terms used. 19 terminology entries added to `ambiguities` (prefix `SYNONYM: [terminology]`);
confidence after step 2: high 20, medium 30.

Text changed in 9 statements under R7.3 (bare overloaded word replaced when the observation selects a candidate;
original in `text_b`):

| sid | change | what selected the candidate |
|---|---|---|
| PB-E01.n2–n4 | `no record` -> `no auth record`; `supplies a record` -> `supplies an auth record` | "auth record" earlier in the same sentence |
| PB-E02.n3, n4 | `a record` -> `an auth record`; `existing record` -> `existing auth record` | "no auth record matches" in the same sentence |
| PB-E07.n3 | `the OTP and record` -> `the OTP and auth record` | "(auth record, client IP)" in the same observation |
| PB-E03.n1 | `random numeric password` -> `random numeric OTP password` | "a new OTP ... with a random numeric password" |
| PB-E06.n1 | `wrong password` -> `wrong OTP password` | "OTP-specific failure" |
| PB-E10.n5 | `include password` -> `include record password` | listed as a field of the returned record |

Because of the first three rows PB-E02.n3 and PB-E02.n4 have fewer term entries than in step 1 (`record` / `existing record` merged into `auth record`).

Not selected, mapped `ambiguous` (text unchanged): `record` in PB-E04, PB-E09, PB-E10 (13 occurrences ->
`pocketbase:auth:Record`; these observations never say "auth record"); `password` / `submitted password` in PB-E07
(-> `pocketbase:auth:Password`); `user` in the example of PB-E02 (-> `pocketbase:auth:User`).

Unmapped (proposal records in `proposals.jsonl`): `SubmittedEmail`, `OTPEmail` (5 observations; should become a
term), `RequestOTPHookHandler`, `OTPSendHookHandler`, `RequestOTPEventRecord`, `RecordLookupError`,
`NonDisclosureProperty`, `RecipientAddress`, `FailedSendCleanup`, `AppHandle`, `OTPDeleteNilGuard`, `EmailAddress`
(all under `new:pocketbase:otp:`). The last three are probably not domain terms.

Rows that need a human (terminology.md section 7):

| mention | mapping | why |
|---|---|---|
| `OnRecordRequestOTPRequest handler` / `handler`, `OnMailerRecordOTPSend handler` | unmapped, kind **actor** | hook handlers act (assign a record, intercept a send); the glossary has only the hook (`pocketbase:auth:Hook`) |
| `record` ×13, `password` ×2, `user` ×1 | ambiguous | bare overloaded words |
| `email` in PB-E01.n1 | related -> `pocketbase:auth:Email` | any address, not a record's stored address |
| `OTP's id` | related -> `pocketbase:otp:OTPId` | denotes the term, spelling unlisted; alias proposal |
| `OTP-specific failure` | related -> `pocketbase:otp:InvalidOrExpiredOTP` | class of causes versus the outcome |
| `issuance cap` | alias -> `pocketbase:otp:OTPIssuanceCap` | shortened name, not purely grammatical; alias proposal |
| `client` (PB-E05) | alias -> `pocketbase:auth:Caller` | listed alias, but the definition is about an authenticated principal |
| `email` as a message (PB-E01.n4, PB-E04.n2) | unmapped -> `new:…:OTPEmail` | same surface as the address sense |

Glossary definitions that do not match what this commit's observations say (the glossary was built from another
version; mapped by name, R9.6):

- `pocketbase:otp:SentTo`: "the address an OTP's email was successfully sent to"; PB-E12 says the field may hold any string.
- `pocketbase:otp:OTPConsumption` (not linked): "deletion as soon as its code matches, before the outcome is known";
  PB-E08 says the OTP is deleted after the shared auth-response step returns without error.
- `pocketbase:otp:RequestOTP` / `OTPId`: "a random fake id is returned when no record matches"; PB-E01 / PB-E02 add the hook handler that can supply a record.
- Constants `OTPIssuanceCap`, `OTPAttemptMax`, `OTPAttemptWindow` and the outcomes `InvalidOrExpiredOTP`,
  `TooManyRequests` (429), `MFARequired` (401 {mfaId}) exist as glossary terms, but numbers, status codes and quoted
  messages are not terms under guide step 9.8, so the statements carry no link to them.

## Rule problems

1. **Linter id format** (above).
2. **Statements about a change between versions.** "is no longer masked" (PB-E01), "changed from the hook event's app
   to the app captured before the hook" (PB-E05), "The nil guard around the delete was removed" (PB-E08). The
   language describes one commit; there is no slot for "differs from the previous version". The present-state part
   was carried (with an IMPLIED assumption), the comparison "equivalent unless ..." went to `residual` twice.
3. **Indistinguishability** (PB-E01, PB-E06): written as a prohibition / a single shared response with a QUANTIFIER
   flag, as controlled-language §6.2 prescribes; the pairwise structure is lost.
4. **"regardless of the outcome of X"** (PB-E09.n4) cannot be written with `EVEN IF`, which needs a condition. Kept in
   source words. "as soon as" has no keyword either.
5. **One surface, one concept per repo** (linter) versus **overloaded terms get two concepts** (controlled-language
   §6.8): `email` (address / message) and `password` (OTP / record) could not get two local concepts. One concept
   each, marked OVERLOADED in the vocabulary, SYNONYM flags on the statements.
6. **An exception that lives in another observation** (PB-E03 -> PB-E04): `UNLESS` plus a relation, but none of the
   seven relation types means "has an exception described in". `depends-on` was used.
7. **Untested clause of an intended observation** (PB-E01.n5): ambiguity.md §4 lists "untested" as a word that gives a
   clause its own status but does not say which status. Kept MUST with a STATUS question.
8. **`MUST NEVER` inside a WHILE statement** classifies as `invariant` (PB-E10.n4, n5) although the rule is scoped to a mode and a response.
9. **`hard_to_model` is outside the normalized fields.** For PB-E11 it holds a behavioral remark (ordering against a
   fast auth-with-otp call is not guaranteed) that appears nowhere in claim / uncertainty / conflicts; not normalized.
   `detail.depends_on` likewise; cross-observation relations were written only where the claim names the observation (PB-E01 -> PB-E02, PB-E03 -> PB-E04).
10. **R7.3 forces text changes** on nine statements, which makes the C text differ from the B text for a reason that
    is vocabulary, not behavior; a diff over `text` will see these as changes.
11. **A negated state is an alias of the state term** (`non-expired OTP` under `OTPExpired`): the mapping is `alias`
    although the mention denotes the complement.

## Judgment calls

- PB-E01: cut as the pilot's PB-002 (general prohibition + three means); the 500 branch as one MUST statement; the
  uncertainty sentence split into a caveat and an open question (n6), which makes the observation `partial`.
- PB-E02: "after which the request proceeds" written as a condition, not an ordering statement; MAY for the handler.
- PB-E03: `UNLESS the issuance cap is hit` on all three; "in the background" -> `EVENTUALLY` with the source words kept.
- PB-E04: heading replaced by its condition, no definition statement; `UNLESS in dev mode` (the pilot's "the app runs in dev mode" not copied).
- PB-E05: a fourth statement from the uncertainty text (which app handle is used), `uncertainty-default`.
- PB-E06: one statement for five causes; two QUANTIFIER questions.
- PB-E07: the verb "limit" added (IMPLIED); "further attempts" resolved to "beyond 5 PER 180 seconds PER (...)"; fixed or sliding window flagged; after / before split into two ordering statements.
- PB-E08: "including when" case as a refining conditional; `IS OBSERVED NOT TO apply a nil guard` from the uncertainty text (inferred / unclear).
- PB-E09: eight statements; timing, order and independence of the outcome separated, each repeating the full WHEN / IF context.
- PB-E10: WHILE for MFA enabled / disabled; `tokenKey` and `password` in separate statements.
- PB-E11: `AFTER ... ONLY IF ...` in one ordering statement; "never overwritten" as its own invariant.
- PB-E12: field and what it records in one statement; "managed programmatically or by superusers" not written as an authorization statement (would add exclusivity).
- Vocabulary: qualified OTP phrases (`correctly presented OTP`, `just-created OTP`, `valid OTP`, `correct OTP`) all use the surface `OTP`; only `non-expired OTPs`, `expired OTP`, `OTP records` got their own concepts.
- Step 2: when the bare `record` / `password` counts as "selected by the observation" (R4.5) was decided per observation by whether a qualifier stands in the same sentence or observation; another normalizer could select everywhere or nowhere.
