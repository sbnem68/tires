import { formatInstant } from "@/lib/dateTime";
import { useCallback, useEffect, useState } from "react";
import { adminAssignLead, adminAskShop, adminGetAvailability, adminRecordAnswer, adminVerifyLegacyOffer } from "@/lib/leadsApi";
import { adminConfirmOffer } from "@/lib/offersApi";

const msg = (error) => {
  const d = error?.response?.data?.detail;
  if (error?.response?.status === 401) return "Admin token rejected.";
  return Array.isArray(d) ? d.join(" ") : typeof d === "string" ? d : "Request failed.";
};

const money = (cents) => (cents ? `$${(cents / 100).toFixed(2)} all-in` : "price not recorded");

const OUTCOMES = [
  { value: "confirmed", label: "Still available", hint: "Needs the all-in price." },
  { value: "alternative", label: "Different set", hint: "Say what the shop offered instead." },
  { value: "unavailable", label: "Gone", hint: "Nothing confirmed; offer the near misses." },
  { value: "no_answer", label: "No answer yet", hint: "Records the attempt only." },
];

const REASON_CODES = [
  { value: "", label: "Optional reason code" },
  { value: "has_it", label: "Has exact set in stock" },
  { value: "other_brand", label: "Offered different brand" },
  { value: "other_size", label: "Offered alternate size" },
  { value: "no_stock", label: "Sold / out of stock" },
  { value: "price_moved", label: "Supplier price moved" },
  { value: "closed_that_day", label: "Closed / bays full that day" },
];

const EVENT_LABELS = {
  shop_assigned: "Shop chosen",
  shop_alert_sent: "Request sent to shop",
  shop_alert_failed: "Request did not send",
  shop_asked_by_operator: "Asked by phone",
  shop_availability_confirmed: "Still available",
  shop_alternative_offered: "Different set offered",
  shop_availability_gone: "Gone",
  shop_did_not_answer: "No answer yet",
};

const when = (iso, zone) => formatInstant(iso, zone);

function Candidate({ offer, onAsk, onConfirmFresh, busy }) {
  const label = offer.matches ? "Matches the request" : offer.differences.join(" ");
  const isStale = offer.is_fresh === false;
  return (
    <li className="rounded-lg border p-3" data-testid="admin-availability-candidate">
      <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
        <span className="font-semibold">{offer.shop_name}</span>
        <span className="text-sm">{money(offer.price_all_in_cents)}</span>
      </div>
      <p className="text-sm text-muted-foreground">
        {offer.package_label} · {offer.brand} · {(offer.tire_sizes || []).join(", ")} · {offer.condition}
        {offer.shop_status !== "active" ? ` · ${offer.shop_status}` : ""}
      </p>
      <p className={`mt-1 text-xs ${offer.matches ? "text-muted-foreground" : "font-medium text-destructive"}`}>
        {label}
        {offer.shop_email ? "" : " · no email on file, so call the shop"}
      </p>
      {isStale && (
        <p
          className="mt-1.5 rounded-md border border-amber-300 bg-amber-50 px-2 py-1 text-xs text-amber-950"
          data-testid="admin-candidate-stale"
        >
          Hidden from drivers — needs weekly tap
          {offer.stale_days ? ` (last confirmed ${offer.stale_days}d ago)` : ""}.
        </p>
      )}
      <div className="mt-2 flex flex-wrap gap-2">
        <button
          type="button"
          className="t4t-btn-secondary t4t-focus"
          onClick={() => onAsk(offer)}
          disabled={busy}
          data-testid="admin-availability-ask-this"
        >
          Ask this shop
        </button>
        {isStale && typeof onConfirmFresh === "function" && (
          <button
            type="button"
            className="t4t-focus min-h-10 rounded-lg border border-amber-400 bg-background px-3 text-xs font-semibold text-amber-950 disabled:opacity-50"
            onClick={() => onConfirmFresh(offer)}
            disabled={busy}
            data-testid={`admin-candidate-confirm-${offer.offer_id}`}
          >
            Confirm price for this week
          </button>
        )}
      </div>
    </li>
  );
}

