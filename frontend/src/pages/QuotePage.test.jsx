import React, { act } from "react";
import axios from "axios";
import { createRoot } from "react-dom/client";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import QuotePage from "@/pages/QuotePage";

jest.mock("axios");

jest.mock("@/components/site/Seo", () => ({ Seo: () => null }));

const token = "tok_abc123";

const quote = (overrides = {}) => ({
  status: "sent",
  accepted: false,
  can_accept: true,
  expired: false,
  package_label: "Set of 4",
  tire_count: 4,
  brand: "Toyo",
  condition: "new",
  tire_size: "225/45R17",
  vehicle: "2018 Honda Civic",
  price_all_in_cents: 56500,
  price_display: "$565.00",
  appointment_at: "2026-12-11T09:30:00+00:00",
  expires_at: "2026-12-11T04:30:00+00:00",
  expires_in_seconds: 51 * 3600,
  accepted_at: null,
  shop: {
    name: "Bytown Commercial Tires",
    address: "3165 Swansea Crescent",
    postal_code: "K1G 3W5",
    phone: "+16135550100",
    counter_contact_name: "Marc",
  },
  // Pre-release: the name is there, the location is not (AG-0120).
  released: false,
  released_at: null,
  arrival_reference: null,
  city: "Ottawa",
  inclusions: [
    { label: "The tires", included: true },
    { label: "Mounting", included: true },
    { label: "Balancing", included: true },
    { label: "Taking the old tires away", included: true },
    { label: "Taxes", included: true },
  ],
  checked: { confirmed_at: "2026-12-09T14:12:00+00:00", confirmed_by: "shop", note: null },
  recheck: { can_request: false, reason_code: "too_recent", requested_at: null,
             checked_at: "2026-12-09T14:12:00+00:00", age_hours: 2, min_age_hours: 24 },
  ...overrides,
});

let container;
let root;

beforeEach(() => {
  jest.clearAllMocks();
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
      <MemoryRouter initialEntries={[`/q/${token}`]}>
        <Routes>
          <Route path="/q/:token" element={<QuotePage />} />
        </Routes>
      </MemoryRouter>,
    );
  });
  await act(async () => { await Promise.resolve(); });
};

const text = () => container.textContent;

test("shows the set, the all-in price and the shop", async () => {
  axios.get.mockResolvedValueOnce({ data: quote() });
  await render();
  expect(axios.get).toHaveBeenCalledWith(`/api/public/quotes/${token}`);
  expect(text()).toContain("$565.00");
  expect(text()).toContain("Set of 4");
  expect(text()).toContain("225/45R17");
  // The driver's own car, carried from the request (checkpoint 9 review).
  expect(text()).toContain("2018 Honda Civic");
  // The shop is named from the start; the street waits for the booking (AG-0120).
  expect(text()).toContain("Bytown Commercial Tires");
  expect(text()).not.toContain("3165 Swansea Crescent");
  expect(text()).toContain("Ottawa");
  expect(container.querySelector('[data-testid="quote-accept"]')).not.toBeNull();
});

test("shows what the all-in price covers and who checked it", async () => {
  axios.get.mockResolvedValueOnce({ data: quote({
    inclusions: [
      { label: "The tires", included: true },
      { label: "Mounting", included: true },
      { label: "Taking the old tires away", included: false },
    ],
    checked: { confirmed_at: "2026-12-09T14:12:00+00:00", confirmed_by: "operator",
               note: "Four left, first come." },
  }) });
  await render();
  const list = container.querySelector('[data-testid="quote-inclusions"]');
  expect(list.textContent).toContain("Mounting");
  expect(list.textContent).toContain("Taking the old tires away — not included");
  const checked = container.querySelector('[data-testid="quote-checked"]');
  expect(checked.textContent).toContain("Checked with Bytown Commercial Tires");
  expect(checked.textContent).toContain("our desk");
  expect(checked.textContent).not.toContain("Four left, first come."); // Free-form shop notes are private.
});

test("shows the window the shop named, with the date pinned to it", async () => {
  axios.get.mockResolvedValueOnce({ data: quote({
    checked: { confirmed_at: "2026-12-09T14:12:00+00:00", confirmed_by: "shop", note: null,
               window: "Thu 10 Dec, morning" },
  }) });
  await render();
  const checked = container.querySelector('[data-testid="quote-checked"]');
  expect(checked.textContent).toContain("They can take it Thu 10 Dec, morning.");
});

