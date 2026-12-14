from _dsl import *

# Medusa cart completion (15 held-out observations, sample A). Hand-encoded.
COMPLETE = "http:POST /store/carts/{id}/complete"
WF = "call:completeCartWorkflow"
PP = "call:processPaymentWorkflow"
VAL_PAY = "call:validateCartPaymentsStep"
AUTH_STEP = "call:authorizePaymentSessionStep"
MOD_AUTH = "call:paymentModule.authorizePaymentSession"
REG = "call:promotionModule.registerUsage"
SUB = "event:payment_webhook_received"
INVALID = "INVALID_DATA"

# ---------------------------------------------------------------- MED-007 empty cart
MSG7 = "Cannot complete a cart with no items"
rule("MED-007.1", on=WF, if_=["len(cart.items) == 0"], then=[respond(error=INVALID, message=MSG7)], ev=[0],
     label="workflow refuses a cart with no line items")
rule("MED-007.2", on=COMPLETE, if_=["len(cart.items) == 0"], then=[respond(400, error=INVALID, message=MSG7)], ev=[1],
     not_required=["cart.payment_collection == null", "len(cart.payment_sessions) == 0"],
     note="also when a payment collection and session exist", label="store route answers 400 for an empty cart")

# ---------------------------------------------------------------- MED-008 payment validation skipped
SKIP = ["cart.credit_line_total >= 0", "cart.total <= 0"]
rule("MED-008.1", on=VAL_PAY, if_=SKIP, then=[respond(body="[]", note="empty session list")], ev=[0],
     label="payment validation skipped: no sessions returned")
rule("MED-008.2", on=AUTH_STEP, if_=["req.id == null"], then=[respond(body="null")], ev=[2],
     label="authorize step without a session id returns nothing")
rule("MED-008.3", on=WF, if_=SKIP,
     then=[emit("event:payment_session_authorized", neg=True), create("order")], ev=[0, 1, 3],
     not_required=["cart.payment_collection != null"],
     label="cart completes without a payment collection or session")
example("MED-008.e1", of=["MED-008.3"], ev=[3], given={"cart.credit_line_total == cart.total": True},
        expect={"order.credit_line_total": 2395, "payment_collection.count": 0},
        label="credit lines alone cover the cart")
sides("MED-008",
      side("doc", "If the cart's total is zero and covered by credit lines, the workflow can complete the cart without "
                  "a payment session.", field="skip condition", value="cart.total == 0 and 'covered by credit lines'", ev=1),
      side("code", "also admits a zero-total cart with credit_line_total = 0 and negative totals",
           field="skip condition", value="cart.credit_line_total >= 0 and cart.total <= 0", ev=0))

# ---------------------------------------------------------------- MED-010 provider still enabled in the region
MSG10 = "Payment provider <provider ids> is not enabled in the cart's region <region id>."
DISABLED = "any_session(cart.processable_sessions, session.provider_id not in region.payment_provider_ids)"
rule("MED-010.1", on=COMPLETE, if_=["cart.region_id != null", DISABLED],
     then=[respond(400, error=INVALID, message=MSG10)], ev=[0, 1],
     label="session provider disabled in the cart's region: completion fails")
rule("MED-010.2", on=COMPLETE, if_=["cart.region_id == null", DISABLED], then=[respond(400, neg=True)], ev=[0],
     intent="observed", label="check is only performed when the cart has a region")
cons("MED-010.3", "invariant", holds="not " + DISABLED, if_="cart.region_id != null", enforced=[COMPLETE],
     note="checked at completion time, so a provider disabled in the region after the session was created is caught",
     label="every processable session's provider must still be enabled")
example("MED-010.e1", of=["MED-010.1"], ev=[1],
        given={"session.provider_id": "pp_system_default", "provider.enabled_in_region": False},
        expect={"resp.status": 400})

# ---------------------------------------------------------------- MED-011 amounts are not validated
cons("MED-011.1", "absence", of="guard", on=WF, expr="payment_session.amount == cart.total", ev=[0, 1],
     label="completion does not require the paid amount to equal the cart total")
cons("MED-011.2", "absence", of="limit", on=WF, expr="payment_session.amount >= payment.minimum_amount", ev=[1],
     label="no minimum amount is enforced")
