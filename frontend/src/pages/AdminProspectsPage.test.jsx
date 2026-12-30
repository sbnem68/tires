import React, { act } from "react";
import { createRoot } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import AdminProspectsPage from "@/pages/AdminProspectsPage";
import {
  adminApproveShopApplication,
  adminListShopApplications,
  adminConvertProspect,
  adminImportProspects,
  adminListProspects,
  adminUpdateProspect,
} from "@/lib/prospectsApi";
import { adminSendWelcome } from "@/lib/shopsApi";
// The token now lives in the tab's session rather than in a box on each screen, so a test signs in
// the way the gate does: once, before the screen mounts.
const signIn = (token = "secret") =>
  window.sessionStorage.setItem(
    "t4t.admin.session",
    JSON.stringify({ token, name: "Test Operator", role: "operator", email: "" })
  );


jest.mock("@/lib/prospectsApi", () => ({
  adminApproveShopApplication: jest.fn(),
  adminListShopApplications: jest.fn(),
  adminConvertProspect: jest.fn(),
  adminImportProspects: jest.fn(),
  adminListProspects: jest.fn(),
  adminUpdateProspect: jest.fn(),
}));

jest.mock("@/lib/shopsApi", () => ({
  adminSendWelcome: jest.fn(),
}));

const CITIES = [
  { city: "Hamilton", city_slug: "hamilton", city_status: "planned", prospects: 0, contacted: 0, interested: 0, converted: 0, drivers_waiting: 3, priority: "demand_needs_shops" },
  { city: "Ottawa", city_slug: "ottawa", city_status: "onboarding", prospects: 2, contacted: 1, interested: 0, converted: 0, drivers_waiting: 1, priority: "in_progress" },
  { city: "Toronto", city_slug: "toronto", city_status: "live", prospects: 5, contacted: 5, interested: 1, converted: 1, drivers_waiting: 0, priority: "ready" },
  { city: "Kingston", city_slug: "kingston", city_status: "planned", prospects: 0, contacted: 0, interested: 0, converted: 0, drivers_waiting: 0, priority: "not_started" },
];

const PROSPECTS = [
  { id: "p1", business_name: "Bytown Commercial Tires", city: "Ottawa", address: "3165 Swansea Crescent", phone: "(613) 262-0987", email: "hello@bytowntires.com", website: "https://bytowntires.com/", contact_status: "not_contacted", notes: "Rating 5 (52 reviews)" },
  { id: "p2", business_name: "Noor tires", city: "Ottawa", phone: "(613) 889-6394", website: "https://www.facebook.com/noortires", social_source: "Facebook", contact_status: "contacted", notes: "Sells used tires" },
];

let container;
let root;

