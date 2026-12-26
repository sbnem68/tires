# Real tire photos on the landing page

Written 26 December 2026. A draft for the next agent: nothing here is built.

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
- **Show three.** A plain "More examples" button reveals the other four. No carousel that moves by itself.
- **Phone:** the city choice and main button stay on the first screen. Below them, one large photo and the
  next one peeking, swiped sideways.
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

1. Ask Sam for the other six folders. The folder links are deliberately not recorded here: this repository is
   public and the originals carry location data.
2. Confirm with Sam that he took the photos or has permission to publish them.
3. Confirm the wording of the line over the section.
4. Prepare the copies: upright, resized, metadata stripped. Check that the stripped files have none.
5. Show Sam the page at 390 px and desktop width before it goes anywhere.
6. Building needs Sam's approval under the checkpoint rules.

**Done when:** the examples cannot be mistaken for stock, no file served carries metadata, the main button is
still on the first screen of a phone, and no request leaves our host to show a picture.

## How we know it worked

Without analytics: ask the first drivers and shops what they thought the site did, and whether any of them
expected to buy a pictured set. If one did, make the "Example" wording clearer.
