import { useEffect, useRef } from "react";
import { ArrowLeft, ArrowRight, Info } from "lucide-react";
import {
  BUDGET_OPTIONS,
  canContinuePreferences,
  PRIORITY_OPTIONS,
  URGENCY_OPTIONS,
} from "@/lib/tireMatchWizard";

const ChoiceCard = ({ checked, label, name, onChange, value, testId, compact = false, hint = null }) => (
  <label
    className={`t4t-focus group flex cursor-pointer items-center rounded-xl border transition-[border-color,background-color,box-shadow] duration-150 ${
      compact ? "min-h-[60px] gap-3 px-3.5 py-3" : "min-h-[60px] gap-3.5 p-4"
    } ${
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
    <span className="min-w-0">
      <span className={compact ? "block whitespace-nowrap text-[15px] font-semibold" : "block text-base font-medium leading-snug"}>{label}</span>
      {hint && <span className="mt-0.5 block text-sm leading-snug text-[hsl(var(--t4t-slate))]">{hint}</span>}
    </span>
  </label>
);

// `compact` keeps short answers (prices, time windows) in two columns even on a phone, so the
// three questions fit in far less scrolling than a single tall column of cards.
const PreferenceGroup = ({ legend, hint, options, field, preferences, dispatch, testIdPrefix, compact = false, columns = "sm:grid-cols-2" }) => (
  <fieldset className="mt-7" data-testid={`${testIdPrefix}-group`}>
    <legend className="text-[15px] font-semibold text-foreground">{legend}</legend>
    {hint && <p className="mt-1 text-sm text-[hsl(var(--t4t-slate))]">{hint}</p>}
    <div className={`mt-3 grid gap-2.5 ${columns} ${compact ? "grid-cols-2" : ""}`}>
      {options.map((option) => (
        <ChoiceCard
          key={option.value}
          name={`preference-${field}`}
          value={option.value}
          label={option.label}
          checked={preferences[field] === option.value}
          onChange={(value) => dispatch({ type: "set-preference", field, value })}
          testId={`${testIdPrefix}-${option.value}`}
          compact={compact}
        />
      ))}
    </div>
  </fieldset>
);

export default function PreferencesStep({ preferences, dispatch }) {
  const heading = useRef(null);

  useEffect(() => {
    // Focus moves here so a keyboard or screen-reader user starts at the question; the scroll belongs
    // to the wizard, which lands the whole step. Letting focus scroll too made the two take turns and
    // the page jump twice on the way in.
    heading.current?.focus({ preventScroll: true });
  }, []);

  function submit(event) {
    event.preventDefault();
    dispatch({ type: "continue-preferences" });
  }

  return (
    <form onSubmit={submit} data-testid="preferences-step" noValidate>
      <button
        type="button"
        onClick={() => dispatch({ type: "back" })}
        className="t4t-focus -ml-2 mb-4 inline-flex min-h-10 items-center gap-2 rounded-lg px-2 text-sm font-medium text-[hsl(var(--t4t-slate))] hover:text-foreground"
        data-testid="wizard-back"
      >
        <ArrowLeft className="h-4 w-4" aria-hidden="true" /> Back
      </button>
      <p className="t4t-eyebrow">Your preferences</p>
      <h1 ref={heading} tabIndex={-1} className="mt-2 text-[1.7rem] font-bold leading-tight tracking-[-0.025em] sm:text-[2rem]" data-testid="step-heading">
        What matters most to you?
      </h1>
      <p className="mt-2 text-[15px] leading-relaxed text-[hsl(var(--t4t-slate))]">
        Three quick taps to see all-in installed prices from local shops.
      </p>

      <PreferenceGroup
        legend="What matters most when you choose?"
        options={PRIORITY_OPTIONS}
        field="priority"
        preferences={preferences}
        dispatch={dispatch}
        testIdPrefix="priority"
      />
      <PreferenceGroup
        legend="Your budget for the full installed price"
        hint="Total installed price for all tires — not per tire. Pick your max budget."
        options={BUDGET_OPTIONS}
        field="budget"
        preferences={preferences}
        dispatch={dispatch}
        testIdPrefix="budget"
        compact
      />
      <PreferenceGroup
        legend="When do you need them installed?"
        options={URGENCY_OPTIONS}
        field="urgency"
        preferences={preferences}
        dispatch={dispatch}
        testIdPrefix="urgency"
        compact
        columns="sm:grid-cols-3"
      />

      <div className="mt-8 flex flex-col-reverse gap-3 border-t border-[hsl(var(--t4t-hairline))] pt-5 sm:flex-row sm:items-center sm:justify-between">
        <p className="flex items-start gap-2 text-xs leading-relaxed text-[hsl(var(--t4t-slate))]">
          <Info className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          Every price is all-in: tires, mounting, balancing, disposal and taxes — confirmed by a local shop this week.
        </p>
        <button
          type="submit"
          className="t4t-btn-primary w-full sm:w-auto"
          disabled={!canContinuePreferences({ preferences })}
          data-testid="continue-preferences"
        >
          See my matches <ArrowRight className="h-4 w-4" aria-hidden="true" />
        </button>
      </div>
    </form>
  );
}
