import React, { act } from "react";
import axios from "axios";
import { createRoot } from "react-dom/client";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import ShopPage from "@/pages/ShopPage";

jest.mock("axios");

jest.mock("@/components/site/Seo", () => ({ Seo: () => null }));

const token = "shop_tok_123";

const offer = (overrides = {}) => ({
  id: "o1",
  package_type: "set_of_4",
  package_label: "Set of 4",
  tire_size: "205/55R16",
  brand: "Michelin",
  brand_tier: "well_known",
  tire_type: "all_season",
  condition: "new",
  price_all_in_cents: 68000,
  availability_note: null,
  state: "live",
  state_label: "Showing to drivers. Confirmed this week.",
  confirmed_at: "2026-12-08T12:00:00+00:00",
  valid_until: "2026-12-14",
  needs_confirmation: false,
  ...overrides,
});

const view = (overrides = {}) => ({
  shop: {
    name: "Bytown Commercial Tires",
    city: "Ottawa",
    city_slug: "ottawa",
    status: "active",
    address: "3165 Swansea Crescent",
    phone: "+16135550100",
    install_capacity_per_day: 6,
    sells_used_tires: false,
  },
  summary: {
    total: 2,
    live: 1,
    needs_confirmation: 1,
    drafts: 0,
    checked_at: "2026-12-09T12:00:00+00:00",
    window_days: 7,
  },
  week: { days: 7, asked: 3, answered: 2, open: 1, since: "2026-12-02T00:00:00+00:00" },
  capacity: {
    limit: 4,
    used: 2,
    left: 2,
    per_package_cap: 2,
    packages: {
      pair: { used: 0, cap: 2, left: 2, label: "Pair" },
      set_of_4: { used: 2, cap: 2, left: 0, label: "Set of 4" },
    },
    full: false,
    upsell: null,
  },
  offers: [
    offer(),
    offer({
      id: "o2",
      tire_size: "225/45R17",
      brand: "Toyo",
      price_all_in_cents: 56500,
      state: "unconfirmed",
      state_label: "Hidden until you confirm this price for this week.",
      needs_confirmation: true,
    }),
  ],
  profile: {
    email: "shop@example.com",
    phone: "+16135550100",
    address: "3165 Swansea Crescent",
    contact_name: "Dev",
    capacity: 6,
    sells_used_tires: false,
    has_email: true,
    has_phone: true,
    has_address: true,
    has_capacity: true,
  },
  can_add: ["package_type", "tire_size", "brand", "price_all_in"],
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
      <MemoryRouter initialEntries={[`/shop/${token}`]}>
        <Routes>
          <Route path="/shop/:token" element={<ShopPage />} />
        </Routes>
      </MemoryRouter>,
    );
  });
  await act(async () => { await Promise.resolve(); });
};

const text = () => container.textContent;
const click = async (testId) => {
  await act(async () => {
    container.querySelector(`[data-testid="${testId}"]`).dispatchEvent(new MouseEvent("click", { bubbles: true }));
  });
  await act(async () => { await Promise.resolve(); });
};

test("one request answers the page: shop, summary and both offers", async () => {
  axios.get.mockResolvedValueOnce({ data: view() });
  await render();

  expect(axios.get).toHaveBeenCalledWith(`/api/shop/${token}`);
  expect(axios.get).toHaveBeenCalledTimes(1);
  expect(text()).toContain("Bytown Commercial Tires");
  expect(container.querySelector('[data-testid="shop-summary-live"]').textContent).toBe("1");
  expect(container.querySelector('[data-testid="shop-summary-needing"]').textContent).toBe("1");
  expect(text()).toContain("$680");
  expect(text()).toContain("$565");
});

test("the offers needing a tap are separated from the ones already showing", async () => {
  axios.get.mockResolvedValueOnce({ data: view() });
  await render();

  const needing = container.querySelector('[data-state="unconfirmed"]');
  const live = container.querySelector('[data-state="live"]');
  expect(needing).not.toBeNull();
  expect(live).not.toBeNull();
  // The weekly tap is the primary action only where it is actually needed.
  expect(needing.querySelector('[data-testid="shop-offer-confirm-o2"]').className).toContain("t4t-btn-primary");
  expect(live.querySelector('[data-testid="shop-offer-confirm-o1"]').className).not.toContain("t4t-btn-primary");
});

