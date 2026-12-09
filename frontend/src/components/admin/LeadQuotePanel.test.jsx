import React, { act } from "react";
import { createRoot } from "react-dom/client";
import LeadQuotePanel from "@/components/admin/LeadQuotePanel";
import { adminAcceptQuote, adminBookLead, adminCreateQuote, adminGetQuote, adminSendQuoteLink } from "@/lib/leadsApi";

jest.mock("@/lib/leadsApi", () => ({
  adminGetQuote: jest.fn(),
  adminCreateQuote: jest.fn(),
  adminAcceptQuote: jest.fn(),
  adminBookLead: jest.fn(),
  adminSendQuoteLink: jest.fn(),
}));

const QUOTE = {
  id: "quote-1",
  status: "sent",
  package_type: "set_of_4",
  package_label: "Set of 4",
  tire_count: 4,
  brand: "Toyo",
  condition: "new",
  tire_size: "225/45R17",
  price_all_in_cents: 56500,
  price_display: "$565.00",
  appointment_at: "2026-12-11T09:30:00+00:00",
  sent_at: "2026-12-08T15:00:00+00:00",
  expires_at: "2026-12-11T15:00:00+00:00",
  expires_in_seconds: 250000,
  expired: false,
  accepted_at: null,
  public_token: "token",
  counter_contact_name: null,
  is_demo: false,
};

const state = (over = {}) => ({
  lead_id: "lead-1",
  lead_status: "quoted",
  confirmation: { outcome: "confirmed", price_all_in_cents: 56500, appointment_at: "2026-12-11T09:30:00" },
  confirmed_at: "2026-12-08T14:00:00+00:00",
  quote_blocked: null,
  can_quote: true,
  current_quote: QUOTE,
  quotes: [QUOTE],
  link: "/q/token",
  booking_blocked: "The driver has not accepted the quote yet.",
  can_book: false,
  quote_ttl_hours: 72,
  ...over,
});

let container;
let root;

