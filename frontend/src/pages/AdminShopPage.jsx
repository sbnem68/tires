import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import AdminNav from "@/components/admin/AdminNav";
import { welcomeSentNotice } from "@/lib/mailNotice";
import { adminGetShop, adminIssueIntakeLink, adminSendWelcome } from "@/lib/shopsApi";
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

const RUNG_TONE = {
  0: "border-muted bg-muted/40 text-muted-foreground",
  1: "border-sky-300 bg-sky-50 text-sky-900",
  2: "border-emerald-300 bg-emerald-50 text-emerald-900",
  3: "border-emerald-500 bg-emerald-100 text-emerald-950",
};

function Count({ value, label }) {
  return (
    <div className="rounded-xl border border-muted bg-card px-3 py-2">
      <div className="text-2xl font-semibold tabular-nums" data-testid="shop-history-count">{value}</div>
      <div className="text-xs uppercase tracking-wide text-muted-foreground">{label}</div>
    </div>
  );
}

function Section({ title, note, children, testId }) {
  return (
    <section className="rounded-2xl border bg-card p-4" data-testid={testId}>
      <h2 className="text-base font-semibold">{title}</h2>
      {note ? <p className="mt-0.5 text-xs text-muted-foreground">{note}</p> : null}
      <div className="mt-3">{children}</div>
    </section>
  );
}