test("confirming a price posts once and says it is confirmed for the week", async () => {
  axios.get.mockResolvedValueOnce({ data: view() });
  await render();

  axios.post.mockResolvedValueOnce({ data: { offer: offer({ id: "o2", state: "live", needs_confirmation: false }), message: "Confirmed for this week." } });
  axios.get.mockResolvedValueOnce({ data: view({ summary: { ...view().summary, live: 2, needs_confirmation: 0 } }) });

  await click("shop-offer-confirm-o2");
  expect(axios.post).toHaveBeenCalledWith(`/api/shop/${token}/offers/o2/confirm`, {});
  expect(container.querySelector('[data-testid="shop-notice"]').textContent).toContain("Confirmed for this week");
});

test("a changed price is sent for publishing, never swapped in silently", async () => {
  axios.get.mockResolvedValueOnce({ data: view() });
  await render();

  await click("shop-offer-change-o1");
  const input = container.querySelector('[data-testid="shop-offer-price-input-o1"]');
  await act(async () => {
    const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, "value").set;
    setter.call(input, "690");
    input.dispatchEvent(new Event("input", { bubbles: true }));
  });

  axios.post.mockResolvedValueOnce({ data: { offer: offer({ state: "draft", needs_confirmation: false }), message: "Price updated and sent for publishing." } });
  axios.get.mockResolvedValueOnce({ data: view() });

  await click("shop-offer-confirm-o1");
  expect(axios.post).toHaveBeenCalledWith(`/api/shop/${token}/offers/o1/confirm`, { price_all_in: "690" });
  expect(text()).toContain("sent for publishing");
});

test("a shop can take a set down and the page says so", async () => {
  axios.get.mockResolvedValueOnce({ data: view() });
  await render();

  axios.post.mockResolvedValueOnce({ data: { offer: offer({ state: "paused" }), message: "Taken off the site." } });
  axios.get.mockResolvedValueOnce({ data: view() });

  await click("shop-offer-pause-o2");
  expect(axios.post).toHaveBeenCalledWith(`/api/shop/${token}/offers/o2/pause`, {});
});

test("a bad link explains itself and shows no prices", async () => {
  axios.get.mockRejectedValueOnce({ response: { status: 404, data: { detail: "That link is not valid. Ask us for a new one." } } });
  await render();

  expect(container.querySelector('[data-testid="shop-problem"]')).not.toBeNull();
  expect(text()).toContain("not valid");
  expect(container.querySelector('[data-testid="shop-offer-confirm-o2"]')).toBeNull();
});

test("nothing on this page promises a booking, an order or a payment", async () => {
  axios.get.mockResolvedValueOnce({ data: view() });
  await render();
  expect(text()).not.toMatch(/reserved|is booked|has been charged|checkout|add to cart/i);
  expect(text()).toContain("all in");
});

test("the shop can see how much of its listing is used", async () => {
  axios.get.mockResolvedValueOnce({ data: view() });
  await render();
  expect(container.querySelector('[data-testid="shop-capacity"]').textContent).toContain(
    "2 of 4 prices used",
  );
  expect(container.querySelector('[data-testid="shop-add-open"]')).not.toBeNull();
});

test("a full listing offers more slots instead of a dead add button", async () => {
  axios.get.mockResolvedValueOnce({
    data: view({
      week: { days: 7, asked: 3, answered: 2, open: 1, since: "2026-12-02T00:00:00+00:00" },
  capacity: {
        ...view().capacity,
        used: 4,
        left: 0,
        full: true,
        upsell: "Your listing covers 4 prices (2 pairs and 2 sets of 4). Reply to this email and we will add more.",
      },
    }),
  });
  await render();
  expect(container.querySelector('[data-testid="shop-add-full"]').textContent).toContain(
    "Reply to this email",
  );
  expect(container.querySelector('[data-testid="shop-add-open"]')).toBeNull();
});

