import React, { act } from "react";
import { createRoot } from "react-dom/client";
import OffersResults from "@/components/site/OffersResults";
import { fetchPublicOffers } from "@/lib/offersApi";
import { freshnessLine, offerFullTitle, offerTitle } from "@/lib/offers";

jest.mock("@/lib/offersApi", () => ({ fetchPublicOffers: jest.fn() }));
jest.mock("axios", () => ({ __esModule: true, default: { get: jest.fn(), post: jest.fn() } }));
import axios from "axios";

const setForm = (pkg) => ({
  id: "1", package_type: pkg, package_label: pkg === "pair" ? "Pair" : "Set of 4", brand: "Goodyear",
  brand_tier: "well_known", condition: "new", tire_size: "205/55R16", price_all_in_cents: 57000,
  includes: [`${pkg === "pair" ? 2 : 4} tires`, "Mounting", "Balancing", "Disposal", "Taxes"],
  shop_name: "ABC Auto", city_name: "Ottawa", availability_note: "Same-day or next-day appointment available",  // shop-provided; the card must not show it
});

const render = async (props) => {
  const container = document.createElement("div");
  document.body.appendChild(container);
  const root = createRoot(container);
  await act(async () => { root.render(<OffersResults onBack={() => {}} city="ottawa" tireSize="205/55R16" {...props} />); });
  return container;
};

afterEach(() => jest.clearAllMocks());

test("title matches the spec format", () => {
  expect(offerTitle(setForm("set_of_4"))).toBe("Set of 4 — Goodyear 205/55R16");
  expect(offerFullTitle(setForm("set_of_4"))).toBe("Set of 4 — Goodyear 205/55R16 — $570 all-in");
});

test("buy_4_tires renders a set card with includes and no request button", async () => {
  fetchPublicOffers.mockResolvedValue([setForm("set_of_4")]);
  const c = await render({ need: "buy_4_tires" });
  expect(fetchPublicOffers.mock.calls.some(([args]) => args.need === "buy_4_tires")).toBe(true);
  expect(c.querySelector('[data-testid="offer-title"]').textContent).toBe("Set of 4 — Goodyear 205/55R16");
  expect(c.querySelector('[data-testid="offer-includes"]').textContent).toContain("4 tires");
  expect(c.querySelector('[data-testid="offer-shop"]').textContent).toContain("ABC Auto");
  expect(c.querySelector('[data-testid="offer-request"]')).toBeNull();
});

test("offers read as available, and availability is confirmed after the ask", async () => {
  fetchPublicOffers.mockResolvedValue([setForm("set_of_4"), { ...setForm("set_of_4"), id: "2", price_all_in_cents: 61000 }]);
  const c = await render({ need: "buy_4_tires" });
  // One decisive match, with the backup folded away rather than a wall of near-identical cards.
  const count = c.querySelector('[data-testid="results-count"]').textContent;
  expect(count).toContain("Top match ready to confirm");
  expect(count).toContain("(+ 1 other local option available)");
  const note = c.querySelector('[data-testid="results-availability"]').textContent;
  expect(note).toContain("posted offers, not locked stock");
  expect(note).toContain("confirm availability with the partner shop when you ask");
  // The identity promise is stated where the driver decides, not buried after the request.
  expect(note).toContain("shop name, street address, and phone unlock with your Arrival Code once booked");
  // Nothing in the card claims the stock or the price are locked.
  expect(c.querySelector('[data-testid="results-list"]').textContent).not.toMatch(/confirmed offer|reserved|in stock/i);
});

test("shows an honest empty state when no available offer exists", async () => {
  fetchPublicOffers.mockResolvedValue([]);
  const c = await render({ need: "buy_2_tires" });
  const empty = c.querySelector('[data-testid="results-empty"]').textContent;
  expect(empty).toContain("No exact match for 205/55R16 right now.");
  expect(empty).toContain("Nothing has been sent yet.");
  expect(empty).not.toMatch(/text you|in stock/i);
  expect(c.querySelector('[data-testid="offer-card"]')).toBeNull();  // no fake offers, no nearby sizes
});

test("shows an error when the lookup fails", async () => {
  fetchPublicOffers.mockRejectedValue(new Error("x"));
  const c = await render({ need: "buy_2_tires" });
  expect(c.querySelector('[data-testid="results-error"]')).not.toBeNull();
});

