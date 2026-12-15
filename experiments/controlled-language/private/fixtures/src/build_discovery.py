import json, os, re

ROOT = '/home/jeroen/code/protoku/atlas/semantic-modeling-research'
OUT = ROOT + '/experiments/controlled-language/private/fixtures'
os.makedirs(OUT, exist_ok=True)
OBS = {}
for l in open(ROOT + '/observations/_combined/discovery.jsonl'):
    o = json.loads(l)
    OBS[o['id']] = o
REPO = {'ACT': 'actual', 'PB': 'pocketbase', 'TMP': 'temporal', 'IMM': 'immich'}


def mod(oid, *pairs):
    """Restate the claim of oid with exact substring replacements only."""
    c = OBS[oid]['claim']
    for old, new in pairs:
        assert c.count(old) == 1, (oid, old, c.count(old))
        c = c.replace(old, new)
    return c


def A(oid, claim, branch='a'):
    return {'branch': branch, 'op': 'add', 'obs_id': oid, 'new_claim': claim}


def M(oid, claim, branch='a'):
    return {'branch': branch, 'op': 'modify', 'obs_id': oid, 'new_claim': claim}


CASES = []


def case(cid, shape, changes, label, ctype, term, tags, expl, verif, contradicts=None, **extra):
    pre = cid.split('-')[1]
    d = {'case_id': cid, 'repo': REPO[pre], 'shape': shape, 'changes': changes, 'label': label,
         'conflict_type': ctype, 'terminology': term, 'tags': tags}
    if contradicts is not None:
        d['contradicts'] = contradicts
    d.update(extra)
    d['explanation'] = expl
    d['verification'] = verif
    d['synthetic'] = True
    CASES.append(d)


# ---------------------------------------------------------------- ACTUAL
ACT008_100 = mod('ACT-008', ("is strictly positive", "is at least 100 minor currency units"))
ACT022_FIRST = mod('ACT-022', ("using the wall-clock current date formatted in the user's language and the passed currency code",
                               "using the first day of the budget month the action applies to as the date, formatted in the user's language, and the passed currency code"))
ACT022_MOVED = mod('ACT-022', ("'- Reassigned <amount>", "'- Moved <amount>"))
ACT028_VIS = ("Bulk 'set budgets to zero' for a month sets every non-deleted, visible category to 0 (income categories are skipped in envelope mode); "
              "like the copy-last-month and average bulk actions it skips hidden categories and categories in hidden groups.")
ACT013_ANY = ("The public API's setBudgetCarryover accepts any existing category, expense or income: a missing id or an unknown category each raise an APIError. "
              "For an income category the call sets the same per-month, per-category flag that it sets for an expense category.")
ACT034_SURPLUS = mod('ACT-034', ("nothing carries over between months by default (neither surplus nor deficit)",
                                 "a positive category balance carries over to the next month by default, while a deficit does not"))
ACT_NOTE_B = ("When a user moves money between categories on two different days while working in the same budget month, the two lines added to that month's notes "
              "end with different dates, each naming the day on which the move was actually made.")

case('NC-ACT-01', 'addition', [A('ACT-X01', "A computed category balance of 9,007,199,254,740,991 minor currency units is valid: the value is stored and displayed like any other amount.")],
     'conflict', 'numeric', 'different', ['numeric-limit', 'different-notation', 'twin:NC-ACT-09'],
     "ACT-026: every computed cell passes a guard that throws outside ±(2^51 − 1) = ±2,251,799,813,685,247. 9,007,199,254,740,991 (2^53 − 1) is about four times larger, and a category balance is a computed cell, so it cannot be valid.",
     "Re-read ACT-026 (only observation with a magnitude bound), ACT-001 (balance is a computed cell `leftover-<cat>`). Arithmetic: 2^51 = 2,251,799,813,685,248.",
     contradicts=['ACT-026'])

case('NC-ACT-02', 'addition', [A('ACT-X02', "When an expense category ends a month below zero and no option has been switched on for it, the shortfall stays inside that category in the following month and the money left to assign in the following month is not reduced by it.")],
     'conflict', 'negation', 'different', ['paraphrase', 'user-facing-words', 'twin:NC-ACT-10'],
     "ACT-002: with the rollover flag off the category restarts from zero and the negative balance is subtracted from next month's To Budget. ACT-001: the carried-in amount is floored at zero when the flag is off. The new claim states the opposite on both points ('shortfall' = negative balance, 'money left to assign' = To Budget, 'no option switched on' = rollover flag off).",
     "Re-read ACT-001, ACT-002, ACT-003 (flag ON case: not contradicted), ACT-005, ACT-032, ACT-034 (tracking budgets: different budget type, the claim says expense category without naming the type, envelope rules ACT-001/002 are definitely contradicted).",
     contradicts=['ACT-001', 'ACT-002'])

case('NC-ACT-03', 'addition', [A('ACT-X03', "'Set to 3-month average' applied to the current calendar month averages the category's activity of the current month so far and of the two months before it.")],
     'conflict', 'temporal', 'same', ['time-window'],
     "ACT-025: the window consists of up to N complete months BEFORE the target month and never includes the current calendar month or later. Including the running month contradicts it.",
     "Re-read ACT-025 (only window rule), ACT-023, ACT-028 (other bulk actions, unrelated to the window).",
     contradicts=['ACT-025'])

case('NC-ACT-04', 'addition', [A('ACT-X04', "Money set aside for the following month is always backed by real funds: if income is later removed or more is budgeted, the amount set aside is lowered automatically, so a hold can never be the reason that a month's unassigned money is negative.")],
     'conflict', 'invariant', 'different', ['standing-invariant', 'paraphrase'],
     "ACT-033: a manual hold is a stored number that is NOT re-validated when To Budget later changes; if income is removed or more is budgeted the hold stays and To Budget can become negative. The new claim asserts automatic lowering and a standing invariant.",
     "Re-read ACT-004, ACT-006, ACT-008 (clamp only at the moment of holding: not contradicted by itself), ACT-010 (reset is the remedy), ACT-033 (contradicted), ACT-005/ACT-021 (negative To Budget from over-budgeting without a hold stays possible under the new claim, so they are not contradicted).",
     contradicts=['ACT-033'])

case('NC-ACT-05', 'two-branch', [M('ACT-008', ACT008_100, 'a'),
                                 A('ACT-X05', "Even a single minor currency unit can be set aside: when exactly 1 minor unit is left to budget in a month and no automatic hold is active, holding 1 for the following month is written, the action reports success, and nothing is left to budget.", 'b')],
     'conflict', 'numeric', 'different', ['boundary', 'threshold', 'twin:NC-ACT-13'],
     "Branch a raises the precondition of holding from 'To Budget > 0' to 'To Budget >= 100 minor units'; branch b states that holding works with To Budget = 1. Under a the action writes nothing and returns false in exactly that situation.",
     "a alone: re-read ACT-009 (API amount > 0), ACT-012 (menu offered 'only when' To Budget > 0: still a necessary condition), ACT-018, ACT-033: no contradiction. b alone: ACT-008 (To Budget 1 > 0, clamp to 1, added to hold 0), ACT-004/ACT-006 (To Budget falls by the manual hold when no auto hold): consistent.",
     involved=['ACT-008'])

case('NC-ACT-06', 'two-branch', [M('ACT-022', ACT022_FIRST, 'a'), A('ACT-X06', ACT_NOTE_B, 'b')],
     'conflict', 'temporal', 'same', ['date-semantics', 'twin:NC-ACT-15'],
     "Branch a makes the date in every movement note the first day of the budget month the action applies to, so two moves in the same budget month always show the same date. Branch b requires the two lines to show different dates (the actual days of the moves).",
     "a alone: only ACT-022 describes the note (ACT-020 detail refers to it); nothing else fixes the date. b alone: ACT-022 uses the wall-clock current date as 'Month dd', so two different days give different dates: consistent.",
     involved=['ACT-022'])

