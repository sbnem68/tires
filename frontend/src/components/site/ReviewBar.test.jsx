import { act } from "react";
import { createRoot } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import { ReviewBar, reviewToolsOn } from "@/components/site/ReviewBar";

jest.mock("@/context/SiteContext", () => ({
  LAUNCH_STATES: ["live", "planned"],
  useSite: () => ({
    previewEnabled: true,
    previewState: null,
    setPreviewState: jest.fn(),
    findCity: () => null,
    selectedCitySlug: null,
  }),
}));

let root;
let host;

const show = (url) => {
  root = createRoot(host);
  act(() => root.render(<MemoryRouter initialEntries={[url]}><ReviewBar /></MemoryRouter>));
};

const bar = () => host.querySelector('[data-testid="staging-review-bar"]');

beforeEach(() => {
  window.sessionStorage.clear();
  host = document.createElement("div");
  document.body.appendChild(host);
});

afterEach(() => {
  act(() => root?.unmount());
  host.remove();
});

test("an ordinary visitor never sees the internal review bar", () => {
  show("/hamilton");
  expect(bar()).toBeNull();
});

test("the bar appears only when a reviewer asks for it, and stays for the tab", () => {
  show("/hamilton?review=1");
  expect(bar()).not.toBeNull();
  // The flag lives in a query string, so it is remembered rather than dropped on the next click.
  expect(reviewToolsOn("", window.sessionStorage)).toBe(true);
});

test("asking for review tools to stop turns them off again", () => {
  show("/?review=1");
  show("/?review=0");
  expect(bar()).toBeNull();
  expect(reviewToolsOn("", window.sessionStorage)).toBe(false);
});

test("a browser that denies storage still shows the bar only for the page that asked", () => {
  const denied = {
    getItem() { throw new Error("denied"); },
    setItem() { throw new Error("denied"); },
    removeItem() { throw new Error("denied"); },
  };
  expect(reviewToolsOn("?review=1", denied)).toBe(true);
  expect(reviewToolsOn("", denied)).toBe(false);
});
