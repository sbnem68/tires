import React, { act } from "react";
import { createRoot } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import AdminProspectsPage from "@/pages/AdminProspectsPage";
import {
  adminConvertProspect,
  adminImportProspects,
  adminListProspects,
  adminUpdateProspect,
} from "@/lib/prospectsApi";

jest.mock("@/lib/prospectsApi", () => ({
  adminConvertProspect: jest.fn(),
  adminImportProspects: jest.fn(),
  adminListProspects: jest.fn(),
  adminUpdateProspect: jest.fn(),
}));

const CITIES = [
  { city: "Hamilton", city_slug: "hamilton", city_status: "planned", prospects: 0, contacted: 0, interested: 0, converted: 0, drivers_waiting: 3, priority: "demand_needs_shops" },
  { city: "Ottawa", city_slug: "ottawa", city_status: "onboarding", prospects: 2, contacted: 1, interested: 0, converted: 0, drivers_waiting: 1, priority: "in_progress" },
  { city: "Toronto", city_slug: "toronto", city_status: "live", prospects: 5, contacted: 5, interested: 1, converted: 1, drivers_waiting: 0, priority: "ready" },
  { city: "Kingston", city_slug: "kingston", city_status: "planned", prospects: 0, contacted: 0, interested: 0, converted: 0, drivers_waiting: 0, priority: "not_started" },
];

const PROSPECTS = [
  { id: "p1", business_name: "Bytown Commercial Tires", city: "Ottawa", phone: "(613) 262-0987", website: "https://bytowntires.com/", contact_status: "not_contacted", notes: "Rating 5 (52 reviews)" },
  { id: "p2", business_name: "Noor tires", city: "Ottawa", phone: "(613) 889-6394", website: "", contact_status: "contacted", notes: "Sells used tires" },
];

let container;
let root;

const render = async () => {
  container = document.createElement("div");
  document.body.appendChild(container);
  root = createRoot(container);
  await act(async () => {
    root.render(
      <MemoryRouter>
        <AdminProspectsPage />
      </MemoryRouter>,
    );
  });
};

const setValue = async (selector, value) => {
  const element = container.querySelector(selector);
  const setter = Object.getOwnPropertyDescriptor(element.constructor.prototype, "value")?.set;
  await act(async () => {
    if (setter) setter.call(element, value);
    else element.value = value;
    element.dispatchEvent(new Event("input", { bubbles: true }));
    element.dispatchEvent(new Event("change", { bubbles: true }));
  });
};

// A file input cannot be set by value, so a stand-in File is attached the way the browser does it.
const chooseFile = async (text, name = "shops.csv") => {
  const element = container.querySelector('[data-testid="admin-prospects-file"]');
  const file = { name, text: async () => text };
  Object.defineProperty(element, "files", { value: [file], configurable: true });
  await act(async () => {
    element.dispatchEvent(new Event("change", { bubbles: true }));
  });
};

const click = async (selector) => {
  const element = container.querySelector(selector);
  await act(async () => element.click());
};

beforeEach(() => {
  jest.clearAllMocks();
  adminListProspects.mockResolvedValue({ prospects: PROSPECTS, count: 2, cities: CITIES });
  adminUpdateProspect.mockResolvedValue({});
  adminConvertProspect.mockResolvedValue({ shop: { id: "s1", status: "onboarding" } });
});

afterEach(async () => {
  if (root) {
    await act(async () => root.unmount());
    root = null;
  }
  if (container?.parentNode) container.parentNode.removeChild(container);
  container = null;
});

test("nothing loads until the admin token is entered", async () => {
  await render();
  expect(adminListProspects).not.toHaveBeenCalled();
  expect(container.textContent).toContain("Enter the admin token to load the call list.");
});

test("the onboarding order puts drivers waiting with no shops first", async () => {
  await render();
  await setValue('[data-testid="admin-prospects-token"]', "secret");

  const rows = [...container.querySelectorAll('[data-testid="admin-prospects-city"]')];
  expect(rows.length).toBe(3); // Kingston has nothing yet, so it is hidden by default
  expect(rows[0].textContent).toContain("Hamilton");
  expect(rows[0].textContent).toContain("Drivers waiting, no shops yet");
  expect(rows[1].textContent).toContain("Ottawa");
  expect(rows[1].textContent).toContain("Shops and drivers");
  expect(rows[2].textContent).toContain("Toronto");
  expect(rows[2].textContent).toContain("Shop signed");
});

test("a city with nothing at all is only shown when asked for", async () => {
  await render();
  await setValue('[data-testid="admin-prospects-token"]', "secret");
  const order = () => container.querySelector('[data-testid="admin-prospects-order"]').textContent;
  expect(order()).not.toContain("Kingston");
  await click('[data-testid="admin-prospects-show-empty"]');
  expect(order()).toContain("Kingston");
  expect(order()).toContain("Not started");
});

test("the call list shows a dialable phone and the list's own notes", async () => {
  await render();
  await setValue('[data-testid="admin-prospects-token"]', "secret");
  const row = container.querySelector('[data-testid="admin-prospect"]');
  expect(row.textContent).toContain("Bytown Commercial Tires");
  expect(row.querySelector('a[href="tel:6132620987"]')).not.toBeNull();
  expect(row.textContent).toContain("Rating 5 (52 reviews)");
});

