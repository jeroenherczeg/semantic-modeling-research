# Change normalization notes: medusa

Inputs: `input_changes.jsonl` (12 changes: 9 add, 3 modify). Outputs: `statements_B.jsonl` (no glossary), `statements_C.jsonl` (glossary `heldout-v1`, sha256 `a8b448142e7d05896bc4ab3d5f68da42524206bbb3e68ec76d78c8c8efb382b7`).

## Counts

- changes: 12; statements: 35 (same sids in B and C)
- by change status: new (add) 14, unchanged 10, modified 9, carried 1, added 1
- modified statements by kind: content 3, status-only 6
- patterns: ubiquitous 11, conditional 9, event 7, ordering 4, state 1, invariant 1, open-question 1, transition 1
- modality: MUST 29, MUST NOT 4, UNKNOWN 1, MAY 1
- confidence B: {'high': 15, 'medium': 20}; C: {'high': 15, 'medium': 20}
- assumptions: 16; ambiguities: 25 in B, 29 in C; statements with `[[ ]]`: 2
- statements whose text differs between B and C (`text_b` present): 6

## Statements per change

| change_id | op | statements | new/modified/added | unchanged | carried |
|---|---|---|---|---|---|
| K139.b.MED-X09 | add | 2 | new 2 | 0 | 0 |
| K021.b.MED-X02 | add | 1 | new 1 | 0 | 0 |
| K145.a.MED-X06 | add | 1 | new 1 | 0 | 0 |
| K107.b.MED-X05 | add | 3 | new 3 | 0 | 0 |
| K021.a.MED-035 | modify | 6 | modified 1 | 5 | 0 |
| K035.a.MED-025 | modify | 9 | modified 7, added 1 | 0 | 1 |
| K107.a.MED-X04 | add | 1 | new 1 | 0 | 0 |
| K005.a.MED-X01 | add | 1 | new 1 | 0 | 0 |
| K122.a.MED-X07 | add | 1 | new 1 | 0 | 0 |
| K098.a.MED-X03 | add | 3 | new 3 | 0 | 0 |
| K035.b.MED-035 | modify | 6 | modified 1 | 5 | 0 |
| K139.a.MED-X08 | add | 1 | new 1 | 0 | 0 |

## Mapping labels (C)

| label | term occurrences | share | occurrences in new/modified/added statements only | share | distinct (surface, concept) |
|---|---|---|---|---|---|
| exact | 84 | 60.0% | 49 | 57.0% | 30 |
| alias | 31 | 22.1% | 17 | 19.8% | 13 |
| subtype | 5 | 3.6% | 3 | 3.5% | 4 |
| related | 7 | 5.0% | 5 | 5.8% | 4 |
| ambiguous | 0 | 0.0% | 0 | 0.0% | 0 |
| unmapped | 13 | 9.3% | 12 | 14.0% | 11 |
| total | 140 | | 86 | | 62 |

**subtype** (to be confirmed by a human):

