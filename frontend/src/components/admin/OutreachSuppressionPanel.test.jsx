import React, { act } from "react";
import { createRoot } from "react-dom/client";
import OutreachSuppressionPanel from "@/components/admin/OutreachSuppressionPanel";
import {
  adminAddOutreachSuppression,
  adminListOutreachSuppressions,
  adminReleaseOutreachSuppression,
} from "@/lib/prospectsApi";

jest.mock("@/lib/prospectsApi", () => ({
  adminAddOutreachSuppression: jest.fn(),
  adminListOutreachSuppressions: jest.fn(),
  adminReleaseOutreachSuppression: jest.fn(),
}));

const ROW = {
  id: "sup-1",
  email: "owner@example.com",
  reason: "stop_reply",
  source: "shop_reply",
  source_detail: null,
  note: "asked on the phone",
  created_by: "Desk",
  created_at: "2026-12-30T12:00:00+00:00",
  active: true,
};

let container;
let root;

const render = async () => {
  container = document.createElement("div");
  document.body.appendChild(container);
  root = createRoot(container);
  await act(async () => root.render(<OutreachSuppressionPanel token="secret" />));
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
  await act(async () => element.click());
};

const settle = async () => {
  await act(async () => { await new Promise((resolve) => setTimeout(resolve, 0)); });
};

beforeEach(() => {
  jest.clearAllMocks();
  adminListOutreachSuppressions.mockResolvedValue({ suppressions: [ROW], count: 1 });
  adminAddOutreachSuppression.mockResolvedValue({
    id: "sup-2", email: "new@example.com", already_suppressed: false,
  });
  adminReleaseOutreachSuppression.mockResolvedValue({ id: ROW.id, active: false });
});

afterEach(async () => {
  if (root) {
    await act(async () => root.unmount());
    root = null;
  }
  if (container?.parentNode) container.parentNode.removeChild(container);
  container = null;
});

test("the list loads only when opened, and releasing needs a recorded reason", async () => {
  await render();
  expect(adminListOutreachSuppressions).not.toHaveBeenCalled();

  await click('[data-testid="outreach-suppression-toggle"]');
  await settle();
  expect(adminListOutreachSuppressions).toHaveBeenCalledWith("secret");
  expect(container.textContent).toContain("owner@example.com");
  expect(container.textContent).toContain("asked on the phone");

  await setValue('[data-testid="outreach-suppression-release-note"]', "owner confirmed");
  expect(container.querySelector('[data-testid="outreach-suppression-release-note"]').value).toBe("owner confirmed");
  await click('[data-testid="outreach-suppression-release"]');

  expect(adminReleaseOutreachSuppression).toHaveBeenCalledWith("secret", "sup-1", "owner confirmed");
  expect(container.querySelectorAll('[data-testid="outreach-suppression-row"]').length).toBe(0);
  expect(container.textContent).toContain("can receive outreach again");
});

test("an operator can add an address without leaving the call list", async () => {
  await render();
  await click('[data-testid="outreach-suppression-toggle"]');
  await settle();
  await setValue('[data-testid="outreach-suppression-email"]', "New@Example.com");
  await setValue('[data-testid="outreach-suppression-note"]', "asked at the counter");
  expect(container.querySelector('[data-testid="outreach-suppression-email"]').value).toBe("New@Example.com");
  expect(container.querySelector('[data-testid="outreach-suppression-add"]').disabled).toBe(false);
  await click('[data-testid="outreach-suppression-add"]');

  expect(adminAddOutreachSuppression).toHaveBeenCalledWith("secret", {
    email: "New@Example.com",
    reason: "stop_reply",
    source: "shop_reply",
    note: "asked at the counter",
  });
  expect(container.textContent).toContain("will not receive outreach");
});