test("offers one tap to check an aged price again", async () => {
  axios.get.mockResolvedValueOnce({ data: quote({
    recheck: { can_request: true, reason_code: null, requested_at: null,
               checked_at: "2026-12-07T14:12:00+00:00", age_hours: 49, min_age_hours: 24 },
  }) });
  await render();
  expect(container.querySelector('[data-testid="quote-recheck"]').textContent)
    .toContain("49 hours ago");
  axios.post.mockResolvedValueOnce({ data: { requested: true, quote: quote({
    recheck: { can_request: false, reason_code: "just_requested",
               requested_at: "2026-12-09T16:00:00+00:00", age_hours: 49, min_age_hours: 24 },
  }) } });

  const button = container.querySelector('[data-testid="quote-recheck-button"]');
  await act(async () => { button.dispatchEvent(new MouseEvent("click", { bubbles: true })); });
  await act(async () => { await Promise.resolve(); });

  expect(axios.post).toHaveBeenCalledWith(`/api/public/quotes/${token}/recheck`);
  expect(container.querySelector('[data-testid="quote-recheck"]').textContent)
    .toContain("We’re checking that price");
  expect(container.querySelector('[data-testid="quote-recheck-button"]')).toBeNull();
});

test("shows the request as already in when the page is reopened", async () => {
  axios.get.mockResolvedValueOnce({ data: quote({
    recheck: { can_request: false, reason_code: "just_requested",
               requested_at: "2026-12-09T16:00:00+00:00", age_hours: 49, min_age_hours: 24 },
  }) });
  await render();
  expect(container.querySelector('[data-testid="quote-recheck"]').textContent)
    .toContain("We’re checking that price");
  expect(container.querySelector('[data-testid="quote-recheck-button"]')).toBeNull();
});

test("keeps the request quiet on a price checked this morning", async () => {
  axios.get.mockResolvedValueOnce({ data: quote() });
  await render();
  expect(container.querySelector('[data-testid="quote-recheck"]')).toBeNull();
});

test("shows no checklist when the quote carries none", async () => {
  axios.get.mockResolvedValueOnce({ data: quote({ inclusions: [], checked: {} }) });
  await render();
  expect(container.querySelector('[data-testid="quote-inclusions"]')).toBeNull();
  expect(container.querySelector('[data-testid="quote-checked"]')).toBeNull();
});

test("says nothing about locked stock, payments taken or a confirmed booking", async () => {
  axios.get.mockResolvedValueOnce({ data: quote() });
  await render();
  // The page may only promise what a shop has confirmed. No hold, no booking, no charge.
  expect(text()).not.toMatch(/reserved|set aside|held for you|is booked|your booking|has been charged to/i);
  expect(text()).toContain("Nothing is paid yet");
  expect(text()).toContain("No payment or card needed");
  expect(text()).toContain("You pay the shop at install");
});

test("a bad link explains itself instead of showing a price", async () => {
  axios.get.mockRejectedValueOnce({ response: { status: 404, data: { detail: "That quote link is not valid. Ask for a fresh one." } } });
  await render();
  expect(container.querySelector('[data-testid="quote-problem"]')).not.toBeNull();
  expect(text()).toContain("not valid");
  expect(container.querySelector('[data-testid="quote-accept"]')).toBeNull();
});

test("accepting posts once and then shows the accepted state", async () => {
  axios.get.mockResolvedValueOnce({ data: quote() });
  await render();
  axios.post.mockResolvedValueOnce({
    data: {
      already_accepted: false,
      quote: quote({ status: "accepted", accepted: true, can_accept: false, accepted_at: "2026-12-08T14:00:00+00:00" }),
    },
  });
  await act(async () => {
    container.querySelector('[data-testid="quote-accept"]').dispatchEvent(new MouseEvent("click", { bubbles: true }));
  });
  await act(async () => { await Promise.resolve(); });
  expect(axios.post).toHaveBeenCalledWith(`/api/public/quotes/${token}/accept`);
  expect(axios.post).toHaveBeenCalledTimes(1);
  expect(container.querySelector('[data-testid="quote-accepted"]')).not.toBeNull();
  expect(container.querySelector('[data-testid="quote-accept"]')).toBeNull();
});

