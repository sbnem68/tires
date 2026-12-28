import React, { act } from "react";
import axios from "axios";
import { createRoot } from "react-dom/client";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import PublicShopPage from "@/pages/PublicShopPage";
import { SiteProvider } from "@/context/SiteContext";

jest.mock("axios");

let container;
let root;

beforeEach(() => {
  jest.clearAllMocks();
  window.sessionStorage.clear();
  document.head.querySelectorAll('script[type="application/ld+json"]').forEach((el) => el.remove());
  document.head.querySelectorAll('meta[property^="og:"]').forEach((el) => el.remove());
  axios.get.mockImplementation((url) => {
    if (url.endsWith("/public/config")) {
      return Promise.resolve({
        data: { preview_enabled: false, site_indexing_enabled: true, site_url: "https://tires4today.ca" },
      });
    }
    if (url.endsWith("/public/locations")) {
      return Promise.resolve({
        data: {
          cities: [
            {
              slug: "hamilton",
              name: "Hamilton",
              province_code: "ON",
              launch_status: "live",
              indexable: true,
              subareas: [{ slug: "westdale", name: "Westdale" }, { slug: "barton", name: "Barton" }],
            },
          ],
        },
      });
    }
    if (url.endsWith("/public/cities/hamilton/shops/steel-city-tires")) {
      return Promise.resolve({
        data: {
          city: {
            slug: "hamilton",
            name: "Hamilton",
            province_code: "ON",
            launch_status: "live",
            indexable: true,
            subareas: [{ slug: "westdale", name: "Westdale" }, { slug: "barton", name: "Barton" }],
          },
          shop: {
            name: "Steel City Tires",
            slug: "steel-city-tires",
            sells_used_tires: true,
          },
          available_sizes: ["225/65R17"],
          offers: [
            {
              id: "offer-ham-1",
              package_type: "set_of_4",
              package_label: "Set of 4",
              brand: "Michelin",
              tire_size: "225/65R17",
              tire_type: "all_season",
              condition: "used",
              price_all_in_cents: 44000,
              shop_name: "Steel City Tires",
              shop_slug: "steel-city-tires",
              includes: ["4 tires", "Mounting", "Balancing", "Disposal", "Taxes"],
              availability_note: '8/32" (~80% tread)',
              photos: [{ id: "p1", url: "/api/public/offers/offer-ham-1/photos/p1" }],
            },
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

test("public shop showcase page renders verified rack offers, local SEO markup, and $0-fee deep links without leaking street address", async () => {
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={["/hamilton/shops/steel-city-tires"]}>
        <SiteProvider>
          <Routes>
            <Route path="/:citySlug/shops/:shopSlug" element={<PublicShopPage />} />
          </Routes>
        </SiteProvider>
      </MemoryRouter>,
    );
  });
  await act(async () => { await Promise.resolve(); });
  await act(async () => { await Promise.resolve(); });

  expect(container.querySelector('[data-testid="public-shop-heading"]').textContent).toContain("Steel City Tires");
  expect(container.textContent).toContain("225/65R17");
  expect(container.textContent).toContain("$440");
  expect(container.textContent).toContain("Westdale");
  expect(container.textContent).toContain("street address and phone are shared once your visit is booked");

  const askHref = container.querySelector('[data-testid="public-shop-ask-offer-ham-1"]').getAttribute("href");
  expect(askHref).toContain("/tire-match?city=hamilton&shop=steel-city-tires&offer=offer-ham-1&source=shop_link");

  const canonical = document.head.querySelector('link[rel="canonical"]')?.getAttribute("href");
  expect(canonical).toBe("https://tires4today.ca/hamilton/shops/steel-city-tires");
  const robots = document.head.querySelector('meta[name="robots"]')?.getAttribute("content");
  expect(robots).toBe("noindex, nofollow");
  const jsonLd = document.head.querySelector('script[type="application/ld+json"][data-t4t-seo="true"]');
  expect(jsonLd).not.toBeNull();
  expect(jsonLd.textContent).toContain("AutoRepair");
  expect(jsonLd.textContent).toContain("Steel City Tires");
});