test("unsure and winter needs fetch nothing and show no offers", async () => {
  const c = await render({ need: "unsure" });
  expect(fetchPublicOffers).not.toHaveBeenCalled();
  expect(c.querySelector('[data-testid="results-review-needed"]').textContent)
    .toContain("Nothing has been sent");
  expect(c.querySelector('[data-testid="results-error"]')).toBeNull();
  expect(c.querySelector('[data-testid="results-empty"]')).toBeNull();
  expect(c.querySelector('[data-testid="offer-card"]')).toBeNull();
});

test("every card shows the installation city and the shop link param is forwarded", async () => {
  fetchPublicOffers.mockResolvedValue([setForm("pair")]);
  const c = await render({ need: "buy_2_tires", shop: "abc-auto" });
  expect(fetchPublicOffers).toHaveBeenCalledWith(expect.objectContaining({ shop: "abc-auto" }));
  expect(c.querySelector('[data-testid="offer-city"]').textContent).toContain("Installed in Ottawa");
});

test("shows a known partner area without repeating one already in the shop label", async () => {
  fetchPublicOffers.mockResolvedValue([{ ...setForm("set_of_4"), partner_area: "Ottawa · Kanata (K2K)" }]);
  const c = await render({ need: "buy_4_tires" });
  expect(c.querySelector('[data-testid="offer-area"]').textContent).toContain("Ottawa · Kanata (K2K)");
});

test("does not repeat or invent a partner area", async () => {
  fetchPublicOffers.mockResolvedValue([{ ...setForm("set_of_4"), shop_name: "Verified Partner · Ottawa (K1G)", partner_area: "Ottawa (K1G)", shop_identity_hidden: true }]);
  const c = await render({ need: "buy_4_tires" });
  expect(c.querySelector('[data-testid="offer-area"]')).toBeNull();
});

test("the availability line reads as English for every package sold", async () => {
  // Before this, a four-tire result read "We verify this a set of four is still available" - the
  // sentence supplies its own article, so the noun it interpolates must not carry one.
  fetchPublicOffers.mockResolvedValue([
    { ...setForm("set_of_4"), shop_identity_hidden: true, shop_name: "Verified Partner · Ottawa (K1G)" },
  ]);
  const set = await render({ need: "buy_4_tires", onRequestOffer: () => {} });
  const setNote = set.querySelector('[data-testid="offer-ask-note"]').textContent;
  expect(setNote).toBe("We verify this set of four is still available — shop name & address follow when booked.");

  fetchPublicOffers.mockResolvedValue([
    { ...setForm("pair"), shop_identity_hidden: true, shop_name: "Verified Partner · Ottawa (K1G)" },
  ]);
  const pair = await render({ need: "buy_2_tires", onRequestOffer: () => {} });
  const pairNote = pair.querySelector('[data-testid="offer-ask-note"]').textContent;
  expect(pairNote).toBe("We verify this pair is still available — shop name & address follow when booked.");
  expect(setNote + pairNote).not.toContain("this a ");
});

test("does not invent an area when none is provided", async () => {
  fetchPublicOffers.mockResolvedValue([setForm("set_of_4")]);
  const c = await render({ need: "buy_4_tires" });
  expect(c.querySelector('[data-testid="offer-area"]')).toBeNull();
});

test("display-only: no request button, no server write, no appointment promise", async () => {
  fetchPublicOffers.mockResolvedValue([setForm("pair")]);
  const c = await render({ need: "buy_2_tires" });
  expect(c.querySelector('[data-testid="offer-request"]')).toBeNull();
  expect(c.querySelectorAll("button")).toHaveLength(1);  // only the optional back button
  expect(axios.post).not.toHaveBeenCalled();
  // Both calls are the same read, for the pair and for the set of four beside it; neither writes.
  expect(fetchPublicOffers.mock.calls.map(([args]) => args.need).sort())
    .toEqual(["buy_2_tires", "buy_4_tires"]);
  // Nothing claims a visit exists or a price is reserved; "once booked" describes the release
  // condition, not a booking, and no availability_note is ever rendered.
  expect(c.textContent).not.toMatch(/your appointment|is booked|booked for|in stock|request this offer/i);
});

