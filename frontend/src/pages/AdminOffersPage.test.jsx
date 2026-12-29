import { act } from "react";
import { createRoot } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import AdminOffersPage, { summarise } from "@/pages/AdminOffersPage";

const signIn = (token = "secret") =>
  window.sessionStorage.setItem(
    "t4t.admin.session",
    JSON.stringify({ token, name: "Test Operator", role: "operator", email: "" })
  );

jest.mock("@/lib/offersApi", () => ({
  adminListOffers: jest.fn(),
  adminImportCsv: jest.fn(),
  adminPublishOffer: jest.fn(),
  adminPauseOffer: jest.fn(),
}));
// The photo panel fetches for itself; the table's job is only to mount it for the open row.
jest.mock("@/components/admin/OfferPhotoPanel", () => ({ offerId }) => (
  <div data-testid="photo-panel-stub">{offerId}</div>
));

const { adminListOffers, adminPublishOffer } = require("@/lib/offersApi");

const offer = (over) => ({
  id: "o1", shop: "Alpha Tire", city: "Hamilton", status: "active", package_type: "set_of_4",
  tire_sizes: ["205/55R16"], brand: "Goodyear", brand_tier: "premium", condition: "new",
  price_all_in_cents: 80000, valid_until: "2027-01-31", updated_at: "2026-12-10",
  photos: { count: 4 }, why_not_public: [], ...over,
});
const OFFERS = [
  offer({ id: "o1" }),
  offer({ id: "o2", shop: "Beta Tires", status: "draft", price_all_in_cents: 60000, photos: { count: 0 }, updated_at: "2026-12-11", why_not_public: ["It is a draft."] }),
  offer({ id: "o3", shop: "Beta Tires", status: "inactive", price_all_in_cents: 70000, photos: { count: 0 }, updated_at: "2026-12-09" }),
];

let container;
let root;
beforeEach(() => {
  signIn();
  adminListOffers.mockResolvedValue(OFFERS);
  adminPublishOffer.mockResolvedValue({});
  container = document.createElement("div");
  document.body.appendChild(container);
  root = createRoot(container);
});
afterEach(() => {
  act(() => root.unmount());
  container.remove();
  window.sessionStorage.clear();
  jest.clearAllMocks();
});
const render = async () => {
  await act(async () => {
    root.render(<MemoryRouter initialEntries={["/admin/offers"]}><AdminOffersPage /></MemoryRouter>);
  });
};
const q = (id) => container.querySelector(`[data-testid="${id}"]`);
const all = (id) => [...container.querySelectorAll(`[data-testid="${id}"]`)];
const click = async (el) => { await act(async () => { el.click(); }); };
const setValue = async (el, value) => {
  await act(async () => {
    Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, "value").set.call(el, value);
    el.dispatchEvent(new Event("input", { bubbles: true }));
  });
};
const choose = async (el, value) => {
  await act(async () => {
    const setter = Object.getOwnPropertyDescriptor(window.HTMLSelectElement.prototype, "value").set;
    setter.call(el, value);
    el.dispatchEvent(new Event("change", { bubbles: true }));
  });
};

test("the catalogue loads on its own and shows one line per offer", async () => {
  await render();
  expect(adminListOffers).toHaveBeenCalledWith("secret");
  expect(all("admin-offer")).toHaveLength(3);
  expect(q("admin-offer-count").textContent).toBe("3 of 3 offers");
});

test("the summary counts live, draft, paused and offers with no photo", async () => {
  await render();
  expect(q("admin-count-live").textContent).toContain("1");
  expect(q("admin-count-draft").textContent).toContain("1");
  expect(q("admin-count-paused").textContent).toContain("1");
  expect(q("admin-count-nophoto").textContent).toContain("2");
  expect(summarise([])).toEqual({ live: 0, draft: 0, paused: 0, noPhoto: 0 });
});

test("filtering narrows the rows but never the summary", async () => {
  await render();
  await click(q("admin-count-draft"));
  expect(all("admin-offer")).toHaveLength(1);
  expect(q("admin-offer-count").textContent).toBe("1 of 3 offers");
  expect(q("admin-count-live").textContent).toContain("1");
  await click(q("admin-clear-filters"));
  await choose(q("admin-shop-filter"), "Beta Tires");
  expect(all("admin-offer")).toHaveLength(2);
});

