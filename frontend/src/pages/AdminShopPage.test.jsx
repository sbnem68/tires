import { act } from "react";
import { createRoot } from "react-dom/client";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import AdminShopPage from "@/pages/AdminShopPage";

const signIn = (token = "secret") =>
  window.sessionStorage.setItem(
    "t4t.admin.session",
    JSON.stringify({ token, name: "Test Operator", role: "operator", email: "" })
  );

jest.mock("@/lib/shopsApi", () => ({ adminGetShop: jest.fn() }));

const { adminGetShop } = require("@/lib/shopsApi");

const SHOP = {
  id: "shop-1",
  name: "Mountain Tire Centre",
  city: "Hamilton",
  city_slug: "hamilton",
  status: "active",
  install_capacity_per_day: 4,
  active_offers: 6,
  showing: 5,
  has_intake_link: true,
  email: "shop@example.com",
  not_showing_reason: "",
  went_live_at: "2026-11-20T12:00:00+00:00",
  history: {
    checked_at: "2026-12-10T20:00:00+00:00",
    counts: { asks_sent: 3, quotes_sent: 2, quotes_accepted: 1, bookings: 1, installs: 1, open_requests: 1 },
    open_leads: [{
      id: "lead-1", reference: "T4T-4821", status: "quoted", city: "Hamilton", need_label: "4 tires",
      tire_size: "205/55R16", created_at: "2026-12-09T12:00:00+00:00",
      asked_at: "2026-12-09T13:00:00+00:00", released: false,
    }],
    recent_quotes: [{
      id: "quote-1", lead_reference: "T4T-4821", status: "sent", package_type: "set_of_4",
      tire_size: "205/55R16", price_all_in_cents: 55900, sent_at: "2026-12-09T14:00:00+00:00",
      accepted_at: null, expires_at: "2026-12-12T14:00:00+00:00", is_demo: false,
    }],
    activity: [
      { at: "2026-12-09T14:00:00+00:00", type: "quote_sent", label: "Price sent to the driver",
        lead_reference: "T4T-4821", actor: "operator", notes: null },
      { at: "2026-12-09T13:00:00+00:00", type: "shop_alert_sent", label: "Ask sent",
        lead_reference: "T4T-4821", actor: "operator", notes: null },
    ],
  },
};

let container;
let root;

beforeEach(() => {
  signIn();
  adminGetShop.mockResolvedValue(SHOP);
  container = document.createElement("div");
  document.body.appendChild(container);
  root = createRoot(container);
});

afterEach(() => {
  act(() => root.unmount());
  container.remove();
  window.sessionStorage.clear();
  jest.clearAllMocks();
});

const render = async () => {
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={["/admin/shops/shop-1"]}>
        <Routes>
          <Route path="/admin/shops/:shopId" element={<AdminShopPage />} />
        </Routes>
      </MemoryRouter>,
    );
  });
};

test("one shop reads as one shop: its name, its state and its counts", async () => {
  await render();
  expect(adminGetShop).toHaveBeenCalledWith("secret", "shop-1");
  expect(container.querySelector('[data-testid="shop-history-name"]').textContent).toContain("Mountain Tire Centre");
  const values = [...container.querySelectorAll('[data-testid="shop-history-count"]')].map((el) => el.textContent);
  expect(values).toEqual(["1", "3", "2", "1", "1", "1"]);
});

test("an open request opens the lead's own panel, not a second copy of it", async () => {
  await render();
  const link = container.querySelector('[data-testid="shop-history-open"] a');
  expect(link.getAttribute("href")).toBe("/admin/leads?lead=lead-1");
  expect(link.textContent).toContain("T4T-4821");
});

test("a price shows what was sent and whether it was accepted", async () => {
  await render();
  const row = container.querySelector('[data-testid="shop-history-quote"]');
  expect(row.textContent).toContain("T4T-4821");
  expect(row.textContent).toContain("$559");
  expect(row.textContent).toContain("sent");
});

test("the activity is the shop's own trail, newest first", async () => {
  await render();
  const items = [...container.querySelectorAll('[data-testid="shop-history-activity"] li')];
  expect(items[0].textContent).toContain("Price sent to the driver");
  expect(items[1].textContent).toContain("Ask sent");
});

test("a shop with nothing yet says so rather than showing empty frames", async () => {
  adminGetShop.mockResolvedValue({
    ...SHOP,
    history: {
      checked_at: "2026-12-10T20:00:00+00:00",
      counts: { asks_sent: 0, quotes_sent: 0, quotes_accepted: 0, bookings: 0, installs: 0, open_requests: 0 },
      open_leads: [], recent_quotes: [], activity: [],
    },
  });
  await render();
  expect(container.querySelector('[data-testid="shop-history-open-empty"]')).not.toBeNull();
  expect(container.querySelector('[data-testid="shop-history-quotes-empty"]')).not.toBeNull();
  expect(container.querySelector('[data-testid="shop-history-activity-empty"]')).not.toBeNull();
});

test("a shop that meets every gate reads as ready to receive leads", async () => {
  await render();
  expect(container.querySelector("[data-testid='shop-readiness-state']").textContent).toBe(
    "Ready to receive leads.",
  );
  ["link", "capacity", "price", "contact"].forEach((key) => {
    expect(container.querySelector(`[data-testid='shop-readiness-${key}']`).textContent).toContain("Met");
  });
});

test("a shop missing a gate is named, counted and told why", async () => {
  adminGetShop.mockResolvedValue({ ...SHOP, email: "", phone: "" });
  await render();
  expect(container.querySelector("[data-testid='shop-readiness-state']").textContent).toBe(
    "Not ready yet — 3 of 4 gates met.",
  );
  const contact = container.querySelector("[data-testid='shop-readiness-contact']");
  expect(contact.textContent).toContain("Missing");
  expect(contact.textContent).toContain("A way to reach the shop (email or phone)");
  expect(container.querySelector("[data-testid='shop-readiness-link']").textContent).toContain("Met");
});

test("a shop that is not in the directory says so", async () => {
  adminGetShop.mockRejectedValue({ response: { status: 404 } });
  await render();
  expect(container.querySelector('[data-testid="shop-history-notice"]').textContent)
    .toContain("not in the directory");
});

test("the response record counts what happened on each ask", async () => {
  adminGetShop.mockResolvedValue({
    ...SHOP,
    history: {
      ...SHOP.history,
      response: {
        has_data: true, asked: 4, answered: 3, not_answered: 1, moved_on: 1,
        typical_minutes: 40, typical_label: "40 minutes",
        within_target: 2, within_target_share: 67, note: null,
      },
    },
  });
  await render();
  const section = container.querySelector('[data-testid="shop-history-response"]');
  expect(section.textContent).toContain("Asked");
  expect(section.textContent).toContain("Never answered");
  expect(section.textContent).toContain("Typical answer: 40 minutes.");
  expect(section.textContent).toContain("67% of answers came inside the mark.");
});

test("a shop nobody has asked yet says no data, never zero percent", async () => {
  adminGetShop.mockResolvedValue({
    ...SHOP,
    history: {
      ...SHOP.history,
      response: {
        has_data: false, asked: 0, answered: 0, not_answered: 0, moved_on: 0,
        typical_minutes: null, typical_label: null, within_target: null,
        within_target_share: null, note: "No data: this shop has never been asked about a request.",
      },
    },
  });
  await render();
  const section = container.querySelector('[data-testid="shop-history-response"]');
  expect(section.textContent).toContain("No data: this shop has never been asked about a request.");
  expect(section.textContent).not.toContain("0%");
});
