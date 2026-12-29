import React, { act } from "react";
import { createRoot } from "react-dom/client";
import OfferPhotos from "@/components/site/OfferPhotos";

/**
 * The pictures are the part of an offer a driver can judge, so this component has to: show every
 * picture the shop sent, say how many there are, enlarge one on request, and stay silent when a shop
 * has sent none.
 */
const photos = (count) => Array.from({ length: count }, (_, index) => ({
  id: `p${index + 1}`,
  url: `/api/public/offers/o1/photos/p${index + 1}`,
  width: 1600,
  height: 1200,
  caption: null,
}));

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

const render = (props) => act(() => {
  root.render(<OfferPhotos alt="Kumho Set of 4 at Demo Hamilton Tire South" {...props} />);
});

// The enlarged picture is portalled to the body so a card's own layout cannot trap it, so the
// viewer is looked up on the document rather than inside the container.
const byTestId = (id) => document.querySelector(`[data-testid="${id}"]`);

test("shows every picture the shop sent and says how many there are", () => {
  render({ photos: photos(4) });
  expect(byTestId("offer-photos-strip").querySelectorAll('[data-testid="offer-photos-thumb"]')).toHaveLength(4);
  expect(byTestId("offer-photos-count").textContent).toContain("4 pictures from the shop");
  expect(byTestId("offer-photos-strip").querySelector("img").getAttribute("src")).toBe("/api/public/offers/o1/photos/p1");
});

test("a shop that has sent no pictures gets no strip rather than a placeholder", () => {
  render({ photos: [] });
  expect(byTestId("offer-photos")).toBeNull();
  render({ photos: undefined });
  expect(byTestId("offer-photos")).toBeNull();
});

test("opening one picture enlarges it and counts where you are", () => {
  render({ photos: photos(3) });
  act(() => byTestId("offer-photos-thumb").click());
  const viewer = byTestId("offer-photos-viewer");
  expect(viewer).not.toBeNull();
  expect(viewer.getAttribute("aria-modal")).toBe("true");
  expect(byTestId("offer-photos-viewer-count").textContent).toBe("1 of 3");
  expect(viewer.querySelector("img").getAttribute("src")).toBe("/api/public/offers/o1/photos/p1");
});

test("stepping forward and back moves through the pictures and stops at the ends", () => {
  render({ photos: photos(2) });
  act(() => byTestId("offer-photos-thumb").click());
  expect(byTestId("offer-photos-viewer-prev").disabled).toBe(true);
  act(() => byTestId("offer-photos-viewer-next").click());
  expect(byTestId("offer-photos-viewer-count").textContent).toBe("2 of 2");
  expect(byTestId("offer-photos-viewer-next").disabled).toBe(true);
  act(() => byTestId("offer-photos-viewer-prev").click());
  expect(byTestId("offer-photos-viewer-count").textContent).toBe("1 of 2");
});

test("escape closes the enlarged picture and the strip is still there", () => {
  render({ photos: photos(3) });
  act(() => byTestId("offer-photos-thumb").click());
  act(() => {
    document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
  });
  expect(byTestId("offer-photos-viewer")).toBeNull();
  expect(byTestId("offer-photos-strip").querySelectorAll('[data-testid="offer-photos-thumb"]')).toHaveLength(3);
});

test("the close button closes it too", () => {
  render({ photos: photos(1) });
  act(() => byTestId("offer-photos-thumb").click());
  act(() => byTestId("offer-photos-viewer-close").click());
  expect(byTestId("offer-photos-viewer")).toBeNull();
});

test("every picture carries the offer and its place in the set as its description", () => {
  render({ photos: photos(2) });
  const images = Array.from(byTestId("offer-photos-strip").querySelectorAll("img"));
  expect(images[1].getAttribute("alt")).toBe(
    "Kumho Set of 4 at Demo Hamilton Tire South — picture 2 of 2",
  );
});

test("shows a known bay-angle label so a driver can see what the picture proves", () => {
  render({ photos: [{ ...photos(1)[0], caption: "Tread depth" }] });
  const badge = byTestId("offer-photos-angle");
  expect(badge).not.toBeNull();
  expect(badge.textContent).toBe("Tread depth");
});

test("never shows a caption that is not one of the known angles", () => {
  render({ photos: [{ ...photos(1)[0], caption: "Joe's Tire Hamilton side door" }] });
  expect(byTestId("offer-photos-angle")).toBeNull();
  act(() => byTestId("offer-photos-thumb").click());
  expect(byTestId("offer-photos-viewer-label")).toBeNull();
});

test("enlarged viewer also shows a known bay-angle label", () => {
  render({ photos: [{ ...photos(1)[0], caption: "Sidewall size" }] });
  act(() => byTestId("offer-photos-thumb").click());
  expect(byTestId("offer-photos-viewer-label")?.textContent).toBe("Sidewall size");
});
