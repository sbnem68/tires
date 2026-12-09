# Onboarding a shop: the plan, and the feeling it has to produce

Written 2026-12-09 in answer to Sam's ask: make the shop onboarding simple and effective, let Zig Ziglar's
way of selling and Hormozi's value thinking set what the shop feels, use the deck offer page as the familiar
thing they see first and most, and make sure it never reads like a job board or a classifieds listing they
already have on Facebook or Kijiji. The feeling to aim at: *this is a partner with more work than it can
place, and he is only charging me for what I actually use — and it is at my fingertips.*

Nothing here is built. Companion to `PROPOSAL_SHOP_NUDGES.md`; the nudge scheduler is the thing that keeps
this promise after week one, and this document is the first ten minutes.

## 1. The one test every screen has to pass

A shop owner has already tried the free options and knows exactly what they cost: an ad on Marketplace, a
post on Kijiji, a boosted listing, a slow week of "is it still available?" messages. So the question in
their head on the first screen is not "what does this do" — it is **"how is this not another board I have to
feed?"**

Every element of onboarding is judged against one test: does it make the shop feel like a *tool that brings
work to a desk they already run*, or like *another place to post*? If a screen would not look out of place on
Kijiji, it is wrong, even if it is well designed.

The difference, said in one line the shop can repeat to their own staff: **we do not give you a place to
advertise. We bring you drivers who already know the price and already want the size.**

## 2. Ziglar: what "selling" means here

Ziglar's line — you can have everything you want if you help enough other people get what they want — is
not a slogan to print on a page. It is the operating rule for the first ten minutes, and it changes three
things:

**Ask before you tell.** The first thing onboarding does is ask the shop two numbers it already knows: what a
set of four is worth to them, and how many sets they would like in a normal week. Everything after that is
built from *their* numbers, not ours. A shop that has said "a set is about $900 to me" out loud is a shop
that will do the arithmetic in the next screen by itself. If we say the number first, it is our claim; if
they say it, it is their fact.

**Sell the driver's trust, not our features.** The product's actual asset is that a driver is handed a price
a shop stood behind this week, with the mounts, balancing, disposal and taxes inside it. That is what a shop
wants to be part of — not "exposure", which is the word every failed listing site uses. The deck card is the
proof: it is the shop's own name, its own price, its own note, with the line *"gave us this price"* under it.

**Assume the yes, and make the smallest one available.** Ziglar closes by making it easy to agree, not by
pressing. The close here is not "sign here" — it is **"put your first price in now, while we are on the
phone"**. Four fields, one tap to confirm, live in a minute. A shop that has done that once has onboarded
itself; the paperwork can trail behind it.

What Ziglar does **not** license: pressure, fake urgency, inventing a reason to decide today. Section 6
keeps those out in writing.

## 3. Hormozi's value equation, applied honestly

Value goes up when the dream outcome and the likelihood go up, and when the time delay and the effort go
down. Most of this product's value is in the bottom half of that fraction, which is exactly the half a shop
feels in the first ten minutes.

| Lever | What the shop is promised | How onboarding makes it felt | What we must not fake |
|---|---|---|---|
| **Dream outcome** | Installs that arrive already priced, already sized, already agreed — no haggling at the counter, no price-shoppers | Beat 2 shows the driver's card with the shop's own price and the driver's own size on it; Beat 4 shows a request landing with the decision already made except yes/no | Never a promise of volume. We cannot say "you will get X calls" |
| **Perceived likelihood** | This is a real, working thing, not a pilot | The card is rendered live from the shop's own first price, not a mockup. The request preview uses their shop name and city | No invented driver counts, no fake screenshots, no testimonials we do not have |
| **Time delay** | Live in minutes, not a listing to build | First price entered during onboarding and confirmed on the spot; the screen says it is live and shows it in the driver view | Do not say "immediately" if a review gate can still hold it — which is why the self-publish band in the nudge proposal matters |
| **Effort** | Four prices, one tap a week, one page, no app, no login, no photos required | Beat 3 shows the whole weekly ritual as one button; photos are optional and never requested at onboarding | No hiding the weekly tap. The freshness rule is the reason the card is worth trusting, so it is said plainly |

