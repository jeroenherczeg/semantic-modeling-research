# Terminology rules (vocabulary side of the controlled language)

Status: proposal under test, version `terminology-rules-v1`. These rules govern the glossary files in
`glossary/<set>/<repo>.json` and the `terms[]` entries of normalized statements. They say nothing about
sentence syntax. Where a rule is a guess that a later experiment must test, it is marked **(to test)**.

Words used below: a *mention* is a word or phrase in an observation or statement; a *term* is one glossary
entry; a *surface* is a spelling by which a term may be mentioned (its `name` or one of its `aliases`).

---

## 1. Scope: one vocabulary per repo and per context

- R1.1 A term belongs to exactly one repository and one bounded context. Its id is `<repo>:<context>:<Name>`.
- R1.2 There is no global vocabulary. The same word in two repositories is two terms, always
  (`immich:trash:Trash` has nothing to do with any other repo's "trash"). No relation may cross repositories.
- R1.3 A term exists only if evidence supports it: at least one observation id in `evidence`, or a path into the
  pinned repository clone in `notes` ("from repo: `<path>:<lines>`"). If the word occurs but the evidence does not
  say what it denotes, the term is still created, with `status: "ambiguous"` (section 6), never with a guessed definition.

## 2. Term identity

### 2.1 When are two mentions the same concept?

Two mentions denote the same term if and only if ALL of the following hold. A reviewer applies them in order and
stops at the first failure.

1. **Same repo and same context** (section 3).
2. **Same kind** (section 5). A state and the attribute that stores it, a setting and the quantity it influences,
   an operation and the event it emits are never the same term.
3. **Same identity criterion**, per kind:
   - entity / actor: the same set of instances (every X is a Y and every Y is an X);
   - attribute: the same stored field of the same entity AND the same meaning (a field that means two things for two
     kinds of owner is two terms plus one term for the raw field, see R4.4);
   - state: the same entity and the same predicate (the same instances are in the state at every moment);
   - setting / constant: the same configuration key or the same literal at the same code site, same unit;
   - quantity: the same formula or the same stored cell, same sign convention, same unit;
   - operation: the same entry point (endpoint, API method, UI action, job) with the same admissible inputs;
   - event: the same emitted name on the same channel;
   - outcome: the same externally visible result (status, error type, message) for the same class of causes;
   - permission: the same grant checked by the same rule.
4. **Substitution test.** Take every observation in which either mention occurs. Replace one mention with the other.
   If any claim changes truth value, or becomes unverifiable, the mentions are different terms.
5. **Evidence of sameness.** Some source must link the two spellings (the observation uses both for one thing,
   or a doc/code site names one as the other). Similar spelling is not evidence. If criteria 1-4 pass but no source
   links the spellings, do not merge: record the weaker spelling as its own `ambiguous` term with a `may_mean`
   relation (section 6.6).

### 2.2 When must a new term be minted?

A new term is minted when a domain mention (an actor, entity, state, setting, constant, quantity, operation, event,
outcome or permission that a requirement could be about) passes none of the identity tests against existing terms,
and at least one of these holds:
- it occurs in two or more observations; or
- it is a setting, constant or limit (any number with a meaning), a state name, an actor or role, or a permission,
  even if it occurs once; or
- it is an overloaded word (section 4), even if it occurs once.

Mentions that fail all three stay unglossed; a normalizer maps them as `unmapped` (section 7).

### 2.3 Naming convention

- `<repo>`: the manifest key, lower case. `<context>`: lower case, one word, `[a-z][a-z0-9]*`.
- `<Name>`: UpperCamelCase, ASCII letters and digits only, singular.
- Prefer the word the project's own documentation uses; put code identifiers, cell names, config keys, endpoint
  paths and API field names in `aliases`. If only code names it, use the code name.
- A state of an entity that shares its word with something else is named `<Qualifier><Word>` with the qualifier
  saying what kind of thing it is (`StatusTrashed`, `StateAdmitted`, `StageAdmitted`).
- Never put a value in a name (`TrashDays`, not `ThirtyDayTrash`). Values live in `value`.
- Never name a term after the bare overloaded word unless the term IS the disambiguation entry (R4.3).
- `name` is the human-readable form and counts as a surface.

## 3. Bounded contexts

- R3.1 Default: one context per repo. A second context is created only when one of these tests passes:
  - **Homonym test:** a word has two definitions that are each correct inside a coherent area (a mode, a feature, a
    layer, an API surface) and both areas use the bare word. Example: `Rollover overspending` is one menu label with
    different arithmetic in the envelope and in the tracking budget (ACT-001/003 vs ACT-034).
  - **Layer test:** the same concept is exposed by two entry points with different names or different admissible
    inputs (internal action vs public API: ACT-008 vs ACT-009; server state machine vs caller-visible stage:
    TMP-008 vs TMP-011).
  - **Ownership test:** the project itself separates the area (its own module, doc page, or setting section) and
    at least three terms live only there.
- R3.2 A context has an `id`, a `name` and a `description` that states what is inside and, where useful, what is
  outside.
- R3.3 A term used by several contexts is defined in exactly one of them (the one whose sources define it); the
  others refer to it by id. Do not copy a term into a second context to make aliases convenient.
- R3.4 **The same word must be two terms** when the homonym or layer test passes, or when two mentions with the same
  word fail 2.1(3) or 2.1(4). If the two terms land in different contexts they are linked with `homonym`. If they
  land in the same context, R4.3 applies.

## 4. Overloaded words

- R4.1 A word is *overloaded* when, inside one repo, it has two or more meanings that fail the substitution test.
- R4.2 No surface may belong to two terms of the same context. The linter enforces this. Surfaces are compared
  after lower-casing and collapsing whitespace, hyphens and underscores to one space.
- R4.3 For every overloaded word the glossary contains one **disambiguation entry**: a term with
  `status: "ambiguous"`, `ambiguity: "overloaded"`, the bare word as its surface, and one `may_mean` relation per
  candidate meaning. The candidates are ordinary terms with qualified names and qualified surfaces; none of them
  carries the bare word as an alias. A disambiguation entry is defined in the context where the bare word is most
  used; its candidates may live in any context of the repo.
- R4.4 A stored field with two meanings (Actual's `carryover` field: "rollover overspending" on expense categories,
  "auto hold" on income categories, ACT-007) is three terms: the raw field (kind `attribute`) and one term per meaning.
- R4.5 When the bare word appears in an observation, the normalizer may link it to a candidate only if the
  observation itself decides (a qualifier, an identifier, a formula). Otherwise it links the disambiguation entry
  with mapping `ambiguous` (section 7).

## 5. Term kinds

Kept to what the 153 discovery observations need. `kind` is one of:

| kind | what it is | reviewer test | examples in the data |
|---|---|---|---|
| `actor` | who or what acts or is addressed, including roles defined by a relationship | can it be the subject of "may / must / requests"? | Guest, Superuser, Owner, Partner, Worker, ApiCaller |
| `permission` | a named grant, rule or check that decides whether an actor may do something | is it checked, and does failing it refuse the action? | `asset.delete`, elevated permission |
| `entity` | a thing with identity and a lifecycle or content | can you count instances and tell two apart? | Asset, OTP, MFA session, Update, Category |
| `attribute` | a stored or reported field of an entity | is it read or written as a value of one entity? | `deletedAt`, `isTrashed`, `sentTo`, `carryover`, `refreshable` |
| `state` | a named condition of an entity (a value of a status, or a predicate over attributes) | "the X is ..." is true or false at an instant | trashed, deleted, expired, Admitted, verified, hidden |
| `setting` | a value an administrator, user or operator can configure | is there a place to change it without changing code? | `trash.days`, OTP duration, `history.maxInFlightUpdates`, AuthRule |
| `constant` | a hard-coded number or literal with behavioral meaning | does changing it require a code change? | 10 non-expired OTPs, 5 attempts per 180 s, 5 s speculative timeout, 60 months |
| `quantity` | a computed or measured value | is it derived by a formula or count rather than set? | To Budget, category balance, retention window, in-flight count |
| `operation` | something an actor or the system performs: endpoint, API method, UI action, background job | does it have a trigger and an effect? | request-otp, empty trash, hold for next month, AssetDeleteCheck job |
| `event` | a named emitted fact: history event, domain event, websocket message, protocol message | is it written or sent under a name others react to? | UpdateAccepted event, `on_asset_trash`, Acceptance message |
| `outcome` | an externally visible result class of an operation | is it what a caller receives or what is recorded as the result? | Rejection, failure outcome, 400 "Invalid or expired OTP", ResourceExhausted |

Rules for kinds:
- R5.1 `setting` and `constant` carry a `value` object: `{"default"| "value", "min", "max", "unit", "key", "scope"}`
  with only the members the evidence gives. `unit` is mandatory (`"none"` for booleans, flags and enumerations).
  A number with no evidenced unit gets `"unit": "unknown"` and the term is `ambiguous`.
- R5.2 The distinction setting / constant is itself evidence-bound: if the evidence does not say whether a number is
  configurable, use `constant` and say so in `notes`.
- R5.3 Kinds were deliberately not added for: UI element, file, error message text, test, document. Error classes
  are `outcome`; files are `entity`.
- R5.4 If a concept fits two kinds, prefer in this order: state over attribute when observations speak of entities
  "being" it; quantity over attribute when a formula is given; outcome over event when a caller receives it.
  Record the choice in `notes`. (Judgment call; expected source of disagreement between glossary authors.)

## 6. Relations

`relations[]` entries are `{"type", "to", "note"}`; `to` is a term id of the same repo. `note` is mandatory for
`related`, `distinct_from`, `conflicts_with` and `homonym`. Each type has a test:

### 6.1 `synonym` (exact synonym)
Two *terms* (ids) with identical extension and identical definition up to wording.
**Test:** 2.1(1-5) pass except that the two terms are defined in different contexts, or a merge is pending.
Inside one context exact synonyms are NOT kept as two terms: they are merged and the second spelling becomes an alias.
So `synonym` should be rare; each one is a merge candidate for a human.

### 6.2 alias (surface form of the same term)
Not a relation between terms but the `aliases[]` list: another spelling of the same term: inflection aside,
abbreviation, code identifier, config key, cell name, endpoint, API field name, doc label.
**Test:** 2.1 passes in full, including evidence of sameness (2.1(5)).
Inflections, plural, case and hyphenation do not need to be listed.
An alias must be attested: the spelling occurs in an observation of that repo or in a cited repo source. Spellings
the glossary author finds natural but no source uses are not aliases (checked mechanically for `discovery-v1`). The relation type `alias_of` exists only for
versioning: a retired id that now points to its successor (section 9).

### 6.3 `subtype_of`
Every instance of A is an instance of B and A adds a condition.
**Test:** "every A is a B" is true; "every B is an A" is false; every claim about all B holds for A.
The third clause matters: `IncomeCategory subtype_of Category` holds; an API method that rejects inputs the
internal action accepts is NOT a subtype of that action (claims about the action's inputs fail for it).

### 6.4 `related` (related, not confusable)
A's definition needs B to be understood (B appears in A's definition, A is a state/attribute/setting of B, A
triggers B), and nobody would substitute one for the other.
**Test:** different kind, or same kind with clearly different identity criterion; substitution produces nonsense
rather than a plausible false statement.
Structural special case: `state_of` (A is a state or attribute of entity B). Test: "a B is A" or "a B has A" is well-formed.

### 6.5 `distinct_from` (related but distinct; never merge)
A and B are plausibly confused: they share a word, a number, a stored field, or an observation says they are
conflated, yet they fail 2.1(3) or 2.1(4).
**Test:** substitution yields a *plausible but false* statement. Every pair covered by section 8 gets this relation.
A `distinct_from` relation is a standing veto on merging.

### 6.6 `may_mean` (from an ambiguous term to a candidate)
Used only on terms with `status: "ambiguous"`. Lists what the word could denote.
**Test:** at least one observation uses the word where the candidate reading is possible.

### 6.7 `homonym` (same word in another context)
A and B have a surface in common (after normalization) and live in different contexts of the same repo, with
different definitions.
**Test:** shared surface + substitution test fails. If the substitution test passes, the relation is `synonym`.
Because of R4.3 the bare word itself is owned by the disambiguation entry, so "shared surface" also holds when both
terms are `may_mean` candidates of the same disambiguation entry (state `Admitted` / stage `ADMITTED`).

### 6.8 `conflicts_with` (conflicting definitions)
Two terms, or one term and a source, give definitions that cannot both be true of the same thing.
**Test:** two sources (doc vs code, test title vs assertion, comment vs behavior) each state or imply a definition,
and one instance exists that falls under one definition and not the other.
When both definitions are attached to one word and it is not possible to say which is intended, there is ONE term
with `status: "conflicting"`, both definitions quoted in `definition` (as "A: ... / B: ..."), and sources in `notes`.
`conflicts_with` between two terms is used when each definition has its own term.

### 6.9 Status values
- `approved`: one definition, supported by evidence, no source disagrees.
- `ambiguous`: the meaning is not determinable. Field `ambiguity` says why: `"overloaded"` (R4.3: several known
  meanings, the bare word does not select one) or `"undetermined"` (the evidence uses the word without saying what
  it denotes, or does not fix its boundary). **Test:** can a reviewer decide for a fresh instance whether it falls under the
  term using only the cited evidence? If no, ambiguous.
- `conflicting`: sources disagree (6.8). **Test:** two citations, two incompatible readings.
`approved` here means "approved by the glossary author under these rules"; no domain owner has approved anything.

## 7. Mapping labels (normalizer linking a word in a statement to a term)

Each `terms[]` entry is `{"surface", "concept", "mapping", "note"}`. Decide in this order; take the first that applies.

1. **`exact`**: the surface equals the term's `name` (ignoring case, plural, inflection, hyphenation) and the
   term is `approved` or `conflicting`, and the context fits (the observation is about that context's subject).
2. **`alias`**: the surface equals one of the term's `aliases` under the same normalization, same conditions.
   Also `alias` when the surface is an unlisted but purely grammatical variant of an alias. A normalizer must not
   decide that an unlisted paraphrase is an alias; that is `related` or `unmapped` plus a proposal (section 10).
3. **`ambiguous`**: (a) the surface matches a term with `status: "ambiguous"`, and the observation does not select
   a candidate; or (b) the surface matches surfaces of two or more terms across contexts and the observation does not
   say which context applies. `concept` is the disambiguation entry's id in case (a), and the most likely candidate
   in case (b), with all candidate ids listed in `note`. An entry in the statement's `ambiguities` is mandatory.
   If the observation DOES select a candidate (by qualifier, identifier, formula, or because it explains the
   distinction), map to the candidate with `exact`/`alias` and say in `note` what selected it.
4. **`subtype`**: no term denotes the mention, but the mention is strictly narrower than an existing term (passes
   6.3 with the term as B). `concept` is the broader term; `note` states the narrowing condition in the
   observation's own words. The statement must still read correctly if the narrowing condition is kept in the text.
5. **`related`**: no term denotes the mention and it is not narrower than any term, but a term is needed to
   understand it (6.4). `concept` is that term; `note` says how the mention differs. `related` never licenses
   substitution: tools must not treat two statements as being about the same concept because of a `related` link.
6. **`unmapped`**: none of the above. `concept` is `new:<repo>:<context>:<Name>` following 2.3; `note` gives a
   one-sentence candidate definition taken from the observation only. Section 10 applies.

Further rules:
- R7.1 Never choose a term because it is the closest available. A wrong `exact` is worse than an honest `unmapped`.
- R7.2 Mapping to a term with `status: "conflicting"` is allowed with `exact`/`alias`, but the statement gets an
  `ambiguities` entry naming the conflict, unless the observation itself states which reading it uses.
- R7.3 A statement's `text` uses the term's `name` or an alias; it does not use the bare overloaded word when a
  qualified candidate was selected.
- R7.4 Words that are not domain concepts (HTTP verbs, "request", "response", "error" in the generic sense, numbers)
  are not linked.

**Must be flagged for human clarification** (an `ambiguities` entry or a row in the normalizer's notes):
every `ambiguous` mapping; every mapping to a `conflicting` term (R7.2); every `unmapped` mention whose kind would
be setting, constant, state, actor or permission; every `related` mapping; any `subtype` narrowing that occurs in
two or more observations (it should probably be a term); any case where two terms both matched as `exact`/`alias`.

## 8. What may never be merged automatically

Automatic means: by a tool, or by a normalizer without a recorded human decision. Each class below is a
standing `distinct_from`. The analogues are from the discovery data.

| class (textbook form) | real analogue | why merging breaks requirements |
|---|---|---|
| principals: Customer / AuthenticatedUser / UserAccount / Visitor | PocketBase: `Guest`, `Caller` (who sent the request), `AuthenticatingRecord` (who is being logged in), `Superuser`, `ImpersonationTarget` (PB-019, PB-031, PB-034). Immich: `Caller`, `Owner`, `Partner`, `AlbumMember`, `SharedLinkHolder`, `Admin` (IMM-004, IMM-038). Temporal: `ApiCaller`, `ClientSdk`, `Worker` (TMP-012, TMP-013) | PB-019 is only expressible with two principals in one request; IMM-038 notes actor == owner only as a consequence of another rule |
| a state vs the attribute that seems to store it vs a derived flag | Immich: status `trashed` vs API field `isTrashed` vs `deletedAt` set (IMM-008, IMM-032) | an offline asset is `isTrashed` and not status trashed; restore and empty act on status |
| one stored field, two meanings | Actual: `carryover` = rollover overspending (expense) / auto hold (income) (ACT-007) | read from different months, different arithmetic |
| the same label in two modes | Actual: "Rollover overspending" envelope vs tracking (ACT-034); category balance in both | tracking also rolls surpluses |
| a setting vs the effective value derived from it | Immich: `trash.days` vs retention window (0 when trash disabled, IMM-016). Actual: manual hold vs automatic hold vs selected hold (ACT-006, ACT-014) | API reports one, arithmetic uses the other |
| a flag vs the amount it produces | Actual: auto-hold flag vs automatic hold amount (ACT-012: flags set while amount is 0) | |
| the same operation through two entry points | Actual: internal hold action vs API `holdBudgetForNextMonth` (ACT-008/009); `setBudgetCarryover` API vs UI (ACT-013) | different admissible inputs |
| sibling operations with one user-facing description | Actual: copy last month (whole month) vs (group) (ACT-023). Immich: restore all vs restore by ids (IMM-009/010) | differ on edge cases and on what `count` means |
| negative outcomes | Temporal: worker rejection vs server rejection on the worker's behalf vs admission refusal vs abort vs failure outcome vs Workflow Task failure (TMP-002, TMP-014, TMP-016, TMP-017, TMP-021, TMP-023) | different durability, dedup and retry behavior |
| a state machine state vs a caller-visible stage vs a history event of the same name | Temporal: state `Admitted` / stage `ADMITTED` / `UpdateAdmitted` event; same for Accepted, Completed (TMP-008, TMP-010, TMP-011, TMP-037) | a caller waiting for ACCEPTED may get COMPLETED; an Admitted Update normally has no Admitted event |
| logical vs physical end of life | PocketBase: OTP expired vs OTP purged (PB-008). Immich: status `deleted` vs row removed vs file removed (IMM-002, IMM-023) | up to an hour, or unbounded, apart |
| two numbers that happen to be equal | PocketBase: OTP duration default 180 s vs OTP attempt window 180 s (PB-006, PB-009); Actual: "12 months" auto-hold span vs 12-month minimum horizon (ACT-011) | one changes, the other does not |
| a hard-coded limiter vs a configurable limit of the same kind | PocketBase: OTP attempt limiter vs rate limit rules (PB-009 vs PB-036) | different exemptions |
| a job and an event with one name | Immich: `AssetDelete` job vs `AssetDelete` event (IMM-002, IMM-021) | |
| record kinds sharing the word "record"/"password"/"duration" | PocketBase: auth record / OTP record / MFA record; record password / OTP password | PB-024 "an expired record is deleted" is about the MFA record |
| the same word in two repositories | Temporal "Completed", PocketBase "expired", Immich "deleted" ... | R1.2 |

Also never automatic: merging an `ambiguous` term into a candidate; resolving a `conflicting` term; turning a
`subtype`/`related` mapping into `exact`; merging terms of different kinds.

## 9. Versioning (proposed rules; to test)

### 9.1 What is versioned
- The **glossary set** has a label (`discovery-v1`) and, per repo file, a SHA-256 of the file bytes, both in `VERSION.json`.
- Each **term** has `rev` (integer, starts at 1): the revision of its *meaning*. A term's identity is its `id`;
  its meaning at a point in time is `(id, rev)`.
- A statement pins what it was interpreted with: `glossary_version` = the SHA-256 of its repo's glossary file as
  listed in `VERSION.json` (FORMAT.md section 3), and, per `terms[]` entry, optionally `rev`. If `rev` is absent it is
  recovered from the pinned file.

### 9.2 Kinds of change, with tests

| change | test | effect on term | effect on statements that reference it |
|---|---|---|---|
| **editorial** | no instance, real or constructible from the evidence, moves in or out of the term; no value, unit, bound or scope changes | `rev` unchanged | none; still valid (hash differs, meaning does not) |
| **alias added** | new surface, identity unchanged | `rev` unchanged | none for linked statements; statements with `unmapped`/`ambiguous`/`related` mappings in that context are re-checked |
| **alias removed** | a surface is found to belong elsewhere | `rev` unchanged | statements whose `surface` is that alias are `stale` |
| **evidence added** | more obs ids, same meaning | `rev` unchanged | none |
| **definition change** | some instance moves in or out, or `value` (default, bound, unit, scope) changes, or `kind` changes | `rev` + 1; previous definition kept in `history[]` as `{rev, definition, value, changed_in}` | every statement pinned to the older `rev` is `stale`: not wrong, but not trusted until re-reviewed. No automatic rewrite |
| **status change** approved -> ambiguous / conflicting | new evidence breaks the definition | `rev` + 1 | `stale`; mapping is downgraded to `ambiguous` on re-review |
| **status change** ambiguous / conflicting -> approved | a human decision, recorded in `notes` with who and on what evidence | `rev` + 1 | `stale`; re-review may upgrade the mapping |
| **rename** | new `id` (name or context), definition and extension identical | old id stays as a tombstone: `status` unchanged, `deprecated: true`, one relation `alias_of` -> new id; new term starts at the old `rev` | rewritten mechanically; no review; statement keeps a `migrated_from` trace |
| **split** | one term becomes two or more, each narrower | old id becomes a disambiguation entry (`ambiguous`, `ambiguity: "overloaded"`, `deprecated: true`) with `may_mean` to the new terms | `stale`; mapping becomes `ambiguous` until a human or a re-run picks a candidate from the observation |
| **merge** | two terms become one | both old ids become tombstones with `alias_of` -> merged term | mechanical rewrite only if the two were `synonym` (identical extension); otherwise the merged definition is broader for one side and those statements are `stale` |
| **retire** | term no longer supported by any evidence | `deprecated: true`, no successor | `stale`; mapping becomes `unmapped` |

- R9.3 Ids are never reused and never deleted. A tombstone is forever.
- R9.4 A statement is **current** if every term it references has, in the newest glossary, the same `(id, rev)` as in
  the pinned one, after following `alias_of`. Otherwise it is **stale**. Staleness is computed mechanically from two
  glossary files; it never needs the statement text.
- R9.5 A stale statement keeps its old pin until someone re-interprets it against the observation; re-pinning without
  re-reading the observation is forbidden. **(to test: how many statements one definition change invalidates,
  and whether re-review of stale statements converges.)**
- R9.6 The source observation outranks the glossary. If a definition change makes a statement say something the
  observation does not, the statement is wrong and is redone; the observation is never reinterpreted to fit.
- R9.7 A change of the set label (`discovery-v1` -> `v2`) is required for any definition change, split, merge,
  retire or status change; editorial changes and added aliases/evidence may keep the label but change the hash.
- R9.8 Known weakness: the editorial / definition-change test asks whether "some instance moves", which the author
  judges. Two maintainers may classify the same edit differently. **(to test.)**

## 10. Procedure when a normalizer finds no term that fits

1. Apply section 7 in order. Do not stretch an existing term.
2. Map `unmapped` with a `new:<repo>:<context>:<Name>` id. Reuse the same `new:` id for the same concept in every
   statement of that run (checked by 2.1).
3. Write a proposal record (in the normalizer's notes, or `glossary/<set>/proposals.jsonl` if the lead provides one):
   `{"proposed_id", "kind", "definition" (from the observation only), "surfaces", "evidence": [obs ids],
   "nearest_terms": [ids considered and why each was rejected], "question" (what a human must decide, if anything)}`.
4. The normalizer does NOT edit the glossary. The glossary it pinned stays the glossary of that run.
5. A glossary maintainer reviews proposals in batch: (a) duplicate of an existing term -> add an alias (no `rev`
   change); (b) genuinely new and it meets 2.2 -> mint, `rev` 1; (c) evidence too thin -> mint as `ambiguous`;
   (d) not a domain concept -> reject, and say so in the proposal.
6. After the batch a new glossary hash exists. Statements with `unmapped` mappings are re-run for mapping only
   (their text does not change); everything else stays pinned to the old hash and is current by R9.4.
7. Two normalizers proposing different names for one concept is expected. The maintainer picks by 2.3 and records
   the other spelling as an alias only if it appears in a source; invented spellings are discarded.

## 11. Glossary file fields (in addition to FORMAT.md section 4)

Per term, optional unless stated: `rev` (required, integer), `ambiguity` (required when `status` is `ambiguous`),
`value` (required for `setting` and `constant`), `deprecated`, `history`.
Relation types allowed: `synonym`, `alias_of`, `subtype_of`, `related`, `state_of`, `distinct_from`, `may_mean`,
`homonym`, `conflicts_with`.
The linter (`glossary/glossary_lint.py`) checks format, id uniqueness, id/context consistency, kinds, statuses,
relation types and targets, surface uniqueness per context (R4.2), that ambiguous terms carry `ambiguity` and that
overloaded ones carry `may_mean`, that settings/constants carry `value.unit`, and the hashes in `VERSION.json`.

## 12. Known gaps of these rules

- Granularity is not fixed by any test: whether each enum value, each error type and each of eleven state-machine
  states is a term is the author's call (2.2 only gives a floor).
- 2.1(5) (evidence of sameness) depends on how carefully observations were worded; an observation author who
  paraphrases freely manufactures false aliases or false distinctions.
- The context tests (R3.1) can be satisfied by several different cuts of the same repo.
- `related` vs `distinct_from` and `state` vs `attribute` vs `quantity` rest on judgment.
- Negated and grouped states ("non-expired", "not yet accepted", "visible") are sometimes terms and sometimes not.
