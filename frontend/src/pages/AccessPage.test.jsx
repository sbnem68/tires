import React, { act } from "react";
import axios from "axios";
import { createRoot } from "react-dom/client";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import AccessPage from "@/pages/AccessPage";

jest.mock("axios");

const state = (over = {}) => ({ can_email: false, transport: "console", accounts: 1, desk_open: true, ...over });

let container;
let root;

beforeEach(() => {
  jest.clearAllMocks();
  window.sessionStorage.clear();
  container = document.createElement("div");
  document.body.appendChild(container);
  root = createRoot(container);
});

afterEach(() => {
  act(() => root.unmount());
  container.remove();
});

const render = async (path = "/access") => {
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="/access" element={<AccessPage />} />
          <Route path="/admin/desk" element={<p data-testid="desk-board">The desk</p>} />
        </Routes>
      </MemoryRouter>,
    );
  });
  await act(async () => { await Promise.resolve(); });
};

const text = () => container.textContent;
const type = async (testId, value) => {
  const field = container.querySelector(`[data-testid="${testId}"]`);
  const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, "value").set;
  await act(async () => {
    setter.call(field, value);
    field.dispatchEvent(new Event("input", { bubbles: true }));
  });
};
const click = async (testId) => {
  await act(async () => {
    container.querySelector(`[data-testid="${testId}"]`).dispatchEvent(new MouseEvent("click", { bubbles: true }));
  });
  await act(async () => { await Promise.resolve(); });
};
const submit = async () => {
  await act(async () => {
    container.querySelector("form").dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }));
  });
  await act(async () => { await Promise.resolve(); });
};

test("the page asks for an address and never claims a message arrived", async () => {
  axios.get.mockResolvedValueOnce({ data: state() });
  await render();

  expect(axios.get).toHaveBeenCalledWith("/api/access/state");
  expect(container.querySelector('[data-testid="access-email"]')).not.toBeNull();
  // Console transport: the page must say the link goes to the log, not to an inbox.
  expect(text()).toContain("preview");
});

test("a request shows the answer the API gave, word for word", async () => {
  axios.get.mockResolvedValueOnce({ data: state({ can_email: true, transport: "smtp" }) });
  await render();

  axios.post.mockResolvedValueOnce({
    data: {
      ok: true,
      transport: "smtp",
      message: "If that address belongs to a desk account, a link is on its way. It works once, for 20 minutes.",
    },
  });
  await type("access-email", "Dana@Tires4Today.ca");
  await submit();

  expect(axios.post).toHaveBeenCalledWith("/api/access/admin", { email: "Dana@Tires4Today.ca" });
  const notice = container.querySelector('[data-testid="access-notice"]').textContent;
  expect(notice).toContain("a link is on its way");
  // The page does not soften "if" into "we sent it".
  expect(notice).not.toContain("We sent");
});

test("the shop tab asks for the shop link instead", async () => {
  axios.get.mockResolvedValueOnce({ data: state() });
  await render();

  axios.post.mockResolvedValueOnce({
    data: { ok: true, transport: "console", message: "If that address belongs to a shop, its page link is on its way." },
  });
  await click("access-mode-shop");
  await type("access-email", "counter@bartontire.ca");
  await submit();

  expect(axios.post).toHaveBeenCalledWith("/api/access/shop", { email: "counter@bartontire.ca" });
  expect(text()).toContain("page link is on its way");
});

test("?mode=shop opens already pointed at a shop", async () => {
  axios.get.mockResolvedValueOnce({ data: state() });
  await render("/access?mode=shop");

  // The landing page's "Shop sign-in" link owes the person one answer fewer than a cold visit.
  expect(text()).toContain("Send me my shop link");
  expect(container.querySelector('[data-testid="access-mode-shop"]').getAttribute("aria-selected")).toBe("true");
});

test("?mode=shop deep-links straight into the shop request", async () => {
  axios.get.mockResolvedValueOnce({ data: state() });
  await render("/access?mode=shop");

  axios.post.mockResolvedValueOnce({
    data: { ok: true, transport: "console", message: "If that address belongs to a shop, its page link is on its way." },
  });
  await type("access-email", "counter@bartontire.ca");
  await submit();

  // No tab click: the deep link is the choice.
  expect(axios.post).toHaveBeenCalledWith("/api/access/shop", { email: "counter@bartontire.ca" });
});

test("with no desk account on the deployment, the page says so instead of inviting a wait", async () => {
  axios.get.mockResolvedValueOnce({ data: state({ desk_open: false, accounts: 0 }) });
  await render();

  // The landing page now advertises this door, so a closed desk has to be a sentence, not a silence.
  expect(text()).toContain("No desk account exists on this deployment yet");
});

test("a shop is not told about the desk's empty account list", async () => {
  axios.get.mockResolvedValueOnce({ data: state({ desk_open: false, accounts: 0 }) });
  await render("/access?mode=shop");

  expect(container.querySelector('[data-testid="access-no-desk"]')).toBeNull();
});

test("a link in the address bar signs the person in and opens the desk", async () => {
  axios.get.mockResolvedValueOnce({ data: state() });
  axios.post.mockResolvedValueOnce({
    data: {
      purpose: "admin",
      token: "session-token-abc",
      name: "Dana Whitfield",
      role: "owner",
      email: "dana@tires4today.ca",
      redirect: "/admin/desk",
    },
  });
  await render("/access?token=link-token-123");

  expect(axios.post).toHaveBeenCalledWith("/api/access/verify", { token: "link-token-123" });
  expect(container.querySelector('[data-testid="desk-board"]')).not.toBeNull();
  const saved = JSON.parse(window.sessionStorage.getItem("t4t.admin.session"));
  expect(saved).toMatchObject({ token: "session-token-abc", name: "Dana Whitfield", role: "owner" });
});

test("a spent link says so and offers another", async () => {
  axios.get.mockResolvedValueOnce({ data: state() });
  axios.post.mockRejectedValueOnce({
    response: { status: 410, data: { detail: "That link has already been used. Ask for a fresh one." } },
  });
  await render("/access?token=old-token");

  const notice = container.querySelector('[data-testid="access-notice"]').textContent;
  expect(notice).toContain("already been used");
  expect(text()).toContain("Ask for a fresh one");
});
