import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import AdminNav from "@/components/admin/AdminNav";
import { adminMissedDemand } from "@/lib/missedDemandApi";
import { readAdminToken } from "@/lib/adminSession";

const msg = (error) => {
  const detail = error?.response?.data?.detail;
  if (error?.response?.status === 401) return "Admin token rejected.";
  return Array.isArray(detail) ? detail.join(" ") : typeof detail === "string" ? detail : "Request failed.";
};

const WINDOWS = [
  { days: 30, label: "Last 30 days" },
  { days: 60, label: "Last 60 days" },
  { days: 90, label: "Last 90 days" },
];

const input = "t4t-focus min-h-10 w-full rounded-lg border bg-background px-3 text-sm";

const PACKAGES = { pair: "Pair price", set_of_4: "Set-of-4 price" };

// A size with no price at all is missing everything; otherwise name the package to ask a shop for.
const missing = (gap) => (gap.missing_packages?.length
  ? gap.missing_packages.map((key) => PACKAGES[key] || key).join(", ")
  : "Any price");

const count = (value) => (value === 1 ? "1" : String(value ?? 0));

// One city, one table: the sizes nobody prices, linked directly to the city's call list and shops.
function CityBlock({ row }) {
  return (
    <section data-testid="missed-demand-city" className="mt-4 rounded-2xl border bg-card p-4">
      <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
        <div className="flex flex-wrap items-baseline gap-2.5">
          <h2 className="text-lg font-semibold">{row.city}</h2>
          <p className="text-xs text-muted-foreground">
            {count(row.asked)} request{row.asked === 1 ? "" : "s"} in the window
            {" · "}
            {count(row.lost)} ended without an install
            {" · "}
            {count(row.open)} still open
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <Link
            to={`/admin/prospects?city=${row.city_slug}`}
            className="t4t-focus rounded-lg border px-2.5 py-1 font-medium hover:border-foreground"
          >
            Recruit shops in {row.city}
          </Link>
          <Link
            to="/admin/shops"
            className="t4t-focus text-muted-foreground underline hover:text-foreground"
          >
            Open shops
          </Link>
        </div>
      </div>
      {row.city_status !== "live" && <p className="mt-1 text-xs text-muted-foreground">The city wall is not live. Size-search visibility and city-wall launch status use different gates; verify both before promoting this market.</p>}
      <p className="mt-1 text-xs text-muted-foreground">
        {row.unpriced_sizes === 1
          ? "1 requested size has no live price."
          : `${row.unpriced_sizes} requested sizes have no live price.`}
        {row.priced_sizes > 0
          ? ` ${row.priced_sizes} other size${row.priced_sizes === 1 ? " is" : "s are"} priced.`
          : ""}
      </p>

      <div className="mt-3 overflow-x-auto">
        <table className="w-full min-w-[36rem] border-collapse text-sm">
          <thead>
            <tr className="border-b border-muted text-left text-[11px] uppercase tracking-wide text-muted-foreground">
              <th scope="col" className="py-1.5 pr-3 font-medium">Size</th>
              <th scope="col" className="py-1.5 pr-3 font-medium">Missing</th>
              <th scope="col" className="py-1.5 pr-3 text-right font-medium">Requests</th>
              <th scope="col" className="py-1.5 pr-3 text-right font-medium">Ended without an install</th>
              <th scope="col" className="py-1.5 text-right font-medium">Still open</th>
            </tr>
          </thead>
          <tbody>
            {row.gaps.map((gap) => (
              <tr key={gap.tire_size} data-testid="missed-gap" className="border-b border-muted/60 last:border-0">
                <th scope="row" className="py-1.5 pr-3 text-left font-medium tabular-nums">{gap.tire_size}</th>
                <td className="py-1.5 pr-3 text-muted-foreground">{missing(gap)}</td>
                <td className="py-1.5 pr-3 text-right font-semibold tabular-nums">{count(gap.asked)}</td>
                <td className="py-1.5 pr-3 text-right tabular-nums text-muted-foreground">{count(gap.lost)}</td>
                <td className="py-1.5 text-right tabular-nums text-muted-foreground">{count(gap.open)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

export default function AdminMissedDemandPage() {
  const [token] = useState(readAdminToken);
  const [days, setDays] = useState(30);
  const [city, setCity] = useState("");
  const [applied, setApplied] = useState({ days: 30, city: "" });
  const [report, setReport] = useState(null);
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(async (query = applied) => {
    if (!token) {
      setNotice("Enter the admin token to read the signal.");
      return;
    }
    setBusy(true);
    setNotice("");
    try {
      setReport(await adminMissedDemand(token, query));
    } catch (error) {
      setNotice(msg(error));
      setReport(null);
    } finally {
      setBusy(false);
    }
  }, [token, applied]);

  useEffect(() => {
    if (token) load({ days: 30, city: "" });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const apply = (event) => {
    event.preventDefault();
    const query = { days: Number(days) || 30, city: city.trim() };
    setApplied(query);
    load(query);
  };

  const cities = report?.cities || [];

  return (
    <main className="mx-auto max-w-6xl px-4 py-6" data-testid="admin-missed-demand">
      <meta name="robots" content="noindex" />
      <AdminNav />
      <h1 className="text-2xl font-semibold tracking-tight">Missed demand</h1>
      <p className="mt-0.5 max-w-3xl text-sm text-muted-foreground">
        Sizes drivers asked for that no shop in their city has a live price for. Use this signal to investigate supply; a request may already be resolved.
      </p>

      <form onSubmit={apply} className="mt-4 flex flex-col gap-2 sm:flex-row">
        <label className="sr-only" htmlFor="missed-days">Window</label>
        <select
          id="missed-days"
          className={`${input} sm:max-w-[11rem]`}
          value={days}
          onChange={(event) => setDays(Number(event.target.value))}
          data-testid="missed-demand-days"
        >
          {WINDOWS.map((window) => (
            <option key={window.days} value={window.days}>{window.label}</option>
          ))}
        </select>
        <input
          className={`${input} sm:max-w-[13rem]`}
          placeholder="City (blank = all)"
          value={city}
          onChange={(event) => setCity(event.target.value)}
          data-testid="missed-demand-city-filter"
        />
        <button
          type="submit"
          disabled={busy}
          className="t4t-focus min-h-10 rounded-lg bg-foreground px-4 text-sm font-medium text-background disabled:opacity-50"
        >
          {busy ? "Loading..." : "Load signal"}
        </button>
      </form>

      {notice ? <p className="mt-3 text-sm text-destructive" data-testid="missed-demand-notice">{notice}</p> : null}

      {report?.sentence ? (
        <p className="t4t-panel mt-4 p-4 text-sm font-medium sm:text-base" data-testid="missed-demand-sentence">
          {report.sentence}
        </p>
      ) : null}

      {report && cities.length === 0 ? (
        <p className="mt-4 text-sm text-muted-foreground" data-testid="missed-demand-empty">
          No requested size in this window lacks a live price.
        </p>
      ) : null}

      {cities.map((row) => <CityBlock key={row.city_slug} row={row} />)}

      {report ? (
        <p className="mt-5 text-xs text-muted-foreground" data-testid="missed-demand-scope">
          {`Counted from the requests this product already records, in the last ${report.days} days. `
            + `${count(report.totals?.unpriced_sizes)} unpriced size`
            + `${report.totals?.unpriced_sizes === 1 ? "" : "s"} across `
            + `${count(report.totals?.cities)} ${report.totals?.cities === 1 ? "city" : "cities"}. `
            + "No additional visitor tracking or driver contact on this screen."}
        </p>
      ) : null}
    </main>
  );
}
