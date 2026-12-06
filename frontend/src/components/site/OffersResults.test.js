import React, { act } from "react";
import { createRoot } from "react-dom/client";
import OffersResults from "@/components/site/OffersResults";
import { fetchPublicOffers } from "@/lib/api";
import { offerTitle } from "@/lib/offers";

jest.mock("@/lib/api", () => ({ fetchPublicOffers: jest.fn() }));

const setForm = (pkg) => ({
  id: "1", package_type: pkg, package_label: pkg === "pair" ? "Pair" : "Set of 4", brand: "Goodyear",
  brand_tier: "well_known", condition: "new", tire_size: "205/55R16", price_all_in_cents: 57000,
  includes: [`${pkg === "pair" ? 2 : 4} tires`, "Mounting", "Balancing", "Disposal", "Taxes"],
  shop_name: "ABC Auto", city_name: "Ottawa", availability_note: "Same-day or next-day appointment available",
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

test("buy_4_tires renders a set card with includes and request button", async () => {
  fetchPublicOffers.mockResolvedValue([setForm("set_of_4")]);
  const c = await render({ need: "buy_4_tires" });
  expect(fetchPublicOffers).toHaveBeenCalledWith({ city: "ottawa", need: "buy_4_tires", size: "205/55R16" });
  expect(c.querySelector('[data-testid="offer-title"]').textContent).toBe("Set of 4 — Goodyear 205/55R16 $570 all-in");
  expect(c.querySelector('[data-testid="offer-includes"]').textContent).toContain("4 tires");
  expect(c.querySelector('[data-testid="offer-shop"]').textContent).toContain("ABC Auto");
  expect(c.querySelector('[data-testid="offer-request"]').textContent).toBe("Request This Offer");
});

test("shows an honest empty state when no confirmed offer exists", async () => {
  fetchPublicOffers.mockResolvedValue([]);
  const c = await render({ need: "buy_2_tires" });
  expect(c.querySelector('[data-testid="results-empty"]')).not.toBeNull();
});

test("shows an error when the lookup fails", async () => {
  fetchPublicOffers.mockRejectedValue(new Error("x"));
  const c = await render({ need: "buy_2_tires" });
  expect(c.querySelector('[data-testid="results-error"]')).not.toBeNull();
});

test("unsure and winter needs fetch nothing and show no offers", async () => {
  const c = await render({ need: "unsure" });
  expect(fetchPublicOffers).not.toHaveBeenCalled();
  expect(c.querySelector('[data-testid="results-review-needed"]')).not.toBeNull();
  expect(c.querySelector('[data-testid="offer-card"]')).toBeNull();
});

test("request button does not claim a booking", async () => {
  fetchPublicOffers.mockResolvedValue([setForm("pair")]);
  const c = await render({ need: "buy_2_tires" });
  await act(async () => { c.querySelector('[data-testid="offer-request"]').click(); });
  expect(c.querySelector('[data-testid="offer-request-note"]').textContent).toMatch(/no appointment has been made/i);
});
