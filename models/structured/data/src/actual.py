from _dsl import *


def set_if(target, value, cond, **kw):
    """set_ with an effect-level condition (workaround: _dsl turns a string `if_` on an effect into a list)."""
    e = set_(target, value, **kw)
    e["if"] = cond
    return e

# Symbols (all money values are integer minor currency units; [m] = budget month, [m-1] = previous month):
#   leftover[m] budget[m] sum_amount[m] carryover[m]   per category
#   to_budget[m] available_funds[m] from_last_month[m] last_month_overspent[m] total_budgeted[m] total_income[m]
#   buffered[m] (manual hold) buffered_auto[m] buffered_selected[m]
#   category.kind in ['expense','income'] ; budget.type in ['envelope','tracking']
# Month arithmetic in examples uses a month index = year*12 + (month-1).

ENV = "budget.type == 'envelope'"
EXP = "category.kind == 'expense'"
INC = "category.kind == 'income'"

term("ACT-001.kind", "category.kind", "entity", "enum", values=["expense", "income"],
     obs=["ACT-001", "ACT-007", "ACT-013", "ACT-030"])
term("ACT-029.type", "budget.type", "config", "enum", values=["envelope", "tracking"], scope="budget file",
     obs=["ACT-029", "ACT-001", "ACT-027", "ACT-034"], gloss="file-level preference selecting the budget mode")

# ---------------------------------------------------------------- ACT-001
defn("ACT-001.1", "leftover[m]",
     "budget[m] + sum_amount[m] + if(carryover[m-1], leftover[m-1], max(0, leftover[m-1]))",
     if_=[ENV, EXP], label="category balance recurrence (envelope)")
term("ACT-001.spent", "sum_amount[m]", "entity", "int", unit="minor currency units",
     gloss="signed sum of the category's transactions in month m; spending is negative")
cons("ACT-001.2", "absence", of="operation", on="call:createBudgetCells", if_=[ENV, INC],
     expr="exists(budget[m]) or exists(leftover[m])",
     note="income categories get no budget/leftover cells in envelope mode")
rule("ACT-001.3", on="time:month boundary m-1 -> m", if_=[ENV, EXP, "leftover[m-1] > 0"],
     then=[set_("leftover[m]", "leftover[m] + leftover[m-1]")], rel=[rel("derived_from", "ACT-001.1")],
     label="money left over rolls into the same category next month")
example("ACT-001.e1", of="ACT-001.1", obs=["ACT-001", "ACT-038"],
        given={"budget[m]": 0, "sum_amount[m]": 0, "carryover[m-1]": False, "leftover[m-1]": 100},
        expect={"leftover[m]": 100})

# ---------------------------------------------------------------- ACT-002
defn("ACT-002.1", "last_month_overspent[m]",
     "sum_over(expense_categories, min(0, leftover[m-1]), not carryover[m-1])", if_=[ENV],
     note="aggregate over all non-income categories, including hidden ones (ACT-027), whose previous-month "
          "rollover flag is not set", rel=[rel("see", "ACT-027")])
cons("ACT-002.2", "invariant", holds="last_month_overspent[m] <= 0", if_=[ENV])
rule("ACT-002.3", on="time:month boundary m-1 -> m", if_=[ENV, EXP, "carryover[m-1] == false", "leftover[m-1] < 0"],
     then=[set_("leftover[m]", "budget[m] + sum_amount[m]", note="balance restarts from zero"),
           set_("to_budget[m]", "to_budget[m] + leftover[m-1]", note="via last_month_overspent[m]")],
     rel=[rel("derived_from", "ACT-001.1"), rel("derived_from", "ACT-002.1"), rel("derived_from", "ACT-004.1")],
     label="default: overspending leaves the category, hits next To Budget")

# ---------------------------------------------------------------- ACT-003
rule("ACT-003.1", on="time:month boundary m-1 -> m", if_=[ENV, EXP, "carryover[m-1] == true", "leftover[m-1] < 0"],
     then=[set_("leftover[m]", "budget[m] + sum_amount[m] + leftover[m-1]"),
           set_("to_budget[m]", "to_budget[m] + leftover[m-1]", neg=True)],
     rel=[rel("exception_of", "ACT-002.3"), rel("see", "ACT-015")],
     label="rollover overspending: deficit stays in the category")
cons("ACT-003.2", "ordering", seq=["carryover[m-1]", "leftover[m]", "last_month_overspent[m]"], ep="inferred",
     key="carryover[m-1]",
     note="the flag governing the transition M -> M+1 is the one stored on month M (previous month), for both "
          "the category balance and the last-month-overspent aggregate; not an ordering in time but 'which "
          "month's flag is read'")
cons("ACT-003.3", "invariant", ep="inferred", intent="unclear",
     holds="counted_in(min(0, leftover[m-1]), leftover[m]) != counted_in(min(0, leftover[m-1]), last_month_overspent[m])",
     if_=[ENV, EXP], rel=[rel("derived_from", "ACT-001.1"), rel("derived_from", "ACT-002.1")],
     label="a deficit is counted exactly once (category or To Budget)",
     note="conservation; stated nowhere, emerges from two formulas reading the same flag")

# ---------------------------------------------------------------- ACT-004
defn("ACT-004.1", "to_budget[m]",
     "available_funds[m] + last_month_overspent[m] + total_budgeted[m] - buffered_selected[m]", if_=[ENV])
defn("ACT-004.2", "available_funds[m]", "total_income[m] + from_last_month[m]", if_=[ENV])
defn("ACT-004.3", "total_budgeted[m]", "-sum_over(categories, budget[m])", if_=[ENV],
     note="stored negated: non-positive when budgets are positive")
