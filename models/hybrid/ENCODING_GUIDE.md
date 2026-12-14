# Encoding guide — hybrid semantic graph (B3)

You turn observations (evidence envelope, see `observations/EVIDENCE_FORMAT.md`) into three kinds of record:

- **observation record** — the envelope minus the claim: repo, sha, researcher, epistemic, intent, uncertainty, conflicts, hard_to_model, detail, evidence. Copied verbatim. Never edited by hand.
- **statement** (the unit) — one or more consecutive sentences of the claim, verbatim, plus annotations you add.
- **entity** — a thing statements talk about (setting, endpoint, state, actor, term, quantity, job …).

The statement **text is the authority**. Everything you add (kind, modality, conditions, facts, entities, links) is an index over that text. If an annotation and the text disagree, the text wins and the annotation is a bug.

You can write the final JSON directly (schema in DESIGN.md §2) or use the shorthand below and run

```
.venv/bin/python models/hybrid/encoding/view.py <repo> <observations.jsonl>      # numbered sentences to annotate
.venv/bin/python models/hybrid/encoding/build.py --obs <observations.jsonl> --ann-dir <dir> --out <data.json>
```

`build.py` copies the verbatim fields, cuts the claim into sentences, checks that every sentence of every claim is used exactly once (so no condition, number or exception can be dropped), and rejects unknown vocabulary, entities and link targets.

## Shorthand

`<repo>.ent`, one entity per line:

```
id | kind | label | alias, alias, alias
```

`<repo>.ann`:

```
@ <OBS-ID>
s <sentences> <kind> <modality> | <entity>:<role> <entity>:<role> ... | key=value ;; value | key=value
l <link-type> <target statement id> | optional note
```

- `<sentences>`: `*` (whole claim), `0`, or `1-2` — sentence numbers as printed by `view.py`. Statements get ids `<OBS-ID>.1`, `.2`, … in file order.
- keys: `w=` trigger (one), `c=` conditions (list, separated by ` ;; `), `f=` facts (list), `ep=` / `in=` epistemic / intent override for this statement, `u=` statement-level uncertainty.
- `l` lines attach to the statement above them.

## Step by step

1. **Read the whole area first** (all claims of the repository). Entities and links cannot be chosen one observation at a time.
2. **List entities** (`.ent`). Create an entity when at least two statements talk about the same thing, or when the thing is a setting, endpoint/action, state, actor, or a word the sources use with more than one meaning. Aim for 1 entity per 2 statements (the discovery data has 163 entities for 310 statements). Kinds: `setting endpoint action state actor term concept quantity field job`. Put every surface name you saw in the aliases (code identifier, UI label, config key, everyday word) — aliases are searched.
   Reuse before you create: search the existing entity labels and aliases for the repository first.
3. **Cut the claim into statements.** Default: one statement per observation. Split only at sentence boundaries, and only when the parts differ in one of: what they are about; rule vs exception; rule vs what a document says (source conflict); explicit part vs inferred part; modality. Never reword. If the sentence splitter cut inside a quotation or after "e.g.", keep those sentences together in one statement.
4. **Kind** (pick one; when torn, pick the one earlier in this list):
   `open` an open question / unknown · `conflict` a sentence reporting what a source says in disagreement with another · `formula` a computed value · `invariant` holds across many operations · `transition` state change · `limit` a number/time bound · `permission` who may · `nonguarantee` what the system does not promise / must not reveal · `absence` behavior that is the lack of a guard or feature · `obligation` duty of another actor (client, worker) · `sideeffect` effect on something other than the thing acted on · `definition` meaning of a term, defaults · `rule` everything else (trigger → guarded outcome).
5. **Modality** — the strongest modal word that is actually in the text: `must` · `must-not` (never, must not, cannot, does not reveal) · `may` (can, allowed, possible) · `only-if` (only when, requires) · `at-most` · `at-least` · `eventually` (asynchronous, later) · `unknown` (open questions) · `is` (plain description; the default — most implementation-observed behavior is `is`, do not upgrade it to `must`).
6. **Epistemic / intent**: inherited from the observation. Override per statement (`ep=`, `in=`) only when the observation itself says which part is inferred or which part comes from a document.
7. **Trigger `w=` and conditions `c=`**: short phrases taken from the text, for rules that have them. They feed the scenario view (Given/When). Leave them out rather than invent; do not put the outcome in a condition.
8. **Entities and roles** for each statement (3–4 on average):
   `def` the statement defines/decides this thing's behavior or value · `lim` puts a number on it · `cfg` behavior is governed by this setting · `wr` changes it · `trg` is triggered by / triggers it · `rd` depends on its value · `act` actor · `m` merely mentions it.
   Every statement needs at least one `def`, `lim`, `cfg` or `wr`. Be stingy with `def`: two statements that both `def` the same entity are treated as related, and merges that change both produce a warning.
