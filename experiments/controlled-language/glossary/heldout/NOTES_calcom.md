# Held-out glossary notes: calcom, outline, medusa

Author: outside glossary author, rules `terminology-rules-v1` (frozen, followed as written).
Input: 15 observations per repo from `observations/_heldout/sample.jsonl`. Files: `calcom.json`, `outline.json`,
`medusa.json`. Lint (`glossary_lint.py heldout --observations observations/_heldout/sample.jsonl`): 0 errors and
0 warnings in these three files; the only error reported is the missing `VERSION.json`, which the lead generates.

The repository clones were consulted four times, read-only (grep), never executed:
calcom `packages/prisma/schema.prisma:42-53` (enums SchedulingType, PeriodType), calcom `packages/lib/constants.ts:240`
(DEFAULT_GROUP_ID), outline `server/queues/tasks/` (task file name), medusa
`packages/modules/promotion/src/services/promotion-module.ts:375` (lock_timeout literal).

## 1. Counts

| | calcom | outline | medusa |
|---|---|---|---|
| contexts | 1 (`slots`) | 1 (`documents`) | 1 (`checkout`) |
| terms | 76 | 94 | 98 |
| actor | 7 | 9 | 8 |
| permission | 0 | 17 | 0 |
| entity | 17 | 13 | 26 |
| attribute | 7 | 7 | 8 |
| state | 8 | 10 | 14 |
| setting | 15 | 0 | 3 |
| constant | 6 | 9 | 5 |
| quantity | 7 | 1 | 6 |
| operation | 9 | 19 | 11 |
| event | 0 | 4 | 10 |
| outcome | 0 | 5 | 7 |
| status approved | 62 | 83 | 82 |
| status ambiguous (overloaded / undetermined) | 12 (5 / 7) | 10 (7 / 3) | 14 (6 / 8) |
| status conflicting | 2 | 1 | 2 |
| aliases | 40 | 41 | 42 |
| rel `distinct_from` | 29 | 31 | 34 |
| rel `may_mean` | 14 | 21 | 14 |
| rel `related` | 17 | 9 | 1 |
| rel `state_of` | 11 | 15 | 15 |
| rel `subtype_of` | 9 | 3 | 6 |
| rel `conflicts_with` | 0 | 1 | 0 |
| rel `synonym`, `homonym`, `alias_of` | 0 | 0 | 0 |
| terms whose only or additional source is a repo path | 3 | 1 | 1 |

All 45 observations are cited by at least one term.

## 2. Overloaded words (disambiguation entries, R4.3)

- calcom (5): `interval` (alignment interval / env fallback setting / time span of a booking), `rolling window`
  (period type ROLLING / period type ROLLING_WINDOW), `limit` (future booking limit / booking-count limit / duration
  limit), `period` (limit period / period type / periodDays), `time zone` (booker / event schedule / host /
  restriction schedule).
- outline (7): `published` (document state / share flag), `deleted` and `delete` (soft-deleted / permanently deleted /
  operation / ability / event), `member` (Member role / collection member), `update` (documents.update / update
  ability / collection-level updateDocument), `restore` (endpoint / three modes / ability), `unarchive` (mode /
  ability), `documents.empty_trash` (operation / event).
- medusa (6): `pending` (order status / webhook action), `captured` (webhook action / order payment_status / provider
  status), `pending_authorization` (session status / webhook action), `requires_more` (session status / webhook
  action), `completed` (cart / payment collection status / workflow run), `lock timeout` (3 s row-lock wait / 30 s
  cart-lock wait).

Conflicting terms: calcom `reservation lifetime` (code 5 min vs doc 10 min), calcom `restriction schedule gate` (test
vs hard-wired false); outline `empty trash operation` (UI text vs server), plus a `conflicts_with` pair for unpublish
(API policy 403 vs model idempotent); medusa `inventory reservation` (doc per variant vs code per line item and
inventory item), medusa `payment not required` (doc "zero and covered" vs code predicate).

## 3. Rule gaps hit, and what I chose

1. **Normalization collapses a code identifier onto a prose phrase (R4.2).** calcom `ROLLING_WINDOW` (an enum value)
   and "the rolling window" (CAL-029, said of period type ROLLING) normalize to the same surface. The candidate term
   for the enum value therefore cannot carry its own identifier as an alias. Chosen: disambiguation entry
   `rolling window` owning both spellings; candidates named `period type ROLLING` and `period type ROLLING_WINDOW`.
   Same effect in medusa: `lock_timeout` (database setting) and "lock timeout" (prose, also used for another lock).
