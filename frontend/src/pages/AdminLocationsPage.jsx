import React, { useCallback, useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import AdminNav from "@/components/admin/AdminNav";
import { adminLocations } from "../lib/locationsApi";
import { adminSetCityOpen } from "../lib/ownerApi";

const session = () => {
  try {
    return JSON.parse(sessionStorage.getItem("t4t.admin.session") || "null");
  } catch {
    return null;
  }
};

const number = (value) => (typeof value === "number" ? value.toLocaleString("en-CA") : "—");

const statusLabel = {
  met: "Threshold met",
  not_met: "Not yet",
  override: "Exception on record",
};

const date = (value) => {
  if (!value) return null;
  const parsed = new Date(value);
  return Number.isNaN(parsed.getTime()) ? null : parsed.toLocaleDateString("en-CA", { dateStyle: "medium" });
};

const LAUNCH_TONE = {
  live: "border-emerald-300 bg-emerald-50 text-emerald-900",
  onboarding: "border-sky-300 bg-sky-50 text-sky-900",
  planned: "border-muted bg-muted/40 text-muted-foreground",
  paused: "border-amber-300 bg-amber-50 text-amber-900",
};

// Where we are, and whether the next city has been earned. Styled with the standard Admin shell,
// filterable by launch stage, and linked directly to Shops and Shops to call so expansion numbers
// turn straight into action.
export default function AdminLocationsPage() {
  const token = session()?.token;
  const isOwner = session()?.role === "owner";
  const [saving, setSaving] = useState("");
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [launchFilter, setLaunchFilter] = useState("all");
  const [collapsed, setCollapsed] = useState(() => new Set());

  const load = useCallback(() => {
    if (!token) {
      setError("Sign in again to view the location directory.");
      setLoading(false);
      return;
    }
    setLoading(true);
    adminLocations(token)
      .then((body) => {
        setData(body);
        setError("");
      })
      .catch((err) => setError(err?.response?.data?.detail || "The location directory did not load."))
      .finally(() => setLoading(false));
  }, [token]);

  useEffect(() => { load(); }, [load]);

  const isOpen = (city) => city.launch_status === "live" && city.public_listing_enabled;

  const switchCity = async (city) => {
    const open = !isOpen(city);
    const question = open
      ? `Open ${city.name}? Drivers there will be able to send requests.`
      : `Close ${city.name}? New requests are refused. Existing requests are not touched.`;
    if (!window.confirm(question)) return;
    setSaving(city.slug);
    try {
      await adminSetCityOpen(token, city.slug, open);
      setData(await adminLocations(token));
      setError("");
    } catch (err) {
      setError(err?.response?.data?.detail || `${city.name} was not changed.`);
    } finally {
      setSaving("");
    }
  };

  const filteredGroups = useMemo(() => {
    if (!data?.groups) return [];
    if (launchFilter === "all") return data.groups;
    return data.groups
      .map((group) => ({
        ...group,
        cities: (group.cities || []).filter((c) => c.launch_status === launchFilter),
      }))
      .filter((group) => group.cities.length > 0);
  }, [data, launchFilter]);

  const toggleGroup = (id) =>
    setCollapsed((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });

  return (
    <main className="mx-auto max-w-6xl px-4 py-6" data-testid="admin-locations">
      <meta name="robots" content="noindex" />
      <AdminNav />

      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Locations</h1>
          <p className="mt-1 max-w-3xl text-sm text-muted-foreground">
            Planning estimates are supplied figures, not partners. Imported prospects are shops on file we
            have not necessarily called. Active partners are real shops that can receive referrals. Demo
            shops, offers and installs are excluded from every count here.
          </p>
        </div>
        {data?.groups?.length > 0 && (
          <div className="flex flex-wrap items-center gap-1.5 text-xs">
            {[
              { key: "all", label: "All markets" },
              { key: "live", label: "Live" },
              { key: "onboarding", label: "Onboarding" },
              { key: "planned", label: "Planned" },
              { key: "paused", label: "Paused" },
            ].map((opt) => (
              <button
                key={opt.key}
                type="button"
                onClick={() => setLaunchFilter(opt.key)}
                className={`t4t-focus rounded-lg border px-2.5 py-1.5 font-medium ${
                  launchFilter === opt.key ? "border-foreground bg-foreground text-background" : "bg-card text-muted-foreground hover:text-foreground"
                }`}
              >
                {opt.label}
              </button>
            ))}
            <button
              type="button"
              onClick={() => setCollapsed(new Set())}
              className="t4t-focus ml-1 underline text-muted-foreground hover:text-foreground"
            >
              Expand all
            </button>
            <button
              type="button"
              onClick={() => setCollapsed(new Set((data.groups || []).map((g) => g.id)))}
              className="t4t-focus underline text-muted-foreground hover:text-foreground"
            >
              Collapse all
            </button>
          </div>
        )}
      </header>

      {loading && <p className="mt-4 text-sm text-muted-foreground">Loading locations…</p>}
      {error && <p className="mt-4 text-sm font-medium text-destructive" role="alert">{error}</p>}

      {data && !loading && (
        <>
          <section
            aria-label="Expansion gate"
            className="mt-4 rounded-xl border bg-muted/25 px-4 py-3 text-sm"
          >
            <strong>Expansion gate:</strong>{" "}
            {data.measurement.partners_required} active partners and {data.measurement.installs_required}{" "}
            completed referred installs in a full week. Measured week:{" "}
            {date(data.measurement.week_start)} to {date(data.measurement.week_end)}. Meeting the threshold
            never launches a city on its own.
          </section>

          {filteredGroups.length === 0 && (
            <p className="mt-4 text-sm text-muted-foreground">No market groups are configured yet.</p>
          )}

          <div className="mt-4 space-y-3">
            {filteredGroups.map((group) => {
              const isCollapsed = collapsed.has(group.id);
              return (
                <section
                  key={group.id}
                  aria-label={group.name}
                  className="overflow-hidden rounded-2xl border bg-card"
                >
                  <div className="flex flex-wrap items-start justify-between gap-2 bg-muted/25 px-4 py-3">
                    <div className="min-w-0">
                      <button
                        type="button"
                        onClick={() => toggleGroup(group.id)}
                        aria-expanded={!isCollapsed}
                        className="t4t-focus flex items-center gap-2 text-left text-base font-semibold"
                      >
                        <span aria-hidden="true" className="text-xs text-muted-foreground">
                          {isCollapsed ? "▶" : "▼"}
                        </span>
                        <span>{group.name}</span>
                        <span className="rounded-full border bg-background px-2 py-0.5 text-[11px] font-medium text-muted-foreground">
                          Tier {group.tier} · priority {group.priority}
                        </span>
                      </button>
                      <p className="mt-1 text-xs text-muted-foreground">
                        Tier {group.tier} · priority {group.priority} · planning estimate{" "}
                        {number(group.planning_prospect_count)} shops
                        {group.count_source ? ` · source: ${group.count_source}` : ""}
                        {group.count_verified_at ? ` · verified ${date(group.count_verified_at)}` : ""}
                      </p>
                    </div>
                    <p className="text-xs text-muted-foreground">
                      On file: <strong className="text-foreground">{number(group.totals.imported_prospects)}</strong> imported prospects
                      {" · "}<strong className="text-foreground">{number(group.totals.active_partners)}</strong> active partners
                      {" · "}<strong className="text-foreground">{number(group.totals.publishable_offers)}</strong> live offers
                      {" · "}<strong className="text-foreground">{number(group.totals.installs_last_week)}</strong> installs last week
                    </p>
                  </div>

                  {!isCollapsed && (
                    group.cities.length === 0 ? (
                      <p className="px-4 py-3 text-sm text-muted-foreground">No cities in this group yet.</p>
                    ) : (
                      <div className="overflow-x-auto">
                        <table className="w-full min-w-[44rem] border-collapse text-left text-xs sm:text-sm">
                          <thead className="border-y bg-secondary/30 text-[11px] uppercase tracking-wide text-muted-foreground">
                            <tr>
                              <th scope="col" className="px-4 py-2 font-medium">City</th>
                              <th scope="col" className="px-3 py-2 font-medium">Launch</th>
                              <th scope="col" className="px-3 py-2 font-medium">Prospects (imported / contacted)</th>
                              <th scope="col" className="px-3 py-2 font-medium">Active partners</th>
                              <th scope="col" className="px-3 py-2 font-medium">Live offers</th>
                              <th scope="col" className="px-3 py-2 font-medium">Installs last week</th>
                              <th scope="col" className="px-3 py-2 font-medium">Expansion</th>
                              <th scope="col" className="px-3 py-2 text-right font-medium">Work</th>
                            </tr>
                          </thead>
                          <tbody>
                            {group.cities.map((city) => (
                              <tr key={city.id} className="border-t align-top hover:bg-muted/20">
                                <td className="px-4 py-2 font-medium">
                                  {city.name}
                                  <div className="text-xs font-normal text-muted-foreground">{city.province}</div>
                                </td>
                                <td className="px-3 py-2">
                                  <span
                                    className={`inline-block rounded-full border px-2 py-0.5 text-[11px] font-semibold ${
                                      LAUNCH_TONE[city.launch_status] || LAUNCH_TONE.planned
                                    }`}
                                  >
                                    {city.launch_status}
                                  </span>
                                  {city.launch_status === "live" && city.launch_approved_by && (
                                    <div className="mt-0.5 text-[11px] text-muted-foreground">
                                      approved by {city.launch_approved_by}
                                      {city.launch_approved_at ? ` · ${date(city.launch_approved_at)}` : ""}
                                    </div>
                                  )}
                                </td>
                                <td className="px-3 py-2 tabular-nums">
                                  {number(city.imported_prospects)} / {number(city.contacted_prospects)}
                                </td>
                                <td className="px-3 py-2 tabular-nums font-medium">{number(city.active_partners)}</td>
                                <td className="px-3 py-2 tabular-nums">{number(city.publishable_offers)}</td>
                                <td className="px-3 py-2 tabular-nums">{number(city.installs_last_week)}</td>
                                <td className="px-3 py-2">
                                  <strong className="text-xs">{statusLabel[city.expansion.status] || city.expansion.status}</strong>
                                  <div className="text-xs text-muted-foreground">{city.expansion.sentence}</div>
                                </td>
                                <td className="whitespace-nowrap px-3 py-2 text-right text-xs">
                                  <Link
                                    to={`/admin/prospects?city=${city.slug}`}
                                    className="font-medium underline"
                                  >
                                    Call list
                                  </Link>
                                  {isOwner && (
                                    <button
                                      type="button"
                                      onClick={() => switchCity(city)}
                                      disabled={saving === city.slug}
                                      className="t4t-focus ml-3 font-medium underline disabled:opacity-50"
                                    >
                                      {isOpen(city) ? "Close city" : "Open city"}
                                    </button>
                                  )}
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    )
                  )}
                </section>
              );
            })}
          </div>
        </>
      )}
    </main>
  );
}
