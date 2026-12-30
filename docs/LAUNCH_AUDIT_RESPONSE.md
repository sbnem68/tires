# The launch audit, answered finding by finding

**When:** 2026-12-29. **Subject:** the independent driver and shop journey audit delivered that day,
which walked `main` at `679753b` in an isolated local environment and returned three findings plus a
list of things it could not establish. **What this file is for:** one place that says, for each
finding, whether the code agrees, what was done about it, and what is left for Sam to decide. Without
it the next session re-derives the same answers from the same screenshots.

Scope of this response: local reading of the code, local edits, tests, and a pull request. Nothing was
deployed, no hosted database was touched, no migration was run, and no driver or shop was contacted.

## 1. What the audit found, checked against the code

| # | Audit finding | Does the code agree? | Where | Disposition |
|---|---|---|---|---|
| 1 | An operator can record an install before the appointment: one click on "They came" on a booking dated two days out marked the lead `completed`, recorded the install and showed a $35 referral | **Yes, confirmed.** `visits.blocked_reason` checks that the lead is booked, that a quote exists and that no install exists. It never compares the appointment to the clock, so the write is accepted on the day of booking. Nothing in the API or the screen asked for a second confirmation | `backend/visits.py`, `backend/admin_api.py` (`POST /leads/{id}/visit`), `frontend/src/components/admin/LeadQuotePanel.jsx` | **Safeguard added, hard gate deliberately not added.** The screen now names the appointment when it is still ahead and requires a second, differently worded confirmation before it writes. See section 2 and section 3 |
| 2 | A market labelled "Not open for requests yet" still shows offers and accepts requests through to "Request received" | **Yes at the code level.** The badge is driven by `stateOf(city) !== "live"` in `TireMatchPage.jsx`, and the request wizard has no market-state gate of its own, so a non-live city renders the badge and accepts the submission in the same flow | `frontend/src/pages/TireMatchPage.jsx`, seeded city status | **Not changed: this is a policy decision, not a defect.** The audit reached the same conclusion ("the correct policy may intentionally allow preview requests"). It is written up for Sam in section 4 |
| 3 | A four-tire offer card reads "We verify this a set of four is still available" | **Yes, confirmed.** `packageWord` returns "a set of four", the sentence supplies its own "this", and the two were being concatenated | `frontend/src/lib/offers.js`, `frontend/src/components/site/OffersResults.jsx` | **Fixed.** A noun form without the article is used in that sentence, so it reads "We verify this set of four is still available" and "Checks this set of four with ... first". Pinned by a test |

## 2. What changed in this slice

