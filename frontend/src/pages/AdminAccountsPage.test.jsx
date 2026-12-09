import React, { act } from "react";
import { createRoot } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import AdminAccountsPage from "@/pages/AdminAccountsPage";
import { adminCreateAccount, adminListAccounts, adminRevokeAccount, adminSetRole } from "@/lib/accountsApi";
// The token now lives in the tab's session rather than in a box on each screen, so a test signs in
// the way the gate does: once, before the screen mounts.
const signIn = (token = "secret") =>
  window.sessionStorage.setItem(
    "t4t.admin.session",
    JSON.stringify({ token, name: "Test Operator", role: "operator", email: "" })
  );

jest.mock("@/lib/accountsApi", () => ({
  adminListAccounts: jest.fn(),
  adminCreateAccount: jest.fn(),
  adminRevokeAccount: jest.fn(),
  adminSetRole: jest.fn(),
}));

const OWNER = {
  id: "acc-1",
  name: "Sam",
  email: null,
  role: "owner",
  token_hint: "9f2a",
  created_at: "2026-12-01T14:00:00+00:00",
  revoked_at: null,
  last_seen_at: "2026-12-09T15:30:00+00:00",
  active: true,
};

const OPERATOR = { ...OWNER, id: "acc-2", name: "Dana", role: "operator", token_hint: "77bc" };

const LIST = {
  accounts: [OWNER, OPERATOR],
  you: { name: "Sam", role: "owner", legacy: false },
  shared_token: { configured: true, still_works: false },
  active_owners: 1,
  roles: ["owner", "operator", "scheduler"],
};

let container;
let root;

const render = async () => {
  container = document.createElement("div");
  document.body.appendChild(container);
  root = createRoot(container);
  await act(async () => {
    root.render(
      <MemoryRouter>
        <AdminAccountsPage />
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

const load = async () => {
  await click('[data-testid="admin-accounts-load"]');
};

beforeEach(() => {
  signIn("secret");
  jest.clearAllMocks();
  adminListAccounts.mockResolvedValue(LIST);
  adminCreateAccount.mockResolvedValue({
    account: { ...OPERATOR, id: "acc-3", name: "Chris" },
    token: "brand-new-token-value",
    once: "This token is shown once.",
  });
  adminRevokeAccount.mockResolvedValue({ account: { ...OPERATOR, active: false } });
});

afterEach(async () => {
  if (root) {
    await act(async () => root.unmount());
    root = null;
  }
  if (container?.parentNode) container.parentNode.removeChild(container);
  container = null;
});

test("everyone with access is listed with their role and the end of their token, never the token", async () => {
  await render();
  await load();
  const rows = container.querySelectorAll('[data-testid="admin-account"]');
  expect(rows).toHaveLength(2);
  expect(rows[0].textContent).toContain("Sam");
  expect(rows[0].textContent).toContain("you");
  expect(rows[1].textContent).toContain("operator");
  expect(rows[1].textContent).toContain("77bc");
  expect(container.textContent).not.toContain("brand-new-token-value");
});

test("a new token is shown once with a copy button and a warning", async () => {
  await render();
  await load();
  await setValue('[data-testid="admin-accounts-name"]', "Chris");
  await click('[data-testid="admin-accounts-create"]');
  expect(adminCreateAccount).toHaveBeenCalledWith("secret", {
    name: "Chris",
    email: null,
    role: "operator",
  });
  expect(container.querySelector('[data-testid="admin-accounts-token-value"]').value)
    .toBe("brand-new-token-value");
  expect(container.querySelector('[data-testid="admin-accounts-issued"]').textContent)
    .toContain("Shown once");
});

test("revoking a person's access says their token stopped working", async () => {
  await render();
  await load();
  await click('[data-testid="admin-account-revoke"]');
  expect(adminRevokeAccount).toHaveBeenCalledWith("secret", "acc-1");
  expect(container.querySelector('[data-testid="admin-account-notice"]').textContent)
    .toContain("stopped working");
});

test("an operator opening this page is told plainly that they cannot manage accounts", async () => {
  const refused = { response: { status: 403, data: { detail: "nope" } } };
  adminListAccounts.mockRejectedValue(refused);
  await render();
  await load();
  expect(container.querySelector('[data-testid="admin-accounts-notice"]').textContent)
    .toContain("cannot manage accounts");
});

test("the page says whether the old shared token still works", async () => {
  adminListAccounts.mockResolvedValue({
    ...LIST,
    shared_token: { configured: true, still_works: true },
  });
  await render();
  await load();
  expect(container.querySelector('[data-testid="admin-accounts-shared"]').textContent)
    .toContain("still works");
});

test("a role can be changed without handing out a new token", async () => {
  await render();
  await load();
  const row = container.querySelectorAll('[data-testid="admin-account"]')[1];
  const select = row.querySelector('[data-testid="admin-account-role-select"]');
  await act(async () => {
    const setter = Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, "value").set;
    setter.call(select, "owner");
    select.dispatchEvent(new Event("change", { bubbles: true }));
  });

  expect(adminSetRole).toHaveBeenCalledWith("secret", "acc-2", "owner");
  expect(row.querySelector('[data-testid="admin-account-notice"]').textContent)
    .toContain("token still works");
});

test("a scheduler account can be made from this screen, because the Monday run needs one", async () => {
  await render();
  await load();
  expect(container.querySelector('[data-testid="admin-accounts-scheduler-note"]').textContent)
    .toContain("SCHEDULER_TOKEN");

  await setValue('[data-testid="admin-accounts-name"]', "Monday receipts");
  await setValue('[data-testid="admin-accounts-role"]', "scheduler");
  await click('[data-testid="admin-accounts-create"]');
  expect(adminCreateAccount).toHaveBeenCalledWith("secret", {
    name: "Monday receipts",
    email: null,
    role: "scheduler",
  });
});
