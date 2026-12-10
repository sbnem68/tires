import React, { act } from "react";
import axios from "axios";
import { createRoot } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import { LiveHero } from "@/components/site/CityHero";
import { SiteProvider } from "@/context/SiteContext";

jest.mock("axios");

let container;
let root;

beforeEach(() => {
  jest.clearAllMocks();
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

const city = { slug: "hamilton", name: "Hamilton", status: "live" };

test("the hero's trust line claims a check, never a booking", async () => {
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={["/hamilton"]}>
        <SiteProvider>
          <LiveHero city={city} />
        </SiteProvider>
      </MemoryRouter>,
    );
  });
  await act(async () => { await Promise.resolve(); });

  const line = container.querySelector('[data-testid="hero-trust-line"]').textContent;
  expect(line).toContain("Checked with the shop before you decide");
  expect(line).not.toMatch(/book/i);
});
