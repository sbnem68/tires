# Navigation landing-point audit

Every navigational control on the public site was clicked at a phone viewport and the landing position
measured. This document records what each control did, which ones leave the reader in the wrong place,
and what still needs correcting.

- Measured: `https://tires4today.ca`, 2026-12-31, Chromium at 390 by 844 CSS pixels, device scale 2, mobile emulation on
- Method: load the page, scroll to a known offset, click one control, wait for the destination to render, then read the destination URL, `window.scrollY`, the `h1` text and the `h1`'s distance from the top of the viewport
- Verdict rule: **correct** when the page's own heading sits roughly 40 to 160 pixels below the top edge, clear of the 65-pixel sticky header. **Wrong place** when the heading sits *above* the viewport, which is the state Sam reported: the reader arrives below the content and must scroll up to find it
- **Masked** means the reading looks correct only because the destination page is shorter than the viewport, so no scroll is possible. Those pages carry the same defect and it will appear the moment they grow

## The mechanism

This is a single-page app. A click does not load a document, so the browser's own rule for starting a new
page at the top never runs, and the reader keeps the previous page's scroll offset, clamped to the new
page's maximum scroll. That is why the symptom is *scrolling up* rather than a blank start, and why it is
worse the further down the previous page the reader was. A link naming a `#section` scrolls nowhere at all,
because the browser only resolves a fragment when it loads a document.

The same mechanism explains why the fault looks intermittent: any destination shorter than the viewport
cannot be scrolled, so it always appears to start at the top.

## Measured results

### Controls that land in the wrong place

19 of the 34 controls exercised landed the reader away from the content they asked for. `h1` offset is in
CSS pixels; negative means above the top edge.

| Control | From (scrollY) | Destination | Landed at | `h1` offset | Verdict |
|---|---|---|---|---|---|
| Footer "Partner shop terms" | 2090 | `/terms#shops` | 2090 | -1985 | wrong place, section never reached |
| Footer "Terms" | 2090 | `/terms` | 2090 | -1985 | wrong place |
| Footer "List your shop" | 2090 | `/for-shops` | 2090 | -1918 | wrong place |
| Footer "Contact" | 2090 | `/contact` | 1184 | -1079 | wrong place |
| Footer "Privacy" | 2090 | `/privacy` | 1333 | -1228 | wrong place |
| Footer wordmark "Tires4Today" | 2090 | `/` | 2090 | -1960 | wrong place |
| Review bar "List your shop" | 5787 | `/contact` | 1184 | -1079 | wrong place |
| Contact "Find My Tire Match" | 1184 | `/tire-match` | 916 | -650 | wrong place |
| Contact "Read partner terms" | 1184 | `/terms#shops` | 1184 | -1079 | wrong place, section never reached |
| Home city card "Hamilton" | 5787 | `/hamilton` | 5787 | -5605 | wrong place, worst measured |
| Home city card "Toronto" | 5787 | `/toronto` | 5787 | -5605 | wrong place |
| Home "List your shop" | 5787 | `/for-shops` | 5717 | -5545 | wrong place |
| Home "Partner terms" | 5787 | `/terms#shops` | 2090 | -1985 | wrong place, section never reached |
| Home "Find my tire" | 5787 | `/tire-match` | 916 | -650 | wrong place |
| Hamilton size link "225/55R17" | 10289 | `/hamilton/tires/225-55r17` | 3948 | -3784 | wrong place |
| Hamilton "Ask about this pair" | 10289 | `/tire-match?city=hamilton&offer=…` | 2519 | -2255 | wrong place, arrives past the contact step |
| Hamilton "Search my tire size" | 10289 | `/tire-match?city=hamilton` | 2026 | no `h1` | wrong place |
| Hamilton hero "Find My Tire Match" | 10289 | `/tire-match` | 2026 | no `h1` | wrong place |
| Wizard step 1 to step 2 ("Continue") | 916 | step "What do you need today?" | 916 | -508 | wrong place |

Two of these deserve separate mention. **"Ask about this pair"** is the driver's conversion path: the
listing the driver was reading opens the wizard already advanced to "How should we reach you?", and that
question sits 2255 pixels above the top of the screen. The driver who acts on a tire lands farthest from
the form that acts on it. **The home city cards** carry the largest offsets measured, -5605 on both, because
the home page is the longest page on the site and this is the most common way into a city.

### Controls that land correctly

| Control | From (scrollY) | Destination | Evidence |
|---|---|---|---|
| For-shops "Request your shop link (60 sec)" | 0 | `/for-shops#shop-apply-form` | form top at 80 below the header |
| Wizard step 2 to step 3 (after choosing a need) | 1111 | step "What tire size do you need?" | heading at 388, focus on it — lands acceptably but only because the step focuses its own heading, which drags the scroll with it. The behaviour differs from every other step |
| City selector button (`aria-haspopup`) | 0 | city dialog | focus moves to `city-selector-search-input`, dialog at 241, no scroll jump |
| `/shops`, `/partners`, `/list-your-shop`, `/join`, `/apply` | 2090 | `/for-shops` | 0, heading at 172 |
| `/signin` | 2090 | `/access` | 0, heading at 32 |
| `/quote`, `/match` | 2090 | `/tire-match` | 0, heading at 266 |

The aliases are correct because they were opened as documents, which resets scroll the browser's way. They
are listed so the record does not read as though every route is broken; they carry the defect as soon as
they are reached by an in-app link instead.

