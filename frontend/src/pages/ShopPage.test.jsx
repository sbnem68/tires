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
  // The answer now sits inside the price it is about. It used to render at the top of the page,
  // 393px above the viewport, so a shop tapping mid-page saw nothing happen (AG-0124).
  const result = container.querySelector('[data-testid="shop-offer-result-o2"]');
  expect(result.textContent).toContain("Confirmed for this week");
  expect(container.querySelector('[data-testid="shop-offer-o2"]').contains(result)).toBe(true);
  expect(container.querySelector('[data-testid="shop-notice"]')).toBeNull();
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
  // AG-0115: the listing is a template of labelled slots; the two empty pair slots are the way to add.
  expect(container.querySelector('[data-testid="shop-slot-pair-1-open"]')).not.toBeNull();
  expect(container.querySelector('[data-testid="shop-slot-pair-2-open"]')).not.toBeNull();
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

// --------------------------------------------------------------------------- AG-0115: the four slots

const type = async (testId, value) => {
  const input = container.querySelector(`[data-testid="${testId}"]`);
  await act(async () => {
    const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, "value").set;
    setter.call(input, value);
    input.dispatchEvent(new Event("input", { bubbles: true }));
  });
};

test("the listing opens on labelled slots: filled sets and two empty pairs", async () => {
  axios.get.mockResolvedValueOnce({ data: view() });
  await render();
  expect(container.querySelector('[data-testid="shop-slots-pair"]').textContent).toContain("0 of 2 filled");
  expect(container.querySelector('[data-testid="shop-slots-set_of_4"]').textContent).toContain("2 of 2 filled");
  expect(container.querySelector('[data-testid="shop-slot-set_of_4-1-open"]')).toBeNull();
  // The AI note is a promise about later, said as one, and nothing claims it works today.
  const soon = container.querySelector('[data-testid="shop-ai-soon"]').textContent;
  expect(soon).toContain("Coming soon");
  expect(soon).toContain("For now, type the four details in");
});

test("an empty slot asks for four things, shows the driver's card, and saves in one post", async () => {
  axios.get.mockResolvedValueOnce({ data: view({ well_known_brands: ["Michelin", "Nokian"] }) });
  await render();
  await click("shop-slot-pair-1-open");
  expect(container.querySelector('[data-testid="shop-slot-pair-1-preview-empty"]')).not.toBeNull();

  await type("shop-slot-pair-1-size", "205 55 16");
  await type("shop-slot-pair-1-brand", "Nokian");
  await type("shop-slot-pair-1-price", "420");
  const preview = container.querySelector('[data-testid="shop-slot-pair-1-preview"]');
  expect(preview).not.toBeNull();
  expect(preview.textContent).toContain("205/55R16");
  expect(preview.textContent).toContain("$420");
  expect(preview.textContent).toContain("Well-known brand");

  axios.post.mockResolvedValueOnce({ data: { offer: offer({ id: "o3", package_type: "pair" }), message: "Added. We'll check it and put it on the site." } });
  axios.get.mockResolvedValueOnce({ data: view() });
  await act(async () => {
    container.querySelector('[data-testid="shop-slot-pair-1-form"]').dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }));
  });
  await act(async () => { await Promise.resolve(); });

  expect(axios.post).toHaveBeenCalledTimes(1);
  expect(axios.post).toHaveBeenCalledWith(`/api/shop/${token}/offers`, {
    package_type: "pair", tire_size: "205/55R16", brand: "Nokian", condition: "new",
    price_all_in: "420", tire_type: "winter", brand_tier: "well_known",
  });
  expect(container.querySelector('[data-testid="shop-notice"]').textContent).toContain("Added");
});