2. **Enum values of a setting or field have no kind.** calcom scheduling type COLLECTIVE / ROUND_ROBIN, period type
   ROLLING / ROLLING_WINDOW, limit units PER_DAY..PER_YEAR; medusa webhook action values. Chosen: values of an
   event-type setting as `state` of the event type; webhook action values as `event` (a named protocol message);
   limit units only inside the `value.scope` and definition of the limit, not as terms. Three different treatments
   for one construct; another author will differ.
3. **Collective words.** "buffers" (both before and after buffer), "campaign budget" (usage and spend type),
   "intermediate events" (six webhook actions). The rules offer only alias, subtype or disambiguation entry. A
   disambiguation entry would force an `ambiguous` mapping where the meaning is clear (both). Chosen: an approved
   umbrella term with the members as `subtype_of` (buffers, intermediate events), or one term with both spellings as
   aliases (campaign budget; strictly the aliases are subtypes).
4. **Roles relative to one query or one relationship** (calcom requested vs booked event type; outline parent,
   descendant). Section 5 covers roles only for actors. Chosen: `entity` with `subtype_of` the base entity. The
   third clause of 6.3 holds, but "instance" is relative to a query, which the identity criterion does not foresee.
5. **Feature gate.** calcom `checkRestrictionScheduleEnabled` is neither a setting (hard-wired) nor a permission.
   Chosen: `constant`, value false, status `conflicting` (test enables it through another mechanism).
6. **A word shared by an operation, the ability checked for it and an event** (outline restore, unarchive, delete,
   update; `documents.empty_trash`). Section 8 lists "a job and an event with one name" but not
   operation vs permission. R4.3 then demands a disambiguation entry per verb. I made entries for the verbs where both
   an operation term and an ability term exist (restore, unarchive, delete, update) and for the endpoint/event name.
   For abilities that have no operation term (archive, share, move, comment, read, download, unsubscribe) I qualified
   the name ("archive ability") and did NOT list the bare verb as alias; the bare verb is then unowned. The floor of
   2.2 (permission, even once) produced 15 ability terms from one matrix observation (OUT-013).
7. **Outcome known only by a status code.** 2.3 forbids values in names and asks for the project's word; the
   observations give only "403", "404", "400". Chosen: `403 rejection`, `404 response`, `400 rejection` with the
   number as alias. Identity criterion "same result for the same class of causes" is not met strictly: 403 covers
   several causes; 404 covers two unrelated ones.
8. **A conflict about behavior, not about what a word denotes.** 6.8 and status `conflicting` are defined for
   definitions. CAL-018 (5 vs 10 minutes), CAL-040 (gate), OUT-032 (UI text vs server), MED-008 (predicate) are
   conflicts about a value or behavior. Chosen: attach the conflict to the term whose definition contains the
   disputed value (a quantity, the gate constant, the operation, a state named by me). For MED-008 the conflicting
   term had no name in any source; I invented `payment not required`.
9. **Conflict between a comment and code with no term to carry it** (CAL-033: comment says the limit must be
   checked, code skips it; MED-029: possible conflict, unresolved). Chosen: no conflicting term; recorded in `notes`
   (CAL-033) and as `ambiguous/undetermined` on the outcome whose boundary is open (MED-029).
10. **`may_mean` on an `undetermined` term.** 2.1(5) prescribes it for a weaker spelling; 6.6 allows it on any
    ambiguous term; the linter requires it only for `overloaded`. Used once (medusa `shopper` -> client, storefront).
11. **A term defined only by an observation that is not in the sample.** calcom "reserved slots" appears only in a
    `conflicts` field pointing to CAL-016 (not sampled). Chosen: mint as state with the citing observation as evidence.
12. **Negated or complementary state** (rules section 12 already lists it): outline "published document" is defined
    only as not-draft; minted because five observations use it.
13. **Alias attestation scope.** 6.2 says "occurs in an observation of that repo". I accepted any field of the
    observation (claim, uncertainty, conflicts, hard_to_model, detail, evidence quotes), checked mechanically. Several
    aliases exist only in `detail` or in a `hard_to_model` remark (for example `booker tz`, `content rollback`,
    `retention_days`), that is, in the observer's shorthand and not the project's wording.
14. **A setting whose `value` is not given.** R5.1 requires `unit` only; outline per-run limit and calcom buffers
    carry a unit and no number. Allowed by the linter; R5.1 does not say whether such a term may be `approved`. I kept
    them approved when the unit and scope are evidenced.
15. **Actor vs event.** medusa "provider webhook" is called an actor by MED-035 and is a message. R5.4 gives no
    preference for this pair. Chosen: actor, with `webhook action` as its attribute and action values as events.
