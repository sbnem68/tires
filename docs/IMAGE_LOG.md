# Image log

What every agent has done about pictures, folder by folder. Read it before adding or replacing an image.

## Protocol

1. Read this file, then the `IMAGE_LOG.md` inside the folder you will touch.
2. A photo may only stand for tires that match it: brand, size, season and condition. No match, no swap.
3. Strip EXIF (run files through `backend/photos.py` `prepare`). Phone photos carry GPS.
4. Add a History row in that folder's log, update the tables here, and add the usual `AGENT_LOG.md` entry.
5. Run `python3 scripts/image_log_check.py`. It fails on an unlisted folder or image.

## Source folders

| Drive folder | Drive id | Files | Status | Destination |
|---|---|---|---|---|
| `22555r17 efficient grip pop` | `11DDr6cWxb_DgQYTSKJpCBRAc71zQpMTz` | 5 of 5 used | PLACED (AG-0191) | `backend/demo_photos/goodyear-efficientgrip-performance-225-55r17/` |
| `Goodyear 20555r16` | not recorded in this public repository | 1 of 1 used | PLACED (AG-0195) | landing page example strip, `frontend/public/examples/goodyear-205-55r16/` |
| `Bridge22565r17hl400` | not recorded in this public repository | 4 of 7 used, 1 video skipped | PLACED (AG-0195, AG-0208) | landing page example strip, `frontend/public/examples/bridgestone-dueler-225-65r17/` |
| `Goodfuelmax2255517` | not recorded in this public repository | 4 of 16 used, 2 videos skipped | PLACED (AG-0195, AG-0208) | landing page example strip, `frontend/public/examples/goodyear-fuelmax-225-55r17/` |
| `Efficient grip` | not recorded in this public repository | 1 of 1 used | PLACED (AG-0195) | landing page example strip, `frontend/public/examples/efficient-grip/` |
| `Turanza22555r17` | not recorded in this public repository | 4 of 10 used | PLACED (AG-0195, AG-0208) | landing page example strip, `frontend/public/examples/turanza-225-55r17/` |
| `jan17 22555R17` | not recorded in this public repository | 6 of 6 used | PLACED (AG-0195, AG-0208, AG-0211) | landing page example strip, `frontend/public/examples/jan17-225-55r17/` |
| `22555r17 efficient grip pop` | `11DDr6cWxb_DgQYTSKJpCBRAc71zQpMTz` | 5 used on offers, 4 again on the landing page | PLACED (AG-0191, AG-0195, AG-0206) | `backend/demo_photos/...` and `frontend/public/examples/efficientgrip-225-55r17/` |

## Folders reviewed and not used

On 2026-12-25 Sam pasted 84 Google Drive folder links and asked whether they were all logged. They were
not, and none of them is a source. Every one of the 84 ids was matched against every Markdown, Python and
JavaScript file in this repository (AG-0202): not one appears, and no folder from that batch is referenced
by the landing page, by an example set, or by a demo offer. The seven rows above are the complete set of
source folders. Nothing was imported from the batch, so a later agent needs neither to repeat the review nor
to go looking for its pictures.

Neither the ids nor the folder names are written down here, deliberately:

- This repository is public, and a Drive folder id with link sharing turned on opens that folder for anyone
  who has it. That is why six of the seven rows above say "not recorded in this public repository".
- The session that checked the batch had no Google Drive credentials, so it could not read the folder names.
  Guessing at them would put invented sources in this log, which rule 5 in `AGENTS.md` forbids.

On 2026-12-26 that batch was resolved by name for the first time, once Sam connected Google Drive (AG-0208).
The 84 are individual sets named by size and brand, plus `bundle set 10` through `bundle set 20` and `all tires`.
None was imported: every card on the landing page's wall is labelled sold, and whether a particular set was
sold is Sam's fact rather than something a folder name can establish.

To check a link without recording it, search the repository for its id:

```
grep -rn "<the-id-from-the-link>" --include=*.md --include=*.py --include=*.jsx . | grep -v node_modules
```