9. **Facts `f=`** — only for values someone could change independently of the wording: limits, defaults, status codes, yes/no properties, comparison operators. Form: `entity.attribute[qualifier] OP value unit`, OP in `= != < <= > >=`.
   - Before inventing an attribute name, grep the existing facts of that entity and **reuse the key exactly** (`subject`, `attr`, `qualifier`, and the same OP). Two statements with the same key and a different `(OP, value, unit)` are reported as a contradiction — that is the purpose, and also the trap: `>= 12 months` vs `= 12 months` is a mismatch.
   - Use the qualifier for the case the value holds in (`[envelope]`, `[trash-disabled]`, `[docs]`), so that legitimately different values do not collide.
   - A fact must be readable off the statement text. Never put a number in a fact that is not in the text.
10. **Links** from this statement to another statement (target is a statement id, any observation of the same repository):
    `exception-of` this is an exception to / reversal of the target rule · `refines` narrows or details the target · `depends-on` cannot be read correctly without the target (shared mechanism, shared number, target defines a term used here) · `jointly-imply` this statement is a consequence; one link to each premise · `contradicts` sources disagree (docs vs code, test title vs assertion) or the statements cannot both hold · `same-term` same word/field, different meaning · `contrasts` sibling operations that behave differently on purpose or by accident.
    Add a link when the source observation names the other observation, and when you would tell a reader "you must also read X". Add a note saying why. Do not link things that are merely about the same topic — shared entities already say that. Typical yield: 0.5 links per statement.
11. **Source conflicts and uncertainty** stay in the observation record verbatim. If a sentence of the claim itself states the dissenting source, make it its own `conflict` statement with a `contradicts` link. Open questions are statements of kind `open`, modality `unknown`.
12. Run `build.py`, load the result, run `Model.check()`. Expected: only `recorded-conflict` / `recorded-source-conflict` findings. A `fact-mismatch` means you reused a fact key for a different case (add a qualifier) or found a real contradiction (add a `contradicts` link, then it is reported as recorded).

## Worked example 1 — a limit with an exception (PB-004)

Claim, as numbered by `view.py`:

```
0: Per-record OTP issuance cap: if the record already has 10 or more non-expired OTPs (code condition: running count of non-expired > 9), request-otp does not create a new OTP and does not send an email; it responds 200 with the id of the most recently issued existing OTP and logs a warning.
1: The cap is skipped entirely when the app runs in dev mode.
```

```
@ PB-004
s 0 limit at-most | otp_cap:lim request_otp:def otp:rd otp_duration:cfg otp_email:m | w=POST request-otp ;; c=record already has 10 or more non-expired OTPs | f=otp_cap.max_non_expired_per_record = 10 ;; otp_cap.code_condition > 9
l exception-of PB-003.1
s 1 rule is | otp_cap:def dev_mode:cfg | c=app runs in dev mode
l exception-of PB-004.1
```

Why: two statements because sentence 1 is an exception with its own governing setting. Both the documented number (10) and the code's operator (> 9) are kept as separate facts — they say the same thing today, but a later edit could change one. The observation's `conflicts` text (test names say "< 9") is not re-typed; it stays in the observation record and is rendered with both statements.

## Worked example 2 — an emergent consequence and an overloaded term (IMM-008, IMM-011)

```
@ IMM-008
s 0 definition is | trashed_term:def deleted_at:rd st_trashed:m
s 1 rule may | trashed_term:def offline:rd deleted_at:rd st_active:rd
l same-term IMM-009.1 | restore/empty use status = trashed; display uses deletedAt
l same-term IMM-015.1 | expiry uses deletedAt <= cutoff
l depends-on IMM-032.1
@ IMM-011
s 0 nonguarantee must-not | offline:def trash_restore:rd trash_restore_assets:rd st_trashed:m | f=offline.restorable_via_api = no
l jointly-imply IMM-008.2 | offline assets keep status active
l jointly-imply IMM-009.1 | restore only matches status trashed
s 1 rule is | offline:def
```

Why: "trashed" is one word for three predicates, so it gets a `term` entity and `same-term` links to the statements that use the other meanings. IMM-011.1 is not stated as a rule anywhere — it follows from two other statements, so it carries one `jointly-imply` link per premise. There is no trigger or condition: the statement is a non-guarantee, and the scenario view will render it as a property, not as Given/When/Then.

## Worked example 3 — encoding a change

Changes arrive as `op` (add | modify | remove), a target observation id and a new natural-language claim. Native changes are passed to `Model.apply`:

```python
{"op": "modify", "id": "PB-009.1", "data": {"text": "...", "facts": [...]}}          # replaces the given fields only
{"op": "add", "data": {"obs": "PB-038", "text": "...", "kind": "limit", "modality": "at-most",
                        "about": [{"entity": "pocketbase:otp_attempt_limit", "role": "limits"}],
                        "facts": [...], "links": [{"type": "refines", "target": "PB-009.1", "note": "..."}]},
 "observation": {"repo": "pocketbase", "sha": "...", "epistemic": "explicit", "intent": "intended", "evidence": [...]}}
{"op": "remove", "id": "PB-009.2"}
{"op": "remove", "kind": "observation", "id": "PB-009"}       # removes the record and all its statements
{"op": "add", "kind": "entity", "id": "pocketbase:new_thing", "data": {"repo": "pocketbase", "kind": "setting", "label": "...", "aliases": []}}
{"changes": [ ...several of the above, applied together... ]}
```