cons("ACT-004.4", "invariant", holds="buffered_selected[m] >= 0", mod="not_guaranteed", if_=[ENV],
     note="'>= 0 normally'")
example("ACT-004.e1", of="ACT-004.1", obs=["ACT-004", "ACT-005", "ACT-038"],
        given={"available_funds[m]": -90, "last_month_overspent[m]": 0, "total_budgeted[m]": 0,
               "buffered_selected[m]": 0}, expect={"to_budget[m]": -90},
        note="fixture: January budgets 100, -20 (rollover on) and 10, no income, nothing budgeted in February")
example("ACT-004.e2", of="ACT-004.1", obs=["ACT-004", "ACT-038"],
        given={"available_funds[m]": 0, "last_month_overspent[m]": 0, "total_budgeted[m]": -90,
               "buffered_selected[m]": 0}, expect={"to_budget[m]": -90}, note="January of the same fixture")

# ---------------------------------------------------------------- ACT-005
defn("ACT-005.1", "from_last_month[m]", "to_budget[m-1] + buffered_selected[m-1]", if_=[ENV], ep="explicit")
cons("ACT-005.2", "absence", of="guard", on="time:month boundary m-1 -> m", expr="to_budget[m-1] >= 0",
     ep="inferred", intent="unclear", label="no floor on rolled-over To Budget",
     note="a negative To Budget carries its deficit into next month's available funds, like a surplus")
example("ACT-005.e1", of="ACT-005.1", given={"to_budget[m-1]": -90, "buffered_selected[m-1]": 0},
        expect={"from_last_month[m]": -90}, ep="inferred", obs=["ACT-005", "ACT-038"])

# ---------------------------------------------------------------- ACT-006
defn("ACT-006.1", "buffered_selected[m]", "if(buffered[m] != 0, buffered[m], buffered_auto[m])", if_=[ENV],
     label="manual hold replaces auto hold; 0 means absent")
cons("ACT-006.2", "equivalence", cases=["buffered[m] == 0", "'no manual hold exists for month m'"],
     observable=["buffered_selected[m]"], rel=[rel("derived_from", "ACT-006.1")])

# ---------------------------------------------------------------- ACT-007
defn("ACT-007.1", "buffered_auto[m]", "sum_over(income_categories, sum_amount[m], carryover[m])", if_=[ENV],
     note="sum of month m received amounts of every income category whose flag for the same month m is set")
term("ACT-007.exp", "carryover[m]", "state", "bool", default=False, when=EXP, scope="per category, per month",
     gloss="rollover overspending; read from month m-1 when computing month m",
     obs=["ACT-007", "ACT-003"], rel=[rel("contrasts", "ACT-007.inc")])
term("ACT-007.inc", "carryover[m]", "state", "bool", default=False, when=INC, scope="per category, per month",
     gloss="auto hold; read from the same month m; stored in the same field zero_budgets.carryover",
     rel=[rel("contrasts", "ACT-007.exp")])

# ---------------------------------------------------------------- ACT-008
HOLD = "call:holdForNextMonth"
rule("ACT-008.1", on=HOLD, via="internal", if_=["to_budget[m] <= 0"],
     then=[none(), respond(body="false")], label="hold: nothing written unless To Budget > 0")
rule("ACT-008.2", on=HOLD, via="internal", if_=["to_budget[m] > 0"],
     then=[set_("buffered[m]", "buffered[m] + clamp(req.amount, -buffered[m], max(to_budget[m], 0))"),
           respond(body="true")], label="hold: clamped amount is ADDED to the manual hold")
cons("ACT-008.3", "invariant", holds="buffered[m] >= 0 and 'held amount never exceeds existing money'",
     enforced=[HOLD], mod="should", note="stated intent in a code comment", rel=[rel("see", "ACT-033")])
cons("ACT-008.4", "idempotency", guarantee="not_idempotent", on=HOLD,
     note="repeating the same request accumulates; an over-large request succeeds with a smaller effect; "
          "failure is signalled only by the boolean")
rule("ACT-008.5", on=HOLD, via="internal", if_=["to_budget[m] > 0", "req.amount < 0"],
     then=[set_("buffered[m]", "buffered[m] + max(req.amount, -buffered[m])")],
     rel=[rel("derived_from", "ACT-008.2")], label="negative amount releases up to the existing hold")
sides("ACT-008", side("doc", "enter a custom amount to hold", field="ACT-008.2.then", value="set"),
      side("code", "amount is added to the existing manual hold", field="ACT-008.2.then", value="accumulate"))

# ---------------------------------------------------------------- ACT-009
APIHOLD = "call:holdBudgetForNextMonth"
rule("ACT-009.1", on=APIHOLD, via="api", group="act.api_hold", seq=1, if_=["not file.open"], then=[respond(error="APIError")])
rule("ACT-009.2", on=APIHOLD, via="api", group="act.api_hold", seq=2, if_=["not valid_month(req.month)"],
     then=[respond(error="APIError")])
rule("ACT-009.3", on=APIHOLD, via="api", group="act.api_hold", seq=3, if_=["req.amount <= 0"],
     then=[respond(error="APIError", message="Amount to hold needs to be greater than 0")],
     rel=[rel("contrasts", "ACT-008.5")])
rule("ACT-009.4", on=APIHOLD, via="api", group="act.api_hold", seq=4, if_=["req.amount > 0"],
     then=[emit("call:holdForNextMonth"), respond(body="boolean result of call:holdForNextMonth")],
     intent="unclear", rel=[rel("depends_on", "ACT-008.2")])
