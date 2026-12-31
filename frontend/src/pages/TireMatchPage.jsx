import { useCallback, useEffect, useMemo, useReducer, useRef, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { ArrowLeft, ArrowRight, Check, ChevronRight, Info, ShieldCheck } from "lucide-react";
import { PageShell, useCarry } from "@/components/site/PageShell";
import { Seo } from "@/components/site/Seo";
import VehicleTireStep from "@/components/site/VehicleTireStep";
import PreferencesStep from "@/components/site/PreferencesStep";
import OffersResults from "@/components/site/OffersResults";
import ContactStep from "@/components/site/ContactStep";
import { useSite } from "@/context/SiteContext";
import { focusQuietly, landAt } from "@/lib/landing";
import {
  canContinueLocation,
  canContinueNeed,
  createInitialWizardState,
  markUrlCityApplied,
  maxPriceCentsFor,
  BUDGET_OPTIONS,
  NEED_OPTIONS,
  outcomeCopy,
  PRIORITY_OPTIONS,
  RADIUS_OPTIONS,
  resolveInitialCity,
  URGENCY_OPTIONS,
  clearWizardProgress,
  formatVehicleSummary,
  saveWizardProgress,
  wizardReducer,
  conditionFilter,
} from "@/lib/tireMatchWizard";
import { createIdempotencyKey, effectiveContactMethod, normalizePhone } from "@/lib/contact";
import { getAttribution } from "@/lib/attribution";
import { problemsFrom, submitLead } from "@/lib/leadsApi";
import { fetchCityOffers } from "@/lib/offersApi";

const FieldLabel = ({ htmlFor, children, optional = false }) => (
  <label htmlFor={htmlFor} className="mb-2 block text-sm font-semibold">
    {children}
    {optional && <span className="ml-1 font-normal text-muted-foreground">(optional)</span>}
  </label>
);

const STEP_NAMES = ["City", "Need", "Size", "Preferences", "Prices", "Request"];

const WizardProgress = ({ step, canJumpBack = false, onGotoStep }) => (
  <div className="mb-7" data-testid="wizard-progress">
    <div className="mb-3 flex items-baseline justify-between gap-4">
      <span className="text-xs font-semibold uppercase tracking-[0.12em] text-[hsl(var(--t4t-slate))]" data-testid="wizard-progress-label">
        Step {step} of {STEP_NAMES.length}
      </span>
      <span
        className="text-xs font-medium text-[hsl(var(--t4t-slate))]"
        data-testid="wizard-progress-remaining"
      >
        {step === 6 ? "Last step" : `${STEP_NAMES.length - step} to go`}
      </span>
    </div>
    <div
      role="progressbar"
      aria-label="Wizard progress"
      aria-valuemin="1"
      aria-valuemax={STEP_NAMES.length}
      aria-valuenow={step}
      className="flex items-center gap-1.5"
    >
      {STEP_NAMES.map((name, index) => (
        <span
          key={name}
          className={`h-2 flex-1 rounded-full transition-colors duration-300 ${
            index + 1 <= step ? "bg-[hsl(var(--t4t-cta))]" : "bg-[hsl(var(--t4t-hairline))]"
          }`}
        />
      ))}
    </div>
    <ol className="mt-3 hidden justify-between gap-1 text-xs font-medium text-[hsl(var(--t4t-slate))] sm:flex">
      {STEP_NAMES.map((name, index) => {
        const target = index + 1;
        const done = target < step;
        const active = target === step;
        return (
          <li key={name} className="flex items-center gap-1">
            {done && canJumpBack && onGotoStep ? (
              <button
                type="button"
                onClick={() => onGotoStep(target)}
                className="t4t-focus inline-flex items-center gap-1 rounded px-1 py-0.5 text-[hsl(var(--t4t-cta))] hover:underline"
              >
                <Check className="h-3.5 w-3.5" aria-hidden="true" />
                {name}
              </button>
            ) : (
              <span className={active ? "font-semibold text-foreground" : ""}>{name}</span>
            )}
          </li>
        );
      })}
    </ol>
  </div>
);

/**
 * Open a step at its own beginning, with the reader's focus carried along.
 *
 * A step answers a different question from the one before it, so where the previous answer happened to
 * leave the page is never the right place to start the next one: from the bottom of a tall vehicle
 * step, "Continue" used to open the preferences question somewhere in its middle. Every step and the
 * "Request received" confirmation now open the same way, whichever control moved them there — Continue,
 * Back, a summary chip, or an offer's request link.
 */
const landOnStep = (card) => {
  if (!card) return;
  landAt(card, { smooth: true });
  focusQuietly(card.querySelector("h1, h2"));
};

/**
 * Compact mobile summary strip (Steps 2-5) so phone users can always see what they picked and tap
 * back to edit without hunting for Back buttons.
 */
const MobileSummaryStrip = ({ state, city, dispatch }) => {
  if (state.step <= 1 || state.step >= 6 || state.request.status === "sent") return null;
  const needLabel = NEED_OPTIONS.find((option) => option.value === state.need)?.label;
  const chips = [
    city?.name ? { key: "city", label: city.name, step: 1 } : null,
    needLabel && state.step > 2 ? { key: "need", label: needLabel, step: 2 } : null,
    state.vehicle.tireSize && state.step > 3 ? { key: "size", label: state.vehicle.tireSize, step: 3 } : null,
  ].filter(Boolean);
  if (chips.length === 0) return null;

  return (
    <div
      className="mb-5 flex flex-wrap items-center gap-2 rounded-xl border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] px-3.5 py-2.5 text-sm lg:hidden"
      data-testid="wizard-summary-mobile"
    >
      <span className="text-xs font-semibold uppercase tracking-[0.08em] text-[hsl(var(--t4t-slate))]">So far:</span>
      {chips.map((chip) => (
        <button
          key={chip.key}
          type="button"
          onClick={() => dispatch({ type: "goto-step", step: chip.step })}
          className="t4t-focus inline-flex min-h-[44px] items-center gap-1 rounded-full border border-[hsl(var(--t4t-hairline))] bg-card px-3 text-xs font-semibold text-foreground hover:border-[hsl(var(--t4t-cta))] hover:text-[hsl(var(--t4t-cta))]"
        >
          {chip.label}
          <span className="text-[hsl(var(--t4t-cta))]">· Edit</span>
        </button>
      ))}
    </div>
  );
};

/**
 * Everything the driver has already told us, in one place, with a way back to each answer.
 * The wizard used to hide this behind a "Back" button per screen, so a driver who mistyped a size
 * three steps ago had to guess how far back to go.
 */
const WizardSummary = ({ state, city, dispatch }) => {
  const needLabel = NEED_OPTIONS.find((option) => option.value === state.need)?.label;
  const budgetLabel = BUDGET_OPTIONS.find((option) => option.value === state.preferences.budget)?.label;
  const urgencyLabel = URGENCY_OPTIONS.find((option) => option.value === state.preferences.urgency)?.label;
  const priorityLabel = PRIORITY_OPTIONS.find((option) => option.value === state.preferences.priority)?.label;

  const rows = [
    { key: "city", label: "City", value: city?.name || (state.citySlug ? state.citySlug : ""), step: 1 },
    { key: "need", label: "Need", value: needLabel || "", step: 2 },
    { key: "size", label: "Tire size", value: state.vehicle.tireSize || "", step: 3 },
    { key: "priority", label: "Priority", value: priorityLabel || "", step: 4 },
    { key: "budget", label: "Budget", value: budgetLabel || "", step: 4 },
    { key: "urgency", label: "Timing", value: urgencyLabel || "", step: 4 },
  ];

  return (
    <aside className="hidden lg:col-span-3 lg:block" data-testid="wizard-summary">
      <div className="sticky top-24 space-y-4">
        <div className="rounded-2xl border border-[hsl(var(--t4t-hairline))] bg-card p-5 shadow-[var(--t4t-shadow-card)]">
          <div className="flex items-center justify-between gap-3">
            <h2 className="text-sm font-semibold">Your request so far</h2>
            <span className="rounded-full bg-[hsl(var(--t4t-surface-2))] px-2.5 py-0.5 text-xs font-medium text-[hsl(var(--t4t-slate))]">
              Private
            </span>
          </div>
          <dl className="mt-4 divide-y divide-[hsl(var(--t4t-hairline))]">
            {rows.map(({ key, label, value, step }) => {
              const editable = Boolean(value) && step < state.step && state.request.status !== "sent";
              return (
                <div key={key} className="flex items-start justify-between gap-3 py-2.5" data-testid={`summary-${key}`}>
                  <dt className="text-xs font-medium uppercase tracking-[0.06em] text-[hsl(var(--t4t-slate))] leading-5">{label}</dt>
                  <dd className="flex min-w-0 items-center gap-1.5 text-right">
                    <span className={`truncate text-sm ${value ? "font-medium text-foreground" : "text-muted-foreground"}`}>
                      {value || "Not yet"}
                    </span>
                    {editable && (
                      <button
                        type="button"
                        onClick={() => dispatch({ type: "goto-step", step })}
                        className="t4t-focus shrink-0 rounded text-xs font-semibold text-[hsl(var(--t4t-cta))] hover:underline"
                        data-testid={`summary-change-${key}`}
                      >
                        Change
                      </button>
                    )}
                  </dd>
                </div>
              );
            })}
          </dl>
          {state.selectedOffer && (
            <p className="mt-3 rounded-lg bg-[hsl(var(--t4t-surface-2))] p-3 text-xs leading-relaxed text-[hsl(var(--t4t-slate))]">
              Chosen: {state.selectedOffer.package_label} at {state.selectedOffer.shop_name}.
            </p>
          )}
        </div>

        <div className="rounded-2xl border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] p-5">
          <p className="flex items-center gap-2 text-sm font-semibold">
            <ShieldCheck className="h-4 w-4 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
            Nothing is sent until the last step
          </p>
          <p className="mt-2 text-xs leading-relaxed text-[hsl(var(--t4t-slate))]">
            Your answers stay in this browser. No name or account needed — we only ask how to reach
            you on the last step, and nothing is sent until you tap submit.
          </p>
        </div>
      </div>
    </aside>
  );
};

const ChoiceCard = ({ checked, label, name, onChange, value, testId }) => (
  <label
    className={`t4t-focus flex min-h-[60px] cursor-pointer items-center gap-3.5 rounded-xl border p-4 text-base transition-[border-color,background-color,box-shadow] duration-150 ${
      checked
        ? "border-[hsl(var(--t4t-cta))] bg-[hsl(var(--t4t-wash-1))] shadow-[0_0_0_1px_hsl(var(--t4t-cta))]"
        : "border-[hsl(var(--input))] bg-card hover:border-[hsl(var(--t4t-cta))]/50 hover:bg-[hsl(var(--t4t-surface-2))]"
    }`}
    data-testid={testId}
  >
    <input
      className="h-5 w-5 shrink-0 accent-[hsl(var(--t4t-cta))]"
      type="radio"
      name={name}
      value={value}
      checked={checked}
      onChange={() => onChange(value)}
    />
    <span className="font-medium leading-snug">{label}</span>
  </label>
);

export default function TireMatchPage() {
  const { cities, loading, error, reload, findCity, selectedCitySlug, selectCity, stateOf } = useSite();
  const { search, state: routeState } = useLocation();
  const carry = useCarry();
  const initializedRef = useRef(false);
  const [initialized, setInitialized] = useState(false);
  const [state, dispatch] = useReducer(wizardReducer, null, () => createInitialWizardState({ search }));
  // One key per page load: a double tap, a retry or a refresh can never create a second lead.
  const submissionKey = useMemo(() => createIdempotencyKey(), []);
  const city = findCity(state.citySlug);

  // Strict precedence: URL city, then saved wizard progress, then nothing selected.
  // The city chosen elsewhere on the site is deliberately not consulted.
  useEffect(() => {
    if (loading || error || initializedRef.current) return;
    const resolved = resolveInitialCity({ state, cities, search });
    const initialCity = resolved.citySlug;
    const preselected = routeState?.preselectedOffer;
    const offerParam = new URLSearchParams(search).get("offer")?.trim();
    if (preselected && initialCity) {
      dispatch({ type: "hydrate-offer", citySlug: initialCity, offer: preselected });
    } else {
      dispatch({ type: "hydrate-city", value: initialCity, returnToLocation: resolved.returnToLocation });
      if (offerParam && initialCity) {
        fetchCityOffers(initialCity)
          .then((res) => {
            const match = (res?.offers || []).find((item) => item.id === offerParam);
            if (match) dispatch({ type: "hydrate-offer", citySlug: initialCity, offer: match });
          })
          .catch(() => {});
      }
    }
    // Selected city only. The original attribution record (landing city included) is not touched.
    if (resolved.source === "url") markUrlCityApplied(initialCity);
    if (initialCity && initialCity !== selectedCitySlug) selectCity(initialCity);
    initializedRef.current = true;
    setInitialized(true);
  }, [cities, error, loading, routeState, search, selectCity, selectedCitySlug, state]);

  useEffect(() => {
    if (!initialized) return;
    // A sent request is never restored: the driver must not be able to resend it from a stale tab.
    if (state.request.status === "sent") clearWizardProgress();
    else saveWizardProgress(state);
  }, [initialized, state]);

  const chooseCity = (slug) => {
    dispatch({ type: "set-city", value: slug });
    if (slug) selectCity(slug);
  };

  const continueLocation = (event) => {
    event.preventDefault();
    dispatch({ type: "continue-location" });
  };

  const continueNeed = (event) => {
    event.preventDefault();
    dispatch({ type: "continue-need" });
  };

  const submitRequest = useCallback(async () => {
    dispatch({ type: "submit-start" });
    const attribution = getAttribution();
    const params = new URLSearchParams(search);
    const selected = state.selectedOffer;
    // A campaign only means something beside its own source. When the current URL names a different
    // source from the first visit, take that URL's campaign too (or none), never the old one.
    const urlSource = params.get("source");
    const sameSource = !urlSource || urlSource.trim().toLowerCase() === (attribution.source || "").trim().toLowerCase();
    const payload = {
      idempotency_key: submissionKey,
      city: state.citySlug,
      need: state.need,
      contact: {
        // Name and phone are optional; the request only has to be reachable. An empty phone is sent
        // as null, never as half-typed digits, and the channel is whatever the driver chose or the
        // one their details imply.
        first_name: state.contact.firstName.trim() || null,
        phone: normalizePhone(state.contact.phone) || null,
        email: state.contact.email.trim() || null,
        preferred_contact_method: effectiveContactMethod(state.contact),
        consent: state.contact.consent === true,
        marketing_opt_in: Boolean(state.contact.marketingOptIn === true && state.contact.email.trim()),
        notes: state.contact.notes.trim() || null,
      },
      vehicle: {
        year: state.vehicle.year ? Number(state.vehicle.year) : null,
        make: (state.vehicle.make || "").trim() || null,
        model: (state.vehicle.model || "").trim() || null,
        trim: (state.vehicle.trim || "").trim() || null,
        tire_size: state.vehicle.tireSize,
        // "any" means the driver did not name a type; the lead records no tire type rather than
        // claiming one they never chose.
        tire_type: state.vehicle.tireType === "any" ? null : state.vehicle.tireType,
        condition: state.vehicle.conditions?.includes("used") ? "used" : null,
      },
      preferences: state.preferences,
      location: { postal_code: state.postalCode, radius: state.radius },
      selected_offer_id: selected?.id || null,
      attribution: {
        ...attribution,
        city: params.get("city") || attribution.city || null,
        source: urlSource || attribution.source || null,
        campaign: sameSource ? attribution.campaign : params.get("campaign") || null,
        shop: params.get("shop") || attribution.shop || selected?.shop_slug || null,
        package: selected?.package_type || attribution.package || null,
        price: selected ? String(selected.price_all_in_cents / 100) : attribution.price || null,
      },
    };
    try {
      const result = await submitLead(payload);
      dispatch({ type: "submit-success", value: result.confirmation });
    } catch (error) {
      dispatch({ type: "submit-error", value: problemsFrom(error) });
    }
  }, [search, state, submissionKey]);

  // The wizard changes step in place, so nothing scrolls unless we say so. These two effects are the
  // only places a step begins; every control that moves the driver — Continue, Back, a summary chip,
  // an offer — is covered by watching the step itself rather than each button.
  const stepCardRef = useRef(null);
  const lastStepRef = useRef(state.step);
  useEffect(() => {
    if (lastStepRef.current === state.step) return;
    lastStepRef.current = state.step;
    landOnStep(stepCardRef.current);
  }, [state.step]);

  // The confirmation replaces the form inside the same step, so it lands the same way: a driver who
  // pressed "Send my request" at the bottom of the form sees the receipt, not the middle of it.
  useEffect(() => {
    if (state.request.status !== "sent") return;
    landOnStep(stepCardRef.current);
  }, [state.request.status]);

  return (
    <PageShell city={city}>
      <Seo title="Tire Match" indexable={false} path="/tire-match" />
      <section className="t4t-container py-6 sm:py-10" data-testid="tire-match-page">
        <div className="mx-auto max-w-6xl">
          <div className="mb-5 flex items-center justify-between gap-3">
            <Link
              to={carry(city ? `/${city.slug}` : "/")}
              className="t4t-focus inline-flex min-h-11 items-center gap-2 rounded-lg px-2 text-sm font-medium text-muted-foreground hover:text-foreground"
              data-testid="tire-match-back-link"
            >
              <ArrowLeft className="h-4 w-4" aria-hidden="true" />
              {city ? `Back to ${city.name}` : "Back"}
            </Link>
            {city && stateOf(city) !== "live" && (
              <span className="rounded-full border bg-card px-3 py-1 text-xs font-medium text-muted-foreground" data-testid="city-status-note">
                Not open for requests yet
              </span>
            )}
          </div>

          <div className="grid items-start gap-6 lg:grid-cols-12 lg:gap-8">
          <div className={state.step === 6 ? "lg:col-span-12" : "lg:col-span-9"}>
          <div ref={stepCardRef} className="rounded-2xl border border-[hsl(var(--t4t-hairline))] bg-card p-5 shadow-[var(--t4t-shadow-card)] sm:p-8">
            <WizardProgress
              step={state.step}
              canJumpBack={!state.offerLocked && state.request.status !== "sent"}
              onGotoStep={(target) => dispatch({ type: "goto-step", step: target })}
            />
            <MobileSummaryStrip state={state} city={city} dispatch={dispatch} />

            {loading && (
              <div className="py-8 text-center text-sm text-muted-foreground" role="status" data-testid="wizard-loading">
                Loading available cities…
              </div>
            )}

            {!loading && error && (
              <div className="rounded-xl border border-[hsl(var(--t4t-warning-border))] bg-[hsl(var(--t4t-warning-bg))] p-4" role="alert" data-testid="wizard-load-error">
                <p className="font-semibold">We couldn’t load the available cities.</p>
                <p className="mt-1 text-sm">Please try again. Your information has not been sent.</p>
                <button type="button" onClick={reload} className="t4t-btn-secondary mt-4 min-h-11 px-4 text-sm">
                  Try again
                </button>
              </div>
            )}

            {!loading && !error && initialized && state.step === 1 && (
              <form onSubmit={continueLocation} data-testid="location-step">
                <div className="mb-6">
                  <p className="text-sm font-semibold uppercase tracking-wide text-[hsl(var(--t4t-cta))]">Your location</p>
                  <h1 className="mt-2 text-3xl font-bold tracking-tight sm:text-4xl" data-testid="step-heading">
                    Which city are you in?
                  </h1>
                  <p className="mt-3 text-base leading-relaxed text-[hsl(var(--t4t-slate))]">
                    See all-in installed prices from local shops in your city.
                  </p>
                </div>

                <div className="space-y-5">
                  <div>
                    <FieldLabel htmlFor="wizard-city">City</FieldLabel>
                    <select
                      id="wizard-city"
                      className="t4t-focus t4t-input"
                      value={state.citySlug}
                      onChange={(event) => chooseCity(event.target.value)}
                      required
                      data-testid="city-select"
                    >
                      <option value="">Choose a city</option>
                      {cities.map((availableCity) => (
                        <option key={availableCity.slug} value={availableCity.slug}>{availableCity.name}</option>
                      ))}
                    </select>
                    {cities.length === 0 && (
                      <p className="mt-2 text-sm text-muted-foreground" data-testid="no-cities-message">
                        No cities are available yet.
                      </p>
                    )}
                  </div>

                  <div>
                    <FieldLabel htmlFor="wizard-postal" optional>Postal code</FieldLabel>
                    <input
                      id="wizard-postal"
                      type="text"
                      autoComplete="postal-code"
                      inputMode="text"
                      maxLength={10}
                      value={state.postalCode}
                      onChange={(event) => dispatch({ type: "set-postal", value: event.target.value })}
                      placeholder="Example: K1A 0B1"
                      className="t4t-focus t4t-input"
                      data-testid="postal-code-input"
                    />
                  </div>

                  <div>
                    <FieldLabel htmlFor="wizard-radius" optional>How far would you drive?</FieldLabel>
                    <select
                      id="wizard-radius"
                      className="t4t-focus t4t-input"
                      value={state.radius}
                      onChange={(event) => dispatch({ type: "set-radius", value: event.target.value })}
                      data-testid="travel-radius-select"
                    >
                      <option value="">Choose a travel radius</option>
                      {RADIUS_OPTIONS.map((option) => (
                        <option key={option.value} value={option.value}>{option.label}</option>
                      ))}
                    </select>
                  </div>
                </div>

                <div className="mt-8 flex flex-col-reverse gap-3 sm:flex-row sm:items-center sm:justify-between">
                  <p className="text-xs leading-relaxed text-muted-foreground">
                    Saved in this browser only. Nothing is sent until the last step.
                  </p>
                  <button
                    type="submit"
                    className="t4t-btn-primary w-full sm:w-auto"
                    disabled={!canContinueLocation(state)}
                    data-testid="continue-location"
                  >
                    Continue <ArrowRight className="h-4 w-4" aria-hidden="true" />
                  </button>
                </div>
              </form>
            )}

            {!loading && !error && initialized && state.step === 2 && (
              <form onSubmit={continueNeed} data-testid="need-step">
                <div className="mb-6">
                  <button
                    type="button"
                    onClick={() => dispatch({ type: "back" })}
                    className="t4t-focus -ml-2 mb-4 inline-flex min-h-10 items-center gap-2 rounded-lg px-2 text-sm font-medium text-muted-foreground hover:text-foreground"
                    data-testid="wizard-back"
                  >
                    <ArrowLeft className="h-4 w-4" aria-hidden="true" />
                    Back
                  </button>
                  <p className="text-sm font-semibold uppercase tracking-wide text-[hsl(var(--t4t-cta))]">Your tire needs</p>
                  <h1 className="mt-2 text-3xl font-bold tracking-tight sm:text-4xl" data-testid="step-heading">
                    What do you need today?
                  </h1>
                </div>

                {(state.need === "changeover" || state.need === "repair") ? (
                  <div className="mb-5 flex flex-wrap items-center justify-between gap-2 rounded-xl border bg-secondary/60 p-3" data-testid="selected-need-summary">
                    <span className="text-sm font-medium">
                      Selected: {NEED_OPTIONS.find((option) => option.value === state.need)?.label}
                    </span>
                    <button
                      type="button"
                      onClick={() => dispatch({ type: "set-need", value: "" })}
                      className="t4t-focus min-h-10 rounded-lg px-2 text-sm font-semibold underline underline-offset-4"
                      data-testid="change-need"
                    >
                      Change selection
                    </button>
                  </div>
                ) : (
                  <fieldset>
                    <legend className="mb-3 text-sm font-semibold">Choose one option</legend>
                    <div className="space-y-3">
                      {NEED_OPTIONS.map((option) => (
                        <ChoiceCard
                          key={option.value}
                          name="tire-need"
                          value={option.value}
                          label={option.label}
                          checked={state.need === option.value}
                          onChange={(value) => dispatch({ type: "set-need", value })}
                          testId={`need-option-${option.value}`}
                        />
                      ))}
                    </div>
                  </fieldset>
                )}

                {state.need === "changeover" && (
                  <fieldset className="mt-6 rounded-xl border bg-secondary/60 p-4" data-testid="winter-question">
                    <legend className="px-1 text-sm font-semibold">Do you also need new tires installed?</legend>
                    <div className="mt-2 grid grid-cols-2 gap-3">
                      {[
                        { value: true, label: "Yes" },
                        { value: false, label: "No" },
                      ].map((option) => (
                        <ChoiceCard
                          key={String(option.value)}
                          name="winter-new-tires"
                          value={String(option.value)}
                          label={option.label}
                          checked={state.winterNeedsNewTires === option.value}
                          onChange={() => dispatch({ type: "set-winter-new-tires", value: option.value })}
                          testId={`winter-new-tires-${option.value ? "yes" : "no"}`}
                        />
                      ))}
                    </div>
                  </fieldset>
                )}

                {state.need === "repair" && (
                  <div className="mt-6">
                    <FieldLabel htmlFor="wizard-issue">Briefly describe the issue</FieldLabel>
                    <textarea
                      id="wizard-issue"
                      rows={3}
                      maxLength={300}
                      value={state.issueDescription}
                      onChange={(event) => dispatch({ type: "set-issue", value: event.target.value })}
                      className="t4t-focus w-full resize-y rounded-xl border bg-background p-3 text-base"
                      placeholder="For example: slow leak in the front tire"
                      required
                      data-testid="issue-description"
                    />
                    <p className="mt-1 text-right text-xs text-muted-foreground">
                      {state.issueDescription.length}/300
                    </p>
                  </div>
                )}

                {outcomeCopy[state.outcome] && (
                  <div className="mt-6 rounded-xl border border-[hsl(var(--t4t-cta))]/30 bg-[hsl(var(--t4t-wash-1))] p-4" role="status" data-testid="next-step-notice" data-outcome={state.outcome}>
                    <p className="flex items-start gap-2 font-semibold">
                      <Check className="mt-0.5 h-5 w-5 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                      <span>{outcomeCopy[state.outcome]}</span>
                    </p>
                    <p className="mt-2 pl-7 text-sm leading-relaxed text-muted-foreground">
                      Your selections stay in this browser. Nothing has been submitted, and no request has been created.
                    </p>
                    <div className="mt-3 flex flex-wrap items-center gap-3 pl-7">
                      <button
                        type="button"
                        onClick={() => dispatch({ type: "set-need", value: "buy_4" })}
                        className="t4t-btn-secondary t4t-focus min-h-10 px-3.5 text-sm font-semibold"
                        data-testid="pivot-to-buy-tires"
                      >
                        Looking for replacement tires instead?
                      </button>
                      {city && (
                        <Link
                          to={carry(`/${city.slug}`)}
                          className="t4t-focus min-h-10 inline-flex items-center rounded-lg px-2 text-sm font-medium text-[hsl(var(--t4t-cta))] underline underline-offset-4"
                          data-testid="outcome-city-prices-link"
                        >
                          Browse {city.name} installed prices
                        </Link>
                      )}
                      <button
                        type="button"
                        onClick={() => dispatch({ type: "edit-need" })}
                        className="t4t-focus min-h-10 rounded-lg px-2 text-sm font-semibold underline underline-offset-4"
                        data-testid="edit-need"
                      >
                        Edit this step
                      </button>
                    </div>
                  </div>
                )}

                {!outcomeCopy[state.outcome] && (
                  <div className="mt-8 flex flex-col-reverse gap-3 sm:flex-row sm:items-center sm:justify-between">
                    <p className="flex items-start gap-2 text-xs leading-relaxed text-muted-foreground">
                      <Info className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
                      No contact details are requested at this stage.
                    </p>
                    <button
                      type="submit"
                      className="t4t-btn-primary w-full sm:w-auto"
                      disabled={!canContinueNeed(state)}
                      data-testid="continue-need"
                    >
                      Continue <ArrowRight className="h-4 w-4" aria-hidden="true" />
                    </button>
                  </div>
                )}
              </form>
            )}

            {!loading && !error && initialized && state.step === 3 && (
              <VehicleTireStep vehicle={state.vehicle} guidanceNeeded={state.outcome === "guidance_needed"} dispatch={dispatch} />
            )}

            {!loading && !error && initialized && state.step === 4 && (
              <PreferencesStep preferences={state.preferences} dispatch={dispatch} />
            )}

            {!loading && !error && initialized && state.step === 5 && (
              <OffersResults
                city={state.citySlug}
                need={state.need}
                needLabel={NEED_OPTIONS.find((option) => option.value === state.need)?.label}
                tireSize={state.vehicle.tireSize}
                tireType={state.vehicle.tireType}
                condition={conditionFilter(state.vehicle.conditions)}
                maxPriceCents={maxPriceCentsFor(state.preferences.budget)}
                priority={state.preferences.priority}
                postalCode={state.postalCode}
                shop={new URLSearchParams(search).get("shop") || ""}
                onBack={() => dispatch({ type: "back" })}
                onChangeSize={() => dispatch({ type: "edit-vehicle" })}
                onRequestOffer={(offer) => dispatch({ type: "request-offer", value: offer })}
                onSwitchNeed={() => dispatch({ type: "switch-package" })}
              />
            )}

            {!loading && !error && initialized && state.step === 6 && (
              <ContactStep
                contact={state.contact}
                request={state.request}
                city={state.citySlug}
                cityName={city?.name || ""}
                need={state.need}
                needLabel={NEED_OPTIONS.find((option) => option.value === state.need)?.label}
                tireSize={state.vehicle.tireSize}
                vehicleSummary={formatVehicleSummary(state.vehicle)}
                preferences={state.preferences}
                selectedOffer={state.selectedOffer}
                offerLocked={state.offerLocked}
                onField={(field, value) => dispatch({ type: "set-contact-field", field, value })}
                onBack={() => dispatch({ type: "back-from-request" })}
                onSubmit={submitRequest}
              />
            )}

            {state.step < 6 && (
              <div className="mt-6 border-t border-[hsl(var(--t4t-hairline))] pt-4 text-xs leading-relaxed text-[hsl(var(--t4t-slate))]" data-testid="privacy-note">
                Your answers stay in this browser. We only ask for an email (or phone, if you prefer) on the last step.
              </div>
            )}
          </div>
          </div>
          {state.step < 6 && <WizardSummary state={state} city={city} dispatch={dispatch} />}
          </div>
        </div>
      </section>
    </PageShell>
  );
}