test("an expired quote offers no button and asks the driver to get a fresh price", async () => {
  axios.get.mockResolvedValueOnce({ data: quote({ status: "expired", can_accept: false, expired: true, expires_in_seconds: -60 }) });
  await render();
  expect(container.querySelector('[data-testid="quote-accept"]')).toBeNull();
  expect(container.querySelector('[data-testid="quote-expired"]')).not.toBeNull();
  expect(text()).toContain("expired");
});

test("a refusal while accepting is shown and the quote is re-read", async () => {
  axios.get.mockResolvedValueOnce({ data: quote() });
  await render();
  axios.post.mockRejectedValueOnce({ response: { status: 409, data: { detail: "This quote expired. Ask for a fresh one." } } });
  axios.get.mockResolvedValueOnce({ data: quote({ status: "expired", can_accept: false, expired: true }) });
  await act(async () => {
    container.querySelector('[data-testid="quote-accept"]').dispatchEvent(new MouseEvent("click", { bubbles: true }));
  });
  await act(async () => { await Promise.resolve(); });
  await act(async () => { await Promise.resolve(); });
  expect(axios.get).toHaveBeenCalledTimes(2);
  expect(container.querySelector('[data-testid="quote-expired"]')).not.toBeNull();
});

test("the page stores nothing in the browser and sets no cookie", async () => {
  axios.get.mockResolvedValueOnce({ data: quote() });
  await render();
  expect(Object.keys(window.localStorage).filter((key) => key.includes("quote"))).toEqual([]);
  expect(document.cookie).toBe("");
});

test("shows the shop's phone readably and calls the time the shop's, not the driver's", async () => {
  axios.get.mockResolvedValueOnce({ data: quote({ released: true, released_at: "2026-12-10T18:00:00+00:00" }) });
  await render();
  // The number the shop gave us is shown the way a person would say it, not as raw digits.
  expect(container.querySelector('[data-testid="quote-phone"]').textContent).toBe("(613) 555-0100");
  expect(container.querySelector('[data-testid="quote-phone"]').getAttribute("href")).toBe("tel:+16135550100");
  // The driver never picked this time; the shop offered it after we asked.
  expect(container.querySelector('[data-testid="quote-appointment"]').textContent).toContain("Dec 11, 2026");
  expect(text()).toContain("Offered install time");
  expect(text()).not.toContain("asked for");
});

test("says how much notice a shop needs when no time has been set", async () => {
  axios.get.mockResolvedValueOnce({ data: quote({
    appointment_at: null,
    earliest_notice: {
      hours: 24,
      at: "2026-12-10T15:00:00+00:00",
      label: "Thursday, December 10",
      line: "Most shops need about a day's notice, so the earliest this can usually be fitted is Thursday, December 10.",
    },
  }) });
  await render();
  const line = container.querySelector('[data-testid="quote-earliest-notice"]');
  expect(line.textContent).toContain("No time set yet.");
  expect(line.textContent).toContain("a day's notice");
  expect(line.textContent).toContain("Thursday, December 10");
  // It is a sentence about the shop's notice, not a promise of a slot.
  expect(line.textContent.toLowerCase()).not.toContain("booked");
  expect(container.querySelector('[data-testid="quote-appointment"]')).toBeNull();
});

test("says nothing about notice once the shop has named a time", async () => {
  axios.get.mockResolvedValueOnce({ data: quote({
    earliest_notice: { hours: 24, at: "2026-12-10T15:00:00+00:00", label: "Thursday, December 10",
                       line: "Most shops need about a day's notice." },
  }) });
  await render();
  expect(container.querySelector('[data-testid="quote-earliest-notice"]')).toBeNull();
  expect(container.querySelector('[data-testid="quote-appointment"]').textContent)
    .toContain("Dec 11, 2026");
});

test("keeps where the shop is to itself until the desk books the visit", async () => {
  axios.get.mockResolvedValueOnce({ data: quote({
    shop: null, released: false, released_at: null, arrival_reference: null,
    area: "K1G", checked: { confirmed_at: "2026-12-09T14:12:00+00:00", confirmed_by: "shop", note: null },
  }) });
  await render();
  // The address is absent from the payload, so the page cannot print it even by accident.
  expect(text()).not.toContain("Bytown Commercial Tires");
  expect(text()).not.toContain("3165 Swansea Crescent");
  expect(container.querySelector('[data-testid="quote-shop"]')).toBeNull();
  expect(container.querySelector('[data-testid="quote-area"]').textContent).toContain("K1G");
  expect(container.querySelector('[data-testid="quote-release-note"]').textContent)
    .toContain("as soon as we book your visit");
  // The quote is still decidable: the set and the price are there.
  expect(text()).toContain("$565.00");
  expect(container.querySelector('[data-testid="quote-accept"]')).not.toBeNull();
});

