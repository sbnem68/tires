import React, { act } from "react";
import { createRoot } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import AdminShopsPage from "@/pages/AdminShopsPage";
import { adminIssueIntakeLink, adminIssueIntakeLinks, adminListShops, adminSendWelcome, adminUpdateShop } from "@/lib/shopsApi";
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
  adminIssueIntakeLinks: jest.fn(),
  adminSendWelcome: jest.fn(),
  adminListProspectCities: jest.fn(),
}));

const SHOP = {
  id: "shop-1",
  name: "Real Tire Co",
  city: "Hamilton",
  city_slug: "hamilton",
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

const SHOP_MISSING = {
  id: "shop-2",
  name: "Northside Tyres",
  city: "Milton",
  city_slug: "milton",
  status: "active",
  email: "",
  phone: "+19055550999",
  install_capacity_per_day: null,
  active_offers: 0,
  confirmed_this_week: 0,
  stale_offers: 0,
  showing: 0,
  not_showing_reason: null,
  has_intake_link: false,
  intake_url: null,
};

let container;
let root;

const flush = async () => {
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 0));
  });
};

const render = async (url = "/admin/shops") => {
  container = document.createElement("div");
  document.body.appendChild(container);
  root = createRoot(container);
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={[url]}>
        <AdminShopsPage />
      </MemoryRouter>,
    );
  });
  // The list loads itself on mount; the token gate has already run in the real app.
  await flush();
};

const q = (selector) => container.querySelector(selector);
const qa = (selector) => [...container.querySelectorAll(selector)];

const setValue = async (selector, value) => {
  const element = q(selector);
  const setter = Object.getOwnPropertyDescriptor(element.constructor.prototype, "value")?.set;
  await act(async () => {
    if (setter) setter.call(element, value);
    else element.value = value;
    element.dispatchEvent(new Event("input", { bubbles: true }));
    element.dispatchEvent(new Event("change", { bubbles: true }));
  });
  await flush();
};

const clickEl = async (element) => {
  await act(async () => element.click());
  await flush();
};

const click = async (selector) => {
  const element = q(selector);
  if (!element) throw new Error(`Missing element: ${selector}`);
  await clickEl(element);
};

const openRow = async (index = 0) => {
  const buttons = qa('[data-testid="admin-shop-edit"]');
  if (!buttons[index]) throw new Error(`Missing row ${index}`);
  await clickEl(buttons[index]);
};

