import React from "react";
import { act } from "react";
import { createRoot } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import AdminLocationsPage from "./AdminLocationsPage";
import { adminLocations } from "../lib/locationsApi";
import { adminSetCityOpen } from "../lib/ownerApi";

jest.mock("../lib/locationsApi", () => ({ adminLocations: jest.fn() }));
jest.mock("../lib/ownerApi", () => ({ adminSetCityOpen: jest.fn() }));

global.IS_REACT_ACT_ENVIRONMENT = true;

const payload = {
  generated_at: "2026-12-13T12:00:00+00:00",
  measurement: {
    week_start: "2026-11-30",
    week_end: "2026-12-06",
    partners_required: 5,
    installs_required: 10,
  },
  groups: [
    {
      id: "g1",
      name: "Burlington corridor",
      slug: "burlington-corridor",
      tier: 1,
      priority: 1,
      planning_prospect_count: 42,
      count_source: "Niagara directory",
      count_verified_at: "2026-11-01T00:00:00+00:00",
      totals: {
        cities: 2,
        imported_prospects: 7,
        contacted_prospects: 3,
        active_partners: 5,
        publishable_offers: 6,
        installs_last_week: 10,
      },
      cities: [
        {
          id: "c1",
          name: "Burlington",
          slug: "burlington",
          province: "ON",
          launch_status: "live",
          public_listing_enabled: true,
          launch_approved_by: "Sam",
          launch_approved_at: "2026-11-02T00:00:00+00:00",
          imported_prospects: 5,
          contacted_prospects: 2,
          active_partners: 5,
          publishable_offers: 6,
          installs_last_week: 10,
          expansion: {
            status: "met",
            sentence: "Expansion threshold met — awaiting Sam's approval.",
            partners_required: 5,
            installs_required: 10,
          },
        },
        {
          id: "c2",
          name: "Milton",
          slug: "milton",
          province: "ON",
          launch_status: "planned",
          public_listing_enabled: false,
          launch_approved_by: null,
          launch_approved_at: null,
          imported_prospects: 2,
          contacted_prospects: 1,
          active_partners: 1,
          publishable_offers: 0,
          installs_last_week: 0,
          expansion: {
            status: "not_met",
            sentence: "Needs 4 more active partners and 10 more completed installs in a full week.",
            partners_required: 5,
            installs_required: 10,
          },
        },
      ],
    },
  ],
};

const render = () => {
  const container = document.createElement("div");
  document.body.appendChild(container);
  act(() => {
    createRoot(container).render(
      <MemoryRouter>
        <AdminLocationsPage />
      </MemoryRouter>
    );
  });
  return container;
};

beforeEach(() => {
  sessionStorage.setItem("t4t.admin.session", JSON.stringify({ token: "tok" }));
  adminLocations.mockReset();
});

test("records market rows with planning counts labelled as estimates", async () => {
  adminLocations.mockResolvedValue(payload);
  let container;
  await act(async () => { container = render(); });
  await act(async () => {});

  expect(container.textContent).toContain("Burlington corridor");
  expect(container.textContent).toContain("planning estimate 42 shops");
  expect(container.textContent).toContain("source: Niagara directory");
  expect(container.textContent).toContain("5 active partners");
});

test("shows the measured gate and its exact waiting sentence", async () => {
  adminLocations.mockResolvedValue(payload);
  let container;
  await act(async () => { container = render(); });
  await act(async () => {});

  expect(container.textContent).toContain("5 active partners and 10 completed referred installs");
  expect(container.textContent).toContain("Expansion threshold met — awaiting Sam's approval.");
  expect(container.textContent).toContain(
    "Needs 4 more active partners and 10 more completed installs in a full week."
  );
  expect(adminLocations).toHaveBeenCalledWith("tok");
});

test("keeps prospects separate from partners", async () => {
  adminLocations.mockResolvedValue(payload);
  let container;
  await act(async () => { container = render(); });
  await act(async () => {});

  const text = container.textContent;
  expect(text).toContain("Imported prospects are shops on file we have not necessarily called.");
  expect(text).toContain("Demo shops, offers and installs are excluded");
});

test("surfaces a load failure", async () => {
  adminLocations.mockRejectedValue({ response: { data: { detail: "Nope" } } });
  let container;
  await act(async () => { container = render(); });
  await act(async () => {});

  const alert = container.querySelector('[role="alert"]');
  expect(alert.textContent).toContain("Nope");
});

test("only an owner is offered the city switch, and it asks first", async () => {
  adminLocations.mockResolvedValue(payload);
  adminSetCityOpen.mockResolvedValue({});
  let container;
  const find = (label) => [...container.querySelectorAll("button")].find((b) => b.textContent === label);
  await act(async () => { container = render(); });
  expect(find("Open city")).toBeUndefined();

  sessionStorage.setItem("t4t.admin.session", JSON.stringify({ token: "tok", role: "owner" }));
  await act(async () => { container = render(); });
  const confirm = jest.spyOn(window, "confirm").mockReturnValueOnce(false).mockReturnValue(true);
  await act(async () => { find("Open city").click(); });
  expect(adminSetCityOpen).not.toHaveBeenCalled();
  await act(async () => { find("Open city").click(); });
  expect(adminSetCityOpen).toHaveBeenCalledWith("tok", "milton", true);
  await act(async () => { find("Close city").click(); });
  expect(adminSetCityOpen).toHaveBeenCalledWith("tok", "burlington", false);
  confirm.mockRestore();
});
