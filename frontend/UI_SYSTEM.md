# The interface system — read before touching any public screen

Written by AG-0068, the pass that rebuilt the driver surfaces (home, city, the six wizard steps and
the offer deck) on 2026-12-09. It exists so the next agent extends this system instead of inventing a
second one beside it. `design_guidelines.md` is the brand source of truth; this file records how that
brand is actually implemented in `frontend/src`.

## The one rule that outranks taste

The copy rules in `design_guidelines.md` are binding: no invented numbers, no fake social proof, no
testimonials, no stock photos, no prices quoted as if confirmed, no purple, no dark or saturated
gradients. Every price on screen is one a shop stood behind. Availability is confirmed with the shop
after the ask, never implied before it (see `ROADMAP.md` section 1a).

## Tokens

All public surfaces read from the custom properties defined in `frontend/src/index.css`:

| Token | Use |
|---|---|
| `--t4t-ink` | Headings and the loudest text. Never pure black. |
| `--t4t-slate` | Secondary text, labels, meta lines. |
| `--t4t-hairline` | Every border on a public screen. One weight, one colour. |
| `--t4t-surface` / `--t4t-surface-2` | Page surface and the recessed surface used for rails and receipts. |
| `--t4t-cta` | The single action colour. Used for one button per screen and for the check marks. |
| `--t4t-shadow-card` / `--t4t-shadow-lift` | Resting and hover shadow. Nothing heavier. |

Primitives, all in `index.css`: `.t4t-btn-primary`, `.t4t-btn-secondary`, `.t4t-panel`, `.t4t-price`
(tabular figures — every number on the site uses it), `.t4t-eyebrow`, `.t4t-hairline`,
`.t4t-skeleton` with the `t4t-sheen` animation. A `prefers-reduced-motion` block turns the motion off;
keep any new animation inside it.

Do not add colours, shadows or radii inline when a token or primitive exists. If something genuinely
new is needed, add it to `index.css` as a token so the next screen inherits it.

## Layout

- **Wizard**: a 12-column workspace. The step occupies `lg:col-span-9`, the summary rail
  `lg:col-span-3`. The request step takes `lg:col-span-12` because it carries its own rail. The rail
  repeats what the driver already answered and offers a way back to each answer (`goto-step`).
- **The grid texture** appears only inside hero panels (`.t4t-panel`), never behind text a driver has
  to read for more than a second.
- **Type scale**: page headings `1.7rem`/`2rem` with `-0.025em` tracking; card titles `16px` bold;
  body `15px`; meta `13px`; labels `11–12px` uppercase with wide tracking. More than five sizes on one
  screen means something is wrong.


## The landing page's hero photograph

`frontend/src/components/site/HeroShot.jsx` puts one of Sam's real photographs in the hero's right-hand
column, where the itemised price panel used to sit: a portrait frame (4:5 on a phone, a wide 16:11 crop
between `sm` and `lg`, 3:4 from `lg`) carrying the same "Sold" tag the recently sold cards carry. It turns
through `HERO_PHOTOS` in `frontend/src/constants/exampleTires.js` every 5.2s, cross-fading, preloading the
next picture before it is shown, and it never starts under `prefers-reduced-motion` or while the tab is
hidden. Test ids: `hero-shot`, `hero-shot-photo`.

Rules that must hold: it is a supplied photograph served from `/examples/`, never a drawing or a stock
image; it carries the "Sold" tag, because an unmarked photograph of a set reads as stock a driver could
buy; and it states no price, city, shop, condition or tread depth. Six pictures, not one per set, because
four of the seven sets photograph almost identically from above.

The four things the price covers live in the strip directly under the hero
(`data-testid="home-included"`, list `home-included-list`): one row of four from `lg`, two columns from
`sm`, one column on a phone, with "Nothing is added at the counter" under a hairline. It moved out of the
hero when the photograph took that column; it is not a second card and keeps no border of its own inside
another panel. Re-run the page scan after changing either.

## The landing page's recently sold wall

`frontend/src/components/site/ExampleTires.jsx` shows every supplied tire set at once: portrait cards in
a grid (two columns on a phone, four from `lg`), each marked "Sold", each stepping through that set's own
photographs every 5.2s with a stagger, and each opening the shared `PhotoViewer` when tapped. The next
picture is preloaded before the cross-fade, so a card is never briefly blank.

Rules that must hold: the heading "Recently sold" may only describe sets that were genuinely sold; no
card carries a price, city, shop, condition, tread depth or stock claim; nothing walks the DOM order (the
daily re-order was removed with the "more" gate); and all motion stops on hover, on focus, while the
viewer is open, on the tab hidden, on the pause control, and under `prefers-reduced-motion`. Test ids:
`example-tires`, `example-tire-card`, `example-tire-grid`, `example-tire-photo`, `example-tires-cta`,
`example-tires-cta-mobile`, `example-tires-pause`, `example-tires-photos-viewer`.