test("keeps the shop anonymous and the street back until the visit is booked", async () => {
  axios.get.mockResolvedValueOnce({ data: quote({
    shop: { name: "Verified Partner · Ottawa (K1G)", identity_hidden: true }, released: false,
    released_at: null, arrival_reference: null, area: "K1G",
  }) });
  await render();
  // Double-blind before the release: the driver sees the partner area label and nothing that
  // would let them phone the counter directly and skip the relay.
  expect(container.querySelector('[data-testid="quote-shop"]').textContent)
    .toBe("Verified Partner · Ottawa (K1G)");
  expect(text()).not.toContain("Bytown Commercial Tires");
  expect(text()).not.toContain("3165 Swansea Crescent");
  expect(text()).not.toContain("K1G 3W5");
  expect(text()).not.toContain("(613) 555-0100");
  expect(text()).not.toContain("Marc");
  expect(container.querySelector('[data-testid="quote-phone"]')).toBeNull();
  expect(container.querySelector('[data-testid="quote-address"]')).toBeNull();
  expect(container.querySelector('[data-testid="quote-contact"]')).toBeNull();
  expect(container.querySelector('[data-testid="quote-arrival-reference"]')).toBeNull();
  // It says when the rest arrives, without naming the shop it is coming from.
  expect(container.querySelector('[data-testid="quote-release-note"]').textContent)
    .toContain("Arrival Code");
  expect(text()).toContain("$565.00");
});

test("names the shop, the street and the arrival reference once released", async () => {
  axios.get.mockResolvedValueOnce({ data: quote({
    released: true, released_at: "2026-12-10T18:00:00+00:00", arrival_reference: "T4T-ABC234",
  }) });
  await render();
  expect(text()).toContain("Bytown Commercial Tires");
  expect(text()).toContain("3165 Swansea Crescent");
  expect(container.querySelector('[data-testid="quote-arrival-reference"]').textContent)
    .toContain("T4T-ABC234");
  expect(container.querySelector('[data-testid="quote-release-note"]')).toBeNull();
});

// ------------------------------------------------------- what happened to the email (AG-0116)

const emailed = (overrides = {}) => ({
  on_file: true,
  masked_to: "d•••@example.com",
  emailed: true,
  sent_at: "2026-12-09T15:05:00+00:00",
  can_resend: true,
  ...overrides,
});

test("says we emailed the quote, with the address masked", async () => {
  axios.get.mockResolvedValueOnce({ data: quote({ email: emailed() }) });
  await render();
  const line = container.querySelector('[data-testid="quote-email-line"]');
  expect(line.textContent).toContain("We sent this quote to d•••@example.com");
  expect(text()).not.toContain("dana@example.com");
  expect(container.querySelector('[data-testid="quote-resend"]').textContent)
    .toBe("Email it to me again");
});

test("does not claim an email left when only the console transport had it", async () => {
  axios.get.mockResolvedValueOnce({ data: quote({ email: emailed({ emailed: false }) }) });
  await render();
  const line = container.querySelector('[data-testid="quote-email-line"]');
  expect(line.textContent).toContain("We couldn’t email this quote to d•••@example.com");
  expect(line.textContent).toContain("this page is your copy");
  expect(line.textContent).not.toContain("We emailed this quote");
});

test("resends once and says it went again", async () => {
  axios.get.mockResolvedValueOnce({ data: quote({ email: emailed() }) });
  await render();
  axios.post.mockResolvedValueOnce({
    data: { email: emailed({ sent_at: "2026-12-09T16:00:00+00:00" }), delivery: { ok: true, error: null } },
  });

  const button = container.querySelector('[data-testid="quote-resend"]');
  await act(async () => { button.dispatchEvent(new MouseEvent("click", { bubbles: true })); });
  await act(async () => { await Promise.resolve(); });

  expect(axios.post).toHaveBeenCalledWith(`/api/public/quotes/${token}/resend`);
  expect(container.querySelector('[data-testid="quote-resend-note"]').textContent)
    .toBe("Sent again to d•••@example.com.");
});

