import { formatCalendarDate, formatInstant, instantToLocalInput } from "./dateTime";

test("calendar dates are not shifted as UTC instants", () => {
  expect(formatCalendarDate("2026-12-31")).toMatch(/Dec 31, 2026/);
});

test("market time and input agree for Toronto in winter and summer", () => {
  expect(instantToLocalInput("2026-12-31T14:00:00Z", "America/Toronto")).toBe("2026-12-31T09:00");
  expect(instantToLocalInput("2026-07-01T13:00:00Z", "America/Toronto")).toBe("2026-07-01T09:00");
  expect(formatInstant("2026-12-31T14:00:00Z", "America/Toronto")).toMatch(/9:00/);
  expect(formatInstant("2026-12-31T14:00:00Z", "America/Toronto")).toMatch(/EST/);
});