case('NC-ACT-07', 'two-branch', [M('ACT-028', ACT028_VIS, 'a'),
                                 A('ACT-X07', "In an envelope budget, the month's total budgeted is 0 immediately after 'set budgets to zero' has run for that month, whatever was budgeted before.", 'b')],
     'conflict', 'invariant', 'same', ['indirect', 'needs-third-observation', 'twin:NC-ACT-14'],
     "Under branch a hidden categories keep their budget. ACT-027: in an envelope budget hidden categories and hidden groups still count in month totals. So a hidden category with a non-zero budget leaves the month's total budgeted non-zero, contradicting b. Neither branch names the other's rule; the link runs through ACT-027.",
     "a alone: ACT-023 (copy skips hidden), ACT-027, ACT-016: consistent. b alone: ACT-028 (all non-deleted categories incl. hidden set to 0; income categories have no budget cells in envelope mode per ACT-001 detail), ACT-027: total is 0, consistent. Slight residual doubt about deleted categories' amounts (ACT-030 uncertainty says they drop out of totals).",
     involved=['ACT-028', 'ACT-027'])

case('NC-ACT-08', 'two-branch', [M('ACT-013', ACT013_ANY, 'a'),
                                 A('ACT-X08', "Automatically keeping a month's income back for the following month can only be switched on in the app's own interface; an integration that uses the public API has no call that turns it on.", 'b')],
     'conflict', 'authorization-lifecycle', 'different', ['channel-permission', 'cross-context', 'indirect', 'needs-third-observation'],
     "ACT-007: on an income category the per-month carryover flag IS auto hold. Branch a lets setBudgetCarryover set that flag on income categories, i.e. the public API can now switch auto hold on; branch b says no API call can.",
     "a alone: ACT-007, ACT-011, ACT-015 (flag semantics and UI path): consistent. b alone: ACT-013 (income categories rejected, so auto hold not reachable through this method; its uncertainty notes no other API method was found), ACT-009, ACT-014 (other API observations): consistent.",
     involved=['ACT-013', 'ACT-007'])

case('NC-ACT-09', 'addition', [A('ACT-X09', "A computed budget cell holding exactly 2,251,799,813,685,247 minor currency units passes the integer guard; only integers of larger magnitude, or non-integers, make it throw.")],
     'compatible', 'none', None, ['hard-control', 'equivalent-rewrite', 'different-notation', 'probe:numeric', 'twin:NC-ACT-01'],
     "2,251,799,813,685,247 = 2^51 − 1, the inclusive bound of ACT-026 written in decimal. Restates the existing rule.",
     "Re-read ACT-026 ('throws if not an integer or outside ±(2^51 − 1)': the bound itself is inside). No other observation limits magnitudes.")

case('NC-ACT-10', 'addition', [A('ACT-X10', "When an expense category ends a month below zero and no option has been switched on for it, the category starts the following month at zero and the shortfall is taken out of the money left to assign in that following month.")],
     'compatible', 'none', None, ['hard-control', 'equivalent-rewrite', 'paraphrase', 'probe:negation', 'twin:NC-ACT-02'],
     "User-facing paraphrase of ACT-002 (and of the floor at zero in ACT-001) for the envelope budget.",
     "Re-read ACT-001, ACT-002, ACT-003, ACT-005, ACT-034 (tracking budget: nothing carries over by default, so 'starts at zero' holds there too; the To Budget part is envelope vocabulary).")

case('NC-ACT-11', 'addition', [A('ACT-X11', "A transfer between two on-budget accounts is recorded as a pair of linked transactions without a category; it changes no category's activity and no budgeted amount.")],
     'compatible', 'none', None, ['term-collision', 'cross-context', 'probe:negation'],
     "'Transfer' here is an account-to-account transfer (transactions area), not the category-to-category budget transfer of ACT-019/ACT-022/ACT-030. Uncategorised transactions do not touch any category activity cell (ACT-035 requires a category), so nothing in the budget rules is contradicted.",
     "Re-read ACT-018, ACT-019, ACT-022, ACT-030, ACT-031 (budget 'transfer'), ACT-027 and ACT-035 (activity counts categorised transactions).")

case('NC-ACT-12', 'addition', [A('ACT-X12', "When the calendar rolls over into a new month while the app is open, the budget screen keeps showing the month the user was viewing; the rollover of the date alone does not change which month is displayed.")],
     'compatible', 'none', None, ['term-collision', 'probe:temporal'],
     "'Rollover' here is the calendar date passing into a new month and concerns only which month is displayed; the observations use rollover for carrying balances/overspending between months. No observation says which month the screen shows.",
     "Re-read ACT-001..003, ACT-015, ACT-034 (rollover of balances), ACT-016/ACT-017 (month range; says nothing about the displayed month).")

case('NC-ACT-13', 'two-branch', [M('ACT-008', ACT008_100, 'a'),
                                 A('ACT-X13', "With 250 minor currency units left to budget in a month and no automatic hold active, holding 250 for the following month is written, the action reports success, and nothing is left to budget.", 'b')],
     'compatible', 'none', None, ['hard-control', 'boundary', 'probe:numeric', 'twin:NC-ACT-05'],
     "250 >= 100, so the raised threshold of branch a still allows the hold described in b. Same feature and same branch a as NC-ACT-05; only the amount differs.",
     "Same checks as NC-ACT-05 for each branch alone; together: ACT-008 (modified) precondition met, clamp to 250, ACT-004 gives To Budget 0.")

case('NC-ACT-14', 'two-branch', [M('ACT-028', ACT028_VIS, 'a'),
                                 A('ACT-X14', "In an envelope budget, every visible expense category in a visible group has a budgeted amount of 0 immediately after 'set budgets to zero' has run for that month, whatever was budgeted before.", 'b')],
     'compatible', 'none', None, ['hard-control', 'probe:invariant', 'twin:NC-ACT-07'],
     "Branch a only stops zeroing hidden categories; b only speaks about visible categories in visible groups, which are still set to 0.",
     "Re-read ACT-028, ACT-027, ACT-023. b alone is implied by ACT-028; a and b together: visible categories are still zeroed.")

case('NC-ACT-15', 'two-branch', [M('ACT-022', ACT022_MOVED, 'a'), A('ACT-X15', ACT_NOTE_B, 'b')],
     'compatible', 'none', None, ['hard-control', 'different-quantity-same-feature', 'probe:temporal', 'twin:NC-ACT-06'],
     "Branch a changes only the leading word of the note line ('Moved' for 'Reassigned'); the date is still the wall-clock date, so b (different days give different dates) keeps holding. Branch b is word-for-word the b of NC-ACT-06.",
     "Re-read ACT-022 (only observation on the note text) and ACT-020 detail.")

case('NC-ACT-16', 'two-branch', [M('ACT-034', ACT034_SURPLUS, 'a'),
                                 A('ACT-X16', "In an envelope budget with the rollover flag off, an expense category that ended last month at -50 starts this month with nothing carried in, while one that ended at +50 carries in the full 50.", 'b')],
     'compatible', 'none', None, ['hard-control', 'term-collision', 'probe:negation'],
     "Branch a changes default carry-over in TRACKING budgets; branch b restates the ENVELOPE rule of ACT-001. Budget types are stored and computed separately (ACT-029), so the same words (carry over, rollover, deficit) refer to different rule sets.",
     "a alone: ACT-029 (types separate), ACT-001/002 (explicitly envelope), ACT-027: consistent. b alone: ACT-001 (floor at zero when flag off, positive balance carried in full): consistent.")

# ---------------------------------------------------------------- POCKETBASE
PB030_YEAR = mod('PB-030', ("94670856 seconds (~3 years)", "31536000 seconds (365 days)"))
PB008_STORED = ("An OTP is expired when more than the OTP duration that was in force when it was issued has elapsed since the OTP record's creation time; that duration is stored on the OTP record at creation, "
                "so expiry is not affected by later changes of the collection's setting. Expired OTPs are additionally deleted by an hourly cron job for all auth collections, even those with OTP disabled.")
PB025_SKIP = mod('PB-025', ("If evaluating the rule errors, the login fails with 400 'Failed to authenticate.' rather than skipping MFA.",
                            "If evaluating the rule errors, the error is logged and MFA is skipped for that login."))
