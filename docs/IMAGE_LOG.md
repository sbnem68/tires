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
| `Goodyear 20555r16` | not recorded | 1 photo | TO GO THROUGH (AG-0195); has a place on the landing page | landing page, one card |
| `Bridge22565r17hl400` | not recorded | 7 photos, 1 video | TO GO THROUGH (AG-0195); has a place on the landing page | landing page, one card |
| `Goodfuelmax2255517` | not recorded | 16 photos, 2 videos | TO GO THROUGH (AG-0195); has a place on the landing page | landing page, one card |
| `Efficient grip` | not recorded | 1 photo | TO GO THROUGH (AG-0195); has a place on the landing page | landing page, one card |
| `Turanza22555r17` | not recorded | 10 photos | TO GO THROUGH (AG-0195); has a place on the landing page | landing page, one card |
| `jan17 22555R17` | not recorded | 6 photos | TO GO THROUGH (AG-0195); has a place on the landing page | landing page, one card |

## Landing page folders

All seven folders above have a presence on the landing page: one card each, as described in
[`LANDING_TIRE_IMAGES_PLAN.md`](LANDING_TIRE_IMAGES_PLAN.md). That includes `22555r17 efficient grip pop`,
which is also placed on demo offers. No card is built yet. The six marked TO GO THROUGH have not been
opened; ask Sam for their links, which are kept out of this public repository.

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
| `frontend/public` | NO IMAGE FILES | 0 | this file |
| `frontend/src` | NO IMAGE FILES | 0 | this file |
| `frontend/src/components/admin` | NO IMAGE FILES | 0 | this file |
| `frontend/src/components/site` | NO IMAGE FILES | 0 | this file |
| `frontend/src/components/ui` | NO IMAGE FILES | 0 | this file |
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
