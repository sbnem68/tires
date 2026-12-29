import React, { act } from "react";
import { createRoot } from "react-dom/client";
import StatusPill, { TONE_PILL, statusTone } from "@/components/admin/StatusPill";

const render = async (props) => {
  const container = document.createElement("div");
  document.body.appendChild(container);
  const root = createRoot(container);
  await act(async () => { root.render(<StatusPill {...props} />); });
  return container;
};

test("every lead and offer state lands on the tone an operator reads it as", () => {
  // Lead states (backend/models.py LEAD_STATUSES).
  expect(statusTone("new")).toBe("attention");
  expect(statusTone("matched")).toBe("attention");
  expect(statusTone("quoted")).toBe("attention");
  expect(statusTone("booked")).toBe("good");
  expect(statusTone("completed")).toBe("good");
  expect(statusTone("lost")).toBe("danger");
  expect(statusTone("needs_operator_review")).toBe("danger");
  // Offer states (OFFER_STATUSES). "inactive" is parked, not failing.
  expect(statusTone("active")).toBe("good");
  expect(statusTone("draft")).toBe("attention");
  expect(statusTone("inactive")).toBe("neutral");
});

test("a status nobody has mapped yet falls back to neutral rather than a guessed colour", () => {
  expect(statusTone("superseded")).toBe("neutral");
  expect(statusTone(undefined)).toBe("neutral");
});

test("the label is what the operator reads, while the raw status still decides the tone", async () => {
  const c = await render({ status: "inactive", label: "paused" });
  expect(c.textContent).toBe("paused");
  // "inactive" is neutral, so a paused offer never masquerades as something that needs attention.
  expect(c.firstChild.className).toContain(TONE_PILL.neutral);
});

test("the pill carries a dot as well as colour, so status is never colour alone", async () => {
  const c = await render({ status: "lost" });
  const dot = c.querySelector('[aria-hidden="true"]');
  expect(dot).not.toBeNull();
  expect(c.textContent).toBe("lost");
});
