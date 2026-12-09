import React, { act } from "react";
import { createRoot } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import AdminShopsPage from "@/pages/AdminShopsPage";
import { adminIssueIntakeLink, adminListShops, adminSendWelcome, adminUpdateShop } from "@/lib/shopsApi";
// The token now lives in the tab's session rather than in a box on each screen, so a test signs in
// the way the gate does: once, before the screen mounts.
const signIn = (token = "secret") =>
  window.sessionStorage.setItem(
    "t4t.admin.session",
    JSON.stringify({ token, name: "Test Operator", role: "operator", email: "" })
  );

jest.mock("@/lib/shopsApi", () => ({
  adminListShops: jest.fn(),
  adminUpdateShop: jest.fn(),
  adminIssueIntakeLink: jest.fn(),
  adminSendWelcome: jest.fn(),
}));

const SHOP = {
  id: "shop-1",
  name: "Real Tire Co",
  city: "Hamilton",
  status: "onboarding",
  email: "owner@realtire.example",
  phone: "+19055550123",
  install_capacity_per_day: 4,
  active_offers: 2,
  confirmed_this_week: 2,
  stale_offers: 0,
  showing: 0,
  not_showing_reason: "The shop is onboarding, so no price can show yet.",
  has_intake_link: true,
  intake_url: "https://t4.up.railway.app/shop/tok_123",
};

let container;
let root;

const render = async () => {
  container = document.createElement("div");
  document.body.appendChild(container);
  root = createRoot(container);
  await act(async () => {
    root.render(
      <MemoryRouter>
        <AdminShopsPage />
      </MemoryRouter>,
    );
  });
};

const setValue = async (selector, value) => {
  const element = container.querySelector(selector);
  const setter = Object.getOwnPropertyDescriptor(element.constructor.prototype, "value")?.set;
  await act(async () => {
    if (setter) setter.call(element, value);
    else element.value = value;
    element.dispatchEvent(new Event("input", { bubbles: true }));
    element.dispatchEvent(new Event("change", { bubbles: true }));
  });
};

const click = async (selector) => {
  const element = container.querySelector(selector);
  if (!element) throw new Error(`Missing element: ${selector}`);
  await act(async () => element.click());
};

const load = async () => {
  await click('[data-testid="admin-shops-load"]');
};

beforeEach(() => {
  signIn("secret");
  jest.clearAllMocks();
  adminListShops.mockResolvedValue({ shops: [SHOP], count: 1 });
  adminUpdateShop.mockResolvedValue({ shop: { ...SHOP, status: "active" }, changed: ["status"] });
  adminIssueIntakeLink.mockResolvedValue({ intake_url: "https://t4.up.railway.app/shop/new_tok" });
});

afterEach(async () => {
  if (root) {
    await act(async () => root.unmount());
    root = null;
  }
  if (container?.parentNode) container.parentNode.removeChild(container);
  container = null;
});

test("a signed shop shows its link ready to send", async () => {
  await render();
  await load();
  const link = container.querySelector('[data-testid="admin-shop-link"]');
  expect(link.value).toBe("https://t4.up.railway.app/shop/tok_123");
  expect(container.querySelector('[data-testid="admin-shop-issue"]').textContent).toContain("New link");
});

test("a shop whose prices cannot show says why, and how many are published", async () => {
  await render();
  await load();
  expect(container.querySelector('[data-testid="admin-shop-hidden"]').textContent)
    .toContain("no price can show yet");
  expect(container.querySelector('[data-testid="admin-shop-counts"]').textContent)
    .toContain("0 of 2 published prices");
});

test("switching a shop active is the launch switch, and saves the capacity beside it", async () => {
  await render();
  await load();
  await setValue('[data-testid="admin-shop-capacity"]', "6");
  await click('[data-testid="admin-shop-save"]');
  expect(adminUpdateShop).toHaveBeenCalledWith("secret", "shop-1", {
    install_capacity_per_day: 6,
    email: "owner@realtire.example",
  });
});

test("the desk can email the link to the shop without copying anything", async () => {
  adminSendWelcome.mockResolvedValueOnce({
    to: "owner@realtire.example",
    intake_url: "https://t4.up.railway.app/shop/tok_123",
  });
  await render();
  await load();
  await click('[data-testid="admin-shop-send"]');

  expect(adminSendWelcome).toHaveBeenCalledWith("secret", "shop-1");
  expect(container.querySelector('[data-testid="admin-shop-notice"]').textContent)
    .toContain("owner@realtire.example");
  // Sending is a reminder, never a new link: the page the shop may already have open still works.
  expect(adminIssueIntakeLink).not.toHaveBeenCalled();
  expect(container.querySelector('[data-testid="admin-shop-link"]').value)
    .toBe("https://t4.up.railway.app/shop/tok_123");
});

test("a new link replaces the one on screen and says the old one stopped working", async () => {
  await render();
  await load();
  await click('[data-testid="admin-shop-issue"]');
  expect(adminIssueIntakeLink).toHaveBeenCalledWith("secret", "shop-1");
  expect(container.querySelector('[data-testid="admin-shop-link"]').value)
    .toBe("https://t4.up.railway.app/shop/new_tok");
  expect(container.querySelector('[data-testid="admin-shop-notice"]').textContent)
    .toContain("old one stopped working");
});

test("a shop is told about a size drivers asked for and it does not list", async () => {
  adminListShops.mockResolvedValueOnce({
    shops: [{
      ...SHOP,
      went_live_at: "2026-12-02T14:05:00+00:00",
      self_published_7d: [{ offer_id: "o1", brand: "Michelin", tire_size: "205/55R16", price_all_in_cents: 89900 }],
      demand: {
        days: 30,
        sizes: [{ tire_size: "205/55R16", drivers: 11 }],
        sentence: "11 drivers in Hamilton asked for 205/55R16 in the last 30 days and you have no price for it.",
      },
    }],
    count: 1,
  });
  await render();
  await load();
  const line = container.querySelector('[data-testid="admin-shop-demand"]').textContent;
  expect(line).toContain("11 drivers in Hamilton asked for 205/55R16");
  expect(line).toContain("changed 1 price itself this week");
  expect(line).toContain("Live since 2026-12-02");
});

test("a quiet shop shows no extra line", async () => {
  await render();
  await load();
  expect(container.querySelector('[data-testid="admin-shop-demand"]')).toBeNull();
});