test("a slot with a size that is not a size says so and sends nothing", async () => {
  axios.get.mockResolvedValueOnce({ data: view() });
  await render();
  await click("shop-slot-pair-1-open");
  await type("shop-slot-pair-1-size", "big ones");
  await type("shop-slot-pair-1-brand", "Toyo");
  await type("shop-slot-pair-1-price", "300");
  await act(async () => {
    container.querySelector('[data-testid="shop-slot-pair-1-form"]').dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }));
  });
  expect(axios.post).not.toHaveBeenCalled();
  expect(container.querySelector('[data-testid="shop-slot-pair-1-problem"]').textContent).toContain("sidewall");
});

test("a used set from a shop not marked as selling used says what saving will also do", async () => {
  axios.get.mockResolvedValueOnce({ data: view() });
  await render();
  await click("shop-slot-pair-1-open");
  await click("shop-slot-pair-1-condition-used");
  expect(container.querySelector('[data-testid="shop-slot-pair-1-used-note"]').textContent).toContain("sells used tires");
});

test("what drivers asked for is real counts with one tap to fill a slot, and absent when empty", async () => {
  const line = {
    tire_size: "215/60R16", count: 3, package_type: "pair", package_label: "Pair", days: 7,
    line: "3 Ottawa drivers asked for 215/60R16 in the last 7 days, and you had no price for it.",
  };
  axios.get.mockResolvedValueOnce({ data: view({ demand: [line] }) });
  await render();
  expect(container.querySelector('[data-testid="shop-demand"]').textContent).toContain("3 Ottawa drivers asked for 215/60R16");

  await click("shop-demand-add-215/60R16");
  const size = container.querySelector('[data-testid="shop-slot-pair-1-size"]');
  expect(size).not.toBeNull();
  expect(size.value).toBe("215/60R16");
});

test("no demand line is drawn when nobody asked", async () => {
  axios.get.mockResolvedValueOnce({ data: view({ demand: [] }) });
  await render();
  expect(container.querySelector('[data-testid="shop-demand"]')).toBeNull();
});

test("a demand line for a full package says how to make room instead of a dead button", async () => {
  const line = {
    tire_size: "215/60R16", count: 2, package_type: "set_of_4", package_label: "Set of 4", days: 7,
    line: "2 Ottawa drivers asked for 215/60R16 in the last 7 days, and you had no price for it.",
  };
  axios.get.mockResolvedValueOnce({ data: view({ demand: [line] }) });
  await render();
  expect(container.querySelector('[data-testid="shop-demand-add-215/60R16"]')).toBeNull();
  expect(container.querySelector('[data-testid="shop-demand-full-215/60R16"]').textContent).toContain("Take one down");
});

test("the weekly tap is asked as a question in the status card", async () => {
  axios.get.mockResolvedValueOnce({ data: view() });
  await render();
  const button = container.querySelector('[data-testid="shop-confirm-all"]');
  expect(container.querySelector('[data-testid="shop-summary"]').contains(button)).toBe(true);
  expect(button.textContent).toContain("Still right?");
});

test("a price with fewer than three photos is told how many more would make it stand out", async () => {
  axios.get.mockResolvedValueOnce({
    data: view({
      photos: { o1: [{ id: "p1", url: "/api/public/offers/o1/photos/p1", width: 10, height: 10 }] },
      photo_rules: { minimum: 3, maximum: 11 },
    }),
  });
  await render();
  expect(container.querySelector('[data-testid="shop-offer-photo-line-o1"]').textContent).toContain("1 of 3 photos");
  expect(container.querySelector('[data-testid="shop-offer-photo-line-o2"]').textContent).toContain("No photos yet");
  expect(container.querySelector('[data-testid="shop-offer-photo-o1-camera-input"]').getAttribute("capture")).toBe("environment");
});

test("a driver's-eye preview of a filled slot is one tap away", async () => {
  axios.get.mockResolvedValueOnce({ data: view() });
  await render();
  await click("shop-offer-preview-toggle-o1");
  const preview = container.querySelector('[data-testid="shop-offer-preview-o1"]');
  expect(preview.textContent).toContain("Michelin");
  expect(preview.textContent).toContain("$680");
});

