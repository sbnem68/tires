import React, { act } from "react";
import axios from "axios";
import { createRoot } from "react-dom/client";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { SiteProvider } from "@/context/SiteContext";
import ForShopsPage from "@/pages/ForShopsPage";
import { submitShopApplication } from "@/lib/shopApi";

jest.mock("axios");
jest.mock("@/lib/shopApi", () => ({
  ...jest.requireActual("@/lib/shopApi"),
  submitShopApplication: jest.fn(),
}));

let container;
let root;

beforeEach(() => {
  jest.clearAllMocks();
  window.sessionStorage.clear();
  axios.get.mockImplementation((url) => {
    if (url.endsWith("/public/config")) {
      return Promise.resolve({ data: { preview_enabled: false, site_indexing_enabled: false } });
    }
    if (url.endsWith("/public/locations")) {
      return Promise.resolve({
        data: {
          cities: [
            { slug: "hamilton", name: "Hamilton", launch_status: "live", indexable: false, subareas: [] },
            { slug: "ottawa", name: "Ottawa", launch_status: "coming_soon", indexable: false, subareas: [] },
          ],
        },
      });
    }
    return Promise.resolve({ data: {} });
  });
  container = document.createElement("div");
  document.body.appendChild(container);
  root = createRoot(container);
});

afterEach(() => {
  act(() => root.unmount());
  container.remove();
});

const renderPage = async () => {
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={["/for-shops"]}>
        <SiteProvider>
          <Routes>
            <Route path="/for-shops" element={<ForShopsPage />} />
          </Routes>
        </SiteProvider>
      </MemoryRouter>,
    );
  });
  await act(async () => {
    await Promise.resolve();
  });
};

const setInput = (selector, value) => {
  const el = container.querySelector(selector);
  const proto = el.tagName === "TEXTAREA" ? window.HTMLTextAreaElement.prototype : window.HTMLInputElement.prototype;
  const setter = Object.getOwnPropertyDescriptor(proto, "value").set;
  setter.call(el, value);
  el.dispatchEvent(new Event("input", { bubbles: true }));
  el.dispatchEvent(new Event("change", { bubbles: true }));
};

test("for-shops page explains the standing daily loop and submits an unlisted geography", async () => {
  submitShopApplication.mockResolvedValue({
    application: {
      id: "11111111-2222-3333-4444-555555555555",
      reference: "11111111",
      business_name: "Chinook Tire & Wheel",
      contact_name: "Jordan Lee",
      email: "jordan@chinooktire.example",
      city_name: "Calgary",
      region: "AB",
      city_matched: false,
      city_status: "new_area",
      status: "pending",
    },
    local_demand: { days: 30, city: null, city_status: "new_area", total_asked: 0, sizes: [] },
    message: "We received your request for Chinook Tire & Wheel in Calgary, AB.",
  });

  await renderPage();
  expect(container.querySelector('[data-testid="for-shops-page"]')).not.toBeNull();
  expect(container.querySelector('[data-testid="for-shops-delegate-card"]')).not.toBeNull();
  expect(container.textContent).toContain("$0 listing fee");
  expect(container.textContent).toContain("$35");
  expect(container.textContent).toContain("$20");
  expect(container.textContent).toContain("first 2 completed installs");

  await act(async () => {
    setInput('[data-testid="shop-apply-business"]', "Chinook Tire & Wheel");
    setInput('[data-testid="shop-apply-contact"]', "Jordan Lee");
    setInput('[data-testid="shop-apply-email"]', "jordan@chinooktire.example");
    setInput('[data-testid="shop-apply-city"]', "Calgary");
    setInput('[data-testid="shop-apply-region"]', "AB");
    setInput('[data-testid="shop-apply-inventory"]', "225/65R17 set of 4 Michelin $620");
  });

  await act(async () => {
    container.querySelector('[data-testid="shop-apply-form"]').dispatchEvent(
      new Event("submit", { bubbles: true, cancelable: true }),
    );
  });

  expect(submitShopApplication).toHaveBeenCalledTimes(1);
  expect(submitShopApplication.mock.calls[0][0]).toMatchObject({
    business_name: "Chinook Tire & Wheel",
    city_name: "Calgary",
    region: "AB",
  });
  expect(container.querySelector('[data-testid="shop-apply-success"]')).not.toBeNull();
  expect(container.querySelector('[data-testid="shop-apply-ref"]').textContent).toContain("11111111");
  expect(container.querySelector('[data-testid="shop-apply-new-area-note"]')).not.toBeNull();
});

