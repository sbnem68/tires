import React, { act } from "react";
import { createRoot } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import AdminSettingsPage from "@/pages/AdminSettingsPage";
import {
  adminCheckPublicLinks,
  adminGetEmailProviders,
  adminGetEmailSettings,
  adminSaveEmailSettings,
  adminTestEmail,
} from "@/lib/settingsApi";

jest.mock("@/lib/settingsApi", () => ({
  adminCheckPublicLinks: jest.fn(),
  adminGetEmailProviders: jest.fn(),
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

// Two presets are enough to prove the mechanism: one that fills a literal username, and the escape hatch
// that must never overwrite what a person typed.
const PROVIDERS = [
  {
    key: "sendgrid",
    label: "SendGrid",
    host: "smtp.sendgrid.net",
    port: 587,
    tls: true,
    user: "apikey",
    user_hint: "The username is the literal word apikey.",
    note: "An API key is the password.",
    docs: "https://example.test/sendgrid",
  },
  {
    key: "custom",
    label: "Another provider (fill it in by hand)",
    host: "",
    port: 587,
    tls: true,
    user: "",
    user_hint: "Whatever the provider calls the SMTP username.",
    note: "Any host that speaks SMTP works.",
    docs: "",
  },
];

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
  adminGetEmailProviders.mockResolvedValue({ providers: PROVIDERS });
  adminCheckPublicLinks.mockResolvedValue({
    url: "https://tires4today.ca",
    configured: true,
    reachable: true,
    status: 200,
    detail: "Answered normally - this address serves the app.",
    checked_at: "2026-12-27T20:00:00+00:00",
  });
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

test("choosing a provider fills the server, port and the username it documents", async () => {
  const { host, root } = await mount();
  expect(adminGetEmailProviders).toHaveBeenCalledWith("secret");
  await type(host.querySelector('[data-testid="settings-provider"]'), "sendgrid");
  expect(host.querySelector('[data-testid="settings-host"]').value).toBe("smtp.sendgrid.net");
  expect(host.querySelector('[data-testid="settings-port"]').value).toBe("587");
  expect(host.querySelector('[data-testid="settings-user"]').value).toBe("apikey");
  // The password is still the person's to type: a preset never fills a secret.
  expect(host.querySelector('[data-testid="settings-password"]').value).toBe("");
  // And the note, with the provider's own instructions, is on the screen rather than in a doc somewhere.
  expect(host.querySelector('[data-testid="settings-provider-note"]').textContent).toMatch(/API key is the password/);
  expect(host.querySelector('[data-testid="settings-provider-docs"]').getAttribute("href"))
    .toBe("https://example.test/sendgrid");
  await act(async () => { root.unmount(); });
});

test("the provider list is a convenience: the fields still work when it cannot be read", async () => {
  adminGetEmailProviders.mockRejectedValue(new Error("offline"));
  const { host, root } = await mount();
  expect(host.querySelector('[data-testid="settings-provider-field"]')).toBeNull();
  expect(host.querySelector('[data-testid="settings-host"]').value).toBe("smtp.postmarkapp.com");
  await type(host.querySelector('[data-testid="settings-host"]'), "smtp.example.com");
  expect(host.querySelector('[data-testid="settings-host"]').value).toBe("smtp.example.com");
  await act(async () => { root.unmount(); });
});

// The setting can be read back all day and prove nothing: a domain can move and every emailed link can
// point at a host that answers 404. So the screen asks the address itself, and says which of the two
// answers it got.
test("shows where the email links point and that the address answered", async () => {
  const { host, root } = await mount();
  const panel = host.querySelector('[data-testid="settings-links-check"]');
  expect(adminCheckPublicLinks).toHaveBeenCalledWith("secret", false);
  expect(host.querySelector('[data-testid="settings-links-sentence"]').textContent).toMatch(
    /Links point at https:\/\/tires4today\.ca/
  );
  expect(panel.textContent).toMatch(/answered normally/i);
  expect(panel.textContent).toMatch(/Checked/);
  await act(async () => { root.unmount(); });
});

test("a dead address is called out rather than shown as fine", async () => {
  adminCheckPublicLinks.mockResolvedValue({
    url: "https://t4.up.railway.app",
    configured: true,
    reachable: false,
    status: 404,
    detail: "Nothing is there: the host answered 404, which is what an address looks like once the service behind it is gone.",
    checked_at: "2026-12-27T20:00:00+00:00",
  });
  const { host, root } = await mount();
  const panel = host.querySelector('[data-testid="settings-links-check"]');
  expect(panel.textContent).toMatch(/Nothing is there/);
  expect(panel.className).toMatch(/amber/);
  await act(async () => { root.unmount(); });
});

test("check now asks again instead of reporting the last answer", async () => {
  const { host, root } = await mount();
  await act(async () => {
    host.querySelector('[data-testid="settings-links-recheck"]').click();
  });
  await flush();
  expect(adminCheckPublicLinks).toHaveBeenLastCalledWith("secret", true);
  await act(async () => { root.unmount(); });
});

test("a failed check says so without pretending the links are broken", async () => {
  adminCheckPublicLinks.mockRejectedValue(new Error("offline"));
  const { host, root } = await mount();
  expect(host.querySelector('[data-testid="settings-links-sentence"]').textContent).toMatch(
    /Could not check that address just now/
  );
  await act(async () => { root.unmount(); });
});

// The field used to suggest the very host that had stopped answering, in its placeholder. So when the
// address is wrong, the screen offers the one address known to work from where the person is sitting:
// the one in the bar they are reading it on. Filling the field is not saving it - the Save button is
// still the only thing that changes anything.
test("offers the address this page is on when the configured one does not answer", async () => {
  adminCheckPublicLinks.mockResolvedValue({
    url: "https://t4.up.railway.app",
    configured: true,
    reachable: false,
    status: 404,
    detail: "Nothing is there: the host answered 404.",
    checked_at: "2026-12-27T20:00:00+00:00",
  });
  const { host, root } = await mount();
  const offer = host.querySelector('[data-testid="settings-links-use-this"]');
  expect(offer).not.toBeNull();
  expect(offer.textContent).toMatch(new RegExp(`Use ${window.location.origin}`));
  expect(host.querySelector('[data-testid="settings-links-offer"]').textContent).toMatch(/which works/);
  await act(async () => { offer.click(); });
  expect(host.querySelector('[data-testid="settings-url"]').value).toBe(window.location.origin);
  // Filling the field is not saving it.
  expect(adminSaveEmailSettings).not.toHaveBeenCalled();
  await act(async () => { root.unmount(); });
});

test("does not offer anything when the address already answers", async () => {
  const { host, root } = await mount();
  expect(host.querySelector('[data-testid="settings-links-use-this"]')).toBeNull();
  expect(host.querySelector('[data-testid="settings-links-offer"]')).toBeNull();
  await act(async () => { root.unmount(); });
});

test("a save looks at the address again rather than keeping the old answer", async () => {
  adminSaveEmailSettings.mockResolvedValue({ ...LOADED, updated_at: "2026-12-27T21:00:00+00:00" });
  const { host, root } = await mount();
  await act(async () => {
    host.querySelector('[data-testid="settings-save"]').click();
  });
  await flush();
  expect(adminCheckPublicLinks).toHaveBeenLastCalledWith("secret", true);
  await act(async () => { root.unmount(); });
});


test("configured but unverified mailbox warns that a test send is still needed", async () => {
  adminGetEmailSettings.mockResolvedValue({
    ...LOADED,
    transport: "resend",
    configured: true,
    delivers: false,
    last_test_ok: null,
  });
  const { host, root } = await mount();
  expect(host.querySelector('[data-testid="settings-status"]').textContent).toMatch(/not verified yet/i);
  await act(async () => { root.unmount(); });
});

test("choosing an HTTPS API provider selects its transport and API key label", async () => {
  adminGetEmailProviders.mockResolvedValue({
    providers: [
      {
        key: "resend_api",
        label: "Resend (HTTPS API — recommended)",
        transport: "resend",
        host: "api.resend.com",
        port: 443,
        tls: true,
        user: "",
        user_hint: "No username needed.",
        note: "Sends over HTTPS port 443.",
        docs: "https://example.test/resend",
      },
      ...PROVIDERS,
    ],
  });
  const { host, root } = await mount();
  await type(host.querySelector('[data-testid="settings-provider"]'), "resend_api");
  expect(host.querySelector('[data-testid="settings-transport"]').value).toBe("resend");
  expect(host.querySelector('[data-testid="settings-password-field"]').textContent).toMatch(/API key/i);
  await act(async () => { root.unmount(); });
});

test("the website domain buttons change the link address and leave email addresses alone", async () => {
  const { host, root } = await mount();
  const field = (name) => host.querySelector(`[data-testid="${name}"]`);
  const sender = field("settings-from").value;
  for (const ending of ["com", "ca"]) {
    await act(async () => { field(`settings-domain-${ending}`).click(); });
    expect(field("settings-url").value).toBe(`https://tires4today.${ending}`);
    expect(field(`settings-domain-${ending}`).getAttribute("aria-pressed")).toBe("true");
  }
  expect(field("settings-from").value).toBe(sender);
  await act(async () => { root.unmount(); });
});
