import { act } from "react";
import { createRoot } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import AdminDeskPage from "@/pages/AdminDeskPage";

// The token now lives in the tab's session rather than in a box on each screen, so a test signs in
// the way the gate does: once, before the screen mounts.
const signIn = (token = "secret") =>
  window.sessionStorage.setItem(
    "t4t.admin.session",
    JSON.stringify({ token, name: "Test Operator", role: "operator", email: "" })
  );

jest.mock("@/lib/deskApi", () => ({
  adminDesk: jest.fn(),
  adminMetrics: jest.fn(),
  adminAskMessage: jest.fn(),
  adminRunReceipts: jest.fn(),
  adminSendReceipt: jest.fn(),
  adminRecoverWithdrawnBooking: jest.fn(),
  adminResolveDriverFollowup: jest.fn(),
  // Tomorrow's list reads on its own, so it needs an answer here even in a test about something else.
  adminTomorrowAppointments: jest.fn(),
}));

const { adminAskMessage, adminDesk, adminMetrics, adminRunReceipts, adminSendReceipt,
  adminRecoverWithdrawnBooking, adminTomorrowAppointments } = require("@/lib/deskApi");

// The mocked module is reset between tests, so tomorrow's list is re-answered for each one. An empty
// day keeps this file about the desk it was written for.
beforeEach(() => {
  adminTomorrowAppointments.mockResolvedValue({ date: "2026-01-01", appointments: [] });
});

const DAY = {
  city: "Hamilton",
  city_slug: "hamilton",
  headline: "Call Mountain Tire Centre about T4T-4821: asked 150 minutes ago and no answer.",
  counts: { recheck: 1, gone: 1, waiting: 1, no_offer: 1, awaiting_shop: 2, chase: 1, nudge: 1,
    receipts_due: 2, receipts_sendable: 2 },
  calls_now: 1,
  one_email: 1,
  chase: [
    { lead_id: "lead-chase", reference: "T4T-4821", city: "Hamilton", shop_id: "shop-1",
      shop_name: "Mountain Tire Centre", shop_phone: "+19055551234", shop_email: "mtc@example.com",
      asked_at: "2026-12-09T05:00:00+00:00", waiting_minutes: 150, chase: true,
      desk_minutes: 120, chase_after_minutes: 90, move_on_after_minutes: 180, move_on_due: false,
      alternatives: [], next_shop_note:
        "No other shop in this city holds a live price for this request, so there is nobody else to ask.",
      tire_size: "205/55R16", need: "buy_4",
      why_now: "quiet for 2 hours of desk time - a call beats a second email" },
  ],
  waiting: [
    { lead_id: "lead-wait", reference: "T4T-4900", city: "Hamilton", need: "buy_4", need_label: "A set of 4",
      tire_size: "205/55R16", urgency: "this_week", urgency_label: "This week", budget: "600_800",
      budget_label: "$600-$800", contact_method: "email", age_minutes: 25, asked_before: false,
      why_now: "an agreed offer matches this size exactly",
      recommended: { shop_id: "shop-1", shop_name: "Bayfront Tire and Auto", price_all_in_cents: 55900,
        offer_id: "offer-1", package_label: "Set of 4", brand: "Michelin", turn_count: 0, first_choice: true },
      options: [], shop_count: 1 },
  ],
  awaiting_shop: [],
  recheck: [
    { lead_id: "lead-check", reference: "T4T-4870", city: "Hamilton", tire_size: "205/55R16", need: "buy_4",
      shop_id: "shop-1", shop_name: "Mountain Tire Centre", shop_phone: "+19055551234",
      price_all_in_cents: 48000, quote_status: "sent", requested_at: "2026-12-09T09:00:00+00:00",
      waiting_minutes: 540, why_now: "the driver asked for a fresh check and is still waiting" },
  ],
  gone: [
    { lead_id: "lead-gone", reference: "T4T-4880", city: "Hamilton", tire_size: "215/65R16", need: "buy_4",
      need_label: "A set of 4", gone_shop_id: "shop-9", gone_shop_name: "Barton Tire",
      answer_note: "Sold the last set this morning.", answered_at: "2026-12-09T10:00:00+00:00",
      waiting_minutes: 120, exact: true, why_now: "the shop said gone - offer the closest thing we can actually confirm",
      alternatives: [
        { shop_id: "shop-1", shop_name: "Bayfront Tire and Auto", price_all_in_cents: 55900,
          brand: "Michelin", matches: true, differences: [] },
      ] },
  ],
  nudge: [{ shop_id: "shop-2", shop_name: "Delta Tire", city: "Hamilton", has_link: true,
    email: "delta@example.com", stale_offers: 2 }],
  no_offer: [{ lead_id: "lead-none", reference: "T4T-4850", city: "Hamilton", tire_size: "235/65R17",
    age_minutes: 300 }],
  receipts: {
    due: [
      { shop_id: "shop-1", shop_name: "Bayfront Tire and Auto", city: "hamilton",
        shop_email: "bayfront@example.com", last_sent_at: null,
        week: { asked: 6, answered: 4, open: 2 },
        summary: "We sent you 6 requests, you answered 4, 3 you still had, no install recorded yet." },
      { shop_id: "shop-2", shop_name: "Delta Tire", city: "hamilton",
        shop_email: "delta@example.com", last_sent_at: null,
        week: { asked: 0, answered: 0, open: 0 },
        summary: "No driver requests came your way this period. Your prices are still listed." },
    ],
    skipped: [{ shop_id: "shop-3", shop_name: "Dundas Auto", city: "hamilton", reason: "no email address" }],
  },
};