No match means the folder has never been used here. The batch is not a queue of pictures waiting to be
imported: a folder earns a card only when it shows a brand, size or condition a driver is shopping for, and
`LANDING_TIRE_IMAGES_PLAN.md` records why that is the test.

## Landing page folders

All seven folders now have a presence on the landing page: one card each in the example strip in
`frontend/src/components/site/ExampleTires.jsx`, described in
[`LANDING_TIRE_IMAGES_PLAN.md`](LANDING_TIRE_IMAGES_PLAN.md). Built by AG-0195.

- The copies served are resized and stripped; no original is in this repository.
- Which photo leads each set, and why, is recorded in that folder's own log.
- `Efficient grip` states no size in its folder name, so its card carries none and it never leads the
  strip. Ask Sam for the size before adding one.

## Fake pictures

The only ones are generated at run time by `demo_photo()` in `backend/scenario_open_city.py`. No fake image files are committed.

| Demo offer | Pictures | Still needed |
|---|---|---|
| Goodyear, used, 225/55R17 (pair, set of 4) | REAL | none |
| Toyo, new, 225/65R17 and 205/55R16 | drawn | photos of that brand, size and condition |
| Michelin, new, 225/65R17 and 205/55R16 | drawn | same |
| Kumho, new, 225/65R17 and 205/55R16 | drawn | same |
| Kumho, used, 225/65R17 and 205/55R16 | drawn | same |

## Open item

"Used" is read from the photos (off the rim, dusty sidewalls). Sam has not confirmed it. The prices on the offer are demo values.

## Every folder

Reviewed 2026-12-26 (AG-0191).

