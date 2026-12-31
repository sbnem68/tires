# The demand and marketing register

**What this file is for.** One place where every demand and lead-generation method this project has
considered is written down: what it is, who owns it, what it costs, what would prove it worked, and
whether it is running, planned, refused or waiting on a decision. Demand work is logged here rather than
remembered, for the same reason every other slice is logged in `AGENT_LOG.md`: so no agent re-argues a
settled question and no method is quietly promoted as if it had been proven.

**How to use it.**

- Read this before proposing or starting any demand, marketing, outreach or acquisition work.
- Add a row when a method is first proposed, and update its status in place; the register is a living
  table, unlike `AGENT_LOG.md`, which is append-only.
- A method marked `refused` says why. Do not re-propose it without new evidence and a named decision.
- **Nothing in this file is a result.** Every status below is `planned`, `waiting` or `refused`. No
  campaign has been executed from this register, and a method only moves to `live` when there is a
  recorded install or enrolment behind it, with the date and the count.

**Guardrails that bind every row here** (`docs/INSTALL_GROWTH_PLAN.md` section 2,
`docs/SHOP_VALUE_MAP.md` section 5, `AGENTS.md` Non-negotiables):

- Cash cost per install under **$20**, ideally under **$15**. The fee is the shop's own recorded term
  (model defaults: $35 per set, $20 per pair).
- **No paid ads** in a location until organic has produced at least one install there.
- **No analytics, tracking, cookies or session recording, ever.** Measurement comes from attribution
  fields already stored on a lead, and from recorded installs — not from pixels.
- **No marketing email without express opt-in.** Transactional consent never authorises marketing, and a
  third party's customer list is not our consent. See `backend/audience.py` guarantee 1.
- No number, testimonial or statistic in any creative that the code or the seed cannot support.

**Status legend**

| Status | Means |
|---|---|
| `live` | Running, with a recorded result (date and count named) |
| `planned` | Specified and buildable; not started |
| `building` | In progress in a named slice |
| `waiting` | Blocked on a decision, a credential or an outside party |
| `refused` | Considered and rejected, with the reason recorded |

---

## The register

| ID | Method | Channel | Owner | Cost model | Status | Proves itself by |
|---|---|---|---|---|---|---|
| D-001 | Kijiji classified line, one per service per market, renewed every 31 days | Kijiji | Agent drafts, owner approves | Paid listing; must produce an install every two months | `planned` | Installs with `source=kijiji` |
| D-002 | Facebook Page and local group posts, physical tire/rim item listings | Facebook | Owner | Organic time only | `planned` | Installs with `source=facebook` |
| D-003 | Google Business Profile | Google | Owner | Free | `planned` | Installs with `source=google` |
| D-004 | Tracked link on the website and in email we control | Web | Agent | Free | `planned` | Installs with `source=web` |
| D-005 | Printed counter handout and QR card carrying a tracked link | QR | Agent drafts, owner approves | Print only | `planned` | Installs with `source=qr` |
| D-006 | Facebook Marketplace as a *service* listing | Facebook | — | — | `refused` | — |
| D-007 | Any paid social spend in a location with no organic install yet | Facebook | — | — | `refused` | — |
| D-008 | Email to a shop's customer list that the shop hands over | Email | — | — | `refused` | — |
| D-009 | Analytics, pixels, cookies or session recording as a measurement route | — | — | — | `refused` | — |
| D-010 | **Counter enrolment:** the shop hands a loyalty card at the moment of sale | Counter | Agent builds, shop runs | The card; no media | `planned` | Enrolments per shop per week |
| D-011 | **Member-to-friend referral:** a member's rotating code brings a new driver | Referral | Agent builds, member shares | The reward, capped at 40% of the shop's fee | `planned` | Installs with `attr_source=loyalty` plus a referring member |
| D-012 | **Shop-sent customer invitation:** the shop invites its own list in its own voice, using our card and copy | Email / counter | Shop sends, we supply the kit | Zero media | `waiting` on D2 (CASL) | Enrolments arriving with the shop's campaign tag |

---

## The entries

### D-001 — Kijiji classified line

- **What it is:** one paid classified listing per service per Kijiji market, renewed every 31 days,
  landing on the city page with `source=kijiji` and a month-stamped campaign
  (`backend/links.py`, `tracked_link`).
- **Cost model:** the listing fee, with a rule that it must produce at least one install every two
  months to justify itself (`docs/INSTALL_GROWTH_PLAN.md` section 2).
- **Status:** `planned`. Not purchased, not posted.
- **Why it is in the register:** it is the only paid channel the unit economics currently permit, and it
  is the first one to judge once a shop is live.

### D-002 — Facebook Page and local group posts

- **What it is:** a Page, posts in local groups, and physical tire/rim item listings. Deliberately *not*
  a service listing on Marketplace.
- **Status:** `planned`. Owner-led.
- **Refused relative:** D-006.

### D-003 — Google Business Profile

- **What it is:** the free business profile, pointing at the city page with `source=google`.
- **Status:** `planned`, owner-led.

### D-004 — Tracked web link