The for-shops jump link is a native `href="#shop-apply-form"` with `scroll-mt-20`. It works, and it is
the only in-page jump on the site that does.

### Masked by a short page

These four report a sensible position only because the destination cannot scroll. They are not evidence
the defect is absent there.

| Control | Destination | Landed at | `h1` offset | Page height |
|---|---|---|---|---|
| Footer "Shop sign-in" | `/access` | 0 | 32 | 656 |
| Footer "Desk sign-in" | `/access` | 0 | 32 | 656 |
| Review bar "Shop sign-in" | `/access?mode=shop` | 0 | 32 | 656 |
| For-shops "Already a partner? Shop sign-in" | `/access?mode=shop` | 0 | 32 | 656 |

## What corrects this class

PR #176 (`fix/ag0323-nav-landing-points`, AG-0323) replaces the missing rule with an explicit one, mounted
once inside the router: a new destination starts at its top, a link naming a section starts at that section
with focus carried to it, and Back returns the reader to where they were. `html { scroll-padding-top: 5rem }`
clears the sticky header for native and scripted scrolls alike, and the wizard lands every step change at
the top of the step card.

That branch was built and served locally and the same controls were measured against it at the same
390 by 844 viewport:

| Control | Live site | Branch build |
|---|---|---|
| Home "Partner terms" | 2090, section never reached, `h1` -1985 | 828, partner section at 80, focus on `#shops` |
| Footer "Partner shop terms" | 2090, section never reached | 828, section at 80, focus on `#shops` |
| Footer "Privacy" | 1333, `h1` -1228 | 0, `h1` at 105 |
| Footer wordmark to home | 2090, `h1` -1960 | 0, `h1` at 130 |
| Contact "Find My Tire Match" | 916, `h1` -650 | 0 |
| For-shops jump link | form at 80 | form at 80, unchanged |

**The fix is not deployed.** `https://tires4today.ca` is serving the code from before PR #176, so every
defect in the first table above is still live for real drivers and shops. Merging and releasing it is the
single correction that resolves all 19 wrong landings measured here; nothing else in this document
changes that number.

## What still needs correcting beyond that

These are not fixed by PR #176 and each needs its own slice.

1. **Three links reload the document instead of navigating.** `components/site/ContactStep.jsx:377`
   (`/privacy`), `components/site/ErrorBoundary.jsx:50` (`/`) and `components/admin/EmailPanel.jsx:117`
   (`/admin/settings`) are raw `<a href>`. A document reload resets scroll correctly, so the landing looks
   fine, but on the contact step it destroys the driver's in-progress request. They should be router links.
2. **The one working jump link does not move focus.** After the for-shops jump, `document.activeElement`
   is `body`. A keyboard or screen-reader reader is scrolled to the form but their cursor is not there.
   PR #176's `focusQuietly` already does this for the `/terms#shops` links; this anchor should use it.
3. **Wizard steps disagree with each other.** Step 3 lands correctly only because the step focuses its own
   heading and the focus drags the scroll; step 2 lands 508 pixels high. PR #176 gives the wizard one
   owner for that scroll, which is why this is listed as covered rather than open — but it is worth a
   device check after release, because the numbers here are Chromium at one width.
4. **Two shop-side links drop attribution.** `ShopPage.jsx:2541` and `ShopStartPage.jsx:1016` link to
   `/terms#shops` without `useCarry`, so campaign parameters are lost on those paths. Named in AG-0323,
   still open.
5. **Dialog focus was assumed broken and is not.** AG-0323 recorded `CitySelector.jsx` as opening without
   moving focus. Measured, the dialog moves focus to its search input. That note should be corrected rather
   than acted on, and `InterestDialog.jsx` should be measured the same way before anyone changes it.

## What could not be exercised, and why

- **Shop and admin authenticated surfaces.** No test credentials exist in the repository or in the session's
  memory; the only accounts are fixtures inside backend tests (`shop@example.com`, `driver@example.com`).
  Reaching the live shop desk or admin panel needs a magic link sent to a mailbox this session does not
  hold, and triggering that send is not something to do unasked. The shop-side and admin surfaces were
  therefore not measured. The landing rule is route-level and applies to them unchanged, but that is
  reasoning, not evidence, and should be recorded as such.
- **Dynamic pages on the branch build.** The local build has no API data, so the city cards, offer rows and
  size links render empty there and could not be clicked. The six navigations in the branch-build table are
  the ones that render without data. The offer deep link — the most important driver-path landing in this
  audit — is fixed by the same rule, not by a measurement of its own.
- **Real devices.** Every number here is Chromium at 390 by 844. The pattern is certain; the pixel values
  are not, and a phone check after release is worth doing.

## Reproduction

The measurement is repeatable from the sandbox browser:

1. Set the viewport with `Emulation.setDeviceMetricsOverride` at width 390, height 844, device scale 2, mobile on.
2. Navigate to the source page and wait for it to settle.
3. Run `window.scrollTo(0, document.body.scrollHeight)` and record `window.scrollY`.
4. Click one control by its `data-testid`.
5. Wait about 1.5 seconds, then read `location.pathname + location.search + location.hash`,
   `Math.round(window.scrollY)`, and `Math.round(document.querySelector('h1').getBoundingClientRect().top)`.

A negative `h1` top is the defect. A destination shorter than 844 pixels cannot be judged this way.
