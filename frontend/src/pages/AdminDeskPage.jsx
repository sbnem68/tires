import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { welcomeSentNotice } from "@/lib/mailNotice";
import {
  adminAgentBriefing,
  adminAgentEvents,
  adminAskMessage,
  adminDesk,
  adminRunNudges,
  adminResolveDriverFollowup,
  adminRecoverWithdrawnBooking,
  adminRunReceipts,
  adminSendReceipt,
} from "@/lib/deskApi";
import { adminAskShop, adminAssignLead } from "@/lib/leadsApi";
import { adminApproveShopApplication } from "@/lib/prospectsApi";
import { adminSendWelcome } from "@/lib/shopsApi";
import AdminNav from "@/components/admin/AdminNav";
import ConversionPanel from "@/components/admin/ConversionPanel";
import TomorrowAppointments from "@/components/admin/TomorrowAppointments";
import EmailPanel from "@/components/admin/EmailPanel";
import { readAdminToken } from "@/lib/adminSession";
import { formatInstant } from "@/lib/dateTime";

const msg = (error) => {
  const detail = error?.response?.data?.detail;
  if (error?.response?.status === 401) return "Admin token rejected.";
  return Array.isArray(detail) ? detail.join(" ") : typeof detail === "string" ? detail : "Request failed.";
};

const money = (cents) =>
  typeof cents === "number" ? `$${(cents / 100).toLocaleString(undefined, { maximumFractionDigits: 0 })}` : "";

const clock = (minutes) => {
  if (minutes === null || minutes === undefined) return "";
  if (minutes < 60) return `${minutes}m`;
  const hours = Math.floor(minutes / 60);
  return hours < 24 ? `${hours}h` : `${Math.floor(hours / 24)}d`;
};

const shortTime = (iso) => formatInstant(iso);

// The worker writes short, technical reasons. An operator needs the next action, not the log line.
const FOLLOWUP_ACTIONS = {
  "Request changed; contact driver manually.":
    "The request changed before this could send — call the driver with the current status.",
  "Driver prefers phone/text or has no email; contact manually.":
    "This driver asked for a call or text — contact them that way.",
  "Real email transport is not configured; contact manually.":
    "Email isn’t set up to send — call the driver.",
  "Email attempt failed; see server logs.":
    "The update email didn’t send — call the driver.",
  "Provider did not accept the update; follow up manually.":
    "The email service refused the update — call the driver.",
  "Historical update: verify driver contact manually.":
    "From before this queue existed — confirm the driver was told.",
};
const followupAction = (error) => FOLLOWUP_ACTIONS[error] || (error ? "Contact the driver." : "Waiting for the update to send.");

const input = "t4t-focus min-h-10 w-full rounded-lg border bg-background px-3 text-sm";

function Count({ value, label, tone = "", active = false, onClick, more = false }) {
  // A bounded list must say when it is bounded. "100+" is the honest number when the queue has more
  // rows than the screen shows; a flat "100" tells an operator the work is finished when it is not.
  const shown = more ? `${value}+` : value;
  return (
    <button
      type="button"
      onClick={onClick}
      aria-pressed={active}
      title={more ? "More than this are waiting: the screen shows the first hundred." : undefined}
      className={`t4t-focus rounded-xl border px-3 py-2 text-left transition-colors ${
        active
          ? "border-foreground bg-foreground text-background"
          : `${tone || "border-muted"} bg-background hover:border-foreground/60`
      }`}
    >
      <div className="text-xl font-semibold tabular-nums sm:text-2xl" data-testid="desk-count-value">
        {shown}
      </div>
      <div className={`text-[11px] uppercase tracking-wide ${active ? "text-background/80" : "text-muted-foreground"}`}>
        {label}
      </div>
    </button>
  );
}

function Section({ title, note, badge, children, testId, compactEmpty = false }) {
  return (
    <section
      className={`rounded-2xl border bg-card ${compactEmpty ? "px-4 py-2.5" : "p-4"}`}
      data-testid={testId}
    >
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 className={compactEmpty ? "text-sm font-semibold text-muted-foreground" : "text-base font-semibold"}>
          {title}
        </h2>
        {badge ? (
          <span className="rounded-full border px-2 py-0.5 text-[11px] font-medium text-muted-foreground">
            {badge}
          </span>
        ) : null}
      </div>
      {!compactEmpty && note ? <p className="mt-1 text-xs leading-relaxed text-muted-foreground">{note}</p> : null}
      <div className={compactEmpty ? "mt-1" : "mt-3 space-y-2"}>{children}</div>
    </section>
  );
}

