import { useState } from "react";
import { ArrowLeft, CheckCircle2, Loader2, Lock, Mail, MessageSquare, Phone } from "lucide-react";
import {
  CONSENT_TEXT,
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
  `t4t-focus min-h-12 w-full rounded-xl border bg-background px-3 text-base ${
    invalid ? "border-destructive" : ""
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
  preferences,
  selectedOffer,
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
          A partner shop still has to confirm the price and the appointment. You are not booked until we
          confirm with you, and there is nothing to pay now.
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
        <p className="text-sm font-semibold uppercase tracking-wide text-[hsl(var(--t4t-cta))]">Your request</p>
        <h1 className="mt-2 text-3xl font-bold tracking-tight sm:text-4xl" data-testid="step-heading">
          Where should we send your options?
        </h1>
        <p className="mt-3 text-base leading-relaxed text-muted-foreground">
          We email you the all-in installed prices for {tireSize || "your size"} in {cityName}. One
          message, no obligation, nothing to pay now.
        </p>
        {/* Said on the last screen before they type, because this is where "ask" competes with
            phoning the shop. It promises our own reply time and nothing about stock. */}
        <p className="mt-2 text-sm font-medium text-muted-foreground" data-testid="contact-desk-promise">
          {DESK_PROMISE}
        </p>
      </div>

      <div className="mb-6 rounded-xl border bg-secondary/60 p-4 text-sm" data-testid="request-summary">
        <p className="font-semibold">Your request</p>
        <ul className="mt-2 grid gap-1 text-muted-foreground">
          {needLabel && <li>{needLabel}</li>}
          {tireCount && (
            <li data-testid="request-summary-tires">
              Tires: {tireCount}, {tireWord} - the all-in price covers all {tireCount}
            </li>
          )}
          {tireSize && <li>Exact size {tireSize}</li>}
          {preferences?.urgency && <li>Timing: {preferences.urgency.replace(/_/g, " ")}</li>}
        </ul>
        {selectedOffer ? (
          <p className="mt-2 font-semibold" data-testid="request-summary-offer">
            {selectedOffer.package_label} — {selectedOffer.brand} {selectedOffer.tire_size} at{" "}
            {selectedOffer.shop_name}: {formatPrice(selectedOffer.price_all_in_cents)} all-in
          </p>
        ) : (
          <p className="mt-2 text-muted-foreground" data-testid="request-summary-open">
            No specific offer chosen. We match every confirmed option in your city.
          </p>
        )}
      </div>

      <form
        onSubmit={(event) => {
          event.preventDefault();
          if (ready) onSubmit();
        }}
        noValidate
        data-testid="contact-form"
      >
        <div className="space-y-5">
          <div>
            <label htmlFor="contact-email" className="mb-2 block text-sm font-semibold">
              Email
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

          <fieldset>
            <legend className="mb-2 text-sm font-semibold">How should we reach you?</legend>
            <p className="mb-2 text-xs text-muted-foreground" data-testid="contact-method-hint">
              Pick the speed you want. Email needs nothing else; text or call needs a mobile number.
            </p>
            <div className="grid gap-3 sm:grid-cols-3">
              {CONTACT_METHOD_OPTIONS.map((option) => {
                const Icon = METHOD_ICONS[option.value] || Mail;
                const checked = effectiveContactMethod(contact) === option.value;
                return (
                  <label
                    key={option.value}
                    className={`t4t-focus flex min-h-[64px] cursor-pointer items-start gap-3 rounded-xl border p-4 transition-colors ${
                      checked
                        ? "border-[hsl(var(--t4t-cta))] bg-[hsl(var(--t4t-wash-1))]"
                        : "bg-card hover:bg-muted"
                    }`}
                    data-testid={`contact-method-${option.value}`}
                  >
                    <input
                      type="radio"
                      name="contact-method"
                      className="mt-1 h-4 w-4 accent-[hsl(var(--t4t-cta))]"
                      value={option.value}
                      checked={checked}
                      onChange={() => edit("method", option.value)}
                    />
                    <span>
                      <span className="flex items-center gap-2 font-medium">
                        <Icon className="h-4 w-4" aria-hidden="true" />
                        {option.label}
                      </span>
                      <span className="mt-0.5 block text-xs text-muted-foreground">{option.hint}</span>
                    </span>
                  </label>
                );
              })}
            </div>
            <FieldError message={problems["contact.preferred_contact_method"]} />
          </fieldset>

          <div>
            <label htmlFor="contact-phone" className="mb-2 block text-sm font-semibold">
              Mobile number <span className="font-normal text-muted-foreground">(optional)</span>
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
            <FieldError message={problems["contact.consent"]} />
          </div>
        </div>

        {request.status === "error" && Object.keys(request.problem || {}).length === 0 && (
          <p className="mt-4 rounded-xl border border-destructive/40 bg-card p-3 text-sm font-medium text-destructive" role="alert" data-testid="contact-submit-error">
            We could not send your request. Please check your connection and try again.
          </p>
        )}

        <div className="mt-8 flex flex-col-reverse gap-3 sm:flex-row sm:items-center sm:justify-between">
          <p className="flex items-start gap-2 text-xs leading-relaxed text-muted-foreground">
            <Lock className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
            Your email is only used to send you these options. No account, no payment details.
          </p>
          <button
            type="submit"
            className="t4t-btn-primary w-full sm:w-auto"
            disabled={!ready}
            data-testid="submit-request"
          >
            {submitting ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                Sending…
              </>
            ) : (
              "Send my request"
            )}
          </button>
        </div>
      </form>
    </section>
  );
}
