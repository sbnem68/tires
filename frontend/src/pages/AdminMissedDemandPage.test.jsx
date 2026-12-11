import { act } from "react";
import { createRoot } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import AdminMissedDemandPage from "@/pages/AdminMissedDemandPage";

// A signed-in tab, the way the gate leaves it.
const signIn = (token = "secret") =>
  window.sessionStorage.setItem(
    "t4t.admin.session",
    JSON.stringify({ token, name: "Test Operator", role: "operator", email: "" })
  );

jest.mock("@/lib/missedDemandApi", () => ({ adminMissedDemand: jest.fn() }));

const { adminMissedDemand } = require("@/lib/missedDemandApi");

const REPORT = {
  days: 30,
  generated_at: "2026-12-11T05:00:00+00:00",
  sentence: "3 drivers in Hamilton asked for 225/65R17 in the last 30 days and no shop there has a live price for it.",
  cities: [{
    city: "Hamilton",
    city_slug: "hamilton",
    city_status: "live",
    asked: 5,
    lost: 1,
    open: 3,
    installs: 1,
    priced_sizes: 1,
    unpriced_sizes: 1,
    gaps: [{ tire_size: "225/65R17", asked: 3, lost: 1, open: 2, installs: 0 }],
  }],
  totals: { cities: 1, unpriced_sizes: 1, asked: 5, lost: 1, open: 3 },
  top: { city: "Hamilton", tire_size: "225/65R17", drivers: 3 },
};

const EMPTY = {
  days: 30,
  generated_at: "2026-12-11T05:00:00+00:00",
  sentence: null,
  cities: [],
  totals: { cities: 0, unpriced_sizes: 0, asked: 0, lost: 0, open: 0 },
  top: null,
};

let container;
let root;

beforeEach(() => {
  signIn();
  adminMissedDemand.mockResolvedValue(REPORT);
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
    root.render(
      <MemoryRouter initialEntries={["/admin/missed-demand"]}>
        <AdminMissedDemandPage />
      </MemoryRouter>,
    );
  });
};

test("a signed-in tab opens on the signal itself, with no token to paste", async () => {
  await render();
  expect(container.querySelector('input[type="password"]')).toBeNull();
  expect(adminMissedDemand).toHaveBeenCalledWith("secret", { days: 30, city: "" });
  expect(container.querySelector('[data-testid="missed-demand-sentence"]').textContent)
    .toContain("3 drivers in Hamilton asked for 225/65R17");
});

test("a city lists the size nobody prices, and keeps the two figures apart", async () => {
  await render();
  const row = container.querySelector('[data-testid="missed-gap"]');
  expect(row.textContent).toContain("225/65R17");
  expect(row.textContent).toContain("3");
  const block = container.querySelector('[data-testid="missed-demand-city"]');
  expect(block.textContent).toContain("1 ended without an install");
});

test("a market with no unpriced demand says so rather than showing a zero sentence", async () => {
  adminMissedDemand.mockResolvedValue(EMPTY);
  await render();
  expect(container.querySelector('[data-testid="missed-demand-empty"]').textContent)
    .toContain("No size in this window has drivers waiting without a live price.");
  expect(container.querySelector('[data-testid="missed-demand-sentence"]')).toBeNull();
});

test("a rejected read says so instead of showing an empty screen that looks like good news", async () => {
  adminMissedDemand.mockRejectedValue({ response: { status: 401 } });
  await render();
  expect(container.querySelector('[data-testid="missed-demand-notice"]').textContent)
    .toContain("Admin token rejected.");
  expect(container.querySelector('[data-testid="missed-demand-empty"]')).toBeNull();
});
