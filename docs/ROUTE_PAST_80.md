# Route to more than 80% complete in every area

Written 2026-12-30 (Toronto), `main` at `83dcca5`. Planning only. Starting scores are the judgement
scores in [GO_TO_MARKET_READINESS.md](GO_TO_MARKET_READINESS.md); gains are estimates, not
measurements. A gain counts when its "done when" passes on a hosted system.

## The one thing to know

Code alone cannot take every area past 80%. Production, demand and operations need accounts, a real
shop and real customers. Legal needs an accountant and counsel.

| Area (weight) | Report | Now | Code and writing only | With owner and outside steps |
|---|---|---|---|---|
| Core product (25) | 90 | 90 | 90 | 90 |
| Shop supply (15) | 80 | 80 | 90 | 90 |
| Fulfilment (10) | 70 | 70 | 95 | 95 |
| Production (15) | 45 | 45 | 55 | 85 |
| Measurement (15) | 45 | 70 | 90 | 90 |
| Demand (10) | 20 | 20 | 45 | 85 |
| Legal (5) | 45 | 45 | 68 | 90 |
| Operations (5) | 40 | 40 | 45 | 90 |
| **Weighted total** | **60** | **64** | **77** | **89** |

"Now" differs from the report only for measurement: channel report, tracked links and QR codes merged
in #179.

## Work by area

Fulfilment (F1-F4) and production (P0-P7) are in
[FULFILMENT_AND_PRODUCTION_PLAN.md](FULFILMENT_AND_PRODUCTION_PLAN.md) and are not repeated here.

| ID | Work | Who | Done when |
|---|---|---|---|
| B1 | Shop enters one price for several sizes, or pastes a list, with a preview before publishing. An operator CSV import already exists | Agent | A shop publishes 30 sizes in one sitting |
| B2 | Private shop link: replace and revoke, with a record of who did it | Agent; owner sets the identity check | An old link stops working and the new one arrives |
| E1 | Record channel spend; show cost per install in the channel report | Agent | Spend and one recorded install give the right figure |
| E2 | Write down and test one first-touch channel definition | Agent | Two reports agree on the same leads |
| F-a | Kijiji ad, ten local posts, one-page shop handout with tracked link and QR | Agent drafts; owner approves | Files are in `docs/marketing/` |
| F-b | Facebook Page, Google Business Profile, counter handout, one ad | Owner | One real request arrives with its channel recorded |
| G1 | Owner-only erase of a driver's personal data. The Privacy page offers deletion and no tool does it | Agent | Contact fields are gone, money records remain, the action is logged |
| G2 | Owner-only tax verification action, and Privacy/Terms checked against what is actually stored | Agent | Pages match the data model |
| G3 | Tax confirmation; consent (CASL), STOP and alias answers; photo signage policy | Owner, accountant, counsel | Written answers recorded in `LAUNCH_DECISIONS.md` |
| H1 | Confirm `sam@tires4today.com` receives mail; create the named owner account | Owner | A reply and a sign-in both arrive |
| H2 | One signed shop, then one booking, install and fee on the live site | Owner with agent support | The fee appears on the shop's receipt |

## Best route

1. **Protect real people (code, no decisions needed):** F1 reliable email retry, P0 open-a-city control,
   G1 data erase.
2. **Start the slow outside items now:** accountant and counsel (G3), mailbox and owner account (H1),
   first shop conversation (H2). These set the calendar, not the code.
3. **Make spend judgeable and onboarding quick:** E1, E2, B1, F-a.
4. **Protect the booking:** F2 reminder (needs approval to email drivers), F3 chasing, F4, B2, G2.
5. **Production setup session:** P1-P7 with the owner, then switch over.
6. **Prove it, then spend:** H2 on the live site, then F-b. No paid ad and no indexing before H2 passes.

F1, P0 and G1 are built (AG-0333). `sam@tires4today.com` received an outside test on 2026-12-30;
its SPF record still needs `include:_spf.google.com` and Google DKIM before it sends reliably.

## Decisions still open

- May the app email drivers a reminder, with what wording and reply address?
- Paid database plan that does not pause?
- Are 90 minutes and 4 business hours the right chase marks?
- Who is the first shop, and who answers the desk?