sides("ACT-009",
      side("doc", "second argument is `value`, returns Promise<null>", field="ACT-009.4.then", value="null"),
      side("code", "argument is `amount`; handler returns the action's boolean", field="ACT-009.4.then", value="boolean"),
      side("code", "internal action accepts negative amounts (ACT-008); API forbids amount <= 0"))

# ---------------------------------------------------------------- ACT-010
rule("ACT-010.1", on="call:resetHold", then=[set_("buffered[m]", "0")], ep="explicit",
     label="reset hold: unconditional write of manual hold 0")
cons("ACT-010.2", "absence", of="guard", on="call:resetHold", expr="to_budget[m] > 0", ep="explicit")
cons("ACT-010.3", "idempotency", guarantee="idempotent", on="call:resetHold", ep="explicit")
rule("ACT-010.4", on="call:resetHold", if_=["buffered_auto[m] != 0"],
     then=[set_("buffered_selected[m]", "0", neg=True)], ep="inferred",
     rel=[rel("derived_from", "ACT-010.1"), rel("derived_from", "ACT-006.1")],
     label="reset does not release money held by auto hold")
rule("ACT-010.5", on="ui:to_budget_menu.open", if_=["buffered[m] != 0"],
     then=[emit("ui:menu item 'Reset next month\\'s buffer'")], ep="explicit")
rule("ACT-010.6", on="ui:to_budget_menu.open", if_=["buffered[m] == 0", "buffered_auto[m] != 0"],
     then=[emit("ui:menu item 'Disable current auto hold'")], ep="explicit")
cons("ACT-010.7", "absence", of="operation", on="call:resetHold", expr="'resets holds of several months at once'",
     note="holds across several months must be reset month by month")

# ---------------------------------------------------------------- ACT-011
rule("ACT-011.1", on="ui:enable auto hold on income category", via="ui", if_=[INC],
     then=[emit("call:resetHold", note="for the viewed month; first"),
           set_if("carryover[k]", "true", "viewed_month <= k and k <= latest_existing_month",
                note="second; for that category")],
     label="enable auto hold: reset manual hold, then flag fan-out")
cons("ACT-011.2", "ordering", seq=["call:resetHold", "call:setCategoryCarryover"], strict=True,
     note="compound UI action: two server mutations in a fixed order")
sides("ACT-011", side("doc", "current month and the following 12 months", field="span", value="12mo"),
      side("code", "from the viewed month through the latest month that currently exists", field="span",
           value="viewed_month..latest_existing_month"))

# ---------------------------------------------------------------- ACT-012
rule("ACT-012.1", on="ui:to_budget_menu.hold_for_next_month", via="ui",
     then=[emit("call:holdForNextMonth"),
           set_if("carryover[m]", "false", "category.kind == 'income'",
                note="every income category, this single month only")])
rule("ACT-012.2", on="ui:to_budget_menu.open", if_=["to_budget[m] > 0", "buffered_auto[m] == 0"],
     then=[emit("ui:menu item 'Hold for next month'")])
rule("ACT-012.3", on="ui:to_budget_menu.open", if_=["not (to_budget[m] > 0 and buffered_auto[m] == 0)"],
     then=[emit("ui:menu item 'Hold for next month'", neg=True)])
rule("ACT-012.4", on="ui:to_budget_menu.disable_current_auto_hold", via="ui",
     then=[set_if("carryover[m]", "false", "category.kind == 'income'"),
           set_if("carryover[k]", "false", "k > m", neg=True, note="later months' auto hold stays")])

# ---------------------------------------------------------------- ACT-013
APICARRY = "call:setBudgetCarryover"
rule("ACT-013.1", on=APICARRY, via="api", if_=["req.category_id == null"], then=[respond(error="APIError")], ep="explicit")
rule("ACT-013.2", on=APICARRY, via="api", if_=["not category.exists"], then=[respond(error="APIError")], ep="explicit")
rule("ACT-013.3", on=APICARRY, via="api", if_=[INC], then=[respond(error="APIError")], ep="explicit")
cons("ACT-013.4", "absence", of="operation", on=APICARRY, expr="'auto hold can be enabled through the public API'",
     ep="inferred", searched=["api.ts"],
     rel=[rel("derived_from", "ACT-013.3"), rel("derived_from", "ACT-007.inc"), rel("contrasts", "ACT-011.1")])
sides("ACT-013", side("code", "UI path sets the flag on income categories via the internal handler without validation"),
      side("code", "API setBudgetCarryover rejects income categories"))

# ---------------------------------------------------------------- ACT-014
defn("ACT-014.1", "api.month.forNextMonth", "buffered[m]", if_=[ENV],
     note="reports the manual hold cell, not buffered_selected[m]", rel=[rel("contrasts", "ACT-006.1")])
rule("ACT-014.2", on="call:getBudgetMonth", via="api", if_=["buffered[m] == 0", "buffered_auto[m] != 0"],
     then=[respond(body="forNextMonth == 0 and toBudget == to_budget[m]")], mod="may",
     note="toBudget is already reduced by the automatic hold", rel=[rel("derived_from", "ACT-014.1")])
cons("ACT-014.3", "invariant", mod="not_guaranteed",
     holds="api.month.incomeAvailable + api.month.lastMonthOverspent + api.month.totalBudgeted - api.month.forNextMonth == api.month.toBudget",
     note="holds only when no auto hold is active", rel=[rel("see", "ACT-004.1")])

# ---------------------------------------------------------------- ACT-015
CARRY = "call:setCategoryCarryover"
rule("ACT-015.1", on=CARRY, then=[set_if("carryover[k]", "req.flag", "req.start_month <= k and k <= latest_existing_month")],
     ep="explicit", label="flag written for every existing month from start")