- **The desk cannot record a future visit in one click any more.** `visits.appointment_schedule`
  reports the appointment and whether it is still ahead; `GET /api/admin/leads/{id}/visit` carries
  `appointment_at` and `appointment_in_future`; the desk shows the scheduled time with the reason it
  matters and requires a second confirmation naming what the click will do ("Confirming records the
  install now and bills the shop for it"). Declining records nothing.
- **The offer sentence is grammatical for every package the desk sells**, with the tire count still
  named, which is the reason `packageWord` carries it in the first place.
- **Two tests hold the new behaviour**: `backend/tests/test_ag0297_visit_schedule.py` and additions to
  `frontend/src/components/site/OffersResults.test.js` and
  `frontend/src/components/admin/LeadQuotePanel.test.jsx`.

## 3. Why a confirmation and not a time gate

The audit recommended guarding the transition and warned, correctly, that "a strict time gate alone
could incorrectly block a genuine early install". Both halves of that matter here, and they pull in
opposite directions:

- **A hard gate is wrong** because a driver really can arrive before their slot and be fitted. That
  install is the thing this product is paid for; refusing to record it to satisfy a clock would lose
  the shop's fee and the driver's trust at the same time. The API therefore still accepts an early
  record, and a test
  (`test_recording_early_is_still_possible_so_a_real_early_arrival_is_never_refused`) states that this
  is deliberate rather than an oversight.
- **Doing nothing is also wrong**, which is the failure the audit actually observed: one click, no
  confirmation, on the day the appointment was booked. The mistake it enables is an operator working
  the desk quickly and marking a visit that has not happened, which dates the install wrongly and
  bills a shop for it.

A confirmation costs a genuine early install one extra click and costs an accidental one a deliberate
lie, which is the right trade. What it does not do is produce an audit trail for an authorized
override, because "authorized" is a rule Sam has not set - see the open question in section 4.

## 4. Two decisions the shop side is waiting on Sam for

1. **May a market that is not live accept requests?** Today it can, while the screen says it cannot.
   Either answer is defensible and both are cheap to state: if preview requests are wanted, the badge
   should say what happens to them ("we are not in your city yet - we will hold this request"); if they
   are not, the refusal belongs on the server so every entry point agrees, including direct links.
   Until one is chosen the screen is making a claim the system does not keep, which is the one thing
   `docs/SHOP_VALUE_MAP.md` section 5 forbids.
2. **Should an early record carry an authorized override with a reason and an audit trail?** The
   confirmation added here stops the accident. It does not prove who decided a visit happened before
   its time, and a billing record that cannot be explained later is a dispute waiting to happen. The
   shape I would build, if Sam wants it: an optional `early_arrival_reason` on the visit write, stored
   in the `install_recorded` event payload alongside `appointment_at`, with the same rule the repo
   already applies to corrections - recorded, not silently allowed. It needs a product answer first
   because it decides what an operator is permitted to assert about a visit.

## 5. What this audit did not establish, and nothing here changes

Stated plainly so no one reads this document as a release clearance:

- **Mail has never left the building.** Transport is `console` in staging, so no shop-facing message is
  proven to arrive. Real deliverability, fallbacks and responsiveness remain unverified.
- **The completion path was exercised only with synthetic records.** No real invoice, no real shop
  billed, no real referral collected.
- **The historical staging address returns a 404.** Whether that host is retired is unknown, and it
  does not establish anything about production.
- **The audit walked a happy path.** Every route, browser, locale, size, payment case and accessibility
  requirement is not covered by it, and 14 backend failures on the three-city seed remain expected by
  design rather than fixed.

## 6. Where the shop side stands

The gauge below separates three different things that get confused in status conversations: what is
built and tested, what is built but unproven against the real world, and what is blocked on a decision.
"Ready" in the middle column means a test holds it, not that a shop has used it.

| Surface | Built and held by tests | Unproven or blocked | The conversion lever |
|---|---|---|---|
| Prospect outreach and the signing call | Identification, unsubscribe footer, same-day dedupe, counter contact and capacity required before signing | Whether the pitch converts is unmeasured - no send has left a staging host | The call is the highest-intent moment; anything that shortens the gap between "yes" and a working link is worth more than any page redesign |
| Shop lander and its aliases | The form, the jump link, the confirmation reference, and the alias routes that catch a guessed URL | Real traffic sources are unknown | A shop that typed the wrong URL is the cheapest conversion in the funnel and is already caught |
| Onboarding to first price | Four beats, pre-filled from the application or the call, first price published and the "you are live" mail deduped | The self-publish band holds a price back as `draft` outside 20 percent, $25 to $300 - a recorded trade, not a defect | The first price is the activation event; the shorter that path, the sooner a shop is matchable at all |
| Going live | `offers.maybe_activate` needs one fresh confirmed price, capacity above zero and an address, and flips to `active` by itself | None known | Three facts, no operator needed - this is the strongest part of the shop journey |
| Price freshness | The weekly receipt counts active-but-unconfirmed prices and says how many need a tap, deep-linked to the rack board | The reminder ladder depends on mail that has never been delivered | A stale price is invisible demand loss; the receipt is the one surface that makes it visible to the shop |
| Requests and the relay | Blind before release, full detail after, both directions, with the Arrival Code as the shop's proof | Phone operations and real responsiveness unverified | Keeping the relay symmetric is what makes the shop trust the leads enough to answer them |
| Install, fee and statement | $35 set and $20 pair by the shop's own record, founding offer counted per install, statements per week | No real reconciliation has run; `source=shop_link` bills $0 by client-controlled attribution | Money is attached to a completed install only, which is the honest promise and also the one that needs the completion path to be right - the reason finding 1 matters commercially |
| Photos | Metadata stripped on re-encode | Image content can still show signage or a branded bay - open commercial question | Photos are the main trust signal on a card; moderation policy is the blocker, not the code |
| Mail and nudges | Every message is composed, deduped and recorded | `console` transport: nothing is proven to arrive, and reminders cannot be acted on by a shop that never receives them | **This is the largest single blocker on the shop side.** A reminder a shop never gets is worth zero, and the receipt, the welcome, the live notice and the weekly ask all travel this wire |

## 7. What I would do next, in order

1. **Prove one real email arrives.** Configure a real transport on staging and send one welcome and one
   receipt to a mailbox Sam controls. Every shop-facing promise in the product is downstream of this,
   and it is currently the cheapest high-value unknown to close.
2. **Answer the preview-market question**, because the screen currently claims something the system
   does not do, and a driver who is told "not open" and then served is a trust loss on the demand side
   that no shop conversion work can recover.
3. **Decide whether an early record needs an authorized override**, so the completion path - the only
   event that creates revenue - has a record that survives a dispute.
4. **Measure the two funnels before adding to them.** Eligible visit to tire match to request to
   confirmed quote to accepted quote to completed install, segmented by city and device, plus time to
   first response and partner confirmation rate. Every item in section 6 is an argument about a
   conversion step nobody is currently counting.
5. **Leave the driver path's summary rail alone until it is measured.** It is the largest cost the
   project has already recorded on the driver side, and it is queued in the log rather than forgotten.

## 8. How to check this document

- The visit facts: `backend/visits.py` (`appointment_schedule`, `blocked_reason`, `state`), and
  `backend/tests/test_ag0297_visit_schedule.py`.
- The desk behaviour: `frontend/src/components/admin/LeadQuotePanel.jsx`
  (`data-testid="admin-visit-early-warning"`, `admin-visit-confirm`) and its test file.
- The copy fix: `frontend/src/lib/offers.js` (`PACKAGE_NOUN`, `packageNoun`) and the assertion in
  `frontend/src/components/site/OffersResults.test.js`.
- The market badge: `frontend/src/pages/TireMatchPage.jsx`, `data-testid="city-status-note"`.
