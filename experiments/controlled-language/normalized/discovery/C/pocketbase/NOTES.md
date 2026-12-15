# Normalizer C – pocketbase (discovery set, no-glossary variant)

Input: the 37 observations with `repo = pocketbase` (PB-001 .. PB-037) in `observations/_combined/discovery.jsonl`.
Rules used: `FORMAT.md`, `rules/controlled-language.md`, `rules/atomicity.md`, `rules/ambiguity.md`, `rules/NORMALIZER_GUIDE.md`.
Not read: `terminology.md`, `glossary/`, any other team's or repo's output, held-out data, evaluations.

## Counts

| | |
|---|---|
| observations | 37 |
| statements | 225 (mean 6.1 per observation, min 2, max 13) |
| concepts in `local_vocabulary.jsonl` | 224 (758 term occurrences) |
| normalizable | full 33, partial 3 (PB-011, PB-024, PB-033), none 1 (PB-037) |
| patterns | ubiquitous 61, event 45, conditional 40, state 33, ordering 12, formula 10, non-guarantee 6, open-question 6, definition 3, invariant 3, source-note 3, table 2, authorization 1; transition 0, unpatterned 0 |
| modalities | MUST 99, MUST NOT 16, OBSERVED 75, OBSERVED NOT 6, CAN 7, MAY 4, NOT GUARANTEED 6, DEFINITION 3, UNKNOWN 6, NONE 3 |
| status_basis | inherited 163, stated 34, uncertainty-default 15, unknown-obs-fact 11, voice 2 |
| statements with assumptions / ambiguities / `[[ ]]` | 63 / 73 / 8 |
| confidence | high 109, medium 116, low 0 |
| residual / dropped items | 1 / 17 (15 headings, 1 method note, 1 see-also pointer) |
| linter | 0 errors, 0 warnings; verbatim coverage mean 98 %, min 94 % |

## Judgment calls (honest count)

Self-reported total: **308** (mean 8.3 per observation, max 23 on PB-009).

| kind | count |
|---|---|
| recorded assumptions + ambiguities | 152 |
| statuses that are not `inherited` | 62 |
| residual / dropped items | 18 |
| splits, merges, WHILE-versus-IF and pattern choices that another careful person could have made differently | 76 (my estimate per observation, not mechanically counted; probably an undercount) |

Not in the count: the choice of concept ids and of which noun phrases are terms at all (224 concepts, see below). That is at
least another hundred small decisions.

About half of the statements (116 of 225) have confidence `medium`. That is the rule working as written (any assumption or
ambiguity that touches the requirement gives `medium`), but it means `medium` does not discriminate much.

## Where the rules were unclear, contradictory or did not fit

Ordered roughly by importance.

1. **Exception with weaker status than the rule (PB-009).** `atomicity.md` §5 says a general statement with a known exception
   and no `UNLESS` is an error. In PB-009 the exception ("If RealIP is empty the check is skipped") stands only in `uncertainty`
   and is inferred, while the rule is explicit/intended. Following §5, n1, n2 and n6 now carry `UNLESS RealIP is empty` inside
   a `MUST` statement, so an inferred condition sits in an explicit statement. I flagged `STATUS` on each. The rules need to say
   what to do when rule and exception have different status. The same problem in the other direction: PB-007's known exception
   (the 429 of PB-009) is stated only in `hard_to_model`, which is not a normalized field, so PB-007.n1 has no `UNLESS` and is
   too strong when read alone.

