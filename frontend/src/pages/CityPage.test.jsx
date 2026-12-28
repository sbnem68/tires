import React, { act } from "react";
import axios from "axios";
import { createRoot } from "react-dom/client";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import CityPage from "@/pages/CityPage";
import { SiteProvider } from "@/context/SiteContext";
import { resetSiteAddress } from "@/lib/siteAddress";

jest.mock("axios");

let container;
let root;

beforeEach(() => {
  jest.clearAllMocks();
  window.sessionStorage.clear();
  // The site's own address is asked once per page load, so each case starts without an answer.
  resetSiteAddress();
  // Toronto as the review seed really has it: a listed city that has not launched, so the page is
  // reachable and honest about not taking requests yet.
  axios.get.mockImplementation((url) => {
    if (url.endsWith("/public/config")) return Promise.resolve({ data: { preview_enabled: false } });
    if (url.endsWith("/public/locations")) {
      return Promise.resolve({
        data: {
          cities: [
            { slug: "ottawa", name: "Ottawa", launch_status: "onboarding", indexable: false, subareas: [] },
            { slug: "toronto", name: "Toronto", launch_status: "planned", indexable: false, subareas: [] },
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

// A memory router reads `initialEntries` only when it mounts, so the key remounts it per path and a
// second `render` really navigates instead of quietly keeping the previous page.
const render = async (path = "/toronto") => {
  await act(async () => {
    root.render(
      <MemoryRouter key={path} initialEntries={[path]}>
        <SiteProvider>
          <Routes>
            <Route path="/:citySlug/tires/:sizeSlug" element={<CityPage />} />
            <Route path="/:citySlug" element={<CityPage />} />
          </Routes>
        </SiteProvider>
      </MemoryRouter>,
    );
  });
  await act(async () => { await Promise.resolve(); });
};

test("the Toronto page renders as its own city", async () => {
  await render();

  const page = container.querySelector('[data-testid="city-page"]');
  expect(page).not.toBeNull();
  expect(page.getAttribute("data-city-slug")).toBe("toronto");
  expect(page.getAttribute("data-city-state")).toBe("coming_soon");
  expect(container.textContent).toContain("Toronto");
});

test("the Toronto page keeps the shared how-it-works section", async () => {
  await render();

  expect(container.querySelector('[data-testid="how-it-works-section"]')).not.toBeNull();
  expect(container.querySelector('[data-testid="how-it-works-find-tire"]')).not.toBeNull();
  expect(container.querySelector('[data-testid="city-offer-wall"]')).toBeNull();
});

test("a live city page renders the blind weekly verified rack wall with a 1-tap ask CTA and no shop directory links", async () => {
  axios.get.mockImplementation((url) => {
    if (url.endsWith("/public/config")) {
      return Promise.resolve({ data: { preview_enabled: false, site_indexing_enabled: true, site_url: "https://tires4today.ca" } });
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
              subareas: [{ slug: "westdale", name: "Westdale" }],
            },
          ],
        },
      });
    }
    if (url.endsWith("/public/cities/hamilton/offers")) {
      return Promise.resolve({
        data: {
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
              shop_name: "Verified Partner · Hamilton (L8E)",
              shop_slug: null,
              partner_area: "Hamilton (L8E)",
              shop_identity_hidden: true,
              includes: ["4 tires", "Mounting", "Balancing", "Disposal", "Taxes"],
              availability_note: '8/32" (~80% tread)',
              photos: [],
            },
          ],
          available_sizes: ["225/65R17"],
          counts: { total: 1, pair: 0, set_of_4: 1, new: 0, used: 1 },
        },
      });
    }
    return Promise.resolve({ data: {} });
  });

  await render("/hamilton");
  const wall = container.querySelector('[data-testid="city-offer-wall"]');
  expect(wall).not.toBeNull();
  expect(wall.textContent).toContain("225/65R17");
  expect(wall.textContent).toContain("$440");
  expect(wall.textContent).toContain("Verified Partner · Hamilton (L8E)");
  expect(wall.textContent).toContain("Shop name & address unlocked on booking");
  expect(wall.textContent).toContain("Westdale");
  expect(container.querySelector('[data-testid="city-wall-shop-link-offer-ham-1"]')).toBeNull();
  expect(wall.innerHTML).not.toContain("/hamilton/shops/");
  expect(container.querySelector('[data-testid="city-wall-ask-offer-ham-1"]').getAttribute("href")).toContain(
    "/tire-match?city=hamilton&offer=offer-ham-1",
  );

  await render("/hamilton/tires/225-65r17");
  expect(container.querySelector('[data-testid="hero-title"]').textContent).toContain("225/65R17 Tires Installed in Hamilton");
  expect(document.head.querySelector('link[rel="canonical"]')?.getAttribute("href")).toBe(
    "https://tires4today.ca/hamilton/tires/225-65r17",
  );
});
