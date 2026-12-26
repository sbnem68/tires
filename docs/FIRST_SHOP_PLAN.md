# Closing the first shop

Written 26 December 2026 against `main` at `9ed6b13`. Planning only: nothing in this document has been
built, sent or changed.

Corrected the same day after a second pass that ran the backend against a local database with the console
email transport. That pass reproduced the welcome-email and billing defects, found that no city can be
opened in production (shortcoming 6), and fixed an earlier mistake about how long a price lasts.


**The short answer.** A shop cannot be onboarded today: the live site is running as staging, it sends no
email, the address the documents give for replies cannot receive mail, and a new production database
would have every city closed to driver requests. After that is fixed, the
biggest reasons to say no are about money and trust: the terms are not written anywhere a shop can keep,
a shop can be charged for its own customers, and there is no driver demand to point to.

## 1. What would keep a shop from onboarding

Code references are file and line at `9ed6b13`. The live results were measured on 26 December 2026.

### A. It cannot happen today

| # | Shortcoming | Evidence | Fixed by |
|---|---|---|---|
| 1 | No email leaves the system. | `https://tires4today.ca/api/health` reports `environment: staging`, `transport: console`, `delivers: false`. | Way 1 |
| 2 | Replies to the documented address bounce. | `tires4today.ca` and `.com` publish a null MX (`0 .`) and `v=spf1 -all`, so `sam@tires4today.ca` cannot receive and the domain cannot send. The emails ask the shop to reply. | Way 1 |
| 3 | The welcome email can be marked sent and never arrive. | The console transport returns success (`notifications.py:402`). The welcome is keyed once per shop (`emails.py:263`), and a repeat returns the old row without sending (`emails.py:179`). Reproduced: three sends reported success with one message ID, and after `rotate=true` the old link returned 404. The desk says "Sent to …" (`AdminShopsPage.jsx:147`). With `rotate=true` the old link dies and no new one goes out. | Way 1 |
| 4 | The public site shows demo shops and demo prices. | Every staging boot seeds them (`Dockerfile` CMD). A shop that looks itself up sees a test site. | Way 1 |
| 5 | The scheduled reminder and Monday receipt jobs document a deleted host. | `t4.up.railway.app` answers 404 "Application not found". I could not read the repository secrets, so I do not know where the jobs point. | Way 1 |
| 6 | No city can take driver requests on a new production database. | The boot seed leaves every city `planned` and unlisted (`seed.py:58`), and requests are refused (`leads.py:128`). The only code that opens a city refuses to run in production (`scenario_open_city.py`); the admin screens only display the state. A shop's first price still answers "showing to drivers now". | Way 1 |

### B. Money and trust

| # | Shortcoming | Evidence | Fixed by |
|---|---|---|---|
| 7 | A shop is billed for its own customers, and has no link to give them. | `lead_origin` is only ever written as `tires4today` (`leads.py:288`). `shop_organic` is never set, although `README.md:276` says it keeps shop leads out of referral reconciliation. Nothing writes `shop_link_shop_id` either, and no screen or email gives a shop a driver link. Reproduced: a request tagged with the shop's own slug was stored as `tires4today` and charged $45. | Way 3 |
| 8 | The fee is easy to miss. | The welcome email names no amount (`emails.py:254`). The amount appears only on the last onboarding screen, and only if the shop answered both optional questions (`ShopStartPage.jsx:546`). | Way 2 |
| 9 | No written terms. | I found no agreement, terms or privacy page: nothing on how the fee is billed or paid, how to dispute a recorded visit, or how to leave. The operator alone records whether a driver came. | Way 2 |
| 10 | The fee screen reads as a threat. | It asks how many sets the shop already puts on, multiplies by four, and shows the fee on all of them (`intake.py:397`). Ten sets a week displays as $1,800 a month in fees. `ONBOARDING_SHOPS.md` §4 planned "how many would you like" and "two a month". | Way 7 |
| 11 | No person or phone number to trust. | Emails are signed "Sam" or "Tires4Today". The ask email says "call me" and gives no number (`routing.py:419`). There is no page for shops; the footer only offers sign-in. | Way 4 |
| 12 | No demand to show. | No shop has signed (`docs/INSTALL_GROWTH_PLAN.md` §1.3) and no channel is running (`docs/LAUNCH_DECISIONS.md` §7). | Ways 5 and 6 |

