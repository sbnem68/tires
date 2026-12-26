# Real tire photos on the landing page

Written 26 December 2026. **Built the same day by AG-0195** - see "What was built" below. The
reasoning below is kept as it was written, with the decisions that changed marked.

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
