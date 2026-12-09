# After the call: the whole flow, from "yes" on the phone to a shop that stays

This is the operator's script and the product's half of it, end to end, for one shop. It starts before
the phone is dialled and ends at the point where a shop is either quietly part of the marketplace or
quietly gone. Every step below says who does it, what the shop sees, and where that step lives in the
code today — or that it does not exist yet.

It assumes the shop said yes. That is the only assumption worth writing a flow around, because the
answer after a call is the one thing the operator controls least and the one thing the product can honour
least. The rest is what we do with it.

Two ideas hold the flow together, and both are ordinary selling rather than clever onboarding.

**Zig Ziglar's order of things.** Ask about their business before you ask for anything. Make the ask the
smallest one that can be answered yes — "can I put one price up for you?" rather than "will you sign
up?" — and then let the shop's own answer do the persuading on the next screen. A shop that has already
said yes three small times does not need to be closed.

**Hormozi's value equation.** The shop is buying certainty, speed and low effort, minus its own risk. So
nothing in this flow asks a hands-on owner to sit down at a computer, nothing asks them to trust a number
we invented, and nothing costs them money unless a driver actually turns up and gets tires put on. There
is no listing fee and no monthly charge, and the fee is per set installed, which means the shop cannot
lose by trying us.

---

## 1. Before the call: what the desk already knows

The call is not cold. By the time it happens the shop is a **prospect** with a record: name, city,
address, phone, the sizes it clearly stocks, and whatever evidence of demand we found — a driver request
in that city / size that we could not fill, a shop a driver named, a size nobody is quoting. That
evidence is the whole reason the call exists.

- **Code today:** `prospects` table and `AdminProspectsPage`, plus `/api/admin/prospects` routes. Demand
  evidence comes from unfilled `leads` rows for a city and size.
- **The rule:** do not call a shop with nothing to offer it. The first sentence of the call should be
  something true about that shop's market, not about us.

## 2. The call: four questions and one small ask

You are not presenting a product. You are finding out whether one price from this shop is worth putting
in front of drivers, and you are writing down four details while you talk. In this order:

1. **"What do you usually put on a set of four here, all in?"** — their number, not ours. It tells you
   what the page can do arithmetic with later, and it tells you whether they think in sets or pairs.
2. **"Who handles the counter when you're not there?"** — the name to ask for. It is also the person who
   will open the email if the owner does not.
3. **"What's the best email for the once-a-week message — the one you actually read?"** — write down
   exactly what they say, `@gmail` included, even if the shop has an `info@` on its website. This is the
   one field that, if wrong, makes everything else invisible.
4. **"How many sets could you take on a normal day?"** — capacity. A shop with no capacity is a shop
   with prices nobody can see; the product says so plainly rather than failing silently.

Then the ask, which is small on purpose: **"Can I put one price up for you now?"** One price, one size,
one package, all-in. Not a catalogue, not a commitment, not a contract.

- **Code today:** nothing here is software. It is the operator's script in `ONBOARDING_SHOPS.md`. The
  four answers land in the prospect record and then in `shops.email`, `shops.counter_contact_name`,
  `shops.install_capacity_per_day`, `shops.phone`, `shops.address`.
- **Gap:** the prospect form does not yet prompt for `counter_contact_name` and `capacity` at the moment
  of the call, so an operator who is not reading the script can convert a shop with those two fields
  empty. The shop then has to fix it on beat 1 — which is why beat 1 exists, but the call is still the
  cheaper place to get it right.

## 3. Ten seconds after "yes": the shop exists and the link is in their inbox

This happens while they are still on the phone. It is the single highest-value minute in the entire
flow, because a hands-on owner who hangs up and means to do it tonight will not.

1. Convert the prospect: `POST /api/admin/prospects/{id}/convert`. This creates the shop in
   `onboarding`, with no prices and nothing published.
2. Check the email on the shop card and fix it if you read it back wrong.
3. Press **Email it**. The link goes out with a subject naming the shop, addressed to the contact by
   name if you captured one, with the link and what it will ask of them.
4. Say the sentence out loud: *"It's in your inbox now. Five minutes on your phone, and you can stop and
   come back."* Then stay on the line while they open it.

The email says three things, and only three: the link, that it takes about five minutes on a phone and
remembers where they stopped, and that there is no listing fee and the fee is only charged when a driver
turns up. That last line is the risk reversal, and it belongs in the first email rather than in a
brochure.

- **Code today:** `POST /api/admin/prospects/{id}/convert`, `POST /api/admin/shops/{id}/welcome`
  (added this slice), `emails.shop_welcome`, the **Email it** button on `AdminShopsPage`. Sending never
  rotates the link; a shop that opens the email twice gets the same page.
- **Rule:** never press **New link** while a shop is on the phone. It revokes the page they may already
  have open. Rotation exists for a leaked link, not for a reminder.
- **Gap:** the welcome email is one message, not a sequence. There is no reminder at 24 hours for a shop
  that did not open it. That is the first thing to add to `PROPOSAL_SHOP_NUDGES.md`'s ladder, and it
  should be one email, not three.

## 4. The first ten minutes: four beats, one page

The shop opens `/shop/{token}/start` on the phone. Four beats, each answering a question the shop would
actually ask, in the order it would ask them.

**Beat 1 — "Is this right?"** The details from the call, pre-filled: the email the weekly message goes
to, who to ask for, and behind a single "also on file" disclosure, address, phone, capacity and the
used-tire answer. The email field is the only one asked outright, because it is the only one we cannot
work around. Everything else is a check: change what is wrong, leave the rest. Two optional questions
about their own work follow — what a set usually runs, how many sets in a normal week.

