import { useState } from "react";
import AdminNav from "@/components/admin/AdminNav";
import OfferPhotoPanel from "@/components/admin/OfferPhotoPanel";
import { adminImportCsv, adminListOffers, adminPauseOffer, adminPublishOffer } from "@/lib/offersApi";
import { formatPrice } from "@/lib/offers";

const msg = (error) => {
  const d = error?.response?.data?.detail;
  if (error?.response?.status === 401) return "Admin token rejected.";
  return Array.isArray(d) ? d.join(" ") : typeof d === "string" ? d : "Request failed.";
};

// Admin intake: upload a CSV, review the row-by-row report, then publish or pause drafts.
// The database is the source of truth; the public pages never read the CSV.
export default function AdminOffersPage() {
  const [token, setToken] = useState("");
  const [csv, setCsv] = useState("");
  const [report, setReport] = useState(null);
  const [offers, setOffers] = useState([]);
  const [filter, setFilter] = useState("");
  const [notice, setNotice] = useState("");

  const run = async (fn) => {
    setNotice("");
    try { await fn(); } catch (e) { setNotice(msg(e)); }
  };
  const loadOffers = (status = filter) => run(async () => setOffers(await adminListOffers(token, status)));
  const onFile = async (event) => {
    const file = event.target.files?.[0];
    setReport(null);
    setCsv(file ? await file.text() : "");
  };
  const submit = (confirm) => run(async () => {
    setReport(await adminImportCsv(token, csv, confirm));
    if (confirm) await loadOffers();
  });
  const act = (fn, id) => run(async () => { await fn(token, id); await loadOffers(); });

  const input = "t4t-focus min-h-11 w-full rounded-lg border bg-background px-3 text-base";
  return (
    <main className="mx-auto max-w-5xl p-4 sm:p-8" data-testid="admin-offers">
      <meta name="robots" content="noindex" />
      <AdminNav />
      <h1 className="text-2xl font-bold">Offers admin</h1>
      <p className="mt-1 text-sm text-muted-foreground">
        CSV is intake only. Imported rows become drafts; nothing is public until you publish it.
      </p>

      <label className="mt-5 block text-sm font-semibold">
        Admin token
        <input type="password" className={input} value={token} autoComplete="off"
          onChange={(e) => setToken(e.target.value)} data-testid="admin-token" />
      </label>

      <section className="mt-6 rounded-xl border p-4">
        <h2 className="font-bold">1. Upload CSV</h2>
        <input type="file" accept=".csv,text/csv" onChange={onFile} className="mt-2 block w-full text-sm" data-testid="admin-csv-file" />
        <div className="mt-3 flex flex-col gap-2 sm:flex-row">
          <button type="button" className="t4t-btn-secondary t4t-focus" disabled={!csv || !token}
            onClick={() => submit(false)} data-testid="admin-preview">Check rows (saves nothing)</button>
          <button type="button" className="t4t-btn-primary t4t-focus"
            disabled={!report || report.confirmed || report.valid_count === 0}
            onClick={() => submit(true)} data-testid="admin-save-drafts">
            Save {report ? report.valid_count : 0} valid rows as drafts
          </button>
        </div>
        {notice && <p className="mt-3 text-sm font-medium text-destructive" role="alert">{notice}</p>}
        {report && (
          <div className="mt-4" data-testid="admin-report">
            <p className="text-sm font-semibold" data-testid="admin-report-summary">
              {report.valid_count} valid, {report.invalid_count} invalid
              {report.confirmed ? `, ${report.created_drafts} saved as drafts (none published)` : " (nothing saved yet)"}
            </p>
            <div className="mt-2 overflow-x-auto">
              <table className="w-full min-w-[640px] text-left text-sm">
                <thead><tr className="border-b">
                  {["Row", "Shop", "Size", "Package", "Status", "Error", "Saved as draft"].map((h) => <th key={h} className="py-1 pr-3">{h}</th>)}
                </tr></thead>
                <tbody>
                  {report.rows.map((r) => (
                    <tr key={r.row} className={`border-b align-top ${r.valid ? "" : "bg-red-50"}`} data-testid="admin-report-row">
                      <td className="py-1 pr-3">{r.row}</td>
                      <td className="pr-3">{r.shop_name || r.shop_slug || "—"}</td>
                      <td className="pr-3">{r.tire_size || "—"}</td>
                      <td className="pr-3">{r.package_type || "—"}</td>
                      <td className="pr-3 font-semibold">{r.status}</td>
                      <td className="pr-3">{r.errors.join(" ") || "—"}</td>
                      <td className="pr-3">{r.saved_as_draft ? "Yes" : "No"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </section>

      <section className="mt-6 rounded-xl border p-4">
        <h2 className="font-bold">2. Review, publish, pause</h2>
        <div className="mt-2 flex gap-2">
          <select className={input} value={filter} onChange={(e) => { setFilter(e.target.value); loadOffers(e.target.value); }} data-testid="admin-filter">
            <option value="">All statuses</option>
            <option value="draft">Draft</option>
            <option value="active">Active</option>
            <option value="inactive">Paused</option>
          </select>
          <button type="button" className="t4t-btn-secondary t4t-focus" disabled={!token} onClick={() => loadOffers()} data-testid="admin-refresh">Load offers</button>
        </div>
        <ul className="mt-3 grid gap-3">
          {offers.map((o) => (
            <li key={o.id} className="rounded-lg border p-3 text-sm" data-testid="admin-offer">
              <p className="font-semibold">
                {o.shop} · {o.city} — {o.package_type} {o.tire_sizes.join(", ")} {o.brand} {formatPrice(o.price_all_in_cents)}
              </p>
              <p className="text-muted-foreground">{o.condition}, {o.brand_tier} · valid until {o.valid_until} · status: <b>{o.status === "inactive" ? "paused" : o.status}</b></p>
              {o.why_not_public.length > 0
                ? <p className="mt-1" data-testid="admin-why-not-public">Not public: {o.why_not_public.join(" ")}</p>
                : <p className="mt-1 text-green-700">Visible to drivers.</p>}
              <OfferPhotoPanel token={token} offerId={o.id} />
              <div className="mt-2 flex gap-2">
                {o.status !== "active" && <button type="button" className="t4t-btn-primary t4t-focus min-h-11 px-4" onClick={() => act(adminPublishOffer, o.id)} data-testid="admin-publish">Publish</button>}
                {o.status === "active" && <button type="button" className="t4t-btn-secondary t4t-focus min-h-11 px-4" onClick={() => act(adminPauseOffer, o.id)} data-testid="admin-pause">Pause</button>}
              </div>
            </li>
          ))}
        </ul>
      </section>
    </main>
  );
}
