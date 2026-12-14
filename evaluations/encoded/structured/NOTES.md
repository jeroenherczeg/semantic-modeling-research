# Encoder notes — `structured` model, blind edit list

Encoder: independent (not the model's author). The model, guide and data under `models/structured/` were used as
found and not changed.

## 0. Files

| file | content |
|---|---|
| `edits.json` | `{eid: [native change, ...]}` for all 105 edits, as `Model.apply` takes them |
| `evolution/actual/before.json`, `evolution/pocketbase/before.json` | the two `before.jsonl` sets as loadable data files (`Model.load`) |
| `verify.py` | mechanical verification; writes `verify_report.json` |
| `verify_report.json` | per edit: status, change count, ops, diff, new `check()` findings, new free-text strings |
| `src/edits_src.py` | the hand encoding (Python dict builders, one block per eid) |
| `src/evolution_units.py` | the hand encoding of the 21 evolution observations + the builder for `before.json` |
| `src/build_edits.py` | `edits_src.py` -> `edits.json` (id spelling, ep/intent, reference repair; see 3.1) |
| `src/h.py` | dict builders (same shapes as `_dsl.py`) |

`heldout/` in this directory was not created by me and I did not touch it.

## 1. Counts

- Edits encoded: **105 / 105**. Failed: 0. Not attempted: 0.
- Native changes: **322** in total, **3.07 per edit** (median 3, min 1, max 12).
  By op: 132 `add`, 111 `modify`, 45 `observe`, 34 `remove`.
- Evolution observations encoded: 21 / 21 (actual 11 observations -> 23 units, pocketbase 10 -> 34 units).
  `check()` on both files and on `discovery.json`: no findings.
- Verification (`verify.py`): **105 / 105 ok** — for each edit a fresh `Model` in a temp dir, `load` of the base
  file, `branch`, `checkout`, every change applied, `commit`, `diff("main", branch)` non-empty. No edit raised.
- `check()` after the edit reports something new for 6 edits (all six are `add` edits that contradict existing
  units; listed in 5.2). No other edit leaves a new finding.

### Effort per edit type (native changes per edit = units touched + `observe`)

| dataset | op | edits | mean | min | max |
|---|---|---|---|---|---|
| discovery | modify | 49 | 2.88 | 1 | 12 |
| discovery | add | 38 | 3.24 | 2 | 7 |
| discovery | remove | 1 | 7 | 7 | 7 |
| evolution-actual | modify | 7 | 2.14 | 1 | 4 |
| evolution-actual | add | 5 | 3.40 | 2 | 6 |
| evolution-pocketbase | modify | 3 | 3.33 | 2 | 5 |
| evolution-pocketbase | add | 2 | 4.50 | 4 | 5 |

- 20 edits are a single change: E001 E005 E021 E024 E028 E033 E049 E064 E069 E070 E072 E081 E091 E092 E093 E095
  E098 E100 E101 E105. Twelve of them change one value in one `term`.
- The largest are behaviour changes that retract facts: E002 (12), E054 (10), E043 (9), E004 (9), E104 (7),
  E016 (7), E103 (7), E090 (7).
- 16 of the 322 changes are reference repairs after a `remove` (dropping the removed id from another unit's
  `about` / `rel` / `of`). They are in `edits.json` as ordinary `modify` changes. Without them `check()` reports
  `dangling_ref`.
- An `add` of a new observation always costs one `observe` plus 1–6 units.

## 2. Free text

Measured by `verify.py`: a string in `note`, `gloss`, effect `note`, `rel.why`, caveat `text` or a prose atom that
exists after the edit and did not exist before.

- **79 / 105 edits (75 %)** introduce at least one new free-text string.
- In **45 / 105 (43 %)** a part of the new claim exists *only* in that free text (my reading, listed below).
  In the other 34 the note restates what a typed field already holds.
- 26 edits introduce none: E005 E016 E021 E024 E026 E028 E033 E034 E035 E036 E044 E053 E056 E057 E077 E081 E088
  E090 E092 E095 E097 E098 E099 E101 E104 E105.

`label` is not counted. `scope`, effect `what` / `to`, `respond.body` values, ordering `seq` items and `actor` are
typed fields by the schema but hold free strings; they are not counted either, and several claims live there
(see 2.2).

### 2.1 Edits where part of the claim is only in free text

| eid | what went to `note` / `gloss` / prose atom |
|---|---|
| E002 | the reason stated in the claim ("so that users can reserve income they expect later") |
| E004 | the counter key (otpId, client IP) is in `scope` (a string) and `gloss` |
| E006 | "the same carryover field that means rollover overspending on an expense category" (gloss); cell name |
| E008 | "together with the original file" |
| E010 | the event's payload ("carrying the restored ids") — no payload field on `emit` |
| E011 | "lexicographic, stable" — the sort rule is a note plus two prose `seq` items |
| E012 | payload ("carrying the rejection failure"); purpose ("for auditability") |
| E013 | where it is shown ("next to the trash.days setting"); what the date means |
| E015 | "immediately", "with the same mfaId" |
| E017 | "hidden system field"; the examples of non-email values |
| E019 | "free pre-check", "any number ... over its lifetime" |
| E023 | the example ("a user it creates on the fly") |
| E025 | "undoable mutation" |
| E030 | which actions the panel lists |
| E031, E055, E069, E074, E086 | the cross-reference to an observation that only another edit introduces (ACT-E13, ACT-E16, PB-E02): a `rel` to it would dangle, so it is a note |
| E037 | the purpose ("to let clients detect a key rotation") |
| E039 | "by request validation" |
| E040 | "shown interchangeably", "on the device" |
| E041 | the hook name `OnMailerRecordOTPSend`; "failures to find or update the OTP are only logged" (also `best_effort`) |
| E042 | "on every request"; "authenticated commands (including auth-refresh) rely on ..." |
| E048 | "so the money remains assigned" |
| E050 | "rolled back", "immediately after the action completes" — no post-state convention, no rollback effect |
| E051 | "about", "at the latest" (approximate bound) |
| E054 | "the check then runs for that owner's assets" |
| E059 | that the menu shows *either* 'Enable auto hold' *or* 'Disable auto hold' (no disjunctive effect) |
| E061 | "waits for the mail server to accept it" (also `timing: sync` and an `ordering` unit with prose items) |
| E062 | "evaluated at use time against the current duration setting" (already a note in the base data) |
| E066 | "same latency envelope", the purpose (no account enumeration); `observable: ["timing"]` is not checkable |
| E067 | "increments" (a metric has no primitive; `emit("metric:...")` was invented) |
| E070 | "the user has to start again from the first step" |
| E073 | what each gauge measures (metrics have no primitive) |
| E075 | "as soon as the password has been validated ... also when MFA still requires a second factor" |
| E076 | "can stop", "poll later" |
| E079 | "never added to the automatic hold"; prose atom `'no manual hold exists for month m'` (spelling taken from ACT-006.2) |
| E080 | "kept until the trash is enabled again" |
| E082 | "once", "keeps the newly issued token", "from that moment" |
| E084 | "explicitly", and that owner restore is the *only* way (exclusivity has no form) |
| E085 | "a new auth collection" (gloss) |
| E093 | "right after every delete request", "in addition to the nightly run" |
| E100 | "callers must supply an ID" |
| E103 | "in only two ways": prose atom `'a third way for an offline external-library asset to leave the trash view'` in an `absence` |

### 2.2 Claim content held in string-valued "typed" fields or opaque calls (not counted above)

- Opaque function calls invented for this encoding: `has_prefix_ci` (E003, E042), `count_distinct` (E022),
  `parse_lines` (E030), `max_by` (E064). They parse; code cannot evaluate them.
- UI facts are `emit("ui:...")` with invented names: E013, E030, E031, E040, E047, E059, E063, E087, E096, E099.
  In E099 the four breakdown lines are four strings; which symbol each line shows is not recorded.
- E036: the whole ordering guarantee is two prose `seq` items, a `scope` string and one invented boolean.
- E096, E032, E078: response content is strings inside `respond.body`.

### 2.3 Lost or deliberately dropped

- E002: the base rule returned `true`; the new claim says nothing about a return value, so the `respond` effect
  was dropped ("facts no longer claimed -> remove").
- E020: the gloss lost "first stored budget row or first on-budget transaction" because the new claim no longer
  says it. E045, E068, E071: the gloss of `latest_allocation_month` lost "(in the active budget type, for a
  non-deleted category; negative amounts count)" for the same reason (E005 keeps it, its claim still has it).
  If these omissions were not meant as retractions, these four edits removed too much.
