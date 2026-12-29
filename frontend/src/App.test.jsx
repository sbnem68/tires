import React, { act } from "react";
import axios from "axios";
import { createRoot } from "react-dom/client";
import App from "@/App";

jest.mock("axios");

// Every path a shop arrives on. A guessed one must still reach the lander, because the visitor most
// likely to convert is the one holding a flyer with the wrong URL, and /:citySlug used to answer it
// with a city page named after the guess (docs/SHOP_CONVERSION_AUDIT.md G2).
const SHOP_INTENT_PATHS = [
  "/for-shops",
  "/shops",
  "/partners",
  "/list-your-shop",
  "/join",
  "/join-us",
  "/apply",
  "/onboarding",
  "/signup",
  "/register",
];

let container;
let root;

beforeEach(() => {
  window.sessionStorage.clear();
  axios.get.mockImplementation((url) => {
    if (url.endsWith("/public/config")) {
      return Promise.resolve({ data: { preview_enabled: false, site_indexing_enabled: false } });
    }
    if (url.endsWith("/public/locations")) {
      return Promise.resolve({
        data: {
          cities: [
            { slug: "hamilton", name: "Hamilton", province_code: "ON", launch_status: "live", indexable: false, subareas: [] },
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

const renderAt = async (path) => {
  window.history.pushState({}, "", path);
  await act(async () => {
    root.render(<App />);
  });
  await act(async () => {
    await Promise.resolve();
  });
};

const byTestId = (id) => container.querySelector(`[data-testid="${id}"]`);

describe("shop-intent URL aliases", () => {
  test.each(SHOP_INTENT_PATHS)("%s reaches the shop lander", async (path) => {
    await renderAt(path);
    expect(byTestId("for-shops-page")).not.toBeNull();
    expect(byTestId("not-found-page")).toBeNull();
  });

  it("does not take a real city route away from the city page", async () => {
    await renderAt("/hamilton");
    expect(byTestId("for-shops-page")).toBeNull();
    expect(
      container.querySelector(
        '[data-testid="city-page"], [data-testid="city-loading"], [data-testid="city-error"]',
      ),
    ).not.toBeNull();
  });

  it("sends an unknown path to the not-found page, which points a shop at the lander", async () => {
    await renderAt("/not-a-real-page-xyz");
    expect(byTestId("not-found-page")).not.toBeNull();
    expect(byTestId("not-found-shop-link").getAttribute("href")).toBe("/for-shops");
  });
});
