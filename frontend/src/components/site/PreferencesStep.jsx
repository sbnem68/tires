import { useEffect, useRef } from "react";
import { ArrowLeft, ArrowRight, Info } from "lucide-react";
import {
  BUDGET_OPTIONS,
  canContinuePreferences,
  PRIORITY_OPTIONS,
  URGENCY_OPTIONS,
} from "@/lib/tireMatchWizard";

const ChoiceCard = ({ checked, label, name, onChange, value, testId, compact = false }) => (
  <label
    className={`t4t-focus flex min-h-[56px] cursor-pointer items-center rounded-xl border transition-colors ${
      compact ? "gap-2 px-3 py-2" : "gap-3 p-4"
    } ${
      checked ? "border-[hsl(var(--t4t-cta))] bg-[hsl(var(--t4t-wash-1))]" : "bg-card hover:bg-muted"
    }`}
    data-testid={testId}
  >
    <input
      className="h-4 w-4 accent-[hsl(var(--t4t-cta))]"
      type="radio"
      name={name}
      value={value}
      checked={checked}
      onChange={() => onChange(value)}
    />
    <span className={compact ? "whitespace-nowrap text-sm font-medium" : "font-medium"}>{label}</span>
  </label>
);

// `compact` keeps short answers (prices, time windows) in two columns even on a phone, so the
// three questions fit in far less scrolling than a single tall column of cards.
const PreferenceGroup = ({ legend, options, field, preferences, dispatch, testIdPrefix, compact = false }) => (
  <fieldset className="mt-6" data-testid={`${testIdPrefix}-group`}>
    <legend className="mb-3 text-sm font-semibold">{legend}</legend>
    <div className={`grid gap-3 sm:grid-cols-2 ${compact ? "grid-cols-2" : ""}`}>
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
    heading.current?.focus();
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
        className="t4t-focus -ml-2 mb-4 inline-flex min-h-10 items-center gap-2 rounded-lg px-2 text-sm font-medium text-muted-foreground hover:text-foreground"
        data-testid="wizard-back"
      >
        <ArrowLeft className="h-4 w-4" aria-hidden="true" /> Back
      </button>
      <p className="text-sm font-semibold uppercase tracking-wide text-[hsl(var(--t4t-cta))]">Your preferences</p>
      <h1 ref={heading} tabIndex={-1} className="mt-2 text-3xl font-bold tracking-tight sm:text-4xl" data-testid="step-heading">
        What matters most to you?
      </h1>
      <p className="mt-3 text-base leading-relaxed text-muted-foreground">
        Three quick answers and you will see real all-in prices from shops in your city.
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
      />

      <div className="mt-8 flex flex-col-reverse gap-3 sm:flex-row sm:items-center sm:justify-between">
        <p className="flex items-start gap-2 text-xs leading-relaxed text-muted-foreground">
          <Info className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          Every price is all-in: tires, mounting, balancing, disposal and taxes. We never show a price you cannot get.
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