test("for-shops confirmation displays real local driver demand when returned for a matched city", async () => {
  submitShopApplication.mockResolvedValue({
    application: {
      id: "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee",
      reference: "AAAAAAAA",
      business_name: "Steel City Racks",
      contact_name: "Samira",
      email: "samira@steelcity.example",
      city_name: "Hamilton",
      region: "ON",
      city_matched: true,
      city_status: "live",
      status: "pending",
    },
    local_demand: {
      days: 30,
      city: "Hamilton",
      city_status: "live",
      total_asked: 3,
      sizes: [{ tire_size: "225/65R17", asked: 3, open: 2 }],
    },
    message: "We received your request.",
  });

  await renderPage();
  await act(async () => {
    setInput('[data-testid="shop-apply-business"]', "Steel City Racks");
    setInput('[data-testid="shop-apply-contact"]', "Samira");
    setInput('[data-testid="shop-apply-email"]', "samira@steelcity.example");
    setInput('[data-testid="shop-apply-city"]', "Hamilton");
    setInput('[data-testid="shop-apply-region"]', "ON");
  });
  await act(async () => {
    container.querySelector('[data-testid="shop-apply-form"]').dispatchEvent(
      new Event("submit", { bubbles: true, cancelable: true }),
    );
  });

  const demandBox = container.querySelector('[data-testid="shop-apply-local-demand"]');
  expect(demandBox).not.toBeNull();
  expect(demandBox.textContent).toContain("225/65R17");
  expect(demandBox.textContent).toContain("3 drivers");
});

test("G5: hero jump CTA targets the application form and confirmation keeps reference and next step visible", async () => {
  submitShopApplication.mockResolvedValue({
    application: {
      id: "22222222-3333-4444-5555-666666666666",
      reference: "22222222",
      business_name: "Riverbend Tire",
      contact_name: "Pat",
      email: "pat@riverbend.example",
      city_name: "Ottawa",
      region: "ON",
      city_matched: true,
      city_status: "coming_soon",
      status: "pending",
    },
    local_demand: { days: 30, city: "Ottawa", city_status: "coming_soon", total_asked: 0, sizes: [] },
    message: "We received your request.",
  });

  await renderPage();
  const jump = container.querySelector('[data-testid="for-shops-jump-form"]');
  expect(jump).not.toBeNull();
  expect(jump.getAttribute("href")).toBe("#shop-apply-form");
  expect(container.querySelector("#shop-apply-form")).not.toBeNull();

  await act(async () => {
    setInput('[data-testid="shop-apply-business"]', "Riverbend Tire");
    setInput('[data-testid="shop-apply-contact"]', "Pat");
    setInput('[data-testid="shop-apply-email"]', "pat@riverbend.example");
    setInput('[data-testid="shop-apply-city"]', "Ottawa");
    setInput('[data-testid="shop-apply-region"]', "ON");
  });
  await act(async () => {
    container.querySelector('[data-testid="shop-apply-form"]').dispatchEvent(
      new Event("submit", { bubbles: true, cancelable: true }),
    );
  });

  const success = container.querySelector('[data-testid="shop-apply-success"]');
  expect(success).not.toBeNull();
  expect(container.querySelector('[data-testid="shop-apply-ref"]').textContent).toContain("22222222");
  expect(success.textContent).toMatch(/private onboarding link/i);
});

test("AG-0281: renders both conversion visuals in hero and beside the onboarding form with accessible alt text", async () => {
  await renderPage();
  const bayFigure = container.querySelector('[data-testid="for-shops-visual-bay"]');
  const arrivalFigure = container.querySelector('[data-testid="for-shops-visual-arrival"]');
  expect(bayFigure).not.toBeNull();
  expect(arrivalFigure).not.toBeNull();

  const bayImg = bayFigure.querySelector("img");
  const arrivalImg = arrivalFigure.querySelector("img");
  expect(bayImg.getAttribute("src")).toBe("/images/for-shops/shop-desk-bay-lift.webp");
  expect(bayImg.getAttribute("alt")).toMatch(/confirmed/i);
  expect(arrivalImg.getAttribute("src")).toBe("/images/for-shops/driver-phone-arrival-ref.webp");
  expect(arrivalImg.getAttribute("alt")).toMatch(/arrival code/i);
});

test("AG-0284: the loop section and the counter card show their workflow illustrations", async () => {
  await renderPage();
  const loopFigure = container.querySelector('[data-testid="for-shops-visual-loop"]');
  const confirmFigure = container.querySelector('[data-testid="for-shops-visual-confirm"]');
  expect(loopFigure).not.toBeNull();
  expect(confirmFigure).not.toBeNull();

  const loopImg = loopFigure.querySelector("img");
  const confirmImg = confirmFigure.querySelector("img");
  expect(loopImg.getAttribute("src")).toBe("/images/shops/shop-phone-snap-rack.webp");
  expect(loopImg.getAttribute("alt")).toMatch(/rack/i);
  expect(confirmImg.getAttribute("src")).toBe("/images/shops/shop-one-tap-confirm.webp");
  expect(confirmImg.getAttribute("alt")).toMatch(/confirm/i);
});

test("used inventory is not asserted unless the shop explicitly selects it", async () => {
  await renderPage();
  const used = container.querySelector('[data-testid="shop-apply-used"]');
  expect(used).not.toBeNull();
  expect(used.checked).toBe(false);
});

test("the jump link carries focus to the form it scrolls to", async () => {
  await renderPage();

  const link = container.querySelector('[data-testid="for-shops-jump-form"]');
  const form = container.querySelector("#shop-apply-form");
  expect(form).not.toBeNull();
  expect(form.getAttribute("tabindex")).toBeNull();

  await act(async () => {
    link.dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true }));
  });

  // The browser scrolls a fragment link on its own, but leaves the cursor behind; a keyboard or
  // screen-reader reader then sits at the form without being on it.
  expect(document.activeElement).toBe(form);
  expect(form.getAttribute("tabindex")).toBe("-1");
});