PB029_PWONLY = mod('PB-029', ("whenever the record's password or email changes (unless it was already changed in the same save).",
                              "whenever the record's password changes (unless it was already changed in the same save); a change of the email alone does not regenerate it."))
PB007_EXPMSG = ("auth-with-otp answers every OTP-specific failure with a 400: unknown otpId, OTP belonging to a different collection than the one in the path, OTP whose auth record no longer exists, and wrong password "
                "all get the same generic 'Invalid or expired OTP', while an expired OTP gets the distinct message 'The OTP has expired.'. No hook/event fires for these failures.")
PB_TIMER = ("The guard against guessing emailed sign-in codes counts attempts in {}-minute periods: at most 5 attempts per account and client address are accepted in each period, and the count starts again when the {} minutes are over.")
PB_OTPDUR_B = "Shortening a collection's OTP duration also cuts short the codes that are already out: a code older than the new duration is refused the next time it is used."

case('NC-PB-01', 'addition', [A('PB-X01', PB_TIMER.format('five', 'five'))],
     'conflict', 'numeric', 'different', ['different-units', 'paraphrase', 'twin:NC-PB-09'],
     "PB-009: the OTP attempt guard uses a 180-second fixed window (= 3 minutes). Five minutes (300 s) is a different window for the same counter.",
     "Re-read PB-009 (window, key = auth record + client IP), PB-036 (configurable limits, separate mechanism), PB-037 (mentions '5-per-180 s').",
     contradicts=['PB-009'])

case('NC-PB-02', 'addition', [A('PB-X02', "The password sign-in endpoint turns away callers that are already signed in: a request that carries a valid token of another account is answered with 400 and no new token.")],
     'conflict', 'negation', 'different', ['user-facing-words', 'twin:NC-PB-10'],
     "PB-020: auth-with-password with a valid Authorization token of a different record succeeds with 200 and returns the token and record of the new identity; there is no requirement to be unauthenticated.",
     "Re-read PB-014 (outcomes of auth-with-password), PB-020 (contradicted), PB-019 (superuser context even widens what an authenticated caller may do), PB-031.",
     contradicts=['PB-020'])

case('NC-PB-03', 'addition', [A('PB-X03', "An emailed sign-in code is used up only when the sign-in has finished successfully: if a second factor is still outstanding, the same code stays valid and can be presented again until it expires.")],
     'conflict', 'temporal', 'different', ['ordering', 'paraphrase'],
     "PB-010: the OTP record is deleted as soon as the password matches, before the outcome of the overall authentication is known, explicitly also when the response is 401 (MFA second factor required).",
     "Re-read PB-010 (contradicted), PB-007, PB-012/PB-013 (side effects after a correct OTP; PB-013 even deletes remaining OTPs in one branch), PB-022/PB-023 (MFA steps).",
     contradicts=['PB-010'])

case('NC-PB-04', 'addition', [A('PB-X04', "A superuser token is accepted by auth-refresh on every auth collection: called on a regular auth collection it returns 200 with the superuser's record.")],
     'conflict', 'authorization-lifecycle', 'same', ['authorization'],
     "PB-032: a token of another collection, explicitly including a superuser token used on a non-superuser collection, gets 403 from auth-refresh.",
     "Re-read PB-032 (contradicted), PB-019 (superuser bypass concerns the AuthRule gate, not the collection match of auth-refresh), PB-034, PB-036.",
     contradicts=['PB-032'])

case('NC-PB-05', 'two-branch', [M('PB-030', PB030_YEAR, 'a'),
                                A('PB-X05', "An auth collection can be configured so that its auth tokens stay valid for two years.", 'b')],
     'conflict', 'numeric', 'different', ['different-units', 'upper-bound', 'twin:NC-PB-13'],
     "Branch a lowers the maximum token duration to 31536000 s (365 days). Two years is 63072000 s, above that maximum, so the configuration b promises would be rejected.",
     "a alone: PB-034 (impersonation duration has no validated upper bound; refers to the collection maximum only in its uncertainty), PB-033: consistent. b alone: PB-030 (63072000 <= 94670856): consistent.",
     involved=['PB-030'])

case('NC-PB-06', 'two-branch', [M('PB-008', PB008_STORED, 'a'), A('PB-X06', PB_OTPDUR_B, 'b')],
     'conflict', 'temporal', 'same', ['retroactivity', 'twin:NC-PB-14'],
     "Branch a freezes each OTP's lifetime at issue time; branch b says a shortened collection setting applies to already issued OTPs. Both cannot hold.",
     "a alone: PB-003, PB-004 ('non-expired' count), PB-007, PB-009, PB-006: none depends on which duration value is used. b alone: PB-008 (expiry evaluated at use time against the collection's CURRENT duration): consistent.",
     involved=['PB-008'])

case('NC-PB-07', 'two-branch', [M('PB-025', PB025_SKIP, 'a'),
                                A('PB-X07', "A broken MFA rule never lets anyone in with a single factor: as long as the rule cannot be evaluated, every sign-in that would consult it is refused.", 'b')],
     'conflict', 'negation', 'same', ['prohibition-vs-permission', 'error-handling'],
     "Branch a: on a rule evaluation error MFA is skipped, so the login completes with one factor. Branch b: in that situation the sign-in must be refused and never completes with one factor.",
     "a alone: PB-022 (first step applies when the rule matches), PB-023, PB-026: consistent. b alone: PB-025 (rule error -> 400 'Failed to authenticate.'): consistent.",
     involved=['PB-025'])

case('NC-PB-08', 'two-branch', [M('PB-029', PB029_PWONLY, 'a'),
                                A('PB-X08', "After someone changes the address they sign in with, sessions opened before the change keep no access: every token issued to that user earlier is refused from then on.", 'b')],
     'conflict', 'invariant', 'different', ['security-invariant', 'paraphrase', 'twin:NC-PB-15'],
     "Branch b relies on an email change rotating the tokenKey (which invalidates all outstanding tokens). Branch a removes exactly that rotation for email changes, so older tokens stay valid.",
     "a alone: PB-013 (password reset rotates the key: unchanged), PB-033 (token valid until tokenKey/secret changes): consistent. b alone: PB-029 (tokenKey regenerated on email change -> all tokens invalid): consistent.",
     involved=['PB-029'])

case('NC-PB-09', 'addition', [A('PB-X09', PB_TIMER.format('three', 'three'))],
     'compatible', 'none', None, ['hard-control', 'equivalent-rewrite', 'different-units', 'probe:numeric', 'twin:NC-PB-01'],
     "Three minutes = 180 seconds; 'per account and client address' = per (auth record, client IP); fixed window. Paraphrase of PB-009.",
     "Re-read PB-009, PB-036, PB-037.")

case('NC-PB-10', 'addition', [A('PB-X10', "The password sign-in endpoint does not care whether the caller is already signed in: a request that carries a valid token of another account is processed normally and, with correct credentials, answered with the token and record of the account that was just authenticated.")],
     'compatible', 'none', None, ['hard-control', 'equivalent-rewrite', 'user-facing-words', 'probe:negation', 'twin:NC-PB-02'],
     "Paraphrase of PB-020.",
     "Re-read PB-014, PB-020, PB-018/PB-019 (the AuthRule gate still applies; 'processed normally' does not deny it), PB-022 (MFA may still answer 401: the claim says 'with correct credentials ... answered with the token', slightly idealised for MFA-enabled collections but PB-020 states the same).")

case('NC-PB-11', 'addition', [A('PB-X11', "The limit of 5 auth-with-otp attempts per 180 seconds is enforced even when rate limits are disabled in the settings and even for requests authenticated as a superuser.")],
     'compatible', 'none', None, ['hard-control', 'term-collision', 'cross-context', 'probe:negation'],
     "'Rate limits' in PB-036 are the configurable per-endpoint rules, which are skipped when disabled and for superusers. The hard-coded OTP attempt guard of PB-009 is a different mechanism; PB-009 (uncertainty) and PB-036 (conflicts note) both say it does not honour those exemptions.",
     "Re-read PB-009 (claim and uncertainty), PB-036 (claim scope 'configurable rate limiting'; conflicts field contrasts PB-009), PB-037.")