test("the shop sees what the listing brought it this week", async () => {
  axios.get.mockResolvedValueOnce({ data: view() });
  await render();
  expect(container.querySelector('[data-testid="shop-week"]').textContent).toContain(
    "we sent you 3 requests, you answered 2, 1 still waiting",
  );
});

test("a week with no requests says so plainly instead of hiding", async () => {
  axios.get.mockResolvedValueOnce({
    data: view({ week: { days: 7, asked: 0, answered: 0, open: 0, since: "2026-12-02T00:00:00+00:00" } }),
  });
  await render();
  expect(container.querySelector('[data-testid="shop-week"]').textContent).toContain(
    "we sent you 0 requests, you answered 0",
  );
});

test("the weekly ritual is one tap: confirm all posts once and reports the count", async () => {
  axios.get.mockResolvedValueOnce({ data: view() });
  await render();

  axios.post.mockResolvedValueOnce({ data: { confirmed: 1, skipped: 1, went_live: false, message: "1 price confirmed for this week." } });
  axios.get.mockResolvedValueOnce({ data: view({ summary: { ...view().summary, live: 2, needs_confirmation: 0 } }) });

  await click("shop-confirm-all");
  expect(axios.post).toHaveBeenCalledWith(`/api/shop/${token}/offers/confirm-all`);
  expect(container.querySelector('[data-testid="shop-notice"]').textContent).toContain("1 price confirmed");
});

test("the rack board is a stable destination for the weekly receipt", async () => {
  axios.get.mockResolvedValueOnce({ data: view() });
  await render();

  expect(container.querySelector("#shop-rack-board")).toBeTruthy();
  expect(container.querySelector("#shop-rack-board").textContent).toContain("reload a size that did not move");
});

test("the receipt deep link lands on the rack board once the page has data", async () => {
  const scrollIntoView = jest.fn();
  const original = Element.prototype.scrollIntoView;
  Element.prototype.scrollIntoView = scrollIntoView;
  window.history.replaceState(null, "", "#shop-rack-board");
  try {
    axios.get.mockResolvedValueOnce({ data: view() });
    await render();

    expect(scrollIntoView).toHaveBeenCalledWith({ block: "start" });
  } finally {
    window.history.replaceState(null, "", window.location.pathname);
    if (original) Element.prototype.scrollIntoView = original;
    else delete Element.prototype.scrollIntoView;
  }
});

test("the reminder switch is on by default and turns off in one tap", async () => {
  axios.get.mockResolvedValueOnce({ data: view() });
  await render();

  const toggle = container.querySelector('[data-testid="shop-reminders"]');
  expect(toggle.getAttribute("aria-checked")).toBe("true");

  axios.post.mockResolvedValueOnce({ data: { nudge_opt_in: false, message: "Reminders are off. Your weekly numbers still arrive." } });
  axios.get.mockResolvedValueOnce({ data: view({ shop: { ...view().shop, nudge_opt_in: false } }) });

  await click("shop-reminders");
  expect(axios.post).toHaveBeenCalledWith(`/api/shop/${token}/quiet`, { opt_in: false });
  expect(container.querySelector('[data-testid="shop-notice"]').textContent).toContain("Reminders are off");
});

test("a shop whose prices cannot show is told why, not left with a false four", async () => {
  axios.get.mockResolvedValueOnce({
    data: view({
      visibility: { showing: false, reason: "The shop is onboarding, so no price can show yet.", went_live_at: null },
    }),
  });
  await render();

  const line = container.querySelector('[data-testid="shop-visibility"]');
  expect(line).not.toBeNull();
  expect(line.textContent).toContain("onboarding");
  expect(container.querySelector('[data-testid="shop-summary-live"]').textContent.trim()).toBe("0");
  expect(text()).toContain("yet");
});

test("a live shop sees that it is live", async () => {
  axios.get.mockResolvedValueOnce({
    data: view({ visibility: { showing: true, reason: null, went_live_at: "2026-12-09T14:02:00+00:00" } }),
  });
  await render();
  expect(container.querySelector('[data-testid="shop-visibility"]').textContent).toContain("showing to drivers");
  expect(container.querySelector('[data-testid="shop-summary-live"]').textContent.trim()).toBe("1");
});

