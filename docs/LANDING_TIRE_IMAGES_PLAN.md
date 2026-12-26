# Real tire photos on the landing page

Written 26 December 2026. **Built the same day by AG-0195** - see "What was built" below. The
reasoning below is kept as it was written, with the decisions that changed marked.


## Third pass, 26 December 2026 — the photograph in the hero

AG-0204, branch `feat/hero-photograph`. Sam restated why the pictures belong on the landing page at all:
they were used in past offers and generated inquiries and purchases, so he wants them where a visitor
lands, not further down. The second pass had put all seven sets in a wall below the hero, and on a phone
that wall began about a screen and a half down — the first screen was words, a button and a checklist.

What changed, and the reasoning that is binding from here:

- **The hero's right-hand column is now a photograph** of one of Sam's sets, turning through six of his
  supplied pictures. It is the first picture a visitor meets, on every device, and on a 390x844 phone it
  begins inside the first screen with the primary button still above it. A driver with a tire problem
  decides in seconds whether the site is about their problem; a real set on cracked asphalt answers that
  faster than any sentence, which is the whole reason these photographs are here.
- **The price promise moved, it did not go.** The four things the all-in number covers are now a strip
  directly under the hero, one row of four on a wide screen, with the same closing line. The heading and
  the `home-included-list` test id are unchanged.
- **The photograph carries the "Sold" tag**, the same one the wall's cards carry. A photograph of a set
  with no mark on it reads as stock a driver could have, which the product model and the image rules
  forbid. Nothing in the hero states a price, city, shop, condition or tread depth.
- **Six pictures, chosen for how they read at a glance** — whole tires, a row on gravel, a garage
  doorway, a fence line, a tread close-up — rather than one per set, because four of the seven sets
  photograph almost identically from above and a rotation of near-identical frames looks like a fault.
- **The mobile crop is a crop.** The photographs are portrait and a phone frame is not, so the 4:5 frame
  shows a tire from its top edge to the rim rather than the whole wheel. Checked by screenshot at
  390x844; the alternative, a shorter wide frame, cut the tire through its middle and read as an
  abstract close-up.

What is still open: the hero draws on the same seventeen files as the wall, so a visitor who watches both
sees a set twice. Nothing here can avoid that without more photographs, which need Sam's source folders.

## Second pass, 26 December 2026 — "Recently sold", every set, and a converting front page

AG-0197, branch `feat/landing-recently-sold`. Sam asked for three things in one instruction: replace the
word "examples" with wording proven to move a cold visitor ("recently sold" or similar), make the tires
rotate in what a visitor sees on landing because motion is what makes the page read as a real tool, and
put every linked image on the landing page while overhauling it for conversion on phones and desktops.

What changed, and the reasoning that is binding from here:

- **The section is called "Recently sold".** The word was chosen by Sam. It is a factual claim: it may
  only describe sets that were actually supplied and sold. If a set in `exampleTires.js` was never sold,
  it does not belong under this heading until either the heading or that set changes. The small tag on
  each photo says "Sold" for the same reason the old "Example" tag existed - a card must not read as
  stock a driver can buy. This replaces the earlier reasoning that kept the word "Example"; that
  decision is superseded, not deleted, because Sam's instruction is newer than it.
- **All seven sets are on the page at once.** The "More examples (4)" gate is gone: a visitor sees the
  whole range of sizes without a click, which is the point of a browse-first section. The card is
  portrait (3:4) rather than a landscape crop, because the photographs are portrait and the old crop
  cut the tire in half.
- **The tires rotate, on every device.** Each card steps through its own photographs every 5.2 seconds,
  staggered by about 850ms so the wall never changes all at once, and the next picture is fetched before
  it is shown so a slow connection never shows a white rectangle where a tire should be. The daily
  re-order of the sets is gone: with every set visible there is nothing to rotate between, and a layout
  that reshuffles each day is a moving target for no gain. The motion stops on hover, on focus, while a
  picture is open, when the tab is hidden, on the "Pause photos" button, and never starts under
  `prefers-reduced-motion`. This is the same limit the first pass set, applied to phones as well, because
  Sam asked for rotation in what a visitor sees, not only on wide screens.
