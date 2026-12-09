import React, { act } from "react";
import axios from "axios";
import { createRoot } from "react-dom/client";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import ShopQuietPage from "@/pages/ShopQuietPage";

jest.mock("axios");
jest.mock("@/components/site/Seo", () => ({ Seo: () => null }));

const token = "shop_tok_123";

const shopView = (optIn = true) => ({
  shop: { name: "Bytown Commercial Tires", city: "Ottawa", nudge_opt_in: optIn },
  summary: { total: 4, live: 4, needs_confirmation: 0 },
  offers: [],
  can_add: [],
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
      <MemoryRouter initialEntries={[`/shop/${token}/quiet`]}>
        <Routes>
          <Route path="/shop/:token/quiet" element={<ShopQuietPage />} />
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

test("the link opens on the shop's current setting and offers the reversal", async () => {
  axios.get.mockResolvedValueOnce({ data: shopView(true) });
  await render();

  expect(axios.get).toHaveBeenCalledWith(`/api/shop/${token}`);
  expect(container.querySelector('[data-testid="shop-quiet-heading"]').textContent).toBe("Reminders are on");
  expect(container.querySelector('[data-testid="shop-quiet-toggle"]').textContent).toBe("Turn reminders off");
});

test("turning reminders off says the weekly numbers still arrive", async () => {
  axios.get.mockResolvedValueOnce({ data: shopView(true) });
  await render();

  axios.post.mockResolvedValueOnce({ data: { nudge_opt_in: false, message: "Reminders are off. Your weekly numbers still arrive." } });
  await click("shop-quiet-toggle");

  expect(axios.post).toHaveBeenCalledWith(`/api/shop/${token}/quiet`, { opt_in: false });
  expect(container.querySelector('[data-testid="shop-quiet-heading"]').textContent).toBe("Reminders are off");
  expect(text()).toContain("weekly numbers still arrive");
});

test("a shop that already turned them off can turn them back on", async () => {
  axios.get.mockResolvedValueOnce({ data: shopView(false) });
  await render();

  axios.post.mockResolvedValueOnce({ data: { nudge_opt_in: true, message: "Reminders are on. At most once a week." } });
  await click("shop-quiet-toggle");

  expect(axios.post).toHaveBeenCalledWith(`/api/shop/${token}/quiet`, { opt_in: true });
  expect(container.querySelector('[data-testid="shop-quiet-heading"]').textContent).toBe("Reminders are on");
});

test("a bad link explains itself", async () => {
  axios.get.mockRejectedValueOnce({ response: { status: 404, data: { detail: "That link is not valid. Ask us for a fresh one." } } });
  await render();
  expect(container.querySelector('[data-testid="shop-quiet-problem"]')).not.toBeNull();
  expect(text()).toContain("not valid");
});
