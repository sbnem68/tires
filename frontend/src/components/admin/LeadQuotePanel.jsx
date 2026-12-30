import { formatInstant, instantToLocalInput } from "@/lib/dateTime";
import { useCallback, useEffect, useState } from "react";
import {
  adminAcceptQuote, adminBookLead, adminCreateQuote, adminGetQuote, adminGetVisit,
  adminMarkQuoteLinkCopied, adminRecordVisit, adminSendQuoteLink,
} from "@/lib/leadsApi";

const msg = (error) => {
  const d = error?.response?.data?.detail;
  if (error?.response?.status === 401) return "Admin token rejected.";
  return Array.isArray(d) ? d.join(" ") : typeof d === "string" ? d : "Request failed.";
};

const money = (cents) => (cents ? `$${(cents / 100).toFixed(2)} all-in` : "price not recorded");

const when = (iso, zone) => formatInstant(iso, zone);

const hoursLeft = (seconds) => {
  if (seconds === null || seconds === undefined) return "";
  if (seconds <= 0) return "expired";
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.max(1, Math.round((seconds % 3600) / 60));
  return hours > 0 ? `${hours}h ${minutes}m left` : `${minutes}m left`;
};

/**
 * The quote and the booking for one lead (Checkpoint 8, fourth slice).
 *
 * The product model is visible in the order of the screen: a quote only appears once a shop has
 * confirmed the set, it carries its 72-hour expiry, and the booking button stays disabled until the
 * driver has accepted that quote. Every refusal the API can give is shown in its own words rather
 * than replaced with a generic "something went wrong".
 */
