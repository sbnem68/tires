import { useEffect, useRef, useState } from "react";
import { ArrowLeft, Check } from "lucide-react";
import WheelSizeWidget from "@/components/site/WheelSizeWidget";
import { guessTireSize, normalizeTireSize, TIRE_TYPE_OPTIONS } from "@/lib/tireMatchWizard";

const fieldClass = "t4t-focus min-h-12 w-full rounded-xl border bg-background px-3 text-base";
const labelClass = "mb-2 block text-sm font-semibold";

// A driver who types "225 65 17" or "225/65/17" meant 225/65R17. Rather than bounce them with an
// error, the field is filled in with the size they meant and the correction is said out loud, so
// they can still overrule it. The matcher itself only ever sees a fully normalized size.
export default function VehicleTireStep({ vehicle, guidanceNeeded, dispatch }) {
  const [showError, setShowError] = useState(false);
  const [repair, setRepair] = useState(null);
  const sizeInput = useRef(null);
  const heading = useRef(null);
  const { saved, tireSize } = vehicle;
  const normalized = normalizeTireSize(tireSize);
  const invalid = showError && !normalized;
  const update = (field) => (event) => {
    if (field === "tireSize") setRepair(null);
    dispatch({ type: "set-vehicle-field", field, value: event.target.value });
  };

  useEffect(() => {
    heading.current?.focus();
  }, [saved]);

  function fillInWhatTheyMeant() {
    const typed = tireSize.trim();
    const guess = guessTireSize(typed);
    if (!guess) return false;
    dispatch({ type: "set-vehicle-field", field: "tireSize", value: guess });
    setRepair({ typed, size: guess });
    return true;
  }

  function handleBlur() {
    if (normalizeTireSize(tireSize)) return;
    fillInWhatTheyMeant();
  }

  function submit(event) {
    event.preventDefault();
    if (normalized) {
      setShowError(false);
      dispatch({ type: "save-vehicle" });
      return;
    }
    // Blur normally got here first; this covers Enter, which never blurs.
    if (fillInWhatTheyMeant()) {
      setShowError(false);
      dispatch({ type: "save-vehicle" });
      return;
    }
    setShowError(true);
    sizeInput.current?.focus();
  }

  const repairNote = repair ? (
    <p className="mt-2 text-sm leading-relaxed" role="status" data-testid="tire-size-repair">
      We read <span className="font-semibold">“{repair.typed}”</span> as{" "}
      <span className="font-semibold">{repair.size}</span>. Check it matches the sidewall.
    </p>
  ) : null;

  return (
    <div data-testid="vehicle-step">
      <button type="button" onClick={() => dispatch({ type: "back" })} data-testid="wizard-back"
        className="t4t-focus -ml-2 mb-4 inline-flex min-h-10 items-center gap-2 rounded-lg px-2 text-sm font-medium text-muted-foreground hover:text-foreground">
        <ArrowLeft className="h-4 w-4" aria-hidden="true" /> Back
      </button>
      <p className="text-sm font-semibold uppercase tracking-wide text-[hsl(var(--t4t-cta))]">Tire size</p>
      <h1 ref={heading} tabIndex={-1} className="mt-2 text-3xl font-bold tracking-tight sm:text-4xl" data-testid="step-heading">
        {saved ? "Tire size saved" : "What tire size do you need?"}
      </h1>
      {saved ? (
        <div className="mt-5 rounded-xl border border-[hsl(var(--t4t-cta))]/30 bg-[hsl(var(--t4t-wash-1))] p-4" data-testid="vehicle-saved">
          <p className="flex items-center gap-2 font-semibold">
            <Check className="h-5 w-5 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
            <span>{normalized}</span>
          </p>
          {repairNote}
          <p className="mt-2 text-sm text-muted-foreground">Saved in this browser. No tire request has been submitted.</p>
          <button type="button" onClick={() => dispatch({ type: "edit-vehicle" })}
            className="t4t-focus mt-2 min-h-11 rounded-lg px-2 text-sm font-semibold underline underline-offset-4">
            Edit tire size
          </button>
          <div className="mt-4">
            <button type="button" onClick={() => dispatch({ type: "continue-vehicle" })}
              className="t4t-btn-primary w-full sm:w-auto" data-testid="continue-vehicle">
              Continue to preferences
            </button>
          </div>
        </div>
      ) : (
        <form className="mt-5 space-y-5" onSubmit={submit} noValidate>
          {guidanceNeeded && (
            <p className="text-sm leading-relaxed text-muted-foreground">Not sure which type you need? Leave tire type set to Any (New / Used) and you will see both.</p>
          )}
          <WheelSizeWidget />
          <div>
            <label htmlFor="wizard-tire-size" className={labelClass}>Tire size</label>
            <input ref={sizeInput} id="wizard-tire-size" type="text" autoComplete="off" maxLength={40}
              placeholder="205/55R16" className={fieldClass} value={tireSize} onChange={update("tireSize")}
              onBlur={handleBlur}
              aria-describedby={`wizard-size-help${invalid ? " wizard-size-error" : ""}`} aria-invalid={invalid} required />
            <p id="wizard-size-help" className="mt-2 text-sm leading-relaxed text-muted-foreground">
              Look for a size like 205/55R16 on the sidewall. To check the recommended size, see the label inside the driver’s door or your owner’s manual.
            </p>
            {repairNote}
            {invalid && (
              <p id="wizard-size-error" role="alert" className="mt-2 text-sm font-semibold text-destructive">
                Enter the full tire size, for example 205/55R16.
              </p>
            )}
          </div>
          <div>
            <label htmlFor="wizard-tire-type" className={labelClass}>Tire type</label>
            <select id="wizard-tire-type" className={fieldClass} value={vehicle.tireType} onChange={update("tireType")}>
              {TIRE_TYPE_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>{option.label}</option>
              ))}
            </select>
          </div>
          <div className="flex flex-col-reverse gap-3 sm:flex-row sm:items-center sm:justify-between">
            <p className="text-xs leading-relaxed text-muted-foreground">Your progress is saved on this device only. Nothing is submitted.</p>
            <button type="submit" className="t4t-btn-primary w-full sm:w-auto">Save tire size</button>
          </div>
        </form>
      )}
    </div>
  );
}
