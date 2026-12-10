# The shop hub

What a shop opens when it wants to change something, and why every email is only a pointer to it.

Written 2026-12-10, after Sam's decision:

> Shops don't want to read emails, instead head to a base to view the same content that the email would
> have and update as it goes. A simple notification to enter their hub to view and to make changes is
> better than fumbling around with emails opening all the time.

## The one rule

**No email may carry the only copy of anything.** If a fact matters, it is on the shop's page, and the
email is a sentence pointing at it. A shop that deleted every message we ever sent loses nothing.

This is already how the shop link works. There is no sign-in, no password, no session and no expiry: the
token in the address is the whole credential, and it is the same address every week.

```
https://<host>/shop/<token>
```

The desk is the opposite, deliberately: a one-time link that expires in 20 minutes and becomes a 12-hour
session, because a desk link is forwarded and a counter link is taped to a wall. Do not copy the desk's
model onto a shop.

## What the hub holds

| Section | What it answers |
|---|---|
| Prices that need a tap this week | The weekly ritual. One tap, or "these are still right — confirm all" |
| Showing now | What a driver can see right now, and in what state |
| Drafts and paused | Prices waiting on us, and prices the shop took down |
| Your shop details | Address, phone, email, who to ask for, sets a day — editable here |
| Add a size you stock | A new price, sent to us rather than published by the shop |
| Reminder switch | On or off, one tap |
| The week's numbers | How many requests, how many answered, how many still open |

Each of these used to live somewhere else, or nowhere. The details lived behind a banner on a four-beat
wizard at `/shop/<token>/start`; a shop could read "none of your prices can show" and have no way to fix
the line that caused it without walking to another screen.

## Why the details belong beside the prices

Two of the five details decide whether a driver sees anything at all:

- **no address** — the listing cannot go live;
- **no sets a day** — every price is hidden, and the page already said so.

Those are the two lines a shop needs to change on the same visit where it reads the warning. So the card
sits above the price sections, closed to one line when nothing is missing, and open with the reason when
something is. It posts only the fields that changed, through `POST /api/shop/<token>/profile`, the same
endpoint the wizard uses, so the two screens can never disagree about what we hold.

## What an email is allowed to be

A notification, and nothing more:

- the subject names the shop and the fact ("your prices stopped being confirmed");
- the body says the one thing that is true and the one action worth taking;
- the action is the hub's address, already carrying the token;
- no reply is ever required. A reply is a second place to look, and a person reading it becomes a
  dependency. The page is where the answer is kept.

`backend/nudges.py` writes these; every one of them links to `intake_url_for_token`, never to a
one-time link.

## Consequences worth keeping

- **A forwarded email is standing access** to that shop's prices. The page says so, and the answer is
  "ask us for a new one", which rotates the token and kills the old link.
- **The permanent address is what makes a home-screen icon possible.** An expiring link cannot be
  bookmarked and should not be.
- **Deliverability matters less than it looks.** A missed notification is a shop that sees the page next
  time it opens it, not a shop that is locked out. That is the reason the product can survive a mailbox
  that is configured badly for a week.
- **Do not add a countdown, a "link expires" warning or a resend button to the hub's own address.** They
  would be true of the desk and false here, and one screen saying both is how a shop stops believing
  either.

## The walkthrough shop

A demo shop cannot test this flow, because every router and every reminder skips a shop flagged `is_demo`.
So there is one non-demo shop that exists only to be walked:

```bash
cd backend
python seed.py --review-cities-only --with-demo-offers --with-test-shop
```

It is `test-shop-hamilton`, onboarding, non-demo, with an address, a phone and a sets-a-day figure, and a
link of its own minted on creation. Two deliberate choices:

- **Its email is blank.** The first thing it is meant to do is open its own page and fill that line in, which
  is the card this document is about. Until it does, every reminder skips it with "no email address" - the
  shop can see that by opening the page, not by being told.
- **The seed never prints its link.** The token is the shop's whole credential; run it on a host and the
  output is kept somewhere. The operator copies the link from Admin -> Shops, which is where a shop gets it
  anyway. Re-running never rotates it, because a rotation would break a link someone already has.

Re-running is safe. The shop is left alone until someone opens it, so delete it if it stops being useful -
it is staging data, not a partner.

## Where the code is

| Piece | File |
|---|---|
| The page | `frontend/src/pages/ShopPage.jsx` |
| The routes, token as credential | `backend/shop_api.py` |
| What the page is told in one request | `backend/intake.py` — `shop_view` |
| The wizard it no longer depends on | `frontend/src/pages/ShopStartPage.jsx`, `/shop/<token>/start` |
| The notifications | `backend/nudges.py`, `backend/receipt.py`, `backend/emails.py` |
| The mail transport | `docs/EMAIL_SETUP.md` |
