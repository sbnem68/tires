import React, { act } from "react";
import { createRoot } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import AdminGate from "@/components/admin/AdminGate";
import { adminMe } from "@/lib/adminApi";

jest.mock("@/lib/adminApi", () => ({ adminMe: jest.fn() }));

const KEY = "t4t.admin.session";

let container;
let root;

const render = async () => {
  container = document.createElement("div");
  document.body.appendChild(container);
  root = createRoot(container);
  await act(async () => {
    root.render(
      <MemoryRouter>
        <AdminGate>
          <p data-testid="behind-the-gate">The desk itself</p>
        </AdminGate>
      </MemoryRouter>,
    );
  });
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

const click = async (selector) => {
  const element = container.querySelector(selector);
  if (!element) throw new Error(`Missing element: ${selector}`);
  await act(async () => element.click());
};

const submit = async (email, token) => {
  await setValue('[data-testid="admin-email"]', email);
  await setValue('[data-testid="admin-token"]', token);
  await click('[data-testid="admin-signin-submit"]');
};

beforeEach(() => {
  jest.clearAllMocks();
  window.sessionStorage.clear();
});

afterEach(async () => {
  if (root) {
    await act(async () => root.unmount());
    root = null;
  }
  if (container?.parentNode) container.parentNode.removeChild(container);
  container = null;
  window.sessionStorage.clear();
});

test("an unsigned tab sees the sign-in and not one pixel of the desk", async () => {
  await render();
  expect(container.querySelector('[data-testid="admin-signin"]')).not.toBeNull();
  expect(container.querySelector('[data-testid="behind-the-gate"]')).toBeNull();
  expect(adminMe).not.toHaveBeenCalled();
});

test("a right token signs in, names the person, and opens every screen in the tab", async () => {
  adminMe.mockResolvedValue({ name: "Ade Okoro", role: "operator", email: "atireok@gmail.com", legacy: false });
  await render();
  await submit("atireok@gmail.com", "tok_secret");

  expect(adminMe).toHaveBeenCalledWith("tok_secret");
  expect(container.querySelector('[data-testid="behind-the-gate"]')).not.toBeNull();
  expect(container.querySelector('[data-testid="admin-who"]').textContent).toContain("Ade Okoro");
  expect(container.querySelector('[data-testid="admin-who"]').textContent).toContain("operator");
  // The token is in the tab's session so the next screen does not ask again, and never in the DOM.
  expect(JSON.parse(window.sessionStorage.getItem(KEY)).token).toBe("tok_secret");
  expect(container.innerHTML).not.toContain("tok_secret");
});

test("a wrong token is a sentence and keeps the screen shut", async () => {
  adminMe.mockRejectedValue({ response: { status: 401 } });
  await render();
  await submit("atireok@gmail.com", "nope");

  expect(container.querySelector('[data-testid="admin-signin-notice"]').textContent).toMatch(/not accepted/i);
  expect(container.querySelector('[data-testid="behind-the-gate"]')).toBeNull();
  expect(window.sessionStorage.getItem(KEY)).toBeNull();
});

test("a real token under the wrong email is refused, so a shared token cannot be passed around", async () => {
  adminMe.mockResolvedValue({ name: "Ade Okoro", role: "owner", email: "atireok@gmail.com" });
  await render();
  await submit("someone.else@example.com", "tok_secret");

  expect(container.querySelector('[data-testid="admin-signin-notice"]').textContent).toMatch(/different account/i);
  expect(container.querySelector('[data-testid="behind-the-gate"]')).toBeNull();
});

test("a session in the tab survives a remount, and signing out ends it", async () => {
  window.sessionStorage.setItem(KEY, JSON.stringify({ token: "tok_secret", name: "Ade Okoro", role: "owner" }));
  adminMe.mockResolvedValue({ name: "Ade Okoro", role: "owner", email: "atireok@gmail.com" });
  await render();

  expect(container.querySelector('[data-testid="behind-the-gate"]')).not.toBeNull();
  await click('[data-testid="admin-session"] button');
  expect(container.querySelector('[data-testid="admin-signin"]')).not.toBeNull();
  expect(window.sessionStorage.getItem(KEY)).toBeNull();
});

test("a token revoked mid-shift sends the tab back to sign-in instead of pretending", async () => {
  window.sessionStorage.setItem(KEY, JSON.stringify({ token: "tok_revoked", name: "Ade Okoro", role: "owner" }));
  adminMe.mockRejectedValue({ response: { status: 401 } });
  await render();

  expect(container.querySelector('[data-testid="admin-signin"]')).not.toBeNull();
  expect(container.querySelector('[data-testid="admin-signin-notice"]').textContent).toMatch(/session ended/i);
  expect(window.sessionStorage.getItem(KEY)).toBeNull();
});
