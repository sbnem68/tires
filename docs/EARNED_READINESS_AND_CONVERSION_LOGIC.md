# Earned readiness and the conversion logic

Written 2026-12-31 against `main` at `c161ab5`. Planning only: nothing here is built, and no number
below is estimated unless it says so and names its assumption.

## 1. The instrument problem

`docs/GO_TO_MARKET_READINESS.md` scores the project at 60 of 100 in its December report, and 64 now, as a
weighted average of eight judged dimensions. That number cannot answer the question the owner actually asks - *is this able to take calls
on Monday* - for two reasons.

The first is that a weighted average hides a zero. An average of 60 is consistent with almost anything,
including a chain in which the first step cannot happen, because a low score in one dimension is
arithmetic that another dimension's high score can offset.

The second is that a judged average is not derived from anything a machine can re-run. It changes when a
person's opinion changes, and the repository already carries a better instrument next to it: per-shop
automation rungs computed from database history, in `backend/agent_ops.py:89`. That ladder is not judged;
it is calculated, and its own `next_rung_requires` names exactly what is missing (`agent_ops.py:140-165`).

So readiness is treated here the way the code already treats it for a shop: an **earned rung, proved by
predicates**, where a manual task is not a blocker in the score but a statement about which predicate is
false and what single fact would make it true. What a human must do becomes a *requirement in the logic*,
not a caveat in the score.

## 2. What already exists, and what it proves

Nothing below needs inventing. Each row is a predicate the repository can already evaluate.

| Instrument | Where | What it proves |
|---|---|---|
| Shop earned readiness, rungs 0-3 | `backend/agent_ops.py:89` | A shop is active, addressed, reachable by email, has daily capacity and holds a fresh active offer before it can be rung above 0; rung 2 and 3 need real ask/answer history and an install |
| Freshness and expiry | `backend/offers.py:292-340` | A price is fresh for 7 days; a confirmation pushes expiry to `max(week_end, now + 7 days)` |
| Missed demand, two counts | `backend/missed_demand.py` | Which asked sizes have no live price a driver could see, kept separate from requests lost for other reasons |
| Response clock and per-shop answers | `backend/shop_clock.py`, AG-0348 | Whether a shop answered inside 90 desk minutes, and its median and share-in-mark |
| Arrival attribution | AG-0346 | Which page a request arrived on, so a source can be told apart from none |
| Delivery health | `/api/health`, `agent_ops._email_health` | Whether the deployment can actually send mail |
| Desk briefing | `agent_ops.briefing` | Today's work, delivery health, applications, supply gaps and safety rails in one read |

## 3. The system ladder

The per-shop ladder answers "can this shop be automated". It does not answer "can this business take a
request". These rungs do, and every predicate is one of the instruments above. The rung a system is on is
the **lowest** rung whose predicates all hold - never an average, because a business cannot half-accept a
request.

| Rung | Name | Predicates, all machine-checkable | External input this needs, if any |
|---|---|---|---|
| R0 | Nothing live | No non-demo shop passes `shop_readiness` base gate | none |
| R1 | A price exists | At least one non-demo shop is `active`, addressed, has capacity and holds a fresh active offer | a shop to say yes and give one price |
| R2 | A request can be served | R1, plus the city is live and indexable, plus `missed_demand` shows the asked size priced | site indexing on; a city opened |
| R3 | A request can be answered without a person | R2, plus mail delivers, plus the scheduled clocks fire often enough that the 90-desk-minute chase and the day-before reminder are real | working mail transport; a clock that runs |
| R4 | Conversion sustains itself | R3, plus at least three shops at rung 2 or above, plus sourced requests producing installs | demand work, one channel at a time |

**Where it stands on 2026-12-31, from measured facts.** R0. Every real shop fails the base gate because
none holds a fresh active offer (339 real shops still onboarding and 6 inactive, none of them holding a
price), so `shop_readiness` returns rung 0 for all of them by construction. No city is indexable, so R2 fails independently. That is not a judgement;
it is what the predicates return.