term("ACT-015.default", "carryover[m]", "state", "bool", default=False, when="'no stored flag for month m'",
     ep="inferred")
cons("ACT-015.2", "absence", of="effect", on="event:budget month created",
     effect=set_("carryover[m]", "carryover[m-1]"), ep="inferred",
     note="a month created later does not inherit the flag; rollover stops at the old horizon unless set again")
sides("ACT-015", side("doc", "For all future months", field="span", value="unbounded"),
      side("code", "only months existing when the action runs", field="span", value="start..latest_existing_month"))

# ---------------------------------------------------------------- ACT-016
term("ACT-016.before", "const.range_before_earliest", "constant", "int", unit="mo", default=3)
term("ACT-016.min_after", "const.range_min_after_current", "constant", "int", unit="mo", default=12)
term("ACT-016.after_alloc", "const.range_after_latest_allocation", "constant", "int", unit="mo", default=3)
term("ACT-016.max_after", "const.range_max_after_current", "constant", "int", unit="mo", default=60)
defn("ACT-016.start", "budget_range.start",
     "if(has_transactions, earliest_transaction_month, current_month) - const.range_before_earliest")
defn("ACT-016.end", "budget_range.end",
     "if(has_allocation, min(max(current_month + const.range_min_after_current, "
     "latest_allocation_month + const.range_after_latest_allocation), current_month + const.range_max_after_current), "
     "current_month + const.range_min_after_current)")
term("ACT-016.alloc", "latest_allocation_month", "predicate", "other",
     gloss="latest month with a non-zero budget amount (negative amounts count) in the active budget type for a "
           "non-deleted category")
_C = {"const.range_before_earliest": 3, "const.range_min_after_current": 12,
      "const.range_after_latest_allocation": 3, "const.range_max_after_current": 60}
example("ACT-016.e1", of=["ACT-016.start", "ACT-016.end"],
        given=dict(_C, has_transactions=True, earliest_transaction_month=24312, current_month=24321, has_allocation=False),
        expect={"budget_range.start": 24309, "budget_range.end": 24333},
        note="month index = year*12+month-1: earliest txn 2026-01, current 2026-10 -> 2025-10..2027-10")
example("ACT-016.e2", of="ACT-016.end",
        given=dict(_C, current_month=24321, has_allocation=True, latest_allocation_month=24347),
        expect={"budget_range.end": 24350}, note="allocation 2028-12, current 2026-10 -> end 2029-03")
example("ACT-016.e3", of="ACT-016.end",
        given=dict(_C, current_month=24321, has_allocation=True, latest_allocation_month=25188),
        expect={"budget_range.end": 24381}, note="allocation 2099-01, current 2026-10 -> end 2031-10 (cap)")

# ---------------------------------------------------------------- ACT-017
cons("ACT-017.1", "invariant", holds="budget_range.end >= budget_range.end_previous", scope="while a budget file is open",
     label="month range only grows during a session")
rule("ACT-017.2", on="change:allocation cleared", if_=["'the cleared allocation had extended the range'"],
     then=[delete("budget months beyond the recomputed range", neg=True,
                  note="extra months stay reachable for the rest of the session")])
rule("ACT-017.3", on="event:budget file loaded", then=[set_("budget_range.end", "budget_range.end", note="recomputed from stored data (ACT-016.end); range shrinks back")],
     rel=[rel("depends_on", "ACT-016.end")])
rule("ACT-017.4", on="event:budget range extended", then=[create("budget month", where="'month already exists'", neg=True)],
     label="extending the range does not rebuild existing months")

# ---------------------------------------------------------------- ACT-018
TA = "call:transferAvailable"
rule("ACT-018.1", on=TA, then=[set_("budget[m]", "budget[m] + clamp(req.amount, 0, max(to_budget[m], 0))")],
     label="To Budget -> category, saturating", rel=[rel("contrasts", "ACT-019.1")])
cons("ACT-018.2", "invariant", holds="to_budget[m] >= 0 or to_budget[m] == to_budget_before", scope=TA, enforced=[TA],
     label="transferAvailable never makes To Budget negative")
rule("ACT-018.3", on=TA, if_=["to_budget[m] <= 0"], then=[none()], rel=[rel("derived_from", "ACT-018.1")])
rule("ACT-018.4", on=TA, if_=["req.amount < 0"], then=[set_("budget[m]", "budget[m] + req.amount", neg=True)],
     rel=[rel("derived_from", "ACT-018.1")], label="never lowers the category budget")
cons("ACT-018.5", "absence", of="effect", on=TA, effect=respond(error="any"),
     note="silent saturation: the caller gets no signal that less (or nothing) was moved")
example("ACT-018.e1", of="ACT-018.1", given={"to_budget[m]": 9000, "budget[m]": 1000, "req.amount": 3000},
        expect={"budget[m]": 4000}, note="resulting To Budget 6000")
example("ACT-018.e2", of="ACT-018.1", given={"to_budget[m]": 9000, "budget[m]": 1000, "req.amount": 20000},
        expect={"budget[m]": 10000}, note="resulting To Budget 0")
example("ACT-018.e3", of="ACT-018.1", given={"to_budget[m]": -90, "budget[m]": 0, "req.amount": 50},
        expect={"budget[m]": 0}, note="unchanged; budget[m]=0 is a placeholder start value")
example("ACT-018.e4", of="ACT-018.1", given={"to_budget[m]": 9000, "budget[m]": 1000, "req.amount": -500},
        expect={"budget[m]": 1000}, note="unchanged; to_budget and budget start values are placeholders")

