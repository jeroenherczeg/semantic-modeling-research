# Encoder notes — hybrid (B3), blind edits + evolution "before" sets

Encoder: independent agent, not the designer. Inputs used: `models/hybrid/DESIGN.md`, `ENCODING_GUIDE.md`,
`data/discovery.json`, `data/ENCODING_NOTES.md`, `encoding/*` (shorthand, `build.py`, `split.py`, `view.py`),
`adapter.py`, `evaluations/INTERFACE.md`, `evaluations/blind/*`, the two `before.jsonl`.
Not read: anything on the exclusion list. Nothing under `models/` was modified.

## Files

| file | what |
|---|---|
| `edits.json` | `eid -> [native change, ...]` for all 105 edits |
| `gen.py` | the hand encoding, written as code. Statement texts are cut out of `new_claim` with the model's own splitter (never retyped); every other field is a hand decision in that file |
| `evolution/actual/before.json`, `evolution/pocketbase/before.json` | the two "before" sets, built with the model's `build.py` from `actual.ent/.ann`, `pocketbase.ent/.ann` next to them |
| `verify.py`, `verify_report.json` | mechanical verification and its per-edit result (diff, new `check()` findings) |

## Counts

- Edits: **105 encoded, 0 failed, 0 not attempted**. 159 native changes, **mean 1.51 per edit**.
- Native changes by type: 75 statement modify, 59 statement add, 4 statement remove, 1 observation remove, 20 entity add.
- Evolution before sets: actual 11 observations -> 14 statements, 18 entities, 43 entity edges, 9 links, 5 facts;
  pocketbase 10 observations -> 13 statements, 18 entities, 43 edges, 8 links, 11 facts.

Effort per edit type (native changes = records touched per edit):

| dataset / op | n | mean | max | distribution |
|---|---|---|---|---|
| discovery modify | 49 | 1.37 | 4 | 36x1, 9x2, 3x3, 1x4 |
| discovery add | 38 | 1.21 | 3 | 31x1, 6x2, 1x3 |
| discovery remove | 1 | 2 | 2 | observation + one link cleanup |
| evolution modify | 10 | 2.30 | 5 | 2x1, 5x2, 2x3, 1x5 |
| evolution add | 7 | 3.00 | 4 | 2x2, 3x3, 2x4 |

Record count understates the work. Of 75 statement modifies only 9 are text-only; the others also rewrite
facts (38), entity edges (32), conditions (15), links (15), modality (14), kind (5), trigger (2). Each of those
lists is replaced whole, so changing one fact means re-sending all facts of the statement.
The 59 added statements carry 49 links and 27 facts. Evolution edits cost more because the small "before" stores
lack entities the new claims need (`auto_hold`, `selected_hold`, `otp_sent_to`, `superuser`): 17 of the 20 entity
adds are there, and independent edits each have to add the same entity again.

The real cost was reading: to encode 105 edits I had to read all 310 statements with their annotations, the four
entity lists and the fact key list (about 130 KB), because links, entity reuse and fact-key reuse cannot be decided
from the target observation alone (guide step 1 says so).

## Verification

`.venv/bin/python evaluations/encoded/hybrid/verify.py` — for every edit: fresh `Model` in a temp dir, `load` the
base file, `branch`, `checkout`, `apply` each change, `commit`, `diff("main", branch)`.

- 105/105 apply and commit without raising; every diff is non-empty.
- Extra checks I added: the statements of the edited observation, in `seq` order, reproduce `new_claim` exactly
  (whitespace-normalised) for all 104 add/modify edits; the removed observation is gone; no edit introduces a
  `dangling-link`, `unknown-entity` or `missing-observation`; every added/modified statement has a strong role.
- Both evolution files load; each observation reproduces its claim and every envelope field exactly; `check()` on
  them returns nothing.
- `check()` findings that are new relative to the base (full check, embeddings on): 8 `fact-mismatch`, all on adds
  whose text states a different value for an attribute that already has a fact key:
  E012 (TMP-001.1), E018 (IMM-020.1), E052 (ACT-019.1), E058 (TMP-023.1), E076 (TMP-003.1), E078 (IMM-003.2),
  E085 (PB-006.2), E094 (ACT-016.2). No `near-duplicate-divergence` fired for any edit.
  (E002 also shows the pre-existing `recorded-source-conflict` of ACT-008 with a shorter unit list.)

