# Normalizer notes: team A, pocketbase, discovery set, no-glossary variant

Files: `statements.jsonl`, `observations.jsonl`, `local_vocabulary.jsonl` in this folder.
Build script and hand-written statement source: `/tmp/claude-1000/s/129898598010/scratchpad/norm_A_pocketbase/` (`data.py` = statements, `vocab.py` = vocabulary, `build.py` = assembly).

## 1. Counts

| | |
|---|---|
| observations | 37 (PB-001 .. PB-037), all with a record |
| statements | 230: 51 copied from the pilot (8 observations), 179 written here (29 observations) |
| statements per observation | mean 6.2, min 2 (PB-020), max 12 (PB-006, PB-034) |
| concepts in `local_vocabulary.jsonl` | 179 (36 pilot ids reused, 143 new); 730 term occurrences |
| linter | 0 errors, 0 warnings (`--vocab ... --subset`) |
| normalizable | full 34, partial 2 (PB-011, PB-033), none 1 (PB-037) |
| patterns | ubiquitous 61, event 49, conditional 41, state 31, ordering 13, formula 12, open-question 6, definition 4, non-guarantee 4, invariant 3, source-note 3, table 2, authorization 1, unpatterned 0 |
| modalities | MUST 103, MUST NOT 17, OBSERVED 73, OBSERVED NOT 9, CAN 7, MAY 4, NOT GUARANTEED 4, DEFINITION 4, UNKNOWN 6, NONE 3 |
| status basis | inherited 169, stated 32, uncertainty-default 20, unknown-obs-fact 7, voice 2 |
| relations | 108: refines 42, consequence-of 31, depends-on 16, alternative-of 8, part-of 5, conflicts-with 5, exception-of 1 |
| flags | 160 entries: REFERENT 56, IMPLIED 37, SYNONYM 19, MODALITY 15, QUANTIFIER 11, BOUNDARY 6, STATUS 5, SCOPE 4, UNIT 3, ELSE 2, CONFLICT 1, LIMITATION 1 |
| ambiguous segments `[[ ]]` | 6 statements (PB-006.n3, PB-026.n3, PB-030.n2, PB-030.n3, PB-033.n3, PB-034.n12) |
| residual / dropped | 0 residual, 16 dropped (14 headings, 2 method notes) |
| verbatim coverage (linter) | mean 98%, min 94% |

What these numbers do not show: verbatim coverage says a character is cited somewhere, not that the statement means the same. `pattern` and `modality` are computed from the text by `lint.classify` / `lint.modality_of`, so that linter check is trivially true. Terms were assigned by a script (longest match of my hand-written vocabulary surfaces against each statement text, quoted literals and endpoint paths masked), as in the pilot; I read the result once and fixed wrong matches, but did not check all 730 occurrences one by one.

## 2. Pilot observations (PB-002, 004, 009, 011, 018, 019, 024, 028)

Copied unchanged, with these exceptions:

- **PB-028.n8 corrected.** Pilot: `... the same device CAN trigger another alert next time.` The source says "would trigger". `ambiguity.md` section 3 maps "would" to `IS OBSERVED TO` with a `MODALITY` flag, and section 6.5 forbids rule -> possibility. Now `IS OBSERVED TO trigger`, MODALITY ambiguity, confidence medium. (The result overstates the source in the other direction: nothing was observed. See problem 4 below.)
- **Terms re-assigned by my matcher over the merged vocabulary.** Pilot concept ids are kept. One pilot term changed: PB-011.n2 lost `OTP -> pocketbase/otp` (the pilot had matched "OTP" inside "auth-with-otp handler") and gained `auth-with-otp -> pocketbase/auth-with-otp`. Other pilot statements gained terms for concepts that are new here (e.g. `collection`).
- Not corrected, although arguable: PB-002.n1, PB-009.n1, PB-009.n5, PB-009.n7, PB-009.n10, PB-019.n3, PB-019.n4, PB-024.n1, PB-028.n1, PB-028.n2 have an `ambiguities` entry and `confidence: high`. `ambiguity.md` section 1 says medium when an ambiguity "touches what the statement requires"; whether it does is a judgment the pilot made, and I left it. In my own statements an ambiguity gives medium by default, so the two parts of the file are not calibrated alike.
- PB-028.n10 (`ONLY the final MFA step CAN trigger the alert`) keeps CAN without a MODALITY flag; the source says "can".