# ---------------------------------------------------------------- ACT-019
TC = "call:transferCategory"
rule("ACT-019.1", on=TC, if_=["req.to != 'to-budget'"],
     then=[set_("budget[from]", "budget[from] - req.amount"), set_("budget[to]", "budget[to] + req.amount")],
     ep="explicit")
rule("ACT-019.2", on=TC, if_=["req.to == 'to-budget'"],
     then=[set_("budget[from]", "budget[from] - req.amount")], ep="explicit")
cons("ACT-019.3", "absence", of="guard", on=TC, expr="req.amount <= leftover[from]", ep="explicit",
     rel=[rel("contrasts", "ACT-018.1"), rel("contrasts", "ACT-020.1"), rel("contrasts", "ACT-021.1")],
     label="no overdraft check on category transfer")
cons("ACT-019.4", "absence", of="guard", on=TC, expr="req.amount >= 0", ep="explicit")
rule("ACT-019.5", on=TC, then=[set_("budget[from]", "budget[from] - req.amount", note="may become negative, as may leftover[from]")],
     mod="may", if_=["req.amount > leftover[from]"], rel=[rel("derived_from", "ACT-019.3")])

# ---------------------------------------------------------------- ACT-020
CO = "call:coverOverspending"
defn("ACT-020.moved", "cover_overspending.moved",
     "min(abs(if(req.amount == null or req.amount == 0, leftover[to], req.amount)), available[from])",
     note="available[from] = to_budget[m] when req.from == 'to-budget', else leftover[from]; an explicit amount of "
          "0 is falsy and treated as 'cover the full overspending'")
rule("ACT-020.1", on=CO, if_=["req.from != 'to-budget'", "available[from] > 0",
                              "leftover[to] < 0 or (req.amount != null and req.amount != 0)"],
     then=[set_("budget[to]", "budget[to] + cover_overspending.moved"),
           set_("budget[from]", "budget[from] - cover_overspending.moved"),
           emit("note:budget month movement line", note="ACT-022")])
rule("ACT-020.2", on=CO, if_=["req.from == 'to-budget'", "available[from] > 0",
                              "leftover[to] < 0 or (req.amount != null and req.amount != 0)"],
     then=[set_("budget[to]", "budget[to] + cover_overspending.moved"),
           emit("note:budget month movement line", note="ACT-022")],
     label="cover from To Budget: only the target's budget is raised")
rule("ACT-020.3", on=CO, if_=["(req.amount == null or req.amount == 0) and leftover[to] >= 0"], then=[none()])
rule("ACT-020.4", on=CO, if_=["available[from] <= 0"], then=[none()])
cons("ACT-020.5", "absence", of="guard", on=CO, expr="leftover[to] < 0", if_=["req.amount != null and req.amount != 0"],
     ep="inferred", note="with an explicit amount the target need not be overspent")
cons("ACT-020.6", "absence", of="effect", on=CO, effect=respond(error="any"), note="partial fulfilment is silent")
cons("ACT-020.7", "absence", of="evidence", searched=["loot-core *.test.ts for coverOverspending"], on=CO,
     note="no test found")

# ---------------------------------------------------------------- ACT-021
CB = "call:coverOverbudgeted"
defn("ACT-021.moved", "cover_overbudgeted.moved",
     "min(if(req.amount == null, abs(to_budget[m]), req.amount), leftover[m])")
defn("ACT-021.tb", "cover_overbudgeted.to_budget_after",
     "to_budget[m] + min(if(req.amount == null, abs(to_budget[m]), req.amount), leftover[m])")
defn("ACT-021.lo", "cover_overbudgeted.leftover_after",
     "leftover[m] - min(if(req.amount == null, abs(to_budget[m]), req.amount), leftover[m])")
rule("ACT-021.1", on=CB, if_=["to_budget[m] < 0 or req.amount != null", "leftover[m] > 0"],
     then=[set_("budget[m]", "budget[m] - cover_overbudgeted.moved"),
           emit("note:budget month movement line", note="ACT-022")],
     label="cover over-budgeted month from a category, best effort")
rule("ACT-021.2", on=CB, if_=["req.amount == null and to_budget[m] >= 0"], then=[none()])
rule("ACT-021.3", on=CB, if_=["leftover[m] <= 0"], then=[none()])
example("ACT-021.e1", of=["ACT-021.moved", "ACT-021.tb", "ACT-021.lo"],
        given={"to_budget[m]": -90, "leftover[m]": 100, "req.amount": None},
        expect={"cover_overbudgeted.moved": 90, "cover_overbudgeted.to_budget_after": 0,
                "cover_overbudgeted.leftover_after": 10})
example("ACT-021.e2", of=["ACT-021.moved", "ACT-021.tb", "ACT-021.lo"],
        given={"to_budget[m]": -90, "leftover[m]": 10, "req.amount": None},
        expect={"cover_overbudgeted.moved": 10, "cover_overbudgeted.to_budget_after": -80,
                "cover_overbudgeted.leftover_after": 0})

# ---------------------------------------------------------------- ACT-022
for _i, _ev in enumerate([TC, CO, CB], 1):
    rule(f"ACT-022.{_i}", on=_ev,
         then=[set_("notes[m]", "concat(notes[m], newline, movement_line)",
                    note="existing notes kept; line appended after a newline")],
         if_=["req.to != 'to-budget'"] if _ev == TC else None, label="movement note appended to the month's notes")
defn("ACT-022.line", "movement_line",
     "format('- Reassigned <amount> from <source> → <target> on <Month dd>', req.amount, source, target, now)",
     note="wall-clock current date formatted in the user's language; amount formatted with the passed currency code")
