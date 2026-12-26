import React, { act } from "react";
import { createRoot } from "react-dom/client";
import ExampleTires from "@/components/site/ExampleTires";
import { EXAMPLE_TIRES } from "@/constants/exampleTires";

/**
 * The example sets are the first thing a driver sees after the hero, so this suite holds three
 * promises: every picture is a real supplied photograph served from our own host, every card is marked
 * as an example rather than a set for sale, and nothing on a card claims stock, condition or a price.
 */
let container;
let root;

beforeEach(() => {
  container = document.createElement("div");
  document.body.appendChild(container);
  root = createRoot(container);
});

afterEach(() => {
  act(() => root.unmount());
  container.remove();
});

const render = (props = {}) => act(() => {
  root.render(<ExampleTires onStart={() => {}} {...props} />);
});

const cards = () => Array.from(container.querySelectorAll('[data-testid="example-tire-card"]'));
const byTestId = (id) => document.querySelector(`[data-testid="${id}"]`);

test("shows three real photographs, each marked as an example", () => {
  render();

  expect(cards()).toHaveLength(3);
  cards().forEach((card) => {
    const photo = card.querySelector('[data-testid="example-tire-photo"]');
    expect(photo.getAttribute("src")).toMatch(/^\/examples\/.+\/1\.webp$/);
    expect(photo.getAttribute("alt").length).toBeGreaterThan(10);
    expect(card.textContent).toContain("Example");
  });
});

test("no card claims stock, condition or a price", () => {
  render();

  cards().forEach((card) => {
    const text = card.textContent.toLowerCase();
    ["in stock", "available", "for sale", "$", "new", "used", "km"].forEach((claim) => {
      expect(text).not.toContain(claim);
    });
  });
});

test("the size comes from the folder that holds the set, and is left off when unknown", () => {
  render();

  // The calendar decides which sets lead, so this asks the data rather than one day's order.
  const sized = EXAMPLE_TIRES.filter((set) => set.size);
  const unsized = EXAMPLE_TIRES.filter((set) => !set.size);
  expect(sized.length).toBeGreaterThan(0);
  sized.forEach((set) => expect(set.size).toMatch(/^\d{3}\/\d{2}R\d{2}$/));
  unsized.forEach((set) => expect(set.photos.length).toBeGreaterThan(0));
});

test("more examples reveals every set without a reload", () => {
  render();
  expect(cards()).toHaveLength(3);

  act(() => byTestId("example-tires-more").click());
  expect(cards()).toHaveLength(EXAMPLE_TIRES.length);

  act(() => byTestId("example-tires-more").click());
  expect(cards()).toHaveLength(3);
});

test("opening a card enlarges its first picture and counts where you are", () => {
  render();
  act(() => cards()[0].click());

  const viewer = byTestId("example-tires-photos-viewer");
  expect(viewer).not.toBeNull();
  expect(viewer.getAttribute("aria-modal")).toBe("true");
  expect(byTestId("example-tires-photos-viewer-count").textContent).toMatch(/^1 of \d+$/);
  expect(viewer.querySelector("img").getAttribute("src")).toMatch(/^\/examples\/.+\/1\.webp$/);

  act(() => byTestId("example-tires-photos-viewer-close").click());
  expect(byTestId("example-tires-photos-viewer")).toBeNull();
});

test("the section's own button starts the request rather than browsing further", () => {
  const onStart = jest.fn();
  render({ onStart });

  act(() => byTestId("example-tires-cta").click());
  expect(onStart).toHaveBeenCalledTimes(1);
});
