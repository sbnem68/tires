import { useCallback, useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import AdminNav from "@/components/admin/AdminNav";
import { adminCloseLead, adminGetLead, adminLeadEmails, adminListLeads } from "@/lib/leadsApi";
import { adminListInterest } from "@/lib/interestApi";
import LeadAvailabilityPanel from "@/components/admin/LeadAvailabilityPanel";
import LeadQuotePanel from "@/components/admin/LeadQuotePanel";
import { readAdminToken } from "@/lib/adminSession";
import StatusPill from "@/components/admin/StatusPill";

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
      <dt className="text-[11px] font-semibold uppercase tracking-wide text-muted-foreground">{label}</dt>
      <dd className="mt-0.5 break-words text-sm">{value || value === 0 ? value : "—"}</dd>
    </div>
  );
}

// Lead workspace: auto-loads on mount when signed in, unified with Pipeline via a 1-click view switch,
// and opens the full availability -> quote -> booking -> visit trail on one clean panel.
export default function AdminLeadsPage() {
  const [params, setParams] = useSearchParams();
  const [token] = useState(readAdminToken);
  const [leads, setLeads] = useState([]);
  const [count, setCount] = useState(null);
  const [status, setStatus] = useState("");
  const [city, setCity] = useState("");
  const [includeDemo, setIncludeDemo] = useState(null);
  const [serverIncludeDemo, setServerIncludeDemo] = useState(null);
  const [closeReason, setCloseReason] = useState("");
  const [detail, setDetail] = useState(null);
  const [leadEmails, setLeadEmails] = useState([]);
  const [panelVersion, setPanelVersion] = useState(0);
  const [demand, setDemand] = useState([]);
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);

  const openLeadId = params.get("lead") || "";

  const load = useCallback(async (leadId = openLeadId, silent = false, demoOverride = includeDemo) => {
    if (!token) {
      if (!silent) setNotice("Enter the admin token to load leads.");
      return;
    }
    setBusy(true);
    if (!silent) setNotice("");
    try {
      const query = {
        status,
        city,
        limit: 50,
        ...(typeof demoOverride === "boolean" ? { includeDemo: demoOverride } : {}),
      };
      const data = await adminListLeads(token, query);
      if (!data) return;
      setLeads(data.leads || []);
      setCount(typeof data.count === "number" ? data.count : (data.leads || []).length);
      if (typeof data.include_demo === "boolean") setServerIncludeDemo(data.include_demo);
      if (leadId) {
        setDetail(await adminGetLead(token, leadId));
        if (typeof adminLeadEmails === "function") {
          try {
            const wire = await adminLeadEmails(token, leadId, 25);
            setLeadEmails(wire?.messages || []);
          } catch {
            setLeadEmails([]);
          }
        }
      } else {
        setDetail(null);
        setLeadEmails([]);
      }
      const interestData = await adminListInterest(token, { limit: 100 });
      setDemand(interestData?.demand_by_city || []);
    } catch (error) {
      if (!silent) setNotice(msg(error));
      setLeads([]);
      setCount(null);
      setDetail(null);
      setDemand([]);
    } finally {
      setBusy(false);
    }
  }, [token, status, city, openLeadId, includeDemo]);

  // Auto-load on mount when signed in (quietly if a test renders without pre-mocking a response),
  // and always open ?lead=<id> deep links immediately.
  useEffect(() => {
    if (!token) return;
    if (openLeadId) load(openLeadId, false);
    else load("", true);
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

  const dismissLead = async () => {
    if (!detail || typeof adminCloseLead !== "function") return;
    setBusy(true);
    setNotice("");
    try {
      await adminCloseLead(token, detail.id, closeReason.trim() || "Dismissed by operator");
      setCloseReason("");
      setNotice("Lead closed as lost.");
      await load(detail.id, false);
    } catch (error) {
      setNotice(msg(error));
    } finally {
      setBusy(false);
    }
  };

  const input = "t4t-focus min-h-10 w-full rounded-lg border bg-background px-3 text-sm";

  return (
    <main className="mx-auto max-w-6xl px-4 py-6" data-testid="admin-leads">
      <meta name="robots" content="noindex" />
      <AdminNav />
      <div className="flex flex-wrap items-end justify-between gap-2">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Lead inbox</h1>
          <p className="mt-0.5 text-sm text-muted-foreground">
            Driver requests, newest first. Open any request to assign a shop, confirm availability, send a quote, and book.
          </p>
        </div>
        <Link
          to="/admin/pipeline"
          className="t4t-focus rounded-lg border px-3 py-1.5 text-xs font-medium hover:border-foreground"
        >
          Board view →
        </Link>
      </div>

      <div className="mt-4 flex flex-col gap-2 sm:flex-row sm:items-end">
        <label className="block text-xs font-semibold text-muted-foreground sm:w-44">
          Status
          <select
            className={`${input} mt-1`}
            value={status}
            onChange={(e) => setStatus(e.target.value)}
            data-testid="admin-leads-status"
          >
            {STATUSES.map((value) => (
              <option key={value || "all"} value={value}>{value || "All"}</option>
            ))}
          </select>
        </label>
        <label className="block text-xs font-semibold text-muted-foreground sm:w-44">
          City slug
          <input
            className={`${input} mt-1`}
            value={city}
            placeholder="ottawa"
            onChange={(e) => setCity(e.target.value)}
            data-testid="admin-leads-city"
          />
        </label>
        <label className="inline-flex min-h-10 cursor-pointer items-center gap-1.5 rounded-lg border px-2.5 text-xs font-medium text-muted-foreground">
          <input
            type="checkbox"
            checked={includeDemo !== null ? includeDemo : Boolean(serverIncludeDemo)}
            onChange={(e) => {
              const next = e.target.checked;
              setIncludeDemo(next);
              load(openLeadId, false, next);
            }}
            data-testid="admin-leads-include-demo"
          />
          Show demo
        </label>
        <button
          type="button"
          className="t4t-focus min-h-10 rounded-lg bg-foreground px-4 text-sm font-medium text-background disabled:opacity-50"
          onClick={() => load()}
          disabled={!token || busy}
          data-testid="admin-leads-load"
        >
          {busy ? "Loading…" : "Load leads"}
        </button>
      </div>

      {notice && (
        <p className="mt-3 text-sm font-medium text-destructive" role="alert" data-testid="admin-leads-notice">
          {notice}
        </p>
      )}

      {count !== null && (
        <p className="mt-3 text-xs text-muted-foreground sm:text-sm" data-testid="admin-leads-count">
          {count === 0 ? "No leads yet." : `${count} ${count === 1 ? "lead" : "leads"}`}
          {status && ` · status ${status}`}
          {city && ` · city ${city}`}
        </p>
      )}

      {leads.length > 0 && (
        <div className="mt-2.5 overflow-x-auto rounded-xl border bg-card">
          <table className="w-full min-w-[720px] text-left text-xs sm:text-sm">
            <thead>
              <tr className="border-b bg-secondary/50 text-xs">
                {["Received", "Driver", "City", "Vehicle", "Size", "Need", "Status", ""].map((h) => (
                  <th key={h} className="px-3 py-2 font-semibold">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {leads.map((lead) => (
                <tr
                  key={lead.id}
                  className={`border-b align-middle ${detail?.id === lead.id ? "bg-secondary/40" : "hover:bg-muted/20"}`}
                  data-testid="admin-lead-row"
                >
                  <td className="px-3 py-2 whitespace-nowrap text-xs text-muted-foreground">{when(lead.created_at)}</td>
                  <td className="px-3 py-2">
                    <span className="font-semibold">{lead.contact.first_name}</span>
                    <span className="block text-xs text-muted-foreground">{lead.contact.phone_display}</span>
                    <span className="block text-[11px] text-muted-foreground">{lead.contact.preferred_contact_method}</span>
                  </td>
                  <td className="px-3 py-2">{lead.city || "—"}</td>
                  <td className="px-3 py-2">{lead.vehicle.summary || "—"}</td>
                  <td className="px-3 py-2 whitespace-nowrap font-medium tabular-nums">{lead.vehicle.tire_size || "—"}</td>
                  <td className="px-3 py-2">{lead.need_label || lead.need}</td>
                  <td className="px-3 py-2">
                    <StatusPill status={lead.status} />
                    {lead.is_demo && <span className="ml-1 text-xs text-muted-foreground">(demo)</span>}
                  </td>
                  <td className="px-3 py-2 text-right">
                    <button
                      type="button"
                      className="t4t-focus rounded-lg border px-3 py-1 text-xs font-medium hover:border-foreground"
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

      {detail && (
        <section className="mt-5 rounded-2xl border bg-card p-4 sm:p-5" data-testid="admin-lead-detail">
          <div className="flex items-start justify-between gap-3">
            <div>
              <h2 className="text-lg font-bold">
                {detail.contact.first_name} · {detail.contact.phone_display}
              </h2>
              <p className="mt-0.5 text-xs text-muted-foreground sm:text-sm">
                Ref {String(detail.id).slice(0, 8).toUpperCase()} · received {when(detail.created_at)} · {detail.status}
                {detail.is_demo && " · demo"}
              </p>
            </div>
            <button
              type="button"
              className="t4t-btn-secondary t4t-focus min-h-9 px-3 text-xs"
              onClick={clear}
              data-testid="admin-lead-close"
            >
              Close
            </button>
          </div>
          {detail.status !== "completed" && detail.status !== "lost" && typeof adminCloseLead === "function" && (
            <div className="mt-3 flex flex-wrap items-center gap-2 rounded-lg border bg-muted/30 p-2.5 text-xs">
              <input
                type="text"
                className="t4t-focus min-h-9 flex-1 rounded-md border bg-background px-2.5 text-xs"
                placeholder="Reason to close (e.g. stale demo lead or mismatched size)"
                value={closeReason}
                onChange={(e) => setCloseReason(e.target.value)}
                data-testid="admin-lead-dismiss-reason"
              />
              <button
                type="button"
                disabled={busy}
                onClick={dismissLead}
                className="t4t-focus min-h-9 rounded-md border border-destructive/40 px-3 font-semibold text-destructive hover:bg-destructive/10 disabled:opacity-50"
                data-testid="admin-lead-dismiss"
              >
                Dismiss / close lead
              </button>
            </div>
          )}

          <dl className="mt-4 grid gap-3 sm:grid-cols-3 lg:grid-cols-4">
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
            <div className="mt-3 text-sm" data-testid="admin-lead-notes">
              <p className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">Notes</p>
              <p className="mt-0.5 whitespace-pre-line">{detail.contact.notes}</p>
            </div>
          )}

          <div className="mt-3 text-xs text-muted-foreground" data-testid="admin-lead-consent">
            <span className="font-semibold uppercase tracking-wide">Consent:</span>{" "}
            “{detail.contact.consent_text}” · {when(detail.contact.consent_at)}
          </div>

          <div className="grid gap-4 lg:grid-cols-2 lg:items-start">
            <LeadAvailabilityPanel
              key={`avail-${detail.id}-${panelVersion}`}
              token={token}
              leadId={detail.id}
              onChanged={() => { setPanelVersion((v) => v + 1); load(detail.id); }}
            />
            <LeadQuotePanel
              key={`quote-${detail.id}-${panelVersion}`}
              token={token}
              leadId={detail.id}
              onChanged={() => { setPanelVersion((v) => v + 1); load(detail.id); }}
            />
          </div>

          <section className="mt-4 rounded-xl border bg-secondary/30 p-3.5" data-testid="admin-lead-emails">
            <div className="flex flex-wrap items-baseline justify-between gap-2">
              <h3 className="text-sm font-bold">Emails for this lead</h3>
              <span className="text-xs text-muted-foreground">
                Driver, shop &amp; desk trail · read-only
              </span>
            </div>
            {leadEmails.length === 0 ? (
              <p className="mt-1.5 text-xs text-muted-foreground">
                No recorded emails for this lead yet.
              </p>
            ) : (
              <div className="mt-2 space-y-1.5">
                {leadEmails.map((m) => (
                  <details key={m.id} className="rounded-lg border bg-card px-3 py-1.5 text-xs" data-testid="admin-lead-email-row">
                    <summary className="cursor-pointer">
                      <span className="font-semibold">{m.label}</span>
                      {" · "}
                      <span className="uppercase text-[10px] text-muted-foreground">{m.audience}</span>
                      {" · "}
                      <span className="text-muted-foreground">{m.to || "no address"}</span>
                      {" · "}
                      <span className={m.status === "sent" ? "font-semibold text-emerald-700" : m.status === "failed" ? "font-semibold text-destructive" : "font-semibold text-amber-700"}>
                        {m.status}{m.status === "sent" && !m.delivered ? ` (${m.transport || "console"})` : ""}
                      </span>
                      {" · "}
                      <span className="text-muted-foreground">{when(m.created_at)}</span>
                    </summary>
                    <p className="mt-1.5 font-medium">{m.subject}</p>
                    {m.error && <p className="mt-1 text-destructive">Transport said: {m.error}</p>}
                    <pre className="mt-1 whitespace-pre-wrap break-words font-sans text-xs text-muted-foreground">
                      {m.body}
                    </pre>
                  </details>
                ))}
              </div>
            )}
          </section>

          <details className="mt-4 rounded-lg border bg-secondary/50 p-3 text-xs">
            <summary className="cursor-pointer font-semibold text-muted-foreground">Attribution details</summary>
            <div className="mt-2 grid gap-2 sm:grid-cols-3" data-testid="admin-lead-attribution">
              {["city", "source", "campaign", "shop", "package", "price", "utm_source", "utm_medium", "utm_campaign", "referrer_url", "landing_url"].map((key) => (
                <Field key={key} label={key.replace(/_/g, " ")} value={detail.attribution?.[key]} />
              ))}
            </div>
          </details>
        </section>
      )}

      {demand.length > 0 && (
        <section className="mt-5 rounded-2xl border bg-card p-4" data-testid="admin-demand">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <h2 className="text-base font-bold">Coming-soon demand</h2>
            <Link to="/admin/prospects" className="text-xs font-medium underline">Open call list →</Link>
          </div>
          <p className="mt-0.5 text-xs text-muted-foreground">
            Drivers waiting for tire match to open. This is where shops need to be onboarded first.
          </p>
          <ul className="mt-3 grid gap-1.5 text-sm sm:grid-cols-2">
            {demand.map((row) => (
              <li key={row.city_slug || row.city} className="flex items-center justify-between gap-3 rounded-lg border px-3 py-1.5">
                <span className="font-medium">{row.city || row.city_slug}</span>
                <span className="text-xs text-muted-foreground">
                  {row.count} {row.count === 1 ? "driver waiting" : "drivers waiting"}
                  {row.city_status ? ` · ${row.city_status}` : ""}
                </span>
              </li>
            ))}
          </ul>
        </section>
      )}
    </main>
  );
}
