import React, { act } from "react";
import { createRoot } from "react-dom/client";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import ShopStartPage from "@/pages/ShopStartPage";
import { getShopStart } from "@/lib/shopApi";

jest.mock("@/lib/shopApi", () => ({
  ...jest.requireActual("@/lib/shopApi"),
  getShopStart: jest.fn(),
}));

let container;
let root;

beforeEach(() => {
  jest.clearAllMocks();
  container = document.createElement("div");
  document.body.appendChild(container);
  root = createRoot(container);
});

afterEach(() => {
  act(() => root.unmount());
  container.remove();
});

const view = () => ({
  onboarding_step: 4,
  shop: { name: "Bytown Tire", city: "Hamilton", city_public: true },
  terms: {},
  offers: [],
  profile: { address: "1 Main St", capacity: 4 },
  numbers: {},
  arithmetic: null,
});

const renderPage = async (entry = "/shop/tok1/start") => {
  getShopStart.mockResolvedValue(view());
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={[entry]}>
        <Routes>
          <Route path="/shop/:token/start" element={<ShopStartPage />} />
        </Routes>
      </MemoryRouter>,
    );
  });
  await act(async () => { await Promise.resolve(); });
  await act(async () => { await Promise.resolve(); });
};

test("the partner-terms link keeps the query string that brought the shop here", async () => {
  await renderPage("/shop/tok1/start?utm_source=desk&utm_campaign=hamilton");

  const link = container.querySelector('[data-testid="shop-start-terms-link"]');
  expect(link).not.toBeNull();

  const href = link.getAttribute("href");
  // The shop reached this screen through a link that says where it came from. A plain `/terms#shops`
  // would arrive with no attribution, so the desk could not tell which channel produced the shop.
  expect(href).toContain("utm_source=desk");
  expect(href).toContain("utm_campaign=hamilton");
  expect(href).toContain("#shops");
});

test("a shop arriving with nothing attached still gets a plain partner-terms link", async () => {
  await renderPage("/shop/tok1/start");

  const link = container.querySelector('[data-testid="shop-start-terms-link"]');
  expect(link.getAttribute("href")).toBe("/terms#shops");
});
