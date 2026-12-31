import React, { act } from "react";
import { createRoot } from "react-dom/client";
import LeadAvailabilityPanel from "@/components/admin/LeadAvailabilityPanel";
import { adminAskShop, adminAssignLead, adminGetAvailability, adminRecordAnswer } from "@/lib/leadsApi";

jest.mock("@/lib/leadsApi", () => ({
  adminGetAvailability: jest.fn(),
  adminAssignLead: jest.fn(),
  adminAskShop: jest.fn(),
  adminRecordAnswer: jest.fn(),
}));

const OFFER = {
  offer_id: "offer-1",
  shop_id: "shop-1",
  shop_name: "Bytown Commercial Tires",
  shop_status: "onboarding",
  shop_email: true,
  package_label: "Set of 4",
  brand: "Toyo",
  condition: "new",
  tire_sizes: ["225/45R17"],
  price_all_in_cents: 52000,
  matches: true,
  differences: [],
};

const NEAR = { ...OFFER, offer_id: "offer-2", shop_id: "shop-2", shop_name: "Noor Tires",
  price_all_in_cents: 43000, tire_sizes: ["205/55R16"], matches: false,
  differences: ["Offer is 205/55R16, not 225/45R17."] };

const state = (over = {}) => ({
  lead_id: "lead-1",
  lead_status: "new",
  assigned_shop: null,
  assigned_offer_id: "offer-1",
  routing_reason: null,
  routing_reason_label: null,
  asked_at: null,
  confirmation: null,
  confirmed_at: null,
  booking_blocked: "No shop has been asked yet.",
  can_book: false,
  candidates: { matches: [OFFER], near_misses: [NEAR], count: 1, reason: null, city: "Ottawa" },
  events: [],
  ...over,
});

let container;
let root;

const render = async (props = {}) => {
  container = document.createElement("div");
  document.body.appendChild(container);
  root = createRoot(container);
  await act(async () => {
    root.render(<LeadAvailabilityPanel token="secret" leadId="lead-1" {...props} />);
  });
};

