import { useState } from "react";
import { ArrowLeft, CheckCircle2, Loader2, Lock, Mail, MessageSquare, Phone } from "lucide-react";
import {
  CONSENT_TEXT,
  MARKETING_CONSENT_TEXT,
  CONTACT_METHOD_LABELS,
  CONTACT_METHOD_OPTIONS,
  canSubmitContact,
  formatPhone,
  contactProblems,
  effectiveContactMethod,
} from "@/lib/contact";
import { formatPrice, packageForNeed, packageWord, tireCountFor } from "@/lib/offers";
import { DESK_PROMISE } from "@/lib/desk";

const FieldError = ({ message }) =>
  message ? (
    <p className="mt-1.5 text-sm font-medium text-destructive" role="alert" data-testid="contact-error">
      {message}
    </p>
  ) : null;

const inputClass = (invalid) =>
  `t4t-focus min-h-[52px] w-full rounded-xl border bg-background px-3.5 text-base shadow-[inset_0_1px_1px_rgba(15,23,42,0.03)] transition-colors duration-150 ${
    invalid ? "border-destructive" : "border-[hsl(var(--input))] hover:border-[hsl(var(--t4t-cta))]/50"
  }`;

const FIELD_KEYS = { firstName: "first_name", phone: "phone", email: "email", method: "preferred_contact_method", consent: "consent" };

const METHOD_ICONS = { email: Mail, text: MessageSquare, call: Phone };

