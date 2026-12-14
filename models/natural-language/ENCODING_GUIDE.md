# Encoding guide — natural-language model (B1)

For someone who has an observation (or a change) and must turn it into this model's data, using only this
file and DESIGN.md. No tool support is needed beyond a text editor; `adapter.py` validates what you write.

## The data file

`data/<name>.jsonl`: one JSON object (a **unit**) per line, UTF-8. `Model.load(path)` ingests it and commits.
Lines starting with `//` are ignored.

```json
{"id": "PB-009.a", "kind": "assertion", "title": "At most 5 auth-with-otp attempts per 180 s per record and client IP",
 "text": "…the behaviour, in prose…", "modality": ["at-most", "must-not"],
 "epistemic": "explicit", "intent": "intended", "obs": ["PB-009"],
 "source": {"repo": "pocketbase", "sha": "<40 hex>", "researcher": "A-pocketbase"},
 "links": [{"rel": "refines", "to": "PB-007.a", "why": "failures that happen before the limiter are not counted"}],
 "notes": ["limit.max: 5", "limit.window seconds: 180"],
 "evidence": [{"path": "apis/record_auth_with_otp.go", "lines": "55-59", "kind": "code", "quote": "…", "repo": "pocketbase", "sha": "<40 hex>"}]}
```

You never write `pin` in a link: the loader computes it from the target's current text.

## Encoding one observation: steps

1. **Primary unit.** Create exactly one unit for the claim.
   - `epistemic` is `unknown` → `kind: "question"`, id `<OBS>.q`. Otherwise `kind: "assertion"`, id `<OBS>.a`.
   - `text` = the claim, **copied, not paraphrased**. Keep every condition, number, unit, comparison word
     ("at least", "more than", "strictly"), modality word, exception, error message and quoted identifier
     exactly. If you must edit (e.g. to fix a typo) change nothing else in the sentence.
   - Do not split a claim into several assertions unless it contains rules about clearly different subjects
     that you expect to change independently; when you do, each new assertion must be readable on its own
     (replace "it", "the same error", "otherwise" by what they refer to) and all get the observation id in `obs`.
   - `epistemic`, `intent`, `obs: [<OBS>]`, `source: {repo, sha, researcher}` copied from the envelope.
   - `evidence` = the envelope's evidence entries unchanged, each with `repo` and `sha` added.