- **The rest of the front page.** The hero's primary button no longer wraps to two lines and the quick
  city chips sit on their own row rather than being stranded under it. City cards are open cities only;
  the unopened cities are one quiet "Coming soon" line instead of cards that read "not open yet", so the
  page stops teaching a driver that half of it is a dead end. A closing block before the questions repeats
  the primary action for anyone who read to the bottom without acting.

Nothing here adds a price, a city, a shop, a condition, a tread depth or a stock claim to a pictured set,
so `ROADMAP.md` 1a still holds: the driver finds tires, the request is the gate, and availability is
confirmed with the shop after the ask.

What is still open: the city pages have no such wall, and the `Efficient grip` set still has no size, so
its card reads "Tire set" and sits last in the wall.

## What was built

26 December 2026, AG-0195, branch `feat/landing-example-tires`, merged to `main` in `249b30c` as pull
request #65 after Sam confirmed the photo permission. Sam's ask was to use the seven example
folders to entice a visitor, with the images rotating so the site feels updated regularly, and to make
the landing page better at showing what to expect.

| Piece | Where |
|---|---|
| The strip itself | `frontend/src/components/site/ExampleTires.jsx` |
| The sets, sizes and photo lists | `frontend/src/constants/exampleTires.js` |
| The copies served, stripped and resized | `frontend/public/examples/<set>/`, logged per folder in `docs/IMAGE_LOG.md` |
| The enlarged picture | `frontend/src/components/site/PhotoViewer.jsx`, lifted out of `OfferPhotos.jsx` so both share one viewer |
| Placement | `frontend/src/pages/HomePage.jsx`, straight after the hero and before the city list |

Decisions taken while building, none of which changes the reasoning above:

- **Rotation.** Two quiet mechanisms. The order of the sets is computed from the calendar date, so the
  page leads with different work each day and a returning driver sees something new. On a screen at
  least 1024px wide the strip also steps one card every eight seconds while the section is idle, so a
  first-time visitor sees that there is more. It stops on hover, on focus, while a picture is open, when
  the tab is hidden, and when the visitor presses "Pause examples"; and it never starts if the device
  asks for reduced motion. The step is a fade, not a slide, so nothing moves under a reader's eye.
- **Sizes only where the folder states one.** A card reads "225/65R17", never a guessed model. Four of
  the seven sets are 225/55R17, so the strip deals one set per size in turn rather than sitting in folder
  order, which had shown three cards of the same size and looked like a fault.
- **The set with no size never leads.** `Efficient grip` gives no size in its folder name, so its card
  says "Tire set" and it appears only under "More examples" until Sam names the size. A card a driver
  cannot read a size from is a poor first impression.
- **Brand names stay off the cards.** The folder names imply them, but a wrong brand is an invented
  fact, and `design_guidelines.md` bans brand marks. The photographs show what a sidewall shows.
- **One card per set, the rest behind the card.** Tapping a card opens `PhotoViewer` on that set's other
  photographs, so seven folders do not become seventeen tiles.
- **Home page only.** The city pages still have no example strip; that is the next piece of this work,
  not something half-done here.

## Still open

- `Efficient grip` has no size. Sam to confirm it before its card can lead.
- **Permission is confirmed.** Sam confirmed on 26 December 2026 that he took the photos or has
  permission to publish them, so the strip may stay on the site. Three of the five originals in the
  first folder carry GPS; every file served here is re-encoded from pixels, so no location leaves the site.
- The city pages' own placement (before "How it works") is unbuilt.
- No analytics, so the only test of whether it works is asking the first drivers what they thought the
  site did, as written below.

## What Sam decided