- E060: "mobile income balance menu" is only `via: "mobile"`; the menu name is gone.
- E050: "the hold actions" — I enforced the invariant on `call:holdForNextMonth` and
  `call:holdBudgetForNextMonth`; which calls count as hold actions is a guess.
- E090: the observation envelope of ACT-022 stays in the store (see 4, B4).

## 3. Choices where the guide was silent, ambiguous, insufficient or wrong

### 3.1 Things I had to do that the guide does not describe

- **G1 — no envelope for `add`.** Guide §6 step 4 wants an `observe` change with `sha`, `epistemic`, `intent`,
  `researcher`, `evidence`. A neutral edit carries only an id and a claim. I used `repo` from the id prefix,
  `sha: ""`, `epistemic: "explicit"`, `intent: "intended"`, `researcher: "blind-encoder"`, `evidence: []`, for all
  45 added observations. Every such unit therefore has no provenance.
- **G2 — unit ids for ACT-E01 / ACT-N54 style observations.** `schema.ID_RE` accepts only
  `<letters/digits>-<digits>.<local>`, so `ACT-E01.1` and `ACT-N54.1` are rejected (bug B1). I spelled those unit
  ids `ACTE-01.1`, `ACTN-54.1`, `PBE-02.1`, `TMPN-52.1`, `IMMN-01.1`. Observation ids in `obs`, in `rel` targets
  and in envelopes are unchanged. This affects all 21 evolution observations and all 45 added observations.
