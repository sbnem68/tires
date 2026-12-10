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
  // Where, not who: the public API never sends the shop's name.
  expect(c.querySelector('[data-testid="offer-shop"]').textContent).toBe("Partner shop in Ottawa");
  expect(c.querySelector('[data-testid="offer-request"]')).toBeNull();
});

test("offers read as available, and the shop is named only after the ask", async () => {
  fetchPublicOffers.mockResolvedValue([setForm("set_of_4"), { ...setForm("set_of_4"), id: "2", price_all_in_cents: 61000 }]);
  const c = await render({ need: "buy_4_tires" });
  expect(c.querySelector('[data-testid="results-count"]').textContent).toContain("2 available offers");
  // The hold-back is stated once, as the reason to ask, never as a limit on the driver.
  const note = c.querySelector('[data-testid="results-hidden-shop-note"]').textContent;
  expect(note).toContain("We name the shop the moment your tires and time are confirmed");
  expect(note).toContain("every price here is one a shop stood behind this week");
  expect(note).not.toMatch(/choose a shop|pick a shop|shops near you/i);
  // Nothing in the card claims the stock or the price are locked.
  expect(c.querySelector('[data-testid="results-list"]').textContent).not.toMatch(/confirmed offer|reserved|in stock/i);
});

test("shows an honest empty state when no available offer exists", async () => {
  fetchPublicOffers.mockResolvedValue([]);
  const c = await render({ need: "buy_2_tires" });
  const empty = c.querySelector('[data-testid="results-empty"]').textContent;
  expect(empty).toContain("No exact match for 205/55R16 right now.");
  expect(empty).toContain("Nothing has been sent.");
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

test("every card shows the installation area and the shop link param is forwarded", async () => {
  fetchPublicOffers.mockResolvedValue([{ ...setForm("pair"), shop_area: "East Hamilton" }]);
  const c = await render({ need: "buy_2_tires", shop: "abc-auto" });
  expect(fetchPublicOffers).toHaveBeenCalledWith(expect.objectContaining({ shop: "abc-auto" }));
  // The shop's own subarea when it has one, the city otherwise.
  expect(c.querySelector('[data-testid="offer-shop"]').textContent).toBe("Partner shop in East Hamilton");
});

test("display-only: no request button, no server write, no appointment promise", async () => {
  fetchPublicOffers.mockResolvedValue([setForm("pair")]);
  const c = await render({ need: "buy_2_tires" });
  expect(c.querySelector('[data-testid="offer-request"]')).toBeNull();
  // Only filters, the optional back button and the folded per-tire guide: nothing that sends.
  expect([...c.querySelectorAll("button")].every((button) => !/check|ask|send|book/i.test(button.textContent)))
    .toBe(true);
  expect(axios.post).not.toHaveBeenCalled();
  // Both calls are the same read, for the pair and for the set of four beside it; neither writes.
  expect(fetchPublicOffers.mock.calls.map(([args]) => args.need).sort())
    .toEqual(["buy_2_tires", "buy_4_tires"]);
  expect(c.textContent).not.toMatch(/booked|appointment|in stock|request this offer/i);  // shop availability_note is never rendered
});

test("a budget cap that hides every offer reveals the ones above it instead of dead-ending", async () => {
  fetchPublicOffers.mockResolvedValue([setForm("set_of_4")]);
  fetchPublicOffers.mockResolvedValueOnce([]);  // the capped lookup finds nothing
  const c = await render({ need: "buy_4_tires", budget: "under_400" });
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

test("offers from two shops are presented as offers, not as a choice of shop", async () => {
  fetchPublicOffers.mockResolvedValue([
    { ...setForm("set_of_4"), id: "1", shop_name: "Bayfront Tire and Auto", price_all_in_cents: 23200 },
    { ...setForm("set_of_4"), id: "2", shop_name: "Mountain Tire Centre", price_all_in_cents: 27900 },
  ]);
  const c = await render({ need: "buy_4_tires" });
  const count = c.querySelector('[data-testid="results-count"]').textContent;
  expect(count).toContain("2 available offers");
  // The shop is attribution - who told us this price - never the thing being chosen.
  expect(count).not.toMatch(/shop/i);
  expect(c.querySelector('[data-testid="results-list"]').textContent).not.toMatch(/choose a shop|pick a shop|shops near you/i);
  const shops = [...c.querySelectorAll('[data-testid="offer-shop"]')].map((el) => el.textContent);
  expect(shops).toEqual(["Partner shop in Ottawa", "Partner shop in Ottawa"]);
  // Neither name reaches the page, the DOM or anything a driver could search.
  expect(c.innerHTML).not.toContain("Bayfront Tire and Auto");
  expect(c.innerHTML).not.toContain("Mountain Tire Centre");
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
  expect(c.textContent).toContain("About $142.50 a tire");
  expect(c.textContent).not.toMatch(/\$97\.50 per tire/);
  // The badge is a plain reason, drawn from the data: this one is the cheapest of the two.
  expect(c.querySelectorAll('[data-testid="offer-reason-lowest"]')).toHaveLength(1);
  expect(c.querySelectorAll('[data-testid="offer-card"]')[0].querySelector('[data-testid="offer-reason-lowest"]')).not.toBeNull();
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
  const c = await render({ need: "buy_2", budget: "under_400", onSwitchNeed: () => {} });
  expect(c.querySelector('[data-testid="results-bigger-package"]')).toBeNull();
});

test("freshnessLine says who checked and when, and never claims stock", () => {
  const dayAgo = new Date(Date.now() - 86400000).toISOString();
  expect(freshnessLine({ freshness: { confirmed_at: dayAgo } })).toBe("Confirmed by the shop yesterday");
  expect(freshnessLine({ confirmed_at: new Date().toISOString() })).toBe("Confirmed by the shop today");
  expect(freshnessLine({ freshness: { confirmed_at: new Date(Date.now() - 4 * 86400000).toISOString() } }))
    .toBe("Confirmed by the shop 4 days ago");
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
    "Confirmed by the shop yesterday",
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

test("the ask note reads as one promise about tires, not 'this a pair'", async () => {
  fetchPublicOffers.mockResolvedValue([setForm("pair")]);
  const c = await render({ need: "buy_2_tires", onRequestOffer: () => {} });
  const note = c.querySelector('[data-testid="offer-ask-note"]').textContent;
  expect(note).toBe("A person confirms these tires with the shop before you drive anywhere.");
});

test("the phone bar counts one offer and asks for the same thing the card asks for", async () => {
  fetchPublicOffers.mockResolvedValue([{ ...setForm("pair"), price_all_in_cents: 39000 }]);
  const one = await render({ need: "buy_2_tires", onRequestOffer: () => {} });
  const bar = one.querySelector('[data-testid="results-sticky-bar"]');
  expect(bar.textContent).toContain("1 offer · from");
  expect(bar.textContent).not.toContain("1 offers");
  // One action, one set of words: the bar and the card it stands in for must not diverge.
  expect(bar.textContent).toContain("Check it’s still there for me");
  const card = one.querySelector('[data-testid="offer-request"]').textContent;
  expect(card).toContain("Check it’s still there for me");
});

test("the phone bar sits with the results instead of on top of the footer", async () => {
  fetchPublicOffers.mockResolvedValue([{ ...setForm("pair"), price_all_in_cents: 39000 }]);
  const c = await render({ need: "buy_2_tires", onRequestOffer: () => {} });
  const bar = c.querySelector('[data-testid="results-sticky-bar"]');
  // Sticky keeps the bar inside its own section, so it scrolls away before the footer.
  expect(bar.className).toContain("sticky bottom-0");
  expect(bar.className).not.toContain("fixed");
});

test("three prices up front, the rest one tap away", async () => {
  const many = [32000, 39000, 44000, 51000, 62000].map((cents, i) => ({
    ...setForm("pair"), id: `p${i}`, price_all_in_cents: cents, shop_key: `shop-${i}`,
  }));
  fetchPublicOffers.mockResolvedValue(many);
  const c = await render({ need: "buy_2_tires", onRequestOffer: () => {} });

  // A phone screen holds three cards; the other two are a tap away rather than a long scroll.
  expect(c.querySelectorAll('[data-testid="offer-card"]')).toHaveLength(3);
  const more = c.querySelector('[data-testid="results-show-more"]');
  expect(more.textContent).toBe("Show 2 other options");

  await act(async () => { more.dispatchEvent(new MouseEvent("click", { bubbles: true })); });
  expect(c.querySelectorAll('[data-testid="offer-card"]')).toHaveLength(5);
  expect(c.querySelector('[data-testid="results-show-more"]')).toBeNull();
});

test("a single hidden price is offered in the singular", async () => {
  const four = [32000, 39000, 44000, 51000].map((cents, i) => ({
    ...setForm("pair"), id: `q${i}`, price_all_in_cents: cents, shop_key: `shop-${i}`,
  }));
  fetchPublicOffers.mockResolvedValue(four);
  const c = await render({ need: "buy_2_tires", onRequestOffer: () => {} });
  expect(c.querySelector('[data-testid="results-show-more"]').textContent).toBe("Show 1 other option");
});

test("budget chips read as a ceiling, because that is what they filter", async () => {
  fetchPublicOffers.mockResolvedValue([{ ...setForm("pair"), price_all_in_cents: 39000 }]);
  const c = await render({ need: "buy_2_tires" });
  const labels = [...c.querySelectorAll('[data-testid="results-filter-budget"] button')].map((b) => b.textContent);
  // "$600-$800" filtering to a $390 price reads as broken. Every chip says "up to".
  expect(labels).toEqual(["Any", "Under $400", "Under $600", "Under $800", "Under $1,000"]);
});
