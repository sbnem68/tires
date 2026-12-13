import React from "react";
import { act } from "react";
import { createRoot } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import { HowItWorks } from "./Sections";

global.IS_REACT_ACT_ENVIRONMENT = true;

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

const render = (entry = "/") => {
  act(() => {
    root.render(
      <MemoryRouter initialEntries={[entry]}>
        <HowItWorks />
      </MemoryRouter>
    );
  });
};

test("the first step carries the action into the request flow", () => {
  render();

  const step = container.querySelector('[data-testid="how-it-works-step-1"]');
  const link = step.querySelector('[data-testid="how-it-works-find-tire"]');

  expect(link).not.toBeNull();
  expect(link.getAttribute("href")).toBe("/tire-match");
  expect(link.textContent).toContain("Find my tire");
  // The explanation is still there; the button is in addition to it, not instead of it.
  expect(step.textContent).toContain("Tell us your vehicle and tire needs");
});

test("the later steps stay explanations, not competing actions", () => {
  render();

  for (const index of [2, 3, 4]) {
    const step = container.querySelector(`[data-testid="how-it-works-step-${index}"]`);
    expect(step.querySelector('[data-testid="how-it-works-find-tire"]')).toBeNull();
  }
});

test("the city a driver was looking at is carried into the request", () => {
  render("/hamilton?city=hamilton");

  const link = container.querySelector('[data-testid="how-it-works-find-tire"]');
  expect(link.getAttribute("href")).toBe("/tire-match?city=hamilton");
});