- **G3 — ep / intent.** Because of G2 the id prefix is not the observation id, `Model._inherit` finds no
  envelope, and nothing is inherited. I wrote `ep` and `intent` explicitly on every such unit.
- **G4 — dangling references after `remove`.** Guide §6 step 3 only says to remove an example or caveat that
  points *only* at a removed unit. Units that also point elsewhere keep a dead id and `check()` reports
  `dangling_ref`. I dropped the removed id from `about` / `of` / `rules` / `rel` / ordering `seq` with a `modify`
  (16 changes, generated by `build_edits.py`, stored explicitly).
- **G5 — stale auto caveats.** The verbatim uncertainty / conflict caveats describe the old claim. Several edits
  resolve exactly the conflict a caveat records (E004 `PB-009.conf`, E104 `ACT-008.conf`, E034 `IMM-014.conf`,
  E027 `IMM-010.conf`, E020 `ACT-025.unc`, E100 `TMP-031.unc`). The guide says nothing; I left the text
  untouched everywhere and only repaired `about`. After these edits the store contains a caveat that contradicts
  the units it is attached to.
- **G6 — stale examples.** Guide §7.4 changes `PB-009.max` from 5 to 3 and leaves nine examples that carry
  `const.otp_attempts.max: 5`. I followed that: E005, E024, E033, E045, E068, E071, E105 leave examples with the
  old constant in `given`. They still evaluate (the example binds the constant itself), so `check()` is silent.
  Where an example states a fact the claim reverses I changed or removed it: E034 (`IMM-014.e1`), E004 (four
  examples of a counter shared between OTPs), E080 (`IMM-016.e1`).
- **G7 — labels repeat facts.** `TMP-029.2`'s label says "after 5s"; E088 had to change the label as well as the
  term. A label that an encoder forgets stays wrong, and nothing checks it.

### 3.2 Ambiguities, with the choice made

- **A1 — an `add` that contradicts an existing unit (the largest one).** Guide §6 step 4 says `observe`, then
  `add` units. Guide §7.4 says that when an added claim is the opposite of an existing unit, the change is a
  `modify` of that unit "not a new rule". Its example is an addition *to an existing observation*. For the 38 + 7
  edits that add a *new* observation I took step 4 literally: new units only, existing units of other
  observations untouched, identical event and symbol spelling, `check()` run and its findings recorded, not
  "fixed". For E010 (a `modify` of IMM-009 with exactly the §7.4 content) I followed §7.4 and modified
  `IMM-038.2`. A second encoder who reads §7.4 as the general rule would overwrite TMP-001.2, IMM-022.3,
  PB-006.len etc. and produce no `check()` finding at all.
- **A2 — a new observation that states a value of an existing term.** "Declare the term once" (guide §2) against
  "add units under the new observation id" (§6). Rule used:
  uses a symbol without stating its number -> nothing;
  restates the declared number -> add the observation id to the term's `obs` (E007, E058, E087);
  adds a bound that was not declared -> set it on the existing term and add the id to `obs` (E009 `max: 10`,
  E038 `max: 60`);
  disagrees with a declared value -> a second term unit of the same name under the new observation, so that both
  values are stored and `term_conflict` fires (E085 length default 6 vs 8, E094 cap 24 vs 60).
