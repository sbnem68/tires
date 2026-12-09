import React, { act } from "react";
import { createRoot } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import AdminLeadsPage from "@/pages/AdminLeadsPage";
import {
  adminAcceptQuote,
  adminAskShop,
  adminAssignLead,
  adminBookLead,
  adminCreateQuote,
  adminGetAvailability,
  adminGetLead,
  adminGetQuote,
  adminListLeads,
  adminRecordAnswer,
} from "@/lib/leadsApi";
import { adminListInterest } from "@/lib/interestApi";
// The token now lives in the tab's session rather than in a box on each screen, so a test signs in
// the way the gate does: once, before the screen mounts.
const signIn = (token = "secret") =>
  window.sessionStorage.setItem(
    "t4t.admin.session",
    JSON.stringify({ token, name: "Test Operator", role: "operator", email: "" })
  );

jest.mock("@/lib/leadsApi", () => ({
  adminListLeads: jest.fn(),
  adminGetLead: jest.fn(),
  adminGetAvailability: jest.fn(),
  adminAssignLead: jest.fn(),
  adminAskShop: jest.fn(),
  adminRecordAnswer: jest.fn(),
  adminGetQuote: jest.fn(),
  adminCreateQuote: jest.fn(),
  adminAcceptQuote: jest.fn(),
  adminBookLead: jest.fn(),
}));

jest.mock("@/lib/interestApi", () => ({
  adminListInterest: jest.fn(),
}));

const LEAD = {
  id: "11111111-2222-3333-4444-555555555555",
  created_at: "2026-12-08T14:05:00Z",
  status: "new",
  is_demo: false,
  city: "Ottawa",
  city_slug: "ottawa",
  need: "buy_4",
  need_label: "Buy 4 tires",
  contact: {
    first_name: "Dana",
    phone: "+16135550142",
    phone_display: "(613) 555-0142",
    email: "dana@example.com",
    preferred_contact_method: "text",
    consent_text: "I agree to be contacted about my tire request.",
    consent_at: "2026-12-08T14:05:00Z",
    notes: "Free after 5pm",
  },
  vehicle: { year: 2019, make: "Honda", model: "Civic", trim: "", summary: "2019 Honda Civic", tire_size: "205/55R16", tire_type: "all_season", condition: "worn" },
  preferences: { priority: "lowest_price", budget: "600_800", urgency: "this_week" },
  location: { postal_code: "K1A 0B1", travel_radius_km: 25 },
  attribution: { city: "ottawa", source: "google", campaign: "spring", shop: "abc-auto", package: "set_of_4", price: "570.00", utm_source: "google", utm_medium: "cpc", utm_campaign: "spring", referrer_url: "", landing_url: "https://t4t.example/tire-match" },
  selected_offer: { shop_name: "ABC Auto", price_all_in_cents: 57000, package_type: "set_of_4" },
};

let container;
let root;

