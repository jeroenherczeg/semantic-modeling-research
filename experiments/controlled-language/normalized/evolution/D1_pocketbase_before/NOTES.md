# D1_pocketbase_before: normalizer notes

Input: `evaluations/evolution/extractions/D1_pocketbase_before.jsonl` (10 observations, repo `pocketbase`, PB-E01 .. PB-E10).
Only this file and the frozen rules were read for step 1; the glossary and `terminology.md` were opened after the step-1
files of both of my inputs were written. Step 1 files were not changed afterwards.

## Counts

| | |
|---|---|
| observations | 10 (all `full`, no residual, nothing dropped) |
| statements | 30 (mean 3.0 per observation, min 1, max 4) |
| patterns | event 9, conditional 7, ubiquitous 5, ordering 4, state 3, invariant 2 |
| modalities | MUST 17, MUST NOT 9, OBSERVED 3, OBSERVED NOT 1 |
| status basis | inherited 30 |
| confidence (step 1) | high 24, medium 6 |
| relations | refines 7, depends-on 4, alternative-of 2, consequence-of 1 |
| statements with assumptions / ambiguities / `[[ ]]` | 11 / 7 / 0 |
| local concepts | 36 (119 term occurrences) |
| judgment calls (self-reported) | 39 (mean 3.9, max 10 on PB-E07) |
| verbatim coverage | mean 97 %, min 95 % |

## Linter

Frozen `rules/lint.py`: **44 errors, 0 warnings, none fixable in the output.** 30 x `sid must be <obs_id>.n<k>` and
14 x `relation target must be a sid or an observation id`: the linter's `SID_RE` / `OBS_RE` require digits directly after the
hyphen and reject ids such as `PB-E01`. With a scratch copy in which only these two regular expressions accept an optional `E`
(`/tmp/claude-1000/s/129898598010/scratchpad/evonorm_n2/patched/lint_idfix.py`): **0 errors, 0 warnings**.

`statements_C.jsonl` is not lintable with `lint.py` (concept id format). Checked mechanically: every C surface occurs in the C text,
every non-`new:` id exists in `glossary/discovery/pocketbase.json`, pattern and modality unchanged by the text changes.

## Step 2 (glossary `discovery-v1`, pocketbase.json sha256 `56ed0bfc...c931`)

Mapping labels, term occurrences (distinct surface/concept pairs in brackets):

| exact | alias | subtype | related | ambiguous | unmapped |
|---|---|---|---|---|---|
| 71 (17) | 19 (8) | 1 (1) | 11 (5) | 11 (3) | 5 (2) |

28 distinct glossary terms used, 2 new ids. 6 statement texts changed (original in `text_b`).
14 statements got an extra ambiguity from the mapping and went from confidence high to medium (`confidence_b`).

Text changes, all under R7.3 (no bare overloaded word once the observation selects a candidate; text uses a name or alias):

- PB-E01.n2-n4: "the record" / "no such record" -> "the auth record" / "no such auth record" (the same sentence says "an auth record").
- PB-E03.n1: "the record and the record's collection" -> "the auth record and the auth record's collection";
  "random numeric password" -> "random numeric OTP password" (alias of `otp:OTPCode`).
- PB-E03.n1-n3: "the issuance cap" -> "the OTP issuance cap" (term name; the observation points to PB-E04, whose label is the alias
  "Per-record OTP issuance cap").

### Proposals (terminology.md section 10)

| proposed id | kind | definition (from the observation only) | nearest terms and why rejected |
|---|---|---|---|
| `new:pocketbase:otp:OTPEmail` | entity | The email carrying the OTP that request-otp sends in the background; if it fails to send, the just-created OTP is deleted (PB-E03, PB-E05) | `otp:SentTo` is the address, not the message |
| `new:pocketbase:auth:ApplicationCode` | actor | Code of the application that could intervene through hooks, e.g. to create a user on the fly (PB-E02) | none. **Kind actor: needs a human decision.** |

### Must be flagged for a human (section 7)

- `ambiguous`: "record" -> `auth:Record` in PB-E04, PB-E07.n3, PB-E09, PB-E10 (the observation never says "auth record" there);
  "password" / "submitted password" -> `auth:Password` in PB-E07.n2 and PB-E10.n4; "user" -> `auth:User` (PB-E02.n3).
  A reader who knows the product would resolve all of them at once (a record that has OTPs, a `verified` state or a tokenKey is an
  auth record; the password submitted to auth-with-otp is the OTP code). I did not, because R4.5 asks that the observation itself decides.
  Note that in PB-E10.n4 both candidates of "password" are really possible in words: an OTP record also has a "password".
- `related`: "submitted email", "unknown email" -> `auth:Email`; "endpoint" -> `otp:RequestOTP` (anaphor); "OTP-specific failure" ->
  `otp:InvalidOrExpiredOTP` (causes versus outcome); "client" -> `auth:Caller`.
