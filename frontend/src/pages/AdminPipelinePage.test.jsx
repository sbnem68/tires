import { act } from "react";
import { createRoot } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import AdminPipelinePage from "@/pages/AdminPipelinePage";

// A signed-in tab, the way the gate leaves it.
const signIn = (token = "secret") =>
  window.sessionStorage.setItem(
    "t4t.admin.session",
    JSON.stringify({ token, name: "Test Operator", role: "operator", email: "" })
  );

jest.mock("@/lib/pipelineApi", () => ({ adminPipeline: jest.fn() }));

const { adminPipeline } = require("@/lib/pipelineApi");

const CARD = {
  id: "lead-1",
  reference: "T4T-4821",
  status: "quoted",
  city: "Hamilton",
  need: "buy_4",
  need_label: "4 tires",
  vehicle: "2018 Honda Civic",
  tire_size: "205/55R16",
  urgency: "this_week",
  age_minutes: 150,
  recheck_requested: true,
  shop: "Mountain Tire Centre",
  asked: true,
  released: false,
  arrival_reference: null,
  is_demo: false,
};

const BOARD = {
  city: "Hamilton",
  city_slug: "hamilton",
  checked_at: "2026-12-10T20:00:00+00:00",
  total: 2,
  truncated: false,
  counts: { new: 1, matched: 0, quoted: 1, booked: 0, completed: 0, lost: 0, needs_operator_review: 0 },
  stages: [
    { key: "new", label: "New", count: 1, oldest_minutes: 25, leads: [{ ...CARD, id: "lead-0", reference: "T4T-4900", status: "new", age_minutes: 25, asked: false, shop: null, recheck_requested: false }] },
    { key: "matched", label: "Matched", count: 0, oldest_minutes: null, leads: [] },
    { key: "quoted", label: "Quoted", count: 1, oldest_minutes: 150, leads: [CARD] },
    { key: "booked", label: "Booked", count: 0, oldest_minutes: null, leads: [] },
    { key: "completed", label: "Came in", count: 0, oldest_minutes: null, leads: [] },
    { key: "lost", label: "Lost", count: 0, oldest_minutes: null, leads: [] },
    { key: "needs_operator_review", label: "Needs a look", count: 0, oldest_minutes: null, leads: [] },
  ],
};

let container;
let root;

beforeEach(() => {
  signIn();
  adminPipeline.mockResolvedValue(BOARD);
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
      <MemoryRouter initialEntries={["/admin/pipeline"]}>
        <AdminPipelinePage />
      </MemoryRouter>,
    );
  });
};

test("a signed-in tab opens the board itself, with no token to paste", async () => {
  await render();
  expect(container.querySelector('input[type="password"]')).toBeNull();
  expect(adminPipeline).toHaveBeenCalledWith("secret", { city: "" });
  expect(container.querySelector('[data-testid="pipeline-total"]').textContent).toContain("2 requests in Hamilton");
});

test("each stage is its own column, and an empty one says so", async () => {
  await render();
  expect(container.querySelector('[data-testid="pipeline-column-new"]').textContent).toContain("T4T-4900");
  expect(container.querySelector('[data-testid="pipeline-column-matched"]').textContent).toContain("Nothing here");
  expect(container.querySelector('[data-testid="pipeline-column-quoted"]').textContent).toContain("Oldest 2h");
});

test("a card names the request and opens the lead's own panel", async () => {
  await render();
  const card = container.querySelector('[data-testid="pipeline-card"][href*="lead-1"]');
  expect(card.getAttribute("href")).toBe("/admin/leads?lead=lead-1");
  expect(card.textContent).toContain("T4T-4821");
  expect(card.textContent).toContain("2018 Honda Civic");
  expect(card.textContent).toContain("Mountain Tire Centre");
  expect(card.textContent).toContain("Recheck asked");
});

test("a rejected read says so instead of showing an empty board that looks like good news", async () => {
  adminPipeline.mockRejectedValue({ response: { status: 401 } });
  await render();
  expect(container.querySelector('[data-testid="pipeline-notice"]').textContent).toContain("Admin token rejected.");
  expect(container.querySelector('[data-testid="pipeline-total"]')).toBeNull();
});