cons("MED-011.3", "invariant", mod="not_guaranteed", holds="order.total == payment.amount",
     rel=[rel("derived_from", "MED-011.1")], label="order total == paid amount is not guaranteed")
rule("MED-011.4", on="event:payment_collection_created_or_refreshed",
     then=[set_("payment_session.amount", "cart.total")], label="session amount is set from the cart total")
rule("MED-011.5", on=MOD_AUTH, then=[set_("payment.amount", "payment_session.amount"),
                                    set_("order_transaction.amount", "payment_session.amount", note="recorded as-is")],
     ev=[2], label="authorized/captured amount is the session's own amount")
rule("MED-011.6", on=WF, if_=["cart.changed_after_payment_collection", "not payment_collection.refreshed"],
     then=[create("order"), set_("payment.amount", "payment_session.amount", note="stale amount")],
     rel=[rel("derived_from", "MED-011.1"), rel("derived_from", "MED-011.4"), rel("derived_from", "MED-011.5")],
     label="cart changed without a refresh completes with the stale amount")
cons("MED-011.7", "absence", of="evidence", expr="'test asserting completion with a mismatched payment amount'",
     ep="inferred")

# ---------------------------------------------------------------- MED-013 shipping validation
MSG13A = "No shipping method selected but the cart contains items that require shipping."
MSG13B = "The cart items require shipping profiles that are not satisfied by the current shipping methods"
FIRST = "cart.completed_at == null"
NEEDS = "any_item(cart.items, item.requires_shipping)"
defn("MED-013.req", "shipping.required_profiles", "profiles_of(filter(cart.items, item.requires_shipping))", ev=[1])
defn("MED-013.prov", "shipping.provided_profiles", "profiles_of(options_of(cart.shipping_methods))", ev=[1])
rule("MED-013.1", on=COMPLETE, if_=[FIRST, NEEDS, "len(cart.shipping_methods) == 0"],
     then=[respond(400, error=INVALID, message=MSG13A)], ev=[0, 2], label="items require shipping but no method selected")
rule("MED-013.2", on=COMPLETE, if_=[FIRST, NEEDS, "not subset(shipping.required_profiles, shipping.provided_profiles)"],
     then=[respond(400, error=INVALID, message=MSG13B)], ev=[1, 3],
     note="every shipping profile of the items requiring shipping must be the profile of at least one shipping "
          "method's option", label="required shipping profiles not covered by the methods")
rule("MED-013.3", on=COMPLETE, if_=[FIRST, "not " + NEEDS, "len(cart.shipping_methods) == 0"],
     then=[respond(400, neg=True), create("order")], ev=[4],
     label="digital products complete without any shipping method")
example("MED-013.e1", of=["MED-013.2"], ev=[5],
        given={"len(shipping.required_profiles)": 2, "subset(shipping.required_profiles, shipping.provided_profiles)": True},
        expect={"order.created": True}, label="two profiles, each with a shipping method")

# ---------------------------------------------------------------- MED-015 order copied from the cart snapshot
_copy = ["region_id", "customer_id", "sales_channel_id", "email", "currency_code", "locale", "metadata", "credit_lines"]
rule("MED-015.1", on=WF,
     then=[create("order"), set_("order.status", "'pending'"), set_("order.no_notification", "false")] +
          [set_("order." + f, "cart." + f) for f in _copy],
     ev=[0, 3, 4], label="order created as pending from the cart snapshot")
_item = ["unit_price", "is_tax_inclusive", "is_custom_price", "tax_lines", "adjustments"]
rule("MED-015.2", on=WF,
     then=[set_("order_item." + f, "cart_item." + f, note="for each cart line item") for f in _item] +
          [set_("order_shipping_method.amount",
                "if(cart_shipping_method.raw_amount != null, cart_shipping_method.raw_amount, cart_shipping_method.amount)",
                note="for each cart shipping method")],
     ev=[0], label="items and shipping methods are copied")
rule("MED-015.3", on=WF,
     then=[set_("order.shipping_address", "without_id(cart.shipping_address)"),
           set_("order.billing_address", "without_id(cart.billing_address)"),
           create("address", note="new address records; interpretation of the id being deleted")],
     ev=[2], label="addresses are copied with their ids removed")