test("a budget cap that hides every offer reveals the ones above it instead of dead-ending", async () => {
  fetchPublicOffers.mockResolvedValue([setForm("set_of_4")]);
  fetchPublicOffers.mockResolvedValueOnce([]);  // the capped lookup finds nothing
  const c = await render({ need: "buy_4_tires", maxPriceCents: 40000 });
  expect(fetchPublicOffers).toHaveBeenNthCalledWith(1, expect.objectContaining({ maxPriceCents: 40000 }));
  expect(fetchPublicOffers).toHaveBeenNthCalledWith(2, expect.objectContaining({ maxPriceCents: null }));
  const empty = c.querySelector('[data-testid="results-empty"]').textContent;
  expect(empty).toContain("over your budget");
  expect(empty).toContain("$570");
  expect(c.querySelector('[data-testid="offer-card"]')).toBeNull();

  const reveal = c.querySelector('[data-testid="results-show-over-budget"]');
  await act(async () => { reveal.dispatchEvent(new MouseEvent("click", { bubbles: true })); });
  await act(async () => { await Promise.resolve(); });
  expect(c.querySelector('[data-testid="offer-card"]')).not.toBeNull();
  expect(c.querySelector('[data-testid="results-count"]').textContent).toContain("budget cap is lifted");
});

test("a within-budget offer says how much room is left under the driver's cap", async () => {
  fetchPublicOffers.mockResolvedValue([setForm("pair")]);
  const c = await render({ need: "buy_2_tires", maxPriceCents: 60000 });
  const line = c.querySelector('[data-testid="offer-budget-line"]');
  expect(line).not.toBeNull();
  expect(line.textContent).toContain("$30 under");
  expect(line.textContent).toContain("your $600 budget");
});

test("an offer exactly at the cap says so instead of claiming room that is not there", async () => {
  fetchPublicOffers.mockResolvedValue([setForm("pair")]);
  const c = await render({ need: "buy_2_tires", maxPriceCents: 57000 });
  const line = c.querySelector('[data-testid="offer-budget-line"]');
  expect(line.textContent).toContain("Right at your $570 budget cap");
  expect(line.textContent).not.toContain("under");
});

test("no budget line is drawn when the driver set no cap", async () => {
  fetchPublicOffers.mockResolvedValue([setForm("pair")]);
  const c = await render({ need: "buy_2_tires" });
  expect(c.querySelector('[data-testid="offer-budget-line"]')).toBeNull();
});

test("offers from two shops are presented as blind offers, not as a choice of shop", async () => {
  fetchPublicOffers.mockResolvedValue([
    { ...setForm("set_of_4"), id: "1", shop_name: "Verified Partner · Ottawa (K1A)", price_all_in_cents: 23200 },
    { ...setForm("set_of_4"), id: "2", shop_name: "Verified Partner · Ottawa (K1G)", price_all_in_cents: 27900 },
  ]);
  const c = await render({ need: "buy_4_tires" });
  const count = c.querySelector('[data-testid="results-count"]').textContent;
  expect(count).toContain("Top match ready to confirm");
  // The shop is attribution - who told us this price - never the thing being chosen.
  expect(count).not.toMatch(/shop/i);
  expect(c.querySelector('[data-testid="results-list"]').textContent).not.toMatch(/choose a shop|pick a shop|shops near you/i);
  const shops = [...c.querySelectorAll('[data-testid="offer-shop"]')].map((el) => el.textContent);
  expect(shops[0]).toContain("Verified Partner · Ottawa (K1A)");
  expect(shops[0]).toContain("Verified price");
});

test("the price is the headline and the cheapest offer is badged", async () => {
  fetchPublicOffers.mockResolvedValue([
    setForm("set_of_4"),
    { ...setForm("set_of_4"), id: "2", brand: "Toyo", price_all_in_cents: 39000 },
  ]);
  const c = await render({ need: "buy_4_tires" });
  // The list is sorted by price, so the $390 set is the headline and carries the badge.
  expect(c.querySelector('[data-testid="offer-price"]').textContent).toBe("$390");
  // Per tire is a guide for comparing, folded away rather than printed beside the real price as if it
  // were a second charge.
  expect(c.textContent).toContain("About $97.50 a tire");
  // The backup is one click away, and carries its own honest per-tire guide.
  const compare = c.querySelector('[data-testid="results-compare-more"]');
  await act(async () => { compare.dispatchEvent(new MouseEvent("click", { bubbles: true })); });
  expect(c.textContent).toContain("About $142.50 a tire");
  expect(c.textContent).not.toMatch(/\$97\.50 per tire/);
  expect(c.querySelectorAll('[data-testid="offer-badge-lowest"]')).toHaveLength(1);
  expect(c.querySelectorAll('[data-testid="offer-card"]')[0].querySelector('[data-testid="offer-badge-lowest"]')).not.toBeNull();
});