test("a shop that has not finished setting up is pointed at the four steps, and a finished one is not", async () => {
  axios.get.mockResolvedValueOnce({ data: view({ shop: { ...view().shop, onboarding_step: 2 } }) });
  await render();
  expect(container.querySelector('[data-testid="shop-start-banner"]').getAttribute("href")).toBe(`/shop/${token}/start`);
});

test("a shop that finished the first ten minutes is not nagged", async () => {
  axios.get.mockResolvedValueOnce({ data: view({ shop: { ...view().shop, onboarding_step: 5 } }) });
  await render();
  expect(container.querySelector('[data-testid="shop-start-banner"]')).toBeNull();
});

test("a shop with nothing confirmed this week is not told its prices are showing", async () => {
  // Structurally visible (an address, a capacity, an active status) and showing nothing, because every
  // price lapsed. The page used to claim "Your prices are showing to drivers" directly above cards marked
  // "Hidden until you confirm this price for this week".
  axios.get.mockResolvedValueOnce({
    data: view({
      visibility: { showing: true, reason: null, went_live_at: "2026-12-01T14:02:00+00:00" },
      summary: { total: 2, live: 0, needs_confirmation: 2, drafts: 0, checked_at: "2026-12-09T12:00:00+00:00", window_days: 7 },
      offers: [offer({ state: "expired", needs_confirmation: true, state_label: "Hidden until you confirm this price for this week." })],
    }),
  });
  await render();

  const line = container.querySelector('[data-testid="shop-visibility"]').textContent;
  expect(line).toContain("Nothing is showing to drivers right now");
  expect(line).not.toContain("Your prices are showing to drivers");
  expect(container.querySelector('[data-testid="shop-summary-live"]').textContent.trim()).toBe("0");
});

test("changing a price says what actually happens, small change or big jump", async () => {
  // The backend self-publishes a change inside the band (`intake.PRICE_SELF_PUBLISH_BAND`) and holds a
  // bigger one for review. This card used to promise review for every change, so a shop that made a small
  // one was told it would wait and watched it appear instead.
  axios.get.mockResolvedValueOnce({ data: view() });
  await render();

  await click("shop-offer-change-o1");

  expect(text()).toContain("Most changes go up straight away");
  expect(text()).not.toContain("goes to us to check before it shows");
});

// --------------------------------------------------------------------------- the details, on the page

test("the details stay one line while nothing is missing, and open prefilled", async () => {
  axios.get.mockResolvedValueOnce({ data: view() });
  await render();

  // Nothing is missing, so the weekly page is about prices and the form is not in the way.
  expect(container.querySelector('[data-testid="shop-details"]')).not.toBeNull();
  expect(container.querySelector('[data-testid="shop-details-form"]')).toBeNull();
  expect(container.querySelector('[data-testid="shop-details-toggle"]').textContent).toBe("Check or change");

  await click("shop-details-toggle");
  expect(container.querySelector('[data-testid="shop-details-form"]')).not.toBeNull();
  // Prefilled from what we hold, so a shop correcting one line never retypes the others.
  expect(container.querySelector('[data-testid="shop-details-address"]').value).toBe("3165 Swansea Crescent");
  expect(container.querySelector('[data-testid="shop-details-capacity"]').value).toBe("6");
});

test("a missing sets-a-day figure opens the form and says why, where the prices are", async () => {
  axios.get.mockResolvedValueOnce({
    data: view({ profile: { ...view().profile, capacity: null, has_capacity: false } }),
  });
  await render();

  const line = container.querySelector('[data-testid="shop-details-line"]').textContent;
  expect(line).toContain("holding your prices back");
  expect(container.querySelector('[data-testid="shop-details-form"]')).not.toBeNull();
  expect(container.querySelector('[data-testid="shop-details-toggle"]').textContent).toBe("Close");
});