test("a blank email asks for one field, not the whole form, because it hides no price", async () => {
  const noEmail = view({ profile: { ...view().profile, email: "", has_email: false } });
  axios.get.mockResolvedValueOnce({ data: noEmail });
  await render();
  expect(container.querySelector('[data-testid="shop-details-form"]')).toBeNull();
  expect(container.querySelector('[data-testid="shop-details-line"]').textContent).toContain("no email on file");
  await type("shop-details-email-quick-input", "counter@shop.ca");
  axios.post.mockResolvedValueOnce({ data: { profile: { ...noEmail.profile, email: "counter@shop.ca", has_email: true } } });
  axios.get.mockResolvedValueOnce({ data: view() });
  await act(async () => {
    container.querySelector('[data-testid="shop-details-email-quick"]').dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }));
  });
  await act(async () => { await Promise.resolve(); });
  expect(axios.post).toHaveBeenCalledWith(`/api/shop/${token}/profile`, { email: "counter@shop.ca" });
  expect(container.querySelector('[data-testid="shop-notice"]').textContent).toContain("one message a week");
});

// AG-0119: a price may only claim what its state supports, and a preview may only carry a date the
// price really has.

test("a draft price promises drivers the photos later, not now", async () => {
  const draft = offer({ id: "o3", state: "draft", needs_confirmation: false, state_label: "Waiting for us to check it." });
  axios.get.mockResolvedValueOnce({
    data: view({
      offers: [draft],
      photos: { o3: [{ id: "p3", url: "/api/shop/x", width: 10, height: 10 }] },
      photo_rules: { minimum: 3, maximum: 11 },
    }),
  });
  await render();
  const line = container.querySelector('[data-testid="shop-offer-photo-line-o3"]').textContent;
  expect(line).toContain("once this price shows");
  expect(line).not.toContain("Drivers see these on your price");
  expect(container.querySelector('[data-testid="shop-offer-confirm-o3"]')).toBeNull();
});

test("a taken-down price offers nothing that cannot work, and says nothing about drivers", async () => {
  const paused = offer({ id: "o4", state: "paused", needs_confirmation: false, state_label: "Not showing. You or we took it down." });
  axios.get.mockResolvedValueOnce({
    data: view({
      offers: [paused],
      photos: { o4: [{ id: "p4", url: "/api/shop/x", width: 10, height: 10 }] },
      photo_rules: { minimum: 3, maximum: 11 },
    }),
  });
  await render();
  const taken = container.querySelector('[data-testid="shop-taken-down"]');
  expect(taken).not.toBeNull();
  expect(taken.querySelector('[data-testid="shop-offer-confirm-o4"]')).toBeNull();
  expect(taken.querySelector('[data-testid="shop-offer-change-o4"]')).toBeNull();
  const line = taken.querySelector('[data-testid="shop-offer-photo-line-o4"]').textContent;
  expect(line).toBe("1 photo.");
});

test("the weekly tap is singular for one price and plural for more", async () => {
  axios.get.mockResolvedValueOnce({ data: view() });
  await render();
  expect(container.querySelector('[data-testid="shop-summary"]').textContent).toContain("1 needs a tap this week");
});

test("two prices needing a tap read as a plural", async () => {
  axios.get.mockResolvedValueOnce({ data: view({ summary: { ...view().summary, needs_confirmation: 2 } }) });
  await render();
  expect(container.querySelector('[data-testid="shop-summary"]').textContent).toContain("2 need a tap this week");
});

test("an empty slot's preview invents no confirmation date, and says why", async () => {
  axios.get.mockResolvedValueOnce({ data: view({ well_known_brands: ["Michelin"] }) });
  await render();
  await click("shop-slot-pair-1-open");
  await type("shop-slot-pair-1-size", "205/55R16");
  await type("shop-slot-pair-1-brand", "Michelin");
  await type("shop-slot-pair-1-price", "420");
  const preview = container.querySelector('[data-testid="shop-slot-pair-1-preview"]');
  expect(preview.textContent).not.toContain("Confirmed by the shop");
  expect(preview.querySelector('[data-testid="shop-slot-pair-1-preview-no-date"]').textContent).toContain("no date");
});

