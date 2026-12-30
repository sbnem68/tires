import React, { act } from "react";
import axios from "axios";
import { createRoot } from "react-dom/client";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import ShopReplyPage from "@/pages/ShopReplyPage";

jest.mock("axios");
jest.mock("@/components/site/Seo", () => ({ Seo: () => null }));

const token = "reply_tok_abc123";

const ask = (overrides = {}) => ({
  reference: "AB12CD34",
  shop_name: "Bytown Commercial Tires",
  city: "Ottawa",
  request: {
    vehicle: "2018 Honda Civic LX",
    tire_size: "225/45R17",
    tire_size_source: "manual",
    need: "4 tires",
    timing: "this week",
    budget: "$400-$600",
  },
  offer: {
    label: "Set of 4 - Toyo 225/45R17",
    condition: "new",
    brand: "Toyo",
    tire_sizes: ["225/45R17"],
    price_all_in_cents: 56500,
    price_display: "$565.00 all in",
    all_in: "The price covers the tires, mounting, balancing, taking the old tires away and taxes - nothing added at the counter.",
  },
  windows: [
    { key: "today_afternoon", label: "Today, afternoon (1-5pm)" },
    { key: "tomorrow_morning", label: "Tomorrow, morning (9am-12pm)" },
  ],
  price_required: false,
  state: "open",
  can_answer: true,
  answer: null,
  choices: [
    { outcome: "confirmed", label: "Yes, still available", hint: "Confirms the price we have listed for you. We pass it to the driver." },
    { outcome: "alternative", label: "A different set instead", hint: "Say what you can do instead - a brand, a size or a price. We offer that." },
    { outcome: "unavailable", label: "Gone - I can't do this one", hint: "We stop asking, and the driver gets the closest alternatives." },
  ],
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

const render = async (entry = `/r/${token}`) => {
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={[entry]}>
        <Routes>
          <Route path="/r/:token" element={<ShopReplyPage />} />
        </Routes>
      </MemoryRouter>,
    );
  });
  await act(async () => { await Promise.resolve(); });
};

const text = () => container.textContent;
const byTestId = (id) => container.querySelector(`[data-testid="${id}"]`);
const click = async (id) => {
  await act(async () => {
    byTestId(id).dispatchEvent(new MouseEvent("click", { bubbles: true }));
  });
  await act(async () => { await Promise.resolve(); });
};
const submit = async () => {
  await act(async () => {
    byTestId("reply-form").dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }));
  });
  await act(async () => { await Promise.resolve(); });
};
const type = async (id, value) => {
  const field = byTestId(id);
  const setter = Object.getOwnPropertyDescriptor(field.constructor.prototype, "value").set;
  await act(async () => {
    setter.call(field, value);
    field.dispatchEvent(new Event("input", { bubbles: true }));
  });
};

test("shows the set, the price and the three answers", async () => {
  axios.get.mockResolvedValueOnce({ data: ask() });
  await render();
  expect(axios.get).toHaveBeenCalledWith(`/api/public/shop-reply/${token}`);
  expect(text()).toContain("$565.00 all in");
  expect(text()).toContain("225/45R17");
  expect(text()).toContain("Request AB12CD34");
  expect(byTestId("reply-choice-confirmed")).not.toBeNull();
  expect(byTestId("reply-choice-alternative")).not.toBeNull();
  expect(byTestId("reply-choice-unavailable")).not.toBeNull();
});

test("opening the link answers nothing: the GET is the only call", async () => {
  axios.get.mockResolvedValueOnce({ data: ask() });
  await render();
  expect(axios.post).not.toHaveBeenCalled();
});

test("the link preselects the choice it came from", async () => {
  axios.get.mockResolvedValueOnce({ data: ask() });
  await render(`/r/${token}?choice=gone`);
  expect(byTestId("reply-choice-unavailable").getAttribute("aria-pressed")).toBe("true");
});

test("yes answers with no price typed when the listed price is on file", async () => {
  axios.get.mockResolvedValueOnce({ data: ask() });
  await render(`/r/${token}?choice=yes`);
  axios.post.mockResolvedValueOnce({
    data: ask({
      state: "answered", can_answer: false,
      answer: { outcome: "confirmed", label: "Still available", note: null, counts_as_confirmation: true },
    }),
  });
  await submit();
  expect(axios.post).toHaveBeenCalledWith(`/api/public/shop-reply/${token}/answer`, { outcome: "confirmed" });
  expect(axios.post).toHaveBeenCalledTimes(1);
  expect(byTestId("reply-answer")).not.toBeNull();
  expect(text()).toContain("Still available");
  expect(byTestId("reply-form")).toBeNull();
});

test("a yes can name a time without typing anything", async () => {
  axios.get.mockResolvedValueOnce({ data: ask() });
  await render(`/r/${token}?choice=yes`);
  const chip = byTestId("reply-window-tomorrow_morning");
  expect(chip).not.toBeNull();
  await act(async () => { chip.click(); });
  axios.post.mockResolvedValueOnce({
    data: ask({
      state: "answered", can_answer: false, windows: [],
      answer: { outcome: "confirmed", label: "Still available", note: null,
                window: "Thu 10 Dec, morning", counts_as_confirmation: true },
    }),
  });
  await submit();
  expect(axios.post).toHaveBeenCalledWith(`/api/public/shop-reply/${token}/answer`,
    { outcome: "confirmed", window: "tomorrow_morning" });
  expect(byTestId("reply-window-saved").textContent).toContain("Thu 10 Dec, morning");
});

test("no time is asked for on a different-set answer", async () => {
  axios.get.mockResolvedValueOnce({ data: ask() });
  await render(`/r/${token}?choice=change`);
  expect(container.querySelector('[data-testid="reply-windows"]')).toBeNull();
});

