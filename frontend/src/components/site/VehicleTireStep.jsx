import { ArrowLeft } from "lucide-react";
import TireSizeLookup from "@/components/site/TireSizeLookup";
import { normalizeTireSize } from "@/lib/tireMatchWizard";

const inputClass = "t4t-focus mt-1 min-h-11 w-full rounded-lg border bg-background px-3 text-base";

// Step 3: the driver enters (or looks up) the tire size. Nothing is sent anywhere.
export default function VehicleTireStep({ state, onChange, onBack, onContinue, validationMessage, guidanceNeeded, saved }) {
  const normalized = normalizeTireSize(state.tireSize);
  return (
    <section aria-labelledby="wizard-step-three-heading" data-testid="wizard-step-three">
      <p className="text-sm font-semibold text-muted-foreground">Vehicle and tire size</p>
      <h2 id="wizard-step-three-heading" className="mt-1 text-2xl font-bold tracking-tight sm:text-3xl">
        What tire size do you need?
      </h2>
      {guidanceNeeded && (
        <p className="mt-2 text-sm" data-testid="wizard-guidance-needed">We’ll help you choose as you continue.</p>
      )}
      <div className="mt-5 rounded-xl border bg-secondary p-4" data-testid="wizard-tire-size-help">
        <h3 className="text-base font-bold">Not sure what size you need?</h3>
        <p className="mt-1 text-sm text-muted-foreground">
          Pick your vehicle&rsquo;s year, make and model, and we&rsquo;ll show you the right size.
        </p>
        <TireSizeLookup />
      </div>

      <label className="mt-5 block text-sm font-semibold">
        Already know your tire size? Enter it here
        <input
          className={inputClass}
          value={state.tireSize}
          maxLength={16}
          inputMode="text"
          autoComplete="off"
          placeholder="225/45R17"
          onChange={(event) => onChange("tireSize", event.target.value)}
          data-testid="wizard-tire-size"
        />
        <span className="mt-1 block text-sm font-normal text-muted-foreground">
          It&rsquo;s printed on your tire sidewall, for example 225/45R17.
        </span>
      </label>
      {normalized && (
        <p className="mt-1 text-sm text-muted-foreground" data-testid="wizard-tire-size-normalized">
          We&rsquo;ll use {normalized}.
        </p>
      )}

      {validationMessage && <p className="mt-4 text-sm font-medium text-destructive" role="alert">{validationMessage}</p>}
      {saved && (
        <p className="mt-4 rounded-xl border bg-[hsl(var(--t4t-wash-1))] p-4 text-sm" data-testid="wizard-tire-size-saved">
          Tire size {normalized} saved on this device. The next step is not part of this checkpoint, and nothing is sent to us.
        </p>
      )}

      <div className="mt-7 flex flex-col-reverse gap-3 sm:flex-row sm:justify-between">
        <button type="button" onClick={onBack} className="t4t-btn-secondary t4t-focus w-full sm:w-auto" data-testid="wizard-back-to-step-two">
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          Back
        </button>
        <button type="button" onClick={onContinue} className="t4t-btn-primary t4t-focus w-full sm:w-auto" data-testid="wizard-step-three-continue">
          Continue
        </button>
      </div>
    </section>
  );
}