test("previewing a list reports ready, duplicate and rejected rows without saving", async () => {
  adminImportProspects.mockResolvedValue({
    confirmed: false,
    created: 0,
    valid_count: 2,
    duplicate_count: 1,
    invalid_count: 1,
    rows: [
      { row: 1, business_name: "Bytown Commercial Tires", city: "Ottawa", phone: "(613) 262-0987", valid: true, duplicate: false, errors: [] },
      { row: 2, business_name: "Noor tires", city: "Ottawa", phone: "(613) 889-6394", valid: false, duplicate: true, errors: [] },
      { row: 3, business_name: "Atlantis Tires", city: "Atlantis", phone: "", valid: false, duplicate: false, errors: ["Unknown city: Atlantis."] },
    ],
  });
  await render();
  await setValue('[data-testid="admin-prospects-token"]', "secret");
  await chooseFile("Shop,City\nBytown Commercial Tires,Ottawa\n");
  await click('[data-testid="admin-prospects-preview"]');

  expect(adminImportProspects).toHaveBeenCalledWith("secret", "Shop,City\nBytown Commercial Tires,Ottawa\n", false);
  const report = container.querySelector('[data-testid="admin-prospects-report"]').textContent;
  expect(report).toContain("Already on the list");
  expect(report).toContain("Unknown city: Atlantis.");
  expect(container.querySelector('[data-testid="admin-prospects-save"]').disabled).toBe(false);
});

test("saving adds the rows and refreshes the list", async () => {
  adminImportProspects.mockResolvedValueOnce({
    confirmed: false, created: 0, valid_count: 1, duplicate_count: 0, invalid_count: 0,
    rows: [{ row: 1, business_name: "New Shop", city: "Hamilton", phone: "9055550123", valid: true, duplicate: false, errors: [] }],
  });
  adminImportProspects.mockResolvedValueOnce({
    confirmed: true, created: 1, valid_count: 1, duplicate_count: 0, invalid_count: 0,
    rows: [{ row: 1, business_name: "New Shop", city: "Hamilton", phone: "9055550123", valid: true, duplicate: false, errors: [] }],
  });
  await render();
  await setValue('[data-testid="admin-prospects-token"]', "secret");
  adminListProspects.mockClear();
  await chooseFile("Shop,City\nNew Shop,Hamilton\n");
  await click('[data-testid="admin-prospects-preview"]');
  await click('[data-testid="admin-prospects-save"]');

  expect(adminImportProspects).toHaveBeenLastCalledWith("secret", "Shop,City\nNew Shop,Hamilton\n", true);
  expect(adminListProspects).toHaveBeenCalled();
  expect(container.querySelector('[data-testid="admin-prospects-report"]').textContent).toContain("Added 1");
});

test("a rejected token says so instead of showing an empty list", async () => {
  adminListProspects.mockRejectedValue({ response: { status: 401, data: { detail: "Admin token required" } } });
  await render();
  await setValue('[data-testid="admin-prospects-token"]', "wrong");
  expect(container.querySelector('[data-testid="admin-prospects-error"]').textContent).toContain("Admin token rejected");
});

test("filtering by city asks the API for that city only", async () => {
  await render();
  await setValue('[data-testid="admin-prospects-token"]', "secret");
  adminListProspects.mockClear();
  await setValue('[data-testid="admin-prospects-city-filter"]', "ottawa");
  expect(adminListProspects).toHaveBeenCalledWith("secret", { city: "ottawa", status: "" });
});

test("recording a call writes the status and refreshes the list", async () => {
  await render();
  await setValue('[data-testid="admin-prospects-token"]', "secret");
  adminListProspects.mockClear();

  await setValue('[data-testid="admin-prospect-status"]', "interested");

  expect(adminUpdateProspect).toHaveBeenCalledWith("secret", "p1", { contact_status: "interested" });
  expect(adminListProspects).toHaveBeenCalled(); // the table reflects the change immediately
});

test("marking a shop signed creates the partner and takes it off the call controls", async () => {
  adminListProspects.mockResolvedValueOnce({ prospects: PROSPECTS, count: 2, cities: CITIES });
  await render();
  await setValue('[data-testid="admin-prospects-token"]', "secret");
  await click('[data-testid="admin-prospect-sign"]');

  expect(adminConvertProspect).toHaveBeenCalledWith("secret", "p1");
  expect(adminListProspects).toHaveBeenCalledTimes(2);
});

test("a refused status shows the server's own reason", async () => {
  adminUpdateProspect.mockRejectedValue({
    response: { status: 422, data: { detail: "Mark the shop as signed to record a conversion; a label alone would claim a partner that does not exist." } },
  });
  await render();
  await setValue('[data-testid="admin-prospects-token"]', "secret");
  await setValue('[data-testid="admin-prospect-status"]', "contacted");

  expect(container.querySelector('[data-testid="admin-prospects-error"]').textContent)
    .toContain("Mark the shop as signed");
});