rule("ACT-022.4", on=TA, then=[set_("notes[m]", "concat(notes[m], newline, movement_line)", neg=True)],
     rel=[rel("contrasts", "ACT-022.1")], label="transferAvailable writes no movement note")
cons("ACT-022.5", "idempotency", guarantee="not_idempotent", on="call:transferCategory",
     note="the note accumulates one line per invocation; applies to all three note-writing actions")

# ---------------------------------------------------------------- ACT-023
CPM = "call:copyPreviousMonth"
CPG = "call:copyPreviousMonthGroup"
rule("ACT-023.1", on=CPM, if_=["exists(budget_row[m-1])", "not (budget.type == 'envelope' and category.kind == 'income')",
                               "not category.hidden", "not category.group_hidden"],
     then=[set_("budget[m]", "budget[m-1]")], ep="explicit", label="whole-month copy: only categories with a stored row")
rule("ACT-023.2", on=CPM, if_=["not exists(budget_row[m-1])"], then=[set_("budget[m]", "budget[m-1]", neg=True)],
     ep="inferred", label="whole-month copy: no previous row -> amount kept")
rule("ACT-023.3", on=CPM, if_=["(budget.type == 'envelope' and category.kind == 'income') or category.hidden or category.group_hidden"],
     then=[none()], ep="explicit")
rule("ACT-023.4", on=CPG, if_=["not category.hidden"],
     then=[set_("budget[m]", "if(exists(budget_value[m-1]), budget[m-1], 0)")], ep="explicit",
     rel=[rel("contrasts", "ACT-023.2")], label="group copy: overwrites, 0 if nothing budgeted last month",
     note="applies to each visible category of the group; value read from the sheet")
sides("ACT-023", side("code", "whole-month copy leaves a category with no previous-month row unchanged",
                      field="budget[m]", value="unchanged"),
      side("test", "group copy sets it to 0", field="budget[m]", value="0"),
      side("doc", "use the same budget as last month"))

# ---------------------------------------------------------------- ACT-024
CYE = "call:copyUntilYearEnd"
rule("ACT-024.1", on=CYE,
     then=[set_if("budget[k]", "budget[m]", "exists(month[k]) and k > m and k <= december_of_year(m)",
                note="overwrites whatever is there, including zero"),
           set_if("budget[k]", "budget[m]", "k <= m or k > december_of_year(m)", neg=True)],
     label="copy until year end")
cons("ACT-024.2", "absence", of="guard", on=CYE, expr="budget.type == 'envelope'",
     note="works in both envelope and tracking budgets")
rule("ACT-024.3", on="call:copyGroupUntilYearEnd", if_=["not category.hidden"],
     then=[emit("call:copyUntilYearEnd", note="for every visible category of the group")])
cons("ACT-024.4", "absence", of="guard", on="call:copyGroupUntilYearEnd", expr="category.kind != 'income'",
     intent="unclear", note="unlike the other group bulk actions")
rule("ACT-024.5", on=CYE, if_=["month_of_year(m) == 12"], then=[none()], ep="inferred", rel=[rel("derived_from", "ACT-024.1")])

# ---------------------------------------------------------------- ACT-025
AVG = "call:setNMonthAvg"
defn("ACT-025.window_end", "avg.window_end", "min(target_month - 1, current_month - 1)",
     note="never includes the current calendar month or later")
defn("ACT-025.window_start", "avg.window_start", "max(avg.window_end - req.n + 1, category.first_activity_month)")
term("ACT-025.first", "category.first_activity_month", "predicate", "other",
     gloss="month of the category's first stored budget row or first on-budget transaction")
defn("ACT-025.count", "avg.qualifying_months", "max(0, avg.window_end - avg.window_start + 1)",
     note="divisor; <= req.n")
defn("ACT-025.value", "avg.budget",
     "if(avg.qualifying_months == 0, 0, if(category.kind == 'expense', -round(avg.activity_sum / avg.qualifying_months), "
     "round(avg.activity_sum / avg.qualifying_months)))",
     note="Math.round on the signed mean first (halves toward +infinity), then sign flip for expense categories")
rule("ACT-025.1", on=AVG, then=[set_("budget[target_month]", "avg.budget")])
example("ACT-025.e1", of="ACT-025.value",
        given={"avg.qualifying_months": 3, "category.kind": "expense", "avg.activity_sum": -1800},
        expect={"avg.budget": 600}, note="current month 2024-02, target 2024-04, N=3; activity_sum inferred from result")
example("ACT-025.e2", of="ACT-025.value",
        given={"avg.qualifying_months": 3, "category.kind": "expense", "avg.activity_sum": -1900},
        expect={"avg.budget": 633}, note="same with an extra -100 transaction")

# ---------------------------------------------------------------- ACT-026
term("ACT-026.max", "const.money_abs_max", "constant", "int", default=2251799813685247, unit="minor currency units",
     gloss="2^51 - 1")
cons("ACT-026.1", "invariant", holds="is_integer(cell.value) and abs(cell.value) <= const.money_abs_max",
     enforced=["event:cell computed"], label="integer, bounded money")
rule("ACT-026.2", on="event:cell computed", if_=["not is_integer(cell.value) or abs(cell.value) > const.money_abs_max"],
     then=[respond(error="Error", note="thrown")])
rule("ACT-026.3", on="call:setBudget", if_=["not is_number(req.amount)"], then=[set_("budget[m]", "0")])
rule("ACT-026.4", on="call:setBudget", if_=["is_number(req.amount)", "not is_integer(req.amount)"],
     then=[respond(error="Error", note="thrown")])
