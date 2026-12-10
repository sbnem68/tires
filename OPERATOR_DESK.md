# The operator's desk

How one person runs a city of shops without the day turning into a search problem.

This is the runbook for the two things that decide whether a shop renews: a price that is true this
week, and an answer that arrives while the driver is still deciding.

## What a shop is buying

Four prices, and they are a listing, not a limit:

| Slot | Package | What it answers |
|---|---|---|
| 2 | Pair (2 tires) | "two winters because one was wrecked" |
| 2 | Set of 4 | "I need a set" |

Four is enough for a driver to see a real choice and small enough that a shop can keep all four
current in under a minute a week. That is the whole product promise: every price you see was
confirmed this week. A listing of twenty prices would break it.

More slots are a paid addition. The cap lives on the shop row (`shops.offer_slot_limit`), so a shop
that buys more keeps its offers and nothing is rewritten. Only the operator can raise it:

```
PATCH /api/admin/shops/{shop_id}/listing   {"offer_slot_limit": 6}
```

A shop is told plainly when it is at its listing and what to do about it: *"Your listing covers 4
prices (2 pairs and 2 sets of 4). Reply to this email and we will add more."* Taking a price down
frees a slot immediately, so a shop is never stuck waiting for us.

## What a shop can do on its own link

One private link, no account, no password, one page, works on the phone behind the counter:

- **Confirm** a price for the week. One tap, and it is the only thing that keeps a price on the site.
- **Change** a price. It becomes a draft; the old price stays up until we publish the new one.
- **Take down** a set. Gone from the site immediately.
- **Add** a size. Also a draft, inside its listing.

A shop can never publish itself. A typo in a price is a promise we would have to honour, so the one
irreversible action stays with a person.

## Signing in (AG-0054)

Every admin screen sits behind one sign-in at `/admin/desk`, `/admin/leads`, `/admin/offers`,
`/admin/shops`, `/admin/prospects` and `/admin/accounts`. Type the email the account was set up with and
the token it was given; the gate checks both against `GET /api/admin/me` and then opens the screens in
that tab.

- One sign-in per tab. A refresh keeps you in; closing the tab signs you out. Nothing durable on the
  machine ever holds the token.
- The email must match the account the token belongs to. A right token under someone else's email is
  refused on purpose, so one person's token cannot quietly become the desk's password.
- The header names who is signed in and offers **Sign out**. If a token is revoked while the tab is open,
  the next page load asks you to sign in again instead of failing button by button.
- **Accounts** only appears for an owner, and the API refuses it for anyone else.
- Eight wrong tokens in five minutes from one address buys a wait (429, five minutes). One good sign-in
  clears the count, so a working shift never notices it.
- The first owner is made in a shell, once: `python -m adminauth --name "Name" --role owner --email
  you@example.com` from `backend/`. It prints the token once. From the moment that owner exists the old
  shared `ADMIN_TOKEN` stops opening the desk - that is the bootstrap window closing, not a bug.

## The daily loop, in order

`GET /api/admin/relay/queue?city=hamilton` returns the whole desk:

1. **Chase first.** A shop that was asked and has gone quiet for 90 minutes is a phone call, not a
   second email. This is the top of the list because a waiting driver is the only thing here that
   expires on its own.
2. **Then work the waiting requests.** Oldest first, but a request an agreed offer can answer exactly
   jumps ahead of an older one that cannot: those convert in one message.
3. **Then the shops to nudge.** Whose prices are about to leave the site. Driven by the same
   per-city freshness report, so the call list is never guessed.

Each waiting request carries its three best shops with a price, a reason and a **turn count**.

### Which shop gets asked

The roadmap order stands: the shop the driver arrived from, then the shop whose offer the driver
picked, then cheapest. One correction on top: among equally good shops, the one with the fewest
ask-turns in the city in the last seven days goes first.

That is the fairness rule, and it is deliberately equalising rather than alternating. Two shops at
the same price simply trade turns until their counts match; a shop that never gets asked is a shop
that stops answering its email.

### Manual relay is still the right default

