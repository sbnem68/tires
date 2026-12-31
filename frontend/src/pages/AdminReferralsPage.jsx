import { formatCalendarDate } from "@/lib/dateTime";
import { useCallback, useEffect, useState } from "react";
import AdminNav from "@/components/admin/AdminNav";
import {
  adminMarkReferralWeekPaid,
  adminReferrals,
  adminReferralStatement,
  adminSendReferralStatement,
  adminSetReferralPayment,
} from "@/lib/referralsApi";
import { readAdminToken } from "@/lib/adminSession";

const msg = (error) => {
  const detail = error?.response?.data?.detail;
  if (error?.response?.status === 401) return "Admin token rejected.";
  return Array.isArray(detail) ? detail.join(" ") : typeof detail === "string" ? detail : "Request failed.";
};

const input = "t4t-focus min-h-11 w-full rounded-lg border bg-background px-3 text-base";

const STATUSES = [
  { value: "pending", label: "Pending" },
  { value: "paid", label: "Paid" },
  { value: "disputed", label: "Disputed" },
];

const day = formatCalendarDate;

// What a shop owes for the installs we sent, and what has arrived. Read from installs only: a request,
// a quote or a booking is not money. The fee is the term recorded when the driver came, so nothing on
// this screen recalculates it.
export default function AdminReferralsPage() {
  const [token] = useState(readAdminToken);
  const [filters, setFilters] = useState({ status: "", city: "", week: "" });
  const [report, setReport] = useState(null);
  const [notice, setNotice] = useState("");
  const [statusNote, setStatusNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [statement, setStatement] = useState(null);

  const load = useCallback(() => {
    if (!token) return;
    setBusy(true);
    adminReferrals(token, filters)
      .then((data) => { setReport(data); setNotice(""); })
      .catch((error) => setNotice(msg(error)))
      .finally(() => setBusy(false));
  }, [token, filters]);

  useEffect(() => { load(); }, [load]);

  const set = (patch) => setFilters((current) => ({ ...current, ...patch }));

  const mark = (install, status) => {
    setBusy(true);
    adminSetReferralPayment(token, install.id, status)
      .then(() => load())
      .catch((error) => { setNotice(msg(error)); setBusy(false); });
  };

  const openStatement = (install) => {
    if (!install.shop?.id || !install.week_start) return;
    setBusy(true);
    setStatusNote("");
    adminReferralStatement(token, install.shop.id, install.week_start)
      .then((data) => { setStatement(data); setNotice(""); })
      .catch((error) => setNotice(msg(error)))
      .finally(() => setBusy(false));
  };

  const copyStatement = async () => {
    if (!statement?.text) return;
    try {
      if (navigator.clipboard?.writeText) await navigator.clipboard.writeText(statement.text);
      setStatusNote(`Copied ${statement.shop?.name || "shop"} statement.`);
    } catch {
      setStatusNote("Could not copy automatically — select the text above.");
    }
  };

  const emailStatement = () => {
    if (!statement?.shop?.id || !statement?.week_start || typeof adminSendReferralStatement !== "function") return;
    setBusy(true);
    setNotice("");
    setStatusNote("");
    adminSendReferralStatement(token, statement.shop.id, statement.week_start)
      .then((data) => {
        setStatusNote(`Statement queued/sent to ${data?.sent_to || "shop"}.`);
      })
      .catch((error) => setNotice(msg(error)))
      .finally(() => setBusy(false));
  };

  const markWeekPaid = () => {
    if (!statement?.shop?.id || !statement?.week_start || typeof adminMarkReferralWeekPaid !== "function") return;
    setBusy(true);
    setNotice("");
    setStatusNote("");
    adminMarkReferralWeekPaid(token, statement.shop.id, statement.week_start)
      .then((data) => {
        if (data?.statement) setStatement(data.statement);
        setStatusNote(`Marked ${data?.updated || 0} pending install(s) paid for week of ${statement.week_start}.`);
        load();
      })
      .catch((error) => { setNotice(msg(error)); setBusy(false); });
  };

  const exportCsv = () => {
    if (!installs.length || typeof window === "undefined") return;
    const esc = (v) => `"${String(v ?? "").replace(/"/g, '""')}"`;
    const header = ["Shop", "City", "Week Start", "Completed", "Package", "Tire Size", "Fee CAD", "Status"];
    const rows = installs.map((row) => [
      row.shop?.name || "",
      row.city || "",
      row.week_start || "",
      row.completed_at || "",
      row.package_label || "",
      row.tire_size || "",
      ((row.referral_fee_cents || 0) / 100).toFixed(2),
      row.payment_status || "",
    ]);
    const csv = [header, ...rows].map((r) => r.map(esc).join(",")).join("\n");
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8" });
    const href = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = href;
    a.download = `tires4today-referrals-${filters.week || "all"}.csv`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(href);
  };

  const summary = report?.summary;
  const installs = report?.installs || [];
  const current = report?.statuses || STATUSES;

  return (
    <main className="mx-auto max-w-6xl px-4 py-6" data-testid="admin-referrals">
      <AdminNav />
      <header className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold">Referrals</h1>
          <p className="mt-1 max-w-2xl text-sm text-muted-foreground">
            Every completed install creates a referral fee at the shop&rsquo;s agreed term. Mark a fee as
            paid when the money arrives, or as disputed while it is being sorted out. Only an install
            counts here &mdash; never a request, a quote or a booking.
          </p>
        </div>
        {installs.length > 0 && (
          <button
            type="button"
            onClick={exportCsv}
            className="t4t-focus min-h-10 rounded-lg border bg-card px-3.5 text-xs font-semibold hover:border-foreground"
            data-testid="referrals-export-csv"
          >
            Export CSV ({installs.length})
          </button>
        )}
      </header>

      <section aria-label="Totals" className="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-4">
        {[
          { key: "owed", label: "Owed", value: summary?.owed_display, testid: "referrals-owed" },
          { key: "pending", label: "Pending", value: summary?.pending_display, testid: "referrals-pending" },
          { key: "disputed", label: "Disputed", value: summary?.disputed_display, testid: "referrals-disputed" },
          { key: "paid", label: "Paid", value: summary?.paid_display, testid: "referrals-paid" },
        ].map((card) => (
          <div key={card.key} className="rounded-xl border p-3" data-testid={card.testid}>
            <p className="text-[11px] uppercase tracking-wide text-muted-foreground">{card.label}</p>
            <p className="mt-1 text-lg font-semibold tabular-nums">{card.value ?? "—"}</p>
          </div>
        ))}
      </section>
      {summary?.demo_installs_excluded > 0 && (
        <p role="status" className="mt-3 text-sm font-medium text-destructive" data-testid="referrals-demo-excluded">
          {summary.demo_installs_excluded} install{summary.demo_installs_excluded === 1 ? " is" : "s are"} at a demo shop and left out of every total above. The stored rows are unchanged; only what is counted here changed.
        </p>
      )}

      <div className="mt-5 grid gap-3 sm:grid-cols-3">
        <label className="block text-sm">
          <span className="mb-1 block text-muted-foreground">Status</span>
          <select className={input} value={filters.status} onChange={(e) => set({ status: e.target.value })}
                  aria-label="Filter by payment status">
            <option value="">All</option>
            {current.map((status) => (
              <option key={status.value} value={status.value}>{status.label}</option>
            ))}
          </select>
        </label>
        <label className="block text-sm">
          <span className="mb-1 block text-muted-foreground">City</span>
          <select className={input} value={filters.city} onChange={(e) => set({ city: e.target.value })}
                  aria-label="Filter by city">
            <option value="">All cities</option>
            {(report?.cities || []).map((city) => (
              <option key={city.slug} value={city.slug}>{city.name}</option>
            ))}
          </select>
        </label>
        <label className="block text-sm">
          <span className="mb-1 block text-muted-foreground">Week</span>
          <select className={input} value={filters.week} onChange={(e) => set({ week: e.target.value })}
                  aria-label="Filter by week">
            <option value="">All weeks</option>
            {(report?.weeks || []).map((week) => (
              <option key={week} value={week}>Week of {day(week)}</option>
            ))}
          </select>
        </label>
      </div>

      {notice ? <p className="mt-4 text-sm text-destructive" role="alert">{notice}</p> : null}
      {statusNote ? <p className="mt-3 rounded-lg border bg-muted/40 px-3 py-2 text-xs font-medium" role="status" data-testid="referrals-status-note">{statusNote}</p> : null}

      {statement ? (
        <section aria-label="Weekly statement" data-testid="referral-statement"
                 className="mt-5 rounded-xl border p-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-lg font-semibold">
              {statement.shop?.name} &middot; week of {day(statement.week_start)}
            </h2>
            <div className="flex flex-wrap items-center gap-2">
              <button type="button" onClick={copyStatement}
                      className="t4t-focus min-h-9 rounded-full border px-3 text-xs font-medium hover:border-foreground"
                      data-testid="statement-copy">
                Copy statement
              </button>
              <button type="button" onClick={emailStatement}
                      disabled={busy || !statement.instructions_configured || !statement.totals?.count}
                      className="t4t-focus min-h-9 rounded-full border px-3 text-xs font-medium hover:border-foreground disabled:opacity-50"
                      data-testid="statement-email">
                Email to shop
              </button>
              {(statement.totals?.owed_cents || 0) > 0 && (
                <button type="button" onClick={markWeekPaid}
                        disabled={busy}
                        className="t4t-btn-primary t4t-focus min-h-9 rounded-full px-3 text-xs font-semibold disabled:opacity-50"
                        data-testid="statement-mark-paid">
                  Mark week paid ({statement.totals?.owed_display})
                </button>
              )}
              <button type="button" onClick={() => setStatement(null)}
                      className="t4t-focus min-h-9 rounded-full border px-3 text-xs hover:border-foreground">
                Close
              </button>
            </div>
          </div>
          <pre className="mt-3 overflow-x-auto whitespace-pre-wrap text-sm">{statement.text}</pre>
          <p className="mt-2 text-xs text-muted-foreground">
            {statement.totals?.count || 0} completed referred install
            {statement.totals?.count === 1 ? "" : "s"} &middot; {statement.totals?.fee_display} in fees
            {statement.instructions_configured
              ? ""
              : " · payment instructions are not configured yet, so this statement is not ready to send"}
          </p>
        </section>
      ) : null}

      <p className="mt-4 text-sm text-muted-foreground" data-testid="referrals-count">
        {busy ? "Loading…" : `${installs.length} referral${installs.length === 1 ? "" : "s"} shown`}
      </p>

      {installs.length === 0 && !busy ? (
        <p className="mt-3 rounded-xl border p-4 text-sm text-muted-foreground">
          No referral fees match these filters. A fee appears here the day a booked driver is marked as
          having come.
        </p>
      ) : (
        <div className="mt-3 overflow-x-auto">
          <table className="w-full min-w-[44rem] border-collapse text-sm">
            <thead>
              <tr className="border-b border-muted text-left text-[11px] uppercase tracking-wide text-muted-foreground">
                <th scope="col" className="py-2 pr-3 font-medium">Shop</th>
                <th scope="col" className="py-2 pr-3 font-medium">Set</th>
                <th scope="col" className="py-2 pr-3 font-medium">Completed</th>
                <th scope="col" className="py-2 pr-3 text-right font-medium">Fee</th>
                <th scope="col" className="py-2 pr-3 font-medium">Status</th>
                <th scope="col" className="py-2 pr-3 font-medium">Mark</th>
                <th scope="col" className="py-2 font-medium">Statement</th>
              </tr>
            </thead>
            <tbody>
              {installs.map((install) => (
                <tr key={install.id} data-testid="referral-row" className="border-b border-muted/60">
                  <th scope="row" className="py-2 pr-3 text-left font-medium">
                    {install.shop?.name || "—"}
                    <span className="block text-xs font-normal text-muted-foreground">
                      {install.city || ""}
                      {install.is_demo ? " · demo" : ""}
                    </span>
                  </th>
                  <td className="py-2 pr-3 text-muted-foreground">
                    {install.tire_count} tires · {install.tire_size}
                  </td>
                  <td className="py-2 pr-3 text-muted-foreground">{day(install.completed_at)}</td>
                  <td className="py-2 pr-3 text-right tabular-nums">{install.referral_fee_display}</td>
                  <td className="py-2 pr-3">
                    <span className="rounded-full border px-2 py-0.5 text-xs">{install.payment_label}</span>
                  </td>
                  <td className="py-2">
                    <div className="flex flex-wrap gap-1.5">
                      {current.filter((status) => status.value !== install.payment_status).map((status) => (
                        <button
                          key={status.value}
                          type="button"
                          disabled={busy}
                          onClick={() => mark(install, status.value)}
                          aria-label={`Mark ${install.shop?.name || "referral"} as ${status.label.toLowerCase()}`}
                          className="t4t-focus min-h-9 rounded-full border px-2.5 text-xs hover:border-foreground disabled:opacity-50"
                        >
                          {status.label}
                        </button>
                      ))}
                    </div>
                  </td>
                  <td className="py-2">
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => openStatement(install)}
                      aria-label={`Weekly statement for ${install.shop?.name || "shop"} for week of ${day(
                        install.week_start)}`}
                      className="t4t-focus min-h-9 rounded-full border px-2.5 text-xs hover:border-foreground disabled:opacity-50"
                    >
                      View
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <p className="mt-4 text-xs text-muted-foreground">
        Each change is recorded with the person who made it. Disputed fees stay in what is owed until
        they are resolved; paid fees are reported separately and never added to the amount owed.
      </p>
    </main>
  );
}
