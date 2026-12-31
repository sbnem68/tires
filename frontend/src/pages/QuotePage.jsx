import { formatInstant } from "@/lib/dateTime";
import { useCallback, useEffect, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { CalendarPlus, CheckCircle2, Clock, ExternalLink, Mail, MapPin, Phone, RefreshCw, X } from "lucide-react";
import OfferPhotos from "@/components/site/OfferPhotos";
import { Seo } from "@/components/site/Seo";
import { acceptQuote, answerReminder, getQuote, quoteProblem, requestRecheck, resendQuote } from "@/lib/quoteApi";
import { formatPhone } from "@/lib/contact";

/**
 * The driver's quote, opened from the link we sent them (Checkpoint 8).
 *
 * What this page may say, per ROADMAP.md section 1a: the shop has confirmed this set at this price,
 * the price holds until the quote expires, and accepting tells us the driver intends to come. What it
 * must never say: that stock is locked, that the appointment is booked, or that anything has been
 * paid. The driver pays the shop, in person, and the shop is the one who fits the tires.
 */

const when = (iso, zone) => formatInstant(iso, zone);

const hoursLeft = (seconds) => {
  if (typeof seconds !== "number") return "";
  if (seconds <= 0) return "";
  const hours = Math.floor(seconds / 3600);
  if (hours >= 1) return `${hours} hour${hours === 1 ? "" : "s"} left`;
  const minutes = Math.max(1, Math.floor(seconds / 60));
  return `${minutes} minute${minutes === 1 ? "" : "s"} left`;
};

const money = (quote) => quote?.price_display || "";

const TIMING_PREFERENCES = [
  "Matches shop's offered window",
  "Tomorrow morning",
  "Tomorrow afternoon",
  "Flexible — reach out to pick a time",
];

function mapsUrlFor(shop, city) {
  const parts = [shop?.name, shop?.address, city, shop?.postal_code].filter(Boolean);
  if (parts.length === 0) return "";
  return `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(parts.join(", "))}`;
}

function formatIcsStamp(date) {
  return date.toISOString().replace(/[-:]/g, "").replace(/\.\d{3}Z$/, "Z");
}

function downloadAppointmentIcs(quote) {
  if (!quote?.appointment_at || typeof window === "undefined") return;
  const start = new Date(quote.appointment_at);
  if (Number.isNaN(start.getTime())) return;
  const end = new Date(start.getTime() + 60 * 60 * 1000);
  const shop = quote.shop || {};
  const location = [shop.name, shop.address, quote.city, shop.postal_code].filter(Boolean).join(", ");
  const summary = `Tire install — ${quote.brand || ""} ${quote.tire_size || ""}`.trim();
  const desc = [
    quote.arrival_reference ? `Arrival Code: ${quote.arrival_reference}` : "",
    quote.price_display ? `Confirmed all-in price: ${quote.price_display} (pay at shop)` : "",
    shop.counter_contact_name ? `Ask for: ${shop.counter_contact_name}` : "",
    shop.phone ? `Shop phone: ${shop.phone}` : "",
  ].filter(Boolean).join("\\n");
  const lines = [
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    "PRODID:-//Tires4Today//Arrival Pass//EN",
    "BEGIN:VEVENT",
    `DTSTART:${formatIcsStamp(start)}`,
    `DTEND:${formatIcsStamp(end)}`,
    `SUMMARY:${summary}`,
    location ? `LOCATION:${location}` : "",
    desc ? `DESCRIPTION:${desc}` : "",
    "END:VEVENT",
    "END:VCALENDAR",
  ].filter(Boolean).join("\r\n");
  const blob = new Blob([lines], { type: "text/calendar;charset=utf-8" });
  const href = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = href;
  a.download = `tires4today-${quote.arrival_reference || "install"}.ics`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(href);
}

/**
 * "All in" is the only claim this page makes about money, so it shows its parts. A line that is not
 * covered is shown as not covered: hiding it is how a quote turns into an argument at the counter.
 */
function Inclusions({ items, testId }) {
  if (!Array.isArray(items) || items.length === 0) return null;
  return (
    <ul className="mt-4 space-y-1" data-testid={testId}>
      {items.map((item) => (
        <li key={item.label} className="flex items-center gap-2 text-sm">
          {item.included ? (
            <CheckCircle2 className="h-4 w-4 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
          ) : (
            <X className="h-4 w-4 shrink-0 text-muted-foreground" aria-hidden="true" />
          )}
          <span className={item.included ? "" : "text-muted-foreground"}>
            {item.label}
            {item.included ? "" : " — not included"}
          </span>
        </li>
      ))}
    </ul>
  );
}

/** Append a trailing full stop only when the text does not already end in sentence punctuation (e.g. "p.m."). */
function endSentence(text) {
  const cleaned = String(text || "").trim();
  if (!cleaned) return "";
  return /[.!?]$/.test(cleaned) ? cleaned : `${cleaned}.`;
}

/**
 * Who confirmed the price and when. This is the line a listing site cannot print, and the reason a
 * driver trusts the number: a person at the shop said it, at a time we can name.
 */
function CheckedLine({ checked, shopName, zone }) {
  if (!checked || !checked.confirmed_at) return null;
  const by = checked.confirmed_by === "shop" ? "the shop" : "our desk";
  return (
    <p className="mt-4 rounded-xl bg-muted p-3 text-xs text-muted-foreground" data-testid="quote-checked">
      {endSentence(`Checked with ${shopName || "the shop"} (${by}) ${when(checked.confirmed_at, zone)}`)}
      {checked.window ? ` ${endSentence(`They can take it ${checked.window}`)}` : ""}
    </p>
  );
}

/**
 * What happened to the email we sent. Two things matter here: it never says a message arrived when it
 * did not, and it always leaves the driver a way back to the price. A quote whose mail was filtered
 * used to be a phone call; now it is one tap.
 */
function EmailLine({ email, sending, note, problem, onResend, zone }) {
  if (!email?.on_file) return null;
  const sent = email.sent_at ? when(email.sent_at, zone) : "";
  return (
    <div className="mt-6 rounded-2xl border bg-muted/40 p-4" data-testid="quote-email">
      <p className="flex items-start gap-2 text-sm" data-testid="quote-email-line">
        <Mail className="mt-0.5 h-4 w-4 shrink-0 text-muted-foreground" aria-hidden="true" />
        <span>
          {email.emailed
            ? endSentence(`We sent this quote to ${email.masked_to}${sent ? ` ${sent}` : ""}`)
            : email.ever_provider_accepted
              ? `The latest send didn’t go out, but an earlier copy went to ${email.masked_to}. This page is always your copy.`
            : email.delivery_status === "unknown"
              ? `We can’t verify whether this quote was emailed to ${email.masked_to}. This page is your copy.`
            : `We couldn’t email this quote to ${email.masked_to} yet, so this page is your copy.`}
        </span>
      </p>
      <p className="mt-2 pl-6 text-xs text-muted-foreground">
        {email.emailed
          ? "If it hasn’t arrived, check your spam folder or send it again."
          : "Try sending it again, or show this page at the shop."}
      </p>
      {email.can_resend && (
        <button
          type="button"
          onClick={onResend}
          disabled={sending}
          className="t4t-btn-secondary t4t-focus mt-3 ml-6 min-h-[40px] px-4 disabled:opacity-60"
          data-testid="quote-resend"
        >
          {sending ? "Sending…" : "Email it to me again"}
        </button>
      )}
      {note && (
        <p className="mt-2 pl-6 text-sm font-medium" data-testid="quote-resend-note">{note}</p>
      )}
      {problem && (
        <p className="mt-2 pl-6 text-sm font-medium text-red-600" role="alert" data-testid="quote-resend-problem">
          {problem}
        </p>
      )}
    </div>
  );
}

function Row({ label, value, testId }) {
  if (!value) return null;
  return (
    <div className="flex items-baseline justify-between gap-4 border-b py-3 last:border-b-0">
      <dt className="text-sm text-muted-foreground">{label}</dt>
      <dd className="text-right text-sm font-medium" data-testid={testId}>{value}</dd>
    </div>
  );
}

export default function QuotePage() {
  const { token } = useParams();
  const [quote, setQuote] = useState(null);
  const [loading, setLoading] = useState(true);
  const [problem, setProblem] = useState("");
  const [accepting, setAccepting] = useState(false);
  const [acceptProblem, setAcceptProblem] = useState("");
  const [timingPref, setTimingPref] = useState("");
  const [checking, setChecking] = useState(false);
  const [checkProblem, setCheckProblem] = useState("");
  const [checkAsked, setCheckAsked] = useState(false);
  const [resending, setResending] = useState(false);
  const [resendNote, setResendNote] = useState("");
  const [resendProblem, setResendProblem] = useState("");
  const [reminderAnswer, setReminderAnswer] = useState("");
  const [reminderProblem, setReminderProblem] = useState("");
  const [searchParams] = useSearchParams();
  const reminderReply = searchParams.get("reply");

  const load = useCallback(() => {
    let live = true;
    setLoading(true);
    setProblem("");
    getQuote(token)
      .then((data) => { if (live) setQuote(data); })
      .catch((error) => { if (live) setProblem(quoteProblem(error)); })
      .finally(() => { if (live) setLoading(false); });
    return () => { live = false; };
  }, [token]);

  useEffect(() => load(), [load]);

  // The two one-tap answers in the day-before reminder land here, on the driver's own quote page. The
  // answer is recorded once; neither answer moves the appointment, so the page keeps showing it as it is.
  useEffect(() => {
    const answer = reminderReply === "coming" || reminderReply === "another_time" ? reminderReply : "";
    if (!answer) return undefined;
    let live = true;
    answerReminder(token, answer)
      .then((data) => { if (live) setReminderAnswer(data.reply || answer); })
      .catch((error) => { if (live) setReminderProblem(quoteProblem(error)); });
    return () => { live = false; };
  }, [token, reminderReply]);

  const accept = () => {
    setAccepting(true);
    setAcceptProblem("");
    acceptQuote(token, timingPref)
      .then((data) => setQuote(data.quote))
      .catch((error) => {
        setAcceptProblem(quoteProblem(error));
        // The refusal may be about state (it expired while the page was open), so re-read it.
        load();
      })
      .finally(() => setAccepting(false));
  };

  const askForCheck = () => {
    setChecking(true);
    setCheckProblem("");
    requestRecheck(token)
      .then((data) => {
        setCheckAsked(true);
        if (data?.quote) setQuote(data.quote);
      })
      .catch((error) => setCheckProblem(quoteProblem(error)))
      .finally(() => setChecking(false));
  };

  const resend = () => {
    setResending(true);
    setResendProblem("");
    setResendNote("");
    resendQuote(token)
      .then((data) => {
        setQuote((previous) => (previous ? { ...previous, email: data.email } : previous));
        setResendNote(data?.email?.emailed
          ? `Sent again to ${data.email.masked_to}.`
          : "The latest send did not go out. This page is your copy — try again in a few minutes.");
      })
      .catch((error) => setResendProblem(quoteProblem(error)))
      .finally(() => setResending(false));
  };

  const recheck = quote?.recheck;
  const canAskForCheck = Boolean(recheck?.can_request);
  const askedBefore = Boolean(checkAsked || recheck?.requested_at);

  const shop = quote?.shop;
  const shopIdentityHidden = Boolean(!quote?.released && (shop?.identity_hidden || !shop));

  return (
    <div className="min-h-screen bg-background" data-testid="quote-page">
      <Seo title="Your tire quote" indexable={false} />
      <header className="border-b bg-background">
        <div className="t4t-container flex h-16 items-center">
          <Link to="/" className="t4t-focus rounded-md font-heading text-xl font-bold tracking-tight" data-testid="quote-wordmark">
            Tires<span className="text-[hsl(var(--t4t-cta))]">4</span>Today
          </Link>
        </div>
      </header>

      <main className="t4t-container max-w-2xl py-10">
        {loading && (
          <div className="h-64 animate-pulse rounded-2xl border bg-muted" data-testid="quote-loading" />
        )}

        {!loading && problem && (
          <div className="rounded-2xl border bg-card p-6" data-testid="quote-problem">
            <h1 className="font-heading text-2xl font-bold tracking-tight">We can’t open this quote</h1>
            <p className="mt-2 text-sm text-muted-foreground">{problem}</p>
            <p className="mt-4 text-sm">
              Reply to the message you got and we’ll send a fresh link.
            </p>
          </div>
        )}

        {!loading && quote?.status === "superseded" && (
          <div className="rounded-2xl border bg-card p-6" data-testid="quote-superseded">
            <h1 className="font-heading text-2xl font-bold">This price is no longer current</h1>
            <p className="mt-2 text-sm">
              Please don’t travel based on this quote. Your request is still open — reply to our message
              and we’ll send you the latest price a shop has confirmed.
            </p>
            <Link className="mt-4 inline-block underline" to="/contact">Questions? Contact the desk</Link>
          </div>
        )}

        {!loading && quote && quote.status !== "superseded" && (
          <>
            {reminderAnswer && (
              <div className="mb-4 rounded-2xl border bg-muted/40 p-4 text-sm" data-testid="quote-reminder-answer">
                {reminderAnswer === "another_time"
                  ? "Thanks — we’ve told the desk you need another time. Someone will call you to arrange it with the shop. Your appointment has not changed."
                  : "Thanks — we’ve noted that you’re coming. Your appointment has not changed."}
              </div>
            )}
            {reminderProblem && (
              <p className="mb-4 rounded-2xl border bg-card p-4 text-sm text-red-600" role="alert" data-testid="quote-reminder-problem">
                {reminderProblem}
              </p>
            )}
            <h1 className="font-heading text-3xl font-bold tracking-tight" data-testid="quote-heading">
              {quote.accepted ? "You’re all set — quote accepted" : "Your confirmed quote"}
            </h1>
            <p className="mt-2 text-sm text-muted-foreground" data-testid="quote-intro">
              {!shopIdentityHidden && shop
                ? (quote.accepted
                  ? `${shop.name} has your acceptance and will expect you at your appointment. Pay the shop when you arrive.`
                  : `${shop.name} confirmed these tires and this price. Nothing is paid yet.`)
                : (quote.accepted
                  ? "Our verified local partner confirmed these tires and this price, and we have your acceptance. Your visit is being booked — the shop's name, street address, phone, and Arrival Code follow as soon as it is."
                  : "A verified local partner shop confirmed these tires and this price. Nothing is paid yet — accept below and we'll send the shop's name, address, and Arrival Code once booked.")}
            </p>

            <EmailLine
              zone={quote.timezone}
              email={quote.email}
              sending={resending}
              note={resendNote}
              problem={resendProblem}
              onResend={resend}
            />

            <section className="mt-6 rounded-2xl border bg-card p-6" aria-labelledby="quote-set">
              <h2 id="quote-set" className="font-heading text-lg font-semibold">
                {quote.package_label === "Pair" ? "The pair" : "The set"}
              </h2>
              <dl className="mt-2">
                <Row label="Tires" value={`${quote.package_label} · ${quote.condition === "used" ? "used" : "new"}`} testId="quote-package" />
                <Row label="Size" value={quote.tire_size} testId="quote-size" />
                {quote.vehicle ? <Row label="Vehicle" value={quote.vehicle} testId="quote-vehicle" /> : null}
                <Row label="Brand" value={quote.brand} testId="quote-brand" />
              </dl>
              <OfferPhotos
                photos={quote.photos}
                alt={`${quote.brand} ${quote.package_label} at ${shop?.name || "a verified local partner"}`}
                testId="quote-photos"
                className="mt-4"
              />
              <p className="mt-4 flex items-baseline gap-2">
                <span className="font-heading text-3xl font-bold" data-testid="quote-price">{money(quote)}</span>
                <span className="text-sm text-muted-foreground">all-in, installed</span>
              </p>
              <Inclusions items={quote.inclusions} testId="quote-inclusions" />
              <CheckedLine zone={quote.timezone} checked={quote.checked} shopName={shopIdentityHidden ? "our local partner" : shop?.name} />
            </section>

            <section className="mt-4 rounded-2xl border bg-card p-6" aria-labelledby="quote-where">
              <h2 id="quote-where" className="font-heading text-lg font-semibold">Where and when</h2>
              {/* Double-blind release gate: before the desk books the visit (`quote.released`),
                  only the privacy-safe partner area label is returned. The real shop name, street,
                  postal code, phone, counter contact, and Arrival Code are absent from the payload
                  until booking release. */}
              {shop?.name && (
                <p className="mt-3 text-sm font-medium" data-testid="quote-shop">{shop.name}</p>
              )}
              {quote.released && shop?.address && (
                <p className="mt-1 flex items-start gap-2 text-sm text-muted-foreground" data-testid="quote-address">
                  <MapPin className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
                  <span>{[shop.address, quote.city, shop.postal_code].filter(Boolean).join(", ")}</span>
                </p>
              )}
              {quote.released && shop?.phone && (
                <p className="mt-1 flex items-center gap-2 text-sm">
                  <Phone className="h-4 w-4 shrink-0" aria-hidden="true" />
                  <a className="underline" href={`tel:${shop.phone}`} data-testid="quote-phone">{formatPhone(shop.phone)}</a>
                </p>
              )}
              {quote.released && quote.arrival_reference && (
                <div
                  className="mt-4 rounded-2xl border-2 border-[hsl(var(--t4t-cta))] bg-[hsl(var(--t4t-wash-1))]/60 p-4"
                  data-testid="quote-arrival-pass"
                >
                  <p className="text-[11px] font-semibold uppercase tracking-[0.12em] text-[hsl(var(--t4t-cta))]">
                    Show your Tires4Today arrival pass at the counter
                  </p>
                  <div className="mt-1.5 flex flex-wrap items-baseline justify-between gap-2">
                    <p
                      className="font-heading text-2xl font-bold tracking-wider text-foreground tabular-nums"
                      data-testid="quote-arrival-reference"
                    >
                      {quote.arrival_reference}
                    </p>
                    <p className="t4t-price text-lg font-bold text-foreground">
                      {money(quote)} <span className="text-xs font-normal text-muted-foreground">all-in · pay at shop</span>
                    </p>
                  </div>
                  <div className="mt-3 flex flex-wrap gap-2">
                    {mapsUrlFor(shop, quote.city) && (
                      <a
                        href={mapsUrlFor(shop, quote.city)}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="t4t-btn-secondary t4t-focus inline-flex min-h-[40px] items-center gap-1.5 px-3 text-xs font-semibold"
                        data-testid="quote-directions-link"
                      >
                        <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
                        Get directions
                      </a>
                    )}
                    {quote.appointment_at && (
                      <button
                        type="button"
                        onClick={() => downloadAppointmentIcs(quote)}
                        className="t4t-btn-secondary t4t-focus inline-flex min-h-[40px] items-center gap-1.5 px-3 text-xs font-semibold"
                        data-testid="quote-calendar-download"
                      >
                        <CalendarPlus className="h-3.5 w-3.5" aria-hidden="true" />
                        Add to calendar
                      </button>
                    )}
                  </div>
                </div>
              )}
              {!quote.released && (
                <>
                  <Row label="City" value={quote.city} testId="quote-city" />
                  {quote.area && <Row label="Area" value={quote.area} testId="quote-area" />}
                  <p className="mt-3 flex items-start gap-2 text-sm text-muted-foreground" data-testid="quote-release-note">
                    <MapPin className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
                    <span>
                      The shop&rsquo;s name, street address, and phone are sent with your Arrival Code as soon as we book your visit — accepting the quote is the next step.
                    </span>
                  </p>
                </>
              )}
              <Row label="Offered install time" value={when(quote.appointment_at, quote.timezone)} testId="quote-appointment" />
              {/* Only while the shop has not named a time. The sentence is the backend's, so the
                  intake confirmation and this page can never disagree about the notice we assume. */}
              {!quote.appointment_at && quote.earliest_notice?.line && (
                <p className="mt-3 text-sm text-muted-foreground" data-testid="quote-earliest-notice">
                  No time set yet. {quote.earliest_notice.line}
                </p>
              )}
              {quote.released && shop?.counter_contact_name && (
                <Row label="Ask for at the counter" value={shop.counter_contact_name} testId="quote-contact" />
              )}
            </section>

            {!quote.accepted && (canAskForCheck || askedBefore) && (
              <div className="mt-4 rounded-2xl border bg-card p-6" data-testid="quote-recheck">
                <p className="font-semibold">
                  {askedBefore ? "We’re checking that price for you" : "Is this still the price?"}
                </p>
                <p className="mt-2 text-sm text-muted-foreground">
                  {askedBefore
                    ? `We have your request and we’ll come back to you as soon as the shop confirms. Nothing to do until then.`
                    : `The shop confirmed this ${recheck?.age_hours ? `${recheck.age_hours} hours` : "a while"} ago. Prices move, so one tap asks us to confirm it again before you drive over.`}
                </p>
                {canAskForCheck && !askedBefore && (
                  <button
                    type="button"
                    onClick={askForCheck}
                    disabled={checking}
                    className="t4t-btn-secondary t4t-focus mt-4 w-full min-h-[44px] disabled:opacity-60"
                    data-testid="quote-recheck-button"
                  >
                    {checking ? "Asking…" : "Check this price again"}
                  </button>
                )}
                {checkProblem && (
                  <p className="mt-2 text-sm font-medium text-red-600" role="alert" data-testid="quote-recheck-problem">
                    {checkProblem}
                  </p>
                )}
              </div>
            )}

            {quote.accepted ? (
              <div className="mt-4 rounded-2xl border border-[hsl(var(--t4t-cta))] bg-card p-6" data-testid="quote-accepted">
                <p className="flex items-center gap-2 font-semibold">
                  <CheckCircle2 className="h-5 w-5 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                  Accepted{quote.accepted_at ? ` ${when(quote.accepted_at, quote.timezone)}` : ""}
                </p>
                <p className="mt-2 text-sm text-muted-foreground">
                  {quote.released
                    ? "Bring your vehicle at the time above. Tell the counter you booked through Tires4Today and show your Arrival Code. Need to reschedule? Call the shop directly. Nothing has been charged."
                    : "We have your acceptance and the desk is booking your visit. As soon as we book it, the address, the phone and your arrival reference arrive by email and appear here. Nothing has been charged."}
                </p>
                {!quote.released && (
                  <button
                    type="button"
                    onClick={load}
                    className="t4t-btn-secondary t4t-focus mt-3 inline-flex min-h-[40px] items-center gap-1.5 px-3.5 text-xs font-semibold"
                    data-testid="quote-refresh-status"
                  >
                    <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
                    Check booking status
                  </button>
                )}
              </div>
            ) : quote.can_accept ? (
              <div className="mt-4 rounded-2xl border bg-card p-6">
                <p className="text-sm text-muted-foreground" data-testid="quote-expiry">
                  <Clock className="mr-1 inline h-4 w-4" aria-hidden="true" />
                  {endSentence(
                    `This price holds until ${when(quote.expires_at, quote.timezone)}${hoursLeft(quote.expires_in_seconds) ? ` — ${hoursLeft(quote.expires_in_seconds)}` : ""}`
                  )}
                </p>
                <div className="mt-4" data-testid="quote-timing-prefs">
                  <p className="text-xs font-semibold text-foreground">
                    Preferred install timing <span className="font-normal text-muted-foreground">(optional)</span>
                  </p>
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {TIMING_PREFERENCES.map((option) => {
                      const active = timingPref === option;
                      return (
                        <button
                          key={option}
                          type="button"
                          onClick={() => setTimingPref(active ? "" : option)}
                          aria-pressed={active}
                          className={`t4t-focus rounded-full border px-3 py-1.5 text-xs transition ${
                            active
                              ? "border-[hsl(var(--t4t-cta))] bg-[hsl(var(--t4t-wash-1))] font-semibold text-[hsl(var(--t4t-cta))]"
                              : "bg-background text-muted-foreground hover:bg-muted"
                          }`}
                        >
                          {option}
                        </button>
                      );
                    })}
                  </div>
                </div>
                <button
                  type="button"
                  onClick={accept}
                  disabled={accepting}
                  className="t4t-btn-primary t4t-focus mt-4 w-full min-h-[48px] disabled:opacity-60"
                  data-testid="quote-accept"
                >
                  {accepting ? "Accepting…" : "Accept this quote"}
                </button>
                <p className="mt-3 text-xs text-muted-foreground">
                  No payment or card needed — accepting tells us you’re coming. You pay the shop at install.
                </p>
                {acceptProblem && (
                  <p className="mt-2 text-sm font-medium text-red-600" role="alert" data-testid="quote-accept-problem">
                    {acceptProblem}
                  </p>
                )}
              </div>
            ) : (
              <div className="mt-4 rounded-2xl border bg-card p-6" data-testid="quote-expired">
                <p className="font-semibold">This quote has expired</p>
                <p className="mt-2 text-sm text-muted-foreground">
                  Prices only hold for a few days, and this one has passed. Reply to the message you
                  got and we’ll ask the shop for a current price, or start a fresh request below.
                </p>
                <Link
                  to="/tire-match"
                  className="t4t-btn-primary t4t-focus mt-4 inline-flex min-h-[44px] w-full sm:w-auto"
                  data-testid="quote-expired-restart"
                >
                  Start a new tire match
                </Link>
              </div>
            )}

            <p className="mt-6 text-xs text-muted-foreground">
              The shop installs your tires and takes payment. If anything about the tires or the price looks
              wrong, tell us before you drive over.
            </p>
          </>
        )}
      </main>
    </div>
  );
}
