import { useCallback, useEffect, useState } from "react";
import AdminNav from "@/components/admin/AdminNav";
import { useSearchParams } from "react-router-dom";
import { adminGetLead, adminListLeads } from "@/lib/leadsApi";
import { adminListInterest } from "@/lib/interestApi";
import LeadAvailabilityPanel from "@/components/admin/LeadAvailabilityPanel";
import LeadQuotePanel from "@/components/admin/LeadQuotePanel";

const msg = (error) => {
  const d = error?.response?.data?.detail;
  if (error?.response?.status === 401) return "Admin token rejected.";
  return Array.isArray(d) ? d.join(" ") : typeof d === "string" ? d : "Request failed.";
};

const STATUSES = ["", "new", "matched", "quoted", "booked", "completed", "lost", "needs_operator_review"];

const when = (iso) => {
  if (!iso) return "";
  const date = new Date(iso);
  return Number.isNaN(date.getTime()) ? iso : date.toLocaleString();
};

function Field({ label, value }) {
  return (
    <div className="min-w-0">
      <dt className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">{label}</dt>
      <dd className="mt-0.5 break-words text-sm">{value || value === 0 ? value : "—"}</dd>
    </div>
  );
}

// Lead inbox (Checkpoint 7). Read-only by design: operators read here, then call or text the driver
// from their own phone. The token lives in component state only and is never stored or logged.
export default function AdminLeadsPage() {
  const [params, setParams] = useSearchParams();
  const [token, setToken] = useState("");
  const [leads, setLeads] = useState([]);
  const [count, setCount] = useState(null);
  const [status, setStatus] = useState("");
  const [city, setCity] = useState("");
  const [detail, setDetail] = useState(null);
  const [demand, setDemand] = useState([]);
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);

  const openLeadId = params.get("lead") || "";

  const load = useCallback(async (leadId = openLeadId) => {
    if (!token) {
      setNotice("Enter the admin token to load leads.");
      return;
    }
    setBusy(true);
    setNotice("");
    try {
      const data = await adminListLeads(token, { status, city, limit: 50 });
      setLeads(data.leads || []);
      setCount(typeof data.count === "number" ? data.count : (data.leads || []).length);
      if (leadId) setDetail(await adminGetLead(token, leadId));
      else setDetail(null);
      // Coming-soon demand is the shop-onboarding signal: which city has drivers waiting on us.
      setDemand((await adminListInterest(token, { limit: 100 })).demand_by_city || []);
    } catch (error) {
      setNotice(msg(error));
      setLeads([]);
      setCount(null);
      setDetail(null);
      setDemand([]);
    } finally {
      setBusy(false);
    }
  }, [token, status, city, openLeadId]);

  // The operator alert links straight to ?lead=<id>, so load as soon as a token is present.
  useEffect(() => {
    if (token && openLeadId) load(openLeadId);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token, openLeadId]);

  const select = (id) => {
    const next = new URLSearchParams(params);
    next.set("lead", id);
    setParams(next);
  };
  const clear = () => {
    const next = new URLSearchParams(params);
    next.delete("lead");
    setParams(next);
    setDetail(null);
  };

  const input = "t4t-focus min-h-11 w-full rounded-lg border bg-background px-3 text-base";

  return (
    <main className="mx-auto max-w-5xl p-4 sm:p-8" data-testid="admin-leads">
      <meta name="robots" content="noindex" />
      <AdminNav />
      <h1 className="text-2xl font-bold">Lead inbox</h1>
      <p className="mt-1 text-sm text-muted-foreground">
        Driver requests, newest first. Read-only: reply from your own phone, then update the driver directly.
      </p>

      <div className="mt-5 grid gap-3 sm:grid-cols-2">
        <label className="block text-sm font-semibold">
          Admin token
          <input
            type="password"
            className={input}
            value={token}
            autoComplete="off"
            onChange={(e) => setToken(e.target.value)}
            data-testid="admin-leads-token"
          />
        </label>
        <div className="grid grid-cols-2 gap-3">
          <label className="block text-sm font-semibold">
            Status
            <select
              className={input}
              value={status}
              onChange={(e) => setStatus(e.target.value)}
              data-testid="admin-leads-status"
            >
              {STATUSES.map((value) => (
                <option key={value || "all"} value={value}>{value || "All"}</option>
              ))}
            </select>
          </label>
          <label className="block text-sm font-semibold">
            City slug
            <input
              className={input}
              value={city}
              placeholder="ottawa"
              onChange={(e) => setCity(e.target.value)}
              data-testid="admin-leads-city"
            />
          </label>
        </div>
      </div>

      <button
        type="button"
        className="t4t-btn-primary t4t-focus mt-3"
        onClick={() => load()}
        disabled={!token || busy}
        data-testid="admin-leads-load"
      >
        {busy ? "Loading…" : "Load leads"}
      </button>

      {notice && <p className="mt-3 text-sm font-medium text-destructive" role="alert" data-testid="admin-leads-notice">{notice}</p>}

      {count !== null && (
        <p className="mt-4 text-sm text-muted-foreground" data-testid="admin-leads-count">
          {count === 0 ? "No leads yet." : `${count} ${count === 1 ? "lead" : "leads"}`}
          {status && ` · status ${status}`}
          {city && ` · city ${city}`}
        </p>
      )}

      {leads.length > 0 && (
        <div className="mt-3 overflow-x-auto rounded-xl border">
          <table className="w-full min-w-[720px] text-left text-sm">
            <thead>
              <tr className="border-b bg-secondary">
                {["Received", "Driver", "City", "Vehicle", "Size", "Need", "Status", ""].map((h) => (
                  <th key={h} className="px-3 py-2 font-semibold">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {leads.map((lead) => (
                <tr key={lead.id} className="border-b align-top" data-testid="admin-lead-row">
                  <td className="px-3 py-2 whitespace-nowrap">{when(lead.created_at)}</td>
                  <td className="px-3 py-2">
                    <span className="font-semibold">{lead.contact.first_name}</span>
                    <span className="block text-muted-foreground">{lead.contact.phone_display}</span>
                    <span className="block text-xs text-muted-foreground">{lead.contact.preferred_contact_method}</span>
                  </td>
                  <td className="px-3 py-2">{lead.city || "—"}</td>
                  <td className="px-3 py-2">{lead.vehicle.summary || "—"}</td>
                  <td className="px-3 py-2 whitespace-nowrap">{lead.vehicle.tire_size || "—"}</td>
                  <td className="px-3 py-2">{lead.need_label || lead.need}</td>
                  <td className="px-3 py-2">
                    {lead.status}
                    {lead.is_demo && <span className="ml-1 text-xs text-muted-foreground">(demo)</span>}
                  </td>
                  <td className="px-3 py-2">
                    <button
                      type="button"
                      className="t4t-btn-secondary t4t-focus"
                      onClick={() => select(lead.id)}
                      data-testid="admin-lead-open"
                    >
                      Open
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {demand.length > 0 && (
        <section className="mt-6 rounded-xl border p-4 sm:p-5" data-testid="admin-demand">
          <h2 className="text-lg font-bold">Coming-soon demand</h2>
          <p className="mt-0.5 text-sm text-muted-foreground">
            Drivers waiting for tire match to open. This is where shops need to be onboarded first.
          </p>
          <ul className="mt-3 grid gap-2 text-sm">
            {demand.map((row) => (
              <li key={row.city_slug || row.city} className="flex items-center justify-between gap-3 border-b pb-2 last:border-0 last:pb-0">
                <span className="font-medium">{row.city || row.city_slug}</span>
                <span className="text-muted-foreground">
                  {row.count} {row.count === 1 ? "driver waiting" : "drivers waiting"}
                  {row.city_status ? ` · ${row.city_status}` : ""}
                </span>
              </li>
            ))}
          </ul>
        </section>
      )}

      {detail && (
        <section className="mt-6 rounded-xl border p-4 sm:p-5" data-testid="admin-lead-detail">
          <div className="flex items-start justify-between gap-3">
            <div>
              <h2 className="text-lg font-bold">
                {detail.contact.first_name} · {detail.contact.phone_display}
              </h2>
              <p className="mt-0.5 text-sm text-muted-foreground">
                Ref {String(detail.id).slice(0, 8).toUpperCase()} · received {when(detail.created_at)} · {detail.status}
                {detail.is_demo && " · demo"}
              </p>
            </div>
            <button type="button" className="t4t-btn-secondary t4t-focus" onClick={clear} data-testid="admin-lead-close">
              Close
            </button>
          </div>

          <dl className="mt-4 grid gap-4 sm:grid-cols-3">
            <Field label="Phone" value={detail.contact.phone_display} />
            <Field label="Email" value={detail.contact.email} />
            <Field label="Prefers" value={detail.contact.preferred_contact_method} />
            <Field label="City" value={detail.city} />
            <Field label="Vehicle" value={detail.vehicle.summary} />
            <Field label="Tire size" value={detail.vehicle.tire_size} />
            <Field label="Need" value={detail.need_label || detail.need} />
            <Field label="Priority" value={detail.preferences.priority} />
            <Field label="Budget" value={detail.preferences.budget} />
            <Field label="Urgency" value={detail.preferences.urgency} />
            <Field label="Postal code" value={detail.location.postal_code} />
            <Field label="Travel radius (km)" value={detail.location.travel_radius_km} />
          </dl>

          {detail.selected_offer && (
            <div className="mt-4 rounded-lg border bg-secondary p-3 text-sm" data-testid="admin-lead-offer">
              <p className="font-semibold">Requested offer</p>
              <p className="mt-1">
                {detail.selected_offer.shop_name || "Shop"} ·{" "}
                {detail.selected_offer.price_all_in_cents
                  ? `$${(detail.selected_offer.price_all_in_cents / 100).toFixed(2)} all-in`
                  : "price not recorded"}
                {detail.selected_offer.package_type ? ` · ${detail.selected_offer.package_type.replace(/_/g, " ")}` : ""}
              </p>
            </div>
          )}

          {detail.contact.notes && (
            <div className="mt-4 text-sm" data-testid="admin-lead-notes">
              <p className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">Notes</p>
              <p className="mt-0.5 whitespace-pre-line">{detail.contact.notes}</p>
            </div>
          )}

          <div className="mt-4 text-sm" data-testid="admin-lead-consent">
            <p className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">Consent</p>
            <p className="mt-0.5">
              “{detail.contact.consent_text}” · {when(detail.contact.consent_at)}
            </p>
          </div>

          <LeadAvailabilityPanel token={token} leadId={detail.id} onChanged={() => load(detail.id)} />

          <LeadQuotePanel token={token} leadId={detail.id} onChanged={() => load(detail.id)} />

          <div className="mt-4 grid gap-3 rounded-lg border bg-secondary p-3 text-sm sm:grid-cols-2" data-testid="admin-lead-attribution">
            {["city", "source", "campaign", "shop", "package", "price", "utm_source", "utm_medium", "utm_campaign", "referrer_url", "landing_url"].map((key) => (
              <Field key={key} label={key.replace(/_/g, " ")} value={detail.attribution?.[key]} />
            ))}
          </div>
        </section>
      )}
    </main>
  );
}