test("results offer a way back to the tire size as well as preferences", async () => {
  fetchPublicOffers.mockResolvedValue([setForm("pair")]);
  const onChangeSize = jest.fn();
  const c = await render({ need: "buy_2_tires", onChangeSize });
  const button = c.querySelector('[data-testid="wizard-back-to-size"]');
  expect(button).not.toBeNull();
  await act(async () => { button.dispatchEvent(new MouseEvent("click", { bubbles: true })); });
  expect(onChangeSize).toHaveBeenCalled();
});

test("a pair request with no pair posted offers the sets of four instead of a dead end", async () => {
  const sets = [
    { ...setForm("set_of_4"), price_all_in_cents: 23200, brand: "Kumho", shop_name: "Demo Tire South" },
    { ...setForm("set_of_4"), id: "2", price_all_in_cents: 24900, brand: "Toyo", shop_name: "Demo Tire North" },
  ];
  fetchPublicOffers.mockImplementation(({ need }) => Promise.resolve(need === "buy_2_tires" ? [] : sets));
  const onSwitchNeed = jest.fn();
  const c = await render({ need: "buy_2", onSwitchNeed });
  expect(fetchPublicOffers.mock.calls.some(([args]) => args.need === "buy_4_tires")).toBe(true);
  const note = c.querySelector('[data-testid="results-bigger-package"]').textContent;
  expect(note).toContain("No pair is posted for 205/55R16");
  expect(note).toContain("2 offers here are sets of four");
  expect(note).toContain("$232");
  await act(async () => c.querySelector('[data-testid="results-show-sets"]').click());
  expect(onSwitchNeed).toHaveBeenCalledTimes(1);
});

test("a set request is never talked down to pairs", async () => {
  const pairs = [{ ...setForm("pair"), price_all_in_cents: 13800 }];
  fetchPublicOffers.mockImplementation(({ need }) => Promise.resolve(need === "buy_4_tires" ? [] : pairs));
  const c = await render({ need: "buy_4", onSwitchNeed: () => {} });
  expect(c.querySelector('[data-testid="results-bigger-package"]')).toBeNull();
  expect(c.querySelector('[data-testid="results-show-sets"]')).toBeNull();
  // The only request made was for the package the driver asked for.
  expect(fetchPublicOffers.mock.calls.every(([args]) => args.need === "buy_4_tires")).toBe(true);
});

test("sets over the driver's budget are not pushed at them", async () => {
  const sets = [{ ...setForm("set_of_4"), price_all_in_cents: 61000 }];
  fetchPublicOffers.mockImplementation(({ need, maxPriceCents }) =>
    Promise.resolve(need === "buy_2_tires" && maxPriceCents ? [] : sets));
  const c = await render({ need: "buy_2", maxPriceCents: 40000, onSwitchNeed: () => {} });
  expect(c.querySelector('[data-testid="results-bigger-package"]')).toBeNull();
});

// Standing daily presentation: within the active 7-day confirmation window a shop's
// confirmed offer presents as active today rather than aging into "3–4 days ago" mid-week,
// while still never claiming locked stock or reservation.
test("freshnessLine presents confirmed offers as active today within the window, and never claims stock", () => {
  const dayAgo = new Date(Date.now() - 86400000).toISOString();
  expect(freshnessLine({ freshness: { confirmed_at: dayAgo } })).toBe("Active today · confirmed by the shop");
  expect(freshnessLine({ confirmed_at: new Date().toISOString() })).toBe("Active today · confirmed by the shop");
  expect(freshnessLine({ freshness: { confirmed_at: new Date(Date.now() - 4 * 86400000).toISOString() } }))
    .toBe("Active today · confirmed by the shop");
  expect(freshnessLine({})).toBeNull();
  expect(freshnessLine({ freshness: { confirmed_at: "not-a-date" } })).toBeNull();
  for (const line of [freshnessLine({ confirmed_at: dayAgo })]) {
    expect(line).not.toMatch(/in stock|reserved|available now|guaranteed/i);
  }
});