// One shop, read as one shop: readiness gates, Earned Automation Ladder (Rung 0-3), counts, open
// requests, recent prices, and full activity trail.
export default function AdminShopPage() {
  const { shopId } = useParams();
  const [token] = useState(readAdminToken);
  const [shop, setShop] = useState(null);
  const [notice, setNotice] = useState("");
  const [linkBusy, setLinkBusy] = useState(false);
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

  const copyShopLink = async (url, label) => {
    if (!url) return;
    try {
      await navigator.clipboard.writeText(url);
      setNotice(`Copied ${label}.`);
    } catch {
      setNotice(`Could not copy ${label} automatically — copy it from the box below.`);
    }
  };

  const emailShopLink = async () => {
    if (!shop?.id || typeof adminSendWelcome !== "function") return;
    setLinkBusy(true);
    setNotice("");
    try {
      const sent = await adminSendWelcome(token, shop.id);
      await load();
      setNotice(welcomeSentNotice(sent, shop.email));
    } catch (error) {
      setNotice(msg(error));
    } finally {
      setLinkBusy(false);
    }
  };

  const rotateShopLink = async () => {
    if (!shop?.id || typeof adminIssueIntakeLink !== "function") return;
    setLinkBusy(true);
    setNotice("");
    try {
      await adminIssueIntakeLink(token, shop.id);
      await load();
      setNotice(shop.intake_url ? "New link issued. The old one stopped working." : "Link issued.");
    } catch (error) {
      setNotice(msg(error));
    } finally {
      setLinkBusy(false);
    }
  };

  const history = shop?.history;
  const counts = history?.counts || {};
  const response = history?.response || {};
  const check = shop ? readiness(shop) : null;
  const auto = shop?.automation;

  return (
    <main className="mx-auto max-w-6xl px-4 py-6" data-testid="admin-shop-page">
      <meta name="robots" content="noindex" />
      <AdminNav />
      <div className="flex flex-wrap items-center justify-between gap-2">
        <Link to="/admin/shops" className="t4t-focus text-sm text-muted-foreground hover:text-foreground">
          ← All shops
        </Link>
        {shop && (
          <div className="flex flex-wrap items-center gap-2 text-xs">
            {shop.phone && (
              <a href={`tel:${String(shop.phone).replace(/[^+\d]/g, "")}`} className="rounded-lg border px-2.5 py-1 font-medium underline">
                {shop.phone}
              </a>
            )}
            {shop.email && (
              <a href={`mailto:${shop.email}`} className="rounded-lg border px-2.5 py-1 underline">
                {shop.email}
              </a>
            )}
            <Link to={`/admin/shops?shop=${shop.id}`} className="rounded-lg border px-2.5 py-1 font-medium hover:border-foreground">
              Edit details &amp; link
            </Link>
          </div>
        )}
      </div>

      {notice ? <p className="mt-3 text-sm" data-testid="shop-history-notice">{notice}</p> : null}
      {busy && !shop ? <p className="mt-3 text-sm text-muted-foreground">Loading...</p> : null}

      {shop ? (
        <>
          <h1 className="mt-2 text-2xl font-semibold" data-testid="shop-history-name">
            {shop.name}
            <span className="ml-2 text-base font-normal text-muted-foreground">{shop.city || ""}</span>
          </h1>
          <p className="mt-1 max-w-3xl text-sm text-muted-foreground">
            {shop.status} · {shop.install_capacity_per_day ?? 0} installs a day ·{" "}
            {shop.showing} of {shop.active_offers} published price{shop.active_offers === 1 ? "" : "s"} showing
            to drivers{shop.went_live_at ? ` · live since ${day(shop.went_live_at)}` : ""}.
            {shop.address ? ` · ${shop.address}` : ""}
          </p>
          {shop.not_showing_reason ? (
            <p className="mt-1 text-sm font-medium text-amber-700">{shop.not_showing_reason}</p>
          ) : null}

          <div
            className="mt-4 flex flex-col gap-2 rounded-2xl border bg-card p-3.5 sm:flex-row sm:items-center sm:justify-between"
            data-testid="shop-history-link-controls"
          >
            <div className="min-w-0 flex-1">
              <p className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">Private shop link</p>
              <p className="mt-0.5 truncate font-mono text-xs text-foreground" data-testid="shop-history-link-url">
                {shop.intake_url || "No link issued yet"}
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-1.5 text-xs">
              {shop.intake_url && (
                <button
                  type="button"
                  onClick={() => copyShopLink(shop.intake_url, "shop link")}
                  className="t4t-btn-secondary t4t-focus min-h-9 px-2.5 text-xs"
                  data-testid="shop-history-copy-link"
                >
                  Copy link
                </button>
              )}
              {shop.start_url && (
                <button
                  type="button"
                  onClick={() => copyShopLink(shop.start_url, "setup link (/start)")}
                  className="t4t-focus min-h-9 rounded-lg border bg-background px-2.5 font-medium hover:border-foreground"
                  data-testid="shop-history-copy-start"
                >
                  Copy /start
                </button>
              )}
              {shop.email && typeof adminSendWelcome === "function" && (
                <button
                  type="button"
                  disabled={linkBusy}
                  onClick={emailShopLink}
                  className="t4t-btn-primary t4t-focus min-h-9 px-2.5 text-xs disabled:opacity-50"
                  data-testid="shop-history-send-link"
                >
                  {linkBusy ? "Sending…" : "Email link"}
                </button>
              )}
              {typeof adminIssueIntakeLink === "function" && (
                <button
                  type="button"
                  disabled={linkBusy}
                  onClick={rotateShopLink}
                  className="t4t-focus min-h-9 rounded-lg border bg-background px-2.5 font-medium hover:border-foreground disabled:opacity-50"
                  data-testid="shop-history-issue-link"
                >
                  {shop.intake_url ? "New link" : "Issue link"}
                </button>
              )}
            </div>
          </div>

          <div className="mt-4 grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-6">
            <Count value={counts.open_requests || 0} label="Open requests" />
            <Count value={counts.asks_sent || 0} label="Asks sent" />
            <Count value={counts.quotes_sent || 0} label="Prices sent" />
            <Count value={counts.quotes_accepted || 0} label="Accepted" />
            <Count value={counts.bookings || 0} label="Booked" />
            <Count value={counts.installs || 0} label="Came in" />
          </div>

          <div className="mt-5">
            <Section
              testId="shop-history-response"
              title="How this shop answers"
              note="Desk time only: Monday to Friday 08:00-17:00, Saturday 09:00-13:45. Inside the mark means answered within 90 desk minutes on a weekday or 45 on a Saturday."
            >
              {response.has_data ? (
                <>
                  <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
                    <Count value={response.asked || 0} label="Asked" />
                    <Count value={response.answered || 0} label="Answered" />
                    <Count value={response.not_answered || 0} label="Never answered" />
                    <Count value={response.moved_on || 0} label="Moved on" />
                  </div>
                  <p className="mt-3 text-sm" data-testid="shop-history-response-typical">
                    {response.typical_minutes === null || response.typical_minutes === undefined
                      ? "No typical time yet."
                      : `Typical answer: ${response.typical_label}.`}
                    {response.within_target_share === null || response.within_target_share === undefined
                      ? " No share inside the mark yet."
                      : ` ${response.within_target_share}% of answers came inside the mark.`}
                  </p>
                  {response.note ? (
                    <p
                      className="mt-1 text-xs text-muted-foreground"
                      data-testid="shop-history-response-note"
                    >
                      {response.note}
                    </p>
                  ) : null}
                </>
              ) : (
                <p className="text-sm text-muted-foreground" data-testid="shop-history-response-empty">
                  {response.note || "No data: this shop has never been asked about a request."}
                </p>
              )}
            </Section>
          </div>

          <div className={`mt-5 grid gap-4 ${auto ? "lg:grid-cols-2" : ""}`}>
            <Section
              testId="shop-readiness"
              title="Ready to receive leads"
              note="Four gates read from this shop's own record. Passing all four means it can take driver requests cleanly."
            >
              <p
                className={`text-sm font-medium ${check.ready ? "text-emerald-700" : "text-amber-700"}`}
                data-testid="shop-readiness-state"
              >
                {check.ready
                  ? "Ready to receive leads."
                  : `Not ready yet — ${check.passed} of ${check.gates.length} gates met.`}
              </p>
              <ul className="mt-2 space-y-1.5">
                {check.gates.map((gate) => (
                  <li
                    key={gate.key}
                    className="flex flex-wrap items-baseline gap-2 rounded-lg border border-muted px-3 py-1.5 text-sm"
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
                    {gate.ok ? null : <span className="text-xs text-muted-foreground">{gate.why}</span>}
                  </li>
                ))}
              </ul>
            </Section>

            {auto && (
              <Section
                testId="shop-automation"
                title="AI & Automation Readiness"
                note="Earned from live DB history (90-day response rate, fresh offers, and completed installs) — never guessed."
              >
                <div className="flex flex-wrap items-center gap-2">
                  <span
                    className={`rounded-full border px-2.5 py-0.5 text-xs font-semibold ${
                      RUNG_TONE[auto.rung] || RUNG_TONE[0]
                    }`}
                  >
                    {auto.rung_label || `Rung ${auto.rung}`}
                  </span>
                  {auto.eligible_for_auto_ask && (
                    <span className="rounded-full border border-emerald-300 bg-emerald-50 px-2 py-0.5 text-[11px] font-medium text-emerald-900">
                      Auto-ask eligible
                    </span>
                  )}
                </div>
                <dl className="mt-3 grid grid-cols-3 gap-2 text-xs">
                  <div className="rounded-lg border px-2.5 py-1.5">
                    <dt className="text-muted-foreground">90d answer rate</dt>
                    <dd className="mt-0.5 text-sm font-semibold tabular-nums">
                      {auto.metrics?.answer_rate_pct != null ? `${auto.metrics.answer_rate_pct}%` : "—"}
                    </dd>
                  </div>
                  <div className="rounded-lg border px-2.5 py-1.5">
                    <dt className="text-muted-foreground">Fresh offers</dt>
                    <dd className="mt-0.5 text-sm font-semibold tabular-nums">{auto.metrics?.fresh_offers ?? 0}</dd>
                  </div>
                  <div className="rounded-lg border px-2.5 py-1.5">
                    <dt className="text-muted-foreground">Stale asks &gt;24h</dt>
                    <dd className="mt-0.5 text-sm font-semibold tabular-nums">{auto.metrics?.stale_open_asks_24h ?? 0}</dd>
                  </div>
                </dl>
                {auto.next_rung_requires?.length > 0 && (
                  <div className="mt-3 text-xs text-muted-foreground">
                    <p className="font-semibold text-foreground">To earn the next automation rung:</p>
                    <ul className="mt-1 list-disc space-y-0.5 pl-4">
                      {auto.next_rung_requires.map((req) => (
                        <li key={req}>{req}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </Section>
            )}
          </div>

          <div className="mt-5 grid gap-4 lg:grid-cols-2 lg:items-start">
            <div className="space-y-4">
              <Section
                testId="shop-history-open"
                title="Open requests"
                note="Requests this shop is holding right now, oldest first."
              >
                {history?.open_leads?.length ? (
                  <ul className="space-y-1.5">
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
                note="The last ten prices this shop stood behind, newest first."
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
            </div>

            <Section
              testId="shop-history-activity"
              title="Activity"
              note="The shop's own trail, newest first: every ask, answer, price and visit recorded against it."
            >
              {history?.activity?.length ? (
                <ol className="max-h-96 space-y-2 overflow-y-auto pr-1">
                  {history.activity.map((event, index) => (
                    <li key={`${event.at}-${event.type}-${index}`} className="border-l-2 border-muted pl-3">
                      <p className="text-sm">
                        <span className="font-medium">{event.label}</span>
                        <span className="text-muted-foreground"> · {event.lead_reference}</span>
                        {event.actor ? <span className="text-xs text-muted-foreground"> · {event.actor}</span> : null}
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
          </div>
        </>
      ) : null}
    </main>
  );
}