let container;
let root;

beforeEach(() => {
  signIn("secret");
  jest.clearAllMocks();
  adminDesk.mockResolvedValue(DAY);
  // The funnel is context, not the day's work: the desk tests stay about the desk.
  adminMetrics.mockResolvedValue(null);
  adminAskMessage.mockResolvedValue({ shop_name: "Bayfront Tire and Auto", text: "Hi Bayfront..." });
  adminRunReceipts.mockResolvedValue({ sent_count: 2, failed: [] });
  adminSendReceipt.mockResolvedValue({ ok: true });
  container = document.createElement("div");
  document.body.appendChild(container);
  root = createRoot(container);
});

afterEach(() => {
  act(() => root.unmount());
  container.remove();
});

const render = async () => {
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={["/admin/desk"]}>
        <AdminDeskPage />
      </MemoryRouter>,
    );
  });
};

const open = async () => {
  const button = [...container.querySelectorAll("button")].find((b) => /open the desk/i.test(b.textContent));
  await act(async () => {
    button.dispatchEvent(new MouseEvent("click", { bubbles: true }));
  });
};

test("a signed-in tab opens the desk itself, with no token to paste", async () => {
  await render();
  expect(container.textContent).toContain("Today");
  expect(container.querySelector('input[type="password"]')).toBeNull();
  expect(adminDesk).toHaveBeenCalledWith("secret", "");
});

test("the day opens on the thing that expires first, with the counts beside it", async () => {
  await render();
  await open();
  expect(adminDesk).toHaveBeenCalledWith("secret", "");
  expect(container.querySelector('[data-testid="desk-headline"]').textContent).toContain("Call Mountain Tire Centre");
  const values = [...container.querySelectorAll('[data-testid="desk-count-value"]')].map((el) => el.textContent);
  expect(values).toEqual(["1", "1", "1", "1", "2", "1", "2"]);
});

test("a chase is a phone number and a way to record the answer", async () => {
  await render();
  await open();
  const chase = container.querySelector('[data-testid="desk-chase"]');
  expect(chase.textContent).toContain("Mountain Tire Centre");
  expect(chase.querySelector('a[href^="tel:"]').getAttribute("href")).toBe("tel:+19055551234");
  expect(chase.querySelector('a[href*="/admin/leads?lead=lead-chase"]')).not.toBeNull();
  // The clock that put this row on the list counts desk hours, so that is what it reports.
  expect(chase.textContent).toContain("quiet 2h of desk time");
  // And when nobody else holds a price, it says so rather than showing an empty space.
  expect(chase.textContent).toContain("No other shop in this city holds a live price");
});

test("a driver asking for a fresh check is the first row on the desk", async () => {
  await render();
  await open();
  const recheck = container.querySelector('[data-testid="desk-recheck"]');
  expect(recheck.textContent).toContain("T4T-4870");
  expect(recheck.textContent).toContain("Mountain Tire Centre");
  expect(recheck.textContent).toContain("$480 all-in");
  expect(recheck.textContent).toContain("waiting 9h");
  expect(recheck.querySelector('a[href*="/admin/leads?lead=lead-check"]')).not.toBeNull();
  expect(recheck.querySelector('a[href^="tel:"]').getAttribute("href")).toBe("tel:+19055551234");
});

