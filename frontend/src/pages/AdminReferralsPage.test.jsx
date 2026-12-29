import { act } from "react";
import { createRoot } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import AdminReferralsPage from "@/pages/AdminReferralsPage";

// A signed-in tab, the way the gate leaves it.
const signIn = (token = "secret") =>
  window.sessionStorage.setItem(
    "t4t.admin.session",
    JSON.stringify({ token, name: "Test Operator", role: "operator", email: "" })
  );

jest.mock("@/lib/referralsApi", () => ({
  adminReferrals: jest.fn(),
  adminReferralStatement: jest.fn(),
  adminSendReferralStatement: jest.fn(),
  adminMarkReferralWeekPaid: jest.fn(),
  adminSetReferralPayment: jest.fn(),
}));

const {
  adminMarkReferralWeekPaid,
  adminReferrals,
  adminReferralStatement,
  adminSendReferralStatement,
  adminSetReferralPayment,
} = require("@/lib/referralsApi");

const REPORT = {
  count: 1,
  include_demo: false,
  statuses: [
    { value: "pending", label: "Pending" },
    { value: "paid", label: "Paid" },
    { value: "disputed", label: "Disputed" },
  ],
  cities: [{ name: "Hamilton", slug: "hamilton" }],
  weeks: ["2026-12-07"],
  summary: {
    owed_cents: 4500, owed_display: "$45.00",
    pending_cents: 4500, pending_display: "$45.00",
    disputed_cents: 0, disputed_display: "$0.00",
    paid_cents: 0, paid_display: "$0.00",
  },
  installs: [{
    id: "11111111-1111-1111-1111-111111111111",
    shop: { id: "22222222-2222-2222-2222-222222222222", name: "Hamilton Tire" },
    city: "Hamilton",
    package_label: "Set of 4",
    tire_count: 4,
    tire_size: "205/55R16",
    referral_fee_cents: 4500,
    referral_fee_display: "$45.00",
    completed_at: "2026-12-08T15:00:00+00:00",
    week_start: "2026-12-07",
    payment_status: "pending",
    payment_label: "Pending",
    paid_at: null,
    is_demo: false,
  }],
};

const EMPTY = {
  count: 0,
  include_demo: false,
  statuses: REPORT.statuses,
  cities: [],
  weeks: [],
  summary: {
    owed_cents: 0, owed_display: "$0.00", pending_cents: 0, pending_display: "$0.00",
    disputed_cents: 0, disputed_display: "$0.00", paid_cents: 0, paid_display: "$0.00",
  },
  installs: [],
};

let container;
let root;

beforeEach(() => {
  signIn();
  adminReferrals.mockResolvedValue(REPORT);
  adminSetReferralPayment.mockResolvedValue({});
  adminReferralStatement.mockReset();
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
      <MemoryRouter initialEntries={["/admin/referrals"]}>
        <AdminReferralsPage />
      </MemoryRouter>,
    );
  });
};

test("the panel opens on the money, with the fee the install recorded", async () => {
  await render();
  expect(adminReferrals).toHaveBeenCalledWith("secret", { status: "", city: "", week: "" });
  expect(container.querySelector('[data-testid="referrals-owed"]').textContent).toContain("$45.00");
  const row = container.querySelector('[data-testid="referral-row"]');
  expect(row.textContent).toContain("Hamilton Tire");
  expect(row.textContent).toContain("$45.00");
  expect(row.textContent).toContain("Pending");
});

test("marking a fee paid records the status and reloads the totals", async () => {
  await render();
  const button = container.querySelector('[aria-label="Mark Hamilton Tire as paid"]');
  await act(async () => {
    button.dispatchEvent(new MouseEvent("click", { bubbles: true }));
  });
  expect(adminSetReferralPayment).toHaveBeenCalledWith(
    "secret", REPORT.installs[0].id, "paid",
  );
  expect(adminReferrals).toHaveBeenCalledTimes(2);
});

test("a status filter asks the server for that status alone", async () => {
  await render();
  const select = container.querySelector('select[aria-label="Filter by payment status"]');
  await act(async () => {
    select.value = "paid";
    select.dispatchEvent(new Event("change", { bubbles: true }));
  });
  expect(adminReferrals).toHaveBeenLastCalledWith("secret", { status: "paid", city: "", week: "" });
});

test("no referrals says so rather than showing a reassuring zero", async () => {
  adminReferrals.mockResolvedValue(EMPTY);
  await render();
  expect(container.textContent).toContain("No referral fees match these filters.");
});

test("a rejected read says so instead of an empty screen that looks like good news", async () => {
  adminReferrals.mockRejectedValue({ response: { status: 401 } });
  await render();
  expect(container.querySelector('[role="alert"]').textContent).toContain("Admin token rejected.");
});

test("builds the week's statement for a shop when the operator asks for it", async () => {
  adminReferralStatement.mockResolvedValue({
    shop: { id: "22222222-2222-2222-2222-222222222222", name: "Hamilton Tire" },
    week_start: "2026-12-07",
    week_end: "2026-12-13",
    installs: [],
    totals: { count: 2, fee_display: "$90.00", owed_display: "$45.00", paid_display: "$45.00" },
    instructions_configured: false,
    payment_instructions: "Payment instructions have not been configured yet.",
    text: "Referral statement - Hamilton Tire\nTotal referral fees: $90.00",
  });
  act(() => {
    root.render(<MemoryRouter><AdminReferralsPage /></MemoryRouter>);
  });
  await act(async () => {});

  const button = container.querySelector('[aria-label^="Weekly statement for Hamilton Tire"]');
  expect(button).not.toBeNull();
  await act(async () => { button.dispatchEvent(new MouseEvent("click", { bubbles: true })); });
  await act(async () => {});

  expect(adminReferralStatement).toHaveBeenCalledWith(
    "secret", "22222222-2222-2222-2222-222222222222", "2026-12-07"
  );
  const panel = container.querySelector('[data-testid="referral-statement"]');
  expect(panel.textContent).toContain("Hamilton Tire");
  expect(panel.textContent).toContain("Total referral fees: $90.00");
  expect(panel.textContent).toContain("not configured yet");
});

test("AG-0281: statement supports emailing to shop, marking week paid, and CSV export button", async () => {
  adminReferralStatement.mockResolvedValue({
    shop: { id: "22222222-2222-2222-2222-222222222222", name: "Hamilton Tire", billing_email: "ap@ht.test" },
    week_start: "2026-12-07",
    week_end: "2026-12-13",
    installs: [],
    totals: { count: 1, fee_display: "$45.00", owed_cents: 4500, owed_display: "$45.00", paid_display: "$0.00" },
    instructions_configured: true,
    text: "Referral statement - Hamilton Tire",
  });
  adminSendReferralStatement.mockResolvedValue({ sent_to: "ap@ht.test" });
  adminMarkReferralWeekPaid.mockResolvedValue({ updated: 1 });

  await render();
  expect(container.querySelector('[data-testid="referrals-export-csv"]')).not.toBeNull();
  const openBtn = container.querySelector('[aria-label^="Weekly statement for Hamilton Tire"]');
  await act(async () => { openBtn.click(); });

  await act(async () => { container.querySelector('[data-testid="statement-email"]').click(); });
  expect(adminSendReferralStatement).toHaveBeenCalledWith("secret", "22222222-2222-2222-2222-222222222222", "2026-12-07");

  await act(async () => { container.querySelector('[data-testid="statement-mark-paid"]').click(); });
  expect(adminMarkReferralWeekPaid).toHaveBeenCalledWith("secret", "22222222-2222-2222-2222-222222222222", "2026-12-07");
});
