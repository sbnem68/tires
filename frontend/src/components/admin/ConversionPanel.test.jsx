import { act } from "react";
import { createRoot } from "react-dom/client";
import ConversionPanel from "@/components/admin/ConversionPanel";

jest.mock("@/lib/deskApi", () => ({ adminMetrics: jest.fn() }));

const { adminMetrics } = require("@/lib/deskApi");

const FUNNEL = {
  window: { days: 30 },
  stages: [
    { key: "requests", label: "Requests", count: 40, rate_from_previous: null },
    { key: "asked", label: "A shop asked", count: 32, rate_from_previous: 80 },
    { key: "responded", label: "A shop answered", count: 20, rate_from_previous: 62.5 },
    { key: "confirmed", label: "Price confirmed", count: 18, rate_from_previous: 90 },
    { key: "quoted", label: "Quote sent", count: 12, rate_from_previous: 66.67 },
    { key: "accepted", label: "Quote accepted", count: 6, rate_from_previous: 50 },
    { key: "booked", label: "Booked", count: 5, rate_from_previous: 83.33 },
    { key: "came", label: "Came in", count: 4, rate_from_previous: 80 },
  ],
  quality: {
    leads_without_events: 0, quoted_without_confirmation: 0, accepted_without_quote: 0,
    booked_without_accepted_quote: 0, came_without_booking: 0, demo_leads_excluded: 3,
    shop_organic_requests: 0,
  },
  median_hours_to_first_answer: 4.5,
};

let container;
let root;

beforeEach(() => {
  jest.clearAllMocks();
  container = document.createElement("div");
  document.body.appendChild(container);
  root = createRoot(container);
});

afterEach(() => {
  act(() => root.unmount());
  container.remove();
});

const render = async (data) => {
  adminMetrics.mockResolvedValue(data);
  await act(async () => {
    root.render(<ConversionPanel token="secret" />);
  });
};

const text = () => container.textContent;

test("shows every stage, its count and the rate from the step before", async () => {
  await render(FUNNEL);
  expect(text()).toContain("40 requested, 4 came in");
  const counts = [...container.querySelectorAll('[data-testid="conversion-count"]')].map((n) => n.textContent);
  expect(counts).toEqual(["40", "32", "20", "18", "12", "6", "5", "4"]);
  const rates = [...container.querySelectorAll('[data-testid="conversion-rate"]')].map((n) => n.textContent);
  expect(rates).toEqual(["\u2014", "80%", "62.5%", "90%", "66.67%", "50%", "83.33%", "80%"]);
  expect(text()).toContain("Half of shops answer within 4.5h");
  expect(text()).toContain("3 demo requests left out");
});

test("a dash means nothing to divide by, not zero", async () => {
  await render({
    ...FUNNEL,
    stages: FUNNEL.stages.map((stage) => ({ ...stage, count: 0, rate_from_previous: null })),
    median_hours_to_first_answer: null,
  });
  expect(text()).toContain("No requests in this window");
  const rates = [...container.querySelectorAll('[data-testid="conversion-rate"]')].map((n) => n.textContent);
  expect(rates.every((value) => value === "\u2014")).toBe(true);
  expect(text()).not.toContain("0%");
});

test("names requests nobody asked about, and rows that skip a step", async () => {
  await render({
    ...FUNNEL,
    quality: { ...FUNNEL.quality, leads_without_events: 2, quoted_without_confirmation: 1 },
  });
  expect(text()).toContain("2 requests were never asked anywhere");
  expect(container.querySelector('[data-testid="conversion-broken"]').textContent).toContain("1 row");
});

test("renders nothing when the funnel cannot load, so the desk still opens", async () => {
  adminMetrics.mockRejectedValue(new Error("offline"));
  await act(async () => {
    root.render(<ConversionPanel token="secret" />);
  });
  expect(container.querySelector('[data-testid="conversion-panel"]')).toBeNull();
});
