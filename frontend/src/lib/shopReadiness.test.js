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

test("a blank address is no address, and an address with spaces round it is one", () => {
  expect(readiness({ ...READY, email: "   " }).missing.map((gate) => gate.key)).toEqual(["email"]);
  expect(readiness({ ...READY, email: " shop@example.com " }).ready).toBe(true);
});

test("a link counts when the shop has its url, even if the flag has not caught up", () => {
  const check = readiness({ ...READY, has_intake_link: false, intake_url: "https://t4.up.railway.app/shop/tok" });
  expect(check.missing.map((gate) => gate.key)).not.toContain("link");
});

test("the price gate repeats the shop's own reason rather than inventing one", () => {
  const paused = readiness({ ...READY, showing: 0, not_showing_reason: "The shop is paused, so no price can show yet." });
  expect(paused.missing[0].key).toBe("price");
  expect(paused.missing[0].why).toBe("The shop is paused, so no price can show yet.");
  const silent = readiness({ ...READY, showing: 0, not_showing_reason: "" });
  expect(silent.missing[0].why).toContain("published price");
});

test("the email gate says a call still reaches the shop, because the ask route does", () => {
  const check = readiness({ ...READY, email: "" });
  expect(check.missing[0].key).toBe("email");
  expect(check.missing[0].why).toContain("phoned");
});

test("a shop with no record at all is not ready, and does not throw", () => {
  const check = readiness(null);
  expect(check.ready).toBe(false);
  expect(check.passed).toBe(0);
  expect(check.missing).toHaveLength(READINESS_GATES.length);
});