The useful part is what each rung asks for. R0 to R1 is one shop, one price, and it is the only rung whose
external input is a conversation rather than an account or a decision. R1 to R2 needs indexing and a city
opened - owner actions, both reversible. R2 to R3 needs mail and a clock, and the clock is measurably
broken: the scheduled workflows fire about three times a day, not on their declared intervals (AG-0351).

## 4. Why the chain is multiplicative

Installs are not the sum of the areas. They are a product:

```
installs = requests × coverage × answered_in_time × accepted × arrived
```

where `coverage` is the share of asked sizes that have a live price a driver could accept. Every term is a
probability in [0,1], so if any term is zero the output is zero regardless of how good the others are. A
system at R0 has `coverage = 0`, and therefore zero installs, at any score out of 100.

This is the whole argument for gauging readiness by the lowest failing predicate rather than by an average:
the average can rise while the output stays at zero, and it did. The scorecard reads 60 in the December report, 64 now, and 77 if every remaining code and writing item
landed - while real installs stayed at zero, which is entirely consistent with the chain and entirely
invisible to the average.

## 5. Back test

Each prediction below was formed from the model and then checked against something already recorded. A
prediction that failed would falsify the model; two of these discriminate between the chain and the average.

| # | Prediction from the model | Observed | Verdict |
|---|---|---|---|
| B1 | With zero fresh non-demo offers, `shop_readiness` returns rung 0 for every real shop | 0 real prices across 339 real shops; the base gate requires `fresh_offers > 0` (`agent_ops.py:130`) | **Pass** by construction |
| B2 | With `coverage = 0`, no real request can be matched, so real installs are zero | 3 installs exist and every one is at a demo shop; two are mis-flagged real (AG-0342) | **Pass** |
| B3 | With no city indexable, no organic arrival is attributable | 0 of 45 cities indexable; the plan records zero requests carrying any source | **Pass** |
| B4 | A weighted average predicts output poorly; the chain predicts zero | score 60, output zero | **Chain passes, average fails** |
| B5 | A demo price confirmed 2026-12-30 23:39 UTC stops showing 7 days later | 44 demo offers, 36 active, last confirmed 2026-12-30 23:39 UTC | **Open** - falsifiable after 2027-01-06 23:40 UTC, when the count should be zero |

B4 is the one that matters: the two instruments disagree, the observed output sides with the chain, and the
chain is the one that names what to do next.

## 6. Forward test

The forward test asks which lever moves installs, not how big the business is. Because the chain is a
product, the answer is arithmetic rather than speculation: the elasticity of installs to any single term is
exactly 1, so a 10% improvement in coverage is a 10% improvement in installs, and the same is true of
answered-in-time, acceptance and arrival. What differs between levers is **which ones are near zero**, and
that is where the return is.

One worked example, with every parameter named so it can be replaced rather than believed. These are
illustrative assumptions, not measurements:

```
requests   = 40 a week in one city      (assumed; not measured anywhere in this repository)
coverage   = 0.25                       (4 of the top sizes priced by one shop)
answered   = 0.80                       (inside the 90 desk-minute mark)
accepted   = 0.50                       (driver takes the offer)
arrived    = 0.80                       (booked visit becomes an install)
installs   = 40 × 0.25 × 0.80 × 0.50 × 0.80 = 3.2 a week
```

Three consequences follow without needing the assumption to be right:

1. **Coverage is the first lever, and today it is zero.** At `coverage = 0` the example yields 0 installs
   whatever else is true, so every other improvement is unobservable until one real price exists.
2. **The ceiling is set by the weakest term, not the average.** Raising `answered` from 0.80 to 0.90 gains
   12.5% of installs; raising `coverage` from 0.25 to 0.50 gains 100%, because coverage is the term
   furthest from its ceiling.
3. **The demo deadline is a dated prediction.** If the 36 active demo offers are not reconfirmed, the
   public site's visible price count goes to zero on 2027-01-06 23:40 UTC (B5). After that date, any claim
   that the site shows prices is false, and the check is a single public search.