test("the card shows the confirmation line when the shop stood behind the price", async () => {
  fetchPublicOffers.mockResolvedValue([
    { ...setForm("set_of_4"), freshness: { status: "confirmed_this_week",
      confirmed_at: new Date(Date.now() - 86400000).toISOString() } },
  ]);
  const c = await render({ need: "buy_4_tires" });
  expect(c.querySelector('[data-testid="offer-freshness"]').textContent).toContain(
    "Active today · confirmed by the shop",
  );
});

test("a card with no confirmation stamp invents none", async () => {
  fetchPublicOffers.mockResolvedValue([setForm("set_of_4")]);
  const c = await render({ need: "buy_4_tires" });
  expect(c.querySelector('[data-testid="offer-freshness"]')).toBeNull();
});

test("the card says who answers and how fast, and promises nothing about stock", async () => {
  fetchPublicOffers.mockResolvedValue([setForm("set_of_4")]);
  const c = await render({ need: "buy_4_tires", onRequestOffer: () => {} });
  const promise = c.querySelector('[data-testid="offer-desk-promise"]').textContent;
  expect(promise).toContain("answers these personally");
  expect(promise).toContain("within the hour");
  expect(promise).toContain("9am-6pm");
  expect(promise.toLowerCase()).not.toMatch(/confirmed|reserved|in stock|booked/);
});

test("a card with no request button makes no promise about a reply", async () => {
  fetchPublicOffers.mockResolvedValue([setForm("set_of_4")]);
  const c = await render({ need: "buy_4_tires" });
  expect(c.querySelector('[data-testid="offer-desk-promise"]')).toBeNull();
});

test("every card says how many tires the price is for", async () => {
  fetchPublicOffers.mockResolvedValue([setForm("pair"), { ...setForm("set_of_4"), id: "2" }]);
  const c = await render({ need: "buy_2_tires" });
  const compare = c.querySelector('[data-testid="results-compare-more"]');
  await act(async () => { compare.dispatchEvent(new MouseEvent("click", { bubbles: true })); });
  const chips = [...c.querySelectorAll('[data-testid="offer-tire-count"]')].map((el) => el.textContent);
  expect(chips).toEqual(["2 tires", "4 tires"]);
  // The price line itself names the count, so nobody reads a whole-job figure as a per-tire one.
  expect(c.querySelector('[data-testid="offer-card"]').textContent).toContain("all-in for 2 tires");
});

test("the per-tire figure opens as a guide, and says it is not a separate charge", async () => {
  fetchPublicOffers.mockResolvedValue([setForm("pair")]);
  const c = await render({ need: "buy_2_tires" });
  const details = c.querySelector('[data-testid="offer-per-tire"]');
  expect(details.tagName).toBe("DETAILS");
  expect(details.open).toBe(false);
  const summary = details.querySelector("summary").textContent;
  expect(summary).toContain("$285.00 a tire");
  expect(details.textContent).toContain("the whole job for 2 tires");
  expect(details.textContent).toContain("not a separate charge");
});

test("the heading names the tire count, not just the shop word", async () => {
  fetchPublicOffers.mockResolvedValue([setForm("pair")]);
  const c = await render({ need: "buy_2_tires" });
  expect(c.querySelector("#wizard-results-heading").textContent).toBe("2 tires for 205/55R16");
});

test("a pair card points at the same shop's set of four when it is the better buy", async () => {
  const pair = { ...setForm("pair"), price_all_in_cents: 32000 };
  const four = { ...setForm("set_of_4"), id: "4", price_all_in_cents: 57000 };
  fetchPublicOffers.mockResolvedValueOnce([pair]).mockResolvedValueOnce([four]);
  const c = await render({ need: "buy_2_tires", onRequestOffer: () => {} });
  const line = c.querySelector('[data-testid="offer-four-line"]').textContent;
  expect(line).toContain("four of these for $570 all-in");
  // $320 x 2 = $640, so four at $570 is $70 less. The number is this card's own arithmetic.
  expect(line).toContain("$70 less than two pairs");
  expect(fetchPublicOffers.mock.calls.some(([args]) => args.need === "buy_4_tires")).toBe(true);
});

