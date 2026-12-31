import React from "react";
import { act } from "react";
import { createRoot } from "react-dom/client";
import DriverDataPanel from "./DriverDataPanel";
import { adminEraseDriver, adminPreviewErasure } from "../../lib/ownerApi";

jest.mock("../../lib/ownerApi", () => ({ adminPreviewErasure: jest.fn(), adminEraseDriver: jest.fn() }));

global.IS_REACT_ACT_ENVIRONMENT = true;

let host;
let root;
beforeEach(() => {
  host = document.createElement("div");
  document.body.appendChild(host);
  root = createRoot(host);
});
afterEach(() => {
  act(() => root.unmount());
  host.remove();
});

const button = (label) => [...host.querySelectorAll("button")].find((b) => b.textContent === label);
const setValue = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set;
const type = (input, value) => act(() => {
  setValue.call(input, value);
  input.dispatchEvent(new Event("input", { bubbles: true }));
});
const submit = () => act(async () => { button("Find").click(); });

test("shows what will go, and deletes only after DELETE is typed", async () => {
  adminPreviewErasure.mockResolvedValue({
    requests: [{ reference: "AB12CD34", status: "lost" }], waitlist_entries: 0,
    email_subscriptions: 0, blocked_by_booking: [],
  });
  adminEraseDriver.mockResolvedValue({
    requests: 1, waitlist_entries: 0, email_subscriptions: 0, not_covered: ["Delivered email"],
  });
  act(() => root.render(<DriverDataPanel token="t" />));
  type(host.querySelector("input"), "d@example.com");
  await submit();
  expect(host.textContent).toContain("AB12CD34");
  expect(button("Delete permanently").disabled).toBe(true);
  type(host.querySelectorAll("input")[1], "DELETE");
  await act(async () => { button("Delete permanently").click(); });
  expect(adminEraseDriver).toHaveBeenCalledWith("t", { email: "d@example.com" });
  expect(host.textContent).toContain("Delivered email");
});

test("a booked request offers no delete button", async () => {
  adminPreviewErasure.mockResolvedValue({
    requests: [{ reference: "AB12CD34", status: "booked" }], waitlist_entries: 0,
    email_subscriptions: 0, blocked_by_booking: ["AB12CD34"],
  });
  act(() => root.render(<DriverDataPanel token="t" />));
  type(host.querySelector("input"), "9055550142");
  await submit();
  expect(adminPreviewErasure).toHaveBeenCalledWith("t", { phone: "9055550142" });
  expect(button("Delete permanently")).toBeUndefined();
});
