import React, { act } from "react";
import { createRoot } from "react-dom/client";
import HeroShot from "@/components/site/HeroShot";
import { HERO_PHOTOS } from "@/constants/exampleTires";

/**
 * The hero photograph is the first picture a visitor meets, so this suite holds four promises: it is
 * one of Sam's real supplied photographs served from our own host, it turns so the page reads as a
 * kept-current tool rather than a brochure, a device that asks for less movement is left still, and
 * nothing in it claims stock, condition or a price.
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

const render = () => act(() => {
  root.render(<HeroShot />);
});

const byTestId = (id) => document.querySelector(`[data-testid="${id}"]`);

/** jsdom has no matchMedia; this is the one query the component asks it. */
const allowMotion = () => {
  window.matchMedia = jest.fn(() => ({
    matches: false,
    addEventListener: () => {},
    removeEventListener: () => {},
  }));
};

/** The photograph the hero is actually showing, read from the cross-fade's opacity. */
const shownPhoto = (src) => {
  const shown = Array.from(byTestId("hero-shot").querySelectorAll("img"))
    .find((img) => img.className.includes("opacity-100"));
  return Boolean(shown) && shown.getAttribute("src") === src;
};

test("the hero shows a real supplied photograph, marked as sold", () => {
  render();

  const photo = byTestId("hero-shot-photo");
  expect(photo.getAttribute("src")).toMatch(/^\/examples\/.+\.webp$/);
  expect(photo.getAttribute("alt").length).toBeGreaterThan(10);
  expect(byTestId("hero-shot").textContent).toContain("Sold");
  // The photograph on screen and the one after it, and no more. Mounting every supplied picture put
  // all of them in the first screen, so a phone fetched the whole set before it painted; the measured
  // cost of that is in AG-0223. Two frames is what the cross-fade needs.
  expect(HERO_PHOTOS.length).toBeGreaterThan(2);
  expect(byTestId("hero-shot").querySelectorAll("img")).toHaveLength(2);
});

test("nothing in the hero claims stock, condition or a price", () => {
  render();

  const text = byTestId("hero-shot").textContent.toLowerCase();
  ["in stock", "available", "for sale", "$", "new", "used", "km"].forEach((claim) => {
    expect(text).not.toContain(claim);
  });
});

test("the hero steps to its next photograph on its own clock", () => {
  allowMotion();
  jest.useFakeTimers();
  // jsdom never decodes a picture, so the preload would never report ready. This stands in for a
  // browser that already has the file, which is the path the step takes when it is working.
  window.Image = class {
    set src(value) {
      this._src = value;
      this.complete = true;
      if (this.onload) this.onload();
    }
  };
  render();

  expect(shownPhoto(HERO_PHOTOS[0].src)).toBe(true);

  act(() => { jest.advanceTimersByTime(9000); });

  expect(shownPhoto(HERO_PHOTOS[0].src)).toBe(false);
  expect(shownPhoto(HERO_PHOTOS[1].src)).toBe(true);
});

test("a device that asks for less movement is left still", () => {
  window.matchMedia = jest.fn(() => ({
    matches: true,
    addEventListener: () => {},
    removeEventListener: () => {},
  }));
  jest.useFakeTimers();
  window.Image = class {
    set src(value) {
      this._src = value;
      this.complete = true;
      if (this.onload) this.onload();
    }
  };
  render();

  act(() => { jest.advanceTimersByTime(30000); });

  expect(shownPhoto(HERO_PHOTOS[0].src)).toBe(true);
});
