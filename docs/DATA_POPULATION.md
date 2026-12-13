# The hosted data population: what is in the database, and why

Written 2026-12-13 by Perplexity Computer `/root`, after populating the hosted Supabase project
(`yhvnhzkwbvbfpozofjnw`) from Sam's two lists and then auditing the result. This is a record of data that
was written, not a plan and not a build. It exists so that no later session re-derives counts, re-imports a
list that is already in, or "fixes" a decision that was deliberate.

Read this before touching `prospects`, `shops` or `cities` on the hosted database.

## What is in the hosted database

| Table | Rows | What they are |
|---|---|---|
| `prospects` | 1,511 | 1,500 from the overture import of 2026-11-18, plus 11 added from the shops master list |
| `shops` | 347 | 342 from the shops master list in `onboarding`, 4 demo `active`, 1 test shop in `onboarding` |
| `cities` | 45 | 44 from the prospect list, plus Gatineau, which exists only because the master list had four Gatineau businesses |

Nothing was deleted. Nothing was marked converted. Every prospect is still `not_contacted`, because no call
has been made yet and a status is a record of a conversation, not a placeholder.

## Why the call list lives in `prospects`, not `shops`

The repository defines the two tables by intent: a `Shop` is "an onboarded partner" and a `Prospect` is
"a shop we may call, imported from a real list". Sam's 1,500-row call list is the second thing. It also
carries a `website` column, which `prospects` has and `shops` does not.

The 342 master-list rows are different: they are businesses with a name, address, phone and rating that we
intend to onboard, so they became `shops` with status `onboarding`. The same business therefore exists in
both tables, joined by `prospects.converted_shop_id`.

## Master-list reconciliation

- 348 rows in the source file, 28 cities.
- 6 rows dropped: Niagara Falls, New York addresses (ZIPs 14304 and 14305) inside a row set labelled
  Niagara Falls, Ontario. An Ontario product dataset must not hold a US shop.