### C. Friction once a shop says yes

| # | Shortcoming | Evidence | Fixed by |
|---|---|---|---|
| 13 | "It shows to drivers as soon as you send it" is not always true. | A listing also needs an address and daily capacity (`offers.maybe_activate`). The promise is in `emails.py:251` and `ShopStartPage.jsx:411`. | Way 7 |
| 14 | A used-tire shop cannot post a used price during onboarding. | `condition: "new"` is fixed (`ShopStartPage.jsx:197`). | Way 7 |
| 15 | Four prices means at most four sizes. | Two pairs and two sets (`intake.py:80`), one size per price, exact size match only. | Way 8 |
| 16 | Prices two to four wait for the operator. A large price change takes the live price down until approved. | `intake.add_offer`; `intake.confirm_offer`. | Way 8 |
| 17 | Every price entered or confirmed in the shop's link expires on Sunday night. | `offers.confirm` sets expiry to the end of the week (Sunday 23:59 UTC, 7:59 pm Toronto in winter). The Monday email goes out at 13:00 UTC, after prices are already hidden. A price entered on a Saturday lasted two days. | Ways 7 and 10 |
| 18 | Email is the only channel. No text message. | `ShopStartPage.jsx:308`. | Way 10 |
| 19 | Unfinished text on the shop's page. | "Fields we accept: …" (`ShopPage.jsx:442`); "prices checked 7-day window" (`ShopPage.jsx:546`). | Way 7 |

## 2. Ten ways to close the first shop

The target is one independent shop, in one city, with one real price showing and one real driver request
answered. Ways 1 to 4 come before the first ask. Owner "Sam" means a business decision or an account only
he holds. "Build" means a code change, each needing his approval under the checkpoint rules.

Size: **S** is a small change or an errand, **M** is several connected changes.

### 1. Make the product able to reach a shop

- **Do:** finish the production cutover in `docs/LAUNCH_DECISIONS.md` §10 (a claim for it already exists
  on `deploy/production-cutover`). Create a monitored mailbox, replace the null MX, add the sending
  records, set SMTP. Add a supported, approved way to open the first city in production. Point the two scheduled jobs at the live host. Fix the welcome email so a console or
  failed attempt never blocks a real send, and a rotated link is always sent.
- **Owner:** Sam (DNS, mailbox, accounts, which city); Build (welcome email, city opening). **Size:** M.
- **Done when:** `/api/health` shows `production` and `delivers: true`, a welcome email arrives in an
  outside inbox, a reply comes back, no demo shop is public, and a test request in the chosen city is accepted.
- **Until then:** onboard in person (way 6) and do not promise any email.

### 2. Put the whole deal on one page

- **Do:** write it in plain words: $45 per set of four, $22.50 per pair; charged only when a driver we
  sent has tires put on; no listing or monthly fee; how and when it is billed; how to dispute a visit;
  your own customers are free; leave by sending one message. Show the two amounts in the welcome email
  and in onboarding whether or not the shop answered the questions.
- **Owner:** Sam decides billing and dispute terms and has them checked; Build shows them. **Size:** S.
- **Done when:** the shop owner can say back what one install costs and when.

### 3. Promise "your customers are free" and make it true

- **Do:** give each shop a driver link. Record which shop's link a request came through
  (`shop_link_shop_id`), mark it `shop_organic`, record the install, and charge nothing. Decide what happens when a shop-link driver picks a different shop.
- **Owner:** Sam (rule); Build. **Size:** S.
- **Done when:** a test proves a shop-link install has a zero fee and a marketplace install does not.

### 4. Show who is behind it

- **Do:** a one-page sheet and a matching "For shops" page: name, phone, town, legal business name, the
  terms from way 2, a picture of the real card a driver sees, and the "board versus desk" table from
  `ONBOARDING_SHOPS.md` §5. Put the phone number in shop emails.
- **Owner:** Sam (details); Build (page and print). **Size:** S.
- **Done when:** a shop can check us out after the visit without calling.

### 5. Pick ten shops, not three hundred

- **Do:** from the prospect list, take ten independent shops in **one** listed city (Ottawa, Toronto or
  Hamilton). Prefer: owner at the counter, stocks common sizes, already posts prices on Facebook or
  Kijiji, has a quiet bay. Skip chains. Record each call and each "no" with its reason.