const click = async (selector) => {
  const element = container.querySelector(selector);
  if (!element) throw new Error(`Missing element: ${selector}`);
  await act(async () => element.click());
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

beforeEach(() => {
  jest.clearAllMocks();
  adminGetAvailability.mockResolvedValue(state());
});

afterEach(async () => {
  if (root) {
    await act(async () => root.unmount());
    root = null;
  }
  if (container?.parentNode) container.parentNode.removeChild(container);
  container = null;
});

test("nothing is bookable until a shop answers, and the panel says why", async () => {
  await render();
  expect(adminGetAvailability).toHaveBeenCalledWith("secret", "lead-1");
  const blocked = container.querySelector('[data-testid="admin-availability-blocked"]').textContent;
  expect(blocked).toContain("Booking blocked");
  expect(blocked).toContain("No shop has been asked yet.");
  expect(container.querySelector('[data-testid="admin-availability-confirmed"]')).toBeNull();
});

test("the offers are listed, exact matches separated from the ones that differ", async () => {
  await render();
  const options = container.querySelector('[data-testid="admin-availability-options"]').textContent;
  expect(options).toContain("Bytown Commercial Tires");
  expect(options).toContain("$520.00 all-in");
  expect(options).toContain("Matches the request");
  expect(options).toContain("Noor Tires");
  expect(options).toContain("Offer is 205/55R16, not 225/45R17.");
});

test("choosing a shop asks that shop about that offer", async () => {
  adminAssignLead.mockResolvedValue({ shop_name: "Bytown Commercial Tires" });
  await render();
  await click('[data-testid="admin-availability-ask-this"]');
  expect(adminAssignLead).toHaveBeenCalledWith("secret", "lead-1", { shop_id: "shop-1", offer_id: "offer-1" });
  expect(adminGetAvailability).toHaveBeenCalledTimes(2);
});

test("with no agreed offer in the city the panel explains instead of offering a dead button", async () => {
  adminGetAvailability.mockResolvedValue(state({
    candidates: { matches: [], near_misses: [], count: 0,
      reason: "No shop in this city has an agreed offer for this package yet." },
  }));
  await render();
  expect(container.querySelector('[data-testid="admin-availability-none"]').textContent).toContain("No shop in this city");
  expect(container.querySelector('[data-testid="admin-availability-ask-this"]')).toBeNull();
});

test("an assigned shop can be asked by email or marked as a phone call", async () => {
  adminGetAvailability.mockResolvedValue(state({
    assigned_shop: { id: "shop-1", name: "Bytown Commercial Tires", status: "onboarding", has_email: true },
    routing_reason: "best_match",
    routing_reason_label: "closest agreed offer in the city",
  }));
  adminAskShop.mockResolvedValue({ shop_name: "Bytown Commercial Tires" });
  await render();
  const shop = container.querySelector('[data-testid="admin-availability-shop"]').textContent;
  expect(shop).toContain("Bytown Commercial Tires");
  expect(shop).toContain("closest agreed offer");
  expect(shop).toContain("not asked yet");
  await click('[data-testid="admin-availability-ask"]');
  expect(adminAskShop).toHaveBeenCalledWith("secret", "lead-1", {});
  await click('[data-testid="admin-availability-phone"]');
  expect(adminAskShop).toHaveBeenCalledWith("secret", "lead-1", { how: "phone" });
});

test("the answer cannot be recorded before the shop was asked", async () => {
  adminGetAvailability.mockResolvedValue(state({
    assigned_shop: { id: "shop-1", name: "Bytown Commercial Tires", status: "onboarding", has_email: false },
  }));
  await render();
  expect(container.querySelector('[data-testid="admin-availability-record"]').disabled).toBe(true);
});

test("a confirmation records the price and opens the booking gate", async () => {
  adminGetAvailability.mockResolvedValue(state({
    assigned_shop: { id: "shop-1", name: "Bytown Commercial Tires", status: "onboarding", has_email: true },
    asked_at: "2026-12-08T15:00:00Z",
  }));
  adminRecordAnswer.mockResolvedValue(state({ can_book: true }));
  await render();
  await setValue('[data-testid="admin-availability-outcome"]', "confirmed");
  expect(container.querySelector('[data-testid="admin-availability-price"]').value).toBe("520.00");
  await setValue('[data-testid="admin-availability-price"]', "535.50");
  await setValue('[data-testid="admin-availability-appointment"]', "2026-12-11T09:30");
  await click('[data-testid="admin-availability-record"]');
  const body = adminRecordAnswer.mock.calls[0][2];
  expect(body.outcome).toBe("confirmed");
  expect(body.price_all_in_cents).toBe(53550);
  expect(body.appointment_at).toBe("2026-12-11T09:30");
});

test("a confirmed lead shows that it is confirmed and stops asking", async () => {
  adminGetAvailability.mockResolvedValue(state({
    assigned_shop: { id: "shop-1", name: "Bytown Commercial Tires", status: "onboarding", has_email: true },
    asked_at: "2026-12-08T15:00:00Z",
    confirmed_at: "2026-12-08T15:40:00Z",
    can_book: true,
    booking_blocked: null,
    confirmation: { outcome: "confirmed", price_all_in_cents: 53550 },
    events: [{ type: "shop_availability_confirmed", at: "2026-12-08T15:40:00Z", payload: {} }],
  }));
  await render();
  expect(container.querySelector('[data-testid="admin-availability-confirmed"]')).not.toBeNull();
  expect(container.querySelector('[data-testid="admin-availability-answer"]')).toBeNull();
  expect(container.querySelector('[data-testid="admin-availability-events"]').textContent)
    .toContain("Still available");
});

test("a rejected action is reported, and the panel keeps the last state", async () => {
  adminGetAvailability.mockResolvedValue(state({
    assigned_shop: { id: "shop-1", name: "Bytown Commercial Tires", status: "onboarding", has_email: true },
  }));
  adminAskShop.mockRejectedValue({ response: { status: 409, data: { detail: "Add an email address for Bytown Commercial Tires before asking." } } });
  await render();
  await click('[data-testid="admin-availability-ask"]');
  expect(container.querySelector('[data-testid="admin-availability-error"]').textContent)
    .toContain("Add an email address");
  expect(container.querySelector('[data-testid="admin-availability-shop"]')).not.toBeNull();
});

test("no token means no panel, so nothing can be recorded by accident", async () => {
  await render({ token: "" });
  expect(container.querySelector('[data-testid="admin-availability"]')).toBeNull();
  expect(adminGetAvailability).not.toHaveBeenCalled();
});

test("a gone answer is preserved and cannot become a yes without an explicit change", async () => {
  adminGetAvailability.mockResolvedValue(state({
    assigned_shop: { id: "shop-1", name: "Bytown", status: "active" },
    asked_at: "2026-12-08T15:00:00Z",
    confirmation: { outcome: "unavailable" },
  }));
  adminRecordAnswer.mockResolvedValue(state());
  await render();
  expect(container.querySelector('[data-testid="admin-availability-outcome"]').value).toBe("unavailable");
  expect(container.querySelector('[data-testid="admin-availability-price"]')).toBeNull();
  expect(container.querySelector('[data-testid="admin-availability-record"]').disabled).toBe(true);
  await setValue('[data-testid="admin-availability-outcome"]', "confirmed");
  await click('[data-testid="admin-availability-record"]');
  expect(adminRecordAnswer.mock.calls[0][2]).toMatchObject({ outcome: "confirmed", previous_outcome: "unavailable" });
});

test("the desk must explicitly confirm withdrawal of an earlier yes", async () => {
  adminGetAvailability.mockResolvedValue(state({
    assigned_shop: { id: "shop-1", name: "Bytown", status: "active" },
    asked_at: "2026-12-08T15:00:00Z", confirmed_at: "2026-12-08T15:40:00Z",
    confirmation: { outcome: "confirmed" }, can_book: true,
  }));
  adminRecordAnswer.mockResolvedValue(state());
  await render();
  await click('[data-testid="admin-availability-retract"]');
  expect(adminRecordAnswer).not.toHaveBeenCalled();
  await click('[data-testid="admin-availability-retract-confirm"]');
  expect(adminRecordAnswer).toHaveBeenCalledWith("secret", "lead-1", {
    outcome: "unavailable", previous_outcome: "confirmed", retract_confirmed: true,
  });
});

test("a written reason travels with the ask, for the shop that never answered", async () => {
  adminAssignLead.mockResolvedValue({ shop_name: "Bytown Commercial Tires" });
  await render();
  const field = container.querySelector('[data-testid="admin-ask-reason"]');
  expect(field).not.toBeNull();
  await act(async () => {
    const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, "value").set;
    setter.call(field, "The owner asked for a second try by name.");
    field.dispatchEvent(new Event("input", { bubbles: true }));
  });
  await click('[data-testid="admin-availability-ask-this"]');
  expect(adminAssignLead).toHaveBeenCalledWith("secret", "lead-1", {
    shop_id: "shop-1",
    offer_id: "offer-1",
    reason: "The owner asked for a second try by name.",
  });
});