- **A3 — "facts no longer claimed -> remove".** Applied literally, also to details the new claim merely omits
  (see 2.3) and to return values (E002). The guide does not say whether an omission is a retraction.
- **A4 — units of *other* observations that a `modify` makes wrong.** Left alone unless they held a dangling
  reference. Examples: E061 leaves `PB-005.1` (delete the OTP after the 200) and `PB-002.3`; E044 / E054 leave
  every `job:AssetDeleteCheck` rule of IMM-016 / IMM-019 and `IMM-020.5` ("at the next nightly run"); E016 leaves
  the client rules of TMP-012 on `event:soft_timeout_response`; E043 / E056 / E097 each remove one half of the
  "UpdateAdmitted event" story and leave the other halves; E089 leaves IMM-011; E090 leaves the
  `emit("note:budget month movement line")` effects in `ACT-020.1`, `ACT-020.2`, `ACT-021.1`.
  `check()` reports none of these.
- **A5 — removing a term an observation no longer uses.** E043 drops `TMP-037` from the `obs` of `TMP-023.max`;
  E054 removes the two `config.nightlyTasks.*` terms because the claim no longer mentions them. Guide §6 step 5
  covers shared units only for `op: remove`.
- **A6 — "only when" / "whenever".** Guide §4: "add an explicit negative rule if the source states the refusal".
  I added the negative rule for "only when" (E047, E058, evolution ACT-E05) and not for "whenever".
- **A7 — strict bounds on a term.** `min` / `max` have no strictness. E065 "must be > 0" became `min: 1` on an
  int term plus `req.duration <= 0` in the refusing rule.
- **A8 — omitted vs zero input.** E014 / E065 separate "omitted" from "0". The base term had `default: 0` meaning
  both; I unset the default and wrote `req.duration == null` in the conditions.
- **A9 — units in literals.** The guide says to glue the unit on (`30d`). Base data compares a duration term with
  bare numbers (`config.otp.duration < 10` in `PB-006.2`). I followed the neighbouring spelling in each
  observation, which is inconsistent across observations. See B6 for what it does to `check()`.
- **A10 — events and symbols for new behaviour.** 22 new event names (`call:getBudgetBounds`,
  `ui:open trash view`, `event:dynamic_config_loaded`, `time:trash retention elapsed`, `metric:...` as an
  `emit` target, ...) and 37 new symbols were invented. E044 and E054 describe the same new trigger; they
  match only because I wrote both.
- **A11 — evolution `before` encoding.** Same event and symbol spelling as the discovery units of the
  corresponding observation where one exists (`detail.corresponds_to`), so that the two datasets are comparable.
  `group` / `seq` given for the request-otp and auth-with-otp rows.

## 4. Adapter / tooling problems hit (not fixed)

- **B1 — `schema.ID_RE` rejects unit ids of observations whose id is not `<alnum>-<digits>`.**
  `ACT-E01.1` -> `SchemaError: bad unit id`. All evolution and all added observations are affected. Workaround
  G2. Consequences in the adapter: no `ep` / `intent` inheritance (`_inherit` splits the unit id at the dot),
  `ev` evidence indexes are ignored by `provenance` (it tests `unit_id.startswith(obs + ".")`), and the `spec`
  view groups sections by id prefix, so these units appear under `ACTE-01`, not under their observation.
- **B2 — `build.py` cannot build the evolution files.** With natural ids every unit is a PROBLEM (B1). With the
  G2 ids it crashes instead of reporting: the generated caveat id `ACT-E04.unc` fails `schema.validate` inside
  `finish()` and the `SchemaError` is not caught (reproduced with `--source .../actual/before.jsonl`).
  `before.json` was therefore written by `src/evolution_units.py` in the same format, with the same validation
  and the same verbatim caveat (`ACTE-04.unc`).
- **B3 — `Model.apply` validates less than `build.py`.** It accepts labels over 70 characters, references to
  missing units and `obs` ids without an envelope. `build_edits.py` asserts label length and symbol depth itself.
- **B4 — an observation envelope cannot be removed.** There is no inverse of `observe`. After E090 the ACT-022
  envelope is still in the tree with no units.