| Folder | Status | Images | Log |
|---|---|---|---|
| `.` | NO IMAGE FILES | 0 | this file |
| `.emergent` | NO IMAGE FILES | 0 | this file |
| `.emergent/markers` | NO IMAGE FILES | 0 | this file |
| `.githooks` | NO IMAGE FILES | 0 | this file |
| `.github/workflows` | NO IMAGE FILES | 0 | this file |
| `backend` | CHANGED: `scenario_open_city.py` draws the only fake tire pictures | 0 | this file |
| `backend/alembic` | NO IMAGE FILES | 0 | this file |
| `backend/alembic/versions` | NO IMAGE FILES | 0 | this file |
| `backend/demo_photos/goodyear-efficientgrip-performance-225-55r17` | REAL PHOTOS | 5 | [log](../backend/demo_photos/goodyear-efficientgrip-performance-225-55r17/IMAGE_LOG.md) |
| `backend/templates` | NO IMAGE FILES | 0 | this file |
| `backend/tests` | NO IMAGE FILES | 0 | this file |
| `docs` | NO IMAGE FILES | 0 | this file |
| `docs/recovery-screenshots` | KEEP (evidence screenshots) | 8 | [log](recovery-screenshots/IMAGE_LOG.md) |
| `frontend` | NO IMAGE FILES | 0 | this file |
| `frontend/plugins/health-check` | NO IMAGE FILES | 0 | this file |
| `frontend/public` | REAL PHOTOS under `examples/`, and editorial illustrations under `images/for-shops/`, `images/driver/` and `images/shops/` | 0 | this file |
| `frontend/public/images/driver` | EDITORIAL ILLUSTRATIONS (driver flow, supplied by Sam) | 3 | [log](../frontend/public/images/driver/IMAGE_LOG.md) |
| `frontend/public/images/for-shops` | EDITORIAL ILLUSTRATIONS (`/for-shops`, approved by Sam) | 2 | [log](../frontend/public/images/for-shops/IMAGE_LOG.md) |
| `frontend/public/images/shops` | EDITORIAL ILLUSTRATIONS (`/for-shops` loop and counter card, supplied by Sam) | 2 | [log](../frontend/public/images/shops/IMAGE_LOG.md) |
| `frontend/public/examples/205-55r16-bridgestone` | REAL PHOTOS, LANDING EXAMPLES | 18 | [log](../frontend/public/examples/205-55r16-bridgestone/IMAGE_LOG.md) |
| `frontend/public/examples/jan17-225-55r17` | REAL PHOTOS, LANDING EXAMPLES | 6 | [log](../frontend/public/examples/jan17-225-55r17/IMAGE_LOG.md) |
| `frontend/public/examples/205-55r16-bridgestone-techno` | REAL PHOTOS, LANDING EXAMPLES | 12 | [log](../frontend/public/examples/205-55r16-bridgestone-techno/IMAGE_LOG.md) |
| `frontend/public/examples/205-55r16-bridgestone-turanza` | REAL PHOTOS, LANDING EXAMPLES | 17 | [log](../frontend/public/examples/205-55r16-bridgestone-turanza/IMAGE_LOG.md) |
| `frontend/public/examples/205-55r16-continental-pro-contact` | REAL PHOTOS, LANDING EXAMPLES | 14 | [log](../frontend/public/examples/205-55r16-continental-pro-contact/IMAGE_LOG.md) |
| `frontend/public/examples/205-55r16-cooper-zeon-c7` | REAL PHOTOS, LANDING EXAMPLES | 1 | [log](../frontend/public/examples/205-55r16-cooper-zeon-c7/IMAGE_LOG.md) |
| `frontend/public/examples/205-55r16-goodyear-assurance` | REAL PHOTOS, LANDING EXAMPLES | 12 | [log](../frontend/public/examples/205-55r16-goodyear-assurance/IMAGE_LOG.md) |
| `frontend/public/examples/205-55r16-goodyear-nct-5` | REAL PHOTOS, LANDING EXAMPLES | 14 | [log](../frontend/public/examples/205-55r16-goodyear-nct-5/IMAGE_LOG.md) |
| `frontend/public/examples/205-55r16-hankook-steo2` | REAL PHOTOS, LANDING EXAMPLES | 12 | [log](../frontend/public/examples/205-55r16-hankook-steo2/IMAGE_LOG.md) |
| `frontend/public/examples/205-55r16-kumho-kh18` | REAL PHOTOS, LANDING EXAMPLES | 25 | [log](../frontend/public/examples/205-55r16-kumho-kh18/IMAGE_LOG.md) |
| `frontend/public/examples/205-55r16-kumho-solus-ta31` | REAL PHOTOS, LANDING EXAMPLES | 15 | [log](../frontend/public/examples/205-55r16-kumho-solus-ta31/IMAGE_LOG.md) |
| `frontend/public/examples/205-55r16-maxxis` | REAL PHOTOS, LANDING EXAMPLES | 7 | [log](../frontend/public/examples/205-55r16-maxxis/IMAGE_LOG.md) |
| `frontend/public/examples/205-55r16-warrior-r30-tires` | REAL PHOTOS, LANDING EXAMPLES | 14 | [log](../frontend/public/examples/205-55r16-warrior-r30-tires/IMAGE_LOG.md) |
| `frontend/public/examples/205-55r16goodyear` | REAL PHOTOS, LANDING EXAMPLES | 5 | [log](../frontend/public/examples/205-55r16goodyear/IMAGE_LOG.md) |
| `frontend/public/examples/205-60r16-dunlop-tires` | REAL PHOTOS, LANDING EXAMPLES | 11 | [log](../frontend/public/examples/205-60r16-dunlop-tires/IMAGE_LOG.md) |
| `frontend/public/examples/205-60r16-goodyear-assurance` | REAL PHOTOS, LANDING EXAMPLES | 16 | [log](../frontend/public/examples/205-60r16-goodyear-assurance/IMAGE_LOG.md) |
| `frontend/public/examples/225-55r17-goodyear-assurance` | REAL PHOTOS, LANDING EXAMPLES | 11 | [log](../frontend/public/examples/225-55r17-goodyear-assurance/IMAGE_LOG.md) |
| `frontend/public/examples/225-55r17-goodyear-efficient` | REAL PHOTOS, LANDING EXAMPLES | 18 | [log](../frontend/public/examples/225-55r17-goodyear-efficient/IMAGE_LOG.md) |
| `frontend/public/examples/225-55r17-hankook-ventussteo-evo` | REAL PHOTOS, LANDING EXAMPLES | 12 | [log](../frontend/public/examples/225-55r17-hankook-ventussteo-evo/IMAGE_LOG.md) |
| `frontend/public/examples/225-55r17-maxxis-victra-510` | REAL PHOTOS, LANDING EXAMPLES | 11 | [log](../frontend/public/examples/225-55r17-maxxis-victra-510/IMAGE_LOG.md) |
| `frontend/public/examples/225-55r17-michelin-primacy` | REAL PHOTOS, LANDING EXAMPLES | 13 | [log](../frontend/public/examples/225-55r17-michelin-primacy/IMAGE_LOG.md) |
| `frontend/public/examples/225-55r17-michelin-primacy-summer` | REAL PHOTOS, LANDING EXAMPLES | 15 | [log](../frontend/public/examples/225-55r17-michelin-primacy-summer/IMAGE_LOG.md) |
| `frontend/public/examples/225-55r17-turanza` | REAL PHOTOS, LANDING EXAMPLES | 10 | [log](../frontend/public/examples/225-55r17-turanza/IMAGE_LOG.md) |
| `frontend/public/examples/225-65-r7-goodyear-efficient-grip` | REAL PHOTOS, LANDING EXAMPLES | 13 | [log](../frontend/public/examples/225-65-r7-goodyear-efficient-grip/IMAGE_LOG.md) |
| `frontend/public/examples/225-65r17-blackhawk-hiscend-h` | REAL PHOTOS, LANDING EXAMPLES | 25 | [log](../frontend/public/examples/225-65r17-blackhawk-hiscend-h/IMAGE_LOG.md) |
| `frontend/public/examples/225-65r17-bridgestone` | REAL PHOTOS, LANDING EXAMPLES | 18 | [log](../frontend/public/examples/225-65r17-bridgestone/IMAGE_LOG.md) |
| `frontend/public/examples/225-65r17-bridgestone-tires` | REAL PHOTOS, LANDING EXAMPLES | 16 | [log](../frontend/public/examples/225-65r17-bridgestone-tires/IMAGE_LOG.md) |
| `frontend/public/examples/225-65r17-cooper-discover` | REAL PHOTOS, LANDING EXAMPLES | 15 | [log](../frontend/public/examples/225-65r17-cooper-discover/IMAGE_LOG.md) |
| `frontend/public/examples/225-65r17-falken` | REAL PHOTOS, LANDING EXAMPLES | 17 | [log](../frontend/public/examples/225-65r17-falken/IMAGE_LOG.md) |
| `frontend/public/examples/225-65r17-geolander` | REAL PHOTOS, LANDING EXAMPLES | 17 | [log](../frontend/public/examples/225-65r17-geolander/IMAGE_LOG.md) |
| `frontend/public/examples/225-65r17-goodyear-assurance` | REAL PHOTOS, LANDING EXAMPLES | 13 | [log](../frontend/public/examples/225-65r17-goodyear-assurance/IMAGE_LOG.md) |
| `frontend/public/examples/225-65r17-gt-radial-champiro` | REAL PHOTOS, LANDING EXAMPLES | 17 | [log](../frontend/public/examples/225-65r17-gt-radial-champiro/IMAGE_LOG.md) |
| `frontend/public/examples/bridgestone-dueler-225-65r17` | REAL PHOTOS, LANDING EXAMPLES | 31 | [log](../frontend/public/examples/bridgestone-dueler-225-65r17/IMAGE_LOG.md) |
| `frontend/public/examples/dunlop-225-65r17` | REAL PHOTOS, LANDING EXAMPLES | 17 | [log](../frontend/public/examples/dunlop-225-65r17/IMAGE_LOG.md) |
| `frontend/public/examples/efficient-grip` | REAL PHOTOS, LANDING EXAMPLES | 1 | [log](../frontend/public/examples/efficient-grip/IMAGE_LOG.md) |
| `frontend/public/examples/efficientgrip-225-55r17` | REAL PHOTOS, LANDING EXAMPLES | 13 | [log](../frontend/public/examples/efficientgrip-225-55r17/IMAGE_LOG.md) |
| `frontend/public/examples/goodyear-205-55r16` | REAL PHOTOS, LANDING EXAMPLES | 1 | [log](../frontend/public/examples/goodyear-205-55r16/IMAGE_LOG.md) |
| `frontend/public/examples/goodyear-fuelmax-225-55r17` | REAL PHOTOS, LANDING EXAMPLES | 16 | [log](../frontend/public/examples/goodyear-fuelmax-225-55r17/IMAGE_LOG.md) |
| `frontend/public/examples/green-max-205-55r16` | REAL PHOTOS, LANDING EXAMPLES | 7 | [log](../frontend/public/examples/green-max-205-55r16/IMAGE_LOG.md) |
| `frontend/public/examples/michelin-primacy-suv` | REAL PHOTOS, LANDING EXAMPLES | 1 | [log](../frontend/public/examples/michelin-primacy-suv/IMAGE_LOG.md) |
| `frontend/public/examples/turanza-225-55r17` | REAL PHOTOS, LANDING EXAMPLES | 19 | [log](../frontend/public/examples/turanza-225-55r17/IMAGE_LOG.md) |
| `frontend/src` | NO IMAGE FILES | 0 | this file |
| `frontend/src/components/admin` | NO IMAGE FILES | 0 | this file |
| `frontend/src/components/site` | NO IMAGE FILES | 0 | this file |
| `frontend/src/components/ui` | NO IMAGE FILES | 0 | this file |
| `frontend/src/constants` | NO IMAGE FILES | 0 | this file |
| `frontend/src/constants/testIds` | NO IMAGE FILES | 0 | this file |
| `frontend/src/context` | NO IMAGE FILES | 0 | this file |
| `frontend/src/hooks` | NO IMAGE FILES | 0 | this file |
| `frontend/src/lib` | NO IMAGE FILES | 0 | this file |
| `frontend/src/pages` | NO IMAGE FILES | 0 | this file |
| `memory` | NO IMAGE FILES | 0 | this file |
| `screenshots` | KEEP (evidence screenshots) | 6 | [log](../screenshots/IMAGE_LOG.md) |
| `scripts` | NO IMAGE FILES | 0 | this file |
| `test_reports` | NO IMAGE FILES | 0 | this file |
| `test_reports/cp2_review_evidence` | NO IMAGE FILES | 0 | this file |
| `test_reports/cp2_review_evidence/closeout_ce3bfb0` | KEEP (evidence screenshots) | 2 | [log](../test_reports/cp2_review_evidence/closeout_ce3bfb0/IMAGE_LOG.md) |
| `test_reports/cp2_review_evidence/closeout_referrer` | KEEP (evidence screenshots) | 4 | [log](../test_reports/cp2_review_evidence/closeout_referrer/IMAGE_LOG.md) |
| `test_reports/cp2_review_evidence/dev_preview` | KEEP (evidence screenshots) | 14 | [log](../test_reports/cp2_review_evidence/dev_preview/IMAGE_LOG.md) |
| `test_reports/cp2_review_evidence/followup_recorder_off` | KEEP (evidence screenshots) | 2 | [log](../test_reports/cp2_review_evidence/followup_recorder_off/IMAGE_LOG.md) |
| `test_reports/cp2_review_evidence/production_bundle` | KEEP (evidence screenshots) | 14 | [log](../test_reports/cp2_review_evidence/production_bundle/IMAGE_LOG.md) |
| `test_reports/pytest` | NO IMAGE FILES | 0 | this file |
| `tests` | NO IMAGE FILES | 0 | this file |
| `tests/e2e` | NO IMAGE FILES | 0 | this file |
| `wordpress/tires4today-tire-match` | NO IMAGE FILES | 0 | this file |