// Step 6 (Checkpoint 7): the request itself. Contact details are required, consent is required, and
// the chosen offer is frozen into the lead. Nothing here creates a quote or an appointment.
export default function ContactStep({
  contact,
  request,
  city,
  cityName,
  need,
  needLabel,
  tireSize,
  vehicleSummary = "",
  preferences,
  selectedOffer,
  offerLocked = false,
  onField,
  onSubmit,
  onBack,
}) {
  // A driver should never meet a red error before they have typed anything: local problems stay
  // hidden until the field has been touched. Server problems always show, because those came back
  // from a real attempt.
  const [touched, setTouched] = useState({});
  // The count is carried onto the confirmation as well as the card: the driver knows what they asked
  // for, and a shop reading the same request must land on the same number without inferring it.
  const packageType = packageForNeed(need) || selectedOffer?.package_type || null;
  const tireCount = tireCountFor(packageType);
  const tireWord = packageWord(packageType);

  if (request.status === "sent" && request.confirmation) {
    const { message, reference } = request.confirmation;
    const paragraphs = String(message || "").split("\n").filter((line) => line.trim());
    return (
      <section data-testid="request-sent">
        <div className="flex items-start gap-3 rounded-xl border border-[hsl(var(--t4t-cta))]/30 bg-[hsl(var(--t4t-wash-1))] p-4">
          <CheckCircle2 className="mt-0.5 h-6 w-6 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
          <div>
            <h1 className="text-xl font-bold tracking-tight sm:text-2xl" data-testid="request-sent-heading">
              Request received
            </h1>
            {paragraphs.map((line) => (
              <p key={line} className="mt-2 text-sm leading-relaxed" data-testid="request-sent-message">
                {line}
              </p>
            ))}
          </div>
        </div>

        <dl className="mt-5 grid gap-2 rounded-xl border bg-card p-4 text-sm" data-testid="request-receipt">
          <div className="flex justify-between gap-4">
            <dt className="text-muted-foreground">Reference</dt>
            <dd className="font-semibold tabular-nums">{reference}</dd>
          </div>
          <div className="flex justify-between gap-4">
            <dt className="text-muted-foreground">City</dt>
            <dd className="font-semibold">{cityName}</dd>
          </div>
          <div className="flex justify-between gap-4">
            <dt className="text-muted-foreground">Tire size</dt>
            <dd className="font-semibold">{tireSize || "Not provided"}</dd>
          </div>
          <div className="flex justify-between gap-4">
            <dt className="text-muted-foreground">Tires</dt>
            <dd className="font-semibold" data-testid="receipt-tires">
              {tireCount ? `${tireCount}, ${tireWord}` : "The shop confirms at the counter"}
            </dd>
          </div>
          <div className="flex justify-between gap-4">
            <dt className="text-muted-foreground">We will contact you by</dt>
            <dd className="font-semibold">
              {CONTACT_METHOD_LABELS[request.confirmation.contact_method] || "Email"}
            </dd>
          </div>
        </dl>

        <p className="mt-4 text-sm leading-relaxed text-muted-foreground">
          Next, a local partner confirms the tires, price, and an install time. Nothing is booked and
          nothing is owed until you approve.
        </p>

        <div className="mt-6 flex flex-col gap-3 sm:flex-row">
          <a href={`/${city || ""}`} className="t4t-btn-secondary t4t-focus w-full text-center sm:w-auto">
            Back to {cityName}
          </a>
        </div>
      </section>
    );
  }

  const local = contactProblems(contact);
  const problems = {
    ...Object.fromEntries(Object.entries(local).filter(([field]) => touched[field])),
    ...(request.problem || {}),
  };
  const edit = (field, value) => {
    // Choosing a channel reveals the detail that channel depends on, so its message appears now
    // rather than only after a failed submit.
    const keys = field === "method" ? ["contact.phone", "contact.email"] : [`contact.${FIELD_KEYS[field] || field}`];
    setTouched((current) => ({ ...current, ...Object.fromEntries(keys.map((key) => [key, true])) }));
    onField(field, value);
  };
  const submitting = request.status === "submitting";
  const ready = canSubmitContact(contact) && !submitting;

  return (
    <section data-testid="contact-step">
      <div className="mb-6">
        {!offerLocked && onBack && (
          <button
            type="button"
            onClick={onBack}
            className="t4t-focus -ml-2 mb-4 inline-flex min-h-10 items-center gap-2 rounded-lg px-2 text-sm font-medium text-muted-foreground hover:text-foreground"
            data-testid="wizard-back-from-contact"
            disabled={submitting}
          >
            <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            Back to prices
          </button>
        )}
        <p className="t4t-eyebrow">Last step &middot; your request</p>
        <h1 className="mt-2 text-[1.7rem] font-bold leading-tight tracking-[-0.025em] sm:text-[2rem]" data-testid="step-heading">
          How should we reach you?
        </h1>
        <p className="mt-2 text-[15px] leading-relaxed text-[hsl(var(--t4t-slate))]">
          We’ll verify {tireSize || "your tires"} with local partners in {cityName} and send back a
          confirmed all-in price. One message, zero obligation, nothing paid online.
        </p>
        {/* Said on the last screen before they type, because this is where "ask" competes with
            phoning the shop. It promises our own reply time and nothing about stock. */}
        <p className="mt-2 text-sm font-medium text-muted-foreground" data-testid="contact-desk-promise">
          {DESK_PROMISE}
        </p>
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-12 lg:gap-8">
      <div className="lg:order-2 lg:col-span-5">
      <div className="overflow-hidden rounded-xl border border-[hsl(var(--t4t-hairline))] bg-card" data-testid="request-summary">
        <div className="flex items-center justify-between gap-3 border-b border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] px-4 py-2.5">
          <p className="text-xs font-semibold uppercase tracking-[0.1em] text-[hsl(var(--t4t-slate))]">What you are asking for</p>
          <span className="text-xs text-[hsl(var(--t4t-slate))]">{cityName}</span>
        </div>
        <div className="px-4 py-3">
          <ul className="grid gap-1.5 text-[13px] text-[hsl(var(--t4t-slate))]">
            {needLabel && <li>{needLabel}</li>}
            {vehicleSummary && <li data-testid="request-summary-vehicle">Vehicle: {vehicleSummary}</li>}
            {tireCount && (
              <li data-testid="request-summary-tires">
                Tires: {tireCount}, {tireWord} - the all-in price covers all {tireCount}
              </li>
            )}
            {tireSize && <li>Exact size {tireSize}</li>}
            {preferences?.urgency && <li>Timing: {preferences.urgency.replace(/_/g, " ")}</li>}
          </ul>
          {selectedOffer ? (
            <div className="mt-3 border-t border-[hsl(var(--t4t-hairline))] pt-3" data-testid="request-summary-offer">
              <div className="flex items-baseline justify-between gap-3">
                <span className="min-w-0 text-[13px]">
                  <span className="block font-semibold text-foreground">{selectedOffer.package_label} — {selectedOffer.brand} {selectedOffer.tire_size}</span>
                  <span className="block text-[hsl(var(--t4t-slate))]">{selectedOffer.shop_name}</span>
                </span>
                <span className="t4t-price shrink-0 text-lg font-bold">{formatPrice(selectedOffer.price_all_in_cents)} <span className="text-xs font-medium text-[hsl(var(--t4t-slate))]">all-in</span></span>
              </div>
              {selectedOffer.shop_identity_hidden && (
                <p className="mt-2 text-[11px] leading-snug text-[hsl(var(--t4t-slate))]" data-testid="request-summary-blind-note">
                  Shop name, street address &amp; phone are sent with your Arrival Code as soon as we book your visit.
                </p>
              )}
            </div>
          ) : (
            <p className="mt-2 text-[13px] text-[hsl(var(--t4t-slate))]" data-testid="request-summary-open">
              No specific offer chosen. We match every confirmed option in your city.
            </p>
          )}
        </div>
      </div>

      <div className="mt-4 hidden rounded-xl border border-[hsl(var(--t4t-hairline))] bg-card p-4 lg:block" data-testid="after-submit">
        <p className="text-xs font-semibold uppercase tracking-[0.1em] text-[hsl(var(--t4t-slate))]">What happens next</p>
        <ol className="mt-3 space-y-2.5">
          {[
            "A real person checks stock and confirms the exact all-in price with a local partner.",
            "You receive your confirmed all-in quote and install time in one message.",
            "You accept if it suits you — then we send the shop name, street address, phone, and Arrival Code. You pay at the shop.",
          ].map((line, index) => (
            <li key={line} className="flex items-start gap-2.5 text-[13px] leading-relaxed text-[hsl(var(--t4t-slate))]">
              <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-[hsl(var(--t4t-surface-2))] text-[11px] font-bold text-[hsl(var(--t4t-cta))] ring-1 ring-[hsl(var(--t4t-hairline))]">
                {index + 1}
              </span>
              {line}
            </li>
          ))}
        </ol>
      </div>
      </div>

      <form className="lg:order-1 lg:col-span-7"
        onSubmit={(event) => {
          event.preventDefault();
          if (ready) onSubmit();
        }}
        noValidate
        data-testid="contact-form"
      >
        <div className="space-y-5">
          <fieldset>
            <legend className="mb-2 text-[15px] font-semibold">How should we reach you?</legend>
            <p className="mb-3 text-sm text-[hsl(var(--t4t-slate))]" data-testid="contact-method-hint">
              Choose how to get your quote. Email needs nothing else; text or call needs a mobile number.
            </p>
            <div className="grid gap-3 sm:grid-cols-3">
              {CONTACT_METHOD_OPTIONS.map((option) => {
                const Icon = METHOD_ICONS[option.value] || Mail;
                const checked = effectiveContactMethod(contact) === option.value;
                return (
                  <label
                    key={option.value}
                    className={`t4t-focus flex min-h-[72px] cursor-pointer items-start gap-3 rounded-xl border p-4 transition-[border-color,background-color,box-shadow] duration-150 ${
                      checked
                        ? "border-[hsl(var(--t4t-cta))] bg-[hsl(var(--t4t-wash-1))] shadow-[0_0_0_1px_hsl(var(--t4t-cta))]"
                        : "border-[hsl(var(--input))] bg-card hover:border-[hsl(var(--t4t-cta))]/50 hover:bg-[hsl(var(--t4t-surface-2))]"
                    }`}
                    data-testid={`contact-method-${option.value}`}
                  >
                    <input
                      type="radio"
                      name="contact-method"
                      className="mt-1 h-5 w-5 shrink-0 accent-[hsl(var(--t4t-cta))]"
                      value={option.value}
                      checked={checked}
                      onChange={() => edit("method", option.value)}
                    />
                    <span>
                      <span className="flex items-center gap-2 text-base font-semibold">
                        <Icon className="h-4 w-4 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                        {option.label}
                      </span>
                      <span className="mt-1 block text-[13px] leading-snug text-[hsl(var(--t4t-slate))]">{option.hint}</span>
                    </span>
                  </label>
                );
              })}
            </div>
            <FieldError message={problems["contact.preferred_contact_method"]} />
          </fieldset>

          <div>
            <label htmlFor="contact-email" className="mb-2 block text-sm font-semibold">
              Email
              {effectiveContactMethod(contact) !== "email" && <span className="ml-1 font-normal text-muted-foreground">(optional)</span>}
            </label>
            <input
              id="contact-email"
              type="email"
              autoComplete="email"
              inputMode="email"
              maxLength={200}
              className={inputClass(problems["contact.email"])}
              value={contact.email}
              onChange={(event) => edit("email", event.target.value)}
              placeholder="you@example.com"
              data-testid="contact-email"
            />
            <FieldError message={problems["contact.email"]} />
            {!problems["contact.email"] && (
              <p className="mt-1 text-xs text-muted-foreground" data-testid="contact-email-hint">
                This is all we need. No phone number, no account, no payment details.
              </p>
            )}
          </div>


          <div>
            <label htmlFor="contact-phone" className="mb-2 block text-sm font-semibold">
              Mobile number
              {effectiveContactMethod(contact) === "email" && <span className="ml-1 font-normal text-muted-foreground">(optional)</span>}
            </label>
            <input
              id="contact-phone"
              type="tel"
              inputMode="tel"
              autoComplete="tel"
              className={inputClass(problems["contact.phone"])}
              value={contact.phone}
              onChange={(event) => edit("phone", event.target.value)}
              placeholder="(613) 555-0142"
              data-testid="contact-phone"
            />
            <FieldError message={problems["contact.phone"]} />
            {!problems["contact.phone"] && formatPhone(contact.phone) !== contact.phone && contact.phone && (
              <p className="mt-1 text-xs text-muted-foreground" data-testid="contact-phone-formatted">
                We will use {formatPhone(contact.phone)}
              </p>
            )}
          </div>

          <div>
            <label htmlFor="contact-first-name" className="mb-2 block text-sm font-semibold">
              First name <span className="font-normal text-muted-foreground">(optional)</span>
            </label>
            <input
              id="contact-first-name"
              type="text"
              autoComplete="given-name"
              maxLength={80}
              className={inputClass(problems["contact.first_name"])}
              value={contact.firstName}
              onChange={(event) => edit("firstName", event.target.value)}
              data-testid="contact-first-name"
            />
            <FieldError message={problems["contact.first_name"]} />
          </div>

          <div>
            <label htmlFor="contact-notes" className="mb-2 block text-sm font-semibold">
              Anything we should know? <span className="font-normal text-muted-foreground">(optional)</span>
            </label>
            <textarea
              id="contact-notes"
              rows={3}
              maxLength={1000}
              className="t4t-focus w-full resize-y rounded-xl border bg-background p-3 text-base"
              value={contact.notes}
              onChange={(event) => onField("notes", event.target.value)}
              placeholder="For example: I am free after 5pm on weekdays"
              data-testid="contact-notes"
            />
          </div>

          <div
            className={`rounded-xl border p-4 ${
              problems["contact.consent"] ? "border-destructive bg-card" : "bg-card"
            }`}
          >
            <label className="flex cursor-pointer items-start gap-3 text-sm" data-testid="contact-consent-wrapper">
              <input
                type="checkbox"
                className="mt-0.5 h-5 w-5 shrink-0 accent-[hsl(var(--t4t-cta))]"
                checked={contact.consent}
                onChange={(event) => edit("consent", event.target.checked)}
                data-testid="contact-consent"
              />
              <span className="font-medium">{CONSENT_TEXT}</span>
            </label>
            <p className="mt-2 pl-8 text-xs text-[hsl(var(--t4t-slate))]">
              Used only to send your confirmed options.{" "}
              <a
                href="/privacy"
                target="_blank"
                rel="noopener noreferrer"
                className="t4t-focus font-medium text-[hsl(var(--t4t-cta))] underline underline-offset-4"
                data-testid="contact-privacy-link"
              >
                Read our privacy policy
              </a>
            </p>
            <FieldError message={problems["contact.consent"]} />
          </div>

          {(effectiveContactMethod(contact) === "email" || String(contact.email || "").trim()) && (
            <div className="rounded-xl border border-dashed border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] p-4" data-testid="contact-marketing-optin-box">
              <label className="flex cursor-pointer items-start gap-3 text-sm" data-testid="contact-marketing-consent-wrapper">
                <input
                  type="checkbox"
                  className="mt-0.5 h-5 w-5 accent-[hsl(var(--t4t-cta))]"
                  checked={contact.marketingOptIn === true}
                  onChange={(event) => onField("marketingOptIn", event.target.checked)}
                  data-testid="contact-marketing-optin"
                />
                <span className="font-normal text-foreground">
                  {MARKETING_CONSENT_TEXT}
                  <span className="ml-1 text-xs text-[hsl(var(--t4t-slate))]">(Optional)</span>
                </span>
              </label>
              <p className="mt-1.5 pl-8 text-xs text-[hsl(var(--t4t-slate))]">
                Sent by Tires4Today — we never sell your email address to third parties.
              </p>
            </div>
          )}
        </div>

        {request.status === "error" && Object.keys(request.problem || {}).length === 0 && (
          <p className="mt-4 rounded-xl border border-destructive/40 bg-card p-3 text-sm font-medium text-destructive" role="alert" data-testid="contact-submit-error">
            We could not send your request. Please check your connection and try again.
          </p>
        )}

        <div className="mt-5 rounded-xl border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] p-4 lg:hidden" data-testid="after-submit-mobile">
          <p className="text-xs font-semibold uppercase tracking-[0.1em] text-[hsl(var(--t4t-slate))]">What happens next</p>
          <ol className="mt-3 space-y-2.5">
            {[
              "A real person checks stock and confirms the exact all-in price with a local partner.",
              "You receive your confirmed all-in quote and install time in one message.",
              "You accept if it suits you — then we send the shop name, street address, phone, and Arrival Code. You pay at the shop.",
            ].map((line, index) => (
              <li key={line} className="flex items-start gap-2.5 text-[13px] leading-relaxed text-[hsl(var(--t4t-slate))]">
                <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-card text-[11px] font-bold text-[hsl(var(--t4t-cta))] ring-1 ring-[hsl(var(--t4t-hairline))]">
                  {index + 1}
                </span>
                {line}
              </li>
            ))}
          </ol>
          <p className="mt-3 text-[13px] font-medium text-foreground">
            Nothing is booked until you approve, and the shop confirms a time.
          </p>
        </div>

        {selectedOffer && (
          <p className="mt-5 text-sm leading-relaxed text-[hsl(var(--t4t-slate))] lg:hidden" data-testid="request-submit-recap">
            Your request: {tireCount ? `${tireCount} tires` : "tires"}{tireSize ? ` · ${tireSize}` : ""} · {formatPrice(selectedOffer.price_all_in_cents)} all-in, subject to confirmation.
          </p>
        )}

        <div className="mt-5 flex flex-col gap-3">
          <button
            type="submit"
            className="t4t-btn-primary w-full sm:w-auto sm:min-w-[240px]"
            disabled={!ready}
            data-testid="submit-request"
          >
            {submitting ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                Sending…
              </>
            ) : (
              "Get my confirmed quote"
            )}
          </button>
          <p className="flex items-start gap-2 text-xs leading-relaxed text-[hsl(var(--t4t-slate))]">
            <Lock className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            Your details are only used to send you these options. No account, no payment details.
          </p>
        </div>


      </form>
      </div>
    </section>
  );
}
