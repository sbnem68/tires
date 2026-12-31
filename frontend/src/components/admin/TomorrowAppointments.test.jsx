import { act } from "react";
import { createRoot } from "react-dom/client";
import TomorrowAppointments from "@/components/admin/TomorrowAppointments";

// The desk's day-before list. What matters here is that a booking the desk most needs to see - one that
// got no reminder, or one where the driver asked for another time - is shown and named, not hidden.

jest.mock("@/lib/deskApi", () => ({ adminTomorrowAppointments: jest.fn() }));

const { adminTomorrowAppointments } = require("@/lib/deskApi");

const render = async (node) => {
  const container = document.createElement("div");
  document.body.appendChild(container);
  const root = createRoot(container);
  await act(async () => { root.render(node); });
  return container;
};

const row = (overrides) => ({
  quote_id: "q1",
  time_label: "Wednesday, June 10 at 2:00 pm",
  shop_name: "Bytown Commercial Tires",
  city_name: "Ottawa",
  state: "coming",
  skip_reason: null,
  skip_reason_text: null,
  driver_phone: "+16135550142",
  driver_email: "dana@example.com",
  ...overrides,
});

afterEach(() => {
  jest.clearAllMocks();
  document.body.innerHTML = "";
});

test("each driver's answer is shown, and a booking with no reminder is marked as such", async () => {
  adminTomorrowAppointments.mockResolvedValue({
    date: "2026-06-10",
    appointments: [
      row({ quote_id: "q1" }),
      row({ quote_id: "q2", state: "another_time", driver_phone: null }),
      row({ quote_id: "q3", state: "no_reminder",
        skip_reason_text: "the driver has no email address", driver_phone: null }),
    ],
  });
  const container = await render(<TomorrowAppointments token="t" />);
  expect(container.querySelectorAll('[data-testid="desk-tomorrow-row"]')).toHaveLength(3);
  expect(container.textContent).toContain("Confirmed");
  expect(container.textContent).toContain("Asked for another time");
  expect(container.textContent).toContain("No reminder sent — the driver has no email address");
  // A driver with no phone is still reachable, and the desk is told how.
  expect(container.textContent).toContain("Email: dana@example.com");
});

test("an empty day says so rather than showing a blank list", async () => {
  adminTomorrowAppointments.mockResolvedValue({ date: "2026-06-10", appointments: [] });
  const container = await render(<TomorrowAppointments token="t" />);
  expect(container.querySelector('[data-testid="desk-tomorrow-empty"]')).toBeTruthy();
  expect(container.textContent).toContain("No appointments are booked for 2026-06-10");
});

test("a list that cannot be read says so instead of looking empty", async () => {
  adminTomorrowAppointments.mockRejectedValue(new Error("offline"));
  const container = await render(<TomorrowAppointments token="t" />);
  expect(container.querySelector('[data-testid="desk-tomorrow-problem"]')).toBeTruthy();
  expect(container.querySelector('[data-testid="desk-tomorrow-empty"]')).toBeNull();
});