## 3. Where the rules were unclear, contradictory or did not fit

Ordered by how much they affected the output.

1. **Rule by omission in an intended observation has no legal form (PB-036.n7).** "Impersonate has no collection rate-limit binding", intent = intended. `controlled-language.md` section 6.9: write `IS OBSERVED NOT TO`, "never write MUST NOT". The linter rejects `IS OBSERVED NOT TO` with intent = intended unless an assumption starts with `LIMITATION:`. The observation does not call it a limitation. I wrote the LIMITATION entry and said in it that it is there for the linter. The same tension, resolved the other way, sits in PB-010.n6, PB-022.n1, PB-032.n7, PB-034.n9 ("does not block", "does NOT return a token", "do not apply", "no MFA ... triggered"), which I wrote as `MUST NOT` because the source words them as behavior, not as an absence found in code. The line between "does not do X" (prohibition by intent) and "has no X" (omission) is not defined.

2. **intent = intended + epistemic = inferred gives MUST for things nobody stated (PB-010, PB-013.n2).** PB-010 is `inferred / intended`; n4 ("delete the OTP record ... EVEN IF the AuthRule subsequently rejects the login with 403") is called "inferred from statement order; no test covers it" by the observation, and still must be written `MUST`. The keyword carries intent only; a reader sees an obligation. Same for PB-017.n5 "the lookup MUST error" (from "else the lookup errors") and PB-012.n4 "the record MUST stay unverified": descriptions of what happens become obligations because the observation as a whole is "intended".

3. **Hedged statements ("appears to", "appear possible") have no form (PB-033.n3, PB-034.n12).** Section 6.5 offers the ambiguous segment for soft *bounds*; forbidden transformation 14 forbids dropping the hedge. A hedge on the verb is not a segment of a sentence. I wrote the unhedged verb and put the hedge verbatim in a parenthesised segment: `IS OBSERVED TO remain valid ([[appears to remain valid]])`, `CAN be issued ([[appear possible]])`. This is my invention, not a construct of the rules; another normalizer will use `UNPATTERNED:` or residual.

4. **"would" -> IS OBSERVED TO misstates derived predictions (PB-006.n11, PB-017.n7, PB-028.n8).** "would produce codes that can never be submitted", "would surface as a 500": untested derivations. The rule gives `IS OBSERVED TO` + MODALITY flag. Nothing was observed. The pilot log already says this (IMM-036); it recurs in 3 of 37 pocketbase observations.

5. **`SOURCE NOTE:` and `normalizable`: two rules disagree.** `controlled-language.md` section 6: both escapes "make the observation at most partial". Guide step 10: partial = residual, `UNPATTERNED:`, or core is an open question (source notes not mentioned). The linter enforces only the unpatterned case. I avoided the question: source-about-source sentences that qualify one behavior went to `uncertainty_notes` / `source_conflict` (PB-015 changelog wording, PB-034 code comment about future access, PB-016 @todo), and only PB-037, which is wholly about sources, uses `SOURCE NOTE:` (and is `none`). So the choice "side field or source note" silently decides full versus partial.