## Decisions where the guide was ambiguous, silent or wrong

1. **A proposed claim that contradicts the base: `contradicts` link or not?** Step 10 defines `contradicts` as
   "sources disagree ... or the statements cannot both hold"; step 12 says a real contradiction behind a
   `fact-mismatch` gets a `contradicts` link "then it is reported as recorded". Worked example 3 (changes) says
   neither. In the adapter a `contradicts` link downgrades the mismatch from error to info and any link at all
   exempts the pair from the near-duplicate check. I chose: **no encoder-asserted `contradicts` between a proposed
   claim and base statements**; I use `contradicts` only when the claim text itself reports a disagreement between
   sources (none of the 105 does). An edit is a proposal; recording my verdict as an accepted source conflict would
   silence the check that is supposed to judge it. This is the single most consequential judgment in the encoding,
   and a second encoder reading step 12 literally would do the opposite.
2. **Links on adds.** Consequence of 1: I linked a new statement when the claim names another observation, presents
   another rule as its premise or mechanism ("because ...", "relies on ...", "built by reading ..."), or is a
   consistent detail/special case of an existing rule (`refines`, `exception-of`, `contrasts`). A new statement that
   restates an existing rule with different content got **no link** (the only honest type would be `contradicts`).
   So whether a link exists depends on my reading of whether the claim agrees with the base.