16. **Homonym relation unusable with one context.** With one context per repo (R3.1 default) every same-word pair goes
    through R4.3; `homonym` and `synonym` were never used.

## 4. Constructs these repositories have that the terminology rules do not cover

- Derived state without a stored status (outline: three nullable timestamps, overlapping predicates isDraft, isActive,
  isDeleted). The kinds force a choice per predicate; the product state "archived and deleted" has no term.
- State-by-ability matrices (OUT-013) and policies composed of other policies (updateDeprecatedReason = unarchive OR
  restore). A permission defined as a formula over other permissions has no relation type (used prose).
- One endpoint with modes selected by state or by the shape of the request (OUT-022 documents.restore, OUT-015
  reason-only update). Modes were minted as operations; the "same entry point" criterion of 2.1(3) would make them
  one term.
- Pipelines and step order (calcom subtract, aggregate, generate, filter; medusa workflow sequence, parallel group,
  hooks, compensation). Steps are operations, but order, parallelism and compensation are not vocabulary.
- Lookup tables and precedence lists as values (calcom alignment table, time-zone precedence). Stored as a list in
  `value.value` and as a quantity with a prose rule.
- Rules that hold only on one path (calcom read path vs write path; medusa subscriber vs direct workflow call). The
  layer test of R3.1 could justify a second context in each case; I kept one context and used `distinct_from`,
  because fewer than three terms would live only in the second context.
- Two-entity cross parameters (calcom buffers of booked and requested event type summed crosswise).
- Tagged-union responses (medusa HTTP 200 with type cart or order): outcome terms exist, the discriminator is an
  attribute; "error reported as success" has no place in the outcome kind's test.
- Workflow hooks (medusa beforePaymentAuthorization, orderCreated), locks and lock TTLs, database transactions as a
  precondition, event priority. Locks were minted as entities, the rest left in definitions.
- Documented absence of an invariant (MED-011) and open questions (OUT-036): nothing to gloss; no term carries them.
- Test fixture numbers (3000, 2395, 100 ms, stock 10, 25 and 60 days): numbers with a meaning under 2.2 read
  literally; I did not mint them.
- Edition-dependent behavior (calcom open-source snapshot with a stubbed gate).

## 5. Judgment calls

About 41, counted as decisions where the rules allowed more than one outcome:

- Context cuts: 3 (one context per repo although the layer test could pass in calcom and medusa, and the
  operation/ability split in outline).
- Kind choices: 11 (enum values three ways; feature gate; provider webhook; webhook subscriber and Payment Module
  as actors; blocked window and limit-period time zone as quantities; frequency and showOptimizedSlots as settings;
  manage_inventory and allow backorder as settings; cart lock as entity; reserved slot as state next to reservation
  as entity; outline trash as entity).
- Merge or split: 10 (child and descendant merged; share and public share link merged; user and group membership
  merged; cart and order line item merged; usage and spend budget merged; storefront, client and shopper kept apart;
  reservation and reserved slot kept apart; team and workspace kept apart; ROLLING and ROLLING_WINDOW kept apart on
  repo evidence although the observations may have conflated them; unpublish split by entry point).
- Status choices: 9 (frequency, accepted booking, full, ROLLING_WINDOW, collection member, inventory kit,
  compensation, payment_requires_more_error as ambiguous; where to hang each of the five conflicts counted as one).
- Granularity: 5 (15 abilities minted; 7 webhook actions minted; limit units not minted; cleanup task constants from
  `detail` minted; fixture numbers and workflow hooks not minted).
- Naming: 3 (names invented where no source names the concept: `payment not required`, `displayed purge delay`,
  `API caller`; status-code outcome names).

## 6. Problems recorded honestly

- Term counts (76 / 94 / 98 for 15 observations each) are high. The 2.2 floor (every setting, constant, state name,
  actor, permission, overloaded word, even once) drives this; 148 of the 268 terms (48 / 48 / 52) have exactly one evidence id.
- 18 terms are `ambiguous/undetermined` and a few more carry a name of my own making; a normalizer mapping to them
  inherits that.
- Evidence of sameness (2.1(5)) was often decided by one sentence of the observer (for example "trashed" = "deleted"
  via OUT-035), which is the weakness section 12 of the rules names.
- The alias check I ran is substring based after normalization; short aliases (`range`, `group`, `total`, `action`,
  `session`, `link`, `location`, `parent`) are attested but will also match unrelated occurrences when a normalizer
  searches for them.
- I did not verify the observations against the repositories beyond the four lookups listed above.
