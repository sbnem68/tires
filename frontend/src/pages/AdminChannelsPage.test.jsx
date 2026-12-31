import { calculateCost } from "@/pages/AdminChannelsPage";

test("cost requires explicit valid spend and a nonzero install count", () => {
  expect(calculateCost("", 3)).toBeNull();
  expect(calculateCost("40", 0)).toBeNull();
  expect(calculateCost("-1", 1)).toBeNull();
  expect(calculateCost("1.999", 1)).toBeNull();
  expect(calculateCost("40.00", 2)).toBe("$20.00");
  expect(calculateCost("0", 2)).toBe("$0.00");
});

import React, { act } from "react";
import { createRoot } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import axios from "axios";
import AdminChannelsPage from "@/pages/AdminChannelsPage";

jest.mock("axios");
let root;
let container;
beforeEach(() => {
  window.sessionStorage.setItem("t4t.admin.session", JSON.stringify({ token: "secret", role: "operator" }));
  container = document.createElement("div"); document.body.appendChild(container); root = createRoot(container);
});
afterEach(() => { act(() => root.unmount()); container.remove(); window.sessionStorage.clear(); jest.clearAllMocks(); });

test("shows truthful unknowns, the window and no-install state", async () => {
  axios.get.mockResolvedValue({data: {window: {from: "start", to: "end"}, rows: [
    {source: null, campaign: null, origin: "tires4today", requests: 2, installs: 0},
  ]}});
  await act(async () => { root.render(<MemoryRouter><AdminChannelsPage /></MemoryRouter>); });
  expect(axios.get).toHaveBeenCalledWith(expect.stringContaining("/api/admin/channels"), expect.objectContaining({headers: {Authorization: "Bearer secret"}}));
  expect(container.textContent).toContain("Not recorded");
  expect(container.textContent).toContain("No installs yet");
  expect(container.textContent).toContain("Inputs are not saved");
  expect(container.textContent).toContain("start inclusive to end exclusive");
});

test("a failed request is not presented as empty activity", async () => {
  axios.get.mockRejectedValue({response: {status: 401}});
  await act(async () => { root.render(<MemoryRouter><AdminChannelsPage /></MemoryRouter>); });
  expect(container.querySelector('[role="alert"]').textContent).toContain("Could not load");
  expect(container.textContent).not.toContain("No recorded activity");
});

const input = (label) => container.querySelector(`[aria-label="${label}"]`);

async function buildLinks(realPrices) {
  axios.get.mockImplementation((url) => Promise.resolve({ data: url.endsWith("/links")
    ? { city: { slug: "hamilton", name: "Hamilton", launch_status: "recruiting" }, base_url: "https://example.test",
        real_price_count: realPrices, links: [{ channel: "qr", label: "QR code", campaign: "t4t-hamilton-qr-202612",
          url: "https://example.test/hamilton?source=qr", qr_svg: "<svg></svg>" }] }
    : { window: { from: "a", to: "b" }, rows: [], demo_requests_excluded: 2 } }));
  await act(async () => { root.render(<MemoryRouter><AdminChannelsPage /></MemoryRouter>); });
  await act(async () => { input("City for links").closest("form").requestSubmit(); });
}

test("links warn before spending when no real price is live, and count what was left out", async () => {
  await buildLinks(0);
  expect(container.querySelector('[data-testid="links-not-ready"]').textContent).toContain("Do not spend or publish");
  expect(container.querySelector('a[download="t4t-hamilton-qr-202612.svg"]')).not.toBeNull();
  expect(container.querySelector('[data-testid="channel-demo-excluded"]').textContent).toContain("2 requests are flagged demo");
});

test("no warning once a real price is live", async () => {
  await buildLinks(3);
  expect(container.querySelector('[data-testid="links-not-ready"]')).toBeNull();
  expect(container.textContent).toContain("3 live prices from real shops");
});

test("arrival view names the page a driver landed on and never passes a zero off as a result", async () => {
  axios.get.mockImplementation((url) => Promise.resolve({ data: url.endsWith("/links")
    ? { city: { slug: "hamilton", name: "Hamilton", launch_status: "recruiting" }, base_url: "https://example.test",
        real_price_count: 0, links: [] }
    : { window: { from: "a", to: "b" },
        rows: [{ source: null, campaign: null, origin: "tires4today", requests: 4, installs: 1 }],
        demo_requests_excluded: 0, demo_installs_excluded: 2,
        arrival_definition: "The same requests grouped by the page the driver first landed on.",
        arrival_rows: [
          { kind: "size", label: "Hamilton · 205/55R16", requests: 2, installs: 1 },
          { kind: "size", label: "Hamilton · 225/65R17", requests: 1, installs: 0 },
          { kind: "not_recorded", label: "Not recorded", requests: 1, installs: 0 },
        ],
        arrival_size_page_total: { requests: 3, installs: 1 } } }));
  await act(async () => { root.render(<MemoryRouter><AdminChannelsPage /></MemoryRouter>); });
  expect(container.querySelector('[data-testid="channel-demo-installs-excluded"]').textContent)
    .toContain("2 installs are at a demo shop and left out");
  await act(async () => { container.querySelector('[data-testid="channel-view-arrival"]').click(); });
  expect(container.textContent).toContain("Hamilton · 205/55R16");
  expect(container.textContent).toContain("Not recorded");
  expect(container.querySelector('[data-testid="arrival-size-rollup"]').textContent).toContain("All size pages");
  expect(container.textContent).toContain("No installs yet");
  expect(container.textContent).toContain("first landed on");
  await act(async () => { container.querySelector('[data-testid="channel-view-source"]').click(); });
  expect(container.textContent).toContain("Marketplace");
});