test("filling in one line sends only that line, and the page says it was saved", async () => {
  const thin = view({ profile: { ...view().profile, capacity: null, has_capacity: false } });
  axios.get.mockResolvedValueOnce({ data: thin });
  await render();

  const input = container.querySelector('[data-testid="shop-details-capacity"]');
  await act(async () => {
    const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, "value").set;
    setter.call(input, "5");
    input.dispatchEvent(new Event("input", { bubbles: true }));
  });

  axios.post.mockResolvedValueOnce({
    data: {
      profile: { ...thin.profile, capacity: 5, has_capacity: true },
      visibility: { showing: true, reason: null },
    },
  });
  axios.get.mockResolvedValueOnce({ data: view() });

  await act(async () => {
    container.querySelector('[data-testid="shop-details-form"]').dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }));
  });
  await act(async () => { await Promise.resolve(); });

  // One field, because the other four already matched what we hold.
  expect(axios.post).toHaveBeenCalledWith(`/api/shop/${token}/profile`, { capacity: 5 });
  expect(container.querySelector('[data-testid="shop-notice"]').textContent).toContain("Saved");
});

test("a detail the API refuses is said in a sentence, not swallowed", async () => {
  const thin = view({ profile: { ...view().profile, capacity: null, has_capacity: false } });
  axios.get.mockResolvedValueOnce({ data: thin });
  await render();

  const input = container.querySelector('[data-testid="shop-details-capacity"]');
  await act(async () => {
    const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, "value").set;
    setter.call(input, "90");
    input.dispatchEvent(new Event("input", { bubbles: true }));
  });

  axios.post.mockRejectedValueOnce({ response: { status: 422, data: { detail: "Installs a day must be a number between 0 and 50." } } });

  await act(async () => {
    container.querySelector('[data-testid="shop-details-form"]').dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }));
  });
  await act(async () => { await Promise.resolve(); });

  expect(container.querySelector('[data-testid="shop-details-problem"]').textContent).toContain("between 0 and 50");
});

test("a blank phone number does not open the form, because it blocks nothing", async () => {
  axios.get.mockResolvedValueOnce({
    data: view({ profile: { ...view().profile, phone: "", has_phone: false } }),
  });
  await render();

  // Nothing is hidden by a missing phone, so the weekly page stays a list of prices.
  expect(container.querySelector('[data-testid="shop-details-form"]')).toBeNull();
  expect(container.querySelector('[data-testid="shop-details-toggle"]').textContent).toBe("Check or change");
  expect(container.querySelector('[data-testid="shop-details-line"]').textContent).not.toContain("phone");

  await click("shop-details-toggle");
  // The field is still there to fill in when the shop chooses to.
  expect(container.querySelector('[data-testid="shop-details-phone"]')).not.toBeNull();
});

test("a used offer carries a Used badge and Add a size explains how to mark used sets", async () => {
  axios.get.mockResolvedValueOnce({
    data: view({
      offers: [offer({ id: "u1", condition: "used", brand: "Bridgestone", price_all_in_cents: 24000 })],
    }),
  });
  await render();

  expect(container.querySelector('[data-testid="shop-offer-used-u1"]').textContent).toBe("Used");
  await click("shop-add-open");
  const select = container.querySelector('[data-testid="shop-add-condition"]');
  // New-vs-used has no default: an unselected form is the shop being asked, not us guessing "new".
  expect(select.value).toBe("");
  expect(container.querySelector('[data-testid="shop-add-cond-pill-new"]').className).not.toContain("t4t-cta");
  expect(container.querySelector('[data-testid="shop-add-condition-help"]').textContent).toContain("Mark Used");

  await click("shop-details-toggle");
  expect(container.querySelector('[data-testid="shop-details-used"]')).not.toBeNull();
});

test("a new price is not sent until the shop says new or used", async () => {
  axios.get.mockResolvedValueOnce({ data: view() });
  await render();

  await click("shop-add-open");
  await act(async () => {
    container.querySelector('[data-testid="shop-add-form"]').dispatchEvent(
      new Event("submit", { bubbles: true, cancelable: true }),
    );
  });
  await act(async () => { await Promise.resolve(); });

  expect(container.querySelector('[data-testid="shop-add-problem"]').textContent).toContain("new or used");
  expect(axios.post).not.toHaveBeenCalled();

  await click("shop-add-cond-pill-used");
  expect(container.querySelector('[data-testid="shop-add-condition"]').value).toBe("used");
});