test("no four line when the shop does not list the same tires as a set", async () => {
  const pair = { ...setForm("pair"), price_all_in_cents: 32000 };
  const otherBrand = { ...setForm("set_of_4"), id: "5", brand: "Michelin", price_all_in_cents: 57000 };
  fetchPublicOffers.mockResolvedValueOnce([pair]).mockResolvedValueOnce([otherBrand]);
  const c = await render({ need: "buy_2_tires", onRequestOffer: () => {} });
  expect(c.querySelector('[data-testid="offer-four-line"]')).toBeNull();
});

test("a set of four search never fetches four-tire prices a second time", async () => {
  fetchPublicOffers.mockResolvedValue([setForm("set_of_4")]);
  await render({ need: "buy_4_tires" });
  expect(fetchPublicOffers).toHaveBeenCalledTimes(1);
});

test("a used offer card carries an explicit Used badge", async () => {
  fetchPublicOffers.mockResolvedValue([{ ...setForm("set_of_4"), condition: "used" }]);
  const c = await render({ need: "buy_4_tires" });
  expect(c.querySelector('[data-testid="offer-badge-used"]').textContent).toBe("Used");
});

test("a new-only search that finds nothing offers used sets when local shops have them", async () => {
  const usedOffer = { ...setForm("set_of_4"), id: "u1", condition: "used", price_all_in_cents: 24000 };
  fetchPublicOffers
    .mockResolvedValueOnce([])
    .mockResolvedValueOnce([usedOffer])
    .mockResolvedValueOnce([usedOffer]);

  const c = await render({ need: "buy_4_tires", condition: "new" });
  expect(c.querySelector('[data-testid="results-used-available"]').textContent).toContain("1 used offer is available from $240 all-in");
  const btn = c.querySelector('[data-testid="results-show-used"]');
  await act(async () => { btn.dispatchEvent(new MouseEvent("click", { bubbles: true })); });
  await act(async () => { await Promise.resolve(); });
  expect(c.querySelector('[data-testid="offer-badge-used"]').textContent).toBe("Used");
});

test("when shops carry the size but need weekly confirmation, shows honest copy instead of No exact match", async () => {
  const emptyWithUnconfirmed = [];
  emptyWithUnconfirmed.unconfirmedMatchCount = 2;
  fetchPublicOffers.mockResolvedValue(emptyWithUnconfirmed);

  const c = await render({ need: "buy_4_tires", tireSize: "225/65R17", maxPriceCents: null });
  const box = c.querySelector('[data-testid="results-unconfirmed-match"]');
  expect(box).not.toBeNull();
  expect(box.textContent).toContain("Local partner shops carry 225/65R17");
  expect(box.textContent).toContain("confirming today");
  expect(c.textContent).not.toContain("No exact match");
});