test("a gone answer shows the shop that said no and the shops to try instead", async () => {
  await render();
  await open();
  const gone = container.querySelector('[data-testid="desk-gone"]');
  expect(gone.textContent).toContain("Barton Tire said no");
  expect(gone.textContent).toContain("Sold the last set this morning.");
  expect(gone.textContent).toContain("Bayfront Tire and Auto");
  expect(gone.textContent).toContain("$559 all-in");
  expect(gone.querySelector('a[href*="/admin/leads?lead=lead-gone"]').textContent).toContain("Ask the next shop");
});

test("a gone answer with nothing else priced says so instead of inventing an alternative", async () => {
  adminDesk.mockResolvedValue({
    ...DAY,
    gone: [{ ...DAY.gone[0], alternatives: [], exact: false }],
  });
  await render();
  await open();
  const gone = container.querySelector('[data-testid="desk-gone"]');
  expect(gone.textContent).toMatch(/nothing else in hamilton is priced/i);
  expect(gone.querySelector('a[href*="/admin/leads?lead=lead-gone"]').textContent).toContain("Record what happens");
});

test("a waiting request shows the price behind it and copies the exact words to send", async () => {
  await render();
  await open();
  const waiting = container.querySelector('[data-testid="desk-waiting"]');
  expect(waiting.textContent).toContain("Bayfront Tire and Auto");
  expect(waiting.textContent).toContain("$559 all-in");
  expect(waiting.textContent).toContain("$600-$800");

  const copy = [...waiting.querySelectorAll("button")].find((b) => /copy the ask/i.test(b.textContent));
  await act(async () => {
    copy.dispatchEvent(new MouseEvent("click", { bubbles: true }));
  });
  expect(adminAskMessage).toHaveBeenCalledWith("secret", "lead-wait", "shop-1");
  expect(container.querySelector('[data-testid="desk-notice"]').textContent).toMatch(/copied the words/i);
});

test("receipts owed are sent once, and the reasons for the skips are visible", async () => {
  await render();
  await open();
  const receipts = container.querySelector('[data-testid="desk-receipts"]');
  expect(receipts.textContent).toContain("Bayfront Tire and Auto");
  expect(receipts.textContent).toContain("no install recorded yet");
  expect(receipts.textContent).toContain("no email address");

  const send = container.querySelector('[data-testid="desk-send-receipts"]');
  await act(async () => {
    send.dispatchEvent(new MouseEvent("click", { bubbles: true }));
  });
  expect(adminRunReceipts).toHaveBeenCalledWith("secret", "", true);
  expect(container.querySelector('[data-testid="desk-notice"]').textContent).toBe("Sent 2 receipts.");
});

test("a rejected token is a sentence, not a stack trace", async () => {
  adminDesk.mockRejectedValue({ response: { status: 401, data: { detail: "nope" } } });
  await render();
  await open();
  expect(container.querySelector('[data-testid="desk-notice"]').textContent).toBe("Admin token rejected.");
});

test("shows bay-load badges on recommended shops and backup partners on alternatives", async () => {
  adminDesk.mockResolvedValue({
    ...DAY,
    waiting: [
      {
        ...DAY.waiting[0],
        recommended: {
          ...DAY.waiting[0].recommended,
          booked_today: 2,
          install_capacity_per_day: 4,
          at_capacity_today: false,
        },
      },
    ],
    alternatives: [
      {
        lead_id: "lead-alt",
        reference: "T4T-4999",
        city: "Hamilton",
        tire_size: "225/65R17",
        shop_id: "shop-9",
        shop_name: "Barton Tire",
        answer_note: "Offered Toyo instead.",
        waiting_minutes: 35,
        alternatives: [
          {
            shop_id: "shop-1",
            shop_name: "Bayfront Tire and Auto",
            price_all_in_cents: 61000,
            brand: "Michelin",
            booked_today: 4,
            install_capacity_per_day: 4,
            at_capacity_today: true,
          },
        ],
      },
    ],
  });
  await render();
  await open();
  expect(container.querySelector('[data-testid="desk-waiting"]').textContent).toContain("2/4 today");
  const alts = container.querySelector('[data-testid="desk-alternatives"]');
  expect(alts).not.toBeNull();
  expect(alts.textContent).toContain("Bayfront Tire and Auto");
  expect(alts.textContent).toContain("Full today (4/4)");
});