test("a saved price with a failed photo says saved and retries only that photo", async () => {
  axios.get.mockResolvedValueOnce({ data: view() });
  await render();

  await click("shop-add-open");
  const input = (testId, value) => {
    const el = container.querySelector(`[data-testid="${testId}"]`);
    const setter = Object.getOwnPropertyDescriptor(
      el.tagName === "SELECT" ? window.HTMLSelectElement.prototype : window.HTMLInputElement.prototype,
      "value",
    ).set;
    setter.call(el, value);
    el.dispatchEvent(new Event(el.tagName === "SELECT" ? "change" : "input", { bubbles: true }));
  };
  await click("shop-add-cond-pill-new");
  await act(async () => {
    input("shop-add-size", "205/55R16");
    input("shop-add-brand", "Michelin");
    input("shop-add-price", "520");
  });

  const fileInput = container.querySelector('[data-testid="shop-add-photos"]');
  const file = new File(["front-photo"], "front.jpg", { type: "image/jpeg" });
  Object.defineProperty(fileInput, "files", { value: [file], configurable: true });
  await act(async () => { fileInput.dispatchEvent(new Event("change", { bubbles: true })); });

  axios.post.mockResolvedValueOnce({
    data: { offer: { id: "o-new" }, message: "Added. We’ll check it and put it on the site.", matching_drivers: 0 },
  });
  // The saved price refreshes the page quietly so this confirmation stays on screen.
  axios.get.mockResolvedValueOnce({ data: view() });
  axios.post.mockRejectedValueOnce({ response: { status: 500, data: { detail: "Upload failed." } } });

  await act(async () => {
    container.querySelector('[data-testid="shop-add-form"]').dispatchEvent(
      new Event("submit", { bubbles: true, cancelable: true }),
    );
  });
  await act(async () => { await new Promise((resolve) => setTimeout(resolve, 0)); });

  await act(async () => { await new Promise((resolve) => setTimeout(resolve, 0)); });
  // The price saved, so this is not an error: it is an explicit pending-photo state.
  expect(container.querySelector('[data-testid="shop-add-problem"]')).toBeNull();
  expect(container.querySelector('[data-testid="shop-add-added"]').textContent).toContain("Price saved");
  expect(container.querySelector('[data-testid="shop-photo-pending"]')).not.toBeNull();
  expect(container.querySelector('[data-testid="shop-photo-pending-error-0"]').textContent).toContain("Upload failed");
  expect(axios.post.mock.calls[0][1].submission_key).toBeTruthy();

  axios.post.mockResolvedValueOnce({ data: { photo: { id: "p1" } } });
  await click("shop-photo-retry-0");

  expect(container.querySelector('[data-testid="shop-photo-pending"]')).toBeNull();
  expect(axios.post).toHaveBeenCalledTimes(3);
});

test("shows the shop's free customer link and plain commercial terms without developer field lists", async () => {
  axios.get.mockResolvedValueOnce({
    data: view({
      driver_link: "https://tires4today.ca/tire-match?city=ottawa&shop=bytown&source=shop_link",
      terms: { fee_set_cents: 4500, fee_pair_cents: 2250, listing_fee_cents: 0, monthly_fee_cents: 0, own_link_fee_cents: 0 },
    }),
  });
  await render();

  expect(container.querySelector('[data-testid="shop-driver-link-card"]')).not.toBeNull();
  expect(container.querySelector('[data-testid="shop-driver-link-url"]').textContent).toContain("source=shop_link");
  expect(container.querySelector('[data-testid="shop-terms-line"]').textContent).toContain("$45");
  expect(text()).not.toContain("Fields we accept");
});