test("4 competing shops in the same city all stay reachable without dropping option #4, prioritizing distinct areas", async () => {
  fetchPublicOffers.mockResolvedValue([
    { ...setForm("set_of_4"), id: "a1", brand: "Sumitomo", brand_tier: "semi_known", shop_name: "Verified Partner · Ottawa (K1G)", partner_area: "Ottawa (K1G)", shop_identity_hidden: true, price_all_in_cents: 39000 },
    { ...setForm("set_of_4"), id: "a2", brand: "Goodyear", brand_tier: "well_known", shop_name: "Verified Partner · Ottawa (K1G)", partner_area: "Ottawa (K1G)", shop_identity_hidden: true, price_all_in_cents: 41000 },
    { ...setForm("set_of_4"), id: "b1", brand: "Kumho", brand_tier: "semi_known", shop_name: "Verified Partner · Ottawa · Centretown (K2P)", partner_area: "Ottawa · Centretown (K2P)", shop_identity_hidden: true, price_all_in_cents: 42000 },
    { ...setForm("set_of_4"), id: "c1", brand: "Michelin", brand_tier: "well_known", shop_name: "Verified Partner · Ottawa · Kanata (K2K)", partner_area: "Ottawa · Kanata (K2K)", shop_identity_hidden: true, price_all_in_cents: 45500 },
    { ...setForm("set_of_4"), id: "d1", brand: "Toyo", brand_tier: "well_known", shop_name: "Verified Partner · Ottawa · Orléans (K1E)", partner_area: "Ottawa · Orléans (K1E)", shop_identity_hidden: true, price_all_in_cents: 48000 },
  ]);

  const c = await render({ need: "buy_4_tires", onRequestOffer: () => {} });
  expect(c.querySelector('[data-testid="results-count"]').textContent).toContain("(+ 4 other local options available)");
  expect(c.querySelector('[data-testid="results-request-options"]').textContent).toContain("check all 5 local options");

  // Expand backups: first 3 backups are the 3 OTHER distinct partner areas before the same-location duplicate.
  await act(async () => { c.querySelector('[data-testid="results-compare-more"]').click(); });
  const visibleCards = [...c.querySelectorAll('[data-testid="offer-card"]')];
  expect(visibleCards).toHaveLength(4);
  const shownBrands = visibleCards.map((el) => el.querySelector('[data-testid="offer-title"]').textContent);
  expect(shownBrands[0]).toContain("Sumitomo");
  expect(shownBrands[1]).toContain("Kumho");
  expect(shownBrands[2]).toContain("Michelin");
  expect(shownBrands[3]).toContain("Toyo");
  // Exactly one primary badge, while secondary cards carry subtle differentiator pills.
  expect(c.querySelectorAll('[data-testid="offer-badge-lowest"]')).toHaveLength(1);
  const backupPills = [...c.querySelectorAll('[data-testid="offer-diff-pill"]')].map((el) => el.textContent);
  expect(backupPills.length).toBeGreaterThanOrEqual(2);
  expect(backupPills).toContain("Different area");

  // 5th offer is still one click away via "Show 1 more local option".
  const showAll = c.querySelector('[data-testid="results-show-all-more"]');
  expect(showAll).not.toBeNull();
  await act(async () => { showAll.click(); });
  expect(c.querySelectorAll('[data-testid="offer-card"]')).toHaveLength(5);
});

test("two partners sharing one blind area read as another local partner, not a different area", async () => {
  fetchPublicOffers.mockResolvedValue([
    { ...setForm("set_of_4"), id: "k1", brand: "Kumho", brand_tier: "semi_known", price_all_in_cents: 40000,
      shop_name: "Verified Partner A · Ottawa (K1G)", partner_area: "Ottawa (K1G)", shop_identity_hidden: true },
    { ...setForm("set_of_4"), id: "s1", brand: "Sailun", brand_tier: "semi_known", price_all_in_cents: 41000,
      shop_name: "Verified Partner B · Ottawa (K1G)", partner_area: "Ottawa (K1G)", shop_identity_hidden: true },
  ]);

  const c = await render({ need: "buy_4_tires", onRequestOffer: () => {} });
  await act(async () => { c.querySelector('[data-testid="results-compare-more"]').click(); });

  const pills = [...c.querySelectorAll('[data-testid="offer-diff-pill"]')].map((el) => el.textContent);
  expect(pills).toContain("Another local partner");
  expect(pills).not.toContain("Different area");
});

test("a backup in another neighbourhood still reads as a different area", async () => {
  fetchPublicOffers.mockResolvedValue([
    { ...setForm("set_of_4"), id: "a1", brand: "Kumho", brand_tier: "semi_known", price_all_in_cents: 40000,
      shop_name: "Verified Partner · Ottawa (K1G)", partner_area: "Ottawa (K1G)", shop_identity_hidden: true },
    { ...setForm("set_of_4"), id: "b1", brand: "Sailun", brand_tier: "semi_known", price_all_in_cents: 41000,
      shop_name: "Verified Partner · Ottawa · Kanata (K2K)", partner_area: "Ottawa · Kanata (K2K)", shop_identity_hidden: true },
  ]);

  const c = await render({ need: "buy_4_tires", onRequestOffer: () => {} });
  await act(async () => { c.querySelector('[data-testid="results-compare-more"]').click(); });

  const pills = [...c.querySelectorAll('[data-testid="offer-diff-pill"]')].map((el) => el.textContent);
  expect(pills).toContain("Different area");
  expect(pills).not.toContain("Another local partner");
});