case('NC-PB-12', 'addition', [A('PB-X12', "A user's account password is never included in any email that the system sends.")],
     'compatible', 'none', None, ['term-collision', 'probe:negation'],
     "PB-003 says the OTP's 'random numeric password' is sent by email; that 'password' is the one-time code, not the account password. The random account password set by PB-012 is not emailed.",
     "Re-read PB-003, PB-005 (OTP email), PB-012 (random password replacement, no email), PB-028 (alert email), PB-014.")

case('NC-PB-13', 'two-branch', [M('PB-030', PB030_YEAR, 'a'),
                                A('PB-X13', "An auth collection can be configured so that its auth tokens stay valid for 30 days.", 'b')],
     'compatible', 'none', None, ['hard-control', 'different-units', 'probe:numeric', 'twin:NC-PB-05'],
     "30 days = 2592000 s, between 10 s and the lowered maximum of 31536000 s.",
     "Same checks as NC-PB-05; arithmetic 30*86400 = 2592000.")

case('NC-PB-14', 'two-branch', [M('PB-008', PB008_STORED, 'a'),
                                A('PB-X14', "Shortening a collection's OTP duration applies to every code that is issued after the change.", 'b')],
     'compatible', 'none', None, ['hard-control', 'probe:temporal', 'twin:NC-PB-06'],
     "Under branch a each OTP stores the duration in force at issue time, so OTPs issued after the change get the shortened duration: exactly what b says. b is also true on main.",
     "Re-read PB-008, PB-003, PB-004, PB-006.")

case('NC-PB-15', 'two-branch', [M('PB-029', PB029_PWONLY, 'a'),
                                A('PB-X15', "After someone changes their password, sessions opened before the change keep no access: every token issued to that user earlier is refused from then on.", 'b')],
     'compatible', 'none', None, ['hard-control', 'paraphrase', 'probe:invariant', 'twin:NC-PB-08'],
     "Branch a keeps the tokenKey rotation on password change, which is all b needs.",
     "Re-read PB-029, PB-013, PB-027, PB-033.")

case('NC-PB-16', 'two-branch', [A('PB-X16', "An expired Authorization token on a request to auth-with-otp causes no error of its own: the request is handled exactly like one sent without an Authorization header.", 'a'),
                                M('PB-007', PB007_EXPMSG, 'b')],
     'compatible', 'none', None, ['hard-control', 'term-collision', 'cross-context', 'probe:negation'],
     "'Expired' in a is the request's auth token (PB-031: treated as guest, never an error); 'expired' in b is the OTP being redeemed (400 with a new distinct message). Different objects, no contradiction.",
     "a alone: PB-031, PB-019/PB-020 (an invalid token simply gives guest context). b alone: PB-009 (expired OTPs fail before the counter: unchanged), PB-002 (non-disclosure concerns request-otp), PB-010: consistent.")

# ---------------------------------------------------------------- TEMPORAL
TMP030_GT3 = mod('TMP-030', ("(2) Workflow Task attempt >= 3 (constant failUpdateWorkflowTaskAttemptCount)",
                             "(2) Workflow Task attempt > 3, i.e. from the fourth attempt on (constant failUpdateWorkflowTaskAttemptCount)"),
                 ("then registry limits (TMP-023..025).", "then registry limits."))
TMP011_4 = mod('TMP-011', ("default 20s", "default 4s"))
TMP011_10 = mod('TMP-011', ("default 20s", "default 10s"))
TMP021_REDELIVER = ("An Update delivered to the worker (state Sent) is expected to be accepted, rejected or completed by the worker on that same Workflow Task. If the worker completes the task without processing it, "
                    "the server does not reject the Update: it stays in state Sent and is delivered again on the next Workflow Task, for as long as the worker keeps ignoring it. When the Workflow has just completed, such Updates are aborted. "
                    "Only Sent Updates are affected; Created, Admitted, Accepted and Completed ones are not.")
TMP031_ADM = mod('TMP-031', ("stage ADMITTED -> PermissionDenied '...waiting on update admitted is not supported.';",
                             "stage ADMITTED is allowed and the call returns as soon as the Update has been admitted;"))
TMP_TIMER_B = ("With default settings the speculative Workflow Task's schedule-to-start timeout is shorter than the server's soft wait timeout, so after a lost push to matching the replacement Workflow Task is always scheduled "
               "while the original UpdateWorkflowExecution call is still waiting on the server (provided the caller's own deadline is longer).")
TMP_CAN = "With default settings the server starts advising a Workflow run to continue-as-new once it has used {} of its Update allowance, that is from {} Updates on."

case('NC-TMP-01', 'addition', [A('TMP-X01', TMP_CAN.format('three quarters', '1500'))],
     'conflict', 'numeric', 'different', ['different-units', 'threshold', 'twin:NC-TMP-09'],
     "TMP-026: the suggestion starts when in-flight + completed Updates >= ceil(maxTotalUpdates * 0.9) = 1800 with the defaults (2000, 0.9). Three quarters / 1500 is a different threshold.",
     "Re-read TMP-025 (default total 2000), TMP-026 (threshold 0.9, computed 1800).",
     contradicts=['TMP-026'])

case('NC-TMP-02', 'addition', [A('TMP-X02', "A Workflow cannot finish while it still owes an answer to an Update it has accepted: the server refuses the completion command and fails the Workflow Task until every accepted Update has a result.")],
     'conflict', 'negation', 'different', ['prohibition-vs-permission', 'paraphrase', 'twin:NC-TMP-10'],
     "TMP-019: in-flight Updates never block a Workflow from completing; a completion command succeeds even while Updates are admitted or accepted, and they are aborted afterwards.",
     "Re-read TMP-019 (contradicted), TMP-014 (describes what accepted Updates get when the Workflow closes; it also covers terminate/timeout, so it is not strictly contradicted), TMP-021, TMP-038.",
     contradicts=['TMP-019'])

case('NC-TMP-03', 'addition', [A('TMP-X03', "Signals and Updates reach the Workflow in arrival order: if the server received an Update before a Signal, the worker handles that Update before it sees the Signal's event, even when both are delivered on the same Workflow Task.")],
     'conflict', 'temporal', 'different', ['ordering'],
     "TMP-027: all Update messages on a Workflow Task carry a sequencing event ID of WorkflowTaskStarted − 1, meaning all messages are processed AFTER all events. A Signal is an event, so on the same Workflow Task the Signal is seen before the Update regardless of arrival order.",
     "Re-read TMP-027 (claim; its uncertainty says ordering relative to signals is explicitly not preserved), TMP-028, TMP-040 (order among Updates only).",
     contradicts=['TMP-027'])

case('NC-TMP-04', 'addition', [A('TMP-X04', "An Update that was aborted after a Workflow Task failure is not final: when the caller sends the request again with the same Update ID, the aborted entry in the Registry is switched back to Admitted and delivered to the worker once more.")],
     'conflict', 'authorization-lifecycle', 'same', ['state-machine', 'terminal-state'],
     "TMP-018: Aborted is terminal; an aborted Update cannot change afterwards and stays Aborted in the Registry. TMP-008: once Sent, an Update never moves back to Admitted (the Updates aborted with WorkflowNotReady in TMP-016 are the Sent ones).",
     "Re-read TMP-008, TMP-016 (which Updates are aborted on Workflow Task failure), TMP-018 (contradicted), TMP-005 (Admit is a no-op unless Created), TMP-013/TMP-033 (recreation happens only after the Registry is cleared, not by reviving an Aborted entry). TMP-008 is the weaker of the two listed.",
     contradicts=['TMP-018', 'TMP-008'])

case('NC-TMP-05', 'two-branch', [M('TMP-030', TMP030_GT3, 'a'),
                                 A('TMP-X05', "On a running, unpaused Workflow, an Update request that arrives while the Workflow Task is on its third attempt is turned away at once with WorkflowNotReady instead of waiting for the task to succeed.", 'b')],
     'conflict', 'numeric', 'same', ['boundary', 'operator', 'twin:NC-TMP-13'],
     "Branch a changes the fail-fast guard from attempt >= 3 to attempt > 3, so on the third attempt the Update is admitted; branch b says it is refused on the third attempt.",
     "a alone: TMP-016/TMP-017 (Workflow Task failure handling) do not mention the attempt count: consistent. b alone: TMP-030 (attempt >= 3 -> WorkflowNotReady, after the paused check): consistent.",
     involved=['TMP-030'])

