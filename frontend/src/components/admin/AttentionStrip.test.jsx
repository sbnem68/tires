import React, { act } from "react";
import { createRoot } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import AttentionStrip from "@/components/admin/AttentionStrip";
import { TONE_PILL, TONE_PILL_SELECTED } from "@/components/admin/StatusPill";

const render = async (props) => {
  const container = document.createElement("div");
  document.body.appendChild(container);
  const root = createRoot(container);
  await act(async () => {
    root.render(<MemoryRouter><AttentionStrip {...props} /></MemoryRouter>);
  });
  return container;
};

const click = async (node) => {
  await act(async () => { node.dispatchEvent(new MouseEvent("click", { bubbles: true })); });
};

test("a clean day draws nothing at all", async () => {
  const c = await render({
    items: [
      { key: "stale", value: 0, label: "prices need confirm", tone: "attention" },
      { key: "draft", value: 0, label: "draft to publish", tone: "attention" },
    ],
  });
  expect(c.querySelector('[data-testid="attention-strip"]')).toBeNull();
});

test("each item reads as its count and its label", async () => {
  const c = await render({
    items: [
      { key: "stale", value: 2, label: "prices need confirm", tone: "attention", testId: "x-stale" },
      { key: "draft", value: 1, label: "draft to publish", tone: "attention", testId: "x-draft" },
    ],
  });
  expect(c.querySelector('[data-testid="x-stale"]').textContent).toBe("2 prices need confirm");
  expect(c.querySelector('[data-testid="x-draft"]').textContent).toBe("1 draft to publish");
});

test("an item with nowhere to go is a read-only chip, not a dead button", async () => {
  const c = await render({
    items: [{ key: "stale", value: 3, label: "prices need confirm", tone: "attention", testId: "x-stale" }],
  });
  expect(c.querySelector("button")).toBeNull();
  expect(c.querySelector("a")).toBeNull();
});

test("pressing a filter pill calls back, and it reports itself unpressed until selected", async () => {
  const onSelect = jest.fn();
  const c = await render({
    items: [{ key: "stale", value: 3, label: "prices need confirm", tone: "attention", onSelect, testId: "x-stale" }],
  });
  const button = c.querySelector('[data-testid="x-stale"]');
  expect(button.getAttribute("aria-pressed")).toBe("false");
  expect(button.className).toContain(TONE_PILL.attention);
  await click(button);
  expect(onSelect).toHaveBeenCalledTimes(1);
});

test("a selected pill looks pressed, so the table never narrows without saying why", async () => {
  const c = await render({
    items: [{
      key: "stale", value: 3, label: "prices need confirm", tone: "attention",
      onSelect: () => {}, selected: true, testId: "x-stale",
    }],
  });
  const button = c.querySelector('[data-testid="x-stale"]');
  expect(button.getAttribute("aria-pressed")).toBe("true");
  expect(button.className).toContain(TONE_PILL_SELECTED.attention);
  expect(button.className).not.toContain(TONE_PILL.attention);
});

test("a route item is a link and stays unpressed, because it navigates instead of filtering", async () => {
  const c = await render({
    items: [{ key: "desk", value: 4, label: "leads waiting", tone: "danger", to: "/admin/desk", selected: true, testId: "x-desk" }],
  });
  const link = c.querySelector('[data-testid="x-desk"]');
  expect(link.getAttribute("href")).toBe("/admin/desk");
  expect(link.getAttribute("aria-pressed")).toBeNull();
  expect(link.className).toContain(TONE_PILL.danger);
});