- "client" is a **listed alias** of `auth:Caller`, yet mapped `related`: the term is the principal a request is authenticated as
  (context auth); in PB-E05 "the client" is whoever receives the request-otp response. The mechanical rule (alias match) and R7.1
  (no wrong exact/alias) pull in different directions here.
- `subtype` that could be a term: "OnRecordRequestOTPRequest hook" -> `auth:Hook`.
- unmapped actor: `new:pocketbase:auth:ApplicationCode`.

## Rule problems

1. **Linter id format** (see above): 44 unavoidable errors.
2. **Inability of another actor.** PB-E02 "so application code cannot intervene". `CAN NOT` would compute as modality CAN,
   `MUST NOT` would put a prohibition on application code, a non-guarantee is weaker than the source. I wrote
   `IS OBSERVED NOT TO be able to intervene` with intent=intended, which the linter only allows with a `LIMITATION:` assumption;
   the observation does not call it a limitation. The language has no keyword for "cannot" as a derived inability.
3. **`MUST NEVER` forces the pattern `invariant`.** PB-E09 ("Authenticating with a valid OTP never changes ...") and PB-E10.n4 ("never included")
   are responses to one trigger, not properties across all operations, but the classifier decides by keyword.
4. **A statement with both a condition and an order.** PB-E08.n1 ("deleted after the step returns without error") is a sufficient
   condition and an order at once; it classifies as `ordering` and the conditional part is only in the wording.
5. **Indistinguishability.** PB-E01 (existing versus missing email) and PB-E06 ("the same generic 400" for five causes) are properties
   over several executions; written as a prohibition with a QUANTIFIER flag and as one statement with "the same".
6. **Overloaded words and "one surface, one concept".** "email" is an address in PB-E01.n1 / PB-E10 and a message in "sends no email";
   "password" is the OTP's in PB-E03 / E06 / E07 and the record's in PB-E10. Step 1 can tag the bare surface with one concept only,
   so the other occurrences are left untagged (PB-E01.n4, PB-E04.n2, PB-E06, PB-E07.n4) and are therefore also absent from the C mapping.
7. **Glossary alias that is a negation.** "non-expired OTPs" matches the alias `non-expired OTP` of the state `otp:OTPExpired`; label `alias`
   by rule, but the term is the opposite state.
8. **Glossary built from a later version.** `otp:OTPConsumption` ("deletion as soon as the code matches, before the outcome is known")
   and `otp:VerifiedUpgrade` contradict PB-E08 / PB-E09 of this commit; neither term was used. `otp:RequestOTP` ("or pretends to")
   and `otp:OTPIssuanceCap` fit. No statement text was adapted to a glossary definition.

## Judgment calls (main ones)

- PB-E01: general property (n1) plus three concrete means, trigger "WHEN request-otp is called" as in the guide's PB-002 example.
- PB-E02: "only when" -> `ONLY IF` with a MODALITY ambiguity; no request-otp trigger added (the claim names only the hook);
  n2/n3 condition worded "IF the email is an unknown email".
- PB-E03: "(and while the issuance cap PB-E04 is not hit)" as a second IF condition (AND), not WHILE and not UNLESS;
  "in the background" -> `EVENTUALLY` (IMPLIED assumption).
- PB-E04: the label "Per-record OTP issuance cap (skipped in dev mode)" turned into `UNLESS in dev mode` on all three siblings; the label
  stays in the source spans instead of `dropped`.
- PB-E05: "the client has already received 200" kept as an observed fact in the perfect tense, not an ordering statement.
- PB-E06: one statement for five causes with one outcome; QUANTIFIER ambiguity on whether the list is complete.
- PB-E07: the label "Brute-force guard on OTP verification" kept as subject (it is used as a noun later); verb "limit" supplied;
  window kind (fixed / sliding) and which attempts are counted flagged; "after ... and before ..." split into two ordering statements.
- PB-E08: "including when that step answered 401 with an mfaId" as a separate `EVEN IF` statement that repeats n1; "only logged" with a QUANTIFIER ambiguity.
- PB-E09: stated reason verbatim in `rationale`.
- PB-E10: MFA enabled / disabled as `WHILE`; the record-content parenthesis split into "MUST include" and "MUST NEVER include".
- Step 2: `auth-response` (inside "shared auth-response step") and `AuthRule` (inside "AuthRule check") mapped `exact` on the modifier;
  "auth-with-otp attempts" mapped through the alias "attempt" of `otp:OTPAttempt`; "token" mapped to `auth:RecordToken` (alias) and not to the
  narrower `auth:AuthToken`; "MFA" mapped to the setting `mfa:MFAEnabled` (alias) also in "because MFA is required".
