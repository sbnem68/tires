import React, { act } from "react";
import axios from "axios";
import { createRoot } from "react-dom/client";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import CityPage from "@/pages/CityPage";
import { SiteProvider } from "@/context/SiteContext";

jest.mock("axios");

let container;
let root;

beforeEach(() => {
  jest.clearAllMocks();
  window.sessionStorage.clear();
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

const render = async (path = "/toronto") => {
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={[path]}>
        <SiteProvider>
          <Routes>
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
});