- 11 businesses were in the master list but not in the prospect import. They were inserted as prospects with
  `import_source = 'shops-master-list-2026-12-12'`: four Gatineau (Pneus Outaouais Mobile, ACR MOBILE TIRES,
  Pneus Bélisle Outaouais, M. Lube + Pneus), two Vaughan (UNCLE J'S TIRE &RIM, Michelin Tire Centre), and one
  each in Burlington (Limitless Tire Burlington), Milton (PR TIRE (Mobile Service) MILTON), Sudbury (Sudbury
  Tires Direct), Kingston (Limitless Tire Kingston) and Welland (NAPA AUTOPRO - Ricks Service and Tire Center).
- All 342 Ontario rows matched a prospect.

## The 342 shops and what was deliberately left blank

Created in `onboarding` status with name, address, postal code, phone, `sells_used_tires`, and a `notes`
string carrying the provenance: `master-list 2026-12-12; <rating>*<reviews>; used:<YES|?>; <website>;
stage <stage>`.

Left NULL on purpose: `install_capacity_per_day`, `approved_by`, `approved_at`. The conversion path defaults
capacity to 4, but writing 4 against a shop that has never been contacted would be inventing an operational
fact. Capacity and approval belong to the onboarding conversation, and `install_capacity_per_day` gates
public visibility for a shop with offers, so a wrong value would publish a number nobody agreed to.

## Prospect-to-shop links: identity, not status

This is the decision a later session must not re-open. `prospects.converted_shop_id` records identity — this
prospect and this shop are the same business. `prospects.contact_status` records the call — where the
conversation stands.

332 of the 342 shops are linked to their prospect. None of those prospects is marked `converted`.

Why: `backend/prospects.py::convert()` raises "This shop is already signed" whenever `converted_shop_id` is
set, so the desk's convert action cannot create a duplicate shop for a business that already has one. That
protection is exactly what is wanted before anyone uses that flow. Setting 331 statuses to `converted` would
instead have claimed 331 sales conversations that never happened, and `onboarding_summary()` reads converted
counts per city to decide whether a city is `ready`.

When a shop genuinely says yes, the desk records it through `update()` with `status = 'converted'`; the shop
record already exists, so no second shop is created.

The 10 shops with no link are second branches of businesses the call list holds once, or businesses with no
prospect at all. All ten are checked and named in the audit below.

## Address research, and the rule that makes it trustworthy

Prospect addresses were filled from the master list where the phone matched (321 of them). The rest were
researched on the open web, and the method matters more than the results:

1. Search `"<business> <city> Ontario address"`.
2. Accept an address only from a result whose title or snippet also contains that business's own ten-digit
   phone. This is what stops a same-named business in the same city from donating an address.
3. Extract with a street-type-anchored pattern (St, Street, Ave, Avenue, Rd, Road, Dr, Drive, Blvd, Pkwy, Way,
   Cres, Crt, Court, Line, Sideroad, Hwy, Concession, Gate, Pl, Place, Trail, Terr, Terrace) plus city,
   Ontario and a Canadian postal code.
4. Strip a leading token that is a suffix of the phone — search snippets glue phone digits onto street
   numbers, turning `54 Industrial Pkwy S` into `8345 54 Industrial Pkwy S`.
5. Write only where `address` is NULL, within the same city, and append `addr-src:<host>` to `notes`.

The first unvalidated pass produced exactly the two failure modes the rule now prevents: phone-digit
artifacts in street numbers, and Kanhata Tire Services receiving Newmarket Tire's address. Those rows were
repaired by re-running with validation, not by hand-editing guesses.

## Coverage audit, 2026-12-13 (verified — do not re-derive)

**Prospects are complete.** All 1,500 rows of the ranked call list match a live prospect on the last ten
digits of the phone number: 1,500 of 1,500, zero unmatched. All 44 of its cities exist in `cities`.

**Shops are complete for the master list.** 342 shops across 28 cities.

**17 cities have prospects and no shop records at all**, because the master list never covered them: Ajax 10,
Belleville 34, Brantford 21, Caledon 16, Chatham 10, Cornwall 10, Halton Hills 10, Lindsay 10, Newmarket 59,
North Bay 10, Orillia 52, Sarnia 10, Sault Ste. Marie 10, Simcoe 10, St. Thomas 10, Thunder Bay 10,
Woodstock 36. Newmarket is the largest gap: 59 prospects, no shops. Onboarding in those cities has to start
from a call, not from an existing shop record.

**All 10 unlinked shops have a same-named prospect in the same city.** None is a missing business; they are
second branches of businesses the list holds once (Action Tire & Auto carries 705-726-0303 in the list and
705-726-7868 on the shop; 2nd Time Around Tires 416-292-6400 versus 416-398-6777). Branch-level coverage is
the gap, not business-level.

**One mislink was found and corrected.** The prospect "Mobile tire & road side service" (Toronto,
437-441-6052) had been linked to the shop "4X Tire & Rims(Mobile service available 24h)", because both shops
share that phone number and the matching pass picked one. It now points at the identically named shop. The
check below returns zero rows, and should stay that way:

```sql
select c.name, p.business_name, s.name
from prospects p join shops s on s.id = p.converted_shop_id join cities c on c.id = p.city_id
where position(regexp_replace(lower(p.business_name), '[^a-z0-9]', '', 'g')
              in regexp_replace(lower(s.name), '[^a-z0-9]', '', 'g')) = 0
  and position(regexp_replace(lower(s.name), '[^a-z0-9]', '', 'g')
              in regexp_replace(lower(p.business_name), '[^a-z0-9]', '', 'g')) = 0;
```

**One prospect cannot be called.** "Sudbury Tires Direct" (Sudbury) has no phone number; it came from a
master-list row with a blank phone. It is the only prospect in that state.

**No city has demand data.** Every one of the 45 cities has zero `interest` registrations, so the onboarding
priority reads as needing shop calls everywhere and no city qualifies on demand. That is missing demand, not
missing shops.

## What is still open

- 1,135 prospects have no address. Newmarket is 44 of 59 done and is the city in progress; the research
  method above is the one that works.
- 17 cities need a shop source before they can have shop records: the call list alone cannot supply an
  address, capacity or a person to onboard.
- The Sudbury prospect needs a phone number.
- `interest` is empty across all cities, so nothing can be prioritised by demand yet.

## Schema facts that cost time, worth knowing before the next write

- `prospects.id` and `shops.id` have no database default. Inserts must supply `gen_random_uuid()`.
- `shops.slug` is globally unique, not per city, so a repeated name in another city needs a suffix.
- The SQL console returns only the last statement's result, and a large `RETURNING` list can come back empty
  while the write succeeded. Verify writes with `count(*)`.
- Prospect matching must stay inside one city, or same-named chains cross-link across cities.
- The six Niagara Falls, New York rows must stay excluded if the master list is ever re-imported.