test("AG-0281: surfaces accepted quotes to book, phone-only draft quotes, and visits to reconcile", async () => {
  adminDesk.mockResolvedValue({
    ...DAY,
    accepted_to_book: [
      {
        lead_id: "lead-acc", reference: "T4T-9100", city: "Hamilton", shop_name: "Bayfront Tire",
        tire_size: "225/65R17", price_all_in_cents: 54000, waiting_minutes: 12,
        timing_note: "Tomorrow morning",
      },
    ],
    phone_quotes: [
      {
        lead_id: "lead-ph", reference: "T4T-9101", city: "Hamilton", shop_name: "Delta Tire",
        tire_size: "205/55R16", price_all_in_cents: 48000, contact_method: "text", waiting_minutes: 30,
      },
    ],
    visits_to_reconcile: [
      {
        lead_id: "lead-vis", reference: "T4T-9102", arrival_reference: "T4T-4829",
        shop_name: "Bayfront Tire", tire_size: "225/65R17", discrepancy: true,
        why_now: "driver check-in flagged a price change or unreported install",
        checkin_note: "Added $40 at counter",
      },
    ],
  });
  await render();
  await open();
  expect(container.querySelector('[data-testid="desk-accepted-book"]').textContent).toContain("Tomorrow morning");
  expect(container.querySelector('[data-testid="desk-phone-quotes"]').textContent).toContain("Prefers text");
  expect(container.querySelector('[data-testid="desk-visits-reconcile"]').textContent).toContain("T4T-4829");
});

test("shows saved requests needing email attention with a direct follow-up link", async () => {
  adminDesk.mockResolvedValue({ ...DAY, notification_attention: {
    count: 1, leads: [{ lead_id: "lead-retry", reference: "ABC12345", attempts: 1 }],
  } });
  await render();
  const warning = container.querySelector('[data-testid="desk-notification-attention"]');
  expect(warning.textContent).toContain("1 saved request needs email attention");
  expect(warning.textContent).toContain("Check the email log and retry worker");
  expect(warning.querySelector('a[href="/admin/leads?lead=lead-retry"]')).not.toBeNull();
});

test("a withdrawn booking is reconciled inline, and the confirmation stays disabled until both contacts are recorded", async () => {
  adminDesk.mockResolvedValue({ ...DAY, gone: [{ ...DAY.gone[0], was_booked: true }],
    driver_followups: [{ id: "fu-1", lead_id: "lead-gone", reference: "T4T-4880", contact_method: "email",
      was_booked: true, attempts: 2, last_error: "Email attempt failed; see server logs." }] });
  await render();
  await open();

  // The worker's technical string is translated into the operator's next action.
  const followups = container.querySelector('[data-testid="desk-driver-followups"]');
  expect(followups.textContent).toContain("The update email didn’t send — call the driver.");

  const start = container.querySelector('[data-testid="desk-recover-start"]');
  expect(start).not.toBeNull();
  await act(async () => { start.dispatchEvent(new MouseEvent("click", { bubbles: true })); });

  const confirm = container.querySelector('[data-testid="desk-recover-confirm"]');
  expect(container.querySelector('[data-testid="desk-recover-panel"]')).not.toBeNull();
  expect(confirm.disabled).toBe(true);
  await act(async () => { container.querySelector('[data-testid="desk-recover-driver"]').click(); });
  expect(confirm.disabled).toBe(true);
  await act(async () => { container.querySelector('[data-testid="desk-recover-shop"]').click(); });
  expect(confirm.disabled).toBe(true); // the note is still empty

  const cancel = [...container.querySelectorAll('[data-testid="desk-recover-panel"] button')]
    .find((b) => /cancel/i.test(b.textContent));
  await act(async () => { cancel.dispatchEvent(new MouseEvent("click", { bubbles: true })); });
  expect(container.querySelector('[data-testid="desk-recover-panel"]')).toBeNull();
  expect(adminRecoverWithdrawnBooking).not.toHaveBeenCalled();
});

test("a queue longer than the screen shows reads as 100+, not 100", async () => {
  adminDesk.mockResolvedValue({
    ...DAY,
    counts: { ...DAY.counts, awaiting_shop: 100, chase: 100 },
    shown_limit: 100,
    truncated: { awaiting_shop: true },
  });
  await render();
  await open();
  const values = [...container.querySelectorAll('[data-testid="desk-count-value"]')]
    .map((node) => node.textContent);
  expect(values).toContain("100+");
  expect(values).not.toContain("100");
});

test("a queue that hides nothing keeps the plain number", async () => {
  await render();
  await open();
  const values = [...container.querySelectorAll('[data-testid="desk-count-value"]')]
    .map((node) => node.textContent);
  expect(values.some((value) => value.includes("+"))).toBe(false);
});