test("shows waiting driver inquiries on the counter page and posts answers cleanly", async () => {
  axios.get.mockResolvedValueOnce({
    data: view({
      pending_requests: [
        {
          id: "req-1",
          reference: "REQ12345",
          status: "waiting_on_shop",
          request: {
            tire_size: "225/65R17",
            need: "Set of 4",
            vehicle: "2020 Honda CR-V",
            timing: "This week",
            budget: "$700–$900",
          },
          offer: { label: "Set of 4 · Michelin", price_display: "$780 all in" },
          windows: [{ key: "tomorrow_morning", label: "Tomorrow morning" }],
          price_required: false,
        },
      ],
    }),
  });
  await render();

  expect(container.querySelector('[data-testid="shop-pending-requests"]')).not.toBeNull();
  expect(text()).toContain("225/65R17");

  axios.post.mockResolvedValueOnce({ data: { message: "Confirmed." } });
  axios.get.mockResolvedValueOnce({ data: view({ pending_requests: [] }) });

  await click("shop-pending-yes-req-1");
  expect(axios.post).toHaveBeenCalledWith(`/api/shop/${token}/requests/req-1/answer`, {
    outcome: "confirmed",
  });
});

test("planned city shops see a clear launch notice instead of a broken customer link", async () => {
  axios.get.mockResolvedValueOnce({
    data: view({
      shop: { ...view().shop, city: "Kingston", city_slug: "kingston", city_public: false },
      driver_link: "",
    }),
  });
  await render();

  expect(container.querySelector('[data-testid="shop-driver-link-card"]')).toBeNull();
  expect(container.querySelector('[data-testid="shop-driver-link-pending"]')).not.toBeNull();
});

test("4-slot rack board lets a shop tap an empty pair slot, see live keep-math, and copy a share post", async () => {
  axios.get.mockResolvedValueOnce({
    data: view({
      driver_link: "https://tires4today.ca/tire-match?city=ottawa&shop=bytown&source=shop_link",
      terms: { fee_set_cents: 3500, fee_pair_cents: 2000, founding_free_installs: 2, listing_fee_cents: 0, monthly_fee_cents: 0, own_link_fee_cents: 0 },
    }),
  });
  await render();

  expect(container.querySelector('[data-testid="shop-rack-board"]')).not.toBeNull();
  expect(container.querySelector('[data-testid="shop-rack-empty-pair-1"]')).not.toBeNull();

  await click("shop-rack-empty-pair-1");
  expect(container.querySelector('[data-testid="shop-add-form"]')).not.toBeNull();

  const priceInput = container.querySelector('[data-testid="shop-add-price"]');
  await act(async () => {
    const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, "value").set;
    setter.call(priceInput, "240");
    priceInput.dispatchEvent(new Event("input", { bubbles: true }));
  });
  expect(container.querySelector('[data-testid="shop-add-keep-math"]').textContent).toContain("You keep $220");

  await click("shop-share-post-copy");
  expect(container.querySelector('[data-testid="shop-notice"]').textContent).toContain("ready-to-paste");
});

test("an active shop with needs_setup false never shows the setup nag banner even if onboarding_step is low", async () => {
  axios.get.mockResolvedValueOnce({
    data: view({ shop: { ...view().shop, onboarding_step: 0, needs_setup: false } }),
  });
  await render();
  expect(container.querySelector('[data-testid="shop-start-banner"]')).toBeNull();
});

test("an over-cap listing explains standard vs active prices instead of printing 10 of 4 prices used", async () => {
  axios.get.mockResolvedValueOnce({
    data: view({
      capacity: {
        limit: 4,
        used: 10,
        left: 0,
        per_package_cap: 2,
        full: true,
        packages: {
          pair: { used: 5, cap: 2, left: 0, label: "Pair" },
          set_of_4: { used: 5, cap: 2, left: 0, label: "Set of 4" },
        },
        upsell: "Reply to this email and we will add more.",
      },
    }),
  });
  await render();
  const cap = container.querySelector('[data-testid="shop-capacity"]').textContent;
  expect(cap).toContain("10 active prices (4 included in standard listing");
  expect(cap).not.toContain("10 of 4 prices used");
});