export default function LeadQuotePanel({ token, leadId, onChanged }) {
  const [state, setState] = useState(null);
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [action, setAction] = useState("");
  const [price, setPrice] = useState("");
  const [appointment, setAppointment] = useState("");
  const [note, setNote] = useState("");
  const [delivery, setDelivery] = useState(null);
  const [sentLink, setSentLink] = useState("");
  const [copiedNotice, setCopiedNotice] = useState("");
  const [visit, setVisit] = useState(null);
  const [visitNote, setVisitNote] = useState("");
  const [confirmingVisit, setConfirmingVisit] = useState("");
  const [overrideCapacity, setOverrideCapacity] = useState(false);
  const [capacityNote, setCapacityNote] = useState("");
  const [capacityPreview, setCapacityPreview] = useState(null);

  const load = useCallback(async () => {
    if (!token || !leadId) return;
    setBusy(true);
    setNotice("");
    try {
      const [data, visitData] = await Promise.all([
        adminGetQuote(token, leadId),
        adminGetVisit(token, leadId),
      ]);
      setState(data);
      setVisit(visitData);
      setOverrideCapacity(false);
      setCapacityNote("");
      setCapacityPreview(null);
      const confirmation = data?.confirmation || {};
      const current = data?.current_quote;
      const cents = current?.price_all_in_cents || confirmation.price_all_in_cents;
      setPrice(cents ? (cents / 100).toFixed(2) : "");
      setAppointment(instantToLocalInput(current?.appointment_at || confirmation.appointment_at, data?.timezone));
    } catch (error) {
      setNotice(msg(error));
      setState(null);
    } finally {
      setBusy(false);
    }
  }, [token, leadId]);

  useEffect(() => { load(); }, [load]);

  const checkCapacityForDay = async (nextAppointment) => {
    const nextDate = (nextAppointment || "").slice(0, 10);
    if (!token || !leadId || !/^\d{4}-\d{2}-\d{2}$/.test(nextDate)) {
      setCapacityPreview(null);
      return;
    }
    try {
      const preview = await adminGetQuote(token, leadId, nextAppointment);
      if (preview && "capacity_status" in preview) {
        setCapacityPreview(preview.capacity_status || null);
      }
    } catch {
      // Keep the existing bay-load notice; the booking POST remains the authoritative guard.
    }
  };

  const run = async (fn, name = "") => {
    setBusy(true);
    setAction(name);
    setNotice("");
    try {
      await fn();
      await load();
      onChanged?.();
    } catch (error) {
      const errText = msg(error);
      // Reload state even on refusal (e.g., 409 "This lead is booked." after a retry or slow send)
      // so the header badge and buttons never stay stuck on stale pre-booking state.
      await load();
      onChanged?.();
      setNotice(errText);
    } finally {
      setBusy(false);
      setAction("");
    }
  };

  const sendQuote = () => run(async () => {
    const body = { note: note.trim() };
    if (price.trim()) body.price_all_in_cents = Math.round(Number(price) * 100);
    if (appointment) body.appointment_at = appointment;
    await adminCreateQuote(token, leadId, body);
    setNote("");
  });

  // The last thing that happens to a lead, and the only thing that makes the receipt worth reading.
  //
  // A visit whose appointment has not arrived is recorded behind a second, differently worded
  // confirmation. The audit of 2026-12-29 found one click on "They came" was enough the moment a
  // future appointment was booked - the install was stamped with today's date and the shop was billed
  // for a visit that had not happened. Blocking outright would refuse a genuine early arrival, which
  // is why the API still allows it; asking the operator to say yes twice is the safeguard that costs
  // a real installation nothing.
  const recordVisit = (came) => {
    const key = came ? "came" : "no_show";
    if (visit?.appointment_in_future && confirmingVisit !== key) {
      setConfirmingVisit(key);
      return undefined;
    }
    setConfirmingVisit("");
    const note = visitNote.trim();
    return run(async () => {
      await adminRecordVisit(token, leadId, { came, note, ...(visit?.appointment_in_future ? { early_override: true } : {}) });
      setVisitNote("");
    });
  };

  const sendLink = () => run(async () => {
    const result = await adminSendQuoteLink(token, current.id);
    setDelivery(result?.delivery || null);
    if (result?.link) setSentLink(result.link);
  }, "sendLink");

  const copyQuoteLink = async () => {
    const url = sentLink || state?.link || "";
    if (!url) return;
    setCopiedNotice("");
    try {
      if (navigator?.clipboard?.writeText) {
        await navigator.clipboard.writeText(url);
      }
      setCopiedNotice("Quote link copied — send only to this driver's own channel.");
    } catch {
      setCopiedNotice("Select and copy the link above — send only to this driver's own channel.");
    }
    if (current?.id && typeof adminMarkQuoteLinkCopied === "function") {
      try {
        await adminMarkQuoteLinkCopied(token, current.id, {
          note: delivery && !delivery.ok ? `fallback after mail failure: ${delivery.error || "failed"}` : "",
        });
      } catch {
        // Copying already worked; never block the operator if the audit ping fails.
      }
    }
  };

  if (!token) return null;
  const input = "t4t-focus min-h-11 w-full rounded-lg border bg-background px-3 text-base";
  const current = state?.current_quote;
  const completed = state?.lead_status === "completed";
  const booked = state?.lead_status === "booked" || completed;
  const readyToBook = Boolean(state && !booked && state.can_book);
  const quoteLink = sentLink || state?.link || "";
  const effectiveQuoteDelivery = delivery || state?.last_quote_delivery || null;
  const quoteMailFailed = Boolean(effectiveQuoteDelivery && !effectiveQuoteDelivery.ok);
  const releaseDelivery = state?.release_delivery || null;
  // A queued release message has not failed: the queue owns it and the worker retries it. Only a
  // message that actually did not leave is an amber warning to the desk.
  const releaseWaiting = (side) => side?.status === "queued";
  const releaseProblem = (side) => Boolean(side) && !side.ok && !releaseWaiting(side);

  return (
    <section className="mt-5 rounded-xl border p-4" data-testid="admin-quote">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h3 className="text-base font-bold">Quote and booking</h3>
        {!state ? (
          <span className="rounded-full border px-2 py-0.5 text-xs font-medium text-muted-foreground" data-testid="admin-quote-loading">
            Checking…
          </span>
        ) : booked ? (
          <span className="rounded-full bg-secondary px-2 py-0.5 text-xs font-semibold" data-testid="admin-quote-booked">
            {completed ? "Completed" : state?.released_at ? "Released" : "Booked"} {current?.appointment_at ? when(current.appointment_at, state?.timezone) : ""}
            {state?.arrival_reference ? ` · ${state.arrival_reference}` : ""}
          </span>
        ) : readyToBook ? (
          <span className="rounded-full border border-emerald-300 bg-emerald-50 px-2 py-0.5 text-xs font-semibold text-emerald-900" data-testid="admin-quote-ready">
            Ready to book
          </span>
        ) : (
          <span className="rounded-full border px-2 py-0.5 text-xs font-medium text-muted-foreground" data-testid="admin-quote-blocked">
            Booking blocked: {state.booking_blocked || "not ready"}
          </span>
        )}
      </div>
      <p className="mt-1 text-sm text-muted-foreground">
        A quote is drawn from what the shop confirmed and lasts {state?.quote_ttl_hours || 72} hours.
        The driver is only booked once they have accepted it.
      </p>

      {notice && (
        <p className="mt-2 text-sm font-medium text-destructive" role="alert" data-testid="admin-quote-error">
          {notice}
        </p>
      )}

      {current && (
        <div className="mt-3 rounded-lg border bg-secondary p-3 text-sm" data-testid="admin-quote-current">
          <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
            <span className="font-semibold">
              {current.package_label} · {current.brand} · {current.tire_size}
            </span>
            <span className="font-semibold">{money(current.price_all_in_cents)}</span>
          </div>
          <p className="mt-0.5 text-muted-foreground">
            {current.condition} · {current.status}
            {current.appointment_at ? ` · appointment ${when(current.appointment_at, state?.timezone)}` : " · no appointment yet"}
            {current.status === "sent" ? ` · ${hoursLeft(current.expires_in_seconds)}` : ""}
          </p>
          <p className="mt-1 text-xs text-muted-foreground">
            Sent {when(current.sent_at, state?.timezone)} · expires {when(current.expires_at, state?.timezone)}
          </p>

          {current.status === "sent" && (
            <div className="mt-2 grid gap-2" data-testid="admin-quote-notify">
              <button
                type="button"
                className="t4t-btn-primary t4t-focus"
                onClick={sendLink}
                disabled={busy}
                data-testid="admin-quote-send-link"
              >
                Email the driver the link
              </button>
              {quoteLink && (
                <div
                  className={`rounded-lg border p-2.5 text-xs ${
                    quoteMailFailed
                      ? "border-amber-400 bg-amber-50/80"
                      : "bg-background"
                  }`}
                  data-testid="admin-quote-link-box"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-semibold text-foreground">
                      {quoteMailFailed ? "Mail failed — copy link for driver" : "Driver quote link"}
                    </span>
                    <button
                      type="button"
                      className="t4t-focus rounded-md border bg-card px-2.5 py-1 text-xs font-semibold hover:border-foreground"
                      onClick={copyQuoteLink}
                      data-testid="admin-quote-copy-link"
                    >
                      Copy quote link
                    </button>
                  </div>
                  <div className="mt-1.5 break-all rounded border bg-background px-2 py-1.5 font-mono text-[11px]" data-testid="admin-quote-link">
                    {quoteLink}
                  </div>
                  <p className="mt-1 text-[11px] text-muted-foreground">
                    Driver&rsquo;s own channel only — this link lets the driver accept the quote. Shop name and
                    street stay hidden until you book and release.
                  </p>
                  {copiedNotice && (
                    <p className="mt-1 text-[11px] font-medium text-foreground" role="status" data-testid="admin-quote-copied">
                      {copiedNotice}
                    </p>
                  )}
                </div>
              )}
              {effectiveQuoteDelivery && (
                <p className={effectiveQuoteDelivery.ok ? "text-xs text-muted-foreground" : "text-xs font-medium text-destructive"}
                   data-testid="admin-quote-delivery">
                  {effectiveQuoteDelivery.ok
                    ? `Sent to ${effectiveQuoteDelivery.to}.`
                    : `Not sent: ${effectiveQuoteDelivery.error || "delivery failed"}. Copy or read the link out instead.`}
                </p>
              )}
              <p className="text-xs text-muted-foreground">
                It goes to the address the driver already gave. Nothing new is collected, and the email
                says the shop confirmed the set and the price - never that anything is held or booked.
              </p>
            </div>
          )}

          {current.status === "sent" && !booked && (
            <button
              type="button"
              className="t4t-focus mt-2 rounded-lg border px-3 py-2 text-sm"
              onClick={() => run(() => adminAcceptQuote(token, current.id, {}))}
              disabled={busy}
              data-testid="admin-quote-accept"
            >
              Driver accepted the quote
            </button>
          )}

          {current.status === "accepted" && !booked && (() => {
            const activeCapacity = capacityPreview ?? state?.capacity_status;
            return (
              <div className="mt-2 grid gap-2">
                <label className="block text-sm">
                  Appointment ({state?.timezone || "market time"})
                  <input
                    type="datetime-local"
                    className={input}
                    value={appointment}
                    onChange={(e) => {
                      const next = e.target.value;
                      const prevDate = (appointment || "").slice(0, 10);
                      const nextDate = (next || "").slice(0, 10);
                      setAppointment(next);
                      setOverrideCapacity(false);
                      if (nextDate && nextDate !== prevDate) {
                        checkCapacityForDay(next);
                      } else if (!nextDate) {
                        setCapacityPreview(null);
                      }
                    }}
                    data-testid="admin-quote-appointment"
                  />
                </label>
                {activeCapacity && activeCapacity.capacity > 0 && (
                  <div
                    className={`rounded-lg border px-2.5 py-2 text-xs ${
                      activeCapacity.full
                        ? "border-amber-400 bg-amber-50/90 text-amber-950"
                        : "bg-background text-muted-foreground"
                    }`}
                    data-testid="admin-quote-capacity"
                  >
                    <p className="font-semibold text-foreground">
                      Bay load on {activeCapacity.date}:{" "}
                      {activeCapacity.booked} of {activeCapacity.capacity} booked
                      {activeCapacity.full ? " — full for this day" : ""}
                    </p>
                    {activeCapacity.full && (
                      <p className="mt-0.5 text-[11px]">
                        Pick another day or confirm with the counter before overriding daily bay capacity.
                      </p>
                    )}
                  </div>
                )}
                {(activeCapacity?.full || /override_capacity|capacity/i.test(notice)) && (
                  <label className="inline-flex cursor-pointer items-center gap-2 rounded-lg border border-amber-400/70 bg-amber-50/60 px-2.5 py-2 text-xs font-medium text-amber-950">
                    <input
                      type="checkbox"
                      checked={overrideCapacity}
                      onChange={(e) => setOverrideCapacity(e.target.checked)}
                      data-testid="admin-quote-override-capacity"
                    />
                    <span>Override bay capacity for this booking (shop confirmed extra slot)</span>
                  </label>
                )}
                {overrideCapacity && (
                  <label className="block text-xs font-medium">
                    Who confirmed the extra capacity and what was agreed?
                    <input className="mt-1 min-h-11 w-full rounded-lg border bg-background px-3"
                      value={capacityNote} onChange={(e) => setCapacityNote(e.target.value)}
                      data-testid="admin-quote-capacity-note" />
                  </label>
                )}
                <button
                  type="button"
                  className="t4t-btn-primary t4t-focus disabled:opacity-60"
                  onClick={() => {
                    const payload = {};
                    if (appointment) payload.appointment_at = appointment;
                    if (overrideCapacity) {
                      payload.override_capacity = true;
                      payload.shop_confirmed_capacity = true;
                      payload.note = capacityNote.trim();
                    }
                    run(() => adminBookLead(token, leadId, payload), "book");
                  }}
                  disabled={busy || !state?.can_book || (overrideCapacity && !capacityNote.trim())}
                  data-testid="admin-quote-book"
                >
                  {busy && action === "book" ? "Booking and releasing…" : "Book and release"}
                </button>
                <p className="text-xs text-muted-foreground">
                  Booking sends the driver the shop's name, address, phone and an arrival reference in
                  one message, and tells the shop a driver is coming. No driver contact detail is passed on.
                </p>
              </div>
            );
          })()}
        </div>
      )}

      {!current && (
        <p className="mt-3 text-sm" data-testid="admin-quote-none">
          {state?.quote_blocked || "No quote yet."}
        </p>
      )}

      {state?.can_quote && !booked && (
        <div className="mt-4 rounded-lg border p-3" data-testid="admin-quote-form">
          <p className="text-sm font-semibold">{current ? "Send a replacement quote" : "Send the quote"}</p>
          <div className="mt-2 grid gap-2 sm:grid-cols-2">
            <label className="block text-sm">
              All-in price ($)
              <input
                className={input}
                inputMode="decimal"
                value={price}
                onChange={(e) => setPrice(e.target.value)}
                data-testid="admin-quote-price"
              />
              <span className="mt-1 block text-xs text-muted-foreground">
                Pre-filled from the shop&apos;s confirmation; change it only if the shop corrected it.
              </span>
            </label>
            <label className="block text-sm">
              Appointment the shop offered ({state?.timezone || "market time"})
              <input
                type="datetime-local"
                className={input}
                value={appointment}
                onChange={(e) => setAppointment(e.target.value)}
                data-testid="admin-quote-offer-appointment"
              />
            </label>
            <label className="block text-sm sm:col-span-2">
              Note for the record
              <input
                className={input}
                value={note}
                onChange={(e) => setNote(e.target.value)}
                placeholder="Shop corrected the price on the phone"
                data-testid="admin-quote-note"
              />
            </label>
          </div>
          <button
            type="button"
            className="t4t-btn-primary t4t-focus mt-2"
            onClick={sendQuote}
            disabled={busy}
            data-testid="admin-quote-send"
          >
            {current ? "Replace the quote" : "Send quote"}
          </button>
        </div>
      )}

      {booked && releaseDelivery && (
        <div
          className={`mt-3 rounded-lg border p-3 text-xs ${
            (releaseProblem(releaseDelivery.driver) || releaseProblem(releaseDelivery.shop))
              ? "border-amber-400 bg-amber-50/80 text-amber-950"
              : "bg-secondary/40 text-muted-foreground"
          }`}
          data-testid="admin-quote-release-delivery"
        >
          <p className="font-semibold text-foreground">Release email status</p>
          <ul className="mt-1 space-y-1">
            {releaseDelivery.driver && (
              <li>
                <strong>Driver directions:</strong>{" "}
                {releaseWaiting(releaseDelivery.driver)
                  ? "queued — sending now, retried automatically if the provider fails"
                  : releaseDelivery.driver.ok
                    ? (releaseDelivery.driver.delivered
                        ? `sent to ${releaseDelivery.driver.to}`
                        : `recorded only (${releaseDelivery.driver.transport || "console"} — did not leave server)`)
                    : `NOT SENT (${releaseDelivery.driver.error || releaseDelivery.driver.status}) — relay shop address & Arrival Code ${state?.arrival_reference || ""} directly`}
              </li>
            )}
            {releaseDelivery.shop && (
              <li>
                <strong>Shop booking notice:</strong>{" "}
                {releaseWaiting(releaseDelivery.shop)
                  ? "queued — sending now, retried automatically if the provider fails"
                  : releaseDelivery.shop.ok
                    ? (releaseDelivery.shop.delivered
                        ? `sent to ${releaseDelivery.shop.to}`
                        : `recorded only (${releaseDelivery.shop.transport || "console"} — did not leave server)`)
                    : `NOT SENT (${releaseDelivery.shop.error || releaseDelivery.shop.status}) — confirm with shop counter directly`}
              </li>
            )}
          </ul>
        </div>
      )}

      {visit && (booked || visit.recorded) && (
        <div className="mt-4 rounded-lg border p-3" data-testid="admin-visit">
          <p className="text-sm font-semibold">After the visit</p>
          {visit.recorded ? (
            <p className="mt-1 text-sm" data-testid="admin-visit-recorded">
              {visit.recorded.label}
              {visit.recorded.at ? ` · ${when(visit.recorded.at, state?.timezone)}` : ""}
              {visit.recorded.came
                ? ` · ${money(visit.recorded.install_value_cents)} · referral $${(
                    visit.recorded.referral_fee_cents / 100
                  ).toFixed(2)}`
                : ""}
            </p>
          ) : (
            <>
              <p className="mt-1 text-xs text-muted-foreground">
                Record this once, after the appointment. Came creates the install the shop is billed
                for. Did not come closes the lead honestly and counts as a no-show on the shop&apos;s
                receipt - the shop is never told who or why.
              </p>
              {visit.appointment_in_future && (
                <p
                  className="mt-2 rounded-lg border border-[hsl(var(--t4t-warning-border))] bg-[hsl(var(--t4t-warning-bg))] px-3 py-2 text-xs"
                  data-testid="admin-visit-early-warning"
                >
                  Scheduled for {when(visit.appointment_at)}, which has not arrived yet. Recording now
                  dates the install today and bills the shop for it, so only do this if the driver
                  really did turn up early.
                </p>
              )}
              <input
                className={input}
                value={visitNote}
                onChange={(e) => setVisitNote(e.target.value)}
                placeholder={visit.appointment_in_future ? "Required: explain the early record" : "Optional: what happened"}
                data-testid="admin-visit-note"
              />
              {confirmingVisit ? (
                <div className="mt-2 rounded-lg border p-3" data-testid="admin-visit-confirm">
                  <p className="text-xs">
                    This appointment is still ahead. {confirmingVisit === "came"
                      ? "Confirming records the install now and bills the shop for it."
                      : "Confirming closes the lead as a no-show now, and the shop's receipt counts it."}
                  </p>
                  <div className="mt-2 flex flex-wrap gap-2">
                    <button
                      type="button"
                      className="t4t-btn-primary t4t-focus"
                      onClick={() => recordVisit(confirmingVisit === "came")}
                      disabled={busy || !visitNote.trim()}
                      data-testid="admin-visit-confirm-yes"
                    >
                      {confirmingVisit === "came" ? "Yes, record the install" : "Yes, mark no-show"}
                    </button>
                    <button
                      type="button"
                      className="t4t-focus rounded-lg border px-3 py-2 text-sm"
                      onClick={() => setConfirmingVisit("")}
                      disabled={busy}
                      data-testid="admin-visit-confirm-cancel"
                    >
                      Wait until the appointment
                    </button>
                  </div>
                </div>
              ) : (
                <div className="mt-2 flex flex-wrap gap-2">
                  <button
                    type="button"
                    className="t4t-btn-primary t4t-focus"
                    onClick={() => recordVisit(true)}
                    disabled={busy}
                    data-testid="admin-visit-came"
                  >
                    They came
                  </button>
                  <button
                    type="button"
                    className="t4t-focus rounded-lg border px-3 py-2 text-sm"
                    onClick={() => recordVisit(false)}
                    disabled={busy}
                    data-testid="admin-visit-no-show"
                  >
                    They did not come
                  </button>
                </div>
              )}
              {visit.blocked && (
                <p className="mt-1 text-xs text-muted-foreground" data-testid="admin-visit-blocked">
                  {visit.blocked}
                </p>
              )}
            </>
          )}
        </div>
      )}

      {(state?.quotes || []).length > 1 && (
        <ol className="mt-4 grid gap-1 text-sm" data-testid="admin-quote-history">
          {state.quotes.map((quote) => {
            const label = quote.status === "superseded"
              ? "Earlier quote replaced"
              : quote.status === "expired" ? "Quote expired" : "Quote";
            return (
              <li key={quote.id} className="flex flex-wrap justify-between gap-2 border-b pb-1 last:border-0">
                <span>{label} · {money(quote.price_all_in_cents)}</span>
                <span className="text-muted-foreground">{when(quote.sent_at, state?.timezone)}</span>
              </li>
            );
          })}
        </ol>
      )}
    </section>
  );
}