test("a filled slot's preview keeps the price's real confirmation date", async () => {
  axios.get.mockResolvedValueOnce({ data: view() });
  await render();
  await click("shop-offer-preview-toggle-o1");
  const preview = container.querySelector('[data-testid="shop-offer-preview-o1"]');
  expect(preview.textContent).toContain("Confirmed by the shop");
  expect(preview.querySelector('[data-testid="shop-offer-preview-o1-no-date"]')).toBeNull();
});

// AG-0120: the small repairs the browser pass named.

test("an empty slot's message goes as soon as the shop starts fixing the field", async () => {
  axios.get.mockResolvedValueOnce({ data: view() });
  await render();
  await click("shop-slot-pair-1-open");
  await act(async () => {
    container.querySelector('[data-testid="shop-slot-pair-1-form"]').dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }));
  });
  await act(async () => { await Promise.resolve(); });
  expect(container.querySelector('[data-testid="shop-slot-pair-1-problem"]')).not.toBeNull();
  await type("shop-slot-pair-1-size", "205/55R16");
  expect(container.querySelector('[data-testid="shop-slot-pair-1-problem"]')).toBeNull();
});

test("the photo remove control is a 44px tap target", async () => {
  axios.get.mockResolvedValueOnce({
    data: view({
      photos: { o1: [{ id: "p1", url: "/api/shop/x", width: 10, height: 10 }] },
      photo_rules: { minimum: 3, maximum: 11 },
    }),
  });
  await render();
  const button = container.querySelector('[data-testid="shop-offer-photo-remove-p1"]');
  expect(button).not.toBeNull();
  expect(button.className).toContain("h-11");
  expect(button.className).toContain("w-11");
});

// AG-0124: the nine shop defects AG-0121 measured. Each test names the defect it holds shut.

test("a preview carries no confirmation date on a price drivers cannot see", async () => {
  // Defect 1: a waiting price and a taken-down price both previewed with "Confirmed by the shop
  // today" - the date real, the state it implies not.
  const draft = offer({
    id: "o3", state: "draft", needs_confirmation: false,
    state_label: "Waiting for us to publish it.", confirmed_at: "2026-12-08T12:00:00+00:00",
  });
  axios.get.mockResolvedValueOnce({ data: view({ offers: [draft], photos: {} }) });
  await render();
  await click("shop-offer-preview-toggle-o3");
  const preview = container.querySelector('[data-testid="shop-offer-preview-o3"]');
  expect(preview.textContent).not.toContain("Confirmed by the shop");
  expect(preview.querySelector('[data-testid="shop-offer-preview-o3-no-date"]').textContent)
    .toContain("until we publish it");
});

test("a taken-down price's preview says it is off the site, and claims no confirmation", async () => {
  const paused = offer({
    id: "o4", state: "paused", needs_confirmation: false,
    state_label: "Not showing. You or we took it down.", confirmed_at: "2026-12-08T12:00:00+00:00",
  });
  axios.get.mockResolvedValueOnce({ data: view({ offers: [paused], photos: {} }) });
  await render();
  await click("shop-offer-preview-toggle-o4");
  const preview = container.querySelector('[data-testid="shop-offer-preview-o4"]');
  expect(preview.textContent).not.toContain("Confirmed by the shop");
  expect(preview.querySelector('[data-testid="shop-offer-preview-o4-no-date"]').textContent)
    .toContain("off the site");
});

