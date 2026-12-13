import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import AdminNav from "@/components/admin/AdminNav";
import { adminGetShop } from "@/lib/shopsApi";
import { readiness } from "@/lib/shopReadiness";
import { readAdminToken } from "@/lib/adminSession";

const msg = (error) => {
  const d = error?.response?.data?.detail;
  if (error?.response?.status === 401) return "Admin token rejected.";
  if (error?.response?.status === 404) return "That shop is not in the directory.";
  return Array.isArray(d) ? d.join(" ") : typeof d === "string" ? d : "Request failed.";
};

const day = (iso) => (iso ? String(iso).slice(0, 10) : "—");
const money = (cents) =>
  typeof cents === "number" ? `$${(cents / 100).toLocaleString(undefined, { maximumFractionDigits: 0 })}` : "—";

function Count({ value, label }) {
  return (
    <div className="rounded-xl border border-muted px-3 py-2">
      <div className="text-2xl font-semibold tabular-nums" data-testid="shop-history-count">{value}</div>
      <div className="text-xs uppercase tracking-wide text-muted-foreground">{label}</div>
    </div>
  );
}

function Section({ title, note, children, testId }) {
  return (
    <section className="mt-8" data-testid={testId}>
      <h2 className="text-lg font-semibold">{title}</h2>
      {note ? <p className="mt-1 max-w-2xl text-sm text-muted-foreground">{note}</p> : null}
      <div className="mt-3">{children}</div>
    </section>
  );
}