The **offer stack**, in the order it is said, using only real numbers from the system:

1. Four price slots — two pairs, two sets of four (`intake.SLOTS_PER_PACKAGE`). Free to hold.
2. A card a driver is shown, with an all-in price and the shop's own words.
3. Requests matched by size and city, one shop at a time — not a blast to everyone.
4. **You pay only when a driver actually turns up and gets tires put on** — $45 for a set of four, $22.50
   for a pair, from the shop's own terms (`Shop.referral_fee_set_cents`, `_pair_cents`, charged only at
   `visits.record(came=True)`).

That fourth line is the whole risk reversal, and it is already true in the code. It is also the line Sam
described as "he is only charging me for the things I actually will use": it is not a discount, it is
pay-on-result. Say it late in onboarding, after the card has been seen, because it lands harder once the
shop has already imagined the driver arriving.

**Naming.** Hormozi's other point is that the thing needs a name a shop would say out loud. Proposal: call it
**the desk card** — it matches the copy already shipped ("our desk answers these personally"), it is what a
counter person would call it, and it is not a word any listing site uses. Sam's call; the document uses it
from here.

## 4. The first ten minutes, in four beats

One screen at a time, one decision per screen, no form longer than three fields. Each beat produces
something the shop can see.

**Beat 1 — their numbers (2 minutes).** Two questions, asked in plain words, with a "skip for now" that
costs nothing: *"What does a set of four usually work out to for a customer, all-in?"* and *"In a normal
week, how many sets would you like to be doing?"* Stored on the shop (new columns, `avg_set_cents`,
`wanted_sets_week`), used only to reflect their own arithmetic back in Beat 4. Nothing else on the screen.

**Beat 2 — the desk card (3 minutes).** The shop enters its first real price: package, size, brand, all-in
number. The moment it is typed, the deck card renders exactly as a driver sees it, at phone width — same
component as the wizard's offer deck, same tokens, same words: *"Hamilton shop · gave us this price ·
Installed in Hamilton"*, the price opposite the title, per-tire maths in the disclosure. This is the "wow"
moment, and it is the reason the deck page is the one page that has to be perfect: it is the only thing in
the product the shop will see on every visit, in every email, and in the room when a driver is deciding.

One sentence under the card, in the shop's own frame: *"This is what a driver gets sent instead of a phone
number."*

**Beat 3 — the weekly ritual (2 minutes).** Show the shop page as it will look with four prices: what is
live, what needs a tap, and the single button *"These are still right — confirm all four."* Then the rule,
said plainly because it is the reason to come back: *"A price you stand behind stops showing after seven
days if nobody taps it. That is why the card is worth trusting."* Then the switch: *"Remind me when a price
needs a tap — at most once a week, and only when something is about to stop showing."* On by default, one
tap to turn off.

**Beat 4 — what arrives, and the arithmetic (3 minutes).** Render a real request as it will arrive: the ask
message with their shop name, a size, a package, the price they just entered, and the three one-tap answers.
Then the composition, built from their own Beat 1 numbers:

> You said a set is about **$X** to you. Two a month is **$X×2**. It costs you **$45** when a driver actually
> turns up — and nothing if they do not.

No projection, no "most shops see", no multiplier we invented. If the shop's numbers are small, the line is
small, and it is still true — which is what makes it usable in a market with one city and a handful of
shops.

**The close:** *"Put your first price in now, while we're on the phone."* Not "we'll send you a link". The
link is the fallback for shops that will not stay on a call, and it is still one page.

## 5. Why it does not read like a job board

The side-by-side, which is worth putting on a single screen or a one-pager, because the shop is already
making this comparison silently:

| The board | The desk |
|---|---|
| You post, then wait | A named driver with a size and a need arrives |
| You compete with everyone who posted | One shop per request, in order of fit and price |
| You maintain an ad, and it goes stale | Four prices, one tap a week |
| You answer "is it available?" all day | The price is agreed before we call |
| An ad costs money whether or not anyone comes | $45 a set, $22.50 a pair, only when a driver installs |
| The platform's job is to sell you a boost | Our job is to hand a driver a price you stood behind |

Two lines do most of the work, and both are true today: **"one shop per request"** and **"you pay when they
show up"**. Neither is a marketing line bolted on; both are enforced by the code (`routing` assigns one shop;
`visits.record` is the only place a fee exists).

The overflow framing Sam asked for — a partner with more work than it can place — is also the honest
framing, as long as it is said as a limit rather than a boast: *"We only take four prices per shop and one
shop per request, because a driver has to be able to trust the number. That means we turn work away."* Real
scarcity, stated as a constraint we impose on ourselves, is credible. Invented scarcity is not, and the shop
has seen it on every boosted listing they have ever paid for.

## 6. What we never say

These are rails, not preferences, and they come from the same rule the interface work already follows — no
invented numbers, no fake social proof.

- No "thousands of drivers", no city demand figure we have not counted from `lead.tire_size_normalized`.
- No "only 2 spots left" unless the slot count is genuinely the reason (it is: four slots, said as a limit).
- No testimonial, rating or partner logo we do not have in hand.
- No price comparison with a competitor, and no claim about what a shop's own ads cost them.
- No guarantee of calls, installs or revenue, in any wording.
- No countdown timer, no "today only".
- No urgency that is not a real request with a real driver behind it. The honest version — *"a driver is
  waiting on your answer"* — is available only when it is literally true, and that is the trigger the nudge
  plan uses.

## 7. The deck card is the familiar

The deck offer page is not just an onboarding visual; it is the recurring object of the relationship, and
that is why it carries so much weight:

- It is Beat 2 of onboarding — the first thing the shop sees itself inside.
- It is what the weekly email links back to.
- It is what the driver is choosing between, so it is where trust is won or lost.
- It is what the shop's own staff will look at at the counter.

Consequence for the build: one component, three surfaces (driver deck, onboarding preview, shop page), driven
by `offers.serialize_public_offer` so the preview cannot drift from the real thing. A preview built from
mock data would be a lie the first time a shop compared them, and shops compare.

## 8. What to build

Small, and mostly assembly of things that exist.

| Piece | Reuse | New |
|---|---|---|
| Beat 1 questions | `Shop` model | `avg_set_cents`, `wanted_sets_week` columns, nullable |
| Beat 2 live card | `OffersResults` card + `serialize_public_offer` | a preview mode that renders one offer for the shop's own token |
| First price entry | `shop_api` add/confirm, `intake.confirm_offer` | nothing, apart from the self-publish band in the nudge proposal |
| Beat 3 ritual and switch | shop page, "confirm all", `nudge_opt_in` | nudge proposal's P0.5 |
| Beat 4 request preview | `routing.shop_alert_text`, `shop_reply` page | a render-only preview of the ask |
| Resume where they stopped | — | `Shop.onboarding_step` (small int), so a half-done onboarding is not a dead end |
| The one-pager / printable | this document's table in section 5 | a PDF or a single page, no new copy beyond what is here |

Effort: **S–M**, one to two sessions, and it is best built after the nudge plan's P0.5, because Beat 3 is
only honest once "confirm all" and the publish band exist. Building the onboarding before the loop closes
would be teaching a shop a ritual that ends in a queue.

## 9. How we know it worked, without tracking anyone

- Median minutes from first screen to first confirmed price.
- Share of shops with four prices inside seven days.
- Share of shops that reach Beat 4 (the request preview) — the drop-off point tells us which beat is doing
  the selling and which is doing the work.
- First-request answer rate per shop, week one.
- Whether the shop still has a price live in week three. That is the only number that means retention.

All of it from rows the product already writes: `shop_offers.confirmed_at`, `Shop.created_at`,
`onboarding_step`, and lead answers. No pixels, no cookies, no session recording, in any environment —
same rule as the rest of the build.