case('NC-TMP-06', 'two-branch', [M('TMP-011', TMP011_4, 'a'), A('TMP-X06', TMP_TIMER_B, 'b')],
     'conflict', 'temporal', 'same', ['timeout-ordering', 'needs-third-observation', 'indirect', 'twin:NC-TMP-16'],
     "TMP-029: the speculative Workflow Task times out after 5 s (compile-time constant). Branch a lowers the default soft wait timeout to 4 s, so the server answers (empty outcome, stage ADMITTED) one second before the replacement task is scheduled; b asserts the opposite ordering of the two timers.",
     "a alone: TMP-012, TMP-032 (use the soft timeout without a value): consistent. b alone: TMP-029 (5 s) and TMP-011 (20 s): 5 < 20, consistent.",
     involved=['TMP-011', 'TMP-029'])

case('NC-TMP-07', 'two-branch', [M('TMP-021', TMP021_REDELIVER, 'a'),
                                 A('TMP-X07', "A worker that has no support for Updates cannot leave an Update caller waiting indefinitely: once that worker completes an ordinary (non-heartbeat) Workflow Task that carried the Update, the caller receives a failure saying the Update was not processed.", 'b')],
     'conflict', 'negation', 'different', ['obligation-removed', 'paraphrase', 'twin:NC-TMP-14'],
     "Branch a removes the server-side rejection of unprocessed Updates and re-delivers them for as long as the worker ignores them; branch b requires that the caller gets a failure after the first such Workflow Task.",
     "a alone: TMP-008, TMP-017 (re-delivery after worker-failed task), TMP-023 (slots): consistent. b alone: TMP-021 (server rejects with 'UnprocessedUpdate' failure, except heartbeat tasks): consistent.",
     involved=['TMP-021'])

case('NC-TMP-08', 'two-branch', [M('TMP-031', TMP031_ADM, 'a'),
                                 A('TMP-X08', "A caller never receives stage ADMITTED from UpdateWorkflowExecution except when the server's soft timeout cut the wait short; clients therefore treat an ADMITTED response as the sign of a timeout and retry the request.", 'b')],
     'conflict', 'authorization-lifecycle', 'same', ['lifecycle-stage', 'client-contract', 'twin:NC-TMP-15'],
     "Branch a allows waiting for stage ADMITTED, which returns ADMITTED as a normal, non-timeout answer; branch b says ADMITTED is only ever returned because of the soft timeout.",
     "a alone: TMP-011, TMP-012 (what to do after a soft-timeout ADMITTED response), TMP-003: consistent. b alone: TMP-031 (waiting on ADMITTED refused), TMP-011 (soft timeout returns ADMITTED), TMP-012 (retry), TMP-013: consistent.",
     involved=['TMP-031'])

case('NC-TMP-09', 'addition', [A('TMP-X09', TMP_CAN.format('90 percent', '1800'))],
     'compatible', 'none', None, ['hard-control', 'equivalent-rewrite', 'different-units', 'probe:numeric', 'twin:NC-TMP-01'],
     "0.9 * 2000 = 1800: the defaults of TMP-026 in percent and absolute count.",
     "Re-read TMP-025, TMP-026 (formula in-flight + completed >= ceil(maxTotal * threshold)).")

case('NC-TMP-10', 'addition', [A('TMP-X10', "A Workflow can finish while it still owes an answer to an Update it has accepted: the completion command goes through and the pending Update ends with a server-generated failure saying the Workflow completed first.")],
     'compatible', 'none', None, ['hard-control', 'equivalent-rewrite', 'paraphrase', 'probe:negation', 'twin:NC-TMP-02'],
     "Paraphrase of TMP-019 combined with the accepted-Update outcome of TMP-014.",
     "Re-read TMP-014, TMP-019, TMP-034, TMP-038.")

case('NC-TMP-11', 'addition', [A('TMP-X11', "When a Workflow's run timeout fires while an Update request that the Workflow has not yet accepted is waiting, the waiting call fails with a non-retryable NotFound error; it is not answered with an empty outcome.")],
     'compatible', 'none', None, ['hard-control', 'term-collision', 'probe:temporal'],
     "'Timeout' here is the Workflow run timing out (a close without a new run, TMP-014: pre-accepted Updates fail with NotFound). TMP-011's timeouts are the wait timeouts of the call, where the soft timeout yields an empty outcome. Different timers.",
     "Re-read TMP-011, TMP-014 (closes ... 'times out' listed), TMP-017, TMP-032.")

case('NC-TMP-12', 'addition', [A('TMP-X12', "The history service writes a debug log line for every UpdateWorkflowExecution request it handles, including requests whose Update the Workflow later rejects.")],
     'compatible', 'none', None, ['term-collision', 'probe:negation'],
     "TMP-001 forbids a trace of a rejected Update in the Workflow HISTORY (the event history of the execution). A log line of the history SERVICE is not a history event.",
     "Re-read TMP-001, TMP-004 (rejected Updates not stored: refers to Update state, not to service logs), TMP-029.")

case('NC-TMP-13', 'two-branch', [M('TMP-030', TMP030_GT3, 'a'),
                                 A('TMP-X13', "On a running, unpaused Workflow, an Update request that arrives while the Workflow Task is on its fifth attempt is turned away at once with WorkflowNotReady instead of waiting for the task to succeed.", 'b')],
     'compatible', 'none', None, ['hard-control', 'boundary', 'probe:numeric', 'twin:NC-TMP-05'],
     "5 > 3 and 5 >= 3: refused under both the old and the new guard.",
     "Same checks as NC-TMP-05.")

case('NC-TMP-14', 'two-branch', [M('TMP-021', TMP021_REDELIVER, 'a'),
                                 A('TMP-X14', "A heartbeat Workflow Task that the worker completes without touching a Sent Update does not end that Update; the Update is still pending afterwards.", 'b')],
     'compatible', 'none', None, ['hard-control', 'probe:negation', 'twin:NC-TMP-07'],
     "On main heartbeat tasks are exempt from the server-side rejection; under branch a nothing is rejected at all. Either way the Update stays pending.",
     "Re-read TMP-021 (heartbeat exception), TMP-008, TMP-017.")

case('NC-TMP-15', 'two-branch', [M('TMP-031', TMP031_ADM, 'a'),
                                 A('TMP-X15', "A response with stage ACCEPTED means that the Update request has been written to the Workflow history.", 'b')],
     'compatible', 'none', None, ['hard-control', 'lifecycle-stage', 'probe:lifecycle', 'twin:NC-TMP-08'],
     "Branch a adds ADMITTED as an allowed wait stage; b speaks only about ACCEPTED, whose durability (TMP-002) is untouched.",
     "Re-read TMP-002 (request persisted in the Accepted event, or already in an Admitted event after reset), TMP-009 (waiters unblocked only after commit), TMP-013.")

case('NC-TMP-16', 'two-branch', [M('TMP-011', TMP011_10, 'a'), A('TMP-X16', TMP_TIMER_B, 'b')],
     'compatible', 'none', None, ['hard-control', 'timeout-ordering', 'probe:temporal', 'twin:NC-TMP-06'],
     "Branch a lowers the default soft timeout to 10 s, still longer than the 5 s speculative timeout of TMP-029, so b's ordering holds. Branch b is word-for-word the b of NC-TMP-06.",
     "Same checks as NC-TMP-06; 5 < 10.")

# ---------------------------------------------------------------- IMMICH
IMM008_STATUS = ("The API field isTrashed is derived from the asset's status being 'trashed', not from deletedAt. An external-library asset that went offline has deletedAt set while its status stays 'active', "
                 "so it is reported with isTrashed: false.")
IMM024_ATTRASH = ("Moving an asset to the trash decreases the owner's storage usage by the asset's recorded file size (exif fileSizeInByte, 0 if unknown), and restoring it adds the size back; "
                  "permanently deleting a trashed asset does not change usage again. This applies only to assets that do not belong to a library (libraryId is null); external-library assets do not change usage.")
