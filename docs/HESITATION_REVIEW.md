# Where a shop or a visitor hesitates

A read-only pass over the repository and the live host, looking for what would make a shop decline
onboarding or a visitor leave. Every item was checked against the code or the running site on
26 December 2026, and anything already fixed by the same day's work was removed rather than carried
forward — see the last section, which is the warning about the older planning document.

Severity is by consequence, not effort: **A** means the tool cannot do its job today, **B** means a shop
has a reason to say no, **C** means a shop that said yes will be disappointed, **D** is what a visitor
meets.

## A. Nothing a visitor can buy

1. **The live site returns no prices at all.** `GET /api/public/offers` on `https://tires4today.ca`
   answered `{"offers":[]}` for all eighteen combinations tried — Hamilton, Toronto and Ottawa, each
   against a pair and a set of four, each against 205/55R16, 215/60R16 and 225/65R17. What a driver sees
   is `No exact match for {tireSize} right now.` (`frontend/src/components/site/OffersResults.jsx:281`).
   The one promise the product makes — a real all-in price — cannot be demonstrated, and a shop shown the
   site sees an empty tool.
2. **An empty wall is the designed default, and nothing watches for it.** A price is only public while it
   was confirmed inside a seven-day window (`backend/offers.py:270`, `:435`), so prices disappear if a
   shop stops tapping. Nothing on the site, and no check anywhere, distinguishes "no shops yet" from "a
   shop let its prices lapse"; both look like a healthy page with no results.
3. **The only shops in the database are demos.** `DEMO_SHOP` ("ABC Auto") and `TORONTO_DEMO_SHOP`
   ("Toronto Tire Centre") carry the note "Never a real production partner" (`backend/seed.py:200-260`)
   and are seeded on every staging boot (`Dockerfile:51`); demo rows are filtered out only when
   `settings.is_production()` (`backend/offers.py:455`). So the live site is staging
   (`/api/health` reports `"environment":"staging"`), and the only rows that could ever fill the wall are
   shops that do not exist.
4. **No email leaves the system.** `/api/health` on the public domain reports
   `"email":{"transport":"console","delivers":false}`. In console mode `_send` appends to `OUTBOX`, logs,
   and returns `ok: True` — the same value a delivered message returns (`backend/notifications.py:399-403`).
   Sign-in links, welcome emails, weekly reminders and driver quotes all take that path, so a shop that
   signs up hears nothing while every screen says it worked.

## B. Reasons a shop says no before it starts

5. **Every invitation to reply lands nowhere.** Emails invite a reply and close "a person reads it", but
   the sender defaults to `Tires4Today <no-reply@tires4today.ca>` and `email_reply_to()` returns nothing
   unless configured (`backend/notifications.py:75-90`), whose own comment acknowledges the mismatch. The
   ask-us email says "Reply to this email or call me" with no number (`backend/routing.py:419`), and
   `docs/FIRST_SHOP_PLAN.md` records a null MX and `v=spf1 -all` on the domain, so replies bounce. A shop
   with a question — the exact moment it is deciding — writes into a void.
6. **There are no written terms of any kind.** No agreement, no privacy policy, no billing terms, no
   dispute route and no way to leave: none of those routes exist (`frontend/src/App.js:38-67`) and no
   document covers them. On the money question specifically, the operator alone records whether a driver
   turned up, because that is entered on the shop's page; a shop is asked to accept an unaudited record
   as the basis of its bill.
7. **The shop's whole account is one shared secret link, with no users.** The page says so itself: "This
   link is private to your shop: anyone who has it can see and update these prices"
   (`frontend/src/pages/ShopPage.jsx:802`). There is no per-person access, no revocation, and forwarding
   the link hands over pricing control.
8. **No person and no phone number to trust.** Emails are signed "Sam" / "Tires4Today", and there is no
   about, contact, team or phone page anywhere on the site — the public footer carries no phone number or
   email address at all (`frontend/src/components/site/PageShell.jsx`).
9. **The fee is shown as a monthly figure.** Onboarding converts the weekly count into a four-week total —
   `sets_per_week`, `sets_per_month`, `monthly_work_cents`, "…a month if all {n} came through us"
   (`frontend/src/pages/ShopStartPage.jsx:572-581`) — so ten sets a week reads as roughly $1,800 a month
   in fees. The fee is per visit and the same screen says "$0 monthly fee", but the number a shop
   remembers is the monthly one.

## C. Reasons a shop that said yes is disappointed

10. **Four prices per shop, matched by exact size only.** Two pairs and two sets
    (`backend/intake.py:80`), and a driver only matches an exact size (`backend/offers.py:428`). A real
    shop's book is wider than four sizes, and nothing tells it which sizes drivers in its city actually
    ask for.