rule("MED-015.4", on=WF,
     then=[set_("order.promo_codes", "codes_of(concat(cart.item_adjustments, cart.shipping_adjustments))",
                note="falsy values removed, not de-duplicated"),
           set_("order.promo_codes", "codes_of(cart.promotions)", neg=True)],
     ev=[1], label="promo codes come from adjustments, not from cart.promotions")

# ---------------------------------------------------------------- MED-016 order of side effects
rule("MED-016.1", on="event:order_created", via="completeCartWorkflow",
     then=[create("link:order_cart"),
           create("link:order_promotion", note="one for each cart promotion"),
           create("link:order_payment_collection", if_="cart.payment_collection != null"),
           set_("cart.completed_at", "now"),
           create("inventory_reservation"),
           emit("event:promotion_usage_registered"),
           emit("event:order.placed", note="priority CRITICAL")],
     ev=[0, 1, 2], label="five operations composed in parallel after order creation")
cons("MED-016.2", "ordering", mod="not_guaranteed", on=WF,
     seq=["create_links", "set_cart_completed_at", "reserve_inventory", "register_promotion_usage", "emit_order_placed"],
     note="the five are composed with parallelize: no order among them; actual concurrency semantics were not examined",
     intent="observed", label="no order among the five parallel operations")
cons("MED-016.3", "ordering", strict=True, on=WF,
     seq=["create_order", "MED-016.1", "emit_reservation_item_created", "hook:beforePaymentAuthorization",
          "authorize_payment", "add_order_transactions", "hook:orderCreated", "release_lock"],
     ev=[3], note="payment authorization is the last major operation; rationale: minimise the window in which money "
                  "would have to be returned",
     label="order first, payment authorization last")

# ---------------------------------------------------------------- MED-017 inventory reservations
defn("MED-017.q", "reservation.quantity", "inventory_link.required_quantity * line_item.quantity", ev=[1],
     label="reserved quantity = required quantity x line-item quantity")
rule("MED-017.1", on=WF, if_=["variant.manage_inventory == true"],
     then=[create("reservation_item", note="one per inventory item linked to the variant (inventory kit), per line item"),
           set_("reservation.line_item_id", "order_line_item.id", note="the ORDER line item, not the cart line item")],
     ev=[0, 1, 3, 4], label="reservations only for variants that manage inventory")
rule("MED-017.2", on=WF, if_=["not any_item(cart.items, variant.manage_inventory == true)"],
     then=[create("reservation_item", neg=True)], ev=[2], label="no managed variant: nothing is reserved")
example("MED-017.e1", of=["MED-017.1"], ev=[5],
        given={"inventory_item.stocked_quantity": 10, "variant[0].title": "2-pack", "variant[1].title": "3-pack",
               "inventory_item.shared": True},
        expect={"reservation.quantity[0]": 2, "reservation.quantity[1]": 3, "inventory_item.reserved_quantity": 5})
sides("MED-017",
      side("doc", "a reservation item for each product variant with manage_inventory set to true",
           field="reservation.cardinality", value="per variant", ev=0),
      side("code", "one per (line item, inventory item) pair, so a kit variant yields several reservations",
           field="reservation.cardinality", value="per line item and inventory item", ev=1))

# ---------------------------------------------------------------- MED-022 sales channel / stock location precondition
PRE = ["cart.sales_channel_id != null", "variant.manage_inventory == true", "not variant.stocked_in_channel"]
NOBO = "not (variant.allow_backorder or item.allow_backorder)"
term("MED-022.st", "variant.stocked_in_channel", "predicate", "bool",
     gloss="the variant is stocked at at least one location linked to the cart's sales channel")
rule("MED-022.1", on=WF, if_=PRE + [NOBO, "len(variant.inventory_items) == 0"],
     then=[respond(error=INVALID, message="Variant <id> does not have any inventory items associated with it.")],
     ev=[0], label="managed variant without inventory items")
rule("MED-022.2", on=WF, if_=PRE + [NOBO, "len(variant.inventory_items) > 0"],
     then=[respond(error=INVALID,
                   message="Sales channel <id> is not associated with any stock location for variant <id>.")],
     ev=[0], label="sales channel has no stock location for the variant")
rule("MED-022.3", on=WF, if_=PRE + ["variant.allow_backorder or item.allow_backorder"],
     then=[respond(error=INVALID, neg=True)], ev=[1],
     rel=[rel("exception_of", "MED-022.1"), rel("exception_of", "MED-022.2")], label="backorder allowed: no failure")