For the first shops in a city, a person should send the request and record the answer. It is how we
learn what shops actually say, what their prices really mean all-in, and which of them answer at all.
The queue makes that manual work fast; it does not pretend to automate it. Automation is earned per
shop, once that shop has shown it answers reliably through its own link.

## The Today screen

`/admin/desk` is the only screen an operator needs to open first. It is one read
(`GET /api/admin/desk`) and one short ordered list: calls to make now, requests one message away,
requests with no price behind them, shops whose prices are about to leave the site, and receipts owed.
The headline is always the thing that expires first, never the thing that is easiest to count.

Why it is laid out that way: the shop is not buying software. It is buying a pre-qualified driver with
a size, a budget and a day - an appointment that is already warm. So the desk is written in those terms.
Each waiting request shows the driver's size, budget band and timing beside the shop's price for it, and
"Copy the ask" puts the exact words on the clipboard so the email, the text and the phone call all say
the same thing. The operator never paraphrases a request into existence.

Two actions live on the screen, and only two: copying the ask, and sending the receipts that are owed.
A lead is still changed on its own panel, in one place, so the desk can never become a quieter second
way to write to one.

Admin hull, and what is still missing:

| Screen | What it runs on |
|---|---|
| `/admin/desk` | today: the queue, the receipts owed, the prices fading |
| `/admin/leads` | one request: assign, ask, record the answer, quote, book |
| `/admin/offers` | prices and photographs, publish and pause |
| `/admin/prospects` | the shop call list, in demand order |

### The shop answers in one tap

Every ask sent through `POST /api/admin/leads/{id}/ask` now carries three links - Yes, Change, Gone -
that open the same page at `/r/{token}`. The shop taps one, and the answer lands on the lead as if you
had typed it: the same rule, the same event, with `actor: shop` so the trail says who said it. A "yes"
confirms the price already listed; when that price has gone (the week rolled over, the offer was
paused), the page asks the shop for a new one rather than inventing it. A "different set" needs a
sentence from the shop.

Two things to know when a shop calls instead. First, opening a link answers nothing - only the tap on
the page does - so a forwarded email cannot confirm for them. Second, a second tap on the same answer
is harmless and changes nothing; a tap on a different answer is refused, because changing an answer is
a conversation, and the lead is still edited in exactly one place.

The links appear only when `PUBLIC_APP_URL` is set; without it the email keeps "reply to this email or
call me", and no link is printed that cannot be built.

### The yes becomes a quote by itself

When a confirmation lands - the shop's tap, or your own entry on the availability screen - the quote is
drawn from it and emailed to the driver immediately, with the 72-hour window on it. You are no longer in
the happy path: there is nothing to build and nothing to send. Open the lead only when the trail says
`quote_auto_skipped` or `quote_auto_failed`, which happens when the price, the set or the email address
is missing, and the reason is written next to the event.

Two things to expect. A lead with no email keeps a draft quote rather than a sent one, so you can read
it down the phone; the shop's reply page says nothing about a message that never went. And a second
confirmation on the same lead does not send a second price - the live quote is reused.

The quote the driver opens now lists what "all in" covers, part by part, and prints when the shop
confirmed it and whether the shop or the desk did the checking. If a shop leaves a note, the driver sees
it in their words, attributed to them.

### When a driver asks you to check again

A quote more than a day old offers the driver one button: "Check this price again". When they tap it
you get an email with the set, the price we quoted, the shop and a link to the lead, and the lead
carries `recheck_requested_at`. That is the warmest thing in the funnel short of an acceptance - the
driver has said the price was interesting and the day was wrong - so call the shop before anything else
in the queue, then record the answer on the availability screen as usual. The quote is drawn and sent
again by itself.

The button only appears when it is honest: more than 24 hours since the check, the quote not accepted,
and no request from the same driver in the last six hours. Outside those, the page explains instead of
offering it, so nobody taps into silence.

The request is a section at the top of Today - "Asked for a fresh check" - above the call list, with the
set, the price, the shop and a phone number. It leaves when it has been answered: a newer confirmation, a
fresh quote, or an acceptance. That is the whole rule, so an answered request cannot sit there teaching
you to ignore the section.