11. **Email is the only channel, and the page says so.** "It is the only way we reach you"
    (`frontend/src/pages/ShopStartPage.jsx:309`). No SMS, no phone call. A weekly confirmation that
    depends on one channel will lapse.
12. **A price that is not tapped for seven days silently disappears.** Expiry is rolling rather than a
    Sunday cliff (`backend/offers.py:313-314`), and the reminder job runs once a day at 13:00 UTC, so a
    shop that misses the nudge goes dark until it next opens the page. The shop's page does explain the
    window (`frontend/src/pages/ShopPage.jsx:570`, `:603`), which is the right treatment — but the effect
    of a missed week is invisible from the shop's side.
13. **Its prices are published publicly beside its name, and onboarding never says so.** Results read
    "{shop_name} · gave us this price · Installed in {city}"
    (`frontend/src/components/site/OffersResults.jsx:100`), while nothing in the onboarding flow
    (`frontend/src/pages/ShopStartPage.jsx`) tells a shop that its prices and name are public. A shop that
    assumes a private quote learns otherwise after signing.

## D. What a visitor meets

14. **No privacy policy, terms, contact or about page.** The route table has none of them
    (`frontend/src/App.js:38-67`); the footer offers city links, shop and desk sign-in, "© Tires4Today.
    Installation is carried out by independent local partner shops." and "Made in Hamilton, Ontario."
15. **Consent is one checkbox with no policy behind it.** "I agree to be contacted about my tire request."
    (`frontend/src/lib/contact.js:11`), plus a note that answers stay in the browser until the last step.
    A cautious visitor has nothing to read.
16. **The homepage cannot be found in search.** `indexable={false}` (`frontend/src/pages/HomePage.jsx:38`),
    a site-wide `<meta name="robots" content="noindex, nofollow">` (`frontend/public/index.html:25`) and no
    `robots.txt`. Reasonable before launch; nothing on the site says it will change.
17. **The city pages are winter-only.** SEO title "Winter Tires Installed in {city}"
    (`frontend/src/pages/CityPage.jsx:54`), hero eyebrow "{city}, Ontario · winter tires" and h1 "Winter
    Tires Installed in {city}" (`frontend/src/components/site/CityHero.jsx:44-46`). Wrong for most of the
    year, and it narrows a year-round offer to one season.
18. **"Nothing is charged, here or at the shop" reads as free.** It is the last line of the
    what-happens-next list (`frontend/src/components/site/ContactStep.jsx:200`, `:399`) and the footer adds
    "No payment taken" (`frontend/src/components/site/PageShell.jsx:72`), but the driver does pay the shop
    for the tires and the install. The gap between those two sentences and the counter is the fastest way
    to lose a driver's trust.
19. **The site promises a named person will answer within the hour.** `DESK_PROMISE` reads "Sam answers
    these personally, usually within the hour, 9am-6pm" (`frontend/src/lib/desk.js:16`). Any hour Sam is
    unavailable breaks a promise made in his name, on the page where a driver is deciding whether to send
    their number.

## E. The planning document is no longer current

`docs/FIRST_SHOP_PLAN.md`, written the same day against `9ed6b13`, still lists shortcomings that are
already fixed, so it should not be read as a live list without checking each item against the code:

- The welcome email now states the fee exactly — "$45 per set of four ($22.50 per pair)"
  (`backend/emails.py:256-278`).
- A shop can now list a used set during onboarding (New/Used selector,
  `frontend/src/pages/ShopStartPage.jsx:489-500`), and a shop marking a price used turns the flag on by
  itself (`backend/intake.py:700-704`).
- A shop's own customers now carry `$0` fee and a driver link (`backend/leads.py`, `backend/visits.py`,
  `driver_link` in `backend/intake.py`).
- The Sunday-night expiry cliff is gone: a confirmation now extends validity to the later of the week end
  and a rolling seven days (`backend/offers.py:290-320`).
- The unfinished shop-page text it cites ("Fields we accept: …") has been removed
  (`frontend/src/pages/ShopPage.test.jsx:483` asserts it is gone), and the 7-day subtitle is written out
  properly (`frontend/src/pages/ShopPage.jsx:570`, `:603`).
- Onboarding now tells the truth when a price cannot show yet — "We'll hold it ready while you add the
  missing detail: {reason}" (`frontend/src/pages/ShopStartPage.jsx:414-421`).

Its still-true items are the ones section A and B rest on: no email leaving the system, demo data on the
live host, no written terms, replies that bounce, and no demand to show.

## The shortest version

A shop today is asked to trust a stranger — no written terms, no phone number, no audit of what it is
billed for, no account beyond a link anyone can forward — on a site that cannot send mail, whose prices
expire if nobody taps, and where no driver can currently see a price at all. A visitor today searches,
finds nothing, reads one page that calls the tires it cannot show "free", and has no privacy, contact or
about page to check who is behind it.