**Beat 2 — "Put your first price up."** One form: package, size, brand, tier, all-in price. It publishes
immediately, as the shop's first price, because a shop that has just typed a number it stands behind does
not need our permission. If anything needed to make it visible is still missing, the page says which
line, in the same words the rest of the product uses.

**Beat 3 — "One tap a week keeps it true."** The weekly question, answered for every price at once, plus
an honest note about what happens when a price changes.

**Beat 4 — "What lands in your inbox."** The shop's own arithmetic: their average set price times their
sets per week, and the fee stated plainly — per set, only when a driver turns up. The email address is
named here too, with a way back to beat 1 if it is wrong. The reminder switch is here, on by default, with
the off switch visible rather than hidden.

- **Code today:** `intake.start_view`, `intake.save_profile` (new), `intake.save_numbers`,
  `intake.add_offer`, `intake.set_step`; routes `GET /{token}/start`, `POST /{token}/profile`,
  `POST /{token}/numbers`, `POST /{token}/offers`, `POST /{token}/step`, `POST /{token}/quiet`;
  `ShopStartPage.jsx`.
- **Why profile-first:** a shop that fills in the last missing detail and already has a price is
  activated on the spot by the same gate every other path uses, so the price shows without waiting for
  the desk to notice. Fixing a detail is meant to be the end of onboarding, not another ticket.
- **Gap:** beats 2, 3 and 4 have no "come back later" flag — a shop that stops at beat 2 leaves the page
  with no way to say why. A single optional "anything in the way?" line on beat 2 would tell the desk
  more than any analytics could, without collecting anything.

## 5. The first request: one tap, a quote, and no booking

A driver asks. The request is the gate: the driver picks a shop from live prices, and we tell the shop
someone is coming. The shop sees one line — size, package, price they quoted — and one tap: **yes, come
in**. Nothing is held, nothing is reserved, nothing is charged.

- **Code today:** `leads` → `routing.send_alert` → `emails.send(kind="shop_request")`; the shop's own
  page and the reply link; `visits` records the answer.
- **The product's promise to the shop:** every message is about a driver who is actually trying to buy
  tires this week, and nothing in the flow asks them to log in and manage a funnel.

## 6. Install day, and the only time money is mentioned

The driver turns up. The shop fits tires. That is when the $45 a set — or $22.50 a pair — is earned by
us, recorded against `visits.record(came=True)`, and shown back to the shop on a receipt with its own
name, week and arithmetic on it. A shop that is never installed for is never billed.

- **Code today:** `receipt.run_receipts`, `emails.send(kind="shop_receipt", dedupe_key="receipt:{shop}:{week}")`,
  `AdminDeskPage` receipt control.
- **Rule:** no number in a receipt is estimated. If the week is empty, the receipt says the week was empty
  and nothing was charged.

## 7. Weeks one to four: the rituals that keep a shop

| When | What happens | Where |
|---|---|---|
| Every Monday | One email: how many drivers asked, and the one tap that keeps prices true | `emails.send_digest` + `shop_nudges` (planned) |
| Every week | The price goes stale unless confirmed; the shop confirms all with one tap | `offers.confirm`, `/shop/{token}` |
| Every day the desk opens | One digest of everything waiting on a person, sent to named accounts | `POST /api/admin/emails/digest`, `EmailPanel` |
| Continuously | Every message is recorded, with its words, its address and its outcome | `emails.send`, `email_messages` |

The Monday email is the heartbeat. It is the only thing most shops will ever read, so it is written to be
read on a phone in ten seconds: one number, one button, one line saying nothing is owed.

## 8. The shop that goes quiet

A shop that stops confirming prices goes stale, and stale prices stop showing. The desk should know
before the shop does — not to chase it, but because a shop whose prices quietly stopped showing will
believe the product does not work.

- **Code today:** `offers.is_fresh`, `emails._stale_shops` in the daily digest, the `shop-start-banner`
  on `/shop/{token}` when onboarding is unfinished.
- **Gap:** there is no *shop-facing* message for "your prices stopped showing". The digest tells us; the
  shop is told nothing. That is the next email worth writing, and it should carry the one tap that fixes
  it.

## 9. Switching off, without a conversation

Any shop can pause a price, quiet the reminders, or stop responding, and the product's job is to make
each of those one tap and unpunished. A paused price stays on the page with its own status; it does not
vanish, and it does not need an email to us.

- **Code today:** `POST /{token}/offers/{id}/pause`, `POST /{token}/quiet`, shop statuses
  `onboarding / active / paused / inactive`.

## 10. What this flow never does

These are not preferences. They are what makes the flow honest enough for a shop to say yes to.

- It never asks a shop for a password to start. The link is the shop; a new link revokes the old.
- It never publishes a price the shop did not type.
- It never says a driver is coming when a driver has only asked.
- It never charges for a listing, a month, a lead or a click. Only an install.
- It never invents a number, a testimonial, a statistic or a saving, in an email, a page or a receipt.
- It never collects analytics, cookies or session recordings to find out where a shop stopped. It asks,
  or it reads the step the shop itself set.

## 11. Where the flow stands

| Step | Status |
|---|---|
| Prospect record with demand evidence | built |
| The call's four answers captured at the call | partial — script only, form does not prompt |
| Convert to shop | built |
| Link delivered during the call | built this slice (`/welcome`, **Email it**) |
| Beat 1 profile check, pre-filled | built this slice |
| Beats 2-4 | built (slice 2) |
| First request → one tap → quote | built |
| Install → fee → receipt | built |
| Monday digest to shops | wire built, cadence not scheduled |
| Daily digest to the desk | built |
| Stale-shop email to the shop | not built |
| 24-hour reminder after the welcome email | not built |

Both remaining gaps are the same email in two shapes, and both belong on the existing `shop_nudges`
ladder rather than in a new subsystem.