test("upcoming confirmed visits render on the shop page with arrival code and zero booking-promise copy", async () => {
  axios.get.mockResolvedValueOnce({
    data: view({
      upcoming_visits: [
        {
          lead_id: "lead-visit-1",
          lead_reference: "LEADVIS1",
          arrival_reference: "T4T-BAY777",
          appointment_at: "2026-12-29T15:00:00+00:00",
          released_at: "2026-12-28T19:00:00+00:00",
          vehicle: "2021 Honda CR-V",
          tire_size: "225/65R17",
          brand: "Michelin",
          condition: "new",
          package_type: "set_of_4",
          package_label: "Set of 4",
          tire_count: 4,
          price_all_in_cents: 64000,
          price_display: "$640",
          is_today: false,
        },
      ],
    }),
  });
  await render();
  const section = container.querySelector('[data-testid="shop-upcoming-visits"]');
  expect(section).not.toBeNull();
  expect(section.textContent).toContain("T4T-BAY777");
  expect(section.textContent).toContain("2021 Honda CR-V");
  expect(section.textContent).toContain("225/65R17");
  expect(section.textContent).toContain("$640");
  expect(text()).not.toMatch(/reserved|is booked|has been charged|checkout|add to cart/i);
});

test("shows today's bay load pill and allow-listed angle badges inside the driver card preview", async () => {
  axios.get.mockResolvedValueOnce({
    data: view({
      bay_today: { date: "2026-12-29", booked: 2, capacity: 6, full: false },
      offers: [
        offer({
          id: "o1",
          photos: [
            { id: "p1", url: "/api/shop/t/offers/o1/photos/p1", caption: "Tread depth" },
            { id: "p2", url: "/api/shop/t/offers/o1/photos/p2", caption: "Private shop sign" },
          ],
          driver_preview: {
            tire_size: "205/55R16",
            condition: "new",
            package_label: "Set of 4",
            brand: "Michelin",
            shop_name: "Verified Partner · Ottawa (K1B)",
            price_all_in_cents: 68000,
            includes: ["4 tires", "Mounting", "Balancing", "Disposal", "Taxes"],
            photos: [
              { id: "p1", url: "/api/shop/t/offers/o1/photos/p1", caption: "Tread depth" },
              { id: "p2", url: "/api/shop/t/offers/o1/photos/p2", caption: "Private shop sign" },
            ],
          },
        }),
      ],
    }),
  });
  await render();

  expect(container.querySelector('[data-testid="shop-bay-today"]').textContent).toContain("2 / 6 installs");
  expect(text()).not.toMatch(/reserved|is booked|has been charged|checkout|add to cart/i);

  await click("shop-offer-preview-toggle-o1");
  const badges = [...container.querySelectorAll('[data-testid="shop-offer-preview-angle-o1"]')].map((el) => el.textContent);
  expect(badges).toEqual(["Tread depth"]);
});

test("a sold set can be withdrawn from the shop page and the shop is told the desk was alerted", async () => {
  axios.get.mockResolvedValueOnce({
    data: view({
      retractable_requests: [
        {
          id: "req-2",
          reference: "REQ67890",
          driver_notified: true,
          request: { tire_size: "225/65R17" },
          offer: { label: "Set of 4 · Michelin" },
        },
      ],
    }),
  });
  await render();

  expect(text()).toContain("No longer available? Tell us right away");
  const card = container.querySelector('[data-testid="shop-retract-req-2"]');
  expect(card.textContent).toContain("A driver already has this price — tell us right away.");

  const gone = [...card.querySelectorAll("button")].find((b) => /this set is gone/i.test(b.textContent));
  await act(async () => { gone.dispatchEvent(new MouseEvent("click", { bubbles: true })); });

  axios.post.mockResolvedValueOnce({ data: {} });
  axios.get.mockResolvedValueOnce({ data: view({ retractable_requests: [] }) });
  const withdraw = [...card.querySelectorAll("button")].find((b) => /yes, withdraw confirmation/i.test(b.textContent));
  await act(async () => { withdraw.dispatchEvent(new MouseEvent("click", { bubbles: true })); });
  await act(async () => { await Promise.resolve(); });

  expect(axios.post).toHaveBeenCalledWith(`/api/shop/${token}/requests/req-2/answer`, {
    outcome: "unavailable", retract_confirmed: true,
  });
  expect(container.querySelector('[data-testid="shop-notice"]').textContent)
    .toContain("Withdrawal recorded. The desk has been alerted and will contact the driver.");
});
