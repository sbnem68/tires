import React, { act } from "react";
import { createRoot } from "react-dom/client";
import { Link, MemoryRouter, Route, Routes, useNavigate } from "react-router-dom";
import { ScrollManager } from "@/components/site/ScrollManager";

const Back = () => {
  const navigate = useNavigate();
  return (
    <button type="button" onClick={() => navigate(-1)} data-testid="back">
      Back
    </button>
  );
};

const click = (node) => {
  act(() => {
    node.dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true, button: 0 }));
  });
};

describe("ScrollManager", () => {
  let container;
  let root;
  let scrollTo;
  let scrollIntoView;
  let originalScrollTo;
  let originalScrollIntoView;

  beforeEach(() => {
    originalScrollTo = window.scrollTo;
    originalScrollIntoView = Element.prototype.scrollIntoView;
    scrollTo = jest.fn();
    scrollIntoView = jest.fn();
    window.scrollTo = scrollTo;
    Element.prototype.scrollIntoView = scrollIntoView;
    container = document.createElement("div");
    document.body.appendChild(container);
  });

  afterEach(() => {
    act(() => root.unmount());
    container.remove();
    window.scrollTo = originalScrollTo;
    if (originalScrollIntoView) Element.prototype.scrollIntoView = originalScrollIntoView;
    else delete Element.prototype.scrollIntoView;
    Object.defineProperty(window, "scrollY", { configurable: true, value: 0 });
  });

  const render = (entries = ["/"]) => {
    root = createRoot(container);
    act(() => {
      root.render(
        <MemoryRouter initialEntries={entries}>
          <ScrollManager />
          <Routes>
            <Route path="/" element={<div><Link to="/terms">Terms</Link></div>} />
            <Route
              path="/terms"
              element={<div><section id="shops">Partner shops</section><Back /></div>}
            />
          </Routes>
        </MemoryRouter>
      );
    });
  };

  it("starts a new destination at its top", () => {
    render();
    scrollTo.mockClear();

    click(container.querySelector("a"));

    expect(scrollTo).toHaveBeenCalledWith(0, 0);
    expect(scrollIntoView).not.toHaveBeenCalled();
  });

  it("lands on the named section and moves focus with it", () => {
    render(["/terms#shops"]);
    const section = container.querySelector("#shops");

    expect(scrollIntoView).toHaveBeenCalledTimes(1);
    expect(scrollIntoView.mock.instances[0]).toBe(section);
    expect(scrollIntoView).toHaveBeenCalledWith({ block: "start", behavior: "auto" });
    expect(section.getAttribute("tabindex")).toBe("-1");
    expect(document.activeElement).toBe(section);
  });

  it("still starts at the top of the page when the section it names does not exist", () => {
    render(["/terms#no-such-section"]);

    expect(scrollIntoView).not.toHaveBeenCalled();
    expect(scrollTo).toHaveBeenCalledWith(0, 0);
  });

  it("returns to where the reader was on Back instead of to the top", () => {
    render();
    Object.defineProperty(window, "scrollY", { configurable: true, value: 640 });
    act(() => {
      window.dispatchEvent(new Event("scroll"));
    });

    click(container.querySelector("a"));
    expect(scrollTo).toHaveBeenLastCalledWith(0, 0);

    click(container.querySelector("[data-testid='back']"));

    expect(scrollTo).toHaveBeenLastCalledWith(0, 640);
  });
});
