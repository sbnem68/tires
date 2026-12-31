import { focusQuietly, landAt, prefersReducedMotion } from "@/lib/landing";

describe("landing", () => {
  let element;

  beforeEach(() => {
    element = document.createElement("section");
    document.body.appendChild(element);
  });

  afterEach(() => {
    element.remove();
    delete window.matchMedia;
  });

  it("puts a block's top edge at the top of the readable viewport", () => {
    element.scrollIntoView = jest.fn();

    expect(landAt(element)).toBe(true);
    expect(element.scrollIntoView).toHaveBeenCalledWith({ block: "start", behavior: "auto" });
  });

  it("animates only when asked and when the reader has not asked for less motion", () => {
    element.scrollIntoView = jest.fn();
    window.matchMedia = jest.fn(() => ({ matches: false }));

    landAt(element, { smooth: true });
    expect(element.scrollIntoView).toHaveBeenLastCalledWith({ block: "start", behavior: "smooth" });

    window.matchMedia = jest.fn(() => ({ matches: true }));
    landAt(element, { smooth: true });
    expect(element.scrollIntoView).toHaveBeenLastCalledWith({ block: "start", behavior: "auto" });
    expect(prefersReducedMotion()).toBe(true);
  });

  it("reports that it could not land rather than throwing when there is nothing to land on", () => {
    expect(landAt(null)).toBe(false);
    expect(landAt(document.createElement("div"))).toBe(false);
  });

  it("moves focus without asking the browser to scroll again", () => {
    const focus = jest.fn();
    element.focus = focus;

    expect(focusQuietly(element)).toBe(true);
    expect(element.getAttribute("tabindex")).toBe("-1");
    expect(focus).toHaveBeenCalledWith({ preventScroll: true });
  });

  it("keeps a target's own tabindex instead of overwriting it", () => {
    element.setAttribute("tabindex", "0");
    element.focus = jest.fn();

    focusQuietly(element);
    expect(element.getAttribute("tabindex")).toBe("0");
  });

  it("does nothing when handed nothing", () => {
    expect(focusQuietly(null)).toBe(false);
  });
});
