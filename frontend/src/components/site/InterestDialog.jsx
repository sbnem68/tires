import { useState } from "react";
import { CheckCircle2, Loader2 } from "lucide-react";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { useSite } from "@/context/SiteContext";
import { getAttribution } from "@/lib/attribution";
import { CONSENT_TEXT, canSubmitInterest, interestProblems } from "@/lib/interest";
import { problemsFrom, submitInterest } from "@/lib/interestApi";

const inputClass = (invalid) =>
  `t4t-focus min-h-11 w-full rounded-xl border bg-background px-3 text-base ${invalid ? "border-destructive" : ""}`;

const FIELD_NAMES = ["firstName", "email", "phone", "consent"];

const FieldError = ({ message }) =>
  message ? (
    <p className="mt-1.5 text-sm font-medium text-destructive" role="alert" data-testid="interest-field-error">
      {message}
    </p>
  ) : null;

/**
 * Coming-soon interest (Checkpoint 7). One way to reach the driver, explicit consent, and nothing else.
 * It never creates a lead, never contacts a shop and never promises availability, so a driver in a city
 * we have not opened yet is not left at a dead end.
 */
export const InterestDialog = () => {
  const { interestCity, closeInterest, openSelector } = useSite();
  const name = interestCity?.name || "";

  const [values, setValues] = useState({ firstName: "", email: "", phone: "", consent: false });
  const [touched, setTouched] = useState({});
  const [status, setStatus] = useState("idle");
  const [server, setServer] = useState({});
  const [serverNote, setServerNote] = useState("");
  const [confirmation, setConfirmation] = useState(null);

  const local = interestProblems(values);
  const problems = {
    ...Object.fromEntries(Object.entries(local).filter(([field]) => touched[field])),
    ...server,
  };
  const edit = (field, value) => {
    setTouched((current) => ({ ...current, [field]: true }));
    setValues((current) => ({ ...current, [field]: value }));
  };

  const reset = () => {
    setValues({ firstName: "", email: "", phone: "", consent: false });
    setTouched({});
    setServer({});
    setServerNote("");
    setStatus("idle");
    setConfirmation(null);
  };

  const close = () => {
    closeInterest();
    reset();
  };

  const submit = async (event) => {
    event.preventDefault();
    if (!canSubmitInterest(values) || status === "submitting") return;
    setStatus("submitting");
    setServer({});
    setServerNote("");
    try {
      const result = await submitInterest({
        city: interestCity?.slug,
        first_name: values.firstName.trim() || null,
        email: values.email.trim(),
        phone: values.phone.trim() || null,
        locale: interestCity?.default_locale || "en-CA",
        consent: true,
        attribution: getAttribution(),
      });
      setConfirmation(result.confirmation);
      setStatus("sent");
    } catch (error) {
      const fields = problemsFrom(error);
      // A problem about something other than a visible field (for example the city going live mid-visit)
      // still has to reach the driver, so it becomes a message rather than being dropped.
      const visible = {};
      let note = "";
      Object.entries(fields).forEach(([field, message]) => {
        if (FIELD_NAMES.includes(field)) visible[field] = message;
        else note = message;
      });
      setServer(visible);
      setServerNote(note);
      setStatus(Object.keys(fields).length ? "error" : "failed");
    }
  };

  return (
    <Dialog open={Boolean(interestCity)} onOpenChange={(open) => !open && close()}>
      <DialogContent className="sm:max-w-md" data-testid="interest-dialog">
        <DialogHeader className="text-left">
          <DialogTitle className="font-heading text-xl">
            {status === "sent" ? `Thanks — we'll be in touch` : `Register interest in ${name}`}
          </DialogTitle>
          <DialogDescription>
            {status === "sent"
              ? `We will let you know the moment we start matching tires in ${name}.`
              : `We are not matching tires in ${name} yet. Leave an email and you will be the first to know when we are.`}
          </DialogDescription>
        </DialogHeader>

        {status === "sent" ? (
          <div data-testid="interest-sent">
            <div className="flex items-start gap-3 rounded-xl border border-[hsl(var(--t4t-cta))]/30 bg-[hsl(var(--t4t-wash-1))] p-3">
              <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
              <p className="text-sm leading-relaxed" data-testid="interest-sent-message">
                {String(confirmation?.message || "").split("\n").filter((line) => line.trim())[0]}
              </p>
            </div>
            <p className="mt-3 text-sm text-muted-foreground">
              This is not a request and no shop has been contacted. You can still choose a city that is open
              today.
            </p>
            <div className="mt-5 flex flex-col gap-2 sm:flex-row sm:justify-end">
              <button
                type="button"
                className="t4t-btn-secondary t4t-focus"
                data-testid="interest-choose-location-button"
                onClick={() => {
                  close();
                  openSelector();
                }}
              >
                Choose a city that is open
              </button>
              <button type="button" className="t4t-btn-primary t4t-focus" data-testid="interest-close-button" onClick={close}>
                Done
              </button>
            </div>
          </div>
        ) : (
          <>
            <ul className="list-disc space-y-1.5 pl-5 text-sm text-foreground">
              <li>It is not a quote request.</li>
              <li>No shop is contacted.</li>
              <li>It does not reserve anything or promise availability in {name}.</li>
            </ul>

            <form onSubmit={submit} noValidate className="space-y-4" data-testid="interest-form">
              <div>
                <label htmlFor="interest-first-name" className="mb-1.5 block text-sm font-semibold">
                  First name <span className="font-normal text-muted-foreground">(optional)</span>
                </label>
                <input
                  id="interest-first-name"
                  type="text"
                  autoComplete="given-name"
                  maxLength={80}
                  className={inputClass(problems.firstName)}
                  value={values.firstName}
                  onChange={(event) => edit("firstName", event.target.value)}
                  data-testid="interest-first-name"
                />
              </div>

              <div>
                <label htmlFor="interest-email" className="mb-1.5 block text-sm font-semibold">
                  Email
                </label>
                <input
                  id="interest-email"
                  type="email"
                  autoComplete="email"
                  maxLength={200}
                  className={inputClass(problems.email)}
                  value={values.email}
                  onChange={(event) => edit("email", event.target.value)}
                  data-testid="interest-email"
                  required
                />
                <FieldError message={problems.email} />
              </div>

              <div>
                <label htmlFor="interest-phone" className="mb-1.5 block text-sm font-semibold">
                  Mobile number <span className="font-normal text-muted-foreground">(optional)</span>
                </label>
                <input
                  id="interest-phone"
                  type="tel"
                  inputMode="tel"
                  autoComplete="tel"
                  className={inputClass(problems.phone)}
                  value={values.phone}
                  onChange={(event) => edit("phone", event.target.value)}
                  data-testid="interest-phone"
                />
                <FieldError message={problems.phone} />
              </div>

              <div className={`rounded-xl border p-3 ${problems.consent ? "border-destructive" : ""}`}>
                <label className="flex cursor-pointer items-start gap-3 text-sm">
                  <input
                    type="checkbox"
                    className="mt-0.5 h-5 w-5 shrink-0 accent-[hsl(var(--t4t-cta))]"
                    checked={values.consent}
                    onChange={(event) => edit("consent", event.target.checked)}
                    data-testid="interest-consent"
                  />
                  <span className="font-medium">{CONSENT_TEXT}</span>
                </label>
                <FieldError message={problems.consent} />
              </div>

              {(status === "failed" || (status === "error" && serverNote)) && (
                <p className="text-sm font-medium text-destructive" role="alert" data-testid="interest-error">
                  {serverNote || "We could not save your interest. Please try again."}
                </p>
              )}

              <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
                <button
                  type="button"
                  className="t4t-btn-secondary t4t-focus order-2 sm:order-1"
                  data-testid="interest-choose-location-secondary"
                  onClick={() => {
                    close();
                    openSelector();
                  }}
                >
                  Choose another city
                </button>
                <button
                  type="submit"
                  className="t4t-btn-primary t4t-focus order-1 sm:order-2"
                  disabled={!canSubmitInterest(values) || status === "submitting"}
                  data-testid="interest-submit"
                >
                  {status === "submitting" ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" /> Saving…
                    </>
                  ) : (
                    "Keep me posted"
                  )}
                </button>
              </div>
            </form>
          </>
        )}
      </DialogContent>
    </Dialog>
  );
};
