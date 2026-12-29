import React, { act } from "react";
import axios from "axios";
import { createRoot } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import { SiteProvider } from "@/context/SiteContext";
import NotFoundPage from "@/pages/NotFoundPage";

jest.mock("axios");

let container;
let root;

beforeEach(() => {
  axios.get.mockImplementation((url) => {
    if (url.endsWith("/public/config")) {
      return Promise.resolve({ data: { preview_enabled: false, site_indexing_enabled: false } });
    }
    if (url.endsWith("/public/locations")) {
      return Promise.resolve({ data: { cities: [] } });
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

const renderPage = async (path = "/no-such-page") => {
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={[path]}>
        <SiteProvider>
          <NotFoundPage />
        </SiteProvider>
      </MemoryRouter>,
    );
  });
  await act(async () => {
    await Promise.resolve();
  });
};

describe("the not-found page", () => {
  it("tells a shop it is in the right place and links it to the lander", async () => {
    await renderPage();
    const link = container.querySelector('[data-testid="not-found-shop-link"]');
    expect(container.querySelector('[data-testid="not-found-shop-line"]')).not.toBeNull();
    expect(link).not.toBeNull();
    expect(link.getAttribute("href")).toBe("/for-shops");
    expect(link.textContent).toMatch(/local partner/i);
  });

  it("keeps the driver's way out", async () => {
    await renderPage();
    expect(container.querySelector('[data-testid="not-found-choose-city-button"]')).not.toBeNull();
  });
});
