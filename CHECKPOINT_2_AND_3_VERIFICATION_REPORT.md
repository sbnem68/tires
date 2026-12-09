# Checkpoint 2 and 3 Verification Report

Date: 2026-12-09. Not committed, not pushed. Evidence: the test runs recorded in AGENT_PROGRESS.md (local Postgres 16, `APP_ENV=staging`) on the recovery tree, which is byte-identical to main (tree `d0e8dbc`).

1. **Main HEAD after the recovery merge:** `db315c0f91128bbc4c856f877cd202244ffa3267`, squash merge of PR #7. Main's tree equals the recovery branch tree. A history-only merge commit (`065ed1a`, `-s ours`, no content from old main) was added to the recovery branch first so PR #7 had no conflicts. Previous main is preserved at `backup/main-before-rebaseline-20261208` (`d49df04`).
2. **Approved Checkpoint 2 baseline on main:** yes. Main now contains the CP2 branch lineage (`c05f0c7`) plus the recovery commits. Sam's approval of Checkpoint 2 itself is not recorded in any tag.
3. **PostHog, Emergent, emergent-main.js removed:** yes. `index.html` has no PostHog, no `emergent-main.js` and no Emergent meta description. The dev overlay, its switches, and the `@emergentbase/overlay` and `@emergentbase/visual-edits` packages are gone from `craco.config.js`, `package.json` and `yarn.lock`. A unit test guards this. Browser run: no PostHog or Emergent requests, zero non-API writes, only font hosts contacted.
4. **Strict city precedence works:** yes (URL city, then saved progress, then none; URL applies once per session; a URL city replacing a saved city returns to Step 1). Covered by the frontend unit tests and the 54 of 54 browser suite at 390x844 and 1440x900.
5. **Checkpoint 3 matches approved scope:** yes. Step 3 has tire size, tire type, current tire condition, optional make, model, year and trim, and the Wheel-Size embed. TireShopper is not used.
6. **Exact Wheel-Size embed implemented:** yes. `h3` link, `#ws-widget-1e474a`, script `//services.wheel-size.com/code/ws-widget.js`, `WheelSizeWidgets.create('#ws-widget-1e474a', {uuid:'1e474a81e41347ceb320b2556ee93ba9', type:'finder-v2', width:'100%'})`. The script is injected once by `WheelSizeWidget.jsx`.
7. **Manual tire-size entry works:** yes. It is always visible, validates, saves, edits and survives refresh, and works if the widget script fails (unit test and `checkpoint3_browser.py`).
8. **Widget requires domain authorization:** yes. The widget and its iframe load but show "Domain Not Authorized" for `localhost`. This is a Wheel-Size authorization issue, not a code failure. Selection capture is not implemented: Wheel-Size selection events are undocumented.
9. **No lead is created:** confirmed (no lead route or client function; lead counts 0 before and after in the browser suite).
10. **No server write occurs:** confirmed. Browser requests are GET only and no typed value is transmitted. The only write routes are `/api/admin/offers/*`, which reject unauthenticated requests (amended no-writes test).
11. **No appointment promised:** confirmed. Offer cards have no request button, no availability note and no "we'll text you" copy, and are not wired into the wizard.
12. **No fake inventory:** confirmed. No offer or shop seed data, no ABC Auto, no Hamilton code. `/api/public/offers` returns an empty list.
13. **No deployment occurred:** confirmed. Railway was not modified. The Railway project has no services. Merging to main triggers a deploy only if something outside this project is wired to the repository; I did not check or change that.
14. **No Checkpoint 4 work started:** confirmed. Step 4 is unused.
15. **Prerequisites before Checkpoint 4:**
    - Sam's approval of Checkpoints 2 and 3 as merged.
    - Wheel-Size domain authorization for the preview and production domains (needed to test the widget; not blocking the manual flow).
    - The Checkpoint 4 spec: priority, budget and urgency fields, copy, and validation.
    - A decision on where Step 4 sits in the "of 6" progress count.
    - A decision on whether the old branches, including `checkpoint-offers-hardening` and `hamilton-demo-offers`, are archived.
16. **Questions requiring Sam's approval:**
    - Do you approve Checkpoints 2 and 3 as complete, and may they be tagged?
    - Which domains will you authorize with Wheel-Size?
    - When may the recovery branch and the old feature branches be archived? Nothing was deleted.
    - Should the 13 and 9 by-design test failures be split into seed-mode suites before launch?
    - Is the new meta description acceptable?
    - Do you approve starting Checkpoint 4?

Test results: frontend 45 of 45; backend 68 pass and 13 fail on the three-city seed (by design) and 72 pass and 9 fail on the full seed (by design); migration upgrade, downgrade and upgrade clean with a single head, `0003_active_offer_unique_index`; seed rerun creates no duplicates; browser 54 of 54 at both sizes; production build compiles.