rule("ACT-026.5", on="event:cell input read", if_=["not is_number(input) and not is_numeric_string(input)"],
     then=[set_("input", "0")])
rule("ACT-026.6", on="event:cell input read", if_=["is_numeric_string(input)"], then=[set_("input", "parse_number(input)")])
cons("ACT-026.7", "absence", of="guard", on="call:holdForNextMonth", expr="is_integer(req.amount)", ep="inferred",
     note="a non-integer hold would only fail later when To Budget is recomputed")

# ---------------------------------------------------------------- ACT-027
defn("ACT-027.1", "sum_amount[m]",
     "sum_over(transactions, amount, transaction.live and month_of(transaction.date) == m and account.on_budget)")
rule("ACT-027.2", on="event:totals computed", if_=[ENV, "category.hidden or category.group_hidden"],
     then=[emit("include category in group and month totals")])
rule("ACT-027.3", on="event:totals computed", if_=["budget.type == 'tracking'", "category.hidden or category.group_hidden"],
     then=[emit("include category in group and month totals", neg=True)], rel=[rel("contrasts", "ACT-027.2")])

# ---------------------------------------------------------------- ACT-028
rule("ACT-028.1", on="call:setZero", if_=["not category.deleted", "not (budget.type == 'envelope' and category.kind == 'income')"],
     then=[set_("budget[m]", "0")], ep="explicit", label="set to zero includes hidden categories")
cons("ACT-028.2", "absence", of="guard", on="call:setZero", expr="not category.hidden and not category.group_hidden",
     ep="inferred", intent="unclear", rel=[rel("contrasts", "ACT-023.3"), rel("contrasts", "ACT-028.3")])
rule("ACT-028.3", on="call:setNMonthAvgAll", if_=["category.hidden or category.group_hidden"], then=[none()],
     ep="explicit", label="bulk average skips hidden categories")
sides("ACT-028", side("code", "setZero: every non-deleted category incl. hidden", field="scope", value="incl_hidden"),
      side("code", "copy-last-month and average bulk actions skip hidden categories/groups", field="scope", value="excl_hidden"))

# ---------------------------------------------------------------- ACT-029
cons("ACT-029.1", "invariant", holds="stored_separately_per(budget.type, [budget, goal, carryover])",
     label="amounts, goals, rollover flags stored per budget type")
rule("ACT-029.2", on="event:budget computed", if_=["value.budget_type != budget.type"],
     then=[emit("apply value to computed budget", neg=True), set_("budget_range.end", "budget_range.end", neg=True,
                                                                  note="does not extend the month range")],
     label="inactive type's values are inert")
rule("ACT-029.3", on="event:budget file loaded", if_=["budget.type != 'tracking'"], then=[emit("load:hold-for-next-month amounts")])
rule("ACT-029.4", on="event:budget file loaded", if_=["budget.type == 'tracking'"],
     then=[emit("load:hold-for-next-month amounts", neg=True)])
rule("ACT-029.5", on="change:budget.type", then=[delete("computed budget cells", note="all"), create("computed budget cells", note="rebuilt")])
cons("ACT-029.6", "absence", of="guard", on="call:holdForNextMonth", expr="budget.type == 'envelope'", ep="inferred",
     note="effect in a tracking budget not established")

# ---------------------------------------------------------------- ACT-030
DEL = "call:deleteCategory"
rule("ACT-030.1", on=DEL, if_=[EXP, "req.transfer_id != null", "transfer_target.kind == 'expense'"],
     then=[set_if("budget[target][k]", "budget[target][k] + budget[deleted][k]", "exists(month[k])",
                note="every existing month"),
           set_if("transaction.category", "req.transfer_id", "transaction.category == req.category_id"),
           delete("category")])
rule("ACT-030.2", on=DEL, if_=["req.transfer_id != null", "category.kind != transfer_target.kind"],
     then=[respond(error="Error", message="Cannot transfer between income and expense categories."),
           delete("category", neg=True)])
cons("ACT-030.3", "invariant", holds="last_month_overspent[m+1] == last_month_overspent_before[m+1] and to_budget[m+1] == to_budget_before[m+1]",
     enforced=[DEL], scope=DEL, label="a deleted category leaves no overspending behind")
rule("ACT-030.4", on=DEL, if_=[INC, "req.transfer_id != null"],
     then=[set_("budget[target][k]", "budget[target][k] + budget[deleted][k]", neg=True)], intent="observed",
     note="skipped for income categories even in tracking mode (acknowledged TODO)")
rule("ACT-030.5", on=DEL, if_=["req.transfer_id == null"], then=[set_("total_budgeted[k]", "total_budgeted[k] + budget[deleted][k]",
                                                                    note="budgeted amounts drop out of totals")],
     intent="observed", ep="inferred")

# ---------------------------------------------------------------- ACT-031
defn("ACT-031.1", "must_category_transfer",
     "exists_live_transaction(category) or exists_month_with(budget[k] != 0)",
     note="query 'must-category-transfer'; months = existing months")
rule("ACT-031.2", on="ui:delete category", actor="client", via="ui", if_=["must_category_transfer"], mod="should",
     then=[emit("ui:require transfer target")], label="transfer target required (enforced by UI flow)")
cons("ACT-031.3", "absence", of="guard", on=DEL, expr="req.transfer_id != null or not must_category_transfer",
     note="the server delete handler accepts a missing transferId")

