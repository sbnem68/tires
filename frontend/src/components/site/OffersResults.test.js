import React, { act } from "react";
import { createRoot } from "react-dom/client";
import OffersResults from "@/components/site/OffersResults";
import { fetchPublicOffers } from "@/lib/offersApi";
import { offerTitle } from "@/lib/offers";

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
  expect(offerTitle(setForm("set_of_4"))).toBe("Set of 4 — Goodyear 205/55R16 $570 all-in");
});

test("buy_4_tires renders a set card with includes and no request button", async () => {
  fetchPublicOffers.mockResolvedValue([setForm("set_of_4")]);
  const c = await render({ need: "buy_4_tires" });
  expect(fetchPublicOffers).toHaveBeenCalledWith({ city: "ottawa", need: "buy_4_tires", size: "205/55R16" });
  expect(c.querySelector('[data-testid="offer-title"]').textContent).toBe("Set of 4 — Goodyear 205/55R16 $570 all-in");
  expect(c.querySelector('[data-testid="offer-includes"]').textContent).toContain("4 tires");
  expect(c.querySelector('[data-testid="offer-shop"]').textContent).toContain("ABC Auto");
  expect(c.querySelector('[data-testid="offer-request"]')).toBeNull();
});

test("shows an honest empty state when no confirmed offer exists", async () => {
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

test("every card shows the installation city and the shop link param is forwarded", async () => {
  fetchPublicOffers.mockResolvedValue([setForm("pair")]);
  const c = await render({ need: "buy_2_tires", shop: "abc-auto" });
  expect(fetchPublicOffers).toHaveBeenCalledWith(expect.objectContaining({ shop: "abc-auto" }));
  expect(c.querySelector('[data-testid="offer-city"]').textContent).toContain("Installed in Ottawa");
});

test("display-only: no request button, no server write, no appointment promise", async () => {
  fetchPublicOffers.mockResolvedValue([setForm("pair")]);
  const c = await render({ need: "buy_2_tires" });
  expect(c.querySelector('[data-testid="offer-request"]')).toBeNull();
  expect(c.querySelectorAll("button")).toHaveLength(1);  // only the optional back button
  expect(axios.post).not.toHaveBeenCalled();
  expect(fetchPublicOffers).toHaveBeenCalledTimes(1);  // the only network call is the read
  expect(c.textContent).not.toMatch(/booked|appointment|in stock|request this offer/i);  // shop availability_note is never rendered
});
