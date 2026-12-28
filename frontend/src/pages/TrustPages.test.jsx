import React, { act } from "react";
import axios from "axios";
import { createRoot } from "react-dom/client";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { SiteProvider } from "@/context/SiteContext";
import ContactPage from "@/pages/ContactPage";
import PrivacyPage from "@/pages/PrivacyPage";
import TermsPage from "@/pages/TermsPage";

jest.mock("axios");

let container;
let root;

beforeEach(() => {
  jest.clearAllMocks();
  window.sessionStorage.clear();
  axios.get.mockImplementation((url) => {
    if (url.endsWith("/public/config")) return Promise.resolve({ data: { preview_enabled: false, site_indexing_enabled: false } });
    if (url.endsWith("/public/locations")) {
      return Promise.resolve({ data: { cities: [{ slug: "hamilton", name: "Hamilton", launch_status: "live", indexable: false, subareas: [] }] } });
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
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={[path]}>
        <SiteProvider>
          <Routes>
            <Route path="/privacy" element={<PrivacyPage />} />
            <Route path="/terms" element={<TermsPage />} />
            <Route path="/contact" element={<ContactPage />} />
          </Routes>
        </SiteProvider>
      </MemoryRouter>,
    );
  });
  await act(async () => { await Promise.resolve(); });
};

test("privacy page renders with no-tracking and browser-only guarantees", async () => {
  await renderAt("/privacy");
  expect(container.querySelector('[data-testid="privacy-page"]')).not.toBeNull();
  expect(container.textContent).toContain("stay in your browser only");
  expect(container.textContent).toContain("No tracking");
});

test("terms page renders both driver and partner shop sections with exact fee terms", async () => {
  await renderAt("/terms");
  expect(container.querySelector('[data-testid="terms-drivers"]')).not.toBeNull();
  expect(container.querySelector('[data-testid="terms-shops"]')).not.toBeNull();
  expect(container.textContent).toContain("$35 per set of four");
  expect(container.textContent).toContain("$20 per pair");
  expect(container.textContent).toContain("first 2 completed installs");
  expect(container.textContent).toContain("$0 listing fee");
});

test("contact page renders direct email and driver match CTA", async () => {
  await renderAt("/contact");
  expect(container.querySelector('[data-testid="contact-page"]')).not.toBeNull();
  expect(container.querySelector('[data-testid="contact-email-link"]')).not.toBeNull();
  expect(container.querySelector('[data-testid="contact-start-match"]').getAttribute("href")).toBe("/tire-match");
});