cons("MED-022.4", "ordering", seq=["create_order", "MED-022.1"], strict=True, on=WF,
     note="the check is a transform fed by the created order's items, so a failure relies on compensation",
     label="precondition is only checked after the order is created")

# ---------------------------------------------------------------- MED-025 promotion usage registration
term("MED-025.lt", "const.promotion.lock_timeout", "constant", "duration", unit="s", default=3, ev=[1],
     gloss="SET LOCAL lock_timeout: bound on the wait for the row locks")
rule("MED-025.1", on=REG, if_=["not db.in_transaction"], then=[respond(error="UNEXPECTED_STATE")],
     label="registration must run inside a database transaction")
rule("MED-025.2", on=REG, if_=["db.in_transaction"],
     then=[set_("promotion.row_lock", "'FOR UPDATE'", if_="promotion.usage_limit != null",
                note="promotion rows that have a numeric usage limit"),
           set_("campaign_budget.row_lock", "'FOR UPDATE'"),
           set_("promotion.used", "if(promotion.used == null, 0, promotion.used) + 1",
                if_="promotion.usage_limit != null", note="+1 per registration, i.e. per order"),
           set_("campaign_budget.used", "campaign_budget.used + 1", if_="campaign_budget.type == 'usage'",
                note="+1 per promotion code per registration, regardless of how many adjustments carry the code"),
           set_("campaign_budget.used", "campaign_budget.used + action.amount", if_="campaign_budget.type == 'spend'",
                note="adjustment amount per action")],
     ev=[0, 2, 3], note="serialized so that two concurrent registrations cannot both read the same used value",
     label="usage counted under row locks")
cons("MED-025.3", "ordering", strict=True, on=REG, key="row.id",
     seq=["lock promotion and campaign-budget rows in id order", "re-read usage totals", "apply limit guards",
          "write new usage"], label="lock, re-read under the lock, then apply the limit guards")
cons("MED-025.4", "invariant", holds="lock.wait <= const.promotion.lock_timeout", scope=REG, ev=[1],
     label="wait for the row locks is bounded at 3 s")
rule("MED-025.5", on=REG, if_=["lock.wait > const.promotion.lock_timeout"], then=[respond(error="unspecified")],
     ep="inferred", note="what the caller sees when the timeout fires was not established")
cons("MED-025.6", "idempotency", guarantee="deduplicated", on=REG, key=["promotion.code"], ev=[3],
     if_="campaign_budget.type == 'usage'", scope="one registration")

# ---------------------------------------------------------------- MED-027 deferred payment authorization
term("MED-027.st", "payment_session.status", "state", "enum",
     values=["authorized", "captured", "pending_authorization", "requires_more", "error"],
     obs=["MED-027", "MED-029"], gloss="values named by these observations; the enumeration may be larger")
PENDING = "payment_session.status == 'pending_authorization'"
rule("MED-027.1", on=AUTH_STEP, if_=[PENDING], then=[respond(body="null", note="no payment is returned")], ev=[0, 1],
     label="pending authorization: authorize step returns no payment")
rule("MED-027.2", on=COMPLETE, if_=[PENDING],
     then=[respond(body={"type": "order", "order": {"status": "pending", "payment_status": "awaiting"}}),
           create("order"), create("payment", timing="eventually",
                                   note="by a provider webhook or an admin-triggered re-check; no deadline stated")],
     ev=[2, 3], label="order is created while the payment is still awaited")
example("MED-027.e1", of=["MED-027.2"], ev=[2], given={"payment_session.status": "pending_authorization"},
        expect={"resp.body.type": "order", "order.status": "pending", "order.payment_status": "awaiting",
                "len(payment_collection.payments)": 0, "len(payment_collection.payment_sessions)": 1})

# ---------------------------------------------------------------- MED-028 payment failure as HTTP 200
OKERR = "workflow.first_error.type in ['payment_authorization_error', 'payment_requires_more_error']"
rule("MED-028.1", on=COMPLETE, group="med.complete_response", if_=["workflow.failed", OKERR],
     note="only the first workflow error (errors[0]) is inspected",
     then=[respond(200, body={"type": "cart", "cart": "cart", "error": {"message": "error.message",
                                                                        "name": "error.name", "type": "error.type"}})],
     ev=[0, 1, 2], label="payment failure: 200 with type 'cart' and the error")