const render = async () => {
  container = document.createElement("div");
  document.body.appendChild(container);
  root = createRoot(container);
  await act(async () => {
    root.render(
      <MemoryRouter>
        <AdminProspectsPage />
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

// A file input cannot be set by value, so a stand-in File is attached the way the browser does it.
const chooseFile = async (text, name = "shops.csv") => {
  const element = container.querySelector('[data-testid="admin-prospects-file"]');
  const file = { name, text: async () => text };
  Object.defineProperty(element, "files", { value: [file], configurable: true });
  await act(async () => {
    element.dispatchEvent(new Event("change", { bubbles: true }));
  });
};

const click = async (selector) => {
  const element = container.querySelector(selector);
  await act(async () => element.click());
};

beforeEach(() => {
  signIn("secret");
  jest.clearAllMocks();
  adminListProspects.mockResolvedValue({ prospects: PROSPECTS, count: 2, cities: CITIES });
  adminListShopApplications.mockResolvedValue({ applications: [] });
  adminUpdateProspect.mockResolvedValue({});
  adminConvertProspect.mockResolvedValue({ shop: { id: "s1", status: "onboarding" } });
});

afterEach(async () => {
  if (root) {
    await act(async () => root.unmount());
    root = null;
  }
  if (container?.parentNode) container.parentNode.removeChild(container);
  container = null;
});

test("a signed-in tab loads the call list without asking for a token", async () => {
  await render();
  expect(adminListProspects).toHaveBeenCalledWith("secret", expect.any(Object));
  expect(container.textContent).not.toContain("Enter the admin token");
});

test("the onboarding order puts drivers waiting with no shops first", async () => {
  await render();

  const rows = [...container.querySelectorAll('[data-testid="admin-prospects-city"]')];
  expect(rows.length).toBe(3); // Kingston has nothing yet, so it is hidden by default
  expect(rows[0].textContent).toContain("Hamilton");
  expect(rows[0].textContent).toContain("Drivers waiting, no shops yet");
  expect(rows[1].textContent).toContain("Ottawa");
  expect(rows[1].textContent).toContain("Shops and drivers");
  expect(rows[2].textContent).toContain("Toronto");
  expect(rows[2].textContent).toContain("Shop signed");
});

test("a city with nothing at all is only shown when asked for", async () => {
  await render();
  const order = () => container.querySelector('[data-testid="admin-prospects-order"]').textContent;
  expect(order()).not.toContain("Kingston");
  await click('[data-testid="admin-prospects-show-empty"]');
  expect(order()).toContain("Kingston");
  expect(order()).toContain("Not started");
});

test("the call list shows a dialable phone and the list's own notes", async () => {
  await render();
  const row = container.querySelector('[data-testid="admin-prospect"]');
  expect(row.textContent).toContain("Bytown Commercial Tires");
  expect(row.querySelector('a[href="tel:6132620987"]')).not.toBeNull();
  expect(row.querySelector('a[href="mailto:hello@bytowntires.com"]')).not.toBeNull();
  expect(row.textContent).toContain("3165 Swansea Crescent");
  expect(row.textContent).toContain("Rating 5 (52 reviews)");
});

test("a Facebook seller is marked as Facebook in the call list", async () => {
  await render();
  const rows = [...container.querySelectorAll('[data-testid="admin-prospect"]')];
  const facebook = rows.find((row) => row.textContent.includes("Noor tires"));
  expect(facebook.textContent).toContain("Facebook");
  expect(facebook.querySelector('[data-testid="admin-prospect-social"]')).not.toBeNull();
  expect(facebook.querySelector('a[href="https://www.facebook.com/noortires"]')).not.toBeNull();
});

test("previewing a list reports ready, duplicate and rejected rows without saving", async () => {
  adminImportProspects.mockResolvedValue({
    confirmed: false,
    created: 0,
    valid_count: 2,
    duplicate_count: 1,
    invalid_count: 1,
    rows: [
      { row: 1, business_name: "Bytown Commercial Tires", city: "Ottawa", phone: "(613) 262-0987", valid: true, duplicate: false, errors: [] },
      { row: 2, business_name: "Noor tires", city: "Ottawa", phone: "(613) 889-6394", valid: false, duplicate: true, errors: [] },
      { row: 3, business_name: "Atlantis Tires", city: "Atlantis", phone: "", valid: false, duplicate: false, errors: ["Unknown city: Atlantis."] },
    ],
  });
  await render();
  await chooseFile("Shop,City\nBytown Commercial Tires,Ottawa\n");
  await click('[data-testid="admin-prospects-preview"]');

  expect(adminImportProspects).toHaveBeenCalledWith("secret", "Shop,City\nBytown Commercial Tires,Ottawa\n", false);
  const report = container.querySelector('[data-testid="admin-prospects-report"]').textContent;
  expect(report).toContain("Already on the list");
  expect(report).toContain("Unknown city: Atlantis.");
  expect(container.querySelector('[data-testid="admin-prospects-save"]').disabled).toBe(false);
});

test("saving adds the rows and refreshes the list", async () => {
  adminImportProspects.mockResolvedValueOnce({
    confirmed: false, created: 0, valid_count: 1, duplicate_count: 0, invalid_count: 0,
    rows: [{ row: 1, business_name: "New Shop", city: "Hamilton", phone: "9055550123", valid: true, duplicate: false, errors: [] }],
  });
  adminImportProspects.mockResolvedValueOnce({
    confirmed: true, created: 1, valid_count: 1, duplicate_count: 0, invalid_count: 0,
    rows: [{ row: 1, business_name: "New Shop", city: "Hamilton", phone: "9055550123", valid: true, duplicate: false, errors: [] }],
  });
  await render();
  adminListProspects.mockClear();
  await chooseFile("Shop,City\nNew Shop,Hamilton\n");
  await click('[data-testid="admin-prospects-preview"]');
  await click('[data-testid="admin-prospects-save"]');

  expect(adminImportProspects).toHaveBeenLastCalledWith("secret", "Shop,City\nNew Shop,Hamilton\n", true);
  expect(adminListProspects).toHaveBeenCalled();
  expect(container.querySelector('[data-testid="admin-prospects-report"]').textContent).toContain("Added 1");
});

test("a rejected token says so instead of showing an empty list", async () => {
  adminListProspects.mockRejectedValue({ response: { status: 401, data: { detail: "Admin token required" } } });
  signIn("wrong");
  await render();
  expect(container.querySelector('[data-testid="admin-prospects-error"]').textContent).toContain("Admin token rejected");
});

test("filtering by city asks the API for that city only", async () => {
  await render();
  adminListProspects.mockClear();
  await setValue('[data-testid="admin-prospects-city-filter"]', "ottawa");
  expect(adminListProspects).toHaveBeenCalledWith("secret", { city: "ottawa", status: "", search: "", offset: 0 });
});

test("recording a call writes the status and refreshes the list", async () => {
  await render();
  adminListProspects.mockClear();

  await setValue('[data-testid="admin-prospect-status"]', "interested");

  expect(adminUpdateProspect).toHaveBeenCalledWith("secret", "p1", { contact_status: "interested" });
  expect(adminListProspects).toHaveBeenCalled(); // the table reflects the change immediately
});

test("signing a shop opens call details before it creates the partner", async () => {
  adminListProspects.mockResolvedValueOnce({ prospects: PROSPECTS, count: 2, cities: CITIES });
  await render();
  await click('[data-testid="admin-prospect-sign"]');

  expect(adminConvertProspect).not.toHaveBeenCalled();
  expect(container.querySelector('[data-testid="admin-prospect-sign-form"]')).toBeTruthy();
  expect(
    container.querySelector('[data-testid="admin-prospect-sign-contact"]').getAttribute("placeholder")
  ).toBe("Who confirms weekly prices?");

  await click('[data-testid="admin-prospect-sign-submit"]');

  expect(adminConvertProspect).toHaveBeenCalledWith("secret", "p1", {
    email: "hello@bytowntires.com",
    installs_per_day: 0,
  });
  expect(adminListProspects).toHaveBeenCalledTimes(2);
});

test("a signed shop shows its link and can send it without leaving the call", async () => {
  adminConvertProspect.mockResolvedValueOnce({
    shop: {
      id: "s1",
      name: "Bytown Commercial Tires",
      status: "onboarding",
      email: "hello@bytowntires.com",
      intake_url: "/shop/tok",
      start_url: "/shop/tok/start",
    },
  });
  adminSendWelcome.mockResolvedValue({ to: "hello@bytowntires.com", intake_url: "/shop/tok" });
  await render();

  await click('[data-testid="admin-prospect-sign"]');
  await click('[data-testid="admin-prospect-sign-submit"]');

  expect(container.querySelector('[data-testid="admin-prospect-converted-banner"]')).toBeTruthy();
  expect(container.querySelector('[data-testid="admin-prospect-converted-url"]').textContent)
    .toContain("/shop/tok/start");

  await click('[data-testid="admin-prospect-send-link-now"]');

  expect(adminSendWelcome).toHaveBeenCalledWith("secret", "s1");
  expect(container.querySelector('[data-testid="admin-prospect-send-link-notice"]').textContent)
    .toContain("hello@bytowntires.com");
});

test("a refused status shows the server's own reason", async () => {
  adminUpdateProspect.mockRejectedValue({
    response: { status: 422, data: { detail: "Mark the shop as signed to record a conversion; a label alone would claim a partner that does not exist." } },
  });
  await render();
  await setValue('[data-testid="admin-prospect-status"]', "contacted");

  expect(container.querySelector('[data-testid="admin-prospects-error"]').textContent)
    .toContain("Mark the shop as signed");
});

test("search is sent to the server, including matches beyond the first batch", async () => {
  adminListProspects.mockImplementation((token, query) => Promise.resolve({
    cities: CITIES,
    total: query.search ? 1 : 250,
    prospects: query.search ? [{ ...PROSPECTS[0], id: "late", business_name: "Zebra Unique Shop" }] : PROSPECTS,
  }));
  await render();
  await setValue('[aria-label="Search prospects"]', "Zebra Unique Shop");
  await act(async () => { await new Promise((resolve) => setTimeout(resolve, 350)); });
  expect(adminListProspects).toHaveBeenCalledWith("secret", expect.objectContaining({ search: "Zebra Unique Shop", offset: 0 }));
  expect(container.textContent).toContain("Zebra Unique Shop");
});

test("approval surfaces a failed email and a recovery link after the queue refresh", async () => {
  adminListShopApplications.mockResolvedValue({ applications: [{ id: "app-1", business_name: "Inbound QA", city_name: "Hamilton", status: "pending" }] });
  adminApproveShopApplication.mockResolvedValue({ shop: { id: "shop-1", name: "Inbound QA" }, welcome_email: { ok: false, status: "failed", transport: "resend" } });
  await render();
  const app = container.querySelector('[data-testid="admin-shop-app-app-1"]');
  const approve = [...app.querySelectorAll("button")].find((button) => button.textContent.includes("Approve"));
  await act(async () => approve.click());
  expect(container.textContent).toContain("not accepted by a mail provider");
  expect(container.querySelector('a[href="/admin/shops?shop=shop-1"]')).not.toBeNull();
});

test("a server match stays visible even when the typed term has trailing space", async () => {
  adminListProspects.mockImplementation((token, query) => Promise.resolve({
    cities: CITIES,
    total: query.search ? 1 : 2,
    prospects: query.search ? [{ ...PROSPECTS[0], id: "note-match", business_name: "Note Match Shop" }] : PROSPECTS,
  }));
  await render();
  await setValue('[aria-label="Search prospects"]', "Zebra Unique Shop ");
  await act(async () => { await new Promise((resolve) => setTimeout(resolve, 350)); });
  expect(adminListProspects).toHaveBeenCalledWith("secret", expect.objectContaining({ search: "Zebra Unique Shop" }));
  expect(container.textContent).toContain("Note Match Shop");
  expect(container.textContent).not.toContain("No prospects for this filter.");
});