# ---------------------------------------------------------------- ACT-032
BASE = "m == budget_range.start"
defn("ACT-032.1", "to_budget[m-1]", "0", if_=[BASE], label="blank sheet before the first budget month")
defn("ACT-032.2", "buffered_selected[m-1]", "0", if_=[BASE])
defn("ACT-032.3", "leftover[m-1]", "0", if_=[BASE], note="for every category")
defn("ACT-032.4", "carryover[m-1]", "false", if_=[BASE], note="for every category")
cons("ACT-032.5", "invariant", holds="m == budget_range.start implies from_last_month[m] == 0 and last_month_overspent[m] == 0",
     ep="inferred", rel=[rel("derived_from", "ACT-032.1"), rel("depends_on", "ACT-016.start")],
     label="all rollover chains start from zero")

# ---------------------------------------------------------------- ACT-033
cons("ACT-033.1", "absence", of="guard", on="change:to_budget", expr="buffered[m] <= to_budget[m] + buffered[m]",
     label="manual hold is not re-validated when To Budget changes",
     note="the hold cell has no dependencies; the clamp exists only inside holdForNextMonth")
cons("ACT-033.2", "invariant", holds="to_budget[m] >= 0", mod="not_guaranteed", if_=["buffered[m] > 0"],
     enforced=[HOLD], rel=[rel("see", "ACT-008.3")],
     note="checked at the instant of holding only; removing income or budgeting more afterwards can make To Budget negative")
rule("ACT-033.3", on="ui:to_budget negative after hold", actor="user", mod="should", then=[emit("call:resetHold")],
     intent="intended", ep="explicit", label="documented remedy: reset the hold")
sides("ACT-033", side("comment", "shouldn't be allowed to pull non-existent money", field="ACT-033.2.enforced", value="standing"),
      side("code", "held <= available is checked only when holding", field="ACT-033.2.enforced", value="call:holdForNextMonth"))

# ---------------------------------------------------------------- ACT-034
TRK = "budget.type == 'tracking'"
defn("ACT-034.1", "leftover[m]", "budget[m] + sum_amount[m] + if(carryover[m-1], leftover[m-1], 0)", if_=[TRK, EXP],
     rel=[rel("contrasts", "ACT-001.1")], label="tracking: nothing carries over unless the flag is set",
     note="with the flag on the whole previous balance, positive or negative, is added")
defn("ACT-034.2", "leftover[m]", "budget[m] - sum_amount[m]", if_=[TRK, INC], note="budgeted minus received")

# ---------------------------------------------------------------- ACT-035
rule("ACT-035.1", on="change:transaction",
     if_=["changed_any([date, account, amount, category, tombstone, is_parent])", "transaction.date != null",
          "transaction.category != null"],
     then=[emit("recompute:sum_amount", note="for the month/category of both the old and the new version")])
rule("ACT-035.2", on="change:transaction",
     if_=["not changed_any([date, account, amount, category, tombstone, is_parent]) or transaction.date == null or transaction.category == null"],
     then=[emit("recompute:sum_amount", neg=True)])
rule("ACT-035.3", on="change:account.offbudget",
     then=[emit("recompute:sum_amount", note="every category used in that account, across all existing months")])

# ---------------------------------------------------------------- ACT-036
caveat("ACT-036.q", "open_question",
       "What happens when two devices move money concurrently and then sync? Not established: whether concurrent "
       "moves merge additively or one write wins, and whether the two writes of one transfer are guaranteed to be "
       "applied together on another device.",
       topic=["call:transferCategory", "call:coverOverspending", "call:holdForNextMonth", "budget[m]"],
       looked_at=["server/budget/actions.ts"], about=["ACT-036.1"])
cons("ACT-036.1", "absence", of="operation", expr="'money-moving action records a delta'", ep="explicit", intent="observed",
     note="every money-moving action (transfer, cover, hold) reads the current budgeted value and writes a new "
          "absolute value per category, in two separate per-category writes")

# ---------------------------------------------------------------- ACT-037
caveat("ACT-037.q", "open_question",
       "Are bulk budget actions (copy last month, set averages, set zero, set rollover across months) undone as a "
       "single step? What unit the undo system groups by was not established.",
       topic=[CPM, AVG, "call:setZero", CARRY], looked_at=["server/budget/actions.ts"], about=["ACT-037.1", "ACT-037.2"])
rule("ACT-037.1", on="event:budget action registered", then=[emit("wrap:mutator(undoable(action))")], ep="explicit",
     intent="observed", note="all budget actions; per-category writes happen inside one batch")
cons("ACT-037.2", "absence", of="guard", on="call:copyPreviousMonth", expr="'each per-category write is awaited'",
     ep="explicit", intent="observed", note="several bulk actions issue writes as `void setBudget(...)`")

# ---------------------------------------------------------------- ACT-038
cons("ACT-038.1", "absence", of="evidence", ep="unknown", intent="unclear",
     searched=["loot-core budget tests", "main.test.ts", "keywords: carryover, last-month-overspent, hold, buffered"],
     rel=[rel("see", "ACT-001.1"), rel("see", "ACT-002.1"), rel("see", "ACT-003.1"), rel("see", "ACT-006.1")],
     label="no direct automated test of the core carryover arithmetic",
     note="positive rollover, overspending deducted from next To Budget, rollover flag, hold/auto-hold precedence "
          "are supported by docs and code only; exercised indirectly via fixtures (ACT-004.e1, ACT-001.e1)")
caveat("ACT-038.q", "open_question",
       "Is there any automated test of the core envelope carryover arithmetic? None found in the files examined; "
       "desktop-client component tests and e2e tests were not examined.",
       topic=["leftover[m]", "last_month_overspent[m]", "buffered_selected[m]"], about=["ACT-038.1"],
       looked_at=["loot-core budget test files", "main.test.ts"])
