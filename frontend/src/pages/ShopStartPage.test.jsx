import React, { act } from "react";
import axios from "axios";
import { createRoot } from "react-dom/client";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import ShopStartPage from "@/pages/ShopStartPage";

jest.mock("axios");
jest.mock("@/components/site/Seo", () => ({ Seo: () => null }));

const token = "shop_tok_start";

const startView = (overrides = {}) => ({
  shop: { name: "Bytown Commercial Tires", city: "Ottawa", nudge_opt_in: true, went_live_at: null },
  onboarding_step: 0,
  last_step: 5,
  numbers: { avg_set_cents: null, wanted_sets_week: null },
  arithmetic: null,
  preview: null,
  capacity: null,
  visibility: { showing: true, reason: null },
  can_add: [],
  ...overrides,
});

const arithmetic = {
  avg_set_cents: 64000,
  sets_per_week: 10,
  sets_per_month: 40,
  monthly_work_cents: 2560000,
  fee_per_set_cents: 4500,
  fee_if_all_came_cents: 180000,
  note: "Only charged when a driver actually turns up and gets tires put on.",
};

const preview = {
  id: "offer-1",
  package_label: "Set of 4",
  brand: "Michelin",
  tire_size: "205/55R16",
  price_all_in_cents: 64000,
  includes: ["4 tires", "Mounting", "Balancing", "Disposal", "Taxes"],
  is_preview: true,
};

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
      <MemoryRouter initialEntries={[`/shop/${token}/start`]}>
        <Routes>
          <Route path="/shop/:token/start" element={<ShopStartPage />} />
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

const type = async (testId, value) => {
  const element = container.querySelector(`[data-testid="${testId}"]`);
  const setter = Object.getOwnPropertyDescriptor(element.constructor.prototype, "value")?.set;
  await act(async () => {
    if (setter) setter.call(element, value);
    else element.value = value;
    element.dispatchEvent(new Event("input", { bubbles: true }));
    element.dispatchEvent(new Event("change", { bubbles: true }));
  });
};

test("a shop that has not started opens on beat one and its numbers are saved", async () => {
  axios.get.mockResolvedValueOnce({ data: startView() });
  await render();

  expect(axios.get).toHaveBeenCalledWith(`/api/shop/${token}/start`);
  expect(text()).toContain("What does a set go for here?");

  await type("shop-start-avg-set", "640");
  await type("shop-start-wanted-sets", "10");
  axios.post.mockResolvedValueOnce({ data: { avg_set_cents: 64000, wanted_sets_week: 10, onboarding_step: 2 } });
  axios.post.mockResolvedValueOnce({ data: { onboarding_step: 2 } });
  await click("shop-start-numbers-submit");

  expect(axios.post).toHaveBeenCalledWith(`/api/shop/${token}/numbers`, { avg_set: "640", wanted_sets_week: 10 });
  expect(text()).toContain("Put your first price up");
});

test("skipping the numbers asks for nothing and stores nothing", async () => {
  axios.get.mockResolvedValueOnce({ data: startView() });
  await render();

  axios.post.mockResolvedValueOnce({ data: { onboarding_step: 2 } });
  await click("shop-start-skip");

  expect(axios.post).toHaveBeenCalledWith(`/api/shop/${token}/step`, { step: 2 });
  expect(axios.post).not.toHaveBeenCalledWith(expect.stringContaining("/numbers"), expect.anything());
  expect(text()).toContain("Put your first price up");
});

test("the preview is labelled as the card a driver sees, with the truth about showing", async () => {
  axios.get.mockResolvedValueOnce({
    data: startView({
      onboarding_step: 2,
      preview,
      visibility: { showing: false, reason: "No installs per day is set for this shop, so no price can show yet." },
    }),
  });
  await render();

  const card = container.querySelector('[data-testid="shop-start-preview"]');
  expect(card).not.toBeNull();
  expect(card.textContent).toContain("The card a driver sees");
  expect(card.textContent).toContain("Set of 4 — Michelin 205/55R16");
  expect(card.textContent).toContain("$640");
  expect(card.textContent).toContain("installs per day");
});

test("the last beat multiplies the shop's own numbers and says when the fee applies", async () => {
  axios.get.mockResolvedValueOnce({
    data: startView({ onboarding_step: 4, numbers: { avg_set_cents: 64000, wanted_sets_week: 10 }, arithmetic }),
  });
  await render();

  const card = container.querySelector('[data-testid="shop-start-arithmetic"]');
  expect(card.textContent).toContain("40 sets a month");
  expect(card.textContent).toContain("$25,600 of work a month");
  expect(container.querySelector('[data-testid="shop-start-fee-note"]').textContent).toContain("$1,800");
  expect(text()).toContain("turns up");
});

test("a shop that skipped the numbers is told there is no sum, not shown a made-up one", async () => {
  axios.get.mockResolvedValueOnce({ data: startView({ onboarding_step: 4 }) });
  await render();

  expect(container.querySelector('[data-testid="shop-start-arithmetic"]')).toBeNull();
  expect(container.querySelector('[data-testid="shop-start-no-arithmetic"]').textContent).toContain("no sum to show");
});

test("a spent link explains itself", async () => {
  axios.get.mockRejectedValueOnce({ response: { status: 404, data: { detail: "That link is not valid. Ask us for a fresh one." } } });
  await render();

  expect(container.querySelector('[data-testid="shop-start-problem"]')).not.toBeNull();
  expect(text()).toContain("not valid");
});