- **B5 — `absence` of an effect ignores the value.** An `absence` of `set update.state := 'Admitted'` on
  `event:registry_constructed` was reported as contradicted by rules that set `update.state := 'Accepted'`
  (first version of E056). Re-encoded as an invariant `update.state != 'Admitted'`.
- **B6 — invariant evaluation mixes unit-converted and bare numbers.** `config.trash.days <= 60` evaluated to
  false under the default 30, because the term has unit `d` and is converted to seconds while the bare literal is
  not (first version of E038). Written as `60d`.

## 5. What `check()` saw of the contradictions

### 5.1 Policy

See A1. Contradictions between a newly added observation and existing units were left in the store.

### 5.2 Reported by `check()` (6 edits)

| eid | finding |
|---|---|
| E012 | `contradictory_rules` TMP-001.2 / TMPN-52.1 (Rejected event written vs never written) |
| E082 | `absence_contradicted` PB-033.2 / PBN-53.2; `unordered_overlap` PB-032.4 / PBN-53.2 |
| E085 | `term_conflict` config.otp.length default 8 vs 6 |
| E094 | `term_conflict` const.range_max_after_current 60 vs 24 |
| E102 | `unordered_overlap` IMM-022.3, IMM-022.4 / IMMN-52.1 (original file kept vs always removed) |
| E103 | `unordered_overlap` IMM-032.3 / IMMN-01.1 |

### 5.3 Contradictions I saw while encoding that `check()` does not report

| eid | new claim | existing unit it disagrees with | likely reason it is silent (not verified in `checks.py`) |
|---|---|---|---|
| E018 | server makes every delete permanent when trash is off | IMM-020.1 (`absence` of a guard on `config.trash.enabled`), IMM-020.5 | guard written `== true`, rule written `== false` |
| E040 | recomputed To Budget always equals the API field | ACT-014.3, same expression with `mod: not_guaranteed` | modality of invariants is not compared |
| E052 | transfer refused above the source balance | ACT-019.3 (`absence` of guard `req.amount <= leftover[from]`), ACT-019.5 | rule condition is the negated spelling |
| E058 | refused only when strictly greater | TMP-023.1 (`>=`), TMP-023.e1 | overlapping, not nested, condition sets |
| E066 | request-otp timing must not depend on existence | PB-002.3 (`not_guaranteed` on `timing`) | equivalence on `timing` is not checkable |
| E076 | an admitted Update is retained | TMP-003.2 (`update.durable` not guaranteed), TMP-003.3, TMP-012.1 | invariant modality; different condition spelling |
| E078 | best-effort bulk delete | IMM-003.1, IMM-003.2 (same `if`), IMM-003.5 | effect-level conditions |
| E084 | no background process takes an asset out of the trash | IMM-032.1, IMM-032.2 | `absence` of effect without `on` |
| E051 | files removed about a day after retention, always | IMM-017.2 (never, if cleanup is off) | invariant vs rule |
| E061 (modify) | failure is logged, response still 200 | PB-005.1 (OTP deleted, 200 already sent) | different effect keys |

E037 (tokenKey next to the token) sits beside PB-035.3 (`'tokenKey' not in resp.record.fields`); whether that is a
contradiction depends on whether "next to the token" is inside the record. Not reported.

## 6. Observations as an outsider

1. One neutral sentence becomes several coordinated unit edits, and the guide's "change the smallest field" works
   only for a changed number. As soon as an outcome or a condition changes, the encoder has to decide what
   happens to sibling rules, derived rules (`derived_from`), examples, labels, notes and caveats, with no rule
   for any of them.
2. Reusing spelling is the precondition for every check, and nothing helps with it except reading the existing
   units. The same contradiction was detected or not depending on whether I happened to write the condition in
   the same polarity as the base encoder (5.2 vs 5.3).
3. Facts that are true of several observations are stored once, under one of them (`IMM-038.2` carries a fact of
   IMM-009; `ACT-020.1` carries a fact of ACT-022). An edit addressed to one observation id does not find them
   through `units_for_observation`.
4. The primitive set did not cover: payloads of events, metrics, UI placement and alternatives, post-state and
   rollback, exclusivity ("only two ways", "only by"), approximate bounds, purpose. All went to notes or to
   invented `emit` names.
5. Identifier rules of the schema did not fit the observation ids of the task (B1), which broke the id
   convention, inheritance and the build tool before any encoding started.
