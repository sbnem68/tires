import { act } from "react";
import { createRoot } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import AdminDeskPage from "@/pages/AdminDeskPage";

jest.mock("@/lib/deskApi", () => ({
  adminDesk: jest.fn(),
  adminAskMessage: jest.fn(),
  adminRunReceipts: jest.fn(),
  adminSendReceipt: jest.fn(),
}));

const { adminAskMessage, adminDesk, adminRunReceipts, adminSendReceipt } = require("@/lib/deskApi");

const DAY = {
  city: "Hamilton",
  city_slug: "hamilton",
  headline: "Call Mountain Tire Centre about T4T-4821: asked 150 minutes ago and no answer.",
  counts: { waiting: 1, no_offer: 1, awaiting_shop: 2, chase: 1, nudge: 1, receipts_due: 2, receipts_sendable: 2 },
  calls_now: 1,
  one_email: 1,
  chase: [
    { lead_id: "lead-chase", reference: "T4T-4821", city: "Hamilton", shop_id: "shop-1",
      shop_name: "Mountain Tire Centre", shop_phone: "+19055551234", shop_email: "mtc@example.com",
      asked_at: "2026-12-09T05:00:00+00:00", waiting_minutes: 150, chase: true,
      tire_size: "205/55R16", need: "buy_4",
      why_now: "asked, no answer yet - a call beats a second email" },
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
  jest.clearAllMocks();
  adminDesk.mockResolvedValue(DAY);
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

const typeToken = async (value) => {
  const field = container.querySelector('input[type="password"]');
  const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, "value").set;
  await act(async () => {
    setter.call(field, value);
    field.dispatchEvent(new Event("input", { bubbles: true }));
  });
  return field;
};

const open = async () => {
  await typeToken("secret");
  const button = [...container.querySelectorAll("button")].find((b) => /open the desk/i.test(b.textContent));
  await act(async () => {
    button.dispatchEvent(new MouseEvent("click", { bubbles: true }));
  });
};

test("the desk asks for the token and does not call the API without it", async () => {
  await render();
  expect(container.textContent).toContain("Today");
  expect(adminDesk).not.toHaveBeenCalled();
  const button = [...container.querySelectorAll("button")].find((b) => /open the desk/i.test(b.textContent));
  await act(async () => {
    button.dispatchEvent(new MouseEvent("click", { bubbles: true }));
  });
  expect(adminDesk).not.toHaveBeenCalled();
  expect(container.querySelector('[data-testid="desk-notice"]').textContent).toMatch(/admin token/i);
});

test("the day opens on the thing that expires first, with the counts beside it", async () => {
  await render();
  await open();
  expect(adminDesk).toHaveBeenCalledWith("secret", "");
  expect(container.querySelector('[data-testid="desk-headline"]').textContent).toContain("Call Mountain Tire Centre");
  const values = [...container.querySelectorAll('[data-testid="desk-count-value"]')].map((el) => el.textContent);
  expect(values).toEqual(["1", "1", "2", "1", "2"]);
});

test("a chase is a phone number and a way to record the answer", async () => {
  await render();
  await open();
  const chase = container.querySelector('[data-testid="desk-chase"]');
  expect(chase.textContent).toContain("Mountain Tire Centre");
  expect(chase.querySelector('a[href^="tel:"]').getAttribute("href")).toBe("tel:+19055551234");
  expect(chase.querySelector('a[href*="/admin/leads?lead=lead-chase"]')).not.toBeNull();
  expect(chase.textContent).toContain("asked 2h ago");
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