- The landing page shows real photographs of tires that Sam supplies.
- **None of those tires are available.** They show a visitor the kind of thing the site can find.
- No picture that a visitor could take for AI-generated. It has to feel authentic.
- There are seven folders of examples. One has been shared so far.
- The page must not feel pushy or crowded.
- It should feel like looking for tires on Kijiji: photo, size, model. A driver sees what to expect and
  feels that giving a few details will narrow it to theirs.
- Do not greet drivers with "not for sale". It puts them off.

This replaces the first draft, which proposed a drawing of a tire sidewall. No drawing.

## The reasoning

A visitor arrives not knowing what this site is. They decide in seconds whether it is real and whether it
can help with their problem. The order of what they see should answer three questions:

| The visitor wonders | The page answers with |
|---|---|
| "Is this about tires?" | A real photo of real tires, near the top |
| "Is there a person behind this?" | Photos that are plainly taken by hand: pavement, sunlight, shadows, chalk marks |
| "Can it get me mine?" | Cards they can browse, and a button that asks for their size |

The imperfections are the point. A clean studio render looks like every catalogue, or like AI. A set lined
up on cracked asphalt looks like something a person stood over.

The cards work like a listing page a driver already knows. Browsing comes first, and the next step is to
narrow it down: your city, your size. The line between this and a real listing is that nothing on a card
claims that set can be had.

## The card, and the words around it

| Part | What it says |
|---|---|
| Heading | "Find tires like these" |
| Line under it | "Examples. Add your city and size, and we will check what is near you." |
| Card | Photo, size, maker and model, and a small "Example" tag |
| Tapped card | The other photos, and a button: "Search this size" |
| Button under the cards | "Search my size" |

- **The words "Example" and "Examples" stay.** They replace "not for sale". Cards that look like listings
  with no such mark would tell drivers these sets can be bought, which is untrue and risks a misleading
  advertising complaint.
- No price, city, shop, seller, posting date, "available", view count or countdown on a card.
- No filter or sort controls on the examples. Filtering six or seven samples would pass them off as stock.
- "Search this size" starts the request with that size filled in, visible and editable, so nobody sends the
  example's size by mistake. This is new work: the wizard (`TireMatchPage.jsx`) reads only the city from the
  address today.
- Take size and model from Sam or read them from the sidewall. Never guess, and do not state condition or
  tread depth.
- Example photos never share a row with real offers. Where a city has live offers with photos, those show
  instead of the examples.
- "We will check" is the promise, not "we have it" (`ROADMAP.md` §1a).

## Picture rules

- Photographs as taken. No AI enhancement, upscaling, fill, background removal or relighting. No filters.
- Cropping, rotating upright and resizing are allowed.
- Remove all metadata before a file goes near the repository or the site. The originals shared so far are
  phone photos, and three of the five carry GPS coordinates.
- Do not commit originals. They are 5 to 11 MB each and this repository is public.
- Do not hotlink Google Drive. Serve resized copies from the site itself, about 400 px wide for the page and
  1200 px for the viewer.

## Layout: showing seven folders without crowding

- **One folder is one set, and one set is one photo on the page.** The rest open when tapped, using the
  picture viewer that exists (`OfferPhotos.jsx`).
- **Show three.** A plain "More examples" button reveals the other four. ~~No carousel that moves by
  itself.~~ Superseded by Sam on 26 December: he asked for the photos to rotate so the page feels kept
  current. Built as a date-ordered strip that also steps one card every eight seconds while idle, with a
  pause control, and only on wide screens.
- **Phone:** the city choice and main button stay on the first screen. Below them, one large photo and the
  next one peeking, swiped sideways. Built that way: a scroll-snapping rail on a phone, a three-up grid
  from tablet width.
- **Desktop:** three photos in a row under the hero, before "Locations" on the home page and before "How it
  works" on a city page.
- A heading and one line above, one button below. Only the small "Example" tag may sit on a photo.
- Load lazily with fixed dimensions so the page does not jump.