test("a price waiting for the desk can still be corrected", async () => {
  // Defect 2a: a draft lost "Change price" and "We don't have this" with it, so a typo in a price
  // the desk had not published could not be fixed from the shop's side.
  const draft = offer({ id: "o3", state: "draft", state_label: "Waiting for us to publish it.", confirmed_at: null });
  axios.get.mockResolvedValueOnce({ data: view({ offers: [draft], photos: {} }) });
  await render();
  expect(container.querySelector('[data-testid="shop-offer-confirm-o3"]')).toBeNull();
  await click("shop-offer-change-o3");
  await type("shop-offer-price-input-o3", "395");
  axios.post.mockResolvedValueOnce({
    data: { offer: draft, went_live: false, message: "Corrected. We'll check the new price before it shows." },
  });
  axios.get.mockResolvedValueOnce({ data: view({ offers: [draft], photos: {} }) });
  await click("shop-offer-confirm-o3");
  expect(axios.post).toHaveBeenCalledWith(`/api/shop/${token}/offers/o3/confirm`, { price_all_in: "395" });
  expect(container.querySelector('[data-testid="shop-offer-result-o3"]').textContent).toContain("Corrected");
});

test("a taken-down price can be put back", async () => {
  // Defect 2b: the taken-down card offered only the preview, so a mis-tap was permanent.
  const paused = offer({ id: "o4", state: "paused", state_label: "Not showing. You or we took it down." });
  axios.get.mockResolvedValueOnce({ data: view({ offers: [paused], photos: {} }) });
  await render();
  const button = container.querySelector('[data-testid="shop-offer-restore-o4"]');
  expect(button.textContent).toContain("Put it back");
  axios.post.mockResolvedValueOnce({ data: { offer: offer({ id: "o4" }), message: "Back on the site." } });
  axios.get.mockResolvedValueOnce({ data: view({ offers: [paused], photos: {} }) });
  await click("shop-offer-restore-o4");
  expect(axios.post).toHaveBeenCalledWith(`/api/shop/${token}/offers/o4/restore`);
});

test("the count says one price is showing, with no denominator that counts hidden prices", async () => {
  // Defect 4: "1 of 4 prices are showing to drivers" - a plural verb, and a denominator that
  // counted waiting and taken-down prices as if they were showing.
  axios.get.mockResolvedValueOnce({ data: view() });
  await render();
  const line = container.querySelector('[data-testid="shop-summary"]').textContent;
  expect(line).toContain("1 price is showing to drivers");
  expect(line).not.toContain("of 4");
});

test("an empty shop is asked for a first price, not told 0 of 0 are showing", async () => {
  axios.get.mockResolvedValueOnce({
    data: view({
      offers: [],
      photos: {},
      summary: { ...view().summary, total: 0, live: 0, needs_confirmation: 0 },
    }),
  });
  await render();
  expect(container.querySelector('[data-testid="shop-summary-empty"]').textContent)
    .toContain("No prices yet");
});

test("a blank tire size asks for the size instead of calling it wrong", async () => {
  // Defect 6: a blank field answered "That tire size does not look right ... like 205/55R16".
  axios.get.mockResolvedValueOnce({ data: view() });
  await render();
  await click("shop-slot-pair-1-open");
  await act(async () => {
    container.querySelector('[data-testid="shop-slot-pair-1-form"]')
      .dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }));
  });
  await act(async () => { await Promise.resolve(); });
  const problem = container.querySelector('[data-testid="shop-slot-pair-1-problem"]');
  expect(problem.textContent).toContain("Add the tire size");
  expect(problem.textContent).not.toContain("does not look right");
});

test("the setup nudge says where the shop is and which steps are done", async () => {
  // Defect 7: after the first price went live the nudge still said four steps remained.
  axios.get.mockResolvedValueOnce({ data: view({ shop: { ...view().shop, onboarding_step: 3 } }) });
  await render();
  const banner = container.querySelector('[data-testid="shop-start-banner"]').textContent;
  expect(banner).toContain("Step 3 of 4");
  expect(banner).toContain("Done:");
  expect(banner).toContain("Put your first price up");
  expect(banner).not.toContain("Four short steps");
});
