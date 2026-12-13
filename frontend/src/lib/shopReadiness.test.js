import { READINESS_GATES, readiness } from "@/lib/shopReadiness";

const READY = {
  has_intake_link: true,
  install_capacity_per_day: 4,
  showing: 2,
  email: "shop@example.com",
};

test("a shop with every gate met is ready, and says so with no gaps", () => {
  const check = readiness(READY);
  expect(check.ready).toBe(true);
  expect(check.missing).toEqual([]);
  expect(check.passed).toBe(READINESS_GATES.length);
});

test("each gate is measured on its own fact, and the missing one is named", () => {
  const cases = [
    ["link", { has_intake_link: false }],
    ["capacity", { install_capacity_per_day: 0 }],
    ["capacity", { install_capacity_per_day: null }],
    ["price", { showing: 0 }],
    ["email", { email: "" }],
  ];
  cases.forEach(([key, patch]) => {
    const check = readiness({ ...READY, ...patch });
    expect(check.ready).toBe(false);
    expect(check.missing.map((gate) => gate.key)).toEqual([key]);
    expect(check.missing[0].short).toBeTruthy();
  });
});

test("a shop with no record at all is not ready, and does not throw", () => {
  const check = readiness(null);
  expect(check.ready).toBe(false);
  expect(check.passed).toBe(0);
  expect(check.missing).toHaveLength(READINESS_GATES.length);
});