// The operator's command center. Compact 2-column layout so urgent driver inquiries, shop freshness
// maintenance, pending /for-shops applications, and AI/agent autopilot readiness all fit without endless
// vertical scrolling — whether tended daily by a human or supervised alongside an `agent` token.
export default function AdminDeskPage() {
  const [token] = useState(readAdminToken);
  const [city, setCity] = useState("");
  const [includeDemo, setIncludeDemo] = useState(null);
  const [focus, setFocus] = useState("all");
  const [day, setDay] = useState(null);
  const [briefing, setBriefing] = useState(null);
  const [feed, setFeed] = useState([]);
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [rowBusy, setRowBusy] = useState("");
  const [recovering, setRecovering] = useState("");
  const [recoverDriver, setRecoverDriver] = useState(false);
  const [recoverShop, setRecoverShop] = useState(false);
  const [recoverNote, setRecoverNote] = useState("");
  const [copied, setCopied] = useState("");
  const [receiptResult, setReceiptResult] = useState(null);
  const [nudgePreview, setNudgePreview] = useState(null);
  const [showPlaybook, setShowPlaybook] = useState(false);

  const load = useCallback(async (demoOverride = includeDemo) => {
    if (!token) {
      setNotice("Enter the admin token to open the desk.");
      return;
    }
    setBusy(true);
    setNotice("");
    try {
      const [deskData, briefData, feedData] = await Promise.all([
        typeof demoOverride === "boolean"
          ? adminDesk(token, city, demoOverride)
          : adminDesk(token, city),
        typeof adminAgentBriefing === "function"
          ? adminAgentBriefing(token, city).catch(() => null)
          : Promise.resolve(null),
        typeof adminAgentEvents === "function"
          ? adminAgentEvents(token, 12).catch(() => null)
          : Promise.resolve(null),
      ]);
      setDay(deskData);
      if (briefData) setBriefing(briefData);
      if (feedData?.events) setFeed(feedData.events);
    } catch (error) {
      setNotice(msg(error));
    } finally {
      setBusy(false);
    }
  }, [token, city, includeDemo]);

  useEffect(() => {
    if (token) load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (day && token) load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [city]);

  const toggleFocus = (key) => setFocus((current) => (current === key ? "all" : key));
  const showBucket = (key) => focus === "all" || focus === key;

  const copyAsk = async (item) => {
    try {
      const shopId = item.recommended?.shop_id || "";
      const message = await adminAskMessage(token, item.lead_id, shopId);
      const text = message?.text || "";
      if (navigator.clipboard?.writeText) await navigator.clipboard.writeText(text);
      setCopied(item.lead_id);
      setNotice(`Copied the words for ${message?.shop_name || "this shop"}. Send them however you like.`);
    } catch (error) {
      setNotice(msg(error));
    }
  };

  const assignAndAsk = async (item) => {
    if (!item.recommended?.shop_id || typeof adminAssignLead !== "function" || typeof adminAskShop !== "function") return;
    setRowBusy(`ask-${item.lead_id}`);
    setNotice("");
    try {
      await adminAssignLead(token, item.lead_id, {
        shop_id: item.recommended.shop_id,
        offer_id: item.recommended.offer_id,
      });
      await adminAskShop(token, item.lead_id, {});
      await load();
      setNotice(`Assigned and sent availability check to ${item.recommended.shop_name} for ${item.reference}.`);
    } catch (error) {
      setNotice(msg(error));
    } finally {
      setRowBusy("");
    }
  };

  const assignAlternative = async (item, choice) => {
    if (!choice?.shop_id || typeof adminAssignLead !== "function") return;
    setRowBusy(`alt-${item.lead_id}-${choice.shop_id}`);
    setNotice("");
    try {
      await adminAssignLead(token, item.lead_id, {
        shop_id: choice.shop_id,
        offer_id: choice.offer_id,
      });
      await load();
      setNotice(`Reassigned ${item.reference} to ${choice.shop_name}. Open the request to send the ask.`);
    } catch (error) {
      setNotice(msg(error));
    } finally {
      setRowBusy("");
    }
  };

  const assignAndAskAlternative = async (item, choice) => {
    if (!choice?.shop_id || typeof adminAssignLead !== "function" || typeof adminAskShop !== "function") return;
    setRowBusy(`alt-ask-${item.lead_id}-${choice.shop_id}`);
    setNotice("");
    try {
      await adminAssignLead(token, item.lead_id, {
        shop_id: choice.shop_id,
        offer_id: choice.offer_id,
      });
      await adminAskShop(token, item.lead_id, {});
      await load();
      setNotice(`Reassigned and sent availability check to ${choice.shop_name} for ${item.reference}.`);
    } catch (error) {
      setNotice(msg(error));
    } finally {
      setRowBusy("");
    }
  };

  const startRecovery = (leadId) => {
    setRecovering(leadId);
    setRecoverDriver(false);
    setRecoverShop(false);
    setRecoverNote("");
  };
  const cancelRecovery = () => {
    setRecovering("");
    setRecoverNote("");
  };

  const recoverBooking = async (item) => {
    const note = recoverNote.trim();
    if (!recoverDriver || !recoverShop || !note) return;
    setRowBusy(`recover-${item.lead_id}`);
    try {
      await adminRecoverWithdrawnBooking(token, item.lead_id, note,
        { driverContacted: recoverDriver, shopContacted: recoverShop });
      await load();
      setNotice("Previous booking reconciled. You can now select another option.");
      cancelRecovery();
    } catch (error) { setNotice(msg(error)); }
    finally { setRowBusy(""); }
  };

  const resolveFollowup = async (item) => {
    const note = window.prompt("How and when did you contact the driver? Record the outcome.");
    if (note === null) return;
    if (!note.trim()) {
      setNotice("A note about the driver contact is required before this follow-up can close.");
      return;
    }
    setRowBusy(`followup-${item.id}`);
    try {
      await adminResolveDriverFollowup(token, item.id, note.trim());
      await load();
      setNotice(`Contact recorded for ${item.reference}.`);
    } catch (error) { setNotice(msg(error)); }
    finally { setRowBusy(""); }
  };

  const sendShopLink = async (shop) => {
    if (typeof adminSendWelcome !== "function") return;
    setRowBusy(`nudge-${shop.shop_id}`);
    setNotice("");
    try {
      const sent = await adminSendWelcome(token, shop.shop_id);
      await load();
      setNotice(welcomeSentNotice(sent, shop.email || shop.shop_name));
    } catch (error) {
      setNotice(msg(error));
    } finally {
      setRowBusy("");
    }
  };

  const sendReceipts = async () => {
    setBusy(true);
    setNotice("");
    try {
      const result = await adminRunReceipts(token, city, true);
      setReceiptResult(result);
      await load();
      setNotice(
        result.sent_count
          ? `Sent ${result.sent_count} receipt${result.sent_count === 1 ? "" : "s"}.`
          : "Nothing was due, so nothing was sent."
      );
    } catch (error) {
      setNotice(msg(error));
    } finally {
      setBusy(false);
    }
  };

  const sendOne = async (shop) => {
    setBusy(true);
    try {
      await adminSendReceipt(token, shop.shop_id);
      await load();
      setNotice(`Receipt sent to ${shop.shop_name}.`);
    } catch (error) {
      setNotice(msg(error));
    } finally {
      setBusy(false);
    }
  };

  const previewNudges = async () => {
    if (typeof adminRunNudges !== "function") return;
    setRowBusy("nudges");
    setNotice("");
    try {
      const res = await adminRunNudges(token, false);
      setNudgePreview(res);
    } catch (error) {
      setNotice(msg(error));
    } finally {
      setRowBusy("");
    }
  };

  const sendNudges = async () => {
    if (typeof adminRunNudges !== "function") return;
    setRowBusy("nudges");
    setNotice("");
    try {
      const res = await adminRunNudges(token, true);
      setNudgePreview(null);
      await load();
      const count = res?.sent_count ?? res?.sent?.length ?? 0;
      setNotice(count ? `Sent ${count} shop reminder${count === 1 ? "" : "s"}.` : "No reminders needed sending.");
    } catch (error) {
      setNotice(msg(error));
    } finally {
      setRowBusy("");
    }
  };

  const approvePendingApp = async (app) => {
    if (typeof adminApproveShopApplication !== "function") return;
    setRowBusy(`app-${app.id}`);
    setNotice("");
    try {
      const res = await adminApproveShopApplication(token, app.id, {});
      await load();
      setNotice(`Approved ${res.shop?.name}. Welcome link ready: ${res.shop?.start_url || res.shop?.intake_url}`);
    } catch (error) {
      setNotice(msg(error));
    } finally {
      setRowBusy("");
    }
  };

  const copyBriefingJson = async () => {
    if (!briefing) return;
    const text = JSON.stringify(briefing, null, 2);
    if (navigator.clipboard?.writeText) await navigator.clipboard.writeText(text);
    setNotice("Copied live agent briefing JSON (/api/admin/agent/briefing).");
  };

  const counts = day?.counts || {};
  const truncated = day?.truncated || {};
  // The chase list is the part of "with a shop" that needs a call, so it shares the truncation fact.
  const awaitingTruncated = Boolean(truncated.awaiting_shop);
  const pendingApps = briefing?.pending_shop_applications || [];
  const pendingDraftOffers = briefing?.counts?.pending_draft_offers || 0;
  const acceptedToBook = day?.accepted_to_book || [];
  const phoneQuotes = day?.phone_quotes || [];
  const visitsToReconcile = day?.visits_to_reconcile || [];
  const emailHealth = briefing?.email_transport;
  const autoEligible = (briefing?.action_items || []).filter((item) => item.automation_eligible).length;
  const humanItems = (briefing?.action_items || []).filter((item) => !item.automation_eligible).length;

  return (
    <main className="mx-auto max-w-6xl px-4 py-6">
      <meta name="robots" content="noindex" />
      <AdminNav />

      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Today</h1>
          <p className="mt-0.5 max-w-2xl text-sm text-muted-foreground">
            Every request here is a driver with a size, a budget and a day, and a shop with a price for it.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <input
            className={`${input} sm:w-44`}
            placeholder="City (blank = all)"
            value={city}
            onChange={(event) => setCity(event.target.value)}
          />
          <label className="inline-flex min-h-10 cursor-pointer items-center gap-1.5 rounded-lg border px-2.5 text-xs font-medium text-muted-foreground">
            <input
              type="checkbox"
              checked={includeDemo !== null ? includeDemo : Boolean(day?.include_demo)}
              onChange={(event) => {
                const next = event.target.checked;
                setIncludeDemo(next);
                load(next);
              }}
              data-testid="desk-include-demo"
            />
            Show demo
          </label>
          <button
            type="button"
            onClick={() => setShowPlaybook((v) => !v)}
            className="t4t-focus min-h-10 rounded-lg border bg-background px-3 text-xs font-medium hover:border-foreground"
            aria-expanded={showPlaybook}
            data-testid="desk-playbook-toggle"
          >
            {showPlaybook ? "Hide playbook" : "Desk playbook"}
          </button>
          <button
            type="button"
            onClick={() => load()}
            disabled={busy}
            className="t4t-focus min-h-10 rounded-lg bg-foreground px-4 text-sm font-medium text-background disabled:opacity-50"
          >
            {busy ? "Loading..." : "Open the desk"}
          </button>
        </div>
      </div>

      {showPlaybook && (
        <section
          className="mt-3 rounded-2xl border border-[hsl(var(--t4t-cta))]/30 bg-[hsl(var(--t4t-wash-1))] p-4 text-xs"
          data-testid="desk-playbook"
        >
          <p className="font-bold text-foreground">Daily relay rhythm (top to bottom)</p>
          <ol className="mt-2 grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
            <li className="rounded-xl border bg-background p-2.5">
              <span className="font-semibold text-foreground">1. Fresh checks &amp; Calls now</span>
              <p className="mt-0.5 text-muted-foreground">Warmest revenue first. Call quiet shops after 90m; after 4h rescue to a backup partner in one click.</p>
            </li>
            <li className="rounded-xl border bg-background p-2.5">
              <span className="font-semibold text-foreground">2. Gone &amp; Alternatives</span>
              <p className="mt-0.5 text-muted-foreground">Reassign sold-out sets immediately or send the shop’s counter-offer before the driver leaves.</p>
            </li>
            <li className="rounded-xl border bg-background p-2.5">
              <span className="font-semibold text-foreground">3. To send (bay-aware)</span>
              <p className="mt-0.5 text-muted-foreground">Open-bay shops with fewest turns lead automatically. Send the blind ask; never share driver contact pre-booking.</p>
            </li>
            <li className="rounded-xl border bg-background p-2.5">
              <span className="font-semibold text-foreground">4. Supply &amp; Receipts</span>
              <p className="mt-0.5 text-muted-foreground">Onboard new shops on the call (Send the link now), nudge fading prices weekly, and send Monday receipts.</p>
            </li>
          </ol>
        </section>
      )}

      {/* Compact health strip so delivery issues and inbound shops never hide at the bottom of the page */}
      {briefing && (
        <div
          className="mt-3 flex flex-wrap items-center gap-2 rounded-xl border bg-muted/25 px-3 py-2 text-xs"
          data-testid="desk-health-strip"
        >
          {emailHealth && (
            <Link
              to="/admin/settings"
              className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 font-medium ${
                emailHealth.can_deliver
                  ? "border-emerald-300 bg-emerald-50 text-emerald-900"
                  : "border-amber-300 bg-amber-50 text-amber-900"
              }`}
            >
              <span
                className={`h-1.5 w-1.5 rounded-full ${emailHealth.can_deliver ? "bg-emerald-600" : "bg-amber-600"}`}
              />
              {emailHealth.can_deliver
                ? `Email live (${emailHealth.transport})`
                : emailHealth.configured && emailHealth.last_test_ok === false
                  ? `Email failing (${emailHealth.transport}) — fix`
                  : emailHealth.configured
                    ? `Email unverified (${emailHealth.transport}) — test`
                    : `Email not delivering (${emailHealth.transport}) — connect`}
            </Link>
          )}
          <span className="rounded-full border bg-background px-2.5 py-0.5 text-muted-foreground">
            Autopilot: <strong className="text-foreground">{autoEligible}</strong> agent-ready ·{" "}
            <strong className="text-foreground">{humanItems}</strong> human
          </span>
          {pendingApps.length > 0 && (
            <Link
              to="/admin/prospects"
              className="rounded-full border border-[hsl(var(--t4t-cta))]/40 bg-[hsl(var(--t4t-wash-1))] px-2.5 py-0.5 font-semibold text-[hsl(var(--t4t-cta))]"
            >
              {pendingApps.length} new shop {pendingApps.length === 1 ? "application" : "applications"}
            </Link>
          )}
          {pendingDraftOffers > 0 && (
            <Link
              to="/admin/offers?status=draft"
              className="rounded-full border border-amber-400/60 bg-amber-50 px-2.5 py-0.5 font-semibold text-amber-950"
              data-testid="desk-draft-offers-pill"
            >
              {pendingDraftOffers} draft {pendingDraftOffers === 1 ? "price" : "prices"} waiting
            </Link>
          )}
          {briefing.missed_demand_top && (
            <Link
              to="/admin/missed-demand"
              className="ml-auto hidden text-muted-foreground underline hover:text-foreground lg:inline"
            >
              Top gap: {briefing.missed_demand_top.tire_size} in {briefing.missed_demand_top.city} ({briefing.missed_demand_top.drivers})
            </Link>
          )}
        </div>
      )}

      {notice ? (
        <p className="mt-3 rounded-lg border bg-muted/40 px-3 py-2 text-sm font-medium" data-testid="desk-notice">
          {notice}
        </p>
      ) : null}

      {day?.notification_attention?.count > 0 && (
        <section role="status" className="mt-3 rounded-lg border border-destructive/40 bg-background px-3 py-3 text-sm" data-testid="desk-notification-attention">
          <p className="font-semibold">{day.notification_attention.count} saved request{day.notification_attention.count === 1 ? " needs" : "s need"} email attention</p>
          <p className="mt-1 text-muted-foreground">The requests are saved. Check the email log and retry worker; follow up with drivers as needed.</p>
          <div className="mt-2 flex flex-wrap gap-3">
            {day.notification_attention.leads.map((item) => (
              <Link className="underline" key={item.lead_id} to={`/admin/leads?lead=${item.lead_id}`}>Open {item.reference}</Link>
            ))}
          </div>
        </section>
      )}

      <TomorrowAppointments token={token} />

      {day?.unquoted_confirmations?.length > 0 && (
        <section className="mt-3 rounded-lg border bg-background p-3 text-sm" data-testid="desk-unquoted-confirmations">
          <p className="font-semibold">Shop confirmed; the driver still needs a quote</p>
          <p className="mt-1 text-muted-foreground">Review the confirmed set and fitment before sending a price.</p>
          {day.unquoted_confirmations.map((item) => (
            <Link className="mr-3 underline" key={item.lead_id} to={`/admin/leads?lead=${item.lead_id}`}>Open {item.reference}</Link>
          ))}
        </section>
      )}

      {day?.driver_followups?.length > 0 && (
        <section className="mt-3 rounded-lg border border-destructive/40 bg-background p-3 text-sm" data-testid="desk-driver-followups">
          <h2 className="font-semibold">Driver updates requiring follow-up</h2>
          <p className="mt-1 text-muted-foreground">These remain here after reassignment until the provider accepts the update or you record contact.</p>
          {day.driver_followups.map((item) => (
            <div key={item.id} className="mt-2 flex flex-wrap items-center gap-3">
              <Link className="underline" to={`/admin/leads?lead=${item.lead_id}`}>Open {item.reference}</Link>
              <span title={item.last_error || undefined}>{item.was_booked ? "Previously booked · " : ""}{item.contact_method || "email"} · {followupAction(item.last_error)}</span>
              <button type="button" className="t4t-btn-secondary" disabled={rowBusy === `followup-${item.id}`}
                onClick={() => resolveFollowup(item)}>Record driver contact</button>
            </div>
          ))}
        </section>
      )}

      {day ? (
        <>
          <div className="mt-4 rounded-2xl border border-muted bg-muted/20 p-4">
            <div className="flex flex-wrap items-baseline justify-between gap-2">
              <p className="text-base font-semibold sm:text-lg" data-testid="desk-headline">{day.headline}</p>
              {focus !== "all" && (
                <button
                  type="button"
                  onClick={() => setFocus("all")}
                  className="t4t-focus text-xs font-medium underline"
                >
                  Show all buckets
                </button>
              )}
            </div>
            <div className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-4 lg:grid-cols-7">
              <Count
                value={counts.recheck || 0}
                label="Fresh checks"
                tone="border-primary/40"
                active={focus === "recheck"}
                onClick={() => toggleFocus("recheck")}
              />
              <Count
                value={counts.chase || 0}
                more={awaitingTruncated}
                label="Calls now"
                tone="border-destructive/40"
                active={focus === "chase"}
                onClick={() => toggleFocus("chase")}
              />
              <Count
                value={counts.gone || 0}
                label="Said gone"
                tone="border-amber-500/40"
                active={focus === "gone"}
                onClick={() => toggleFocus("gone")}
              />
              <Count
                value={counts.waiting || 0}
                label="To send"
                active={focus === "waiting"}
                onClick={() => toggleFocus("waiting")}
              />
              <Count
                value={counts.awaiting_shop || 0}
                more={awaitingTruncated}
                label="With a shop"
                active={focus === "awaiting"}
                onClick={() => toggleFocus("awaiting")}
              />
              <Count
                value={counts.nudge || 0}
                label="Prices fading"
                active={focus === "nudge"}
                onClick={() => toggleFocus("nudge")}
              />
              <Count
                value={counts.receipts_due || 0}
                label="Receipts owed"
                active={focus === "receipts"}
                onClick={() => toggleFocus("receipts")}
              />
            </div>
          </div>

          {(acceptedToBook.length > 0 || phoneQuotes.length > 0 || visitsToReconcile.length > 0) && (
            <div className="mt-4 space-y-3" data-testid="desk-revenue-alerts">
              {acceptedToBook.length > 0 && (
                <Section
                  title="Accepted quotes — book & release now"
                  testId="desk-accepted-book"
                  badge={`${acceptedToBook.length} ready to book`}
                  note="Driver accepted the confirmed price and is waiting for the shop name, street address, and Arrival Code."
                >
                  <div className="space-y-2">
                    {acceptedToBook.map((item) => (
                      <div
                        key={item.lead_id}
                        className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-emerald-400/60 bg-emerald-50/40 p-3 text-sm"
                      >
                        <div className="min-w-0">
                          <p className="font-semibold text-foreground">
                            {item.reference} · {item.shop_name || "Assigned shop"} · {item.tire_size} · {money(item.price_all_in_cents)} all-in
                          </p>
                          <p className="text-xs text-muted-foreground">
                            {item.city ? `${item.city} · ` : ""}Accepted {clock(item.waiting_minutes)} ago
                            {item.timing_note ? ` · Driver timing: “${item.timing_note}”` : ""}
                          </p>
                        </div>
                        <Link
                          to={`/admin/leads?lead=${item.lead_id}`}
                          className="t4t-btn-primary t4t-focus min-h-9 px-3.5 text-xs font-semibold"
                        >
                          Book &amp; send Arrival Code
                        </Link>
                      </div>
                    ))}
                  </div>
                </Section>
              )}

              {phoneQuotes.length > 0 && (
                <Section
                  title="Confirmed — needs phone or text quote"
                  testId="desk-phone-quotes"
                  badge={`${phoneQuotes.length} no email`}
                  note="The shop confirmed, but the driver chose text or call with no email address on file. Open the lead to copy the quote link."
                >
                  <div className="space-y-2">
                    {phoneQuotes.map((item) => (
                      <div
                        key={item.lead_id}
                        className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-amber-400/60 bg-amber-50/40 p-3 text-sm"
                      >
                        <div className="min-w-0">
                          <p className="font-semibold text-foreground">
                            {item.reference} · {item.shop_name || "Assigned shop"} · {item.tire_size} · {money(item.price_all_in_cents)} all-in
                          </p>
                          <p className="text-xs text-muted-foreground">
                            {item.city ? `${item.city} · ` : ""}Prefers {item.contact_method || "phone"} · Confirmed {clock(item.waiting_minutes)} ago
                          </p>
                        </div>
                        <Link
                          to={`/admin/leads?lead=${item.lead_id}`}
                          className="t4t-btn-secondary t4t-focus min-h-9 px-3.5 text-xs font-semibold"
                        >
                          Open &amp; copy quote link
                        </Link>
                      </div>
                    ))}
                  </div>
                </Section>
              )}

              {visitsToReconcile.length > 0 && (
                <Section
                  title="Visits to reconcile & check-in flags"
                  testId="desk-visits-reconcile"
                  badge={`${visitsToReconcile.length} to close`}
                  note="Booked visits past appointment time without a recorded install outcome, plus any post-visit driver check-in discrepancies."
                >
                  <div className="space-y-2">
                    {visitsToReconcile.map((item) => (
                      <div
                        key={item.lead_id}
                        className={`flex flex-wrap items-center justify-between gap-2 rounded-xl border p-3 text-sm ${
                          item.discrepancy ? "border-destructive/50 bg-destructive/5" : "bg-background"
                        }`}
                      >
                        <div className="min-w-0">
                          <p className="font-semibold text-foreground">
                            {item.arrival_reference || item.reference} · {item.shop_name || "Shop"} · {item.tire_size}
                            {item.discrepancy ? " · Check-in flag" : ""}
                          </p>
                          <p className="text-xs text-muted-foreground">
                            {item.why_now}
                            {item.checkin_note ? ` — “${item.checkin_note}”` : ""}
                          </p>
                        </div>
                        <Link
                          to={`/admin/leads?lead=${item.lead_id}`}
                          className="t4t-btn-secondary t4t-focus min-h-9 px-3.5 text-xs font-semibold"
                        >
                          Record visit outcome
                        </Link>
                      </div>
                    ))}
                  </div>
                </Section>
              )}
            </div>
          )}

          {/* 2-column command center: Driver revenue actions on left, Shop value & Autopilot on right */}
          <div className="mt-5 grid gap-4 lg:grid-cols-[1.35fr_1fr] lg:items-start">
            <div className="space-y-4">
              {showBucket("recheck") && (
                <Section
                  title="Asked for a fresh check"
                  testId="desk-recheck"
                  badge={day.recheck.length > 0 ? `${day.recheck.length} urgent` : undefined}
                  compactEmpty={day.recheck.length === 0}
                  note="A driver opened a price we sent and asked us to make it true again. Warmest item on the board."
                >
                  {day.recheck.length === 0 ? (
                    <p className="text-xs text-muted-foreground">Nobody has asked for a re-check.</p>
                  ) : (
                    day.recheck.map((item) => (
                      <div key={item.lead_id} className="rounded-xl border border-primary/40 bg-primary/5 p-3">
                        <div className="flex flex-wrap items-baseline justify-between gap-2">
                          <p className="text-sm font-semibold">
                            {item.reference}
                            {item.tire_size ? ` · ${item.tire_size}` : ""}
                            {item.price_all_in_cents ? ` · ${money(item.price_all_in_cents)} all-in` : ""}
                          </p>
                          <span className="text-xs text-muted-foreground">waiting {clock(item.waiting_minutes)}</span>
                        </div>
                        <p className="mt-1 text-xs text-muted-foreground">
                          {[item.shop_name, item.city, item.why_now].filter(Boolean).join(" · ")}
                        </p>
                        <div className="mt-2 flex flex-wrap gap-3 text-xs font-medium">
                          {item.shop_phone ? (
                            <a className="underline" href={`tel:${item.shop_phone}`}>{item.shop_phone}</a>
                          ) : null}
                          <Link className="underline" to={`/admin/leads?lead=${item.lead_id}`}>
                            Make the price true again
                          </Link>
                        </div>
                      </div>
                    ))
                  )}
                </Section>
              )}

              {showBucket("chase") && (
                <Section
                  title="Call now"
                  testId="desk-chase"
                  badge={day.chase.length > 0 ? `${day.chase.length} overdue` : undefined}
                  compactEmpty={day.chase.length === 0}
                  note="Asked and quiet. A second email rarely works; a quick phone call closes the loop."
                >
                  {day.chase.length === 0 ? (
                    <p className="text-xs text-muted-foreground">Nobody is waiting on a phone call.</p>
                  ) : (
                    day.chase.map((item) => (
                      <div key={item.lead_id} className="rounded-xl border border-destructive/40 bg-destructive/5 p-3">
                        <div className="flex flex-wrap items-baseline justify-between gap-2">
                          <p className="text-sm font-semibold">
                            {item.shop_name} &middot; {item.reference}
                          </p>
                          <span className="flex items-center gap-1.5 text-xs font-medium text-destructive">
                            {item.escalate && (
                              <span
                                className="rounded-full bg-destructive px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide text-destructive-foreground"
                                data-testid="desk-chase-escalate"
                              >
                                4h+ rescue
                              </span>
                            )}
                            {typeof item.desk_minutes === "number"
                              ? `quiet ${clock(item.desk_minutes)} of desk time`
                              : "not sent yet"}
                          </span>
                        </div>
                        <p className="mt-1 text-xs text-muted-foreground">
                          {item.tire_size} &middot; {item.need} &middot; {item.why_now}
                        </p>
                        <div className="mt-2 flex flex-wrap items-center gap-3 text-xs font-medium">
                          {item.shop_phone ? (
                            <a
                              className="inline-flex min-h-8 items-center rounded-lg border bg-background px-2.5 underline"
                              href={`tel:${item.shop_phone}`}
                            >
                              {item.shop_phone}
                            </a>
                          ) : (
                            <span className="text-muted-foreground">No number on file — email or visit.</span>
                          )}
                          <Link
                            className="inline-flex min-h-8 items-center rounded-lg bg-foreground px-3 text-background"
                            to={`/admin/leads?lead=${item.lead_id}`}
                          >
                            Record the answer
                          </Link>
                        </div>
                        {item.next_shop_note && (
                          <p
                            className="mt-2 text-xs font-medium text-destructive"
                            data-testid="desk-chase-no-alternative"
                          >
                            {item.next_shop_note}
                          </p>
                        )}
                        {item.alternatives?.length > 0 && (
                          <ul className="mt-2.5 space-y-1.5 border-t border-destructive/20 pt-2 text-xs" data-testid="desk-chase-alternatives">
                            {item.alternatives.map((choice) => (
                              <li key={choice.shop_id} className="flex flex-wrap items-center justify-between gap-2">
                                <span className="flex flex-wrap items-center gap-1.5">
                                  <span>
                                    Backup: <span className="font-semibold">{choice.shop_name}</span>{" "}
                                    {money(choice.price_all_in_cents)} all-in
                                    {choice.brand ? ` · ${choice.brand}` : ""}
                                  </span>
                                  {choice.install_capacity_per_day > 0 && (
                                    <span
                                      className={`rounded-full border px-1.5 py-0.2 text-[10px] font-medium ${
                                        choice.at_capacity_today
                                          ? "border-amber-400 bg-amber-50 text-amber-900"
                                          : "bg-background text-muted-foreground"
                                      }`}
                                      data-testid="desk-bay-load"
                                    >
                                      {choice.at_capacity_today
                                        ? `Full today (${choice.booked_today ?? 0}/${choice.install_capacity_per_day})`
                                        : `${choice.booked_today ?? 0}/${choice.install_capacity_per_day} today`}
                                    </span>
                                  )}
                                </span>
                                {typeof adminAssignLead === "function" && (
                                  <span className="inline-flex items-center gap-1.5">
                                    {typeof adminAskShop === "function" && (
                                      <button
                                        type="button"
                                        disabled={rowBusy === `alt-ask-${item.lead_id}-${choice.shop_id}`}
                                        onClick={() => assignAndAskAlternative(item, choice)}
                                        className="t4t-focus rounded-md bg-foreground px-2 py-0.5 text-[11px] font-medium text-background disabled:opacity-50"
                                        data-testid="desk-chase-reassign-ask"
                                      >
                                        {rowBusy === `alt-ask-${item.lead_id}-${choice.shop_id}` ? "Sending…" : "Ask the next shop"}
                                      </button>
                                    )}
                                    <button
                                      type="button"
                                      disabled={rowBusy === `alt-${item.lead_id}-${choice.shop_id}`}
                                      onClick={() => assignAlternative(item, choice)}
                                      className="t4t-focus rounded-md border bg-background px-2 py-0.5 text-[11px] font-medium hover:border-foreground"
                                      data-testid="desk-chase-reassign"
                                    >
                                      Reassign next
                                    </button>
                                  </span>
                                )}
                              </li>
                            ))}
                          </ul>
                        )}
                      </div>
                    ))
                  )}
                </Section>
              )}

              {showBucket("gone") && day.gone.length > 0 ? (
                <Section
                  title="The shop said gone"
                  testId="desk-gone"
                  badge={`${day.gone.length} to rescue`}
                  note="Closest alternatives with the shop that said no excluded. Reassign in one click."
                >
                  {day.gone.map((item) => (
                    <div key={item.lead_id} className="rounded-xl border border-amber-500/40 bg-amber-500/5 p-3">
                      <div className="flex flex-wrap items-baseline justify-between gap-2">
                        <p className="text-sm font-semibold">
                          {item.reference}
                          {item.tire_size ? ` · ${item.tire_size}` : ""}
                        </p>
                        <span className="text-xs text-muted-foreground">
                          {item.gone_shop_name} said no{item.waiting_minutes ? ` · ${clock(item.waiting_minutes)} ago` : ""}
                        </span>
                      </div>
                      {item.answer_note ? (
                        <p className="mt-1 text-xs text-muted-foreground">{item.answer_note}</p>
                      ) : null}
                      {item.was_booked && (
                        <div className="mt-2">
                          <p className="font-semibold text-destructive" role="alert">
                            Previously booked: contact the driver and shop urgently. Check the email trail;
                            a failed or console message did not reach the driver.
                          </p>
                          {recovering === item.lead_id ? (
                            <div className="mt-2 rounded-lg border p-3 text-sm" data-testid="desk-recover-panel">
                              <p className="font-semibold">Reconcile the old appointment before finding another option</p>
                              <label className="mt-2 flex items-start gap-2">
                                <input type="checkbox" checked={recoverDriver} data-testid="desk-recover-driver"
                                  onChange={(event) => setRecoverDriver(event.target.checked)} />
                                <span>I told the driver this booking cannot proceed.</span>
                              </label>
                              <label className="mt-1 flex items-start gap-2">
                                <input type="checkbox" checked={recoverShop} data-testid="desk-recover-shop"
                                  onChange={(event) => setRecoverShop(event.target.checked)} />
                                <span>I told the shop the old appointment is cancelled.</span>
                              </label>
                              <textarea className={`${input} mt-2 min-h-[64px] py-2`} value={recoverNote}
                                onChange={(event) => setRecoverNote(event.target.value)}
                                placeholder="What did the driver and shop agree?" aria-label="What the driver and shop agreed"
                                data-testid="desk-recover-note" />
                              <div className="mt-2 flex flex-wrap gap-2">
                                <button type="button" className="t4t-btn-primary t4t-focus"
                                  disabled={rowBusy === `recover-${item.lead_id}` || !recoverDriver || !recoverShop || !recoverNote.trim()}
                                  onClick={() => recoverBooking(item)} data-testid="desk-recover-confirm">
                                  Record reconciliation
                                </button>
                                <button type="button" className="t4t-btn-secondary t4t-focus"
                                  onClick={cancelRecovery}>Cancel</button>
                              </div>
                            </div>
                          ) : (
                            <button type="button" className="t4t-btn-secondary mt-2"
                              disabled={rowBusy === `recover-${item.lead_id}`}
                              onClick={() => startRecovery(item.lead_id)}
                              data-testid="desk-recover-start">Reconcile previous booking</button>
                          )}
                        </div>
                      )}
                      {item.manual_contact_needed && (
                        <p className="mt-2 text-sm font-semibold" data-testid="desk-gone-contact-driver">
                          Contact the driver: an update was not verified as sent.
                        </p>
                      )}
                      {item.alternatives.length === 0 ? (
                        <p className="mt-2 text-xs">
                          Nothing else in {item.city} is priced for this. Call a local shop to price it.
                        </p>
                      ) : (
                        <ul className="mt-2 space-y-1.5 text-xs">
                          {item.alternatives.map((choice) => (
                            <li key={choice.shop_id} className="flex flex-wrap items-center justify-between gap-2">
                              <span className="flex flex-wrap items-center gap-1.5">
                                <span>
                                  <span className="font-semibold">{choice.shop_name}</span>{" "}
                                  {money(choice.price_all_in_cents)} all-in
                                  {choice.brand ? ` · ${choice.brand}` : ""}
                                  {choice.matches ? (
                                    <span className="text-muted-foreground"> · exact size</span>
                                  ) : choice.differences?.length ? (
                                    <span className="text-muted-foreground"> · {choice.differences.join(" ")}</span>
                                  ) : null}
                                </span>
                                {choice.install_capacity_per_day > 0 && (
                                  <span
                                    className={`rounded-full border px-1.5 py-0.2 text-[10px] font-medium ${
                                      choice.at_capacity_today
                                        ? "border-amber-400 bg-amber-50 text-amber-900"
                                        : "bg-background text-muted-foreground"
                                    }`}
                                    data-testid="desk-bay-load"
                                  >
                                    {choice.at_capacity_today
                                      ? `Full today (${choice.booked_today ?? 0}/${choice.install_capacity_per_day})`
                                      : `${choice.booked_today ?? 0}/${choice.install_capacity_per_day} today`}
                                  </span>
                                )}
                              </span>
                              {!item.was_booked && typeof adminAssignLead === "function" && (
                                <span className="inline-flex items-center gap-1.5">
                                  {typeof adminAskShop === "function" && (
                                    <button
                                      type="button"
                                      disabled={rowBusy === `alt-ask-${item.lead_id}-${choice.shop_id}`}
                                      onClick={() => assignAndAskAlternative(item, choice)}
                                      className="t4t-focus rounded-md bg-foreground px-2 py-0.5 text-[11px] font-medium text-background disabled:opacity-50"
                                      data-testid="desk-gone-reassign-ask"
                                    >
                                      {rowBusy === `alt-ask-${item.lead_id}-${choice.shop_id}` ? "Sending…" : "Reassign & ask"}
                                    </button>
                                  )}
                                  <button
                                    type="button"
                                    disabled={rowBusy === `alt-${item.lead_id}-${choice.shop_id}`}
                                    onClick={() => assignAlternative(item, choice)}
                                    className="t4t-focus rounded-md border bg-background px-2 py-0.5 text-[11px] font-medium hover:border-foreground"
                                  >
                                    Assign next
                                  </button>
                                </span>
                              )}
                            </li>
                          ))}
                        </ul>
                      )}
                      <div className="mt-2 flex flex-wrap gap-3 text-xs font-medium">
                        <Link className="underline" to={`/admin/leads?lead=${item.lead_id}`}>
                          {item.was_booked || item.alternatives.length === 0 ? "Record what happens" : "Ask the next shop"}
                        </Link>
                      </div>
                    </div>
                  ))}
                </Section>
              ) : null}

              {(day.alternatives?.length || 0) > 0 && focus === "all" ? (
                <Section
                  title="Shop offered a different set"
                  testId="desk-alternatives"
                  badge={`${day.alternatives.length} to review`}
                  note="The shop answered with another tire option instead of the one requested. Review and quote or assign another partner."
                >
                  {day.alternatives.map((item) => (
                    <div key={item.lead_id} className="rounded-xl border border-amber-500/40 bg-amber-500/5 p-3">
                      <div className="flex flex-wrap items-baseline justify-between gap-2">
                        <p className="text-sm font-semibold">
                          {item.reference}
                          {item.tire_size ? ` · ${item.tire_size}` : ""}
                        </p>
                        <span className="text-xs text-muted-foreground">
                          {item.shop_name} offered alternative{item.waiting_minutes ? ` · ${clock(item.waiting_minutes)} ago` : ""}
                        </span>
                      </div>
                      {item.answer_note ? (
                        <p className="mt-1 text-xs text-muted-foreground">{item.answer_note}</p>
                      ) : null}
                      {item.alternatives?.length > 0 && (
                        <ul className="mt-2 space-y-1.5 border-t border-amber-500/20 pt-2 text-xs" data-testid="desk-alternatives-backups">
                          {item.alternatives.map((choice) => (
                            <li key={choice.shop_id} className="flex flex-wrap items-center justify-between gap-2">
                              <span className="flex flex-wrap items-center gap-1.5">
                                <span>
                                  Backup: <span className="font-semibold">{choice.shop_name}</span>{" "}
                                  {money(choice.price_all_in_cents)} all-in
                                  {choice.brand ? ` · ${choice.brand}` : ""}
                                </span>
                                {choice.install_capacity_per_day > 0 && (
                                  <span
                                    className={`rounded-full border px-1.5 py-0.2 text-[10px] font-medium ${
                                      choice.at_capacity_today
                                        ? "border-amber-400 bg-amber-50 text-amber-900"
                                        : "bg-background text-muted-foreground"
                                    }`}
                                    data-testid="desk-bay-load"
                                  >
                                    {choice.at_capacity_today
                                      ? `Full today (${choice.booked_today ?? 0}/${choice.install_capacity_per_day})`
                                      : `${choice.booked_today ?? 0}/${choice.install_capacity_per_day} today`}
                                  </span>
                                )}
                              </span>
                              {typeof adminAssignLead === "function" && (
                                <span className="inline-flex items-center gap-1.5">
                                  {typeof adminAskShop === "function" && (
                                    <button
                                      type="button"
                                      disabled={rowBusy === `alt-ask-${item.lead_id}-${choice.shop_id}`}
                                      onClick={() => assignAndAskAlternative(item, choice)}
                                      className="t4t-focus rounded-md bg-foreground px-2 py-0.5 text-[11px] font-medium text-background disabled:opacity-50"
                                    >
                                      {rowBusy === `alt-ask-${item.lead_id}-${choice.shop_id}` ? "Sending…" : "Reassign & ask"}
                                    </button>
                                  )}
                                  <button
                                    type="button"
                                    disabled={rowBusy === `alt-${item.lead_id}-${choice.shop_id}`}
                                    onClick={() => assignAlternative(item, choice)}
                                    className="t4t-focus rounded-md border bg-background px-2 py-0.5 text-[11px] font-medium hover:border-foreground"
                                  >
                                    Assign next
                                  </button>
                                </span>
                              )}
                            </li>
                          ))}
                        </ul>
                      )}
                      <div className="mt-2 flex flex-wrap gap-3 text-xs font-medium">
                        <Link className="underline" to={`/admin/leads?lead=${item.lead_id}`}>
                          Review &amp; quote
                        </Link>
                      </div>
                    </div>
                  ))}
                </Section>
              ) : null}

              {showBucket("waiting") && (
                <Section
                  title="One message away"
                  testId="desk-waiting"
                  badge={day.waiting.length > 0 ? `${day.waiting.length} ready` : undefined}
                  compactEmpty={day.waiting.length === 0}
                  note="New requests matched to a live shop price. Send the check in one click or copy the exact text."
                >
                  {day.waiting.length === 0 ? (
                    <p className="text-xs text-muted-foreground">No unasked request with a price behind it.</p>
                  ) : (
                    day.waiting.map((item) => (
                      <div key={item.lead_id} className="rounded-xl border border-muted p-3">
                        <div className="flex flex-wrap items-baseline justify-between gap-2">
                          <p className="text-sm font-semibold">
                            {item.reference} &middot; {item.tire_size} &middot; {item.need_label || item.need}
                          </p>
                          <span className="text-xs text-muted-foreground">{clock(item.age_minutes)} old</span>
                        </div>
                        <p className="mt-0.5 text-xs text-muted-foreground">
                          {[item.budget_label, item.urgency_label, item.city].filter(Boolean).join(" · ")}
                        </p>
                        {item.recommended ? (
                          <div className="mt-1.5 flex flex-wrap items-center gap-1.5 text-xs">
                            <p>
                              <span className="font-semibold">{item.recommended.shop_name}</span>{" "}
                              {money(item.recommended.price_all_in_cents)} all-in
                              {item.recommended.brand ? ` · ${item.recommended.brand}` : ""}
                              {typeof item.recommended.turn_count === "number"
                                ? ` · asked ${item.recommended.turn_count} time${item.recommended.turn_count === 1 ? "" : "s"} this week`
                                : ""}
                            </p>
                            {item.recommended.install_capacity_per_day > 0 && (
                              <span
                                className={`rounded-full border px-1.5 py-0.2 text-[10px] font-medium ${
                                  item.recommended.at_capacity_today
                                    ? "border-amber-400 bg-amber-50 text-amber-900"
                                    : "bg-background text-muted-foreground"
                                }`}
                                data-testid="desk-bay-load"
                              >
                                {item.recommended.at_capacity_today
                                  ? `Full today (${item.recommended.booked_today ?? 0}/${item.recommended.install_capacity_per_day})`
                                  : `${item.recommended.booked_today ?? 0}/${item.recommended.install_capacity_per_day} today`}
                              </span>
                            )}
                          </div>
                        ) : null}
                        <div className="mt-2.5 flex flex-wrap items-center gap-2 text-xs font-medium">
                          {item.recommended?.shop_id && typeof adminAssignLead === "function" && (
                            <button
                              type="button"
                              disabled={rowBusy === `ask-${item.lead_id}`}
                              onClick={() => assignAndAsk(item)}
                              className="t4t-focus rounded-lg bg-foreground px-2.5 py-1 text-background disabled:opacity-50"
                              data-testid={`desk-quick-ask-${item.lead_id}`}
                            >
                              {rowBusy === `ask-${item.lead_id}` ? "Sending..." : "Assign & send ask"}
                            </button>
                          )}
                          <button type="button" className="rounded-lg border px-2.5 py-1 hover:border-foreground" onClick={() => copyAsk(item)}>
                            {copied === item.lead_id ? "Copied" : "Copy the ask"}
                          </button>
                          <Link className="underline" to={`/admin/leads?lead=${item.lead_id}`}>Open the request</Link>
                        </div>
                      </div>
                    ))
                  )}
                </Section>
              )}

              {showBucket("awaiting") && (day.awaiting_shop?.length || 0) > 0 && (
                <Section
                  title="Waiting on a shop (still fresh)"
                  testId="desk-awaiting"
                  badge={`${day.awaiting_shop.length}`}
                  note="Asked recently and still inside the response window."
                >
                  {day.awaiting_shop.map((item) => (
                    <div key={item.lead_id} className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-muted px-3 py-2 text-xs">
                      <span>
                        <strong className="text-foreground">{item.shop_name}</strong> · {item.reference} · {item.tire_size}
                      </span>
                      <span className="flex items-center gap-2 text-muted-foreground">
                        {item.waiting_minutes != null ? `${clock(item.waiting_minutes)} ago` : "not sent yet"}
                        <Link className="font-medium text-foreground underline" to={`/admin/leads?lead=${item.lead_id}`}>Open</Link>
                      </span>
                    </div>
                  ))}
                </Section>
              )}

              {day.no_offer.length > 0 && focus === "all" ? (
                <Section
                  title="No price to offer"
                  testId="desk-no-offer"
                  badge={`${day.no_offer.length} supply gap`}
                  note="Drivers asked for a size nobody has live this week. Open the request or call a local shop to price it."
                >
                  {day.no_offer.map((item) => (
                    <div
                      key={item.lead_id}
                      className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-amber-500/40 bg-amber-500/5 px-3 py-2 text-xs"
                    >
                      <span className="font-medium">
                        {item.reference} &middot; {item.tire_size} &middot; {clock(item.age_minutes)} old
                      </span>
                      <span className="flex items-center gap-2.5">
                        <Link className="underline" to={`/admin/leads?lead=${item.lead_id}`}>Open request</Link>
                        <Link className="underline text-muted-foreground" to="/admin/missed-demand">Missed demand</Link>
                      </span>
                    </div>
                  ))}
                </Section>
              ) : null}
            </div>

            {/* Right Column: Shop Maintenance, Receipts, Inbound Applications & AI/Agent Autopilot */}
            <div className="space-y-4">
              {showBucket("nudge") && day.nudge.length > 0 ? (
                <Section
                  title="Prices about to leave the site"
                  testId="desk-nudge"
                  badge={`${day.nudge.length} shops`}
                  note="Unconfirmed offers drop off after 7 days. Send a shop its private link in one tap so it stays live."
                >
                  {day.nudge.map((shop) => (
                    <div
                      key={shop.shop_id}
                      className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-muted px-3 py-2.5 text-xs sm:text-sm"
                    >
                      <div className="min-w-0">
                        <p className="truncate font-medium">{shop.shop_name}</p>
                        <p className="text-xs text-muted-foreground">
                          {shop.stale_offers} price{shop.stale_offers === 1 ? "" : "s"} unconfirmed
                          {shop.email ? ` · ${shop.email}` : " · no email"}
                        </p>
                      </div>
                      <div className="flex shrink-0 items-center gap-2 text-xs">
                        {shop.email && typeof adminSendWelcome === "function" && (
                          <button
                            type="button"
                            disabled={rowBusy === `nudge-${shop.shop_id}`}
                            onClick={() => sendShopLink(shop)}
                            className="t4t-focus rounded-lg border px-2.5 py-1 font-medium hover:border-foreground disabled:opacity-50"
                            data-testid={`desk-nudge-send-${shop.shop_id}`}
                          >
                            {rowBusy === `nudge-${shop.shop_id}` ? "Sending..." : "Send link"}
                          </button>
                        )}
                        <Link
                          to={`/admin/shops?shop=${shop.shop_id}`}
                          className="t4t-focus font-medium underline"
                        >
                          Open
                        </Link>
                      </div>
                    </div>
                  ))}
                </Section>
              ) : null}

              {showBucket("receipts") && (
                <Section
                  title="Receipts owed"
                  testId="desk-receipts"
                  badge={day.receipts.due.length > 0 ? `${day.receipts.due.length} due` : "All caught up"}
                  compactEmpty={day.receipts.due.length === 0 && day.receipts.skipped.length === 0}
                  note="Counted from events, never estimated. Send once a week so shops see exactly what Tires4Today delivered."
                >
                  {day.receipts.due.length === 0 ? (
                    <p className="text-xs text-muted-foreground">Every shop has had this week&apos;s receipt.</p>
                  ) : (
                    <>
                      {day.receipts.due.map((shop) => (
                        <div
                          key={shop.shop_id}
                          className="flex flex-wrap items-baseline justify-between gap-2 rounded-xl border border-muted px-3 py-2 text-xs sm:text-sm"
                        >
                          <div className="min-w-0 flex-1">
                            <p className="font-medium">{shop.shop_name}</p>
                            <p className="text-xs text-muted-foreground" data-testid="receipt-summary">
                              {shop.summary}
                            </p>
                          </div>
                          <button
                            type="button"
                            className="t4t-focus shrink-0 rounded-lg border px-2.5 py-1 text-xs font-medium hover:border-foreground"
                            onClick={() => sendOne(shop)}
                            disabled={busy}
                          >
                            Send
                          </button>
                        </div>
                      ))}
                      <button
                        type="button"
                        onClick={sendReceipts}
                        disabled={busy}
                        className="t4t-focus min-h-10 w-full rounded-lg border font-medium text-sm hover:border-foreground disabled:opacity-50"
                        data-testid="desk-send-receipts"
                      >
                        Send {day.receipts.due.length} receipt{day.receipts.due.length === 1 ? "" : "s"}
                      </button>
                    </>
                  )}
                  {receiptResult?.failed?.length ? (
                    <p className="text-xs text-destructive">
                      {receiptResult.failed.length} did not send; they stay due for the next run.
                    </p>
                  ) : null}
                  {day.receipts.skipped.length > 0 ? (
                    <details className="text-xs text-muted-foreground">
                      <summary className="cursor-pointer">
                        {day.receipts.skipped.length} shop(s) not receiving one, with a reason
                      </summary>
                      <ul className="mt-2 max-h-40 space-y-1 overflow-y-auto">
                        {day.receipts.skipped.map((shop) => (
                          <li key={shop.shop_id}>
                            {shop.shop_name} &middot; {shop.reason}
                          </li>
                        ))}
                      </ul>
                    </details>
                  ) : null}
                </Section>
              )}

              {/* Autopilot, Shop Reminders & Inbound Applications Panel */}
              {briefing && (
                <section className="rounded-2xl border bg-card p-4" data-testid="desk-autopilot">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h2 className="text-base font-semibold">Autopilot &amp; Agent Ops</h2>
                    <button
                      type="button"
                      onClick={copyBriefingJson}
                      className="t4t-focus rounded-md border px-2 py-0.5 text-[11px] font-medium hover:border-foreground"
                      data-testid="desk-copy-briefing"
                    >
                      Copy JSON
                    </button>
                  </div>
                  <p className="mt-1 text-xs text-muted-foreground">
                    Keeps shops engaged even when the desk is untended, and exposes a strictly bounded work packet for an{" "}
                    <Link to="/admin/accounts" className="underline">agent account</Link>.
                  </p>

                  {/* 2-Step Shop Nudge Runner */}
                  <div className="mt-3 rounded-xl border bg-muted/20 p-3 text-xs">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <p className="font-semibold text-foreground">Shop freshness reminders</p>
                        <p className="text-muted-foreground">Max 1/day per shop · respects quiet switches</p>
                      </div>
                      <button
                        type="button"
                        disabled={rowBusy === "nudges"}
                        onClick={previewNudges}
                        className="t4t-focus rounded-lg border bg-background px-2.5 py-1.5 font-medium hover:border-foreground disabled:opacity-50"
                        data-testid="desk-nudges-preview"
                      >
                        {rowBusy === "nudges" ? "Checking..." : "Preview due"}
                      </button>
                    </div>
                    {nudgePreview && (
                      <div className="mt-2.5 border-t pt-2.5">
                        <p className="text-foreground">
                          {nudgePreview.message ||
                            `${nudgePreview.due_count ?? nudgePreview.due?.length ?? 0} reminder(s) due right now.`}
                        </p>
                        <div className="mt-2 flex flex-wrap gap-2">
                          {(nudgePreview.due_count ?? nudgePreview.due?.length ?? 0) > 0 && (
                            <button
                              type="button"
                              disabled={rowBusy === "nudges"}
                              onClick={sendNudges}
                              className="t4t-focus rounded-lg bg-foreground px-3 py-1 font-medium text-background"
                              data-testid="desk-nudges-send"
                            >
                              Send due reminders
                            </button>
                          )}
                          <button
                            type="button"
                            onClick={() => setNudgePreview(null)}
                            className="t4t-focus rounded-lg border px-2.5 py-1"
                          >
                            Dismiss
                          </button>
                        </div>
                      </div>
                    )}
                  </div>

                  {/* Pending self-onboarding /for-shops applications */}
                  {pendingApps.length > 0 && (
                    <div className="mt-3 rounded-xl border border-[hsl(var(--t4t-cta))]/30 bg-[hsl(var(--t4t-wash-1))]/60 p-3 text-xs">
                      <div className="flex items-center justify-between gap-2">
                        <p className="font-semibold text-foreground">
                          New shop requests ({pendingApps.length})
                        </p>
                        <Link to="/admin/prospects" className="underline">Review all</Link>
                      </div>
                      <ul className="mt-2 space-y-2">
                        {pendingApps.slice(0, 3).map((app) => (
                          <li key={app.id} className="flex flex-wrap items-center justify-between gap-2 rounded-lg border bg-background px-2.5 py-1.5">
                            <span className="min-w-0 truncate">
                              <strong>{app.business_name}</strong>{" "}
                              <span className="text-muted-foreground">· {app.city_name}</span>
                            </span>
                            <button
                              type="button"
                              disabled={rowBusy === `app-${app.id}`}
                              onClick={() => approvePendingApp(app)}
                              className="t4t-focus shrink-0 rounded-md bg-foreground px-2 py-0.5 font-medium text-background disabled:opacity-50"
                            >
                              {rowBusy === `app-${app.id}` ? "..." : "Approve"}
                            </button>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {/* Safety rails & Live PII-free Activity Feed */}
                  <div className="mt-3 flex flex-wrap gap-1.5 text-[11px]">
                    <span className="rounded-full border border-emerald-300 bg-emerald-50 px-2 py-0.5 text-emerald-900">
                      Confirm gate ON
                    </span>
                    <span className="rounded-full border border-emerald-300 bg-emerald-50 px-2 py-0.5 text-emerald-900">
                      Zero PII to shops
                    </span>
                    <span className="rounded-full border border-emerald-300 bg-emerald-50 px-2 py-0.5 text-emerald-900">
                      Owner-only secrets
                    </span>
                  </div>

                  {feed.length > 0 && (
                    <details className="mt-3 text-xs">
                      <summary className="cursor-pointer font-medium text-muted-foreground hover:text-foreground">
                        Recent desk &amp; agent trail ({feed.length})
                      </summary>
                      <ul className="mt-2 max-h-44 space-y-1.5 overflow-y-auto">
                        {feed.map((ev) => (
                          <li key={`${ev.kind}-${ev.id}`} className="flex items-baseline justify-between gap-2 border-b border-muted/60 pb-1 last:border-0">
                            <span className="min-w-0 truncate">
                              <span className="font-medium">
                                {ev.kind === "shop_application"
                                  ? `Shop apply: ${ev.business_name}`
                                  : `${ev.lead_reference} · ${String(ev.event_type || "").replace(/_/g, " ")}`}
                              </span>
                              {ev.actor ? <span className="text-muted-foreground"> · {ev.actor}</span> : null}
                            </span>
                            <span className="shrink-0 text-[11px] text-muted-foreground">{shortTime(ev.at)}</span>
                          </li>
                        ))}
                      </ul>
                    </details>
                  )}
                </section>
              )}
            </div>
          </div>

          {/* Side-by-side Funnel + Outbox below the action center so page height stays compact */}
          <div className="mt-5 grid gap-4 lg:grid-cols-2 lg:items-start">
            <ConversionPanel token={token} city={city} />
            <EmailPanel token={token} />
          </div>
        </>
      ) : null}
    </main>
  );
}
