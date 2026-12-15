# Typed assertions (variant D): medusa

Schema: `evaluations/conflicts/TYPED_SCHEMA.md` (frozen). Text, terms and all other fields of every line are unchanged; only `typed` is added.
Each statement was typed from its own text. A change line whose text is byte-identical to a specification line receives the same assertions (only `status` follows its own epistemic/intent).

## Counts

| | statements | typed | assertions | quantity | precondition | postcondition | transition |
|---|---|---|---|---|---|---|---|
| specification | 95 | 57 | 62 | 35 | 3 | 24 | 0 |
| changes | 35 | 27 | 29 | 16 | 2 | 9 | 2 |

`status` is carried on every assertion of a statement that is not explicit/intended (for example `explicit/observed`, `inferred/observed`, `inferred/unclear`, `inferred/intended`).

## Untyped statements

Specification (38):

| category | count | sids |
|---|---|---|
| structural copy / record-creation effects (no value, limit or state) | 7 | MED-015.n1-n4, MED-016.n2-n4 |
| procedural / error-handling mechanism | 8 | MED-013.n6, MED-022.n4, MED-022.n5, MED-025.n3, MED-028.n4, MED-029.n1-n3 |
| ordering or temporal ("after", "before", "eventually", "not block") | 5 | MED-022.n3, MED-025.n5, MED-027.n1, MED-027.n8, MED-035.n5 |
| UNKNOWN questions | 5 | MED-022.n6, MED-025.n8, MED-029.n9, MED-029.n10, MED-037.n6 |
| equality or arithmetic between two quantities | 4 | MED-011.n4, MED-011.n5, MED-011.n6, MED-017.n3 |
| general summary, actor obligation or tautology | 4 | MED-027.n7, MED-028.n1, MED-028.n3, MED-037.n1 |
| hedged text (`[[...]]`) that carries the checkable part | 3 | MED-008.n6, MED-029.n8, MED-029.n11 |
| condition is the complement of a set ("status other than a/b/c") | 2 | MED-029.n6, MED-029.n7 |

Changes (8): ordering 4 (K021.a.MED-035.n5, K035.b.MED-035.n5, K035.a.MED-025.n5, K098.a.MED-X03.n2); procedural 1 (K035.a.MED-025.n3); UNKNOWN 1 (K035.a.MED-025.n8); hedged 1 (K098.a.MED-X03.n3); exclusivity "change ONLY" 1 (K107.b.MED-X05.n1).

## Schema gaps

- No ordering between operations: MED-016.n6 (only its "last major operation" part is typed), MED-022.n3, MED-025.n5, MED-027.n1, MED-035.n5, K098.a.MED-X03.n2, K021.a.MED-035.n5, K035.b.MED-035.n5, K035.a.MED-025.n5.
- No liveness ("MUST EVENTUALLY"): MED-027.n8.
- No relation between two quantities (A = B, A = B x C): MED-011.n4, MED-011.n5, MED-011.n6, MED-017.n3. MED-011.n2 is typed only as a boolean fact.
- No `not in` operator: MED-029.n6, MED-029.n7.
- No disjunction inside `when`: MED-008.n5 and MED-029.n5 are split into one assertion per alternative.
- "EVEN IF" (MED-007.n3, K122.a.MED-X07.n1) and "UNLESS" are only expressible by adding or omitting `when` conditions; the EVEN IF clauses are dropped.
- `postcondition` has no `modality`: the MAY of K139.a.MED-X08.n1 is a `quantity` with `modality: possible` on (OpCompleteCart, result).
- "ONLY" exclusivity over effects: K107.b.MED-X05.n1.
- Example-scoped values (amount 3000 in MED-035.n2 / n3) can only be written as general `ensures`.

## Conventions (see `typed_registry.json`)

- When the glossary has a concept for a constant, setting, quantity or attribute, the subject is the owning entity and the attr is the snake-case concept name: (CartLock, cart_lock_ttl), (CartLock, cart_lock_timeout), (PromotionRowLock, promotion_lock_timeout), (Cart, total), (Cart, credit_line_total), (ProductVariant, manage_inventory), (EventOrderPlaced, order_placed_priority).
- Outcome of an operation: subject = the operation concept, attrs `result` (completed | failed | rejected) and `error_type` (invalid_data, unexpected_state, ...), `error_message`. HTTP status and response type are always on OpCompleteRoute, also when the sentence says "completion fails ... (HTTP 400)".
- Subjects without a glossary concept are plain snake-case: `provider_enabled_check`, `parallel_group`, action `add_shipping_method`, event `payment_captured`. The mapper's `new:` ids are not used.
- Symbolic values are lower-case literals of the text (`pending`, `captured`, `invalid_data`), not concept ids.

## Doubts about shared subject / attr

- K021.b.MED-X02.n1 ("expire by itself two minutes after the lock was acquired") reuses (CartLock, cart_lock_ttl): the glossary defines the cart lock TTL as the lifetime of the lock once acquired. The statement has no CartLockTtl term; the match rests on that definition. Its "IF never released" clause is not written as `when`, because it is the applicability condition of any TTL.
- K145.a.MED-X06.n1 ("wait for the row locks ... capped at 3000 milliseconds") reuses (PromotionRowLock, promotion_lock_timeout) on the glossary definition of the promotion lock timeout ("maximum wait for the promotion and campaign-budget row locks"); "capped at" is typed `eq` (the cap is the timeout), like "lock_timeout = 3s".
- K107.a.MED-X04.n1 and K107.b.MED-X05.n2 both use event `payment_captured` on Order. "Order created through cart completion" (K107.a) is not written as `when`: the glossary defines every order as created by cart completion.
- K005.a.MED-X01.n1 uses (PaymentProvider, held_amount_equals_cart_total), a new attr. Whether "the amount held by the payment provider" is the authorized/captured amount of MED-011.n2 cannot be decided from the statement and glossary, so the entry is not shared.
- K122.a.MED-X07.n1 reuses (PaymentWebhook, dropped_by_subscriber) and (PaymentWebhook, webhook_action); its `when` is `eq pending`, where MED-037.n2 uses `in [...]`.
- (OpAuthorize, major_operation_position) is shared by MED-016.n6 (`last`, from the hedged "[[as the last major operation]]") and K098.a.MED-X03.n1 (`first`). Both texts use the words "major operation"; the specification side comes from hedged text.
- (Order, initial_status) (MED-015.n5, status at creation) is kept apart from (Order, status) (MED-027.n4) and from the transitions on Order.

## Judgment calls

- "MUST NOT complete a cart with no line items" is a precondition `line_item_count >= 1`; the error sentences are postconditions with `when line_item_count = 0`.
- MED-008.n4, MED-013.n4, K139.a.MED-X08.n1: "complete without X" is typed as result `completed` in a situation where X is absent (`has_payment_collection = false`, `shipping_method_count = 0`).
- MED-011.n1-n3 (negative observations) are boolean facts on OpCompleteCart.
- MED-017.n6 ("several reservations for a kit variant") is `count_per_product_variant >= 2` with `when is_inventory_kit`; MED-017.n7 is `count_per_product_variant = 1` without `when`. Both follow their own text.
- MED-028.n2: the "any other workflow error => rethrown (e.g. 400)" case is not typed (example only).
- MED-037.n3 is typed on the IntermediateAction concept; the list of six actions is not expanded because the sentence does not state it.
- MED-035.n2 / n3 are postconditions of OpCompleteCart although n2 names two workflows.
- MED-016.n1 ("five operations") is a count on `parallel_group`.