```
Find tire installation in your city
[ Choose your city ]   Hamilton   Toronto

Find tires like these
Examples. Add your city and size, and we will check what is near you.
[  photo  ]   [  photo  ]   [  photo  ]
 size, model   size, model   size, model
 Example       Example       Example
                More examples
       [ Search my size ]
```

### Which photo leads a set

The cover should read as a tire at thumbnail size. Then the viewer goes: whole tire, tread, the set
together, sidewall.

In the first folder (`22555r17 efficient grip pop`, five photos, taken August 2023):

| Order | File | Shows |
|---|---|---|
| 1, cover | `view6.jpg` | One whole tire at an angle, tread and sidewall |
| 2 | `view0.jpg` | Tread close up |
| 3 | `goodyear3.jpg` | The set in a line |
| 4 | `view5.jpg` | Sidewall from above |
| spare | `view10.jpg` | Close to `view0.jpg`; drop it |

Built on 2026-12-26 (AG-0206): photographs 1 to 4 are on the page and rotate on that card, so a visitor
watching the set sees the whole tire, the tread, the set in a line and finally the sidewall from above.
`view10.jpg` stays dropped - it is the same tread close-up as `view0.jpg` shot slightly tighter, and two
near-identical frames in a four-photo rotation make a real set read as a repeat. Sam asked for the photos
he shared to be on the page; the plan of record already ranked them, so the one it ranked fourth was added
and the one it called a spare was not.

Extended on 2026-12-26 (AG-0208), after Sam connected Google Drive: four of the sets on the wall had unused
photographs in their own source folders, so one more was added to each and those cards now turn through four
frames. Every file in each folder was first matched against the three pictures already served, so no frame
repeats another. The order still holds - a whole tire first, then tread, then the set together, then a detail -
and the two single-photo cards cannot rotate because their folders hold exactly one photograph each.

Sam settled the remaining question on 2026-12-26 (AG-0210): every photograph he has supplied is of a set
that was sold, and the pictures are there as an incentive - what a driver could expect - not as an offer.
A shop's similar set is what the search turns up if any applies, which is what keeps the page useful rather
than a catalogue. So any of those photographs may join a set's rotation. What bounds it is weight, not
permission: each card stops at six photographs, because every frame on a card is an image a phone may
download, and six keeps one card under roughly a megabyte while still turning through six different views
of the same set.

## Rules this changes

`design_guidelines.md` asks for no stock photos, no tire brand marks and minimal images. These are not stock
photos, but they show the maker's name on the sidewall. Sam's request is the newer decision: whoever builds
this updates that rule for supplied example photos, and leaves it in force everywhere else.

## Next agent

Built. What is left:

1. Ask Sam to name the size of the `Efficient grip` set, then set `size` for that entry in
   `exampleTires.js` - its card will start leading the strip.
2. ~~Confirm with Sam that he took the photos or has permission to publish them.~~ Confirmed 26
   December 2026; see AG-0196.
3. Add the same strip to the city pages, before "How it works", when Sam asks for it.
4. Show Sam the page at 390px and desktop width before it is called done - it was screenshotted at both
   widths in this session, from a local production build.

**Done when:** the examples cannot be mistaken for stock, no file served carries metadata, the main button is
still on the first screen of a phone, and no request leaves our host to show a picture.

## How we know it worked

Without analytics: ask the first drivers and shops what they thought the site did, and whether any of them
expected to buy a pictured set. If one did, make the "Example" wording clearer.

## What the pictures are for (26 December 2026)

Sam's framing, recorded because it settles what belongs on the page. A visitor is a driver with a problem -
a tire that needs replacing - who wants confirmation this site is actually about solving it. The photographs
exist to convince that driver, so the test for any picture is whether it makes a driver believe this site can
get their tire. A folder earns a card when it shows a brand, size or condition a driver is shopping for, at a
quality that does not undercut the seven already there; more pictures is not the goal in itself. That is why
84 offered Drive folders were checked and none was added: see "Folders reviewed and not used" in
`IMAGE_LOG.md` (AG-0202).