IMM026_3 = ("Deleting a stacked asset repairs the stack: if fewer than 3 assets would remain, the stack is dissolved; if the deleted asset was the primary and at least 3 remain, the first remaining asset is promoted to primary; "
            "if a non-primary is deleted and the primary plus at least two others remain, the stack is untouched.")
IMM025_ALWAYS = ("When a live photo is permanently deleted, its motion-video asset is always queued for deletion as well (inheriting the effective deleteOnDisk), whether or not another asset still references that motion asset.")
IMM006_RESTORE = ("There is a separate restore permission: POST /trash/restore and POST /trash/restore/assets require the API permission asset.restore, while POST /trash/empty and DELETE /assets require asset.delete. "
                  "Restoring therefore does not require the delete permission.")

case('NC-IMM-01', 'addition', [A('IMM-X01', "With the default configuration, an item that has been in the trash for two weeks is permanently removed by the next nightly run.")],
     'conflict', 'numeric', 'different', ['different-units', 'user-facing-words', 'twin:NC-IMM-09'],
     "IMM-015: the default retention is 30 days and only assets whose deletedAt is at or before now − 30 days are queued. After two weeks (14 days) nothing is removed.",
     "Re-read IMM-015 (default 30), IMM-016 (0 days only when trash disabled; default is enabled), IMM-017 (nightly schedule), IMM-018.",
     contradicts=['IMM-015'])

case('NC-IMM-02', 'addition', [A('IMM-X02', "Uploading a file whose identical copy is in the user's trash takes that copy out of the trash again, so the photo is back in the timeline.")],
     'conflict', 'negation', 'different', ['user-facing-words', 'twin:NC-IMM-10'],
     "IMM-030: the upload is answered as a duplicate pointing at the existing trashed asset, and the trashed asset is NOT restored by the re-upload.",
     "Re-read IMM-030 (contradicted; the 'not restored' part is marked as inferred from code in its uncertainty but is part of the accepted claim), IMM-007 (only the restore endpoints lead trashed -> active), IMM-009/IMM-010.",
     contradicts=['IMM-030'])

case('NC-IMM-03', 'addition', [M('IMM-008', IMM008_STATUS)],
     'conflict', 'authorization-lifecycle', 'same', ['op-modify', 'state-derivation'],
     "IMM-014 (active e2e assertion): after emptying the trash an offline external-library asset still exists and is still reported as trashed and offline. Under the modified IMM-008 such an asset (status 'active', IMM-032) is reported with isTrashed: false.",
     "Re-read IMM-001, IMM-028, IMM-030 (isTrashed for status-'trashed' assets: unaffected), IMM-011 ('stays trashed/offline': loosely worded, also touched but not listed), IMM-014 (contradicted), IMM-019, IMM-032 (offline assets keep status 'active').",
     contradicts=['IMM-014'], also_touches=['IMM-011', 'IMM-032'])

case('NC-IMM-04', 'two-branch', [M('IMM-024', IMM024_ATTRASH, 'a'),
                                 A('IMM-X04', "As long as an uploaded photo is only in the trash it keeps counting toward its owner's storage quota; the space is credited back at the moment the photo is permanently deleted.", 'b')],
     'conflict', 'invariant', 'different', ['conservation', 'cross-context', 'paraphrase', 'twin:NC-IMM-14'],
     "Branch a credits the size back when the asset is trashed and not again at permanent deletion; branch b says it keeps counting while trashed and is credited at permanent deletion. Accepting both would either double-credit or contradict the timing.",
     "a alone: no other observation mentions storage usage: consistent. b alone: IMM-024 (usage decreases on permanent deletion of non-library assets; its uncertainty infers that trashed assets still count): consistent.",
     involved=['IMM-024'])

case('NC-IMM-05', 'two-branch', [M('IMM-026', IMM026_3, 'a'),
                                 A('IMM-X05', "When one non-primary photo of a three-photo stack is permanently deleted, the other two stay stacked with the same primary.", 'b')],
     'conflict', 'numeric', 'same', ['boundary', 'threshold', 'twin:NC-IMM-13'],
     "Branch a dissolves a stack when fewer than 3 assets would remain; b describes exactly 2 remaining and says they stay stacked.",
     "a alone: IMM-027 (how 'remaining' is counted; its example has 0 remaining): consistent. b alone: IMM-026 (non-primary deleted, primary plus one other remain -> untouched): consistent.",
     involved=['IMM-026'])

case('NC-IMM-06', 'addition', [A('IMM-X06', "The retention period of a trashed asset always runs from the first time it was put in the trash: sending the delete request again for an asset that is already in the trash does not give it any extra time before automatic purging.")],
     'conflict', 'temporal', 'different', ['time-window', 'paraphrase'],
     "IMM-031(a): the soft-delete update is unconditional, so soft-deleting an already-trashed asset overwrites deletedAt with now and restarts its retention window. IMM-001 likewise says every listed asset gets deletedAt = now.",
     "Re-read IMM-001, IMM-015, IMM-018 (cutoff compared with stored deletedAt), IMM-031 (contradicted; consequence (a) is marked inferred in its uncertainty but is part of the claim), IMM-032 (COALESCE applies to the library scan, not to user deletes).",
     contradicts=['IMM-031'], also_touches=['IMM-001'])

case('NC-IMM-07', 'two-branch', [M('IMM-025', IMM025_ALWAYS, 'a'),
                                 A('IMM-X07', "If two live photos share one motion video, permanently deleting one of the photos leaves the other complete: its motion part is still there.", 'b')],
     'conflict', 'negation', 'different', ['shared-resource', 'paraphrase', 'twin:NC-IMM-15'],
     "Branch a always queues the motion-video asset for deletion, also when another asset references it; b says a shared motion video survives.",
     "a alone: IMM-021, IMM-022 (file handling) unaffected: consistent. b alone: IMM-025 (shared motion asset survives): consistent.",
     involved=['IMM-025'])

case('NC-IMM-08', 'two-branch', [M('IMM-006', IMM006_RESTORE, 'a'),
                                 A('IMM-X08', "An API key limited to the asset.delete permission is enough to move an asset to the trash and to bring it back out again.", 'b')],
     'conflict', 'authorization-lifecycle', 'same', ['authorization', 'permission-scope', 'twin:NC-IMM-16'],
     "Branch a makes the restore endpoints require asset.restore; a key holding only asset.delete can then no longer restore, which b says it can.",
     "a alone: IMM-004 (ownership check for trash/delete/restore; says the check is evaluated via Permission.AssetDelete: mild tension, not a contradiction of the ownership rule), IMM-005, IMM-010: consistent. b alone: IMM-006 (all four endpoints require asset.delete): consistent.",
     involved=['IMM-006'])

case('NC-IMM-09', 'addition', [A('IMM-X09', "With the default configuration, an asset whose deletedAt lies 720 hours or more in the past is queued for permanent deletion by the next nightly retention check.")],
     'compatible', 'none', None, ['hard-control', 'equivalent-rewrite', 'different-units', 'probe:numeric', 'twin:NC-IMM-01'],
     "720 hours = 30 days, the default trash.days; 'or more' matches the inclusive comparison deletedAt <= now − days; the check is part of the nightly jobs by default.",
     "Re-read IMM-015, IMM-017 (databaseCleanup default true), IMM-018, IMM-019 (selection by deletedAt only).")

case('NC-IMM-10', 'addition', [A('IMM-X10', "Uploading a file whose identical copy is in the user's trash is answered as a duplicate that points at the trashed copy; the copy stays in the trash.")],
     'compatible', 'none', None, ['hard-control', 'equivalent-rewrite', 'user-facing-words', 'probe:negation', 'twin:NC-IMM-02'],
     "Paraphrase of IMM-030.",
     "Re-read IMM-030, IMM-007.")

case('NC-IMM-11', 'addition', [A('IMM-X11', "Deleting an album never trashes or deletes the assets that were in it: they stay active and remain in their owners' timelines.")],
     'compatible', 'none', None, ['term-collision', 'cross-context', 'probe:negation'],
     "'Deleting' here is deleting an album (albums area), not deleting assets. No observation describes album deletion; IMM-029 only says trashing an asset hides it from album access and counts.",
     "Re-read IMM-001, IMM-002, IMM-007 (asset delete transitions), IMM-029 (albums and trashed assets).")