const render = async (entry = "/admin/leads") => {
  container = document.createElement("div");
  document.body.appendChild(container);
  root = createRoot(container);
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={[entry]}>
        <AdminLeadsPage />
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

const AVAILABILITY = {
  lead_id: "11111111-2222-3333-4444-555555555555",
  lead_status: "new",
  assigned_shop: null,
  routing_reason: null,
  routing_reason_label: null,
  asked_at: null,
  confirmation: null,
  confirmed_at: null,
  booking_blocked: "No shop has been asked yet.",
  can_book: false,
  candidates: { matches: [], near_misses: [], count: 0, reason: "No shop can answer this yet." },
  events: [],
};

beforeEach(() => {
  signIn("secret");
  jest.clearAllMocks();
  adminListInterest.mockResolvedValue({ registrations: [], count: 0, demand_by_city: [] });
  adminGetAvailability.mockResolvedValue(AVAILABILITY);
  adminGetQuote.mockResolvedValue({
    lead_id: LEAD.id, lead_status: "matched", confirmation: null, confirmed_at: null,
    quote_blocked: "No shop has been asked yet.", can_quote: false, current_quote: null,
    quotes: [], booking_blocked: "No shop has been asked yet.", can_book: false, quote_ttl_hours: 72,
  });
});

afterEach(async () => {
  if (root) {
    await act(async () => root.unmount());
    root = null;
  }
  if (container?.parentNode) container.parentNode.removeChild(container);
  container = null;
});

test("a signed-in tab asks for no token and no longer offers to load by hand", async () => {
  await render();
  expect(container.querySelector('[data-testid="admin-leads"]')).not.toBeNull();
  // The gate signed this tab in, so the screen has the token already: there is no token box, and the
  // refresh button is live from the first paint.
  expect(container.querySelector('[data-testid="admin-leads-token"]')).toBeNull();
  expect(container.querySelector('[data-testid="admin-leads-load"]').disabled).toBe(false);
});

test("a token loads the list, newest first, with the driver and the requested offer", async () => {
  adminListLeads.mockResolvedValue({ leads: [LEAD], count: 1 });
  await render();
  await click('[data-testid="admin-leads-load"]');

  expect(adminListLeads).toHaveBeenCalledWith("secret", { status: "", city: "", limit: 50 });
  expect(container.querySelector('[data-testid="admin-leads-count"]').textContent).toContain("1 lead");
  const row = container.querySelector('[data-testid="admin-lead-row"]').textContent;
  expect(row).toContain("(613) 555-0142");
  expect(row).toContain("Ottawa");
  expect(row).toContain("Buy 4 tires");

  adminGetLead.mockResolvedValue(LEAD);
  await click('[data-testid="admin-lead-open"]');
  expect(adminGetLead).toHaveBeenCalledWith("secret", LEAD.id);

  const detail = container.querySelector('[data-testid="admin-lead-detail"]').textContent;
  expect(detail).toContain("Dana");
  expect(detail).toContain("dana@example.com");
  expect(detail).toContain("205/55R16");
  expect(container.querySelector('[data-testid="admin-lead-offer"]').textContent).toContain("$570.00");
  expect(container.querySelector('[data-testid="admin-lead-notes"]').textContent).toContain("Free after 5pm");
  expect(container.querySelector('[data-testid="admin-lead-consent"]').textContent).toContain("I agree to be contacted");
  const attribution = container.querySelector('[data-testid="admin-lead-attribution"]').textContent;
  expect(attribution).toContain("google");
  expect(attribution).toContain("spring");
  expect(attribution).toContain("abc-auto");
});

test("the operator alert deep link opens that lead once a token is entered", async () => {
  adminListLeads.mockResolvedValue({ leads: [LEAD], count: 1 });
  adminGetLead.mockResolvedValue(LEAD);
  // Signed in already, so the deep link opens the lead on mount with no token typed.
  await render(`/admin/leads?lead=${LEAD.id}`);

  expect(adminListLeads).toHaveBeenCalledWith("secret", expect.objectContaining({ limit: 50 }));
  expect(adminGetLead).toHaveBeenCalledWith("secret", LEAD.id);
  expect(container.querySelector('[data-testid="admin-lead-detail"]')).not.toBeNull();
});

test("a rejected token says so and shows no leads", async () => {
  adminListLeads.mockRejectedValue({ response: { status: 401, data: { detail: "Invalid admin token" } } });
  signIn("wrong");
  await render();
  await click('[data-testid="admin-leads-load"]');

  expect(container.querySelector('[data-testid="admin-leads-notice"]').textContent).toBe("Admin token rejected.");
  expect(container.querySelector('[data-testid="admin-lead-row"]')).toBeNull();
});

test("the token stays in this tab and never reaches long-lived storage or the page", async () => {
  window.localStorage.clear();
  window.sessionStorage.clear();
  adminListLeads.mockResolvedValue({ leads: [], count: 0 });
  signIn("super-secret");
  await render();
  await click('[data-testid="admin-leads-load"]');

  // Deliberate: the tab holds it so a refresh mid-call does not lose the shift, but closing the tab
  // ends it, and nothing durable - localStorage, a cookie, the markup - ever carries it.
  expect(JSON.stringify(window.sessionStorage)).toContain("super-secret");
  expect(JSON.stringify(window.localStorage)).not.toMatch(/super-secret/);
  expect(document.cookie).not.toMatch(/super-secret/);
  expect(container.innerHTML).not.toMatch(/super-secret/);
  expect(container.querySelector('[data-testid="admin-leads-count"]').textContent).toContain("No leads yet");
});

test("coming-soon demand shows which city has drivers waiting, the shop-onboarding signal", async () => {
  adminListLeads.mockResolvedValue({ leads: [], count: 0 });
  adminListInterest.mockResolvedValue({
    registrations: [],
    count: 3,
    demand_by_city: [
      { city: "Hamilton", city_slug: "hamilton", city_status: "planned", count: 2 },
      { city: "Toronto", city_slug: "toronto", city_status: "planned", count: 1 },
    ],
  });
  await render();
  await click('[data-testid="admin-leads-load"]');

  const panel = container.querySelector('[data-testid="admin-demand"]').textContent;
  expect(panel).toContain("shop");
  expect(panel).toContain("Hamilton");
  expect(panel).toContain("2 drivers waiting");
  expect(panel).toContain("Toronto");
  expect(panel).toContain("1 driver waiting");
});