const render = async (props = {}) => {
  container = document.createElement("div");
  document.body.appendChild(container);
  root = createRoot(container);
  await act(async () => {
    root.render(<LeadQuotePanel token="secret" leadId="lead-1" {...props} />);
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

const text = () => container.textContent;

beforeEach(() => {
  jest.clearAllMocks();
  adminGetQuote.mockResolvedValue(state());
});

afterEach(async () => {
  if (root) {
    await act(async () => root.unmount());
    root = null;
  }
  if (container?.parentNode) container.parentNode.removeChild(container);
  container = null;
});

test("no token means no panel at all", async () => {
  await render({ token: "" });
  expect(container.querySelector('[data-testid="admin-quote"]')).toBeNull();
});

test("a lead that has not been confirmed is told what is blocking, not offered a quote", async () => {
  adminGetQuote.mockResolvedValue(state({
    lead_status: "matched", confirmation: null, confirmed_at: null,
    quote_blocked: "The shop has not confirmed this set is still available.",
    current_quote: null, quotes: [], can_quote: false,
    booking_blocked: "The shop has not confirmed this set is still available.", can_book: false,
  }));
  await render();
  expect(container.querySelector('[data-testid="admin-quote-blocked"]').textContent)
    .toContain("The shop has not confirmed");
  expect(container.querySelector('[data-testid="admin-quote-form"]')).toBeNull();
  expect(container.querySelector('[data-testid="admin-quote-none"]').textContent)
    .toContain("has not confirmed");
});

test("the quote shows its price, size and the hours left before it expires", async () => {
  await render();
  const current = container.querySelector('[data-testid="admin-quote-current"]');
  expect(current.textContent).toContain("$565.00");
  expect(current.textContent).toContain("225/45R17");
  expect(current.textContent).toContain("left");
  expect(container.querySelector('[data-testid="admin-quote-blocked"]').textContent)
    .toContain("driver has not accepted");
});

test("a sent quote offers the driver-accepted action, and sends the request", async () => {
  adminAcceptQuote.mockResolvedValue(state({
    current_quote: { ...QUOTE, status: "accepted", accepted_at: "2026-12-08T16:00:00+00:00" },
    booking_blocked: null, can_book: true, lead_status: "quoted",
  }));
  await render();
  await click('[data-testid="admin-quote-accept"]');
  expect(adminAcceptQuote).toHaveBeenCalledWith("secret", "quote-1", {});
  expect(adminGetQuote).toHaveBeenCalledTimes(2);
});

test("an accepted quote offers the booking with the appointment pre-filled", async () => {
  adminGetQuote.mockResolvedValue(state({
    current_quote: { ...QUOTE, status: "accepted", accepted_at: "2026-12-08T16:00:00+00:00" },
    booking_blocked: null, can_book: true,
  }));
  await render();
  const appointment = container.querySelector('[data-testid="admin-quote-appointment"]');
  expect(appointment.value.startsWith("2026-12-11T09:30")).toBe(true);
  await click('[data-testid="admin-quote-book"]');
  expect(adminBookLead).toHaveBeenCalledWith("secret", "lead-1", { appointment_at: "2026-12-11T09:30" });
});

test("the booking button is disabled while the API says booking is blocked", async () => {
  adminGetQuote.mockResolvedValue(state({
    current_quote: { ...QUOTE, status: "accepted" }, can_book: false,
    booking_blocked: "The quote expired. Send a fresh one.",
  }));
  await render();
  expect(container.querySelector('[data-testid="admin-quote-book"]').disabled).toBe(true);
});

test("sending a quote posts the price in cents and the appointment", async () => {
  adminGetQuote.mockResolvedValue(state({ current_quote: null, quotes: [], booking_blocked: "No quote has been sent yet." }));
  adminCreateQuote.mockResolvedValue(state());
  await render();
  await setValue('[data-testid="admin-quote-price"]', "570.50");
  await click('[data-testid="admin-quote-send"]');
  expect(adminCreateQuote).toHaveBeenCalledWith("secret", "lead-1", expect.objectContaining({
    price_all_in_cents: 57050,
  }));
  expect(adminGetQuote).toHaveBeenCalledTimes(2);
});

test("a booked lead shows the booking and offers no further quote or booking", async () => {
  adminGetQuote.mockResolvedValue(state({
    lead_status: "booked",
    current_quote: { ...QUOTE, status: "accepted" },
    booking_blocked: "This lead is booked.", can_book: false,
  }));
  await render();
  expect(container.querySelector('[data-testid="admin-quote-booked"]').textContent).toContain("Booked");
  expect(container.querySelector('[data-testid="admin-quote-form"]')).toBeNull();
  expect(container.querySelector('[data-testid="admin-quote-book"]')).toBeNull();
});

test("a refusal is shown in its own words and the panel stays usable", async () => {
  adminCreateQuote.mockRejectedValue({
    response: { status: 409, data: { detail: "The shop has not confirmed this set is still available." } },
  });
  adminGetQuote.mockResolvedValue(state({ current_quote: null, quotes: [], booking_blocked: "No quote has been sent yet." }));
  await render();
  await click('[data-testid="admin-quote-send"]');
  expect(container.querySelector('[data-testid="admin-quote-error"]').textContent)
    .toContain("has not confirmed");
  expect(container.querySelector('[data-testid="admin-quote"]')).not.toBeNull();
});

test("an earlier quote is listed once a replacement exists", async () => {
  adminGetQuote.mockResolvedValue(state({
    quotes: [{ ...QUOTE, status: "superseded", price_all_in_cents: 52000 }, QUOTE],
  }));
  await render();
  const history = container.querySelector('[data-testid="admin-quote-history"]');
  expect(history.textContent).toContain("Earlier quote replaced");
  expect(history.textContent).toContain("$520.00");
});

test("the operator can email the driver the link, and sees where it went", async () => {
  adminSendQuoteLink.mockResolvedValue({
    delivery: { to: "dana@example.com", subject: "Your quote", transport: "console", ok: true, error: null },
  });
  await render();
  expect(container.querySelector('[data-testid="admin-quote-link"]').textContent).toContain("/q/token");
  await click('[data-testid="admin-quote-send-link"]');
  expect(adminSendQuoteLink).toHaveBeenCalledWith("secret", "quote-1");
  expect(container.querySelector('[data-testid="admin-quote-delivery"]').textContent)
    .toContain("Sent to dana@example.com");
});

test("when email cannot be sent the link is still on screen to read out", async () => {
  adminSendQuoteLink.mockResolvedValue({
    delivery: { to: "", subject: "", transport: "console", ok: false, error: "no email address on file" },
  });
  await render();
  await click('[data-testid="admin-quote-send-link"]');
  expect(container.querySelector('[data-testid="admin-quote-delivery"]').textContent)
    .toContain("no email address on file");
  expect(container.querySelector('[data-testid="admin-quote-delivery"]').textContent)
    .toContain("Read the link out");
  expect(container.querySelector('[data-testid="admin-quote-link"]')).not.toBeNull();
});

test("an accepted quote offers no send button at all", async () => {
  adminGetQuote.mockResolvedValue(state({
    current_quote: { ...QUOTE, status: "accepted" }, can_book: true, booking_blocked: null,
  }));
  await render();
  expect(container.querySelector('[data-testid="admin-quote-send-link"]')).toBeNull();
});