- **What it is:** the tracked link on a site or in mail we already control, `source=web`.
- **Status:** `planned`. The mechanism exists (`backend/links.py`); nothing is published.

### D-005 — Printed counter handout and QR card

- **What it is:** the printable handout in `docs/ROUTE_PAST_80.md` item F-a, carrying a tracked link
  and a QR (`links.py` composes both from the same values).
- **Status:** `planned`; drafts belong in `docs/marketing/` once written.
- **Relationship to this programme:** D-010 is the loyalty version of the same counter moment. They
  should share a design so a shop is not handed two competing cards.

### D-006 — Facebook Marketplace as a service listing

- **Refused.** Meta's commerce policy prohibits promoting services on Marketplace, and its services
  policy names automotive services explicitly (`docs/INSTALL_GROWTH_PLAN.md`). The Facebook route is a
  Page, local groups, physical item listings and Ads Manager — never a "tire installation" post.

### D-007 — Paid social spend in a location with no organic install

- **Refused**, as a standing rule rather than a one-off judgement: no Facebook Ads spend until organic
  has produced at least one install in that location. At a $35–$45 fee, an ad budget that costs more
  than the fee to produce one install loses money at the platform level even when the shop is delighted.

### D-008 — Emailing a shop's customer list that the shop hands over

- **Refused.** Under CASL the consent that matters is the recipient's, given to the sender; a shop's
  list is the shop's business relationship, not our consent to mail those people. It would also make us
  the sender of unsolicited commercial mail from the domain the whole business sends from, which risks
  deliverability on every other message including the transactional ones a booking depends on.
- **The permitted alternative** is D-012: the shop sends in its own voice, we supply the card and the
  copy, and consent is captured from the client at the tap. Recorded as decision D2 in
  `docs/LOYALTY_AND_REFERRAL_PROGRAM_PLAN.md` section 6.

### D-009 — Tracking, pixels, cookies or session recording

- **Refused** at the level of the repository's non-negotiables, not case by case. Measurement comes from
  the attribution already stored on a lead and from recorded installs. Any proposal that needs a pixel to
  prove itself has to prove itself another way.

### D-010 — Counter enrolment

- **What it is:** the shop hands a loyalty card at the moment of sale; the card carries a shop-scoped
  enrolment code and a QR. The client taps, becomes a member, and gets a permanent wallet link. Built as
  slice L2 of the loyalty plan.
- **Why it is a demand method and not just a feature:** it is the only route in this register that
  reaches a person who has already bought tires, at the moment they are standing in a tire shop, without
  paying for the introduction.
- **Cost model:** the printed card. No media spend, no operator minutes per enrolment beyond the handover.
- **Proves itself by:** enrolments per shop per week, and the share of those that produce a request
  inside the code window.
- **Status:** `planned`. Nothing built, nothing printed.

### D-011 — Member-to-friend referral

- **What it is:** each member's rotating code resolves to that shop's live fresh offer, so a friend who
  taps it lands on the referring shop with a price the shop is currently standing behind. Attribution
  ends at a recorded install, never at a click.
- **Cost model:** the reward, capped at 40% of the shop's own recorded referral fee and split between
  the friend and the member — $7 + $7 on a default $35 set, $4 + $4 on a default $20 pair. The
  arithmetic and the cap are in `docs/LOYALTY_AND_REFERRAL_PROGRAM_PLAN.md` section 4.1.
- **Why it survives the guardrail:** the cost is paid from the fee on a genuinely new customer, not from
  media, so it is the only acquisition route in this register whose cost per install can approach zero.
- **Proves itself by:** installs carrying `attr_source=loyalty` and a referring member, counted against
  reward paid.
- **Status:** `planned`. Waiting on decision D1 (how a member's own return purchase is billed) and D3
  (the reward cap) before the money path is built; the attribution half can be built first.

### D-012 — Shop-sent customer invitation

- **What it is:** the shop invites its own customers in its own voice — its email system, its counter
  conversation, its social page — using a card, a QR and one paragraph of copy we supply. Consent is
  captured from the client at the tap, with explicit text and a timestamp.
- **Why this shape:** it delivers the onboarding benefit Sam described ("we can reach your current
  clients with rewards") without us becoming the sender of mail those people never asked us for. See
  D-008 for what was refused and why.
- **Cost model:** zero media. Our cost is the kit and the page.
- **Proves itself by:** enrolments whose arrival carries the shop's campaign tag.
- **Status:** `waiting` on decision D2 (CASL) and counsel sign-off, which is already an open item at
  `docs/ROUTE_PAST_80.md` G3. No shop-facing copy may promise this until D2 is answered — the promise
  rule in `docs/SHOP_VALUE_MAP.md` section 5 applies.

---

## Change log

| Date | Change | By |
|---|---|---|
| 2026-12-31 | Register created. D-001 to D-009 recorded from `docs/INSTALL_GROWTH_PLAN.md`, `docs/ROUTE_PAST_80.md` and `backend/links.py`; D-010 to D-012 added with the loyalty and referral programme plan. No method has been executed | AG-0335 |