## 7. The five numbers worth watching

"Eyeballs on conversion" is a measurement problem, not an attention problem: the numbers that decide
conversion already exist, and only some of them are read. These five, in this order, are the whole watch
list. Each names where it comes from, so none of them is a new dashboard to build.

| # | Number | Source | Why this one |
|---|---|---|---|
| 1 | Real fresh offers (non-demo, active, fresh, gate-passing) | `shop_readiness`, `offers.is_fresh` | The current zero. While it is zero, nothing else can move and no other number means anything |
| 2 | Share of asked sizes with a live price, per city | `missed_demand.report` | Coverage, the term with the most headroom once #1 is non-zero |
| 3 | Each shop's answer rate inside the desk clock | AG-0348 response record | The chase lever; with one or two shops a city, silence kills the request outright |
| 4 | Requests carrying a source | AG-0346 arrival attribution | Tells real demand from none, and whether a channel earns its place |
| 5 | Installs with a fee recorded, non-demo only | AG-0346 fix to the channel report | The only revenue truth; demo installs are excluded by design |

**The caveat that makes or breaks this list.** A number nobody refreshes is not watched. The scheduled
workflows that would surface these fire about three times a day (AG-0351), so the honest statement is that
these five are readable on demand and not reliably pushed. Until a clock runs on a schedule worth trusting,
watching them means asking for them.

## 8. Gaps in the logic, in the order they should be closed

1. **Nothing computes the system rung - closed by AG-0353.** The per-shop ladder existed; the
   business-level one did not. It is now `agent_ops.system_readiness`, read through
   `GET /api/admin/agent/system-readiness`: a read-only composition over the shop gates, `offers.is_fresh`,
   `public_api.is_indexable`, `_email_health` and the per-shop ladder. Two things it does that this document
   only described: an unproved predicate is returned as `unknown` and blocks its rung rather than passing by
   default, and when no shop can price it names the shop missing the fewest gates, because that is the one
   conversation that moves the answer. The answer rate inside the desk clock is still reported as
   unavailable rather than approximated, since pairing each ask with its answer across
   `shop_clock.desk_minutes` is its own slice.
2. **No predicate watches the scheduler - closed by AG-0355.** AG-0351 could only measure the cadence by
   hand from run history. Now `scheduler_runs` records one row per scheduled call at the moment the
   credential authenticates, and `scheduler_clock.health` answers the predicate from the gaps: the standard
   is 90 minutes, taken from `shop_clock`'s own chase mark rather than chosen for looks, because a clock
   that sleeps longer than that cannot start the chase inside the mark it exists to keep. The readout now
   reports `clocks` beside the rung, and the predicate is `true` or `false` instead of `unknown`. The
   finding it was built to expose is unchanged and now standing rather than remembered: about three
   firings a day, which fails the mark.
3. **The fee has three sources of truth.** `backend/intake.py` defaults to 3500 and 2000 cents while
   `docs/INSTALL_GROWTH_PLAN.md` and `docs/GO_TO_MARKET_READINESS.md` carry $45 and $22.50. A quote said on
   a call cannot be checked against the code that bills it. One constant, and documents checked against it.
4. **Mail reachability is recorded, not probed.** The reply address publishing a null MX was measured on
   2026-12-26 and may have changed; the predicate is a DNS lookup plus a round trip, and it should be
   re-run rather than remembered.
5. **`missed_demand` is built and not on any clock.** The coverage number in row 2 above is already
   computed on request; nothing schedules it, so a supply gap can persist unseen.

## 9. What this model cannot say

It cannot say whether a driver will accept a price, whether a shop will answer, or how much demand a city
has - those are the five parameters in the chain, and the repository measures none of them yet, which is
why section 6 uses named assumptions. It cannot price a decision: the fee choice is a value judgement, not
a predicate. And it cannot substitute for the first shop: every rung above R0 is downstream of one
conversation, and no instrument in this repository shortens it.