### When a shop says the set has gone

Record the answer as "gone" and the request moves to its own section, "The shop said gone", carrying up
to three shops that could actually answer instead - exact matches first, then close ones, from the same
ranking the availability screen uses, with the shop that said no left out. One link opens the lead and
asks the next shop. When nothing else in the city is priced for that set, the row says so and the work
is a call, not a click: that is the sentence to trust rather than a list of shops that cannot help.

The lead also leaves the call list the moment the answer lands. Chasing a shop that has already answered
was the defect that made the old queue untrustworthy.

Still missing, in the order they matter: an alternatives page for the driver, a per-shop page that shows its listing, its receipt and its link
in one place, a demand signal on the shop's own page ("11 drivers wanted this size and you had no
price"), and a scheduler for the Monday run. None of them needs a new rule; they need a screen or a
link. `RELAY_AUTOMATION_PLAN.md` schedules all four, and settles the one thing this runbook leaves open:
when a shop's own record of answering earns it an ask sent without a person.

## The Monday receipt - the reason a shop stays

Unpaid work is what a shop is being asked for: four prices kept true every week, and a reply to every
request inside a few hours. The other half of the deal - "we send you drivers" - used to be taken on
faith, and faith does not survive a renewal call. So every shop gets a receipt for the period, and the
numbers come from events, never from an estimate.

`GET /api/admin/shops/{id}/receipt` returns the JSON: requests sent to that shop, how many it answered
and the answer rate, what it said (still had it / offered something else / already gone), quotes written
and accepted, appointments booked, installs recorded, and the referral fee owed and paid. It also
returns one summary sentence and exactly one ask - still-open requests first, then a slow answer rate,
then an empty listing, then "nothing needed".

`POST /api/admin/shops/{id}/receipt/send` emails that as plain text, to the shop's own address, through
the same transport as every other shop email. It is the only new write route in this slice, and it is
named in the no-writes allow-list. A shop with no email address gets a 409 rather than a silent nothing.

Three rules the receipt keeps:

- **Counted, not estimated.** Every figure comes from `lead_events` and `installs` filtered to this
  shop. If the answer to "what did this do for me" is zero, it says zero - a zero the operator can
  explain is worth more than a number the shop stops believing.
- **No driver detail.** No name, no phone, no email, and no statement that a driver went elsewhere.
  The shop sees its own work and its own result, nothing else.
- **One ask.** A receipt with four action items is a newsletter. A receipt with one is a habit.

The same two numbers appear on the shop's own page (`week` in `GET /api/shop/{token}`), so the shop
sees them the moment it opens its link, without waiting for Monday.

Timing: send it Monday morning, before the shop's week starts. The receipt is seven days by default and
the window is clamped at 90, so nothing takes an expensive historical query. The 70% answer-rate line
in the ask is a judgement, not data - if shops answer slower than that in practice, change the number,
not the shop.

### The Monday run

`GET /api/admin/receipts/due` is the call to make first, on a Monday, before anything is sent. It
returns two lists: the shops owed a receipt this week, each with its two numbers and the sentence it
would receive; and the shops that are not getting one, each with the reason. A shop is skipped for a
reason you can act on - no email address, paused, a demo row, or already sent this week - never
silently.

`POST /api/admin/receipts/run` with no confirmation is a dry run: it returns the same plan and mails
nobody, which is the safe way to check the wording before it goes to a counter. With `?confirm=true`
it sends every due receipt through the normal transport, in one pass, and stamps each shop so the same
week can never go out twice. A delivery that fails leaves that shop due, so the next run picks it up -
which is the behaviour you want when a mail server hiccups, and the reason the stamp is written only
after the send succeeds.

The run sends nothing to a demo shop and nothing to a shop that is not `active`.

### The clock that now starts it (AG-0051)