rule("MED-028.2", on=COMPLETE, group="med.complete_response",
     if_=["workflow.failed", "workflow.first_error.type not in ['payment_authorization_error', 'payment_requires_more_error']"],
     then=[respond(error="workflow.first_error.type", note="rethrown; e.g. 400 for validation errors")], ev=[0],
     label="any other workflow error is rethrown")
rule("MED-028.3", on=COMPLETE, group="med.complete_response", if_=["not workflow.failed"],
     then=[respond(200, body={"type": "order", "order": "order"})], ev=[0], label="success: 200 with type 'order'")
rule("MED-028.6", on=COMPLETE, group="med.complete_response",
     if_=["workflow.failed", "workflow.first_error.type == 'INVALID_DATA'"], then=[respond(400)],
     rel=[rel("derived_from", "MED-028.2")], label="validation errors are rethrown as 400")
cons("MED-028.4", "equivalence", cases=["not workflow.failed", "workflow.failed and " + OKERR], observable=["status"],
     rules=["MED-028.1", "MED-028.3"], label="payment failure and success share the HTTP status")
rule("MED-028.5", on=COMPLETE, actor="client", mod="must",
     then=[none(note="decide whether an order was created from resp.body.type, not from the HTTP status")], ev=[3],
     label="clients must discriminate on the body's type field")

# ---------------------------------------------------------------- MED-029 error translation asymmetry
G29 = "med.authorize_step_errors"
rule("MED-029.1", on=AUTH_STEP, group=G29, seq=1, if_=["module.error != null", "module.error.is_medusa_error"],
     then=[respond(error="module.error.type", note="rethrown unchanged")], ev=[0], ep="explicit",
     label="MedusaError from the Payment Module is rethrown unchanged")
rule("MED-029.2", on=AUTH_STEP, group=G29, seq=2, if_=["module.error != null", "not module.error.is_medusa_error"],
     then=[emit("log:error"), respond(error="module.error.type", neg=True, note="swallowed; the session is re-read")],
     ev=[0], ep="explicit", label="non-Medusa error is logged and swallowed")
rule("MED-029.3", on=AUTH_STEP, group=G29, seq=3,
     if_=["module.error != null", "not module.error.is_medusa_error", "payment_session.status == 'requires_more'"],
     then=[respond(error="payment_requires_more_error")], ev=[1], ep="explicit")
rule("MED-029.4", on=AUTH_STEP, group=G29, seq=4,
     if_=["module.error != null", "not module.error.is_medusa_error",
          "payment_session.status != 'authorized' or payment == null"],
     then=[respond(error="payment_authorization_error")], ev=[1], ep="explicit")
rule("MED-029.5", on=MOD_AUTH, if_=["provider.status not in ['authorized', 'captured', 'pending_authorization']"],
     then=[set_("payment_session.status", "provider.status", note="saved before the error is thrown"),
           respond(error="not_allowed", message="Session: <id> was not authorized with the provider.")],
     ev=[2], ep="explicit", label="module throws not_allowed for any other provider status")
rule("MED-029.6", on=COMPLETE, if_=["provider.status in ['requires_more', 'error']"],
     then=[respond(error="not_allowed"), respond(200, neg=True, note="not one of the two error types mapped to 200")],
     rel=[rel("derived_from", "MED-029.1"), rel("derived_from", "MED-029.5"), rel("contrasts", "MED-028.1")],
     note="literal reading of the two code paths; not confirmed",
     label="provider requires_more/error would surface as not_allowed")
cons("MED-029.7", "absence", of="evidence", expr="'test exercising the real module-to-step error mapping'",
     searched=["carts.spec.ts: should return cart when payment authorization fails (mocks the module to throw "
               "payment_authorization_error directly)"], ev=[3])
sides("MED-029",
      side("comment", "requires_more should yield the special error", field="error for provider status requires_more",
           value="payment_requires_more_error", ev=1),
      side("code", "the module throws a MedusaError not_allowed, which the step rethrows unchanged",
           field="error for provider status requires_more", value="not_allowed", ev=2))