beforeEach(() => {
  signIn("secret");
  jest.clearAllMocks();
  adminListShops.mockResolvedValue({ shops: [SHOP, SHOP_MISSING], count: 2 });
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

test("the list loads on its own, one line per shop, and says what stops each one", async () => {
  await render();
  expect(qa('[data-testid="admin-shop"]')).toHaveLength(2);
  const names = qa('[data-testid="admin-shop-name"]').map((node) => node.textContent);
  expect(names).toEqual(["Northside Tyres", "Real Tire Co"]);
  const needs = qa('[data-testid="admin-shop-need"]').map((node) => node.textContent);
  expect(needs).toContain("No link yet");
  expect(needs).toContain("Prices not showing");
  // The count above the table states the whole list, not the page of it.
  expect(q('[data-testid="admin-shops-count"]').textContent).toContain("2 shops");
});

test("a shop with nothing in its way reads as ready, and a shop with no price a driver can see says so", async () => {
  const ready = { ...SHOP, id: "shop-3", name: "Ready Tyres", status: "active", showing: 2, active_offers: 2 };
  const noPrice = { ...SHOP, id: "shop-4", name: "Blank Slate Tyres", status: "active", showing: 0, active_offers: 0 };
  adminListShops.mockResolvedValue({ shops: [ready, noPrice], count: 2 });
  await render();
  const rows = qa('[data-testid="admin-shop"]');
  const names = qa('[data-testid="admin-shop-name"]').map((node) => node.textContent);
  const needs = qa('[data-testid="admin-shop-need"]').map((node) => node.textContent);
  expect(rows).toHaveLength(2);
  // The row's next step uses the same four gates as the shop's own page, so a shop holding no price at
  // all is named rather than being called ready or left under a bucket that never matched it.
  expect(needs[names.indexOf("Ready Tyres")]).toBe("Ready to receive leads");
  expect(needs[names.indexOf("Blank Slate Tyres")]).toBe("No price a driver can see");
});

test("a signed shop shows its link ready to send once its row is open", async () => {
  await render();
  await openRow(1); // Real Tire Co sits second by name
  const link = q('[data-testid="admin-shop-link"]');
  expect(link.value).toBe("https://t4.up.railway.app/shop/tok_123");
  expect(q('[data-testid="admin-shop-issue"]').textContent).toContain("New link");
});

test("only the row being worked is open at a time", async () => {
  await render();
  await openRow(0);
  expect(qa('[data-testid="admin-shop-link"]')).toHaveLength(1);
  await openRow(1);
  expect(qa('[data-testid="admin-shop-link"]')).toHaveLength(1);
  expect(q('[data-testid="admin-shop-link"]').value).toBe("https://t4.up.railway.app/shop/tok_123");
});

test("a shop whose prices cannot show says why, and how many are published", async () => {
  await render();
  await openRow(1);
  expect(q('[data-testid="admin-shop-hidden"]').textContent).toContain("no price can show yet");
  // Real Tire Co is the second row by name, and its line says what a driver can see of its two prices.
  expect(qa('[data-testid="admin-shop-counts"]')[1].textContent).toContain("0 of 2");
});

test("switching a shop active is the launch switch, and saves the capacity beside it", async () => {
  await render();
  await openRow(1);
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
  await openRow(1);
  await click('[data-testid="admin-shop-send"]');

  expect(adminSendWelcome).toHaveBeenCalledWith("secret", "shop-1");
  expect(q('[data-testid="admin-shop-notice"]').textContent).toContain("owner@realtire.example");
  // Sending is a reminder, never a new link: the page the shop may already have open still works.
  expect(adminIssueIntakeLink).not.toHaveBeenCalled();
  expect(q('[data-testid="admin-shop-link"]').value).toBe("https://t4.up.railway.app/shop/tok_123");
});

test("a new link replaces the one on screen and says the old one stopped working", async () => {
  await render();
  await openRow(1);
  await click('[data-testid="admin-shop-issue"]');
  expect(adminIssueIntakeLink).toHaveBeenCalledWith("secret", "shop-1");
  expect(q('[data-testid="admin-shop-link"]').value).toBe("https://t4.up.railway.app/shop/new_tok");
  expect(q('[data-testid="admin-shop-notice"]').textContent).toContain("old one stopped working");
});

test("a shop is told about a size drivers asked for and it does not list", async () => {
  adminListShops.mockResolvedValue({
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
  await openRow(0);
  const line = q('[data-testid="admin-shop-demand"]').textContent;
  expect(line).toContain("11 drivers in Hamilton asked for 205/55R16");
  expect(line).toContain("changed 1 price itself this week");
  expect(line).toContain("Live since 2026-12-02");
});

test("a quiet shop shows no extra line", async () => {
  await render();
  await openRow(0);
  expect(q('[data-testid="admin-shop-demand"]')).toBeNull();
});

test("the blocker buckets filter the list to the shops that have that problem", async () => {
  await render();
  await click('[data-testid="admin-shops-bucket-no_link"]');
  expect(qa('[data-testid="admin-shop-name"]')).toHaveLength(1);
  expect(q('[data-testid="admin-shop-name"]').textContent).toBe("Northside Tyres");
  expect(q('[data-testid="admin-shops-count"]').textContent).toContain("1 of 2 shops");
  // Pressing the same bucket again releases the filter.
  await click('[data-testid="admin-shops-bucket-no_link"]');
  expect(qa('[data-testid="admin-shop-name"]')).toHaveLength(2);
});

test("search, city and status narrow the list, and clear resets all three", async () => {
  await render();
  await setValue('[data-testid="admin-shops-filter-search"]', "hamilton");
  expect(qa('[data-testid="admin-shop-name"]')).toHaveLength(1);
  expect(q('[data-testid="admin-shop-name"]').textContent).toBe("Real Tire Co");

  await setValue('[data-testid="admin-shops-filter-search"]', "");
  await setValue('[data-testid="admin-shops-filter-city"]', "milton");
  expect(q('[data-testid="admin-shop-name"]').textContent).toBe("Northside Tyres");

  await click('[data-testid="admin-shops-clear"]');
  expect(qa('[data-testid="admin-shop-name"]')).toHaveLength(2);

  await setValue('[data-testid="admin-shops-filter-status"]', "active");
  expect(qa('[data-testid="admin-shop-name"]')).toHaveLength(1);
  expect(q('[data-testid="admin-shop-name"]').textContent).toBe("Northside Tyres");
});

test("a filter that matches nothing says so instead of showing an empty table", async () => {
  await render();
  await setValue('[data-testid="admin-shops-filter-search"]', "no such shop");
  expect(q('[data-testid="admin-shop"]')).toBeNull();
  expect(q('[data-testid="admin-shops-nomatch"]').textContent).toContain("No shop matches");
});

test("the desk can give every shop without a link one, but only after a preview", async () => {
  adminIssueIntakeLinks
    .mockResolvedValueOnce({
      confirmed: false, eligible: 1, issued: 0, remaining: 1,
      message: "1 shop without a link. Nothing was issued - this is the preview.",
      shops: [{ shop_id: "shop-2", shop_name: "Northside Tyres", city: "Milton", intake_url: null }],
    })
    .mockResolvedValueOnce({
      confirmed: true, eligible: 1, issued: 1, remaining: 0,
      message: "Issued 1 link; 0 shops still without one.",
      shops: [{ shop_id: "shop-2", shop_name: "Northside Tyres", city: "Milton",
        intake_url: "https://t4.up.railway.app/shop/tok_2" }],
    });
  await render();
  // The panel counts only the shop whose row says it has no link.
  expect(q('[data-testid="admin-shops-bulk-links"]').textContent).toContain("no link yet");
  await click('[data-testid="admin-shops-issue-links"]');
  expect(q('[data-testid="admin-shops-issue-preview"]').textContent).toContain("Nothing was issued");
  expect(adminIssueIntakeLinks).toHaveBeenLastCalledWith("secret", { confirm: false });
  await click('[data-testid="admin-shops-issue-links-confirm"]');
  expect(q('[data-testid="admin-shops-issue-notice"]').textContent).toContain("Issued 1 link");
  expect(q('[data-testid="admin-shops-copy-links"]').textContent).toContain("Copy 1 link");
  expect(adminIssueIntakeLinks).toHaveBeenLastCalledWith("secret", { confirm: true });
});

test("nothing is issued until the operator presses the second time", async () => {
  adminIssueIntakeLinks.mockResolvedValueOnce({
    confirmed: false, eligible: 1, issued: 0, remaining: 1,
    message: "1 shop without a link. Nothing was issued - this is the preview.", shops: [],
  });
  await render();
  await click('[data-testid="admin-shops-issue-links"]');
  await click('[data-testid="admin-shops-issue-links-cancel"]');
  expect(adminIssueIntakeLinks).toHaveBeenCalledTimes(1);
  expect(adminIssueIntakeLinks.mock.calls.every(([, options]) => options.confirm === false)).toBe(true);
  expect(q('[data-testid="admin-shops-issue-preview"]')).toBeNull();
});

test("a live shop already showing prices without a link is not bucketed as blocked under No link yet", async () => {
  adminListShops.mockResolvedValueOnce({
    shops: [
      { ...SHOP, id: "shop-live", status: "active", showing: 2, has_intake_link: false, intake_url: null },
    ],
    count: 1,
  });
  await render();
  // The count is the first thing inside each bucket button, so read it rather than the label.
  expect(q('[data-testid="admin-shops-bucket-no_link"]').textContent.startsWith("0")).toBe(true);
  expect(q('[data-testid="admin-shops-bucket-live"]').textContent.startsWith("1")).toBe(true);
});

test("a shop deep link remains visible when its row sorts beyond page one", async () => {
  const shops = Array.from({ length: 30 }, (_, i) => ({ ...SHOP, id: `s${i}`, name: `A Shop ${String(i).padStart(2, "0")}` }));
  shops.push({ ...SHOP, id: "target-shop", name: "Z Target Shop" });
  adminListShops.mockResolvedValue({ shops, count: shops.length });
  await render("/admin/shops?shop=target-shop");
  expect(container.textContent).toContain("Z Target Shop");
  expect(container.querySelector('[data-testid="admin-shop-link"]')).not.toBeNull();
});