Neutral change: *modify PB-009 — "at most 3 auth-with-otp attempts per 60-second fixed window are allowed per (auth record, client IP); further attempts get 429 … even if the submitted code is correct. The counter is keyed by the auth record … [rest unchanged]"*.

1. `units_for_observation("PB-009")` → `PB-009.1`, `.2`, `.3`. Compare the new claim sentence by sentence with the stored texts: only the first sentence changed → only `PB-009.1` is modified. If the sentence structure changed so that the old split no longer fits, remove the old statements and add new ones (ids are never reused: continue numbering).
2. New text = the changed sentence, verbatim from the new claim.
3. Go through **every** annotation of the old statement and update what the new text changes: here the condition (`more than 3 attempts in the 60-second window …`) and two facts. Reuse the fact keys:

```python
m.apply({"op": "modify", "id": "PB-009.1", "data": {
    "text": "Brute-force guard on OTP verification: at most 3 auth-with-otp attempts per 60-second fixed window are allowed per (auth record, client IP); further attempts get 429 'Too many attempts, please try again later with a new OTP.' even if the submitted code is correct.",
    "conditions": ["more than 3 attempts in the 60-second window for (auth record, client IP)"],
    "facts": [{"subject": "pocketbase:otp_attempt_limit", "attr": "max_attempts", "qualifier": "", "op": "=", "value": "3", "unit": ""},
              {"subject": "pocketbase:otp_attempt_limit", "attr": "window", "qualifier": "", "op": "=", "value": "60", "unit": "seconds"},
              {"subject": "pocketbase:auth_with_otp", "attr": "status", "qualifier": "too-many-attempts", "op": "=", "value": "429", "unit": ""}]}})
m.commit("PB-009: 3 attempts per 60 s", meta={"git": "<commit sha of the code change>"})
```

4. Look at `related("PB-009.1")`: statements linked to the one you changed (here PB-007.1, PB-036.3, PB-037.1). PB-037.1 quotes "the 5-per-180 s OTP attempt limit" in its text — the graph tells you to look, it does not rewrite it for you. Decide whether those statements change too.
5. If the new claim comes with new evidence or a changed epistemic status, modify the observation record: `{"op": "modify", "kind": "observation", "id": "PB-009", "data": {"evidence": [...], "epistemic": "explicit"}}`.
6. For an **add** with a new observation id: write the observation record (in the `observation` key of the first add), then statements as in the steps above. For a **remove**: remove the observation; then run `check()` — `dangling-link` findings list the statements that pointed at what you removed, and each needs a decision.

A change that only edits the text and leaves facts untouched is legal but defeats the cross-unit conflict detection for that statement (measured: 4/14 → 0/14 for the fact-based rule). Always do step 3.

## Things that go wrong

- **Paraphrasing in conditions.** `c=` phrases are yours, not the source's. Keep them to a few words lifted from the text.
- **Entity drift.** Two encoders name the same thing differently (`otp_limit` vs `otp_attempt_limit`), and the graph silently splits. Check aliases before creating; when unsure, add an alias to an existing entity instead.
- **Fact keys.** The attribute vocabulary is open. Only a repeated key is ever compared, so an invented near-synonym key (`max_tries` next to `max_attempts`) hides a contradiction without any error.
- **Over-linking.** `depends-on` is the catch-all (79 of 169 links in the discovery data). If you cannot write the note, do not add the link.

## Clarifications added after a second encoder tried this guide

(The agreement figures in DESIGN.md were measured before these were added.)

- Step 3: a difference in **kind** between two sentences is also a reason to split.
- Step 4: the order of the list is only a tie-breaker. First ask which description fits; use the order when two fit equally.
- Step 7: one trigger only. If a sentence has two triggers, write the more specific one and leave the other to the text. Alternatives among conditions are written as one condition with `=>` (`already accepted => stage ACCEPTED, no error`).
- Step 8: `cfg` is for settings and mode switches only. If nothing fits `def`, `lim`, `cfg` or `wr`, use `def` on the entity the sentence is most about.
- Step 9: list the fact keys already in use before writing any:
  `.venv/bin/python -c "import json;[print(f['subject'],f['attr'],f['qualifier'],f['op'],f['value'],f['unit'],s['id']) for s in json.load(open('models/hybrid/data/discovery.json'))['statements'] for f in s['facts']]"`
- Step 10: a link always points from the statement that needs the other one to be understood, to the one it needs (`A depends-on B`: read B to understand A). If the source names a statement that depends on *this* one, put the link on that other statement.
