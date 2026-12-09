import React, { act } from "react";
import { createRoot } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import AdminSettingsPage from "@/pages/AdminSettingsPage";
import { adminGetEmailSettings, adminSaveEmailSettings, adminTestEmail } from "@/lib/settingsApi";

jest.mock("@/lib/settingsApi", () => ({
  adminGetEmailSettings: jest.fn(),
  adminSaveEmailSettings: jest.fn(),
  adminTestEmail: jest.fn(),
}));

const signIn = (role = "owner") =>
  window.sessionStorage.setItem(
    "t4t.admin.session",
    JSON.stringify({ token: "secret", name: "Sam", role, email: "sam@tires4today.ca" })
  );

const LOADED = {
  fields: {
    transport: { value: "smtp", saved: "smtp", source: "saved" },
    smtp_host: { value: "smtp.postmarkapp.com", saved: "smtp.postmarkapp.com", source: "saved" },
    smtp_port: { value: 587, saved: 587, source: "saved" },
    smtp_user: { value: "desk@tires4today.ca", saved: "desk@tires4today.ca", source: "saved" },
    smtp_password: { value: "(set)", saved: "(set)", source: "saved" },
    email_from: { value: "Tires4Today <no-reply@tires4today.ca>", saved: "Tires4Today <no-reply@tires4today.ca>", source: "saved" },
    email_reply_to: { value: "sam@tires4today.ca", saved: "sam@tires4today.ca", source: "saved" },
    desk_email: { value: "sam@tires4today.ca", saved: "sam@tires4today.ca", source: "saved" },
    public_app_url: { value: "https://t4.up.railway.app", saved: null, source: "environment" },
  },
  transport: "smtp",
  delivers: true,
  tls: true,
  has_password: true,
  updated_by: "Sam",
  updated_at: "2026-12-09T14:00:00+00:00",
  last_tested_at: null,
  last_test_ok: null,
  last_test_error: null,
  audience: {
    desk_accounts: 2,
    shops_total: 6,
    shops_with_email: 4,
    shops_missing_email: ["North End Tire", "Barton Auto"],
  },
};

const flush = async () => {
  await act(async () => { await Promise.resolve(); });
  await act(async () => { await Promise.resolve(); });
};

const mount = async () => {
  const host = document.createElement("div");
  document.body.appendChild(host);
  const root = createRoot(host);
  await act(async () => {
    root.render(<MemoryRouter><AdminSettingsPage /></MemoryRouter>);
  });
  await flush();
  return { host, root };
};

const type = async (field, value) => {
  const setter = Object.getOwnPropertyDescriptor(field.tagName === "SELECT" ? HTMLSelectElement.prototype : HTMLInputElement.prototype, "value").set;
  await act(async () => {
    setter.call(field, value);
    field.dispatchEvent(new Event("input", { bubbles: true }));
    field.dispatchEvent(new Event("change", { bubbles: true }));
  });
};

beforeEach(() => {
  jest.clearAllMocks();
  window.sessionStorage.clear();
  signIn();
  adminGetEmailSettings.mockResolvedValue(LOADED);
});

test("shows the saved mailbox and where each value came from", async () => {
  const { host, root } = await mount();
  expect(adminGetEmailSettings).toHaveBeenCalledWith("secret");
  expect(host.querySelector('[data-testid="settings-host"]').value).toBe("smtp.postmarkapp.com");
  expect(host.querySelector('[data-testid="settings-status"]').textContent).toMatch(/leaving the server/i);
  // The password is never rendered, only whether one is on file.
  expect(host.querySelector('[data-testid="settings-password"]').value).toBe("");
  expect(host.querySelector('[data-testid="settings-password"]').getAttribute("placeholder")).toMatch(/kept/);
  // A value that comes from the deployment says so rather than pretending it was saved here.
  expect(host.querySelector('[data-testid="settings-url-field"]').textContent).toMatch(/from the deployment/i);
  expect(host.querySelector('[data-testid="settings-audience"]').textContent).toMatch(/4 of 6/);
  expect(host.querySelector('[data-testid="settings-missing-email"]').textContent).toMatch(/North End Tire/);
  await act(async () => { root.unmount(); });
});

test("saving sends the form, keeps a blank password, and says what changed", async () => {
  adminSaveEmailSettings.mockResolvedValue({ ...LOADED, updated_at: "2026-12-09T15:00:00+00:00" });
  const { host, root } = await mount();
  await type(host.querySelector('[data-testid="settings-host"]'), "smtp.mailgun.org");
  await act(async () => {
    host.querySelector('[data-testid="settings-save"]').click();
  });
  await flush();
  const [token, body] = adminSaveEmailSettings.mock.calls[0];
  expect(token).toBe("secret");
  expect(body.smtp_host).toBe("smtp.mailgun.org");
  expect(body.smtp_password).toBe("");
  expect(body.transport).toBe("smtp");
  expect(host.querySelector('[data-testid="settings-saved"]').textContent).toMatch(/Saved/);
  await act(async () => { root.unmount(); });
});

test("a refused save surfaces the server's sentence, not a generic failure", async () => {
  adminSaveEmailSettings.mockRejectedValue({
    response: { status: 422, data: { detail: { field: "smtp_port", message: "The port must be a number between 1 and 65535." } } },
  });
  const { host, root } = await mount();
  await act(async () => {
    host.querySelector('[data-testid="settings-save"]').click();
  });
  await flush();
  expect(host.querySelector('[data-testid="settings-notice"]').textContent).toMatch(/between 1 and 65535/);
  await act(async () => { root.unmount(); });
});

test("the test button reports what the transport actually said", async () => {
  adminTestEmail.mockResolvedValue({
    result: { ok: true, transport: "smtp", to: "sam@tires4today.ca" },
    settings: { ...LOADED, last_tested_at: "2026-12-09T15:05:00+00:00", last_test_ok: true },
  });
  const { host, root } = await mount();
  expect(host.querySelector('[data-testid="settings-test-to"]').value).toBe("sam@tires4today.ca");
  await act(async () => {
    host.querySelector('[data-testid="settings-test"]').click();
  });
  await flush();
  expect(adminTestEmail).toHaveBeenCalledWith("secret", "sam@tires4today.ca");
  expect(host.querySelector('[data-testid="settings-test-result"]').textContent).toMatch(/Accepted by the transport/);
  expect(host.querySelector('[data-testid="settings-last-test"]').textContent).toMatch(/delivered/);
  await act(async () => { root.unmount(); });
});

test("a failed test names the reason rather than showing a bare tick", async () => {
  adminTestEmail.mockResolvedValue({
    result: { ok: false, transport: "smtp", to: "sam@tires4today.ca", error: "535 authentication failed" },
    settings: { ...LOADED, last_tested_at: "2026-12-09T15:06:00+00:00", last_test_ok: false, last_test_error: "535 authentication failed" },
  });
  const { host, root } = await mount();
  await act(async () => {
    host.querySelector('[data-testid="settings-test"]').click();
  });
  await flush();
  expect(host.querySelector('[data-testid="settings-test-result"]').textContent).toMatch(/535 authentication failed/);
  await act(async () => { root.unmount(); });
});

test("an operator is not shown the email screen's link in the nav", async () => {
  window.sessionStorage.clear();
  signIn("operator");
  const { host, root } = await mount();
  const nav = host.querySelector('nav[aria-label="Operator"]');
  expect(nav.textContent).not.toMatch(/Email/);
  expect(nav.textContent).toMatch(/Today/);
  await act(async () => { root.unmount(); });
});
