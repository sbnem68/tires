import React, { act } from "react";
import { createRoot } from "react-dom/client";
import { InterestDialog } from "@/components/site/InterestDialog";
import { submitInterest } from "@/lib/interestApi";

jest.mock("@/lib/interestApi", () => ({
  submitInterest: jest.fn(),
  problemsFrom: jest.requireActual("@/lib/interestApi").problemsFrom,
}));

const mockCloseInterest = jest.fn();
const mockOpenSelector = jest.fn();

jest.mock("@/context/SiteContext", () => ({
  useSite: () => ({
    interestCity: { slug: "hamilton", name: "Hamilton", default_locale: "en-CA" },
    closeInterest: mockCloseInterest,
    openSelector: mockOpenSelector,
  }),
}));

let container;
let root;
// Radix renders dialog content into a portal on document.body, so queries go there.
const view = () => document.body;

const render = async () => {
  container = document.createElement("div");
  document.body.appendChild(container);
  root = createRoot(container);
  await act(async () => {
    root.render(<InterestDialog />);
  });
};

const setValue = async (selector, value) => {
  const element = view().querySelector(selector);
  const setter = Object.getOwnPropertyDescriptor(element.constructor.prototype, "value")?.set;
  await act(async () => {
    if (setter) setter.call(element, value);
    else element.value = value;
    element.dispatchEvent(new Event("input", { bubbles: true }));
    element.dispatchEvent(new Event("change", { bubbles: true }));
  });
};

const click = async (selector) => {
  const element = view().querySelector(selector);
  if (!element) throw new Error(`Missing element: ${selector}`);
  await act(async () => element.click());
};

beforeEach(() => {
  jest.clearAllMocks();
});

afterEach(async () => {
  if (root) {
    await act(async () => root.unmount());
    root = null;
  }
  if (container?.parentNode) container.parentNode.removeChild(container);
  container = null;
  document.body.innerHTML = "";
});

test("the dialog explains what interest is not, and asks for an email and consent", async () => {
  await render();
  const text = view().querySelector('[data-testid="interest-dialog"]').textContent;
  expect(text).toContain("It is not a quote request.");
  expect(text).toContain("No shop is contacted.");
  expect(view().querySelector('[data-testid="interest-form"]')).not.toBeNull();
  expect(view().querySelector('[data-testid="interest-submit"]').disabled).toBe(true);
  // No error is thrown at the driver before they type.
  expect(view().querySelectorAll('[data-testid="interest-field-error"]').length).toBe(0);
});

test("an email and consent are enough to submit, with no phone required", async () => {
  submitInterest.mockResolvedValue({
    confirmation: { city: "Hamilton", message: "Thanks. We will let you know when tire match opens in Hamilton.\n\nThat is the only thing we will send you." },
    duplicate: false,
  });
  await render();
  await setValue('[data-testid="interest-email"]', "dana@example.com");
  expect(view().querySelector('[data-testid="interest-submit"]').disabled).toBe(true); // consent missing
  await click('[data-testid="interest-consent"]');
  expect(view().querySelector('[data-testid="interest-submit"]').disabled).toBe(false);

  await click('[data-testid="interest-submit"]');
  expect(submitInterest).toHaveBeenCalledTimes(1);
  expect(submitInterest.mock.calls[0][0]).toEqual(expect.objectContaining({
    city: "hamilton",
    email: "dana@example.com",
    phone: null,
    consent: true,
    locale: "en-CA",
  }));
  expect(view().querySelector('[data-testid="interest-sent"]')).not.toBeNull();
  expect(view().querySelector('[data-testid="interest-sent-message"]').textContent).toContain("Hamilton");
});

test("a bad email is refused before it reaches the network", async () => {
  await render();
  await setValue('[data-testid="interest-email"]', "dana@example");
  expect(view().querySelector('[data-testid="interest-field-error"]').textContent).toContain("does not look right");
  expect(view().querySelector('[data-testid="interest-submit"]').disabled).toBe(true);
  expect(submitInterest).not.toHaveBeenCalled();
});

test("a rejected submission shows the server's own message", async () => {
  submitInterest.mockRejectedValue({
    response: { status: 422, data: { detail: { problems: [{ field: "city", message: "Tire match is already open in Hamilton. Start a request instead." }] } } },
  });
  await render();
  await setValue('[data-testid="interest-email"]', "dana@example.com");
  await click('[data-testid="interest-consent"]');
  await click('[data-testid="interest-submit"]');

  // A city-level problem is not tied to an input, so it is shown as a message, not silently dropped.
  expect(view().querySelector('[data-testid="interest-error"]').textContent).toContain("Start a request instead");
  expect(view().querySelector('[data-testid="interest-sent"]')).toBeNull();
});

test("a network failure says so without losing the driver's email", async () => {
  submitInterest.mockRejectedValue(new Error("offline"));
  await render();
  await setValue('[data-testid="interest-email"]', "dana@example.com");
  await click('[data-testid="interest-consent"]');
  await click('[data-testid="interest-submit"]');

  expect(view().querySelector('[data-testid="interest-error"]')).not.toBeNull();
  expect(view().querySelector('[data-testid="interest-email"]').value).toBe("dana@example.com");
});