6. **`partial` for unknown observations is not defined when the claim is worded as facts (PB-033).** The observation is `unknown / unclear` but its claim asserts five things. Basis `unknown-obs-fact` turns them into `inferred` statements, which is stronger than the observation (the pilot log's doubt 4). I marked PB-033 partial ("core is an open question" + one hedge); "full" would be equally defensible under step 10.

7. **Exceptions that are the negation of the WHILE state (PB-036).** "Rate limits are skipped entirely when disabled, for superuser-authenticated requests, and for client IPs in the excluded list." `atomicity.md` section 5: an exception that only switches the rule off becomes `UNLESS` on every sibling, "no separate statement". "Disabled" is the opposite of the siblings' `WHILE rate limits are enabled`, so it cannot be an UNLESS; I gave it a statement (n6) and folded the other two into 5 siblings. The single source sentence is therefore cited 6 times and split across two mechanisms. PB-015 had the simple case (one UNLESS on two siblings, no statement for "no dummy check runs").

8. **`conflicts` that is a contrast, not a contradiction (PB-036).** "Contrast with the hard-coded OTP attempt limiter (PB-009), which appears not to honor ..." `ambiguity.md` section 5 case 3 gives `conflicts-with` (or `exception-of` if the text says "qualifies / exception"). Neither is right: the two limiters coexist. I wrote `conflicts-with PB-009` on n5 and n6 as prescribed; it overstates. A "contrast / compare" relation or `see_also` would fit. Similar: PB-027 "(compare the explicit OTP cap, PB-004)" went to `see_also`.

9. **A source voice that is "the code" (PB-015.n3, PB-025.n8, PB-032.n8).** Basis `voice` is defined for doc / test / spec (explicit, intended). "the code applies it unconditionally", "the caller turns any rule error into a 400", "is treated as non-refreshable by this code" are code voices inside the uncertainty text. I used `uncertainty-default` or `stated`, which makes them `inferred` although the researcher read them directly from code in an `explicit` observation.

10. **Conflict about a source's wording of a motivation (PB-015).** The changelog "scopes the motivation to 'when registrations are disabled'". Case 1 (different behavior -> voice statement) would need `WHILE registrations are disabled, ... MUST perform ...`, a behavior claim the changelog is not reported to make. Case 2 (loose wording the observation resolves) fits better; I used `source_conflict` and wrote no changelog statement. The rules do not say what to do when a source differs in *scope of rationale*.

11. **WHILE versus IF when one source clause mixes both kinds.** PB-021 ("the authenticating record is a superuser and the SuperuserIPs setting is non-empty"), PB-022 (MFA enabled + method name non-empty + rule matches), PB-014, PB-001: I split the clause into WHILE (setting) and IF (request data), so siblings of one observation start with different clauses and get different patterns (`state` versus `event`). PB-025.n2 joins a setting and two request properties with OR; a clause cannot be half WHILE, so all three are under IF. In PB-012/PB-013 "MFA is NOT enabled on the collection" is WHILE in one sibling and absent in the next.

12. **Triggers worded with "after" (PB-012).** "after a correct OTP, if ..." is a trigger. Writing `AFTER` turns all siblings into `ordering` statements; I wrote `WHEN a correct OTP is submitted` with an IMPLIED assumption (the verb is mine). Conversely `ONLY AFTER a successful send AND ONLY IF sentTo is still empty` (PB-005.n4) is one rule with two conditions and classifies as `ordering` by keyword. PB-033.n5 keeps "before expiry" lowercase to avoid the `ordering` class; that is a choice the rules leave open ("lowercase inside a quantity phrase is ordinary wording").

13. **"only logged" (PB-010, PB-012, PB-035; pilot PB-011, PB-028).** Three forms now coexist: pilot PB-011.n3 "log ... without acting on", pilot PB-028.n5/n6 and my PB-010.n5/n6 (log + MUST NOT fail/block, where the source names what is not done), and my PB-012.n6 / PB-035.n7 `MUST ONLY log` + QUANTIFIER flag (where the source names nothing). No rule.

14. **Definitions have no observed form and no status in the text (PB-008.n1, PB-023.n7, PB-025.n3).** `MEANS` has modality DEFINITION whatever the intent. "An OTP is expired when ..." (inferred, observed) and "An empty MFA rule means MFA for everyone" (explicit, intended) look alike. Also: predicate ("is expired when", PB-008) became a definition, the parallel event wording ("expires when", PB-027.n1) became an `event` statement; two forms for the same kind of rule in two observations.

15. **"is allowed" / "is optional" / "may" need an actor for MAY (PB-020.n1, PB-031.n5, PB-035.n6, PB-025.n4).** The sources are passive. I supplied "a request" twice (IMPLIED) and kept the passive twice. The `authorization` pattern (`allow ONLY <actor> TO`) fit PB-034.n1 well; it does not fit PB-020 ("logging in while already authenticated is allowed": no actor, no ONLY).

16. **Number ranges written `a..b` or "between a and b" (PB-006, PB-026, PB-030).** By rule an ambiguous segment + BOUNDARY, because inclusivity is not stated in the claim. In all three, `detail` gives min/max, which a reader takes as inclusive. Four segments that every reader resolves the same way; the rule produces noise here. "at least 4" (PB-006) needed a UNIT flag for the same reason.

17. **Headings.** 14 dropped as labels. Three were needed as nouns: PB-006 ("OTP configuration constraints", used in n1), PB-016 ("Identity resolution for password login", used as `IN` scope), PB-035 ("Successful auth response", used as `IN` scope and subject). `IN <heading>` is my stretch of "a named code path".

18. **Status that the uncertainty text raises (PB-005.n4/n5, PB-010.n3).** "The sentTo behavior for sent/intercepted mail is tested", "asserted by the test's event counts": basis `stated`, epistemic explicit. For PB-005 (intent = observed) I did not raise intent; "tested" is evidence of intent in the envelope's sense, but `ambiguity.md` section 4 lists "the test shows" only as an example of a stated status without saying which field it moves.

19. **`detail`-only content not carried** (by rule, `detail_normalized: false` everywhere): PB-001 third outcome (400) and the 4-step check order; PB-010 the invariant sentence and the not-consumed list; PB-022 the state machine with two transitions (so pocketbase has no `transition` statement at all, although the MFA flow is the clearest state machine in the repo); PB-024 two table rows (pilot); PB-033 second open question; PB-036 two more label forms and the `listAuthMethods` label; PB-014 the 200 / 401 outcomes. Two spans were taken from `detail` (PB-037.n4 open question; the name "signing key" in PB-029.n2 comes from a detail key and is recorded as IMPLIED).

20. **One surface, one concept breaks on overloaded words** (linter rule, pilot problem 9 confirmed): "OTP" (the one-time password versus the collection feature that is enabled/disabled; I used longer surfaces `OTP disabled`, `OTP is enabled`, `default of OTP` -> `pocketbase/otp.enabled`), "MFA" (same trick -> `pocketbase/mfa.enabled`), "the code" (OTP code in PB-003 versus program code in PB-004, PB-015, PB-032: I left "the code" in PB-003.n3 without a term), "caller" (API caller in PB-034, calling function in PB-025: one concept, two senses in the definition), "password" (record's password, OTP's submitted password), "email" (address and message, inherited from the pilot), "counter" (pilot: OTP attempt counter; PB-036 needed `rate-limit counters`), "record" inside "superuser record", "target record", "OTP record".

21. **Do-not-merge produces many near-duplicates.** 18 of the 143 new concepts say "possibly the same as ..." (otp-record / otp, token-secret / collection-secret / per-collection-per-token-type-secret, token-lifetime / token-duration, authrule-gate / shared-gate, login-alert / alert, mfa-check / mfa-gate, mfa-second-step / mfa-step, method-name / auth-method-name, old-token / auth-token, generic-400 / generic-failure, external-auth / oauth2-external-auth-link, refreshing / auth-refresh, duration-setting / otp-duration, ...). Where the id convention says to drop "instance qualifiers", I was not consistent: `previous auth token` -> `auth-token` (qualifier dropped), `old token` -> `old-token` (kept, "old" is not on the list), `refreshed token` / `refreshable token` kept.

22. **The term matcher is not the rule.** Guide step 9 asks for a term per domain noun phrase. My script tags only surfaces I listed; noun phrases I did not think of are untagged (e.g. "the endpoint", "the form", "the API", "the process", "label", "factor class", "the save"). Hyphenated compounds are not split ("guest-level", "IP-checked", "user-facing" get no term). `SOURCE NOTE:` statements get no terms.

23. **Split depth was decided case by case**, most visibly: "is required and must be between" split in two (PB-006), status code + body kept together (PB-020.n2), "No MFA and no login alert" kept together (PB-034.n9) but "does NOT return a token; creates an MFA record; responds 401" split in three (PB-022); `perform` and `perform BEFORE` as two statements (PB-015.n1/n2) but `mark verified, EVEN IF` and `mark verified BEFORE` (PB-012.n1/n2) overlapping in the same way.

24. **Repetition cost.** PB-022: a 38-word context clause in 4 statements. PB-036: a 17-word UNLESS in 5. PB-012: a 31-word trigger + condition in 4. PB-006: one REFERENT assumption repeated on 5 statements and one IMPLIED on 3, which inflates the `decisions` count (23) for what was one interpretation each.

25. **`consequence-of` needs a derivation word in the span** (atomicity section 4). PB-016.n6 restates n1 for one case without such a word; I added the relation and recorded an IMPLIED assumption. PB-027.n7 has two premises, one with "so" and one without.

## 4. What I could not normalize safely

Nothing went to `residual` and no `UNPATTERNED:` statement was needed. That is partly a result of choices that hide difficulty, so these are the places where a statement exists but I do not trust it to mean what the observation means:

- PB-033.n1, n3 and PB-034.n12: hedges and a negative finding worded as fact (problems 3, 6).
- PB-006.n11, PB-017.n7, PB-028.n8: "would" predictions as `IS OBSERVED TO` (problem 4).
- PB-010.n4, PB-013.n2, PB-017.n5: `MUST` for inferred or descriptive content (problem 2).
- PB-036.n7: `IS OBSERVED NOT TO` with a LIMITATION entry the observation does not support (problem 1).
- PB-012.n3 and n7: the conditions of "Additionally, if MFA is NOT enabled ..." are taken from `detail`, not from the claim (confidence medium).
- PB-013.n2/n3: attachment of "which (a) ..., (b) ..." (REFERENT ambiguity, not resolved).
- PB-016.n4/n5: scope of the "otherwise" branch (SCOPE ambiguity).
- PB-037: three source notes and a question; nothing controlled except the prefix.
- Lost without a trace in any field except the span: "is not a fixed rule" (PB-017), "Emergent cascade" (PB-013), "simply" / "silently" emphasis, "(i.e. ...)" glosses, "technically not required" as a judgment on a behavior (PB-012, in `uncertainty_notes`).

## 5. Judgment calls (honest count)

Self-reported `decisions` over 37 records: **351** (mean 9.5 per observation, max 23 for PB-006).
- 237 recorded mechanically: assumptions + ambiguities + non-inherited statuses + dropped items.
- 114 split / merge / WHILE-IF / pattern choices, my own count per observation after writing it (pilot records keep the pilot's count).

For the 29 observations written here: 288 decisions, 9.9 per observation, about 1.6 per statement. The recorded part is inflated by repeated identical entries (18 entries are copies of one interpretation on sibling statements) and deflated by everything that leaves no trace: the wording of each repeated context clause, the choice of subject ("the endpoint", "request-otp", "the System" are all used for the same actor across observations, following the pilot's mix), which span is cited, whether a uncertainty sentence is a statement or a note (I made about 37 statements from uncertainty text and put caveats on 18 statements), and every concept boundary in the vocabulary (143 new ids). My estimate of the points where a second careful normalizer could differ is 12 to 18 per observation.

Calibration caveat: 56 REFERENT entries (55 in my 29 observations). I flagged almost every resolved pronoun as an assumption because the rule says so; the pilot flagged 9 in 32 observations. The pilot part and my part of this file are therefore not comparable on flag counts.

## 6. Effort

One pass, one normalizer (an LLM agent), no second reading by another party. Reading the five rule files, the linter, the pilot and the 37 observations; writing 179 statements by hand observation by observation; 143 vocabulary entries; one build/lint cycle with three small fixes (a rewritten condition in PB-026.n2, two term-less statements, one uncited heading). The linter passed on the first complete run, which says the mechanical rules are easy to satisfy, not that the content is right. I did not re-read all 179 statements against their observations after writing them; a sample re-check was done only through the uncovered-text listing and the term listing.
