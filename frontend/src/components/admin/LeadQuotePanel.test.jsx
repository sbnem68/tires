import React, { act } from "react";
import { createRoot } from "react-dom/client";
import LeadQuotePanel from "@/components/admin/LeadQuotePanel";
import {
  adminAcceptQuote, adminBookLead, adminCreateQuote, adminGetQuote, adminGetVisit,
  adminMarkQuoteLinkCopied, adminRecordVisit, adminSendQuoteLink,
} from "@/lib/leadsApi";

jest.mock("@/lib/leadsApi", () => ({
  adminGetQuote: jest.fn(),
  adminCreateQuote: jest.fn(),
  adminAcceptQuote: jest.fn(),
  adminBookLead: jest.fn(),
  adminSendQuoteLink: jest.fn(),
  adminMarkQuoteLinkCopied: jest.fn(),
  adminGetVisit: jest.fn(),
  adminRecordVisit: jest.fn(),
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
  timezone: "UTC",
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
  adminGetVisit.mockResolvedValue({ lead_status: "quoted", can_record: false,
    blocked: "Only a booked visit can be marked as came or did not come.", recorded: null });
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
    .toMatch(/read the link out/i);
  expect(container.querySelector('[data-testid="admin-quote-link"]')).not.toBeNull();
});

test("an accepted quote offers no send button at all", async () => {
  adminGetQuote.mockResolvedValue(state({
    current_quote: { ...QUOTE, status: "accepted" }, can_book: true, booking_blocked: null,
  }));
  await render();
  expect(container.querySelector('[data-testid="admin-quote-send-link"]')).toBeNull();
});

// After the visit (Checkpoint 10): the one recording that makes the shop's receipt worth reading.
test("a booked visit offers came and did not come, and sends exactly one of them", async () => {
  adminGetQuote.mockResolvedValue(state({
    lead_status: "booked",
    current_quote: { ...QUOTE, status: "accepted" },
    booking_blocked: "This lead is booked.", can_book: false,
  }));
  adminGetVisit.mockResolvedValue({ lead_status: "booked", can_record: true, blocked: null,
    recorded: null });
  adminRecordVisit.mockResolvedValue({ lead_status: "completed", can_record: false, blocked: null,
    recorded: { came: true, at: "2026-12-11T16:00:00+00:00", referral_fee_cents: 4500,
      install_value_cents: 56500, label: "Came and had the tires fitted" } });
  await render();
  expect(container.querySelector('[data-testid="admin-visit"]')).not.toBeNull();
  await click('[data-testid="admin-visit-came"]');
  expect(adminRecordVisit).toHaveBeenCalledWith("secret", "lead-1", { came: true, note: "" });
});

test("a visit whose appointment is still ahead asks before it records and bills", async () => {
  // The audit of 2026-12-29 found one click was enough on the day a future appointment was booked:
  // the install was dated today and the shop was billed for a visit that had not happened.
  adminGetQuote.mockResolvedValue(state({
    lead_status: "booked",
    current_quote: { ...QUOTE, status: "accepted" },
    booking_blocked: "This lead is booked.", can_book: false,
  }));
  adminGetVisit.mockResolvedValue({ lead_status: "booked", can_record: true, blocked: null,
    recorded: null, appointment_at: "2026-12-31T15:00:00+00:00", appointment_in_future: true });
  await render();
  expect(container.querySelector('[data-testid="admin-visit-early-warning"]').textContent)
    .toContain("has not arrived yet");

  await click('[data-testid="admin-visit-came"]');
  expect(adminRecordVisit).not.toHaveBeenCalled();
  expect(container.querySelector('[data-testid="admin-visit-confirm"]')).not.toBeNull();

  expect(container.querySelector('[data-testid="admin-visit-confirm-yes"]').disabled).toBe(true);
  await setValue('[data-testid="admin-visit-note"]', "Driver arrived early and was fitted");
  await click('[data-testid="admin-visit-confirm-yes"]');
  expect(adminRecordVisit).toHaveBeenCalledWith("secret", "lead-1", {
    came: true, note: "Driver arrived early and was fitted", early_override: true,
  });
});

test("declining the early confirmation records nothing at all", async () => {
  adminGetQuote.mockResolvedValue(state({
    lead_status: "booked",
    current_quote: { ...QUOTE, status: "accepted" },
    booking_blocked: "This lead is booked.", can_book: false,
  }));
  adminGetVisit.mockResolvedValue({ lead_status: "booked", can_record: true, blocked: null,
    recorded: null, appointment_at: "2026-12-31T15:00:00+00:00", appointment_in_future: true });
  await render();
  await click('[data-testid="admin-visit-no-show"]');
  expect(adminRecordVisit).not.toHaveBeenCalled();
  await click('[data-testid="admin-visit-confirm-cancel"]');
  expect(adminRecordVisit).not.toHaveBeenCalled();
  expect(container.querySelector('[data-testid="admin-visit-confirm"]')).toBeNull();
  expect(container.querySelector('[data-testid="admin-visit-came"]')).not.toBeNull();
});

test("a recorded no-show is shown in its own words and cannot be recorded again", async () => {
  adminGetQuote.mockResolvedValue(state({
    lead_status: "lost",
    current_quote: { ...QUOTE, status: "accepted" },
    booking_blocked: "This lead is lost.", can_book: false,
  }));
  adminGetVisit.mockResolvedValue({ lead_status: "lost", can_record: false,
    blocked: "This lead is closed (Driver did not come to the booked visit).",
    recorded: { came: false, at: "2026-12-11T16:00:00+00:00", referral_fee_cents: 0,
      install_value_cents: 0, label: "Did not come" } });
  await render();
  const recorded = container.querySelector('[data-testid="admin-visit-recorded"]');
  expect(recorded.textContent).toContain("Did not come");
  expect(container.querySelector('[data-testid="admin-visit-came"]')).toBeNull();
  expect(container.querySelector('[data-testid="admin-visit-no-show"]')).toBeNull();
});

test("the booking action is named for what it does: book and release", async () => {
  adminGetQuote.mockResolvedValue(state({
    current_quote: { ...QUOTE, status: "accepted", accepted_at: "2026-12-08T16:00:00+00:00" },
    booking_blocked: null, can_book: true,
  }));
  await render();
  const button = container.querySelector('[data-testid="admin-quote-book"]');
  expect(button.textContent).toContain("Book and release");
  expect(text()).toContain("arrival reference");
});

test("a released lead shows the reference the desk read to the driver", async () => {
  adminGetQuote.mockResolvedValue(state({
    lead_status: "booked",
    current_quote: { ...QUOTE, status: "accepted" },
    booking_blocked: "This lead is booked.", can_book: false,
    released_at: "2026-12-10T18:00:00+00:00",
    arrival_reference: "T4T-ABC234",
  }));
  await render();
  const badge = container.querySelector('[data-testid="admin-quote-booked"]');
  expect(badge.textContent).toContain("Released");
  expect(badge.textContent).toContain("T4T-ABC234");
});


test("an accepted quote ready to book shows Ready to book, never Booking blocked: checking", async () => {
  adminGetQuote.mockResolvedValue(state({
    current_quote: { ...QUOTE, status: "accepted", accepted_at: "2026-12-08T16:00:00+00:00" },
    booking_blocked: null,
    can_book: true,
  }));
  await render();
  expect(container.querySelector('[data-testid="admin-quote-ready"]').textContent).toContain("Ready to book");
  expect(container.querySelector('[data-testid="admin-quote-blocked"]')).toBeNull();
  expect(text()).not.toContain("Booking blocked: checking");
});

test("copying the quote link logs manual fallback via adminMarkQuoteLinkCopied", async () => {
  adminMarkQuoteLinkCopied.mockResolvedValue({ recorded: true, quote_id: "quote-1", link: "/q/token" });
  Object.defineProperty(navigator, "clipboard", {
    configurable: true,
    value: { writeText: jest.fn().mockResolvedValue(undefined) },
  });
  await render();
  await click('[data-testid="admin-quote-copy-link"]');
  expect(navigator.clipboard.writeText).toHaveBeenCalledWith("/q/token");
  expect(adminMarkQuoteLinkCopied).toHaveBeenCalledWith("secret", "quote-1", expect.any(Object));
  expect(container.querySelector('[data-testid="admin-quote-copied"]').textContent)
    .toContain("driver's own channel");
});

test("a 409 already-booked error reloads the panel so stale state never contradicts the notice", async () => {
  adminGetQuote
    .mockResolvedValueOnce(state({
      current_quote: { ...QUOTE, status: "accepted", accepted_at: "2026-12-08T16:00:00+00:00" },
      booking_blocked: null,
      can_book: true,
    }))
    .mockResolvedValueOnce(state({
      lead_status: "booked",
      current_quote: { ...QUOTE, status: "accepted" },
      booking_blocked: "This lead is booked.",
      can_book: false,
      released_at: "2026-12-10T18:00:00+00:00",
      arrival_reference: "T4T-ABC234",
      release_delivery: {
        driver: { ok: false, status: "failed", error: "OSError", to: "dana@example.com" },
        shop: { ok: false, status: "failed", error: "OSError", to: "shop@example.com" },
      },
    }));
  adminBookLead.mockRejectedValue({
    response: { status: 409, data: { detail: "This lead is booked." } },
  });
  await render();
  await click('[data-testid="admin-quote-book"]');
  expect(container.querySelector('[data-testid="admin-quote-booked"]').textContent).toContain("T4T-ABC234");
  expect(container.querySelector('[data-testid="admin-quote-book"]')).toBeNull();
  expect(container.querySelector('[data-testid="admin-quote-release-delivery"]').textContent).toContain("NOT SENT");
});

test("displays full-day bay capacity status and sends override_capacity only when explicitly checked", async () => {
  adminGetQuote.mockResolvedValue(state({
    current_quote: { ...QUOTE, status: "accepted", accepted_at: "2026-12-08T16:00:00+00:00" },
    booking_blocked: null,
    can_book: true,
    capacity_status: { date: "2026-12-11", booked: 4, capacity: 4, full: true },
  }));
  adminBookLead.mockResolvedValue({});
  await render();

  const cap = container.querySelector('[data-testid="admin-quote-capacity"]');
  expect(cap.textContent).toContain("4 of 4 booked");
  expect(cap.textContent).toContain("full for this day");

  await click('[data-testid="admin-quote-override-capacity"]');
  expect(container.querySelector('[data-testid="admin-quote-book"]').disabled).toBe(true);
  await setValue('[data-testid="admin-quote-capacity-note"]', "Counter confirmed one extra slot");
  await click('[data-testid="admin-quote-book"]');
  expect(adminBookLead).toHaveBeenCalledWith("secret", "lead-1", {
    appointment_at: "2026-12-11T09:30",
    override_capacity: true,
    shop_confirmed_capacity: true,
    note: "Counter confirmed one extra slot",
  });
});

test("changing the appointment date refreshes bay load and clears the full-day warning when open", async () => {
  adminGetQuote
    .mockResolvedValueOnce(state({
      current_quote: { ...QUOTE, status: "accepted", accepted_at: "2026-12-08T16:00:00+00:00" },
      booking_blocked: null,
      can_book: true,
      capacity_status: { date: "2026-12-11", booked: 4, capacity: 4, full: true },
    }))
    .mockResolvedValueOnce(state({
      capacity_status: { date: "2026-12-12", booked: 0, capacity: 4, full: false },
    }));
  await render();
  expect(container.querySelector('[data-testid="admin-quote-override-capacity"]')).not.toBeNull();

  await setValue('[data-testid="admin-quote-appointment"]', "2026-12-12T10:00");
  await act(async () => { await Promise.resolve(); });

  expect(adminGetQuote).toHaveBeenCalledWith("secret", "lead-1", "2026-12-12T10:00");
  expect(container.querySelector('[data-testid="admin-quote-capacity"]').textContent).toContain("0 of 4 booked");
  expect(container.querySelector('[data-testid="admin-quote-override-capacity"]')).toBeNull();
});

test("a queued release message reads as queued, never as NOT SENT", async () => {
  adminGetQuote.mockResolvedValue(state({
    lead_status: "booked",
    current_quote: { ...QUOTE, status: "accepted" },
    booking_blocked: "This lead is booked.",
    can_book: false,
    released_at: "2026-12-10T18:00:00+00:00",
    arrival_reference: "T4T-ABC234",
    release_delivery: {
      driver: { ok: true, status: "queued", to: "dana@example.com" },
      shop: { ok: true, status: "queued", to: "shop@example.com" },
    },
  }));
  await render();
  const box = container.querySelector('[data-testid="admin-quote-release-delivery"]');
  expect(box.textContent).toContain("queued — sending now");
  expect(box.textContent).not.toContain("NOT SENT");
});