test("under a brand priority a cheaper backup than the promoted card reads as lower price", async () => {
  fetchPublicOffers.mockResolvedValue([
    { ...setForm("set_of_4"), id: "w1", brand: "Michelin", brand_tier: "well_known", price_all_in_cents: 45000,
      shop_name: "Verified Partner · Ottawa (K1G)", partner_area: "Ottawa (K1G)", shop_identity_hidden: true },
    { ...setForm("set_of_4"), id: "s1", brand: "Sailun", brand_tier: "semi_known", price_all_in_cents: 40000,
      shop_name: "Verified Partner · Ottawa · Kanata (K2K)", partner_area: "Ottawa · Kanata (K2K)", shop_identity_hidden: true },
  ]);

  const c = await render({ need: "buy_4_tires", priority: "known_brand", onRequestOffer: () => {} });
  await act(async () => { c.querySelector('[data-testid="results-compare-more"]').click(); });

  // The promoted card is the well-known one, so the cheaper backup is the only way to see this pill.
  const cheapest = c.querySelector('[data-testid="offer-diff-pill"]');
  expect(cheapest.textContent).toBe("Lower price");
});

test("AG-0281: fastest_appointment promotes shops with open bays today and labels the match honestly", async () => {
  fetchPublicOffers.mockResolvedValue([
    { ...setForm("set_of_4"), id: "full-1", brand: "Sailun", price_all_in_cents: 40000,
      has_open_bay_today: false, shop_name: "Verified Partner · Ottawa (K1G)", partner_area: "Ottawa (K1G)", shop_identity_hidden: true },
    { ...setForm("set_of_4"), id: "open-1", brand: "Kumho", price_all_in_cents: 43000,
      has_open_bay_today: true, shop_name: "Verified Partner · Ottawa (K2K)", partner_area: "Ottawa (K2K)", shop_identity_hidden: true },
  ]);

  const c = await render({ need: "buy_4_tires", priority: "fastest_appointment", onRequestOffer: () => {} });
  const cards = [...c.querySelectorAll('[data-testid="offer-card"]')];
  expect(cards[0].textContent).toContain("Kumho");
  expect(c.querySelector('[data-testid="offer-badge-lowest"]').textContent).toBe("Fastest local match");
});

test("AG-0281: matching Canadian postal FSA surfaces Near you on a same-FSA partner", async () => {
  fetchPublicOffers.mockResolvedValue([
    { ...setForm("set_of_4"), id: "far-1", brand: "Sailun", price_all_in_cents: 40000,
      shop_name: "Verified Partner · Ottawa (K1G)", partner_area: "Ottawa (K1G)", shop_identity_hidden: true },
    { ...setForm("set_of_4"), id: "near-1", brand: "Kumho", price_all_in_cents: 42000,
      shop_name: "Verified Partner · Ottawa (K2K)", partner_area: "Ottawa (K2K)", shop_identity_hidden: true },
  ]);

  const c = await render({ need: "buy_4_tires", postalCode: "K2K 1A1", onRequestOffer: () => {} });
  await act(async () => { c.querySelector('[data-testid="results-compare-more"]').click(); });
  const pills = [...c.querySelectorAll('[data-testid="offer-diff-pill"]')].map((el) => el.textContent);
  expect(pills).toContain("Near you");
});

test("AG-0284: the request note shows the private-quote illustration, and only when a driver can ask", async () => {
  fetchPublicOffers.mockResolvedValue([setForm("set_of_4")]);
  const withAsk = await render({ need: "buy_4_tires", onRequestOffer: jest.fn() });
  expect(withAsk.querySelector('[data-testid="results-list"]')).not.toBeNull();
  const visual = withAsk.querySelector('[data-testid="results-ask-visual"]');
  expect(visual).not.toBeNull();
  expect(visual.getAttribute("src")).toBe("/images/driver/private-quote-no-spam.webp");
  expect(visual.getAttribute("alt")).toMatch(/verified quote/i);

  // Same results, but no way to ask: the note's illustration goes with the note.
  const withoutAsk = await render({ need: "buy_4_tires" });
  expect(withoutAsk.querySelector('[data-testid="results-list"]')).not.toBeNull();
  expect(withoutAsk.querySelector('[data-testid="results-ask-note"]')).toBeNull();
});
