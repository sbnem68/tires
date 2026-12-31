import { useCallback, useEffect, useState } from "react";
import axios from "axios";
import AdminNav from "@/components/admin/AdminNav";
import TrackedLinks from "@/components/admin/TrackedLinks";
import { readAdminToken } from "@/lib/adminSession";

const base = process.env.REACT_APP_BACKEND_URL?.replace(/\/+$/, "") || "";
const keyFor = (row) => JSON.stringify([row.source, row.campaign, row.origin]);

// Blank is unknown, not zero. Restrict input to exact CAD cents; do not round a
// malformed or negative amount into a cost that looks authoritative.
export function calculateCost(value, installs) {
  if (!/^(?:0|[1-9]\d{0,7})(?:\.\d{1,2})?$/.test(value)) return null;
  if (!installs) return null;
  const [whole, fraction = ""] = value.split(".");
  const cents = Number(whole) * 100 + Number(fraction.padEnd(2, "0"));
  return `$${(Math.round(cents / installs) / 100).toFixed(2)}`;
}

export default function AdminChannelsPage() {
  const [token] = useState(readAdminToken);
  const [days, setDays] = useState(30);
  const [city, setCity] = useState("");
  const [report, setReport] = useState(null);
  const [spend, setSpend] = useState({});
  const [notice, setNotice] = useState("");
  const [view, setView] = useState("source");
  const [busy, setBusy] = useState(false);
  const load = useCallback(async (windowDays, citySlug) => {
    if (!token) { setNotice("Sign in to view channel activity."); return; }
    setBusy(true); setNotice(""); setReport(null); setSpend({});
    try {
      const result = await axios.get(`${base}/api/admin/channels`, {
        headers: { Authorization: `Bearer ${token}` },
        params: { days: windowDays, ...(citySlug ? { city: citySlug } : {}) },
      });
      setReport(result.data);
    } catch (error) {
      setNotice(error?.response?.status === 404 ? "City not found." : "Could not load channel activity. Check your access and try again.");
    } finally { setBusy(false); }
  }, [token]);
  useEffect(() => { load(30, ""); }, [load]);
  return <main className="mx-auto max-w-6xl px-4 py-6" data-testid="admin-channels">
    <meta name="robots" content="noindex" /><AdminNav />
    <h1 className="text-2xl font-semibold">Channel activity</h1>
    <p className="mt-1 max-w-3xl text-sm text-muted-foreground">Requests created and installs recorded in the same UTC window, grouped by the attribution submitted with each request. This is activity, not a cohort or proof that a channel caused an install.</p>
    <form className="mt-4 flex flex-wrap gap-2" onSubmit={(event) => { event.preventDefault(); load(days, city.trim()); }}>
      <label>Days <select aria-label="Days" value={days} onChange={(event) => setDays(Number(event.target.value))} className="rounded border bg-background p-2">{[30, 60, 90, 365].map((n) => <option key={n} value={n}>{n}</option>)}</select></label>
      <label>City slug <input aria-label="City slug" value={city} onChange={(event) => setCity(event.target.value)} className="rounded border bg-background p-2" placeholder="All cities" /></label>
      <button disabled={busy} className="rounded bg-foreground px-4 text-background disabled:opacity-50">{busy ? "Loading..." : "Load"}</button>
    </form>
    {notice && <p role="alert" className="mt-3 text-destructive">{notice}</p>}
    {report && <>
      <p className="mt-4 text-sm">UTC: {report.window.from} inclusive to {report.window.to} exclusive. Demo requests and demo installs excluded.</p>
      {report.demo_requests_excluded > 0 && <p role="status" className="mt-2 text-sm font-medium text-destructive" data-testid="channel-demo-excluded">{report.demo_requests_excluded} request{report.demo_requests_excluded === 1 ? " is" : "s are"} flagged demo and left out. A request is flagged when the driver picked a demo price, so if this site shows demo prices publicly, real drivers can be in that number.</p>}
      {report.demo_installs_excluded > 0 && <p role="status" className="mt-2 text-sm font-medium text-destructive" data-testid="channel-demo-installs-excluded">{report.demo_installs_excluded} install{report.demo_installs_excluded === 1 ? " is" : "s are"} at a demo shop and left out of both views. The stored rows are unchanged; only what is counted here changed.</p>}
      <p className="mt-2 text-sm text-muted-foreground">Enter actual CAD spend for this exact window, city, source, campaign and origin to estimate spend per recorded install. Inputs are not saved. Channels with spend but no recorded activity do not appear; record them separately. Empty means unknown; zero installs cannot produce a cost. Do not put personal details in campaign names.</p>
      <p className="mt-2 text-sm text-muted-foreground">UTM source and its campaign take precedence when present; otherwise source and campaign are used. Missing attribution is not assumed to be direct. Shop-origin requests are shown separately. Completed installs may come from requests made before the window.</p>
      <div className="mt-4 flex flex-wrap gap-2" role="group" aria-label="Report view">
        <button type="button" onClick={() => setView("source")} aria-pressed={view === "source"} data-testid="channel-view-source" className={view === "source" ? "rounded border bg-foreground px-3 py-1 text-sm text-background" : "rounded border px-3 py-1 text-sm"}>By source</button>
        <button type="button" onClick={() => setView("arrival")} aria-pressed={view === "arrival"} data-testid="channel-view-arrival" className={view === "arrival" ? "rounded border bg-foreground px-3 py-1 text-sm text-background" : "rounded border px-3 py-1 text-sm"}>By arrival page</button>
      </div>
      {view === "arrival" && <p className="mt-2 max-w-3xl text-sm text-muted-foreground">{report.arrival_definition || "The same requests and installs grouped by the page the driver first landed on, from the arrival address already stored with the request."}</p>}
      {view === "arrival" ? ((report.arrival_rows || []).length === 0 ? <p className="mt-4">No recorded activity in this window. This does not establish spend or traffic.</p> :
        <div className="mt-4 overflow-x-auto"><table className="w-full min-w-[32rem] text-left text-sm"><thead><tr className="border-b"><th>Page</th><th>Requests</th><th>Installs</th></tr></thead><tbody>
          {report.arrival_rows.map((row) => <tr key={`${row.kind}-${row.label}`} className="border-b" data-testid="arrival-row"><td>{row.label}</td><td>{row.requests}</td><td>{row.installs === 0 ? "No installs yet" : row.installs}</td></tr>)}
          {report.arrival_rows.filter((row) => row.kind === "size").length > 1 && <tr className="border-t font-medium" data-testid="arrival-size-rollup"><td>All size pages</td><td>{report.arrival_size_page_total?.requests ?? 0}</td><td>{(report.arrival_size_page_total?.installs ?? 0) === 0 ? "No installs yet" : report.arrival_size_page_total.installs}</td></tr>}
        </tbody></table></div>) : report.rows.length === 0 ? <p className="mt-4">No recorded activity in this window. This does not establish spend or traffic.</p> :
        <div className="mt-4 overflow-x-auto"><table className="w-full min-w-[48rem] text-left text-sm"><thead><tr className="border-b"><th>Source</th><th>Campaign</th><th>Origin</th><th>Requests</th><th>Installs</th><th>Spend (CAD)</th><th>Spend / install</th></tr></thead><tbody>
          {report.rows.map((row) => { const key = keyFor(row); const value = spend[key] ?? ""; return <tr key={key} className="border-b" data-testid="channel-row"><td>{row.source || "Not recorded"}</td><td>{row.campaign || "Not recorded"}</td><td>{row.origin === "shop_organic" ? "Shop-origin" : "Marketplace"}</td><td>{row.requests}</td><td>{row.installs}</td><td><label className="sr-only" htmlFor={`spend-${encodeURIComponent(key)}`}>Spend for {row.source || "unattributed"}, {row.campaign || "no campaign"}, {row.origin}</label><input id={`spend-${encodeURIComponent(key)}`} inputMode="decimal" type="text" value={value} onChange={(event) => setSpend({ ...spend, [key]: event.target.value })} className="w-28 rounded border bg-background p-1" placeholder="Not entered" /></td><td>{calculateCost(value, row.installs) || (row.installs === 0 ? "No installs yet" : "—")}</td></tr>; })}
        </tbody></table></div>}
    </>}
    <TrackedLinks token={token} />
  </main>;
}