// One shop, read as one shop. Counts come from rows and are defined in `shop_history`; the activity is the
// same audit trail the lead's own panel holds, so this page never becomes a second version of the truth.
// Read-only on purpose: capacity and status still have their single control on the supply list.
export default function AdminShopPage() {
  const { shopId } = useParams();
  const [token] = useState(readAdminToken);
  const [shop, setShop] = useState(null);
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    if (!token) {
      setNotice("Enter the admin token to open this shop.");
      return;
    }
    setBusy(true);
    setNotice("");
    try {
      setShop(await adminGetShop(token, shopId));
    } catch (error) {
      setNotice(msg(error));
      setShop(null);
    } finally {
      setBusy(false);
    }
  }, [token, shopId]);

  useEffect(() => { if (token) load(); /* eslint-disable-next-line */ }, [token, shopId]);

  const history = shop?.history;
  const counts = history?.counts || {};
  const check = shop ? readiness(shop) : null;

  return (
    <main className="mx-auto max-w-5xl px-4 py-8" data-testid="admin-shop-page">
      <meta name="robots" content="noindex" />
      <AdminNav />
      <Link to="/admin/shops" className="t4t-focus text-sm text-muted-foreground hover:text-foreground">
        ← All shops
      </Link>

      {notice ? <p className="mt-3 text-sm" data-testid="shop-history-notice">{notice}</p> : null}
      {busy && !shop ? <p className="mt-3 text-sm text-muted-foreground">Loading...</p> : null}

      {shop ? (
        <>
          <h1 className="mt-2 text-2xl font-semibold" data-testid="shop-history-name">
            {shop.name}
            <span className="ml-2 text-base font-normal text-muted-foreground">{shop.city || ""}</span>
          </h1>
          <p className="mt-1 max-w-2xl text-sm text-muted-foreground">
            {shop.status} · {shop.install_capacity_per_day ?? 0} installs a day ·{" "}
            {shop.showing} of {shop.active_offers} published price{shop.active_offers === 1 ? "" : "s"} showing
            to drivers{shop.went_live_at ? ` · live since ${day(shop.went_live_at)}` : ""}.
          </p>
          {shop.not_showing_reason ? (
            <p className="mt-1 text-sm font-medium text-amber-700">{shop.not_showing_reason}</p>
          ) : null}

          <Section
            testId="shop-readiness"
            title="Ready to receive leads"
            note="Four gates, each read from this shop's own record. A shop that passes all four can be sent a driver's request without anyone checking it by hand."
          >
            <p
              className={`text-sm font-medium ${check.ready ? "text-emerald-700" : "text-amber-700"}`}
              data-testid="shop-readiness-state"
            >
              {check.ready
                ? "Ready to receive leads."
                : `Not ready yet — ${check.passed} of ${check.gates.length} gates met.`}
            </p>
            <ul className="mt-2 space-y-1">
              {check.gates.map((gate) => (
                <li
                  key={gate.key}
                  className="flex flex-wrap items-baseline gap-2 rounded-lg border border-muted px-3 py-2 text-sm"
                  data-testid={`shop-readiness-${gate.key}`}
                >
                  <span
                    className={`text-xs font-semibold uppercase tracking-wide ${
                      gate.ok ? "text-emerald-700" : "text-amber-700"
                    }`}
                  >
                    {gate.ok ? "Met" : "Missing"}
                  </span>
                  <span className="font-medium">{gate.label}</span>
                  {gate.ok ? null : <span className="text-muted-foreground">{gate.why}</span>}
                </li>
              ))}
            </ul>
          </Section>

          <div className="mt-4 grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-6">
            <Count value={counts.open_requests || 0} label="Open requests" />
            <Count value={counts.asks_sent || 0} label="Asks sent" />
            <Count value={counts.quotes_sent || 0} label="Prices sent" />
            <Count value={counts.quotes_accepted || 0} label="Accepted" />
            <Count value={counts.bookings || 0} label="Booked" />
            <Count value={counts.installs || 0} label="Came in" />
          </div>

          <Section
            testId="shop-history-open"
            title="Open requests"
            note="Requests this shop is holding right now, oldest first. Opening one goes to the lead's own panel, which stays the only place a lead is changed."
          >
            {history?.open_leads?.length ? (
              <ul className="space-y-1">
                {history.open_leads.map((lead) => (
                  <li key={lead.id}>
                    <Link
                      to={`/admin/leads?lead=${lead.id}`}
                      className="t4t-focus flex flex-wrap items-baseline justify-between gap-2 rounded-lg border border-muted px-3 py-2 text-sm hover:border-foreground"
                    >
                      <span className="font-semibold tabular-nums">{lead.reference}</span>
                      <span className="text-muted-foreground">
                        {[lead.tire_size, lead.need_label, lead.status].filter(Boolean).join(" · ")}
                      </span>
                      <span className="text-xs text-muted-foreground">
                        {lead.asked_at ? `asked ${day(lead.asked_at)}` : `open since ${day(lead.created_at)}`}
                      </span>
                    </Link>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-sm text-muted-foreground" data-testid="shop-history-open-empty">
                Nothing with this shop right now.
              </p>
            )}
          </Section>

          <Section
            testId="shop-history-quotes"
            title="Recent prices"
            note="The last ten prices this shop stood behind, newest first. Accepted means the driver said yes; it is not a booking on its own."
          >
            {history?.recent_quotes?.length ? (
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead className="text-left text-xs uppercase tracking-wide text-muted-foreground">
                    <tr>
                      <th className="py-1 pr-3 font-medium">Request</th>
                      <th className="py-1 pr-3 font-medium">Size</th>
                      <th className="py-1 pr-3 font-medium">All-in</th>
                      <th className="py-1 pr-3 font-medium">Status</th>
                      <th className="py-1 font-medium">Sent</th>
                    </tr>
                  </thead>
                  <tbody>
                    {history.recent_quotes.map((quote) => (
                      <tr key={quote.id} className="border-t border-muted" data-testid="shop-history-quote">
                        <td className="py-1.5 pr-3 font-semibold tabular-nums">{quote.lead_reference}</td>
                        <td className="py-1.5 pr-3 text-muted-foreground">{quote.tire_size || "—"}</td>
                        <td className="py-1.5 pr-3 tabular-nums">{money(quote.price_all_in_cents)}</td>
                        <td className="py-1.5 pr-3 text-muted-foreground">
                          {quote.accepted_at ? "accepted" : quote.status}
                        </td>
                        <td className="py-1.5 text-muted-foreground">{day(quote.sent_at || quote.expires_at)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="text-sm text-muted-foreground" data-testid="shop-history-quotes-empty">
                No price has been sent for this shop yet.
              </p>
            )}
          </Section>

          <Section
            testId="shop-history-activity"
            title="Activity"
            note="The shop's own trail, newest first: every ask, answer, price and visit recorded against it."
          >
            {history?.activity?.length ? (
              <ol className="space-y-2">
                {history.activity.map((event, index) => (
                  <li key={`${event.at}-${event.type}-${index}`} className="border-l-2 border-muted pl-3">
                    <p className="text-sm">
                      <span className="font-medium">{event.label}</span>
                      <span className="text-muted-foreground"> · {event.lead_reference}</span>
                      <span className="ml-2 text-xs text-muted-foreground">{day(event.at)}</span>
                    </p>
                    {event.notes ? <p className="text-xs text-muted-foreground">{event.notes}</p> : null}
                  </li>
                ))}
              </ol>
            ) : (
              <p className="text-sm text-muted-foreground" data-testid="shop-history-activity-empty">
                Nothing has happened with this shop yet.
              </p>
            )}
          </Section>
        </>
      ) : null}
    </main>
  );
}