test("a column sorts both ways", async () => {
  await render();
  await click(q("admin-view-flat"));
  const prices = () => all("admin-offer").map((r) => r.querySelector(".t4t-price").textContent);
  await click(q("admin-sort-price"));
  expect(prices()).toEqual(["$600", "$700", "$800"]);
  await click(q("admin-sort-price"));
  expect(prices()).toEqual(["$800", "$700", "$600"]);
});

test("photos and controls open under one row at a time", async () => {
  await render();
  expect(q("photo-panel-stub")).toBeNull();
  await click(all("admin-offer-toggle")[0]);
  expect(all("photo-panel-stub")).toHaveLength(1);
  await click(all("admin-offer-toggle")[1]);
  expect(all("photo-panel-stub")).toHaveLength(1);
});

test("a draft can be published from its expanded row, and the list reloads", async () => {
  await render();
  const draftToggle = all("admin-offer").find((r) => r.textContent.includes("draft")).querySelector('[data-testid="admin-offer-toggle"]');
  await click(draftToggle);
  expect(q("admin-why-not-public").textContent).toContain("It is a draft.");
  await click(q("admin-publish"));
  expect(adminPublishOffer).toHaveBeenCalledWith("secret", "o2");
  expect(adminListOffers).toHaveBeenCalledTimes(2);
});

test("the CSV import is closed until asked for", async () => {
  await render();
  expect(q("admin-import-panel").hasAttribute("open")).toBe(false);
});

test("an empty catalogue says so", async () => {
  adminListOffers.mockResolvedValue([]);
  await render();
  expect(q("admin-offers-empty")).not.toBeNull();
  expect(q("admin-offer-table")).toBeNull();
});

test("offers are grouped by shop, with the shop that needs work first", async () => {
  await render();
  const groups = all("admin-shop-group");
  expect(groups).toHaveLength(2);
  expect(groups[0].textContent).toContain("Beta Tires");
  expect(groups[0].textContent).toContain("1 draft");
  expect(groups[0].textContent).toContain("2 no photo");
  expect(groups[1].textContent).toContain("Alpha Tire");
  await choose(q("admin-shop-order"), "name");
  expect(all("admin-shop-group")[0].textContent).toContain("Alpha Tire");
});

test("a shop can be collapsed and expanded, singly or all at once", async () => {
  await render();
  await click(all("admin-shop-toggle")[0]);
  expect(all("admin-offer")).toHaveLength(1);
  await click(q("admin-expand-all"));
  expect(all("admin-offer")).toHaveLength(3);
  await click(q("admin-collapse-all"));
  expect(all("admin-offer")).toHaveLength(0);
  expect(all("admin-shop-group")).toHaveLength(2);
});

test("search narrows by shop, city, brand or size, and filters can be cleared in one press", async () => {
  await render();
  expect(q("admin-clear-filters")).toBeNull();
  await setValue(q("admin-search"), "beta");
  expect(all("admin-offer")).toHaveLength(2);
  expect(all("admin-shop-group")).toHaveLength(1);
  await click(q("admin-clear-filters"));
  expect(all("admin-offer")).toHaveLength(3);
  expect(q("admin-search").value).toBe("");
});

test("the summary cards double as filters", async () => {
  await render();
  await click(q("admin-count-nophoto"));
  expect(all("admin-offer")).toHaveLength(2);
  await click(q("admin-count-nophoto"));
  expect(all("admin-offer")).toHaveLength(3);
});

test("publishing an offer shows a calm confirmation status and renders readable package labels", async () => {
  await render();
  const draftRow = all("admin-offer").find((r) => r.textContent.includes("draft"));
  expect(draftRow.textContent).toContain("Set of 4");
  const publishBtn = [...draftRow.querySelectorAll("button")].find((b) => b.textContent.trim() === "Publish");
  await click(publishBtn);
  expect(q("admin-offers-status")?.textContent).toContain("Published Goodyear 205/55R16");
});