## What the audit forbids on a public page

`npx impeccable detect http://localhost:3000` was run against the running landing page in AG-0198. It
scans the rendered page, so its element rules apply; the same command over `.jsx` files is regex-only and
reports nothing, which is a false all-clear rather than a clean bill of health. Five things it caught are
now rules here, because each one made the page read as generated rather than built:

- **No tracked-caps eyebrow or kicker above a heading.** Not the chip above the hero headline, not a
  small label over a section `h2`. The heading carries its own weight; if the words matter, put them in
  the heading or the sentence underneath. The geography the hero chip used to carry now lives in the
  sentence below it.
- **No text below 4.5:1 contrast.** The step numbers read 3.6:1 because they were `text-muted-foreground/70`;
  the token at full strength is the floor, and opacity on text is the usual way this breaks.
- **No card inside a card.** A bordered, shadowed panel inside the bordered hero panel was the offender;
  the inner surface is now a plain white panel with no border and no shadow.
- **`text-balance` on headings, `text-pretty` on body copy**, so a last line does not hold one word.
- **The body face is IBM Plex Sans**, not Inter. The detector flagged Inter as over-used in AG-0200 and
  Sam asked for the choice to be made, so the body face changed while the world stayed: Space Grotesk
  still carries headings and IBM Plex Mono still carries data, which means the site now reads as one
  superfamily for text and numerals plus a geometric display face, rather than three unrelated families.
  Plex Sans is the body face because it is engineered and highly legible at the 13–15px sizes prices and
  tire sizes are read at, it has true tabular figures for `.t4t-price`, and it was not on the detector's
  over-used list. Substituting another face here is a design-system change, not a tweak: change the
  `@import`, the `body` font stack in `frontend/src/index.css` and the preload link in
  `frontend/public/index.html` together, then re-run the page scan.

Re-run the page scan after any public-screen change: it reports zero anti-patterns, and the one advisory
that survives is a one-word last line inside the 227px step card, where `text-wrap: pretty` cannot help
and the only fix would be rewording a factual all-in definition, so it is kept on purpose.

## The offer deck

- One offer per row. The all-in price sits opposite the title, right-aligned, so five offers compare
  down one edge. It is the loudest object in the card.
- Per-tire maths lives in a `<details>` labelled "About $X a tire", because a second big number beside
  the real price reads as a second charge. Its body must keep the words "the whole job for N tires" and
  "not a separate charge" — a test asserts both.
- Photos render only when a shop actually sent some (`OfferPhotos` returns `null` otherwise); failed
  images are dropped rather than shown as empty tiles.
- The desk note ("we ring the shop, then reply") is written once below the deck, not per card.
- On phones a sticky bar carries the cheapest number and the ask action.

## The request step

Contact method first, then only the field that method needs emphasised (the other is marked optional,
never hidden, because the test harness fills both). The receipt names the frozen offer and its all-in
price. "What happens next" sits beside the form on desktop and above the submit button on phones, immediately
before the selected-offer recap; that recap is phones-only, repeating only the actual tire count, size and
all-in price where the summary card can be a scroll away, with confirmation still required. The desk
promise (`DESK_PROMISE`) is stated once, in the header, and must never promise stock, a booking or an
appointment.

## Test ids and copy that tests pin

Changing these breaks the suite; changing the copy inside them needs the test changed in the same
commit, which needs a reason:

`contact-step`, `request-summary`, `request-summary-offer`, `request-summary-tires`,
`request-summary-open`, `contact-desk-promise`, `submit-request`, `offer-card`, `offer-title`,
`offer-price`, `offer-request`, `offer-badge-lowest`, `offer-per-tire`, `offer-includes`, `offer-city`,
`offer-shop`, `offer-freshness`, `offer-desk-promise`, `results-sticky-bar`,
`wizard-progress-label` (exactly `Step N of 6`), `wizard-summary`, `home-quick-cities`,
`tire-size-lookup` and `tire-size-lookup-frame` (the TireShopper embed, sandboxed so nothing in it can navigate the page away).

## Commands that work in this repository

```bash
cd frontend
corepack yarn@1.22.22 install --frozen-lockfile     # `yarn` is not on PATH in the sandbox
CI=true npx craco test --watchAll=false              # 243 passing across 23 suites
DISABLE_ESLINT_PLUGIN=true CI=false npx craco build  # `react-scripts build` cannot resolve @/index.css
```

`npm install` breaks the build (an `ajv` resolution failure). Use the corepack command above.

## Checking your work

Screenshot the real thing before you claim it looks right: home, city page, every wizard step and the
offer deck at 1440 and 390. A screenshot taken mid-load or with a sticky header floating over the
middle of the page is a capture artefact, not a bug — scroll first, then capture.