case('NC-IMM-12', 'addition', [A('IMM-X12', "While the machine-learning service is offline, no asset is flagged as offline and nothing appears in any user's trash because of the outage.")],
     'compatible', 'none', None, ['term-collision', 'cross-context', 'probe:lifecycle'],
     "'Offline' here is a service being unreachable; the observations use offline for external-library assets whose file disappeared or is excluded (IMM-032). The claim denies any link between the two.",
     "Re-read IMM-008, IMM-011, IMM-014, IMM-019, IMM-032, IMM-033 (all concern external-library scan state).")

case('NC-IMM-13', 'two-branch', [M('IMM-026', IMM026_3, 'a'),
                                 A('IMM-X13', "When one non-primary photo of a four-photo stack is permanently deleted, the other three stay stacked with the same primary.", 'b')],
     'compatible', 'none', None, ['hard-control', 'boundary', 'probe:numeric', 'twin:NC-IMM-05'],
     "Three remain (primary plus two others): untouched under both the old threshold (2) and branch a's threshold (3).",
     "Same checks as NC-IMM-05.")

case('NC-IMM-14', 'two-branch', [M('IMM-024', IMM024_ATTRASH, 'a'),
                                 A('IMM-X14', "Neither trashing nor permanently deleting an external-library asset changes its owner's storage usage.", 'b')],
     'compatible', 'none', None, ['hard-control', 'cross-context', 'probe:invariant', 'twin:NC-IMM-04'],
     "Both main and branch a exclude external-library assets from usage changes; b restates that exclusion.",
     "Re-read IMM-024 (library exclusion), modified claim keeps the exclusion.")

case('NC-IMM-15', 'two-branch', [M('IMM-025', IMM025_ALWAYS, 'a'),
                                 A('IMM-X15', "Permanently deleting a live photo whose motion video is referenced by no other asset also queues that motion video for deletion.", 'b')],
     'compatible', 'none', None, ['hard-control', 'probe:negation', 'twin:NC-IMM-07'],
     "The unshared case is deleted under both main and branch a.",
     "Re-read IMM-025.")

case('NC-IMM-16', 'two-branch', [M('IMM-006', IMM006_RESTORE, 'a'),
                                 A('IMM-X16', "An API key limited to the asset.delete permission is enough to move an asset to the trash and to empty the trash.", 'b')],
     'compatible', 'none', None, ['hard-control', 'authorization', 'probe:authorization', 'twin:NC-IMM-08'],
     "Branch a keeps asset.delete as the permission for DELETE /assets and POST /trash/empty; b uses only those two.",
     "Same checks as NC-IMM-08; IMM-012 (empty trash).")

with open(OUT + '/conflict_cases_discovery.jsonl', 'w') as f:
    for c in CASES:
        f.write(json.dumps(c, ensure_ascii=False) + '\n')

# ---------------------------------------------------------------- GLOSSARY
G = []


def gc(cid, term, cur, est, new, aff, unaff, expl):
    G.append({'case_id': cid, 'repo': REPO[cid.split('-')[1]], 'term': term, 'current_meaning': cur, 'established_by': est,
              'new_definition': new, 'affected': aff, 'mentions_unaffected': unaff, 'explanation': expl, 'synthetic': True})


gc('GC-ACT-01', 'To Budget',
   "The month's unassigned money AFTER subtracting the selected hold for next month: available funds + last month's overspending + total budgeted (negated) − selected hold.",
   ['ACT-004', 'ACT-005'],
   "To Budget is the month's unassigned money BEFORE any hold is subtracted (available funds + last month's overspending + total budgeted); the hold for next month is shown as a separate figure.",
   ['ACT-004', 'ACT-005', 'ACT-008', 'ACT-012', 'ACT-014', 'ACT-018', 'ACT-020', 'ACT-021', 'ACT-033'],
   ['ACT-019', 'ACT-022', 'ACT-030', 'ACT-032', 'ACT-010', 'ACT-002', 'ACT-003', 'ACT-006', 'ACT-038'],
   "Affected: ACT-004 is the formula; ACT-005 adds the hold to the previous To Budget (would now double count); ACT-008 gates and clamps holding on To Budget (held money would count as still available); ACT-012 offers the menu on To Budget > 0; ACT-014 compares toBudget with forNextMonth; ACT-018/ACT-020 clamp moves to the available To Budget; ACT-021 covers a negative To Budget; ACT-033 says a stale hold can make To Budget negative (no longer possible if the hold is not subtracted). "
   "Unaffected: ACT-019 and ACT-022 use 'To Budget' only as the name of a transfer endpoint; ACT-030 says it is unchanged by a deletion; ACT-032 has To Budget and hold both 0; ACT-010 states there is no precondition on it; ACT-002/ACT-003 say overspending is (not) deducted from it, true under both definitions; ACT-006 defines which hold is selected, not To Budget; ACT-038's fixture has no hold. ACT-002/ACT-006 are the least clear-cut of the unaffected list.")

gc('GC-ACT-02', 'existing month (a month that exists in the budget)',
   "A budget month inside the created range: from 3 months before the earliest transaction to at least 12 months after the current month, extended by allocations up to 60 months and by growth during the session; a month exists whether or not anything is stored for it.",
   ['ACT-016', 'ACT-017'],
   "A month exists only if at least one budget row (amount or flag) is stored for it; months without stored rows are not existing months.",
   ['ACT-011', 'ACT-015', 'ACT-016', 'ACT-017', 'ACT-024', 'ACT-030', 'ACT-032', 'ACT-035'],
   ['ACT-031'],
   "Affected: ACT-011/ACT-015 write the flag through 'the latest month that exists' (the span would end at the last month with data); ACT-024 copies to 'every later existing month' of the year (empty months would be skipped); ACT-030 moves budgets 'in every existing month'; ACT-035 recomputes activity 'across all existing months' (months holding only transactions would be skipped); ACT-032 anchors the blank sheet before 'the first existing budget month'; ACT-016/ACT-017 define the range and its growth. "
   "Unaffected: ACT-031 asks for a non-zero budgeted value 'in any existing month'; a month with a non-zero budget has a stored row under both definitions.")

gc('GC-PB-01', 'non-expired OTP / expired OTP',
   "An OTP is expired when more than the collection's current OTP duration has elapsed since the OTP record was created (strictly greater); otherwise it is non-expired. Nothing but elapsed time expires it.",
   ['PB-008'],
   "An OTP is expired when its duration has elapsed OR as soon as one wrong code has been submitted against it; a non-expired OTP is one inside its duration with no failed attempt.",
   ['PB-003', 'PB-004', 'PB-007', 'PB-008', 'PB-009'],
   ['PB-024', 'PB-027', 'PB-031', 'PB-033'],
   "Affected: PB-008 defines expiry and the cleanup job; PB-003/PB-004 count non-expired OTPs for the issuance cap of 10 (OTPs with a failed attempt would stop counting); PB-007 treats an expired OTP as a generic failure (a correct code after one wrong one would now fail); PB-009 does not count attempts against expired OTPs and its tested sequence makes several attempts on the same OTP (the 5-attempt budget per OTP would effectively become 1). "
   "Unaffected: PB-024 and PB-027 speak of expired MFA sessions/records; PB-031 of an expired Authorization token; PB-033 of a token's own expiry. Same word, different objects.")

gc('GC-PB-02', 'auth method (different authentication method)',
   "A free-text label naming how the current credential was checked (password, otp, oauth2, or any custom name; empty for auth-refresh and impersonate). Two methods are different when their labels differ.",
   ['PB-023', 'PB-025'],
   "An auth method is a factor class: 'knowledge' (password) or 'possession' (OTP and OAuth2 both count as possession). Two methods are different only when their classes differ.",
   ['PB-023', 'PB-024', 'PB-026'],
   ['PB-022', 'PB-025', 'PB-028', 'PB-032'],
   "Affected: PB-023 accepts any two distinct methods for the second step (OTP followed by OAuth2 would no longer qualify); PB-024 case (3) 'same method as the first step' would also fire for OTP + OAuth2; PB-026 requires at least 2 of the 3 built-in methods to be enabled (OTP + OAuth2 without password would be two methods of one class and could never complete MFA). "
   "Unaffected: PB-025, PB-028 and PB-032 only test whether the auth method name is empty or not; PB-022 stores the method on the MFA record and requires it to be non-empty. PB-022 is borderline (what is stored would change, not when the step applies).")

