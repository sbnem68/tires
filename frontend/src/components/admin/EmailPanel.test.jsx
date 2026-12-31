import React, { act } from "react";
import axios from "axios";
import { createRoot } from "react-dom/client";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import EmailPanel from "@/components/admin/EmailPanel";

jest.mock("axios");

const token = "admin_tok_1";

const wire = (overrides = {}) => ({
  messages: [
    {
      id: "m1",
      kind: "shop_receipt",
      label: "The weekly numbers",
      audience: "shop",
      to: "shop@example.com",
      subject: "Your week at Bytown",
      body: "Two requests, one answered.",
      status: "sent",
      transport: "console",
      delivered: false,
      error: null,
      created_at: "2026-12-09T14:02:00+00:00",
    },
  ],
  kinds: [],
  transport: "console",
  delivers: false,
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
      <MemoryRouter initialEntries={["/admin/emails"]}>
        <Routes>
          <Route path="/admin/emails" element={<EmailPanel token={token} />} />
          <Route path="/admin/settings" element={<div data-testid="settings-probe">Settings</div>} />
        </Routes>
      </MemoryRouter>,
    );
  });
  await act(async () => { await Promise.resolve(); });
};

const click = async (testId) => {
  await act(async () => {
    container.querySelector(`[data-testid="${testId}"]`).dispatchEvent(new MouseEvent("click", { bubbles: true }));
  });
  await act(async () => { await Promise.resolve(); });
};

const text = () => container.textContent;

test("the desk sees what was sent and says plainly that it did not leave the server", async () => {
  axios.get.mockResolvedValueOnce({ data: wire() });
  await render();

  expect(axios.get).toHaveBeenCalledWith("/api/admin/emails", { headers: { Authorization: `Bearer ${token}` }, params: { limit: 10 } });
  expect(container.querySelector('[data-testid="email-transport-warning"]').textContent).toContain("not connected");
  const row = container.querySelector('[data-testid="email-row"]');
  expect(row.textContent).toContain("The weekly numbers");
  expect(row.textContent).toContain("shop@example.com");
  expect(container.querySelector('[data-testid="email-body"]').textContent).toContain("Two requests");
});

test("a real SMTP transport does not carry the warning", async () => {
  axios.get.mockResolvedValueOnce({ data: wire({ transport: "smtp", delivers: true }) });
  await render();
  expect(container.querySelector('[data-testid="email-transport-warning"]')).toBeNull();
});

test("an empty record says so instead of showing a blank panel", async () => {
  axios.get.mockResolvedValueOnce({ data: wire({ messages: [] }) });
  await render();
  expect(container.querySelector('[data-testid="email-empty"]')).not.toBeNull();
});

test("the digest can be previewed without sending anything", async () => {
  axios.get.mockResolvedValueOnce({ data: wire() });
  await render();

  axios.post.mockResolvedValueOnce({ data: { subject: "Desk digest — Wednesday, December 9", sent: false, recipients: ["sam@example.com"] } });
  await click("email-digest-preview");

  expect(axios.post).toHaveBeenCalledWith("/api/admin/emails/digest", null, {
    headers: { Authorization: `Bearer ${token}` }, params: { dry_run: true },
  });
  expect(text()).toContain("Preview: Desk digest");
});

test("sending says who received it and refreshes the record", async () => {
  axios.get.mockResolvedValueOnce({ data: wire() });
  await render();

  axios.post.mockResolvedValueOnce({ data: { sent: true, deduped: false, recipients: 2 } });
  axios.get.mockResolvedValueOnce({ data: wire() });
  await click("email-digest-send");

  expect(axios.post).toHaveBeenCalledWith("/api/admin/emails/digest", null, {
    headers: { Authorization: `Bearer ${token}` }, params: { dry_run: false },
  });
  expect(text()).toContain("Digest sent to 2 people");
  expect(axios.get).toHaveBeenCalledTimes(2);
});

test("a second tap the same day reports the digest already went", async () => {
  axios.get.mockResolvedValueOnce({ data: wire() });
  await render();

  axios.post.mockResolvedValueOnce({ data: { sent: true, deduped: true, recipients: 1 } });
  axios.get.mockResolvedValueOnce({ data: wire() });
  await click("email-digest-send");

  expect(text()).toContain("already gone");
});


test("filtering by driver queries only driver emails", async () => {
  axios.get.mockResolvedValueOnce({ data: wire() });
  await render();
  axios.get.mockResolvedValueOnce({
    data: wire({
      messages: [{
        id: "m2", kind: "driver_quote", label: "Quote link to driver", audience: "driver",
        to: "driver@example.com", subject: "Your quote", body: "Price $520", status: "sent",
        transport: "resend", delivered: true, error: null, created_at: "2026-12-09T14:05:00+00:00",
      }],
      transport: "resend",
      configured: true,
      delivers: true,
    }),
  });
  await click("email-filter-driver");
  expect(axios.get).toHaveBeenLastCalledWith("/api/admin/emails", {
    headers: { Authorization: `Bearer ${token}` },
    params: { limit: 10, audience: "driver" },
  });
  expect(text()).toContain("Quote link to driver");
});

test("the settings link moves within the app instead of reloading the desk", async () => {
  axios.get.mockResolvedValueOnce({ data: wire() });
  await render();

  const link = container.querySelector('[data-testid="email-transport-warning"] a');
  expect(link.getAttribute("href")).toBe("/admin/settings");
  expect(link.getAttribute("target")).toBeNull();

  await act(async () => {
    link.dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true }));
  });
  await act(async () => { await Promise.resolve(); });

  // A router link reaches the settings screen in place; a plain anchor would have asked the
  // browser for a new document and left this tree untouched.
  expect(container.querySelector('[data-testid="settings-probe"]')).not.toBeNull();
  expect(container.querySelector('[data-testid="email-transport-warning"]')).toBeNull();
});
