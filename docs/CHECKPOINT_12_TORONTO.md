# Checkpoint 12 — Toronto multi-city test

This document records what Checkpoint 12 asked for, what exists in code, and the one step that has not
been performed: seeding and walking the flow on the hosted staging database. It is written so that step
can be run by someone with database access without rediscovering any of it.

## What the checkpoint asks for

1. Add a hypothetical Toronto test shop and four test offers in staging.
2. Create `/toronto` city page and a Toronto-specific intake link.
3. Test the full lead flow for Toronto and keep Ottawa and Toronto records separate.

Requested Toronto data: Toronto Tire Centre; two Sailun tires installed $240 all-in; two Michelin tires
$360 all-in; four Laufenn tires $420 all-in; four Continental tires $620 all-in. All hypothetical data
must be clearly marked as staging/demo.

## What exists in code

- `backend/seed.py` seeds **Toronto Tire Centre** in Toronto with those four offers, every row
  `is_demo=True`, status `active`, all-in components set, and a bounded validity window. It refuses to
  run in production, exactly like ABC Auto. The same function seeds **ABC Auto** in Ottawa, so the two
  cities' demo data is created together and each keeps its own shop.
- Each demo shop holds its own intake token, minted only when absent so re-running the seed never
  rotates a link someone already has. That is the Toronto-specific intake link: it resolves to the
  Toronto shop and to no other.
- `/toronto` needs no new page: `CityPage` renders any listed city from `/api/public/locations`, and a
  frontend test now pins that Toronto renders as its own city with the shared sections.
- `backend/tests/test_checkpoint12_toronto.py` covers the four offers and their prices, seed
  idempotency, the separate intake links, public results staying inside their city in both package
  sizes, routing refusing a cross-city shop in both directions, and a Toronto lead saving its city and
  filtering that way in the admin list.

## What has not been done

- **The seed has not been run against the hosted staging database.** This environment has no database
  access and no `sqlalchemy`, so the seed and its tests are verified in CI, not against staging.
- **No browser walk of the Toronto flow.** No admin token, no hosted session.
- **Toronto has not been launched.** Its city row stays `planned` in the review seed, so the public page
  is a coming-soon page. The offers are proven at the API and test level; making Toronto a live city is
  a launch decision, not part of this checkpoint.

## Staging procedure, when someone with access runs it

1. Confirm the target is staging, never production: `settings.is_production()` must be false, and the
   seed refuses otherwise.
2. Run `python seed.py --review-cities-only --with-demo-offers` (or the full directory seed if that is
   what the environment uses). It is idempotent and creates both demo partners.
3. Confirm `toronto-tire-centre` exists, is `is_demo`, active, in Toronto, with four active offers at
   24000, 36000, 42000 and 62000 cents.
4. Copy the Toronto shop's link from Admin -> Shops and confirm it opens the Toronto shop, not ABC Auto.
5. Submit a Toronto lead through `/toronto`'s flow and confirm it appears under the admin city filter
   for Toronto and not for Ottawa.
6. Do not mark Toronto live, do not publish a real partner, and do not treat any demo row as a real
   price. Those are launch decisions and belong to Sam.

## Verification in CI

`backend/tests/test_checkpoint12_toronto.py` and `frontend/src/pages/CityPage.test.jsx` run in the
repository's CI on every pull request. Their result is the evidence; this document is the reading.
