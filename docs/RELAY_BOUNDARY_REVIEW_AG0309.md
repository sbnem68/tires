# Relay privacy and referral review — review-only patch

Base: `origin/main` at `d4cfff0`. This is a local code review, not evidence that a hosted deployment uses these changes. No hosted data, mail, booking, migration, or repository push was performed. The goal is an inviting service that finds and confirms tires, then gives the driver an easy, recognizable arrival pass—not an assertion that a public listing can guarantee anonymity.

## Intended handoff

| Stage | Driver experience | Shop experience | Boundary |
|---|---|---|---|
| Search | Compare actual tire set, all-in price, broad area and pictures; choose what to ask about. Stock is not held. | Post accurate offers; own portal shows their data. | Generic marketplace should not deliberately publish the shop's contact details. |
| Check | Ask once; Tires4Today checks with the assigned shop and gives an honest response. | Reply to the set assigned to them; no structured driver name, phone or email field in that request. Free-form driver-supplied vehicle text is not guaranteed anonymous. | Shop reply link is a bearer credential, and must not be forwarded. |
| Quote | See what was confirmed, price, area, and a clear next step. Acceptance is not payment or a booked visit. | Knows the answer was recorded, and can retract a mistaken yes. | App-generated marketplace quote withholds business identity and directions until release. |
| Book and arrive | Receive the shop, directions, time if known, and a Tires4Today Arrival Code; show the pass or say the code at the counter. Pay the shop as agreed. | Gets the set, agreed price, time, vehicle and code, without driver contact details. Counter can recognize the visit. | Release is scoped to the accepted quote and assigned shop; a retracted booking removes the pass. |
| Afterward | A real visit, not a speculative click. | Reconciliation and existing terms govern fee, including the existing $0 own-customer link promise. | The pass is a matching aid, not proof of payment, completion or fee entitlement. |

A shop may independently identify itself to a customer and a driver may share their own contact information. This patch does not attempt to prevent people communicating, nor promise exclusive dealing.

## Findings and this patch

### 1. Free text crossed an API boundary even when the UI hid it — addressed

- `offers.serialize_public_offer` used to return arbitrary `availability_note`; the marketplace city wall and named flyer could render it. A shop could put its name, street or phone there. Public photo JSON also returned raw captions even though `OfferPhotos.jsx` already displayed only the four known angles. Network responses are visible even when a screen hides a field.
- Public offer serialization now returns only exact quick-note choices and canonical photo-angle labels. Unknown fragments are withheld, not regex-redacted and echoed. A note consisting of a known choice plus a custom fragment retains the known choice; custom values remain intact for the shop and the desk. The shop editor explains the distinction, and the driver-card preview uses the same policy. Matching phrases are shop-provided; the system does not independently verify their claims. Stock and time remain subject to confirmation.
- **Trade-off:** useful custom tread/rim details are not publicly shown until a reviewed structured-field design is built. Quick-note labels must be kept in sync with `frontend/src/lib/shopListing.js`; angle labels with `ShopPhotoAngles.jsx`. Do not infer that all displayed strings or photo pixels are safe just because these two fields are restricted.
- Quote JSON previously included a shop's free-text confirmation note and accepted an arbitrary `window_label` set through the desk. The public quote now returns confirmation time/source and only the existing date-and-window label format, never that note. Internal records remain unchanged. Historical quotes do not display the current confirmation for a different shop or assigned offer. The page no longer renders a note even if one is supplied by an older API.
- A superseded quote's delivery helper now applies the same accepted-quote/assigned-shop release guard as the quote page. This is defense in depth: it does not authorize a resend of a superseded quote.

### 2. Arrival handoff and shop expectations — improved

- The booking email asks the driver to say they booked through Tires4Today and give the arrival reference; the existing arrival pass is named as a Tires4Today pass. The shop's notification explains that the reference helps the counter match the visit. No new fee, required app, invented hold or payment is introduced. This wording applies equally to shop-origin and marketplace bookings and does not imply which is billable.
- The shop terms previously said marketplace search exposed the shop name. Marketplace listings actually use the verified-partner area label. The corrected wording also explicitly acknowledges the named share-only shop page and that a photo or direct communication may reveal identity. This is a factual product description, not a change to the financial bargain; have the owner/legal reviewer approve wording before release.

### 3. Old shop link isolation — already implemented, now additionally tested

`routing.assign` clears the previous answer and reply token when shop or assigned offer changes. The regression asks Shop A, reassigns to Shop B, and checks that A's link can neither read nor answer while B's new link works. The existing cross-shop portal authorization and withdrawn-booking tests remain important. Bearer-link secrecy still depends on the holder; a shop can forward its link.

### 4. Images could remain cached after an offer stops being public — improved, not retractable

Public photo responses now use `Cache-Control: no-store` while retaining the content ETag. Subsequent requests must reach the server, which checks offer visibility. **Previously downloaded files, browser caches created by the old one-year immutable policy, screenshots and CDN caches cannot be recalled.** Check any CDN/proxy independently; this change is not retroactive. It does not inspect image pixels. The upload interface already asks shops to frame tires without signs or phone numbers, and image re-encoding strips EXIF. Signs, logos, reflections, documents, unique backgrounds and watermark text in pixels remain visible. Adopt an operational review/report-and-remove process before promising strong blindness; do not claim automated review exists.

