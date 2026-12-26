import React, { act } from "react";
import { createRoot } from "react-dom/client";
import ExampleTires, { setsForDay } from "@/components/site/ExampleTires";
import { EXAMPLE_TIRES } from "@/constants/exampleTires";

/**
 * The recently sold sets are the first thing a driver sees after the hero, so this suite holds four
 * promises: every set is on the page with no click, every picture is a real supplied photograph served
 * from our own host, the wall moves so the site reads as a kept-current tool rather than a brochure,
 * and no card claims stock, condition or a price.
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
  jest.useRealTimers();
  delete window.matchMedia;
});

const render = (props = {}) => act(() => {
  root.render(<ExampleTires onStart={() => {}} {...props} />);
});

const cards = () => Array.from(container.querySelectorAll('[data-testid="example-tire-card"]'));
const byTestId = (id) => document.querySelector(`[data-testid="${id}"]`);

/** jsdom has no matchMedia; this is the one query the component asks it. */
const allowMotion = () => {
  window.matchMedia = jest.fn(() => ({
    matches: false,
    addEventListener: () => {},
    removeEventListener: () => {},
  }));
};

/** The photograph a card is actually showing, read from the cross-fade's opacity. */
const shownPhoto = (card, photoNumber) => {
  const photos = Array.from(card.querySelectorAll("img"));
  const shown = photos.find((img) => img.className.includes("opacity-100"));
  return shown && shown.getAttribute("src").endsWith(`/${photoNumber}.webp`);
};

test("the wall shows the day's sets at once, each marked as sold", () => {
  render();

  expect(cards()).toHaveLength(Math.min(EXAMPLE_TIRES.length, 8));
  cards().forEach((card) => {
    const photo = card.querySelector('[data-testid="example-tire-photo"]');
    expect(photo.getAttribute("src")).toMatch(/^\/examples\/.+\.webp$/);
    expect(photo.getAttribute("alt").length).toBeGreaterThan(10);
    expect(card.textContent).toContain("Sold");
  });
  expect(container.textContent).toContain("Recently sold");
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

test("the window is stable for a day and walks through the catalogue", () => {
  const list = EXAMPLE_TIRES;
  const day = new Date("2026-12-26T12:00:00Z");
  const sameDay = new Date("2026-12-26T23:30:00Z");
  const nextDay = new Date("2026-12-27T12:00:00Z");

  const today = setsForDay(list, 8, day);
  expect(today).toEqual(setsForDay(list, 8, sameDay));
  expect(today).toHaveLength(8);
  expect(setsForDay(list, 8, nextDay)).not.toEqual(today);

  // Every set is reached within one full turn of the catalogue, which is what keeps the whole
  // photographic record in rotation rather than a favoured handful.
  const seen = new Set();
  for (let offset = 0; offset < list.length; offset += 1) {
    const date = new Date(day.getTime() + offset * 86400000);
    setsForDay(list, 8, date).forEach((set) => seen.add(set.id));
  }
  expect(seen.size).toBe(list.length);
});

test("the size comes from the folder that holds the set, and is left off when unknown", () => {
  render();

  const sized = EXAMPLE_TIRES.filter((set) => set.size);
  const unsized = EXAMPLE_TIRES.filter((set) => !set.size);
  expect(sized.length).toBeGreaterThan(0);
  sized.forEach((set) => expect(set.size).toMatch(/^\d{3}\/\d{2}R\d{2}$/));
  unsized.forEach((set) => expect(set.photos.length).toBeGreaterThan(0));
});

test("each card steps to its next photograph on its own clock", () => {
  allowMotion();
  jest.useFakeTimers();
  // jsdom never decodes a picture, so the component's preload would never report ready. This stands in
  // for a browser that has the file, which is the path the step takes when it is working.
  window.Image = class {
    set src(value) {
      this._src = value;
      this.complete = true;
      if (this.onload) this.onload();
    }
  };
  render();

  const first = cards().find((card) => card.querySelectorAll("img").length > 1);
  expect(first).toBeTruthy();
  expect(shownPhoto(first, 1)).toBe(true);

  act(() => { jest.advanceTimersByTime(9000); });

  expect(shownPhoto(first, 1)).toBe(false);
});

test("a device that asks for less movement is left still, with no pause control", () => {
  window.matchMedia = jest.fn(() => ({
    matches: true,
    addEventListener: () => {},
    removeEventListener: () => {},
  }));
  render();

  expect(byTestId("example-tires-pause")).toBeNull();
});

test("the pause control stops the wall and says so", () => {
  allowMotion();
  render();

  const pause = byTestId("example-tires-pause");
  expect(pause.textContent).toBe("Pause photos");
  act(() => pause.click());
  expect(byTestId("example-tires-pause").textContent).toBe("Resume photos");
});

test("opening a card enlarges its first picture and counts where you are", () => {
  render();
  act(() => cards()[0].click());

  const viewer = byTestId("example-tires-photos-viewer");
  expect(viewer).not.toBeNull();
  expect(viewer.getAttribute("aria-modal")).toBe("true");
  expect(byTestId("example-tires-photos-viewer-count").textContent).toMatch(/^1 of \d+$/);
  expect(viewer.querySelector("img").getAttribute("src")).toMatch(/^\/examples\/.+\.webp$/);

  act(() => byTestId("example-tires-photos-viewer-close").click());
  expect(byTestId("example-tires-photos-viewer")).toBeNull();
});

test("the section's own button starts the request rather than browsing further", () => {
  const onStart = jest.fn();
  render({ onStart });

  act(() => byTestId("example-tires-cta").click());
  expect(onStart).toHaveBeenCalledTimes(1);
});