test("a resend that still does not leave says so instead of pretending", async () => {
  axios.get.mockResolvedValueOnce({ data: quote({ email: emailed({ emailed: false }) }) });
  await render();
  axios.post.mockResolvedValueOnce({
    data: { email: emailed({ emailed: false }), delivery: { ok: false, error: "SMTPAuthenticationError" } },
  });

  const button = container.querySelector('[data-testid="quote-resend"]');
  await act(async () => { button.dispatchEvent(new MouseEvent("click", { bubbles: true })); });
  await act(async () => { await Promise.resolve(); });

  const note = container.querySelector('[data-testid="quote-resend-note"]').textContent;
  expect(note).toContain("latest send did not go out");
  expect(note).toContain("This page is your copy");
});

test("a refused resend shows the reason and keeps the quote", async () => {
  axios.get.mockResolvedValueOnce({ data: quote({ email: emailed() }) });
  await render();
  axios.post.mockRejectedValueOnce({
    response: { status: 429, data: { detail: "We have just sent that a few times. Give it a few minutes, then try again." } },
  });

  const button = container.querySelector('[data-testid="quote-resend"]');
  await act(async () => { button.dispatchEvent(new MouseEvent("click", { bubbles: true })); });
  await act(async () => { await Promise.resolve(); });

  expect(container.querySelector('[data-testid="quote-resend-problem"]').textContent)
    .toContain("few times");
  expect(container.querySelector('[data-testid="quote-accept"]')).not.toBeNull();
});

test("says nothing about email when no address is on file", async () => {
  axios.get.mockResolvedValueOnce({ data: quote({
    email: { on_file: false, masked_to: "", emailed: false, sent_at: null, can_resend: false },
  }) });
  await render();
  expect(container.querySelector('[data-testid="quote-email"]')).toBeNull();
});

test("never renders a doubled full stop after timestamps ending in p.m.", async () => {
  axios.get.mockResolvedValueOnce({ data: quote() });
  await render();
  const checked = container.querySelector('[data-testid="quote-checked"]')?.textContent || "";
  const email = container.querySelector('[data-testid="quote-email-line"]')?.textContent || "";
  const expiry = container.querySelector('[data-testid="quote-expiry"]')?.textContent || "";
  expect(checked).not.toContain("..");
  expect(email).not.toContain("..");
  expect(expiry).not.toContain("..");
});


test("AG-0281: released quote renders high-contrast counter Arrival Pass with Maps link and calendar button", async () => {
  axios.get.mockResolvedValueOnce({
    data: quote({
      accepted: true,
      can_accept: false,
      released: true,
      arrival_reference: "T4T-4829",
      appointment_at: "2026-12-30T15:00:00+00:00",
      shop: {
        name: "Bayfront Tire",
        address: "100 Main St W",
        postal_code: "L8P 1A1",
        phone: "9055550101",
        counter_contact_name: "Dev",
        identity_hidden: false,
      },
    }),
  });
  await render();
  const pass = container.querySelector('[data-testid="quote-arrival-pass"]');
  expect(pass).not.toBeNull();
  expect(pass.textContent).toContain("T4T-4829");
  expect(container.querySelector('[data-testid="quote-directions-link"]').getAttribute("href"))
    .toContain("google.com/maps/search");
  expect(container.querySelector('[data-testid="quote-calendar-download"]')).not.toBeNull();
});

test("AG-0281: driver can pick an optional preferred timing chip before accepting a quote", async () => {
  axios.get.mockResolvedValueOnce({ data: quote() });
  await render();
  const chip = [...container.querySelectorAll('[data-testid="quote-timing-prefs"] button')]
    .find((b) => /tomorrow morning/i.test(b.textContent));
  expect(chip).not.toBeNull();
  await act(async () => { chip.click(); });
  axios.post.mockResolvedValueOnce({ data: { quote: quote({ accepted: true, can_accept: false }) } });
  const acceptBtn = container.querySelector('[data-testid="quote-accept"]');
  await act(async () => { acceptBtn.click(); });
  expect(axios.post).toHaveBeenCalledWith(
    expect.stringContaining("/accept"),
    { timing_note: "Tomorrow morning" },
  );
});

test("a withdrawn quote never shows the old price or an acceptance control", async () => {
  axios.get.mockResolvedValueOnce({ data: quote({ status: "superseded" }) });
  await render();
  expect(container.querySelector('[data-testid="quote-superseded"]')).not.toBeNull();
  expect(text()).toContain("no longer current");
  expect(text()).not.toContain("$565.00");
  expect(container.querySelector('[data-testid="quote-accept"]')).toBeNull();
});