test("shows the car so the shop can check the size before it answers", async () => {
  axios.get.mockResolvedValueOnce({ data: ask() });
  await render();
  expect(byTestId("reply-vehicle").textContent).toBe("2018 Honda Civic LX");
  expect(byTestId("reply-size").textContent).toBe("225/45R17 (driver typed)");
});

test("says nothing about a vehicle when the driver did not give one", async () => {
  axios.get.mockResolvedValueOnce({ data: ask({
    request: { vehicle: "", tire_size: "225/45R17", tire_size_source: "", need: "4 tires",
               timing: "this week", budget: "$400-$600" },
  }) });
  await render();
  expect(container.querySelector('[data-testid="reply-vehicle"]')).toBeNull();
});

test("shows what the all-in price covers, so nothing is argued at the counter", async () => {
  axios.get.mockResolvedValueOnce({ data: ask() });
  await render();
  const line = byTestId("reply-all-in").textContent;
  expect(line).toContain("nothing added at the counter");
  expect(line).toContain("taxes");
});

test("does not claim delivery merely because a quote exists", async () => {
  axios.get.mockResolvedValueOnce({ data: ask() });
  await render(`/r/${token}?choice=yes`);
  axios.post.mockResolvedValueOnce({
    data: ask({
      state: "answered", can_answer: false, driver_notified: true,
      price_sent_at: new Date().toISOString(),
      answer: { outcome: "confirmed", label: "Still available", note: null, counts_as_confirmation: true },
    }),
  });
  await submit();
  expect(text()).toContain("Your answer is recorded");
  expect(text()).not.toContain("The driver already has your price");
});

test("a different set will not send without a sentence", async () => {
  axios.get.mockResolvedValueOnce({ data: ask() });
  await render(`/r/${token}?choice=change`);
  await submit();
  expect(axios.post).not.toHaveBeenCalled();

  await type("reply-note-input", "Set of 4 Nokian for $560 all in.");
  axios.post.mockResolvedValueOnce({
    data: ask({
      state: "answered", can_answer: false,
      answer: { outcome: "alternative", label: "Different set available", note: "Set of 4 Nokian for $560 all in.", counts_as_confirmation: false },
    }),
  });
  await submit();
  expect(axios.post).toHaveBeenCalledWith(`/api/public/shop-reply/${token}/answer`, {
    outcome: "alternative", note: "Set of 4 Nokian for $560 all in.",
  });
  expect(text()).toContain("Nokian");
});

test("when the listed price has gone, yes asks for one in dollars and sends cents", async () => {
  axios.get.mockResolvedValueOnce({ data: ask({ price_required: true, offer: null }) });
  await render(`/r/${token}?choice=yes`);
  expect(byTestId("reply-price-input")).not.toBeNull();

  await type("reply-price-input", "520.00");
  axios.post.mockResolvedValueOnce({
    data: ask({
      state: "answered", can_answer: false, price_required: false,
      answer: { outcome: "confirmed", label: "Still available", note: null, counts_as_confirmation: true },
    }),
  });
  await submit();
  expect(axios.post).toHaveBeenCalledWith(`/api/public/shop-reply/${token}/answer`, {
    outcome: "confirmed", price_all_in_cents: 52000,
  });
});

test("a bad link explains itself and offers nothing to tap", async () => {
  axios.get.mockRejectedValueOnce({ response: { status: 404, data: { detail: "That reply link is not valid. Ask Sam for a fresh one." } } });
  await render();
  expect(byTestId("reply-problem")).not.toBeNull();
  expect(text()).toContain("not valid");
  expect(byTestId("reply-form")).toBeNull();
});

test("a refusal is shown and the ask is re-read", async () => {
  axios.get.mockResolvedValueOnce({ data: ask() });
  await render(`/r/${token}?choice=yes`);
  axios.post.mockRejectedValueOnce({ response: { status: 409, data: { detail: "You have already answered this one." } } });
  axios.get.mockResolvedValueOnce({ data: ask({
    state: "answered", can_answer: false,
    answer: { outcome: "unavailable", label: "Gone", note: null, counts_as_confirmation: false },
  }) });
  await submit();
  await act(async () => { await Promise.resolve(); });
  expect(axios.get).toHaveBeenCalledTimes(2);
  expect(byTestId("reply-answer")).not.toBeNull();
});

test("promises no booking, no payment and names no driver", async () => {
  axios.get.mockResolvedValueOnce({ data: ask() });
  await render();
  expect(text()).not.toMatch(/booked|reserved|payment taken|charged/i);
  expect(text()).toContain("takes no payment and books nothing");
  expect(text()).not.toContain("driver@");
});

test("the page stores nothing in the browser and sets no cookie", async () => {
  axios.get.mockResolvedValueOnce({ data: ask() });
  await render();
  expect(Object.keys(window.localStorage).filter((key) => key.includes("reply"))).toEqual([]);
  expect(document.cookie).toBe("");
});

test("a shop must explicitly withdraw its earlier yes", async () => {
  axios.get.mockResolvedValueOnce({ data: ask({ state: "answered", can_answer: false, can_retract: true,
    answer: { outcome: "confirmed", label: "Still available", counts_as_confirmation: true } }) });
  axios.post.mockResolvedValueOnce({ data: ask({ state: "answered", can_answer: false, can_retract: false,
    answer: { outcome: "unavailable", label: "Gone", counts_as_confirmation: false } }) });
  await render();
  await click("reply-retract");
  expect(axios.post).not.toHaveBeenCalled();
  await click("reply-retract-confirm");
  expect(axios.post).toHaveBeenCalledWith(`/api/public/shop-reply/${token}/answer`,
    { outcome: "unavailable", retract_confirmed: true });
  expect(text()).toContain("The desk will review other options and follow up");
});