/**
 * The availability conversation for one lead (Checkpoint 8).
 *
 * The product rule is visible on the screen: nothing here promises a driver anything. The operator
 * picks the shop, asks, and records the answer. Until an answer of "still available" is recorded the
 * panel says what is blocking, and never offers a booking.
 */
export default function LeadAvailabilityPanel({ token, leadId, onChanged }) {
  const [state, setState] = useState(null);
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [outcome, setOutcome] = useState("");
  const [answerChanged, setAnswerChanged] = useState(false);
  const [confirmRetraction, setConfirmRetraction] = useState(false);
  const [reasonCode, setReasonCode] = useState("");
  const [price, setPrice] = useState("");
  const [appointment, setAppointment] = useState("");
  const [note, setNote] = useState("");
  const [legacyOffer, setLegacyOffer] = useState("");
  // Only needed when a shop was asked before and never answered: the server refuses to ask it a
  // second time without a written reason, and this is where the operator writes one.
  const [askReason, setAskReason] = useState("");

  const load = useCallback(async () => {
    if (!token || !leadId) return;
    setBusy(true);
    setNotice("");
    try {
      const data = await adminGetAvailability(token, leadId);
      setState(data);
      setOutcome(data?.confirmation?.outcome || "");
      setAnswerChanged(false);
      const candidates = [...(data?.candidates?.matches || []), ...(data?.candidates?.near_misses || [])];
      const suggested = candidates.find((candidate) => candidate.offer_id === data?.assigned_offer_id)?.price_all_in_cents;
      setPrice(suggested ? (suggested / 100).toFixed(2) : "");
    } catch (error) {
      setNotice(msg(error));
      setState(null);
    } finally {
      setBusy(false);
    }
  }, [token, leadId]);

  useEffect(() => { load(); }, [load]);

  const run = async (fn) => {
    setBusy(true);
    setNotice("");
    try {
      await fn();
      await load();
      onChanged?.();
    } catch (error) {
      setNotice(msg(error));
    } finally {
      setBusy(false);
    }
  };

  const record = () => run(async () => {
    const body = { outcome, note: note.trim() };
    if (state?.confirmation?.outcome && outcome !== state.confirmation.outcome) {
      body.previous_outcome = state.confirmation.outcome;
    }
    if (reasonCode) body.reason_code = reasonCode;
    if (outcome === "confirmed" && price.trim()) body.price_all_in_cents = Math.round(Number(price) * 100);
    if (outcome === "confirmed" && appointment) body.appointment_at = appointment;
    await adminRecordAnswer(token, leadId, body);
    setNote("");
    setReasonCode("");
    setAppointment("");
  });

  if (!token) return null;
  const input = "t4t-focus min-h-11 w-full rounded-lg border bg-background px-3 text-base";
  const candidates = state?.candidates || {};
  const options = [...(candidates.matches || []), ...(candidates.near_misses || [])];

  return (
    <section className="mt-5 rounded-xl border p-4" data-testid="admin-availability">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h3 className="text-base font-bold">Ask a shop</h3>
        {state?.can_book ? (
          <span className="rounded-full bg-secondary px-2 py-0.5 text-xs font-semibold" data-testid="admin-availability-confirmed">
            Availability confirmed {when(state.confirmed_at, state?.timezone)}
          </span>
        ) : (
          <span className="rounded-full border px-2 py-0.5 text-xs font-medium text-muted-foreground" data-testid="admin-availability-blocked">
            Booking blocked: {state?.booking_blocked || "checking"}
          </span>
        )}
      </div>
      <p className="mt-1 text-sm text-muted-foreground">
        Nothing is promised to the driver until a shop says the set is still there. Ask one shop at a
        time; record what it says. The driver is only contacted once an answer is in.
      </p>

      {notice && (
        <p className="mt-2 text-sm font-medium text-destructive" role="alert" data-testid="admin-availability-error">
          {notice}
        </p>
      )}
      {state?.confirmed_at && !["lost", "completed"].includes(state?.lead_status) && (
        <div className="mt-3 rounded-lg border p-3">
          {!confirmRetraction ? (
            <button type="button" className="t4t-btn-secondary t4t-focus" disabled={busy}
              data-testid="admin-availability-retract"
              onClick={() => setConfirmRetraction(true)}>Shop says these tires are now gone</button>
          ) : (
            <>
              <p className="text-sm">Withdraw the earlier confirmation and invalidate its quote? Contact the driver and shop if already booked.</p>
              <button type="button" className="t4t-btn-primary t4t-focus mt-2" disabled={busy}
                data-testid="admin-availability-retract-confirm"
                onClick={() => run(async () => {
                  await adminRecordAnswer(token, leadId, { outcome: "unavailable",
                    previous_outcome: "confirmed", retract_confirmed: true });
                  setConfirmRetraction(false);
                })}>Yes, record gone</button>
              <button type="button" className="t4t-btn-secondary t4t-focus mt-2 ml-2"
                disabled={busy} onClick={() => setConfirmRetraction(false)}>Cancel</button>
            </>
          )}
        </div>
      )}
      {state?.confirmation?.outcome === "unavailable" && (
        <p className="mt-3 rounded-lg border border-amber-300 bg-amber-50 p-3 text-sm text-amber-950" role="status">
          This shop said the tires are gone. Check another shop below and follow up with the driver.
          Check the email trail; a console, failed or skipped message did not reach them.
        </p>
      )}

      {state?.assigned_shop && (
        <div className="mt-3 rounded-lg border bg-secondary p-3 text-sm" data-testid="admin-availability-shop">
          <p className="font-semibold">Asking {state.assigned_shop.name}</p>
          <p className="mt-0.5 text-muted-foreground">
            {state.routing_reason_label || "chosen by the operator"}
            {state.asked_at ? ` · asked ${when(state.asked_at, state?.timezone)}` : " · not asked yet"}
          </p>
          <div className="mt-2 flex flex-wrap gap-2">
            <button
              type="button"
              className="t4t-btn-primary t4t-focus"
              onClick={() => run(() => adminAskShop(token, leadId, {}))}
              disabled={busy || Boolean(state.asked_at)}
              data-testid="admin-availability-ask"
            >
              {state.asked_at ? "Request sent" : "Send request to shop"}
            </button>
            <button
              type="button"
              className="t4t-btn-secondary t4t-focus"
              onClick={() => run(() => adminAskShop(token, leadId, { how: "phone" }))}
              disabled={busy || Boolean(state.asked_at)}
              data-testid="admin-availability-phone"
            >
              Mark asked by phone
            </button>
          </div>
        </div>
      )}

      {state?.assigned_shop && state?.confirmed_at && !state?.assigned_offer_id && (
        <div className="mt-3 rounded-lg border p-3 text-sm" data-testid="admin-legacy-offer-repair">
          <p className="font-semibold">Verify the set this shop confirmed</p>
          <p className="mt-1 text-muted-foreground">The historical assignment is unclear. Check the shop's answer before choosing; this will not send a quote.</p>
          {(state?.legacy_offers || []).length > 0 ? (
            <>
              <select className={input} value={legacyOffer} onChange={(event) => setLegacyOffer(event.target.value)} aria-label="Verified confirmed offer">
                <option value="">Choose the verified set</option>
                {(state?.legacy_offers || []).filter((offer) => offer.shop_id === state.assigned_shop.id).map((offer) => (
                  <option key={offer.offer_id} value={offer.offer_id}>{offer.brand} · {(offer.tire_sizes || []).join(", ")} · {money(offer.price_all_in_cents)}</option>
                ))}
              </select>
              <button type="button" className="t4t-btn-secondary mt-2" disabled={busy || !legacyOffer}
                onClick={() => { if (window.confirm("Did you verify this is the exact set the shop confirmed?")) run(() => adminVerifyLegacyOffer(token, leadId, legacyOffer)); }}>
                Record verified set
              </button>
            </>
          ) : (
            <p className="mt-2 text-muted-foreground" data-testid="admin-legacy-offer-empty">
              No offer is on record for this shop. Check the shop&apos;s original answer in the email trail, then import or confirm the set before repairing.
            </p>
          )}
        </div>
      )}

      {options.length > 0 ? (
        <>
          <label className="mt-3 block text-xs text-muted-foreground" htmlFor="ask-again-reason">
            Why ask again? Only needed when this shop was asked before and never answered.
          </label>
          <input
            id="ask-again-reason"
            className="mt-1 w-full rounded-lg border px-2 py-1 text-sm"
            value={askReason}
            onChange={(event) => setAskReason(event.target.value)}
            maxLength={200}
            data-testid="admin-ask-reason"
          />
        <ul className="mt-3 grid gap-2" data-testid="admin-availability-options">
          {options.map((offer) => (
            <Candidate
              key={offer.offer_id}
              offer={offer}
              busy={busy}
              onAsk={(picked) => run(() => adminAssignLead(token, leadId, { shop_id: picked.shop_id, offer_id: picked.offer_id, reason: askReason || undefined }))}
              onConfirmFresh={typeof adminConfirmOffer === "function"
                ? (picked) => run(() => adminConfirmOffer(token, picked.offer_id))
                : null}
            />
          ))}
        </ul>
        </>
      ) : (
        <p className="mt-3 text-sm" data-testid="admin-availability-none">
          {candidates.reason || "No shop has an agreed offer that can answer this request yet."}
        </p>
      )}

      {state?.assigned_shop && !state?.confirmed_at && (
        <div className="mt-4 rounded-lg border p-3" data-testid="admin-availability-answer">
          <p className="text-sm font-semibold">What did the shop say?</p>
          <div className="mt-2 grid gap-2 sm:grid-cols-2">
            <label className="block text-sm">
              Answer
              <select
                className={input}
                value={outcome}
                onChange={(e) => { setOutcome(e.target.value); setAnswerChanged(true); }}
                data-testid="admin-availability-outcome"
              >
                <option value="">Select the shop's answer</option>
                {OUTCOMES.map((o) => (
                  <option key={o.value} value={o.value}>{o.label}</option>
                ))}
              </select>
              <span className="mt-1 block text-xs text-muted-foreground">
                {OUTCOMES.find((o) => o.value === outcome)?.hint}
              </span>
            </label>
            {outcome === "confirmed" && <label className="block text-sm">
              All-in installed price ($)
              <input
                className={input}
                inputMode="decimal"
                value={price}
                onChange={(e) => setPrice(e.target.value)}
                data-testid="admin-availability-price"
              />
              <span className="mt-1 block text-xs text-muted-foreground">Verify this price with the shop before recording.</span>
            </label>}
            {outcome === "confirmed" && <label className="block text-sm">
              Best appointment time ({state?.timezone || "market time"})
              <input
                type="datetime-local"
                className={input}
                value={appointment}
                onChange={(e) => setAppointment(e.target.value)}
                data-testid="admin-availability-appointment"
              />
            </label>}
            <label className="block text-sm">
              Reason code (optional)
              <select
                className={input}
                value={reasonCode}
                onChange={(e) => setReasonCode(e.target.value)}
                data-testid="admin-availability-reason"
              >
                {REASON_CODES.map((r) => (
                  <option key={r.value || "none"} value={r.value}>{r.label}</option>
                ))}
              </select>
            </label>
            <label className="block text-sm">
              Note
              <input
                className={input}
                value={note}
                onChange={(e) => setNote(e.target.value)}
                placeholder="Sold the last set this morning"
                data-testid="admin-availability-note"
              />
            </label>
          </div>
          <button
            type="button"
            className="t4t-btn-primary t4t-focus mt-2"
            onClick={record}
            disabled={busy || !state.asked_at || !outcome || (Boolean(state.confirmation) && !answerChanged)}
            data-testid="admin-availability-record"
          >
            Record the answer
          </button>
          {!state.asked_at && (
            <p className="mt-1 text-xs text-muted-foreground">
              Ask the shop first: send the request or mark that you called.
            </p>
          )}
        </div>
      )}

      {(state?.events || []).length > 0 && (
        <ol className="mt-4 grid gap-1 text-sm" data-testid="admin-availability-events">
          {state.events.map((event, index) => (
            <li key={`${event.type}-${index}`} className="flex flex-wrap justify-between gap-2 border-b pb-1 last:border-0">
              <span data-testid="admin-availability-event">{EVENT_LABELS[event.type] || event.type}</span>
              <span className="text-muted-foreground">{when(event.at, state?.timezone)}</span>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}
