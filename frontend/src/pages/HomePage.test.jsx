import React, { act } from "react";
import axios from "axios";
import { createRoot } from "react-dom/client";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import HomePage from "@/pages/HomePage";
import { SiteProvider } from "@/context/SiteContext";
import { HOME } from "@/constants/testIds";

jest.mock("axios");

let container;
let root;

beforeEach(() => {
  jest.clearAllMocks();
  window.sessionStorage.clear();
  // The provider asks for config and locations on mount. One live city keeps the page in its
  // ordinary state; neither answer matters to the links under test.
  axios.get.mockImplementation((url) => {
    if (url.endsWith("/public/config")) return Promise.resolve({ data: { preview_enabled: false } });
    if (url.endsWith("/public/locations")) {
      return Promise.resolve({ data: { cities: [{ slug: "hamilton", name: "Hamilton", status: "live" }] } });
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

const render = async (path = "/") => {
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={[path]}>
        <SiteProvider>
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/access" element={<p data-testid="access-page">Get in</p>} />
          </Routes>
        </SiteProvider>
      </MemoryRouter>,
    );
  });
  await act(async () => { await Promise.resolve(); });
};

const href = (testId) => container.querySelector(`[data-testid="${testId}"]`).getAttribute("href");

test("the landing page carries both doors and names the side in the URL", async () => {
  await render();

  // One link for a shop, one for the desk, both pointed at the only page that can mint a link.
  expect(href(HOME.signInShop)).toBe("/access?mode=shop");
  expect(href(HOME.signInDesk)).toBe("/access?mode=desk");
  expect(container.querySelector(`[data-testid="${HOME.signInRegion}"]`)).not.toBeNull();
});

test("shop sign-in opens the access page", async () => {
  await render();

  await act(async () => {
    container.querySelector(`[data-testid="${HOME.signInShop}"]`).dispatchEvent(
      new MouseEvent("click", { bubbles: true, cancelable: true, button: 0 }),
    );
  });
  await act(async () => { await Promise.resolve(); });

  expect(container.querySelector('[data-testid="access-page"]')).not.toBeNull();
});

test("AG-0284: the all-in price card shows the bundle illustration beside the itemised list", async () => {
  await render();
  const figure = container.querySelector('[data-testid="home-visual-all-in"]');
  expect(figure).not.toBeNull();

  const img = figure.querySelector("img");
  expect(img.getAttribute("src")).toBe("/images/driver/all-in-price-bundle.webp");
  expect(img.getAttribute("alt")).toMatch(/all-in price/i);
  // The itemised list the illustration explains is still on the page next to it.
  expect(container.querySelector('[data-testid="home-included-list"]')).not.toBeNull();
});