2. **Title.** One line, ≤ 90 characters, naming the subject and the point ("Per-record cap of 10 non-expired
   OTPs"). Use the claim's own words; put the key number in it if there is one. For a question start with
   "Open:" or "Unknown:".
3. **Modality tags.** Zero or more of:
   `must` (the system does / shall do this), `must-not` (prohibition, "never", "does not reveal"),
   `may` (permitted, optional, possible), `only-if` (a guard or precondition decides the outcome),
   `at-most` / `at-least` (a bound, cap, minimum, window), `at-most-once` (single use, dedup, idempotent),
   `eventually` (asynchronous, scheduled, expiry, timeout), `not-guaranteed` (explicit non-guarantee, missing
   check, best effort), `is-defined-as` (formula, definition of a term or state), `unknown` (questions).
   Tag what the claim says, not what you think the system should do. When unsure leave the tag out.
4. **Detail.** If the observation has a `detail` object, flatten it to `notes`, one line per leaf value:
   `key: value`; nested keys joined with `.`; underscores → spaces; list of scalars → `key: a; b; c`;
   list of objects → `key[1].sub: …`. Do not reword values. If `hard_to_model` is non-empty copy it to
   `modeling_note`.
5. **Uncertainty.** Non-empty `uncertainty` → a unit `{"id": "<OBS>.u", "kind": "caveat", "text": <copied>,
   "obs": [<OBS>], "source": …, "links": [{"rel": "about", "to": "<primary id>", "why": "uncertainty recorded with the observation"}]}`.
6. **Source conflict.** Non-empty `conflicts` → a unit `<OBS>.c`, `kind: "conflict"`, text copied, an `about`
   link to the primary unit, plus one `{"rel": "involves", "to": <primary id of X>, "why": "named in the text"}`
   for every other observation id the text names.
7. **Links from the primary unit.** Read the claim once more and ask, for every other unit you know of:
   - does this state an exception to it? → `exception-of`
   - does it give more detail on a sub-case of it? → `refines`
   - does it use a value, term, state or outcome that the other unit defines? → `depends-on`
   - is it the sibling that behaves differently (other entry point, other endpoint, other mode)? → `contrasts-with`
   - do the two only together produce a behaviour neither states alone? → `together-imply`
   - do both use the same word or field with different meanings? → `same-term`
   - (question units) which assertion is in doubt? → `questions`
   - merely worth reading together → `see-also`

   Every link needs a `why`: a short phrase that would let a reviewer judge whether a change to the target
   affects this unit. Every observation id that appears in the claim text must have a link. Link direction:
   from the more specific / later unit to the one it leans on. Be generous with `depends-on`: a merge only
   notices incompatible changes to *different* units when a strong link joins them.
8. **Scenario (optional).** Only if you can write it from the claim without inventing values:
   `{"id": "<OBS>.s1", "kind": "scenario", "title": …, "text": "Given …\nAnd …\nWhen …\nThen …\nAnd …",
   "obs": [<OBS>], "links": [{"rel": "verifies", "to": "<primary id>", "why": "scenario written from this assertion"}]}`.
   One step per line, each starting with Given / When / Then / And. Use only conditions, numbers and messages
   that occur in the assertion; if a concrete value is needed and the claim has none, describe it ("an amount
   larger than To Budget") instead of choosing one.
9. Load the file and run `check()`: there must be no `error` findings. `warning` findings (possible
   contradiction) must be read: either one unit is wrong, or the two are a real exception pair, in which case
   add an `exception-of` or `contrasts-with` link saying why.

What to do when it does not fit: a table, formula or state machine goes into the text as the source wrote
it, and row by row into `notes`. Do not invent structure. Say so in `modeling_note`.

## Encoding a change

Changes are applied on a branch: `m.branch("proposal/x"); m.checkout("proposal/x"); m.apply(change);
m.commit(message, meta)`. Native change format:

```json
{"op": "add",    "unit": { …a unit as above; "id" may be omitted… }}
{"op": "modify", "id": "PB-009.a", "set": {"text": "…"}, "add_links": [ … ], "remove_links": [{"rel": "refines", "to": "PB-007.a"}]}
{"op": "modify", "observation": "PB-009", "set": { … }}        // targets the observation's primary unit
{"op": "remove", "id": "PB-009.s1"}                             // "cascade": true also removes attached caveats/conflicts/scenarios
{"op": "remove", "observation": "PB-009"}                       // every unit of that observation
{"op": "repin",  "id": "PB-037.q"}                              // "I re-read the units PB-037.q links to; it still holds"
{"ops": [ …several of the above… ]}
```

Translating a neutral change (`op`, target observation id, new natural-language claim):

- **modify** → `{"op":"modify","observation":<OBS>,"set":{"text":<new claim>}}`. Keep the id: a modified
  behaviour is the same unit with new text, however different the wording. Then:
  1. update `title` and `modality` in the same `set` if the point or the modality changed
     (e.g. "must not" became "may");
  2. look at `related(<unit>)`: for each attached caveat, conflict and scenario decide whether it still
     holds. If it does not, modify or remove it in the same change. If it does, `repin` it;
  3. for each *other* assertion listed with an `inverse:` relation, do not edit it unless the neutral change
     says so; leave its link stale. `check()` will list it as `stale-link` — that is the intended signal
     that somebody has to look.
- **add** → `{"op":"add","unit":{"kind":"assertion","obs":[<OBS>],"text":<claim>, "epistemic":…, "intent":…,
  "evidence":[…], "links":[…]}}`. If the change gives no epistemic status use `inferred` / `unclear`; if it
  gives no evidence the unit must be a `question` with `epistemic: "unknown"`. Add links as in step 7 above —
  at least to the units the new claim names or obviously qualifies.
- **remove** → `{"op":"remove","observation":<OBS>}`. Afterwards run `check()`: every `dangling-link` is a
  unit that leaned on the removed one and must be edited (drop the link with `remove_links`, or rewrite).

Never reuse an id. Never change the meaning of a unit by removing it and adding a new one with the same
text plus edits: the diff would show remove + add and lose the history.

## Worked example 1 — a guarded rule with a number (new observation)

Observation `CAL-004`: claim "A booking can be cancelled by the attendee until 24 hours before the start
time; later cancellation requests are rejected with 403 'Cancellation window has passed'. Hosts can cancel at
any time (see CAL-002).", explicit / intended, uncertainty "Whether 'exactly 24 hours before' is allowed was
not tested.", no conflicts, detail `{"window_hours": 24, "error": {"status": 403}}`.

```json
{"id":"CAL-004.a","kind":"assertion","title":"Attendees can cancel until 24 hours before the start","text":"A booking can be cancelled by the attendee until 24 hours before the start time; later cancellation requests are rejected with 403 'Cancellation window has passed'. Hosts can cancel at any time (see CAL-002).","modality":["may","only-if","at-most"],"epistemic":"explicit","intent":"intended","obs":["CAL-004"],"source":{"repo":"calcom","sha":"…","researcher":"A-calcom"},"links":[{"rel":"contrasts-with","to":"CAL-002.a","why":"hosts are not bound by the 24-hour window"}],"notes":["window hours: 24","error.status: 403"],"evidence":[…]}
{"id":"CAL-004.u","kind":"caveat","text":"Whether 'exactly 24 hours before' is allowed was not tested.","obs":["CAL-004"],"source":{…},"links":[{"rel":"about","to":"CAL-004.a","why":"uncertainty recorded with the observation"}]}
{"id":"CAL-004.s1","kind":"scenario","title":"Late cancellation by the attendee is refused","text":"Given a booking whose start time is less than 24 hours away\nWhen the attendee requests cancellation\nThen the request is rejected with 403 'Cancellation window has passed'","obs":["CAL-004"],"links":[{"rel":"verifies","to":"CAL-004.a","why":"scenario written from this assertion"}]}
```

Note what was *not* done: no scenario for "exactly 24 hours" (the caveat says it is unknown), no invented
times, the claim is not split into an attendee rule and a host rule (the host sentence is a pointer to
CAL-002, which gets a link).

## Worked example 2 — an open question and a source conflict

Observation `RED-011`, epistemic `unknown`, claim "OPEN: whether EXPIRE on a key that already has a TTL resets
the TTL when the NX flag is given together with GT. The docs say the flags are mutually exclusive; the command
table does not reject the combination.", conflicts "Docs vs command table; see RED-009.", no evidence.

```json
{"id":"RED-011.q","kind":"question","title":"Open: EXPIRE with NX and GT together","text":"OPEN: whether EXPIRE on a key that already has a TTL resets the TTL when the NX flag is given together with GT. The docs say the flags are mutually exclusive; the command table does not reject the combination.","modality":["unknown"],"epistemic":"unknown","intent":"unclear","obs":["RED-011"],"source":{…},"links":[{"rel":"questions","to":"RED-009.a","why":"RED-009 states the flag rules that leave this combination open"}],"evidence":[]}
{"id":"RED-011.c","kind":"conflict","text":"Docs vs command table; see RED-009.","obs":["RED-011"],"source":{…},"links":[{"rel":"about","to":"RED-011.q","why":"conflicts recorded with the observation"},{"rel":"involves","to":"RED-009.a","why":"named in the text"}]}
```

No scenario: the behaviour is not established. Do not turn the question into an assertion with a caveat.

## Worked example 3 — encoding a change

Neutral change: `modify PB-004`: "Per-record OTP issuance cap: if the record already has 5 or more non-expired
OTPs, request-otp does not create a new OTP and does not send an email; it responds 200 with the id of the
most recently issued existing OTP and logs a warning. The cap is skipped entirely when the app runs in dev
mode."

1. `related("PB-004.a")` shows: `PB-004.u` (caveat), `PB-004.c` (conflict about test names "< 9" / "> 9"),
   `PB-004.s1` (scenario "already has 10 non-expired OTPs"), and inverse links from `PB-003.a` (depends-on:
   "fewer than 10"), `PB-002.a`, `PB-027.a`, `PB-037.q`.
2. The native change:

```json
{"ops": [
  {"op": "modify", "observation": "PB-004",
   "set": {"text": "Per-record OTP issuance cap: if the record already has 5 or more non-expired OTPs, request-otp does not create a new OTP and does not send an email; it responds 200 with the id of the most recently issued existing OTP and logs a warning. The cap is skipped entirely when the app runs in dev mode.",
           "title": "Per-record cap of 5 non-expired OTPs"}},
  {"op": "modify", "id": "PB-004.s1",
   "set": {"text": "Given the app is not in dev mode\nAnd a record that already has 5 non-expired OTPs\nWhen request-otp is called for that record's email\nThen the response is 200 with the id of the most recently issued existing OTP\nAnd no new OTP is created\nAnd no email is sent"},
   "repin": true},
  {"op": "repin", "id": "PB-004.u"}
]}
```

3. Left alone on purpose: `PB-004.c` (it quotes test names and the old code threshold; whether it still
   applies needs the source), `PB-003.a` (still says "fewer than 10" — the neutral change did not ask to
   edit it). After commit, `check()` reports `stale-link` for `PB-002.a`, `PB-003.a`, `PB-004.c`, `PB-027.a`,
   `PB-027.u`, `PB-037.q` (verified by running this example). That list is the review queue. `PB-003.a` on
   it is a real inconsistency the change introduced; here `check()` also happens to raise a
   `possible-contradiction` warning for `PB-003.a` / `PB-004.s1` ("10 non-expired" vs "5 non-expired"),
   because the wording is shared. If another branch edits `PB-003.a` meanwhile, merging the two stops with
   `linked-units-changed`.
4. `PB-004.a` has a note line `limit.max non expired otps per record: 10`. It repeats the number from the
   text and nothing keeps it in step: add `"notes": [...]` with the corrected line to the same `set`.
   (Omitted above for length; forgetting it leaves a stale 10 that no check reports.)

## Common mistakes

- Paraphrasing the claim "to make it cleaner" and losing "strictly", "non-expired", "per record and IP".
- Putting uncertainty into the assertion text instead of a caveat unit (it then cannot be resolved separately).
- Forgetting links: an unlinked unit is invisible to the merge when a related unit changes.
- Writing a scenario with example values the claim does not contain.
- Updating the text but not the title, the notes or the scenario that repeat its numbers.