3. **Observation record of an add.** The neutral edit has no sha, evidence, epistemic or intent. I wrote
   `{"repo", "sha": "", "epistemic": "explicit", "intent": "intended", "evidence": []}` (the adapter defaults,
   and the values of the guide's example). `provenance()` of every added statement is therefore empty, and
   "explicit/intended" is an assumption, not a datum.
4. **`rationale` has no field.** Not stored in any record; it can only go into a commit message, which is not part
   of the native change. I did not put it into `detail` (the record is "copied verbatim, never edited by hand").
5. **Observation record on modify.** Guide: modify it only "if the new claim comes with new evidence or a changed
   epistemic status". None does, so I never touched an observation record. Result: after a modify the statement
   is still rendered with the old `conflicts`, `uncertainty`, `detail.formula` and the old evidence quotes, which
   in several edits say the opposite of the new text (list under losses).
6. **Which steps apply to an add** ("statements as in the steps above"): I applied the full step list 2-11.
7. **Sentence inserted in the middle of a claim** (E029, E053; also E010, E027, E056 where one sentence became
   two). A new statement would get the next free number, and seq order would no longer reproduce the claim; the
   alternative in the guide (remove and re-add everything after it) renumbers unchanged statements that other
   statements link to. I kept the new sentence in the preceding statement. Cost: the "explicit amount of 0 is a
   no-op" exception is not its own unit.
8. **Identity of a statement when its sentence is replaced by a different topic** (E043 TMP-037.2, E054 IMM-017.2,
   E016 TMP-011.3, E075 PB-E09.2). The guide says "compare sentence by sentence"; I modified positionally, so the
   id survives with unrelated content and inbound links (e.g. TMP-012.1 -> TMP-011.3) keep pointing at it.
   Remove + add is equally defensible and gives different ids, links and merge behaviour.
9. **Links that dangle after a removal I make** (E002 removes ACT-008.3, target of ACT-033.2; E090 removes
   ACT-022, target of ACT-020.1). Guide: "each needs a decision". I dropped the link on the pointing statement in
   the same edit, i.e. these two edits touch a second observation. Leaving the dangling link is the other reading.
   E090 also leaves entity `actual:movement_note` unused; I left it.
10. **Claim names an observation that is not in the base** (E069, E086 -> ACT-E13; E031, E055 -> ACT-E16). No link
    written: the target statement id cannot be known and `build.py` rejects unknown targets. The reference
    survives only inside the verbatim text.
11. **Entities for the evolution sets.** Separate stores. I reused the discovery entity ids, labels and aliases
    for the entities the "before" claims need, and copied the discovery definition verbatim whenever an edit needs
    another one, so that two independent edits add byte-identical entity records.
12. **"Every statement needs at least one def/lim/cfg/wr"** is not true of the base (8 statements, including the
    guide's own PB-012.4 pattern). I always gave one. For UI-only statements with no qualifying entity (month
    picker, activity panel, hover breakdown, income-amount click) that meant `def` on `ui`, `movement_note`,
    `to_budget` or `income_category`, which is a stretch each time.
13. **Modality "strongest modal word"** has no order. "allowed ... may therefore become negative" with "at least"
    (E002), "must resend" inside a descriptive rule (E043), "is guaranteed" (E036): I picked by feel.
14. **Fact values not literally in the text.** The base writes `20971520 bytes` for "20*1024*1024" although the
    guide forbids numbers not in the text. I followed the base (E091: `41943040 bytes`).
15. **A fact whose property disappears** (E016 no soft timeout, E080 no retention while disabled, E002 no
    precondition, E055/E075 in the evolution sets): drop the fact, or keep the key with a symbolic value?
    I kept existing keys with a new value (`= none`, `= not-applied`, ...) and dropped only facts with nothing left
    to say (E016 `soft_timeout.default`, E054 the two nightly defaults).
16. **Links whose note stops being true** (E061 PB-003.1 -> PB-002.1 "async email keeps timing equal"; E043 both
    `exception-of` links; E034 both `jointly-imply`; E054). I removed or retyped them. This weakens link-based
    conflict detection against edits elsewhere, exactly because I followed "update every annotation".
17. **Whitespace-only text change** (E029: "available) :" -> "available):") counts as a content modification.
18. `build.py` takes every `.ann` in a directory and asserts each observation exists in the one `--obs` file, so
    each evolution set needs its own annotation directory. Not stated in the guide.

## What the representation could not hold (per edit)

No word of any `new_claim` was dropped: all texts are verbatim and verified. Losses are around the text.

- **All 59 modify edits: stale observation record** (item 5). Clearest cases, where stored text contradicts the new
  statement it is rendered with: E004/E033 PB-009 `conflicts` (new OTP shares the counter); E002/E046/E104 ACT-008
  `conflicts` ("the code accumulates"); E034 IMM-014 `conflicts` (test title vs assertion); E027 IMM-010
  `conflicts`; E043 TMP-037 `conflicts`; E049 TMP-015 `conflicts`; E001/E069 `detail.formula` still
  `- buffered[m]`; E086 ACT-E04 `uncertainty`; E075 PB-E09 evidence quotes "we don't update the user verified
  state" under a statement that says it is updated; every modify keeps evidence at the old sha.
- **All 45 add edits: no provenance, no rationale, assumed status** (items 3, 4).
- **Sub-sentence changes are whole-unit diffs**: E100 TMP-031 (one clause of seven), E049 TMP-015, E014/E065
  PB-034.2, E070 PB-024.1, E089 IMM-032.1, E064 IMM-026.1. The changed clause is not addressable.
- **E029, E053**: the new zero-amount exception has no unit of its own (item 7).
- **E069, E086, E031, E055**: cross-reference to a not-yet-existing observation is prose only (item 10).
- **"no longer", "now", "any more"** (E002, E016, E029, E043, E054, E056, E074): the claim describes a change;
  the store keeps it as timeless text. The before/after relation exists only as the revision diff.
- **Apparent contradictions with the base that I noticed and that nothing in my encoding flags** (no existing fact
  key, and policy 1): E037 PB-N52 (tokenKey in the auth response) vs PB-035.2; E082 PB-N53 (refresh invalidates
  older tokens) vs PB-033.1; E102 IMM-N52 (original always removed, also offline) vs IMM-022.1/.2; E040 ACT-N53
  ("always equals toBudget") vs ACT-014.2; E051 IMM-N04 ("without any user interaction ... at the latest") vs
  IMM-017.3 ("never automatically if databaseCleanup is off"); E084 IMM-N03 (countdown never restarts) vs
  IMM-031.2(a).
- **Statements of other observations made stale by a modify and left untouched** (the edit names one observation;
  guide step 4 says "decide"): E010 -> IMM-038.2; E016 -> TMP-012.1, TMP-032.3; E004/E033 -> PB-037.1 ("5-per-180 s");
  E035 -> ACT-002.1's link note; E044/E054 -> IMM-015/IMM-017 of each other, IMM-036.1; E043 -> TMP-002.4,
  TMP-034.1; E061 -> PB-005.1 ("background"); E034 -> IMM-034.1, IMM-012.1; E022 -> TMP-026.1 wording;
  E089 -> IMM-008.2 chain. Nothing is lost here, but `check()` on the single edit is silent about all of them.

## Facts, entities, links: how decided, and how likely the designer would match

- **Entities** — taken from the existing list whenever possible; 3 new ones in discovery
  (`actual:get_budget_bounds`, `actual:archive_category`, `pocketbase:cli_client`), created because they are an
  endpoint / action / actor. Confidence that the designer would pick the same entity set per statement: fairly
  high (his own second-encoder figure is 0.89); same roles: moderate, lower for UI statements (item 12).
- **Facts on numeric modifies** (limits, defaults, timeouts, status codes: E005, E021, E024, E028, E033, E045,
  E057, E065, E068, E071, E072, E088, E091, E092, E095, E098, E101, E105, E035, E104, E027, E049) — the existing
  key is edited in place. Confidence high; this is the one mechanical part.
- **Facts reused on adds so that they collide** (the 8 mismatches above). Confidence moderate to high for 7;
  `transfer_category.clamped = yes` (E052) is a stretch ("refused", not "clamped") and I would not bet on it.
- **New fact keys** (about 25: `auth_token.bearer_prefix`, `otp_duration.effective_max`,
  `impersonate.duration[explicit-zero]`, `max_total.counts_rejected`, `reset.reapplies_updates`,
  `soft_timeout.exists`, `job_delete_check.scheduled`, `cover_*.explicit_zero_amount`,
  `frontend_validation.empty_update_id`, `to_budget.min[after-hold]`, `ui.month_picker_max_forward`,
  `auth_response.includes_token_key`, `auth_refresh.revokes_previous_tokens`, `otp_length.max`,
  `wft.max_update_messages`, `max_in_flight.max`, `trash_days.min/max`, `delete_assets.max_ids`,
  `delete_assets.status[too-many-ids]`, `request_otp.status[delivery-failure]`, and in the evolution sets
  `hold_action.menu_side_effect`, `verified.changed_by_otp_login`, `request_otp.status[lookup-error]`).
  Confidence that the designer would choose the same names: low (his measured key agreement is 0.10). They can
  only ever collide with facts written by me.
- **Links** — 49 on added statements, 15 link lists rewritten on modifies. Confidence low to moderate (measured
  agreement 0.32). The ones I am surest of follow an explicit reference or a quoted number: E007/E087 -> ACT-016.2,
  E030 -> ACT-022.1, E042 -> PB-031.3, E015 -> PB-024.1, E019 -> TMP-025.2, E036 -> TMP-027.1, E009 -> TMP-023.1.
- **Statement splits in the evolution sets** follow the discovery encoding of the corresponding observations
  (`detail.corresponds_to`), 6 of 21 observations split in two.
- I had seen all 105 edits before encoding the "before" sets, so facts such as `request_otp.status[lookup-error]`
  there are not blind.

## Adapter behaviour I ran into (described, not fixed)

1. **Auto-numbering reuses ids.** `add` without an id takes `max(seq)+1` over the statements currently in the
   tree: remove `ACT-008.3`, then add to ACT-008, and the new statement is `ACT-008.3` again. The guide says ids
   are never reused. I avoided the pattern (no edit removes and then adds in one observation).
2. **`apply` validates vocabulary only.** Unknown entities, link targets that do not exist, facts on entities not
   in `about`, and any string for `epistemic`/`intent` are accepted; only a later `check()` reports the first two.
   `build.py` rejects all of these, so the two entry points disagree.
3. **`modify` of a missing statement raises a bare `KeyError('s/<id>')`**.
4. **The `observation` key of an add is ignored silently** when the observation already exists.
5. **A `contradicts` link turns a `fact-mismatch` into info-level `recorded-conflict`, and any link exempts a pair
   from `near-duplicate-divergence`.** Encoder links therefore decide what `check()` reports (see item 1).
6. **Removing an observation** leaves inbound links dangling and entities unused; nothing in `apply` reports it.
7. List fields are replaced whole on modify; there is no "replace this one fact" operation.
