# Recovery plan: rebaseline main from approved Checkpoint 2

Status: PLAN ONLY. Awaiting Sam's approval. Nothing below has been executed: no branch created, nothing pushed, nothing merged, nothing deployed.

## Sequence once approved

1. **Backup.** `git branch backup/main-before-rebaseline-20261208 origin/main` (`d49df04`), push to origin. Main is not touched.
2. **Recovery branch.** `recovery/rebaseline-main-from-checkpoint-2` from `origin/checkpoint-2-wizard-steps-1-2-continuation` (`c05f0c7`). It has migrations 0001 and 0002 only, no PostHog, strict city precedence, the no-writes tests, `ROADMAP.md`. No merge of main.
3. **Port Checkpoint 5/6 work** (listed below) as separate commits, each with its tests.
4. **Migrations.** The branch starts with one head (0002). Add only `0003_active_offer_unique_index` from `checkpoint-offers-hardening`. The two other `0003` files (review-city flag fixes) are not ported. They are not empty-migration fillers. They patch a seed-order problem that the approved seed handling does not have. Verify: upgrade to head, downgrade to 0002, upgrade again, `alembic heads` shows one, seed run twice gives identical counts.
5. **Checkpoint 2 verification.** Re-run the approved suites unchanged (frontend, `test_checkpoint2_no_writes.py`, `noAnalytics.test.js`, browser suite).
6. **Checkpoint 3 rebuild** to the roadmap scope (below).
7. **Test and report** per your Step 7 and 8 lists, then stop. No merge, no tag.

## Cherry-pick / reimplement map

Main's work is squashed, so there are no per-feature commits to pick. Port by file from `d49df04` plus hardening commits `5968f0c` and `7e693bb`.

| Item | Source | Notes |
|---|---|---|
| Unique-index migration `0003` and `models.py` Index | `5968f0c` | Applies cleanly on 0002 |
| CSV validation, draft-only import, publish, pause | `backend/offers.py`, `admin_api.py`, `templates/*` from `d49df04`, with hardening edits | New files on this branch; `server.py` and `public_api.py` need hand merge |
| Public offers query | `offers.py`, `public_api.py` | Includes shop-first order, exact size, 10 cap |
| Shop-first ordering | `7e693bb` | |
| Admin offers page | `AdminOffersPage.jsx`, `App.js` route, `api.js` admin calls | Token held in memory only |
| Offer cards, no-match copy | `OffersResults.jsx`, `lib/offers.js` | See open question 2 |
| Tests | `test_offers.py` (30 plus 7), `OffersResults.test.js` | Unchanged; not edited to pass |

Not ported: Hamilton demo code (shop list kept as reference data only), `selectedOffer` browser storage (Checkpoint 7), the Replit wizard, TireShopper embed, `CityHero.jsx` copy rewrite, Dockerfile and Railway config changes (Checkpoint 13), `.replit`, `.emergent/`.

Expected conflict files: `TireMatchPage.jsx`, `tireMatchWizard.js`, `api.js`, `App.js`, `server.py`, `public_api.py`, `backend/.env.example`, `test_checkpoint1.py`.

## Checkpoint 3 rebuild scope

Step 3 with: the exact Wheel-Size embed from `ROADMAP.md`, manual tire-size fallback with loose validation, make, model, year, optional trim, tire size, tire type (Winter, All-season, Summer, Performance, Unknown), condition (New, Good, Worn, Damaged, Unknown). Mobile first, browser storage only, no lead, no server write, attribution untouched. Start from vehicle logic on `checkpoint-3-vehicle-tire-size` (`2a4305c`, `c365873`), which is built on this same baseline. No TireShopper. Hero copy untouched.

## Questions that change the work

1. **Wheel-Size entitlement.** The roadmap records the vendor terms as blocking the embed (event system is Professional tier, free use limited to public sites, storage of vendor data restricted). Do you confirm the embed is permitted and that saving the driver's confirmed selection in browser storage is acceptable? Until then I can embed the widget and the manual path but cannot claim the widget test passes, and I will report it that way.
2. **Results step.** You listed "offer cards and results step" to port, but "Checkpoint 4 results-screen work" not to. My assumption: port the card components and public query with their tests, but do not wire a results step into the wizard, since Step 4 is reserved for preferences. Cards stay reachable only through unit tests until Checkpoint 4 and 6 are built in order. Confirm or tell me otherwise.
3. **Hero copy.** The main version replaced "Your appointment is only set once the shop confirms it." The recovery branch keeps the approved original. Do you want the new wording at all?
4. **Preview.** Preview URL for this machine is `https://app-aa2490d073b44a33.up.railway.app`. It needs a local Postgres (docker compose) seeded with the three review cities. Fine?

## Files written (uncommitted, in /app on main's checkout)

- `ROADMAP.md`: copied from the approved branch, with the dated 2026-12-08 recovery entry added before section 9, status "Awaiting Sam's approval". Approval of the plan is not recorded.
- `RECOVERY_PLAN.md`: this file.
- `BUILD_STATE_AND_ROADMAP_RECONCILIATION_REPORT.md`: previous audit.

## Implementation status (2026-12-09)

Implemented on `recovery/rebaseline-main-from-checkpoint-2` and conditionally approved by Sam as a recovery baseline. Cleanup done: Emergent meta description, dev-server overlay and its dependencies removed. Test results and the two expected failure groups are in AGENT_PROGRESS.md. Not merged, not tagged, not deployed, no pull request, Checkpoint 4 not started.