## Important unresolved leverage and policy decisions

### A. Named shop flyers and the public sorting oracle — highest priority

`/api/public/cities/{city}/shops/{shop_slug}` and the corresponding page intentionally name the shop and publish its offers for the shop's own customers. `noindex` is a search-engine instruction, **not** access control; anyone with the link can forward it. The flyer and marketplace can expose the same stable offer/photo identifiers, prices and pictures. A person who has or finds the flyer can correlate them to the neutral marketplace card. In addition, both generic offer queries accept an arbitrary `shop` slug that sorts that shop's offers first; comparing results can disclose which card belongs to a guessed shop even without reading the named flyer. Price/image similarity, a rare tire or a small geographic area can also identify a shop.

These are product-design consequences, not problems solved by hiding a label, changing IDs alone, relying on `noindex`, or stripping metadata. This patch **does not remove the shop-owned flyer, the sort, or their $0 economics**: all are existing promises and changing them silently would undermine shop trust. Owner decision required:

1. **Preserve named flyers:** accept that the platform is a managed referral, not a guarantee of source anonymity; publish honest expectations. Remove the public sort oracle as a separate improvement only after replacing/testing the shop-link journey; flyer correlation still remains.
2. **Strongest marketplace separation:** redesign the shop-owned channel so its shared content cannot be correlated with blind marketplace inventory, including non-obvious fingerprints, and review what identity is shown to recipients. This may sacrifice the shop's current named flyer value and still cannot control external communication or photos. Require threat-model and UX review; do not promise perfect anonymity.
3. **Access-controlled shop-owned experience:** requires a real access/recipient model, revocation and a leakage analysis; an unlisted or publicly shared token alone is not identity verification, and forwarded links remain possible.

Before selecting a design, demonstrate it against a fixture with two shops, multiple unique offers/photos, a guessed slug, a direct flyer visitor and a forwarded link. Include attribution and billing tests. Review caching and indexing independently.

### B. Attribution and referral economics

`leads.create` accepts client-provided `source=shop_link` and a shop slug and marks the origin shop-organic. The shop-owned customer is currently $0 when installed at that shop. Because the source is client-controlled, it is not proof that the shop actually originated the customer. Conversely, taking away the $0 promise or treating an uncertain case as a paid referral would be unfair. Decide what evidence is adequate and how disputed/ambiguous traffic is reconciled before changing this. Future design should record provenance separately from billing decisions, preserve shop-owned traffic, avoid collecting unnecessary driver information or using tracking cookies, and make any manual override auditable. This patch changes neither classification nor charges.

### C. Other indirect disclosure

Tire `brand` is free-form and can contain contact details or a shop name; descriptions, unique product combinations, small service areas and images may identify a source. Current broad city/FSA labels narrow but do not anonymize a market with few shops. A brand allowlist alone would suppress legitimate brands and is not reliable moderation; design structured brand entry plus review of legacy values and image content before promising a stronger guarantee. Shop address/phone may also be independently public elsewhere. Ensure any future capture, notification or export is audited at the **server response** boundary, not only in components.

### D. Booking and operations policy

Confirm the owner decisions already recorded for withdrawn visits, cancellations/rebooking, shop visibility into bookings, fee disputes, and provider-accepted-but-not-delivered mail. Retractions cannot recall details already sent by email; operators must contact both parties as required by the existing recovery flow. A reference is not proof that a visit happened. Link holders may forward quote or shop links: audit expiration, rotation and incident handling separately. Avoid making a driver feel their code is a barrier to service if it is forgotten; the counter should have an assisted lookup procedure that does not expose other customers.

## Test and release checklist

1. Apply to a clean checkout at the stated base; rebase/review conflicts manually if `main` has moved. Inspect every diff, especially `TermsPage` and public note suppression, with business/legal owner.
2. Run the backend suite on an isolated UTF-8 PostgreSQL database after local migrations and the review-city seed; run frontend suite, production build and agent-log check. No migration is added by this patch. Prior `0027`/`0028` hosted backup, migration and release approvals remain separate and must not be inferred from this review.
3. In a safe staging environment, with explicit approval and consenting test accounts, walk: blind search → ask → shop yes → quote → accept → book → pass → counter; repeat with shop gone, answer retraction, booked withdrawal, reassign A to B, old links, shop-origin flyer, and a missing/incorrect code. Inspect actual JSON and all outbound messages, not only rendered labels; verify marketplace shows no raw free-form note/caption and shop portal retains them.
4. Test real photos containing signs and known private phrases; review manual moderation expectations. Test direct flyer and guessed `shop` parameter against the owner-approved policy. Test Toronto and UTC browser zones for the appointment. Check email provider acceptance separately from mailbox delivery.
5. Review cached and indexed historical material, monitor incidents and disputes with minimal data, and provide a counter fallback. Only then approve a release and prove the deployed version; local tests do not prove hosted privacy, delivery, conversions, or legal sufficiency.
