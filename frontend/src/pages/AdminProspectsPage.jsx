import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import AdminNav from "@/components/admin/AdminNav";
import {
  adminConvertProspect,
  adminImportProspects,
  adminListProspects,
  adminUpdateProspect,
} from "@/lib/prospectsApi";
import { readAdminToken } from "@/lib/adminSession";

const msg = (error) => {
  const detail = error?.response?.data?.detail;
  if (error?.response?.status === 401) return "Admin token rejected.";
  return Array.isArray(detail) ? detail.join(" ") : typeof detail === "string" ? detail : "Request failed.";
};

// One label the operator can act on, never a fake score. The order is the call order.
const PRIORITY = {
  demand_needs_shops: { label: "Drivers waiting, no shops yet", tone: "border-destructive/40 bg-destructive/5" },
  in_progress: { label: "Shops and drivers", tone: "border-amber-500/40 bg-amber-500/5" },
  shops_need_calls: { label: "Shops to call", tone: "border-sky-500/40 bg-sky-500/5" },
  ready: { label: "Shop signed", tone: "border-emerald-500/40 bg-emerald-500/5" },
  not_started: { label: "Not started", tone: "border-muted" },
};

const STATUSES = ["", "not_contacted", "contacted", "interested", "declined", "converted"];
const STATUS_LABEL = {
  not_contacted: "Not called",
  contacted: "Called",
  interested: "Interested",
  declined: "Declined",
  converted: "Signed",
};

const input = "t4t-focus min-h-11 w-full rounded-lg border bg-background px-3 text-base";