- `explicit completion` -> `medusa:checkout:OpCompleteCart`: narrowing: 'explicit' completion (requested after the webhook, as opposed to the completion the webhook itself triggers)
- `items not requiring shipping` -> `medusa:checkout:LineItem`: narrowing: 'not requiring shipping' (the complement of the flag medusa:checkout:RequiresShipping); 'item' of a cart is read as line item (listed alias 'cart item')
- `lock that the payment webhook workflow holds on the cart id` -> `medusa:checkout:CartLock`: narrowing: the lock on the cart id 'that the payment webhook workflow holds' (the term also covers the lock as taken by cart completion). Rests on reading 'payment webhook workflow' as the webhook workflow; the glossary constant for its lifetime is medusa:checkout:CartLockTtl (glossary value 120 seconds), which the claim does not name
- `usage-type budget` -> `medusa:checkout:CampaignBudget`: narrowing: 'usage-type' budget (the term's notes call usage-type and spend-type budgets subtypes; the listed alias is 'usage budget', not 'usage-type budget')

**related** (to be confirmed by a human):

- `TTL` -> `medusa:checkout:CartLockTtl`: added in C: the 'TTL' figure in the parenthesis of the cart-id lock; the claim does not define 'TTL' (the term is the lifetime of the cart lock once acquired). Glossary value: 120 seconds
- `timeout` -> `medusa:checkout:CartLockTimeout`: added in C: the 'timeout' figure in the parenthesis of the cart-id lock; the claim does not define 'timeout' (the term is the maximum wait to acquire the cart lock in the webhook workflow; bare 'lock timeout' is the ambiguous medusa:checkout:LockTimeout). Glossary value: 30 seconds
- `webhook processing` -> `medusa:checkout:OpProcessPayment`: the processing of the webhook as a whole, whose failure is at issue; the term is the workflow that does it; unlisted phrase (it occurs in the term's definition)
- `what the cart currently costs` -> `medusa:checkout:CartTotal`: unlisted paraphrase; probably the cart total at the time of the check, but the claim does not use the word 'total' and 'currently' is not tied to a moment

## Proposals for unmapped mentions (terminology.md section 10)

- `new:medusa:checkout:AmountHeldByPaymentProvider` | surfaces: "amount held by the payment provider" | evidence: MED-X01 | Candidate definition: the amount that the payment provider holds for the cart's payment. Nearest terms: medusa:checkout:SessionAmount ('what gets authorized/captured'), medusa:checkout:AuthorizedAmount; two candidates and the claim uses neither word
- `new:medusa:checkout:CartId` | surfaces: "cart id" | evidence: MED-X02 | Candidate definition: the identifier of a cart, on which the lock is held. Nearest: medusa:checkout:CartLock ('the lock on the cart id')
- `new:medusa:checkout:DatabaseTransaction` | surfaces: "database transaction" | evidence: MED-025 | Candidate definition: the database transaction inside which promotion usage registration has to run. No glossary term (it occurs only inside the definition of medusa:checkout:OpRegisterUsage)
- `new:medusa:checkout:LimitGuard` | surfaces: "limit guards" | evidence: MED-025 | Candidate definition: the checks that apply the usage limits after usage totals are re-read under the row locks. Nearest: medusa:checkout:PromotionUsageLimit (the limit, not the check)
- `new:medusa:checkout:MajorOperation` | surfaces: "major operation" | evidence: MED-X03 | Candidate definition: one of the main steps of cart completion, among which payment authorization is ordered. No term; the phrase occurs only inside the definition of medusa:checkout:OpCompleteCart ('authorizes payment as the last major operation')
- `new:medusa:checkout:OrderPaymentStatus` | surfaces: "payment_status" | evidence: MED-X05 | Candidate definition: the order's payment_status field. The glossary has only its values (medusa:checkout:PaymentStatusCaptured, PaymentStatusAwaiting), no term for the attribute
- `new:medusa:checkout:OrderStatusCompleted` | surfaces: "status 'completed'" | evidence: MED-X04 | Candidate definition: the order status 'completed' that an order reaches from 'pending'. Bare 'completed' is the ambiguous term medusa:checkout:Completed, but none of its candidates (CompletedAt, PaymentCollectionStatusCompleted) is an order status. Kind state: needs human clarification
- `new:medusa:checkout:PaymentEvent` | surfaces: "payment events" | evidence: MED-X05 | Candidate definition: events concerning a payment (capture is the one the claim names) that do not change the order's status. Nearest: medusa:checkout:PaymentWebhook, medusa:checkout:WebhookAction; the claim does not say that payment events are webhooks
- `new:medusa:checkout:PaymentStep` | surfaces: "payment steps" | evidence: MED-035 | Candidate definition: the steps of the webhook workflow that act on the payment and are run under the cart lock. No term
- `new:medusa:checkout:RegistrationCaller` | surfaces: "caller" | evidence: MED-025 | Candidate definition: whoever invoked promotion usage registration and sees the outcome of a lock timeout. Nearest: medusa:checkout:Client (caller of the complete route), medusa:checkout:DirectCaller (ambiguous); neither is stated. Kind actor: needs human clarification
- `new:medusa:checkout:UsageTotal` | surfaces: "usage totals" | evidence: MED-025 | Candidate definition: the usage counted so far for a promotion or campaign budget, re-read under the row locks. Nearest: medusa:checkout:PromotionUsageLimit, medusa:checkout:CampaignBudget (the limits, not the counted totals)

## New local concept ids in B (not in the accepted `local_vocabulary.jsonl`; that file was not modified)

- `medusa/amount-held-by-payment-provider`: "amount held by the payment provider"
- `medusa/campaign-budget`: "campaign budgets"
- `medusa/cart-id`: "cart id"
- `medusa/item-not-requiring-shipping`: "items not requiring shipping"
- `medusa/lock-on-cart-id`: "lock that the payment webhook workflow holds on the cart id"
- `medusa/major-operation`: "major operation"
- `medusa/payment-event`: "payment events"
- `medusa/payment-provider`: "payment provider"
- `medusa/payment-webhook-workflow`: "payment webhook workflow"
- `medusa/promotion`: "promotions"
- `medusa/status=completed`: "status 'completed'"
- `medusa/what-cart-currently-costs`: "what the cart currently costs"

## Judgment calls

1. **Modify = statement set of the new claim plus carried statements.** The input gives only `new_claim`; the observation's `uncertainty`/`conflicts` are not part of the change. Statements of the old observation that come from those fields (MED-025.n8) are carried verbatim with `change: "carried"`, `source_spans: []` (nothing in `new_claim` supports them) and the old spans in `obs_source_spans`. A consumer that wants only what the claim says can drop `change = carried`.
2. **Old numbering kept.** For `modify`, `sid = <change_id>.n<k>` with k = the number of the aligned old statement (`old_sid` is given); added statements take the next free number (MED-025.n9), so reading order is broken there.
3. **Status of a modified observation.** MED-025 was explicit/observed (`IS OBSERVED TO`). The task says a proposed change is a decided requirement (explicit/intended), so the whole new claim was written with `MUST`. Result: 7 of 7 claim statements are `modified`, but only n4 (3s -> 10s) differs in content; the other 6 carry `change_kind: "status-only"`. A one-number edit thus touches every statement of the observation. Side fields (`uncertainty_notes`) were copied from the old statements unchanged, although one of them is about the old observed status.
4. **MED-025.n9 added.** With intent = intended, "it must run inside a database transaction" can be written as an obligation, which the accepted cut (observed) had refused; the enforcement (throw UNEXPECTED_STATE) stays n2. This is an added statement that the edit itself did not ask for (consequence of call 3). ACTOR ambiguity recorded.
5. **MED-035 (both branches):** only n4 differs; n1-n3, n5, n6 are identical to the accepted statements (`change: "unchanged"`). MED-035.n1 had a second span from `uncertainty`; it was moved to `obs_source_spans`, its `stated`/inferred status kept.
6. **MED-025.n8 carried as is**, still saying "3 s lock timeout" while n4 of the same change says 10s. Not repaired.
7. **MED-X02:** "two minutes" not converted to seconds, and "expires by itself ... after it was acquired" not renamed to TTL; new concept ids for "lock that the payment webhook workflow holds on the cart id" and "payment webhook workflow" (not equated with `cart-id lock` / `webhook workflow` by the claim), SYNONYM flagged.
8. **MED-X06:** "While promotion usage is being registered" written as WHILE (could be IN or WHEN); "capped at 3000 milliseconds" kept verbatim instead of `AT MOST` (no operator conversion), BOUNDARY flagged; not equated with `lock_timeout`.
9. **MED-X05:** three statements (only payment_status changes / order keeps status 'pending' / status never changed by payment events). "stays 'pending'" reworded to "keep status 'pending'" so that the existing surface `status 'pending'` could be used. The capture trigger was carried to n2 (assumption).
10. **MED-X04:** one `transition` statement; "as soon as" has no keyword, TIME flagged.
11. **MED-X03.n3:** "afterwards" kept as `[[afterwards]]` (after authorization, or after order creation); pattern is therefore `ubiquitous`, not `ordering`.
12. **MED-X08:** "can be completed" -> `MAY` (MODALITY flagged); the joint condition / joint allowance was not split.
13. **MED-X07:** "regardless of whether X" -> `EVEN IF X`; "that cart" has no antecedent, kept in `[[ ]]`.
14. **MED-X01:** "when" written as `IF` (a condition, not an event); no trigger clause added.
15. **MED-X09:** "cannot be added" -> `MUST NOT` without a MODALITY flag (the second clause states the rejection).

## Where the glossary or the terminology rules did not fit

- **Short forms and paraphrases.** The rules allow `alias` only for listed aliases and purely grammatical variants. To avoid many `related` links for things that are plainly the term, the surface was narrowed to a listed alias inside the phrase (`usage limit` in "numeric usage limit" / "per-promotion usage limit", `webhook workflow` in "payment webhook workflow", `promotion` / `campaign-budget` in "... rows"), or the text was changed to the term name where the claim itself uses both forms (`registration` -> `promotion usage registration`, `the lock` -> `the row locks`, `3 s lock timeout` -> `3 s promotion lock timeout`). Each is noted on the term (`surface_b`, `note`) and the original text is in `text_b`. Another normalizer could have used `related` for all of these.
- **`status 'pending'` -> `OrderStatusPending` labelled `exact`** although the surface lacks the word "order" (the qualifier is elsewhere in the sentence); the bare word is the ambiguous term `Pending`.
- **`lock_timeout`** is an alias of the ambiguous `LockTimeout`; context selects `PromotionLockTimeout`. R7.3 would want the bare word out of the text, but `lock_timeout = 10s` is a literal and was kept.
- **Constants with values.** `PromotionLockTimeout` (3 s), `CartLockTimeout` (30 s), `CartLockTtl` (120 s) carry the accepted values; the changes state other numbers (10s; 10 s / 120 s; 30 s / 45 s; "two minutes"; 3000 milliseconds). Mapping is to the constant's identity; the glossary value is quoted in the term note, not judged. In MED-035.n4 the figures sit in a parenthesis without a term surface; two terms (`timeout`, `TTL`) were **added in C** (`added_in_c: true`) with label `related`. MED-X02 and MED-X06 have no surface for the TTL / timeout constant at all (only prose), so the constant is mentioned in a note or not linked.
- **Definitions that embed the behavior under change.** `OpAuthorize` ("after the order exists"), `OpCompleteCart` ("authorizes payment as the last major operation"), `Order` ("with status 'pending'") define the term by a rule that MED-X03 / MED-X04 speak about. Mapped `exact` by identity of the step/entity, not judged; quoted in the term note for `OpAuthorize` (MED-X03), only here for the other two.
- **No term for:** the order's payment_status attribute (only its values), order status 'completed' (the ambiguous `Completed` lists no order status), database transaction, usage totals, limit guards, payment steps, payment events, cart id, major operation.
- No `ambiguous` label was needed in medusa: every overloaded bare word (pending, captured, completed, lock timeout) came with a qualifier that selects a candidate, or selects a meaning that has no term (order status completed -> `unmapped`).

## Problems

- The edit format carries only `new_claim`; what happens to statements derived from `uncertainty` / `conflicts` on a modify is not defined by the rules (see judgment call 1).
- The status rule for changes (explicit/intended) makes a numeric edit to an observed observation rewrite every statement's modal keyword (MED-025: 7/7 modified, 1 by content).
- `rules/lint.py` cannot be run on these files as they are (sid and obs-id patterns `K035.a.MED-025.n4`, `MED-X09` do not match its regexes). `classify` / `modality_of` were imported to compute pattern and modality; spans, term surfaces, modal count, relation targets and one-surface-one-concept (against the accepted statements) were checked with an own script. No `observations.jsonl` records and no `local_vocabulary.jsonl` lines were written (not among the output files); new B concepts are listed below instead.
- No accepted `statements_C` exists for the heldout repos, so the unchanged / carried statements were mapped here for the first time.

## Extra fields used

`change_id`, `case_id`, `branch`, `op`; for modify: `change` (modified / added / unchanged / carried), `change_kind` (content / status-only), `old_sid`, `supersedes` (sha256 of the old text), `obs_source_spans` (old spans that are not in `new_claim`), `span_updated`. In C: `text_b`, per term `mapping`, `note`, `concept_b`, `surface_b`, `added_in_c`; `ambiguities_added_in_c`, `confidence_b`, `glossary_version`, `glossary_label`.
