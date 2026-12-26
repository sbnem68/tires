# Tire images on the landing pages

Written 26 December 2026 against `main` at `0732114`. A draft to be worked on: nothing here is built or
approved.

## The idea

A visitor should see within a few seconds that this is a tool about tires, and that it will pair them with
the set they need. Today neither the home page nor a city page shows a tire.

Two different pictures do two different jobs, and they must not be mixed:

- **A drawing that says "this is about tires".** Our own artwork of a tire sidewall with the size marked.
  It claims nothing about stock, so it can show anywhere.
- **A photo that says "this set is posted near you".** The shop's own picture of a real, current offer.
  It shows only in that offer's city.

A drawing never carries a price, a brand or a city's name. A photo never appears without a live offer
behind it.

## What a visitor sees

The only location signal is the city the visitor picks or arrives with in the link. No geolocation, no
cookies, no tracking.

| Where the visitor is | What shows | Price shown |
|---|---|---|
| Home page, no city chosen | The sidewall drawing and the city choices. No offers. | No |
| Open city, live offers with photos | Up to 3 cards, "Posted in {city}" | Yes, the shop's |
| Open city, live offers without photos | The drawing, then up to 3 text cards | Yes, the shop's |
| Open city, no live offers | The drawing and "Tell us your size" | No |
| City not open, or paused | The drawing only. Existing register-interest or choose-another message. | No |

### The home page

```
Find tire installation in your city        [ drawing: a sidewall with      ]
[ Choose your city ]  Hamilton  Toronto    [ 205/55R16 marked and explained ]
```

The drawing takes the place of nothing essential: on a phone it sits below the city buttons, so the first
action stays on the first screen. The "what's included" card moves down one row.

### A city page with offers

```
Winter Tires Installed in Hamilton                [ Find My Tire Match ]

Posted in Hamilton
[ photo        ]  [ photo        ]  [ photo        ]
  Set of 4          Pair              Set of 4
  205/55R16         215/60R16         195/65R15
  brand, new        brand, used       brand, new
  $ all in          $ all in          $ all in
  Ask about this    Ask about this    Ask about this

We check with the shop when you ask. Don't see your size? Tell us what you need.
```

The last line matters most. Three cards are a sample, and a visitor whose size is missing must not conclude
there is nothing for them.

## Rules for the cards

- At most 3. No carousel, no endless scroll, no "view all".
- Only offers that already pass the public visibility rule (`offers.public_offers_query`), in this city.
- One card per shop where possible, then different sizes. Newest confirmation first. No random order.
- Fewer than 3 is fine: show one or two. Never fill the row with another city's offer or a placeholder.
- No counts such as "12 sets available", no "only 2 left", no countdown.
- The wording stays "posted" and "ask about this", never "in stock", "reserved" or "book" (`ROADMAP.md`
  §1a).
- Demo offers never show in production.

## Rules for the pictures

`design_guidelines.md` bans stock photos, brand logos and tire brand marks, and asks for minimal images.
This plan keeps that:

- The drawing is our own SVG. It shows no brand and no real tread pattern. It is a few kilobytes.
- Photos come only from the shop. No manufacturer catalogue images and nothing from a web search.
- The brand is written as text under the photo, as it is now.
- A photo of an actual tire will show its maker's marking. **Sam decides** whether the brand-mark rule
  covers shops' own photos. The offer pages already show them, so I assume it does not.

## Build slices

Each needs Sam's approval under the checkpoint rules.

### Slice 1: the drawing

Works with no shops at all, so it comes first.

- One SVG component with the size marked, and three short labels: width, profile, rim. It answers "where do
  I find my size?" while it sets the scene.
- Home page and the city page's three states, as in the table.
- **Done when:** it reads on a 390 px screen, has a text alternative, the first button is still on the first
  screen of a phone, and no request leaves our host to draw it.

### Slice 2: the cards

Worth building once a real shop has a live price with photos.

- A read-only route, for example `GET /api/public/showcase?city=`, returning at most 3 offers. The existing
  offers route needs a size and a need, so it cannot do this.
- A small thumbnail size. Stored photos are up to 1600 px and 2 MB (`photos.py`), too heavy for a landing
  page. Load them lazily with fixed dimensions so the page does not jump.
- A card tap opens the tire match with that offer, city and size already filled in. The link carries only
  the city today, so this is new work.
- **Done when:** a test shows another city's, a paused, an expired and a demo offer never appear in
  production; an empty city shows the drawing; and the ask records which offer was tapped.

### Slice 3: getting the photos

The cards are only as good as the pictures.

- Only an administrator can upload photos today. A shop cannot add them from its own link.
- Start by having the desk upload them: ask for 3 per set at the first visit
  (`docs/FIRST_SHOP_PLAN.md`, way 6).
- Add shop upload from the phone when more than a few shops are sending pictures.

## What gets in the way

- **There is no real offer to show yet.** Until there is, every visitor sees the drawing.
- **Prices expire on Sunday night** (`docs/FIRST_SHOP_PLAN.md`, shortcoming 17), so the cards would empty
  every Monday until each shop reconfirms. Fix that before slice 2.
- **The staging site shows demo offers** with generated pictures. Do not judge the look of slice 2 from
  them, and do not show that site to visitors as real.

## Decisions for Sam

1. Approve slice 1.
2. Do shops' own photos count under the brand-mark rule? Assumed: no.
3. Three cards, as proposed, or fewer on a phone?

## How we know it worked

Without analytics: count the requests that started from an offer (`selected_offer_id` on the lead), and ask
the first drivers and shops what they thought the site did.
