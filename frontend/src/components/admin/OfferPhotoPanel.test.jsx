import React, { act } from "react";
import { createRoot } from "react-dom/client";
import * as api from "@/lib/offersApi";
import OfferPhotoPanel from "@/components/admin/OfferPhotoPanel";

/**
 * The operator's side of the pictures. What matters here: the count against the 3–11 the shops are
 * asked for, a prompt (not a block) below the minimum, the order actually being saved, and removal.
 */
jest.mock("@/lib/offersApi", () => ({
  adminListOfferPhotos: jest.fn(),
  adminUploadOfferPhoto: jest.fn(),
  adminDeleteOfferPhoto: jest.fn(),
  adminOrderOfferPhotos: jest.fn(),
}));

const photos = (count) => Array.from({ length: count }, (_, i) => ({
  id: `p${i + 1}`, url: `/api/public/offers/o1/photos/p${i + 1}`, width: 1600, height: 1200, caption: null,
}));
const coverage = (count) => ({
  count, minimum: 3, maximum: 11, needs_more: count < 3, remaining: Math.max(0, 11 - count),
});

let container;
let root;

beforeEach(() => {
  jest.clearAllMocks();
  api.adminListOfferPhotos.mockResolvedValue({ photos: photos(2), coverage: coverage(2) });
  api.adminDeleteOfferPhoto.mockResolvedValue({ removed: true });
  api.adminOrderOfferPhotos.mockResolvedValue({ photos: [] });
  container = document.createElement("div");
  document.body.appendChild(container);
  root = createRoot(container);
});

afterEach(() => { act(() => root.unmount()); container.remove(); });

const render = async () => {
  await act(async () => {
    root.render(<OfferPhotoPanel token="t" offerId="o1" />);
  });
  await act(async () => {});
};
const id = (testId) => container.querySelector(`[data-testid="${testId}"]`);
const all = (testId) => Array.from(container.querySelectorAll(`[data-testid="${testId}"]`));

test("lists the pictures and counts them against the 3 to 11 the shops are asked for", async () => {
  await render();
  expect(all("admin-photo")).toHaveLength(2);
  expect(id("admin-photo-coverage").textContent).toBe("2 of 3–11");
  expect(id("admin-photos-needs-more")).not.toBeNull();
});

test("a full set of pictures is not prompted for more", async () => {
  api.adminListOfferPhotos.mockResolvedValue({ photos: photos(3), coverage: coverage(3) });
  await render();
  expect(id("admin-photos-needs-more")).toBeNull();
  expect(id("admin-photo-coverage").textContent).toBe("3 of 3–11");
});

test("the maximum is enforced in the interface too", async () => {
  api.adminListOfferPhotos.mockResolvedValue({ photos: photos(11), coverage: coverage(11) });
  await render();
  expect(id("admin-photos-full")).not.toBeNull();
  expect(id("admin-photo-file").disabled).toBe(true);
});

test("moving a picture earlier saves the whole order with it swapped", async () => {
  await render();
  await act(async () => { all("admin-photo-later")[0].click(); });
  expect(api.adminOrderOfferPhotos).toHaveBeenCalledWith("t", "o1", ["p2", "p1"]);
});

test("the first picture cannot move earlier and the last cannot move later", async () => {
  await render();
  expect(all("admin-photo-earlier")[0].disabled).toBe(true);
  expect(all("admin-photo-later")[1].disabled).toBe(true);
});

test("removing a picture deletes just that one and reloads", async () => {
  await render();
  await act(async () => { all("admin-photo-remove")[1].click(); });
  expect(api.adminDeleteOfferPhoto).toHaveBeenCalledWith("t", "o1", "p2");
  expect(api.adminListOfferPhotos).toHaveBeenCalledTimes(2);
});

test("an offer with no pictures says so and still offers the control", async () => {
  api.adminListOfferPhotos.mockResolvedValue({ photos: [], coverage: coverage(0) });
  await render();
  expect(id("admin-photos-empty")).not.toBeNull();
  expect(all("admin-photo")).toHaveLength(0);
});

test("no token means no request is made", async () => {
  await act(async () => { root.render(<OfferPhotoPanel token="" offerId="o1" />); });
  expect(api.adminListOfferPhotos).not.toHaveBeenCalled();
});

test("a refused token is reported rather than swallowed", async () => {
  api.adminListOfferPhotos.mockRejectedValue({ response: { status: 401 } });
  await render();
  expect(id("admin-photos-error").textContent).toBe("Admin token rejected.");
});

test("shows 4-angle review checklist, 1-tap angle presets, and enlarges a picture for signage review", async () => {
  api.adminListOfferPhotos.mockResolvedValue({
    photos: [
      { id: "p1", url: "/api/public/offers/o1/photos/p1", width: 1600, height: 1200, caption: "Full set" },
      { id: "p2", url: "/api/public/offers/o1/photos/p2", width: 1600, height: 1200, caption: "Tread depth" },
    ],
    coverage: coverage(2),
  });
  await render();
  expect(id("admin-photo-angles").textContent).toContain("✓ Full set");
  expect(id("admin-photo-angles").textContent).toContain("✓ Tread depth");
  expect(all("admin-photo-caption-badge")[0].textContent).toBe("Full set");

  await act(async () => { id("admin-photo-preset-sidewall").click(); });
  expect(id("admin-photo-caption").value).toBe("Sidewall size");

  await act(async () => { all("admin-photo-inspect")[0].click(); });
  const viewer = document.querySelector('[data-testid="admin-photos-viewer"]');
  expect(viewer).not.toBeNull();
  expect(document.querySelector('[data-testid="admin-photos-viewer-label"]').textContent).toBe("Full set");
  await act(async () => { document.querySelector('[data-testid="admin-photos-viewer-close"]').click(); });
  expect(document.querySelector('[data-testid="admin-photos-viewer"]')).toBeNull();
});