- **Owner:** Sam. **Size:** S.
- **Done when:** ten are ranked and each has a reason to call. A city outside the three needs a launch
  decision first, including for the used-tire candidate in Kitchener.

### 6. Walk in and set up the first price together

- **Do:** visit at a quiet hour. Ask the four questions in `SHOP_AFTER_THE_CALL.md` §2. Open the shop's
  link on the owner's phone or yours, enter address, capacity and one real price, and show the driver card on the spot. Ask for one price, not four. Before Monday, plan the reconfirm: the price
  hides on Sunday night.
- **Owner:** Sam. **Size:** S.
- **Done when:** the shop's card is showing to drivers before you leave. This works without email, but
  needs the production site and an open city from way 1.
- **Ask:** "Can I put one price up for you? It costs nothing unless a driver we send gets tires put on."

### 7. Fix what the owner will see in those ten minutes

- **Do:** ask "how many more sets would you like a month?" and show the fee on that number. Say what else
  is needed before a price shows. Add new or used, and the availability note, to the first price. Remove
  the two unfinished lines. Make a confirmation last seven days, or send the reminder before Sunday night
  (Sam decides which).
- **Owner:** Build. **Size:** S.
- **Done when:** someone who has never seen the product finishes on a phone without help.

### 8. Do the price entry for them, around the sizes drivers ask for

- **Do:** the shop sends a price sheet or photo; we enter up to four with the existing CSV import, read
  them back, and publish the same day. Where a shop needs more sizes, raise its slot limit. Choose sizes
  from real requests, or from what the shop says it sells most.
- **Owner:** Sam. **Size:** S, no code.
- **Done when:** all the shop's prices are live the day it sends them.

### 9. Bring a real driver

- **Do:** before and after signing, run the cheapest honest demand test in that city: the one paid Kijiji
  listing in the approved plan and Sam's own network. Give the shop only counted
  requests. Phone the first request to the shop as a favour, then follow with the normal one-tap reply.
  Put a listing online only once a real price backs it.
- **Owner:** Sam. **Size:** M.
- **Done when:** the shop has answered one real request. If there is none yet, say so plainly.

### 10. Offer a founding-shop trial and look after it for two weeks

- **Do (needs Sam's approval, it changes the fee):** waive the fee on the founding shop's first three
  installs, stated in writing as a founding term. Then keep a fixed rhythm: day 0 the card and terms;
  day 2 a call; every Monday morning a call or text to reconfirm the
  price (it stays hidden until someone does) until the shop does it alone; day 14
  ask "what would make you stop?" and write down the answer.
- **Owner:** Sam. **Size:** S.
- **Done when:** the price has stayed fresh for two weeks and the shop wants to continue. If calls and
  texts keep it fresh when email does not, that is the case for building text reminders.

## 3. Order, and when to stop

1. **Before any ask:** ways 1, 2, 3 and 4.
2. **Preparing:** ways 5 and 7.
3. **At the shop:** ways 6 and 8, with the trial from way 10.
4. **After the yes:** ways 9 and 10.

If all ten shops decline, group the reasons before calling ten more. If the reason is "no proof of
drivers", put way 9 ahead of further calls. If it is the fee, that is a pricing decision for Sam, not a
copy change.

**Count, without tracking anyone:** shops asked, visits made, prices entered, prices still fresh on day
14, requests answered.

## 4. Objections and honest answers

| The shop says | Answer |
|---|---|
| "How many customers will I get?" | "I don't know yet and I won't guess. That is why nothing is charged until one gets tires put on." |
| "I already post on Kijiji and Facebook." | "Keep doing that. This is one price, one tap a week, and no ad fee." |
| "You'll charge me for my own regulars." | "No. Drivers from your own link are free." Say this only after way 3 is done. |
| "I don't have time." | "Send me your price sheet and I'll enter it." |
| "Who are you?" | Leave the sheet from way 4 and your number. |

## 5. Rules this plan keeps

No analytics or cookies. No invented numbers, testimonials or urgency. No promise of calls or installs.
Demo data stays marked as demo. The driver finds the tires first and availability is confirmed after the
ask (`ROADMAP.md` §1a).