// Shop onboarding (Checkpoint 8). Sam's master list is a call list, not offer data: importing it
// creates prospects only. The order of this page is the point - cities where drivers are already
// waiting come first, so calls follow demand instead of habit.
export default function AdminProspectsPage() {
  // The token is the tab's session now, verified once by the gate before this screen loads.
  const [token] = useState(readAdminToken);
  const [csv, setCsv] = useState("");
  const [fileName, setFileName] = useState("");
  const [report, setReport] = useState(null);
  const [cities, setCities] = useState([]);
  const [prospects, setProspects] = useState([]);
  const [city, setCity] = useState("");
  const [status, setStatus] = useState("");
  const [showEmpty, setShowEmpty] = useState(false);
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    if (!token) return;
    setBusy(true);
    setNotice("");
    try {
      const data = await adminListProspects(token, { city, status });
      setCities(data.cities || []);
      setProspects(data.prospects || []);
    } catch (error) {
      setNotice(msg(error));
      setCities([]);
      setProspects([]);
    } finally {
      setBusy(false);
    }
  }, [token, city, status]);

  useEffect(() => {
    if (token) load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token, city, status]);

  const onFile = async (event) => {
    const file = event.target.files?.[0];
    setReport(null);
    setFileName(file ? file.name : "");
    setCsv(file ? await file.text() : "");
  };

  const submit = async (confirm) => {
    if (!token) {
      setNotice("Enter the admin token first.");
      return;
    }
    setBusy(true);
    setNotice("");
    try {
      const data = await adminImportProspects(token, csv, confirm);
      setReport(data);
      if (confirm) await load();
    } catch (error) {
      setNotice(msg(error));
    } finally {
      setBusy(false);
    }
  };

  const rows = showEmpty ? cities : cities.filter((row) => row.prospects > 0 || row.drivers_waiting > 0);

  // Recording a call is one click, because the operator is on the phone, not at a desk.
  const record = async (row, contact_status) => {
    setBusy(true);
    setNotice("");
    try {
      await adminUpdateProspect(token, row.id, { contact_status });
      await load();
    } catch (error) {
      setNotice(msg(error));
    } finally {
      setBusy(false);
    }
  };

  const signShop = async (row) => {
    setBusy(true);
    setNotice("");
    try {
      await adminConvertProspect(token, row.id);
      await load();
    } catch (error) {
      setNotice(msg(error));
    } finally {
      setBusy(false);
    }
  };

  return (
    <main className="mx-auto max-w-5xl p-4 sm:p-8" data-testid="admin-prospects">
      <meta name="robots" content="noindex" />
      <AdminNav />
      <h1 className="text-2xl font-bold">Shop and seller onboarding</h1>
      <p className="mt-1 max-w-2xl text-sm text-muted-foreground">
        Import a shop or private-seller list, then work it in the order below. Drivers waiting with no
        shops yet come first, because those are the cities where the funnel already has demand. An
        import creates call list entries only: no shop is live and no offer is public until one is agreed.
      </p>


      <section className="mt-6 rounded-xl border p-4" data-testid="admin-prospects-import">
        <h2 className="font-bold">1. Import a shop or seller list</h2>
        <p className="mt-1 text-sm text-muted-foreground">
          A shop or seller name and city are enough. Add a phone, a Facebook page or a website when you
          have one; Facebook links can go in the Website or Facebook column. Unknown cities are rejected
          with the reason, and a business already on the list for that city is skipped, so a corrected
          list can be imported again safely.
        </p>
        <input
          type="file"
          accept=".csv,text/csv"
          onChange={onFile}
          className="mt-2 block w-full text-sm"
          data-testid="admin-prospects-file"
        />
        {fileName && <p className="mt-1 text-xs text-muted-foreground">{fileName}</p>}
        <div className="mt-3 flex flex-col gap-2 sm:flex-row">
          <button
            type="button"
            className="t4t-btn-secondary t4t-focus"
            disabled={!csv || !token || busy}
            onClick={() => submit(false)}
            data-testid="admin-prospects-preview"
          >
            Check rows (saves nothing)
          </button>
          <button
            type="button"
            className="t4t-btn-primary t4t-focus"
            disabled={!report || report.confirmed || busy || report.valid_count === 0}
            onClick={() => submit(true)}
            data-testid="admin-prospects-save"
          >
            Add {report ? report.valid_count : 0} to the call list
          </button>
        </div>

        {notice && (
          <p className="mt-3 text-sm font-medium text-destructive" role="alert" data-testid="admin-prospects-error">
            {notice}
          </p>
        )}

        {report && (
          <div className="mt-4" data-testid="admin-prospects-report">
            <p className="text-sm">
              <span className="font-semibold">{report.valid_count}</span> ready,{" "}
              <span className="font-semibold">{report.duplicate_count}</span> already on the list,{" "}
              <span className="font-semibold">{report.invalid_count}</span> rejected.
              {report.confirmed && ` Added ${report.created}.`}
            </p>
            <div className="mt-2 max-h-80 overflow-auto rounded-lg border">
              <table className="w-full text-left text-sm">
                <thead className="sticky top-0 bg-muted/60 text-xs uppercase tracking-wide text-muted-foreground">
                  <tr>
                    <th className="p-2">Row</th>
                    <th className="p-2">Shop or seller</th>
                    <th className="p-2">City</th>
                    <th className="p-2">Phone</th>
                    <th className="p-2">Result</th>
                  </tr>
                </thead>
                <tbody>
                  {report.rows
                    .filter((row) => row.errors.length || row.duplicate)
                    .concat(report.rows.filter((row) => !row.errors.length && !row.duplicate).slice(0, 5))
                    .map((row) => (
                      <tr key={row.row} className="border-t" data-testid="admin-prospects-row">
                        <td className="p-2 text-muted-foreground">{row.row}</td>
                        <td className="p-2 font-medium">{row.business_name || "—"}</td>
                        <td className="p-2">{row.city || "—"}</td>
                        <td className="p-2 whitespace-nowrap">{row.phone || "—"}</td>
                        <td className="p-2">
                          {row.errors.length ? (
                            <span className="text-destructive">{row.errors.join(" ")}</span>
                          ) : row.duplicate ? (
                            <span className="text-muted-foreground">Already on the list</span>
                          ) : (
                            <span className="text-emerald-700">Ready</span>
                          )}
                        </td>
                      </tr>
                    ))}
                </tbody>
              </table>
            </div>
            {report.rows.length > 5 && (
              <p className="mt-1 text-xs text-muted-foreground">
                Showing every rejected row and the first five ready rows, not all {report.rows.length}.
              </p>
            )}
          </div>
        )}
      </section>

      <section className="mt-6" data-testid="admin-prospects-order">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <h2 className="font-bold">2. Onboarding order</h2>
            <p className="text-sm text-muted-foreground">
              Prospects beside the drivers who registered interest, so calls follow demand.
            </p>
          </div>
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={showEmpty}
              onChange={(event) => setShowEmpty(event.target.checked)}
              data-testid="admin-prospects-show-empty"
            />
            Show cities with nothing yet
          </label>
        </div>

        <div className="mt-3 overflow-x-auto rounded-xl border">
          <table className="w-full text-left text-sm">
            <thead className="bg-muted/60 text-xs uppercase tracking-wide text-muted-foreground">
              <tr>
                <th className="p-2">City</th>
                <th className="p-2">Status</th>
                <th className="p-2">Shops on list</th>
                <th className="p-2">Called</th>
                <th className="p-2">Interested</th>
                <th className="p-2">Signed</th>
                <th className="p-2">Drivers waiting</th>
                <th className="p-2">Next</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => {
                const priority = PRIORITY[row.priority] || PRIORITY.not_started;
                return (
                  <tr key={row.city_slug} className="border-t" data-testid="admin-prospects-city">
                    <td className="p-2 font-medium">{row.city}</td>
                    <td className="p-2 text-muted-foreground">{row.city_status}</td>
                    <td className="p-2">{row.prospects}</td>
                    <td className="p-2">{row.contacted}</td>
                    <td className="p-2">{row.interested}</td>
                    <td className="p-2">{row.converted}</td>
                    <td className="p-2 font-semibold">{row.drivers_waiting}</td>
                    <td className="p-2">
                      <span className={`inline-block rounded-md border px-2 py-0.5 text-xs font-medium ${priority.tone}`}>
                        {priority.label}
                      </span>
                    </td>
                  </tr>
                );
              })}
              {rows.length === 0 && (
                <tr>
                  <td className="p-3 text-sm text-muted-foreground" colSpan={8}>
                    Nothing imported yet. Import a shop list above, or tick the box to see every city.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>

      <section className="mt-6" data-testid="admin-prospects-list">
        <h2 className="font-bold">3. The call list</h2>
        <div className="mt-2 flex flex-col gap-2 sm:flex-row">
          <select
            className={input}
            value={city}
            onChange={(event) => setCity(event.target.value)}
            data-testid="admin-prospects-city-filter"
          >
            <option value="">All cities</option>
            {cities.map((row) => (
              <option key={row.city_slug} value={row.city_slug}>
                {row.city}
              </option>
            ))}
          </select>
          <select
            className={input}
            value={status}
            onChange={(event) => setStatus(event.target.value)}
            data-testid="admin-prospects-status-filter"
          >
            {STATUSES.map((value) => (
              <option key={value || "all"} value={value}>
                {value ? STATUS_LABEL[value] : "Any status"}
              </option>
            ))}
          </select>
        </div>

        <div className="mt-3 overflow-x-auto rounded-xl border">
          <table className="w-full text-left text-sm">
            <thead className="bg-muted/60 text-xs uppercase tracking-wide text-muted-foreground">
              <tr>
                <th className="p-2">Shop or seller</th>
                <th className="p-2">City</th>
                <th className="p-2">Phone</th>
                <th className="p-2">Website / Facebook</th>
                <th className="p-2">Status</th>
                <th className="p-2">Notes</th>
                <th className="p-2">Action</th>
              </tr>
            </thead>
            <tbody>
              {prospects.map((row) => (
                <tr key={row.id} className="border-t" data-testid="admin-prospect">
                  <td className="p-2 font-medium">
                    <div className="flex flex-wrap items-center gap-1.5">
                      {row.business_name}
                      {row.social_source && (
                        <span
                          className="rounded-md border px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-muted-foreground"
                          data-testid="admin-prospect-social"
                        >
                          {row.social_source}
                        </span>
                      )}
                    </div>
                    {row.address && <div className="mt-0.5 text-xs font-normal text-muted-foreground">{row.address}</div>}
                  </td>
                  <td className="p-2">{row.city}</td>
                  <td className="p-2 whitespace-nowrap">
                    {row.phone ? <a className="underline" href={`tel:${row.phone.replace(/[^\d+]/g, "")}`}>{row.phone}</a> : "—"}
                    {row.email && (
                      <div className="mt-0.5 text-xs">
                        <a className="underline" href={`mailto:${row.email}`}>{row.email}</a>
                      </div>
                    )}
                  </td>
                  <td className="p-2 max-w-[16rem] truncate">
                    {row.website ? (
                      <a className="underline" href={row.website} target="_blank" rel="noreferrer">
                        {row.website.replace(/^https?:\/\//, "").replace(/\/$/, "")}
                      </a>
                    ) : (
                      "—"
                    )}
                  </td>
                  <td className="p-2">
                    {row.converted_shop_id ? (
                      <span className="font-medium text-emerald-700">Signed</span>
                    ) : (
                      <select
                        className="t4t-focus min-h-9 rounded-md border bg-background px-1 text-sm"
                        value={row.contact_status}
                        disabled={busy}
                        onChange={(event) => record(row, event.target.value)}
                        aria-label={`Call status for ${row.business_name}`}
                        data-testid="admin-prospect-status"
                      >
                        <option value="not_contacted">Not called</option>
                        <option value="contacted">Called</option>
                        <option value="interested">Interested</option>
                        <option value="declined">Declined</option>
                      </select>
                    )}
                  </td>
                  <td className="p-2 text-xs text-muted-foreground">{row.notes || "—"}</td>
                  <td className="p-2">
                    {row.converted_shop_id ? (
                      <Link
                        className="text-xs font-medium underline"
                        to={`/admin/shops?shop=${row.converted_shop_id}`}
                        data-testid="admin-prospect-open-shop"
                      >
                        Send its link
                      </Link>
                    ) : (
                      <button
                        type="button"
                        className="t4t-btn-secondary t4t-focus whitespace-nowrap text-xs"
                        disabled={busy}
                        onClick={() => signShop(row)}
                        data-testid="admin-prospect-sign"
                      >
                        Mark signed
                      </button>
                    )}
                  </td>
                </tr>
              ))}
              {prospects.length === 0 && (
                <tr>
                  <td className="p-3 text-sm text-muted-foreground" colSpan={7}>
                    {token ? "No prospects for this filter." : "Enter the admin token to load the call list."}
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>
    </main>
  );
}