# ---------------------------------------------------------------- MED-035 storefront and webhook converge
term("MED-035.to", "const.cart_lock.timeout", "constant", "duration", unit="s", default=30, ev=[3])
term("MED-035.ttl", "const.cart_lock.ttl", "constant", "duration", unit="s", default=120, ev=[3])
FINAL = {"order.payment_status": "captured", "payment_collection.authorized_amount": 3000,
         "payment_collection.captured_amount": 3000, "payment_collection.status": "completed"}
cons("MED-035.1", "equivalence", cases=["race.order == 'simultaneous'", "race.order == 'webhook_first'"],
     observable=["order.payment_status", "payment_collection.authorized_amount", "payment_collection.captured_amount",
                 "payment_collection.status"],
     label="storefront and webhook converge on one order state")
example("MED-035.e1", of=["MED-035.1"], ev=[0, 1],
        given={"race.order": "simultaneous", "webhook.action": "captured", "webhook.amount": 3000}, expect=FINAL)
example("MED-035.e2", of=["MED-035.1"], ev=[2], given={"race.order": "webhook_first", "payment.auto_capture": True},
        expect={"order.payment_status": "captured"},
        note="the webhook captures and itself completes the cart; the later explicit completion returns the order in "
             "the same state")
cons("MED-035.2", "idempotency", guarantee="exactly_once", on=WF, key=["cart.id"], ep="inferred",
     scope="order creation under any interleaving of storefront completion and webhook",
     note="not asserted by the test; inferred from MED-001")
cons("MED-035.3", "idempotency", guarantee="idempotent", on=COMPLETE, key=["cart.id"], if_="cart.completed_at != null",
     ev=[2], label="completing an already completed cart returns the same order")
cons("MED-035.4", "ordering", strict=True, on=PP,
     seq=["acquire_cart_lock", "payment_steps", "release_cart_lock", WF], ev=[3, 4],
     note="same cart-id lock as completion; released before triggering completion 'to prevent dead locks'",
     label="webhook workflow releases the cart lock before completing")
rule("MED-035.5", on=PP, then=[emit(WF, best_effort=True, note="continueOnPermanentFailure: a failure of the triggered "
                                                              "completion does not fail the webhook processing")],
     ev=[5], label="webhook workflow triggers cart completion")
rule("MED-035.6", on=PP, if_=["lock.wait > const.cart_lock.timeout"], then=[respond(error="unspecified")],
     ep="inferred", note="outcome of a lock timeout is not stated", label="cart lock wait is bounded at 30 s")

# ---------------------------------------------------------------- MED-037 which webhook actions complete the cart
DROPPED = "['not_supported', 'canceled', 'failed', 'requires_more', 'pending_authorization', 'pending']"
term("MED-037.act", "webhook.action", "input", "enum",
     values=["not_supported", "canceled", "failed", "requires_more", "pending_authorization", "pending", "authorized",
             "captured", "successful"], gloss="the six dropped actions plus those named elsewhere in the sample")
rule("MED-037.1", on=SUB, if_=["webhook.session_id == null"], then=[emit(PP, neg=True)], ev=[0], ep="explicit",
     label="subscriber drops webhooks without a session id")
rule("MED-037.2", on=SUB, if_=["webhook.action in " + DROPPED], then=[emit(PP, neg=True)], ev=[0, 1], ep="explicit",
     note="'Intermediate events ... must not trigger the workflow's cart completion'",
     label="subscriber drops intermediate and failed actions")
defn("MED-037.3", "process_payment.completes_cart", "req.session_id != null and cart.id != null and order == null",
     ev=[2], ep="explicit", label="workflow's own completion condition")
rule("MED-037.4", on=PP, if_=["process_payment.completes_cart"], then=[emit(WF)], ev=[2], ep="explicit")
cons("MED-037.5", "absence", of="guard", on=PP, expr="req.action not in " + DROPPED, ev=[2],
     rel=[rel("contrasts", "MED-037.2")], label="the workflow does not look at the action")
rule("MED-037.6", on=PP, via="direct", mod="may",
     if_=["req.action in " + DROPPED, "process_payment.completes_cart"], then=[emit(WF)],
     rel=[rel("derived_from", "MED-037.4"), rel("derived_from", "MED-037.5")],
     label="direct invocation with any action reaches the completion step")
example("MED-037.e1", of=["MED-037.2"], ev=[3], given={"webhook.action": "pending", "order.exists": False},
        expect={"cart.completed_at": None}, ep="explicit")