2. **Rule by omission in an intended observation (PB-036.n6, also PB-007.n2, PB-034.n9, PB-032.n7).**
   `controlled-language.md` §6.9 says "never write MUST NOT" for a rule by omission and to use `IS OBSERVED NOT TO`. With
   `intent = intended` the linter then demands a `LIMITATION:` assumption, which is false here ("Impersonate has no collection
   rate-limit binding" is not an acknowledged shortcoming). I wrote the `LIMITATION:` entry and said in it that it does not fit.
   For the other three I kept `MUST NOT` (the observation presents them as deliberate) and flagged `MODALITY` on PB-007.n2.
   The line between "the system must not do X" and "the code does not do X" is not decidable from most claims.

3. **`stated` may raise status, FORMAT.md says never upgrade (PB-005.n4, n5).** `ambiguity.md` §4 allows `status_basis = stated`
   to go "up or down" on words like "the test shows". PB-005 (inferred/observed) says in `uncertainty` that "The sentTo behavior
   ... is tested". I first wrote these two as explicit/intended with `MUST`, then reverted to inherited + `IS OBSERVED TO` +
   `STATUS` ambiguity, because FORMAT.md §5 and the task say normalizing never upgrades status. Two careful normalizers will
   differ here, and the modal keyword (MUST versus IS OBSERVED TO) differs with it.

4. **One surface, one concept (linter) versus overloaded words (§6.8 "keep two concepts").** The observations use `email`
   (address / message / channel), `password` (record's / submitted / OTP's), `code` (OTP code / the implementation),
   `counter` (PB-009 / PB-036), `expiry` (OTP / token), `duration`, `check`, `window`, `AuthAlert`/`authAlert`
   (setting / function, identical when lowercased) in two or three senses. The linter rejects two concepts for one surface, so
   the vocabulary cannot keep the senses apart. Workarounds I used, all of them unsatisfying: a longer surface including a verb
   (`send an email` -> `email-message`), a surface including the state (`AuthAlert is enabled`), changing the subject of
   PB-004.n5 from "the code" to "the System", writing "OTP duration" where the claim says "duration" (PB-006, PB-008), and
   otherwise one concept whose definition lists the senses. This is a real loss: the `terms` field asserts sameness that the
   observation does not assert.

5. **`SOURCE NOTE:` and `normalizable`.** `controlled-language.md` §6 says both escapes make the observation "at most partial";
   the guide (step 10) and the linter only demote for `UNPATTERNED:`. To stay on the safe side I used `SOURCE NOTE:` only in
   PB-037 (which is `none` anyway) and put test-coverage sentences and "a code comment says ..." into `uncertainty_notes`
   (PB-004, PB-005, PB-012, PB-034). The guide's table ("about tests, docs, naming, coverage -> SOURCE NOTE") and
   `ambiguity.md` §4 ("a caveat ... 'No test asserts timing' -> uncertainty_notes") overlap; which one applies is a coin flip.

6. **Hedges ("appears to", "appear possible") have no modal.** §6.5 prescribes an ambiguous segment, but a segment still needs a
   modal keyword around it. I wrote `IS OBSERVED TO [[appear to apply]]` (PB-009.n9, n10), `IS OBSERVED TO [[appear to remain
   valid]]` (PB-033.n3), `ARE OBSERVED TO [[appear possible]]` (PB-034.n13). "Observed to appear" is not what the source says,
   and the segment is inflected, so not strictly verbatim. An explicit keyword for a hedged reading is missing.

7. **"would" (derived prediction) -> `IS OBSERVED TO`** (PB-006.n11, PB-017.n6, PB-028.n8). The rule prescribes this with
   `epistemic = inferred` and a `MODALITY` flag. The text then says something was observed that nobody ran. Read without the
   fields, the statement is stronger than the source.

8. **Definition versus conditional for "is expired when" (PB-008.n1, PB-027.n1).** "An OTP is expired when more than ..." became
   a `definition`; "an MFA record expires when more than ..." became a `conditional` with `IS OBSERVED TO`. Both forms fit both
   sentences; the rules do not choose. A definition has modality `DEFINITION`, so the observed / intended distinction disappears
   from the text. WHEN was not usable (a standing comparison is not an event), so "when" became `IF`.

9. **WHILE versus IF.** "has OTP disabled", "password auth is disabled", "MFA enabled", "SuperuserIPs setting is non-empty",
   "NOCASE collation", "without MFA" went to WHILE; "collection is missing / not an auth collection", "the authenticating record
   is a superuser", "identityField is given" went to IF. Borderline: PB-025.n2 mixes a setting ("MFA disabled") with request
   properties in one list of conditions; I kept the list whole under IF because splitting the list is forbidden
   (list of triggers with one outcome), so a named setting sits in an IF clause. PB-026 "enabling MFA requires" (an act) became
   `WHILE MFA is enabled` (a state), recorded as `IMPLIED`.

10. **`ONLY` on a subject (PB-031.n3).** "only endpoints that require auth then reject it" asserts two things (those endpoints
    reject; no other endpoint does). One modal keyword cannot carry both; `ONLY IF` would drop the first half. Kept
    `ONLY endpoints that require auth MUST reject the request` with a `QUANTIFIER` flag.

11. **`MAY` needs an actor the observation does not name (PB-020.n1, PB-031.n5).** "Logging in while already authenticated is
    allowed" and "The 'Bearer ' prefix is optional" map to MAY, but the default subject `the System` is wrong for a permission
    given to a caller. I introduced "an already authenticated caller" and "a request" and recorded `IMPLIED`.

12. **"The conflicts field points to another observation" (PB-036).** `ambiguity.md` §5.3 prescribes `conflicts-with` to the
    observation id. The text says "Contrast with ... (PB-009)", which is a difference between two limiters, not a conflict. I
    followed the rule; the relation overstates. A "contrast / compare" pointer type is missing (`see_also` loses the content).

13. **`consequence-of` requires a derivation word in the span.** PB-016.n6 and PB-033.n3 are consequences by content but the
    source has no "so / hence". I wrote the relation and an `IMPLIED` ambiguity; strictly the test in `atomicity.md` §4 fails.

14. **Comparison across rules -> residual -> partial (PB-024).** Two words ("Unlike OTP failures") make PB-024 `partial`
    although every behavior is in a patterned statement. The `normalizable` scale is sensitive to very small leftovers.

15. **Unknown observations whose claim is phrased as a fact (PB-033).** "Refreshing does not revoke the previous auth token"
    is a flat statement, backed by "I found no ...", in an observation with `epistemic = unknown`. Forbidden transformation 3
    points to non-guarantee, §6.9 to `IS OBSERVED NOT TO`. I chose the non-guarantee and flagged `MODALITY`.
    Also: the envelope says an unknown observation records "the open question as the claim", but PB-033 and PB-037 have the
    question only in `detail`. For PB-037 I took the question from `detail.open_question` (allowed as a span source); for
    PB-033 from the `uncertainty` text. The two questions in PB-033 `detail.open_questions` are not normalized separately.

16. **Shared context cost.** PB-022 repeats a 36-word clause chain on four siblings; PB-012 a 40-word chain on four. Accepted by
    the rules, noted as data. `source_spans` for the later siblings need two disjoint spans (condition + effect).

17. **Headings.** 15 headings ("Brute-force guard on OTP verification:") were dropped. Several carry meaning that the
    statements need to stand alone (PB-006 "OTP configuration constraints", PB-012 "OTP login", PB-026 "MFA configuration
    invariants"); I used their words in the text and recorded `REFERENT`. Strictly this moves heading words into statements.

18. **Effect and parameters versus two effects.** "is only logged and does not block authentication" (PB-010, PB-028) was split
    into two statements; "succeeds (200) and returns the token and record" (PB-020) and "fail the login with 400 ... rather than
    skip MFA" (PB-025) were kept whole. The never-split rule "status code with body" and the always-split rule "different
    effects of the same trigger" both apply to such pairs.

19. **`intent = intended` forces MUST on failure modes.** PB-017.n5 "the lookup MUST error" and PB-010.n6 "MUST NOT block
    authentication" (while n1 says single-use) read oddly as obligations. The `LIMITATION` escape exists, but the observation
    does not call these limitations, so I did not use it.

20. **Terms: what is a term?** The guide excludes "generic words without a domain qualifier", but `record`, `collection`,
    `token`, `field`, `key`, `method`, `client` are generic words and at the same time this product's core entities. I included
    them. I did not make terms of quoted literals, HTTP codes, endpoint paths, or method names listed in a parenthesis
    "(password, OTP, OAuth2)". Many near-duplicates were kept apart as the guide demands (`client` / `caller`;
    `auth-method` / `method`; `auth-method-name` / `method-name`; `mfa-record` / `mfa-session`; `otp` / `otp-record`;
    `otp-code` / `random-numeric-password`; `shared-gate` / `authrule-gate`; `generic-failure` / `generic-400`;
    `token-secret` / `secret` / `collection-secret`; `client-ip` / `ip` / `realip`), each with "possibly the same as ..." in the
    definition. Expect the 224 concepts to collapse to far fewer under a glossary.
    Rule 3 (identifier from the observation becomes the slug) was applied with identifiers found in `detail`
    (`collection.otp.enabled`, `collection.otp.duration`, `collection.mfa.enabled`, `ratelimits.excludedips`); it is not clear
    whether `detail` counts as "the observation gives a code identifier".

## What I could not normalize safely

- PB-024: "Unlike OTP failures" (comparison with another rule) -> `residual`.
- PB-037: the whole observation is about sources; three `SOURCE NOTE:` statements and one open question, no behavior.
- PB-011 and PB-033: the core is an open question / negative finding; the facts found while looking are statements, the core
  is `UNKNOWN:`; both `partial`.
- Hedged statements (item 6) and "would" predictions (item 7) are in patterned statements, but I do not trust the text alone
  to mean what the observation means; all are flagged `MODALITY`, confidence `medium`.
- `detail` was not normalized (`detail_normalized: false` everywhere). Content that exists only there and was left out:
  PB-001 the 400 outcome and the full check order; PB-003 OTP alphabet and length default/minimum; PB-004 the log message;
  PB-009 the full check order and the tested sequence; PB-010 "barring delete failure" and the consumed / not-consumed lists;
  PB-012 "~30 chars, tokenKey refreshed"; PB-018 the default AuthRule for a new collection; PB-022 the state machine;
  PB-027 two further invalidation triggers; PB-028 "least recently used ones popped" (differs from the claim's "oldest");
  PB-032 and PB-034 authorization matrices; PB-036 the label table.
- `hard_to_model` was not used as a source. It contains at least one behavioral fact that is nowhere else in the same
  observation (PB-007: the 429 is a deliberate exception to the uniform 400).

## Method and effort

- Each statement was written by hand while reading the observation (three Python files with hand-written statements in the
  scratch folder `/tmp/claude-1000/s/129898598010/scratchpad/norm_C_pocketbase/`: `p1.py`, `p2.py`, `p3.py`). `pattern` and
  `modality` are computed from the text with the linter's own `classify` / `modality_of`, as the rules intend.
- `terms` were attached mechanically from a hand-written vocabulary (`vocab.py`: concept, kind, definition, surfaces) by
  longest-surface-first matching on the statement text, with double-quoted literals, endpoint paths and a few single-quoted
  literals masked. I checked the result per statement and corrected false matches. This is a shortcut: it guarantees
  consistency, but a term is listed wherever its words occur, also where the word is used loosely.
- `decisions` per observation = assumptions + ambiguities + non-inherited statuses + residual + dropped (all counted
  mechanically) + my per-observation estimate of non-obvious splits / merges / clause choices.
- One pass, plus one revision (PB-005 status, a handful of wordings changed to keep overloaded words apart). No second reader.
- Rough effort: reading the rules about 20 % of the work, writing statements 55 %, vocabulary and terms 15 %, lint and notes
  10 %. The linter passed with 0 errors on the first run because pattern and modality are computed; that says little about
  whether the meaning is right.
- PB-018 is one of the worked examples in the guide and several PB statements are quoted in the rule files (PB-002, PB-004,
  PB-009, PB-011, PB-024, PB-028, PB-034). For those observations my output is not independent of the rule designer's cut.