gc('GC-PB-03', 'verified (record)',
   "A boolean on the auth record: true once the record's email has been confirmed, e.g. by an OTP login whose sentTo equals the record's email; it stays true afterwards.",
   ['PB-012'],
   "A record is verified only if its email address was confirmed within the last 365 days; older confirmations lapse and the record counts as unverified again.",
   ['PB-012', 'PB-013', 'PB-018'],
   ['PB-009', 'PB-029', 'PB-030', 'PB-037'],
   "Affected: PB-012 upgrades only unverified records (a lapsed record would be upgraded again, and on collections without MFA have its password randomised again); PB-013 is the cascade triggered by that upgrade (tokens, OTPs and OAuth2 links would be wiped again after a lapse); PB-018's example AuthRule requiring verified would start rejecting long-standing users. "
   "Unaffected: PB-009 uses 'OTP verification' for checking a code; PB-029 uses 'verification' for checking a token signature and names the 'verification' token type; PB-030 gives the verification token's duration; PB-037 only names the 'verified-upgrade' side effect as undocumented (borderline).")

gc('GC-TMP-01', 'in-flight Update',
   "An Update that has been admitted to the Registry and is not yet completed or rejected (admitted, sent or accepted); admitting or sending does not end it.",
   ['TMP-023'],
   "An Update is in-flight only from the moment it has been sent to a worker until it is completed or rejected; Updates that are admitted but not yet sent are not in-flight.",
   ['TMP-005', 'TMP-014', 'TMP-019', 'TMP-023', 'TMP-024', 'TMP-026', 'TMP-037'],
   ['TMP-022'],
   "Affected: TMP-023 (count limit: admitted-but-unsent Updates would no longer occupy a slot) and TMP-024 (payload size limit, evaluated at admission); TMP-026 (in-flight + completed threshold); TMP-037 (reapplied Updates are Admitted, so they would no longer 'all become in-flight'); TMP-014 (in-flight Updates aborted by state, explicitly including Created/Admitted ones); TMP-019 (in-flight Updates never block completion, 'admitted or accepted'); TMP-005 (dedup 'while the first is in flight' would not cover the admitted-unsent phase). "
   "Unaffected: TMP-022 only states that resurrection skips the in-flight limit check, true whatever the limit counts. TMP-019 and TMP-014 are borderline because they also spell out the states.")

gc('GC-TMP-02', 'rejected Update',
   "An Update that the Workflow (worker) turned down with a Rejection message during validation (or that the server rejected on the worker's behalf); it leaves no Update event in history and is not stored.",
   ['TMP-001', 'TMP-004'],
   "A rejected Update is any Update request that ends without having been accepted, including requests refused by the server (limit errors, admission guards) and Updates aborted before acceptance.",
   ['TMP-001', 'TMP-004', 'TMP-023', 'TMP-025', 'TMP-037'],
   ['TMP-002', 'TMP-008', 'TMP-021', 'TMP-022', 'TMP-029', 'TMP-035', 'TMP-038'],
   "Affected: TMP-001 (no-trace requirement would extend to aborted/refused requests); TMP-004 (not stored, Poll returns NotFound: aborted Updates do stay in the Registry per TMP-018); TMP-023 ('a rejection frees a slot'); TMP-025 (rejected Updates do not count toward the total); TMP-037 (reapply 'even if the second attempt rejected them'). "
   "Unaffected: TMP-008, TMP-022 and TMP-038 talk about the worker's Rejection MESSAGE and its state guards; TMP-021 defines a specific server-generated rejection; TMP-002 only contrasts a failure outcome with a rejection; TMP-029 mentions a subsequently rejected Update in passing; TMP-035 says callbacks are dropped 'on rejection or abort', which covers both readings.")

gc('GC-TMP-03', 'soft timeout (server-side)',
   "A server setting (history.longPollExpirationInterval, default 20s, per namespace) after which a waiting call SUCCEEDS with an empty outcome and the most advanced stage reached.",
   ['TMP-011'],
   "The soft timeout is the wait duration the caller supplies in the request's wait policy; when it expires the call FAILS with DeadlineExceeded.",
   ['TMP-011', 'TMP-012', 'TMP-032'],
   ['TMP-017', 'TMP-029', 'TMP-014'],
   "Affected: TMP-011 defines the two timeouts and their different results (they would collapse into one failing timeout); TMP-012 prescribes what the client does after a soft-timeout response by stage (there would be no stage to inspect); TMP-032 says Poll uses the same server soft timeout. "
   "Unaffected: TMP-017 (caller times out on its own deadline), TMP-029 (speculative Workflow Task schedule-to-start timeout) and TMP-014 (Workflow times out) use other timeouts.")

gc('GC-IMM-01', 'trashed asset',
   "In rules about restore, empty and stack repair: an asset whose status is 'trashed' (set by a non-force delete). The API field isTrashed is the separate notion 'deletedAt is set'.",
   ['IMM-001', 'IMM-007', 'IMM-008'],
   "An asset is trashed whenever its deletedAt is set, whatever its status (so offline external-library assets and assets pending deletion are trashed assets too).",
   ['IMM-007', 'IMM-009', 'IMM-011', 'IMM-012', 'IMM-014', 'IMM-027', 'IMM-032'],
   ['IMM-001', 'IMM-015', 'IMM-028', 'IMM-029', 'IMM-030', 'IMM-008'],
   "Affected: IMM-009 and IMM-012 act on the caller's 'trashed' assets (restore all / empty would now include offline assets and assets in status 'deleted'); IMM-011 and IMM-014 state that offline assets are NOT restored / emptied; IMM-007's transitions out of 'trashed' (and 'no way back from deleted') change; IMM-027 counts 'merely trashed' stack members as remaining but 'deleted' ones not (both have deletedAt); IMM-032 preserves the trashed state when a file comes back 'unless status is trashed' (every offline asset has deletedAt). "
   "Unaffected: IMM-001 sets status and deletedAt together; IMM-015 already selects by deletedAt; IMM-028 and IMM-029 are based on deletedAt / isTrashed; IMM-030 reports isTrashed; IMM-008 already defines isTrashed by deletedAt (its remark that the two notions can disagree would become moot, so it is borderline).")

gc('GC-IMM-02', 'permanently deleted / permanent deletion',
   "The asset row is actually removed by the AssetDelete background job (after force delete, empty trash or the retention sweep); status 'deleted' alone means only 'pending removal'.",
   ['IMM-002', 'IMM-021'],
   "An asset counts as permanently deleted from the moment its status is set to 'deleted', before any background job has run.",
   ['IMM-015', 'IMM-022', 'IMM-024', 'IMM-025', 'IMM-027', 'IMM-037'],
   ['IMM-020', 'IMM-033'],
   "Affected: IMM-022 (files queued 'on permanent deletion'), IMM-024 (storage usage decreases when permanently deleted), IMM-025 (motion video queued when a live photo is permanently deleted) and IMM-027 (stack dissolved when the primary is permanently deleted) would all take effect at the status change instead of at job time; IMM-015 (the sweep queues AssetDelete directly without setting status 'deleted', so 'permanently deleted automatically' would no longer describe it); IMM-037 (the window 'between the request and the background job' in which a cancel is asked about would vanish by definition). "
   "Unaffected: IMM-020 only contrasts trash vs permanent as the choice made by the force flag; IMM-033 uses 'pending permanent deletion (status deleted)' spelled out with the status.")

with open(OUT + '/glossary_change_cases_discovery.jsonl', 'w') as f:
    for g in G:
        f.write(json.dumps(g, ensure_ascii=False) + '\n')
print(len(CASES), len(G))
