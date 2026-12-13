import React, { useCallback, useEffect, useState } from "react";
import { adminLocations } from "../lib/locationsApi";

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

// Where we are, and whether the next city has been earned. Three numbers that must never blur: a
// supplied planning estimate, a real prospect on file, and an active partner shop.
export default function AdminLocationsPage() {
  const token = session()?.token;
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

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

  if (loading) return <p className="muted">Loading locations…</p>;

  return (
    <div>
      <header style={{ marginBottom: 16 }}>
        <h1 style={{ marginBottom: 4 }}>Locations</h1>
        <p className="muted" style={{ margin: 0 }}>
          Planning estimates are supplied figures, not partners. Imported prospects are shops on file we
          have not necessarily called. Active partners are real shops that can receive referrals. Demo
          shops, offers and installs are excluded from every count here.
        </p>
      </header>

      {error && <p className="error" role="alert">{error}</p>}

      {data && (
        <>
          <section aria-label="Expansion gate" style={{ marginBottom: 20 }}>
            <strong>Expansion gate:</strong>{" "}
            {data.measurement.partners_required} active partners and {data.measurement.installs_required}{" "}
            completed referred installs in a full week. Measured week:{" "}
            {date(data.measurement.week_start)} to {date(data.measurement.week_end)}. Meeting the threshold
            never launches a city on its own.
          </section>

          {data.groups.length === 0 && (
            <p className="muted">No market groups are configured yet.</p>
          )}

          {data.groups.map((group) => (
            <section key={group.id} style={{ marginBottom: 28 }} aria-label={group.name}>
              <h2 style={{ marginBottom: 2 }}>{group.name}</h2>
              <p className="muted" style={{ marginTop: 0 }}>
                Tier {group.tier} · priority {group.priority} · planning estimate{" "}
                {number(group.planning_prospect_count)} shops
                {group.count_source ? ` · source: ${group.count_source}` : ""}
                {group.count_verified_at ? ` · verified ${date(group.count_verified_at)}` : ""}
              </p>
              <p className="muted" style={{ marginTop: 0 }}>
                On file: {number(group.totals.imported_prospects)} imported prospects
                {" · "}{number(group.totals.active_partners)} active partners
                {" · "}{number(group.totals.publishable_offers)} live offers
                {" · "}{number(group.totals.installs_last_week)} installs last week
              </p>

              {group.cities.length === 0 ? (
                <p className="muted">No cities in this group yet.</p>
              ) : (
                <table style={{ width: "100%", borderCollapse: "collapse" }}>
                  <thead>
                    <tr style={{ textAlign: "left" }}>
                      <th scope="col">City</th>
                      <th scope="col">Launch</th>
                      <th scope="col">Prospects (imported / contacted)</th>
                      <th scope="col">Active partners</th>
                      <th scope="col">Live offers</th>
                      <th scope="col">Installs last week</th>
                      <th scope="col">Expansion</th>
                    </tr>
                  </thead>
                  <tbody>
                    {group.cities.map((city) => (
                      <tr key={city.id} style={{ borderTop: "1px solid #e5e7eb", verticalAlign: "top" }}>
                        <td>
                          {city.name}
                          <div className="muted" style={{ fontSize: 12 }}>{city.province}</div>
                        </td>
                        <td>
                          {city.launch_status}
                          {city.launch_status === "live" && city.launch_approved_by && (
                            <div className="muted" style={{ fontSize: 12 }}>
                              approved by {city.launch_approved_by}
                              {city.launch_approved_at ? ` · ${date(city.launch_approved_at)}` : ""}
                            </div>
                          )}
                        </td>
                        <td>{number(city.imported_prospects)} / {number(city.contacted_prospects)}</td>
                        <td>{number(city.active_partners)}</td>
                        <td>{number(city.publishable_offers)}</td>
                        <td>{number(city.installs_last_week)}</td>
                        <td>
                          <strong>{statusLabel[city.expansion.status] || city.expansion.status}</strong>
                          <div className="muted" style={{ fontSize: 12 }}>{city.expansion.sentence}</div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </section>
          ))}
        </>
      )}
    </div>
  );
}