`.github/workflows/monday-receipts.yml` runs the same two calls at 13:00 UTC every Monday - 08:00 in
Toronto in winter, 09:00 in summer - so the Monday morning the receipt is written for no longer depends
on somebody remembering. It is a trigger and nothing else: the wording, the rules and the stamp are all
still in `backend/receipt.py`. If the schedule and this page ever disagree, `receipt.py` is right.

Arming it, once, takes two repository secrets:

- `ADMIN_BASE_URL` - the app's public address, no trailing slash (for example `https://t4.up.railway.app`;
  the service answers on `t4`, and `t4t` is a Railway "Application not found" page).
- `SCHEDULER_TOKEN` - from a machine account that can do one thing. Since AG-0055 the simplest way is
  the Accounts screen: sign in as an owner, name it "Monday receipts", choose Scheduler, and copy the
  token it shows once. The shell route still works and is the one to use when the deployed app is not
  reachable:

  ```
  python -m adminauth --name "Monday receipts" --role scheduler
  ```

  The token is printed once and is not recoverable, so put it straight into the secret. The `scheduler`
  role is not an operator: the admin API answers it on `/api/admin/receipts/due` and
  `/api/admin/receipts/run`, and refuses it with a 403 everywhere else, including the accounts screen.
  Revoke it from `/admin/accounts` like any other account if it ever leaks - the next request stops.

Until both secrets exist the workflow stops at its first step and names the missing one, so a
half-armed schedule is a red run with a sentence, not a mystery.

What a run reports, and what to do with it:

- The first step lists who is due and who was skipped, with the reason, into the job summary. Read it
  the way you would read the desk: a shop skipped for "no email address" is a phone call, not a bug.
- A send that fails fails the job. The shop stays due, so next Monday retries it, and the red run is how
  anybody notices the mail server is down. **In production that failure is the expected state today**,
  because `NOTIFY_TRANSPORT` defaults to `none` there and no `SMTP_*` values are set: the run will say so
  in the failure line rather than pretend a receipt went out.
- A manual dispatch from the Actions tab defaults to a dry run. Tick `confirm` to send on any other day,
  which is what to do if a Monday is missed.

## What a full city looks like

Three active shops in Hamilton, all with agreed offers, is enough for the request to be worth
sending: two choices for the driver and a rotation that keeps every shop in play. The code does not
treat three as special - it treats *any* shop with an exact, this-week price as askable - but three
is the point where the queue is useful rather than a list of one.

At three hundred shops the shape does not change. The queue is per city; the freshness dial is per
city; the turn count is per city. Nothing in the operator's day grows with the number of shops
except the number of rows to clear, and those clear faster because most of them are a tap in the
shop's own link rather than a phone call.

## Endpoints

| Route | Who | What it does |
|---|---|---|
| `GET /api/admin/me` | any signed-in person | Who this token belongs to: name, role, email, no token |
| `GET /api/admin/relay/queue?city=` | operator | Chase list, waiting requests, nudge list, next action |
| `GET /api/admin/leads/{id}/ask-message?shop_id=` | operator | The exact words to send this shop |
| `POST /api/admin/leads/{id}/assign` | operator | Choose the shop |
| `POST /api/admin/leads/{id}/ask` | operator | Send the request, or record a phone call |
| `POST /api/admin/leads/{id}/availability` | operator | Record what the shop said |
| `PATCH /api/admin/shops/{id}/listing` | operator | Raise a shop's listing |
| `GET /api/admin/shops/{id}/receipt` | operator | What the listing produced, counted |
| `POST /api/admin/shops/{id}/receipt/send` | operator | Email that receipt to the shop |
| `GET /api/admin/desk` | operator | The day in one read: calls, messages, receipts, fading prices |
| `GET /api/admin/receipts/due` | operator | Who is owed a receipt, and why anyone is skipped |
| `POST /api/admin/receipts/run` | operator | Dry run by default; `?confirm=true` sends them all once |
| `GET /api/shop/{token}` | shop | The shop's whole page in one request, including its own week |

The queue is read-only. Asking a shop is still the existing assign / ask pair, so the lead's audit
trail remains the only record of what happened and there is no quieter second way to write to a lead.
