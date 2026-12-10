import { useEffect, useRef, useState } from "react";
import { ArrowLeft, ArrowRight, Check, HelpCircle, Ruler } from "lucide-react";
import WheelSizeWidget from "@/components/site/WheelSizeWidget";
import { canSaveVehicleLookup, guessTireSize, normalizeTireSize, TIRE_TYPE_OPTIONS } from "@/lib/tireMatchWizard";

const fieldClass = "t4t-focus min-h-12 w-full rounded-xl border border-[hsl(var(--t4t-hairline))] bg-background px-3 text-base shadow-[inset_0_1px_1px_rgba(15,23,42,0.03)]";
const labelClass = "mb-2 block text-sm font-semibold";

// Two ways in: the driver either reads the size off the sidewall, or tells us the car and we confirm
// the size as part of the check. Neither is a dead end. A driver who types "225 65 17" or
// "225/65/17" meant 225/65R17, so the field is filled in with the size they meant and the correction
// is said out loud. The matcher itself only ever sees a fully normalized size.
export default function VehicleTireStep({ vehicle, guidanceNeeded, dispatch }) {
  const [showError, setShowError] = useState(false);
  const [repair, setRepair] = useState(null);
  const sizeInput = useRef(null);
  const heading = useRef(null);
  const { saved, tireSize, sizeUnknown } = vehicle;
  const normalized = normalizeTireSize(tireSize);
  const invalid = showError && !normalized;
  const lookupReady = canSaveVehicleLookup(vehicle);
  const update = (field) => (event) => {
    if (field === "tireSize") setRepair(null);
    dispatch({ type: "set-vehicle-field", field, value: event.target.value });
  };
  const updateLookup = (field) => (event) =>
    dispatch({ type: "set-vehicle-lookup", field, value: event.target.value });

  useEffect(() => {
    heading.current?.focus();
  }, [saved, sizeUnknown]);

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

  // One button, one tap: save the size and open the prices screen together.
  function submit(event) {
    event.preventDefault();
    if (normalized) {
      setShowError(false);
      dispatch({ type: "save-vehicle" });
      dispatch({ type: "continue-vehicle" });
      return;
    }
    if (fillInWhatTheyMeant()) {
      setShowError(false);
      dispatch({ type: "save-vehicle" });
      dispatch({ type: "continue-vehicle" });
      return;
    }
    setShowError(true);
    sizeInput.current?.focus();
  }

  function submitLookup(event) {
    event.preventDefault();
    if (lookupReady) dispatch({ type: "continue-vehicle" });
  }

  const repairNote = repair ? (
    <p className="mt-2 text-sm leading-relaxed" role="status" data-testid="tire-size-repair">
      We read <span className="font-semibold">“{repair.typed}”</span> as{" "}
      <span className="font-semibold">{repair.size}</span>. Check it matches the sidewall.
    </p>
  ) : null;

  // The saved state (known size) still appears briefly when a driver steps back into the size and
  // re-opens it; the one-tap submit means it is no longer the usual path.
  if (saved && !sizeUnknown) {
    return (
      <div data-testid="vehicle-step">
        <StepHeader heading={heading} onBack={() => dispatch({ type: "back" })} title="Tire size saved" />
        <div className="mt-5 rounded-xl border border-[hsl(var(--t4t-cta))]/25 bg-[hsl(var(--t4t-wash-1))] p-4" data-testid="vehicle-saved">
          <p className="flex items-center gap-2">
            <Check className="h-5 w-5 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
            <span className="t4t-price text-xl font-bold">{normalized}</span>
            <span className="rounded-full bg-card/70 px-2 py-0.5 text-[11px] font-semibold uppercase tracking-[0.08em] text-[hsl(var(--t4t-cta))]">Saved</span>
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
              See prices <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div data-testid="vehicle-step">
      <StepHeader
        heading={heading}
        onBack={() => dispatch({ type: "back" })}
        title={sizeUnknown ? "Tell us your car" : "What tire size do you need?"}
      />
      {!sizeUnknown && (
        <p className="mt-2 text-[15px] leading-relaxed text-[hsl(var(--t4t-slate))]">
          One size, from the sidewall of a tire. This is what shops price against.
        </p>
      )}
      {sizeUnknown && (
        <p className="mt-2 text-[15px] leading-relaxed text-[hsl(var(--t4t-slate))]">
          No problem. Give us the car and we confirm the exact size with the shop as part of the
          check — you never have to find it yourself.
        </p>
      )}

      {/* The one-tap switch between the two ways in. */}
      <div className="mt-4 inline-flex rounded-xl border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] p-1" role="group" aria-label="How to give your tire size" data-testid="size-mode-toggle">
        <button
          type="button"
          onClick={() => dispatch({ type: "set-size-unknown", value: false })}
          className={`t4t-focus inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-sm font-semibold transition-colors ${!sizeUnknown ? "bg-card text-foreground shadow-sm" : "text-[hsl(var(--t4t-slate))]"}`}
          data-testid="size-mode-known"
          aria-pressed={!sizeUnknown}
        >
          <Ruler className="h-4 w-4" aria-hidden="true" /> I know my size
        </button>
        <button
          type="button"
          onClick={() => dispatch({ type: "set-size-unknown", value: true })}
          className={`t4t-focus inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-sm font-semibold transition-colors ${sizeUnknown ? "bg-card text-foreground shadow-sm" : "text-[hsl(var(--t4t-slate))]"}`}
          data-testid="size-mode-unknown"
          aria-pressed={sizeUnknown}
        >
          <HelpCircle className="h-4 w-4" aria-hidden="true" /> I don’t know my size
        </button>
      </div>

      {sizeUnknown ? (
        <form className="mt-5 space-y-4" onSubmit={submitLookup} noValidate data-testid="vehicle-lookup-form">
          <div className="grid gap-4 sm:grid-cols-3">
            <div>
              <label htmlFor="vehicle-year" className={labelClass}>Year</label>
              <input id="vehicle-year" type="text" inputMode="numeric" autoComplete="off" maxLength={4}
                placeholder="2018" className={fieldClass} value={vehicle.year || ""} onChange={updateLookup("year")}
                data-testid="vehicle-year" />
            </div>
            <div>
              <label htmlFor="vehicle-make" className={labelClass}>Make</label>
              <input id="vehicle-make" type="text" autoComplete="off" maxLength={80}
                placeholder="Honda" className={fieldClass} value={vehicle.make || ""} onChange={updateLookup("make")}
                data-testid="vehicle-make" />
            </div>
            <div>
              <label htmlFor="vehicle-model" className={labelClass}>Model</label>
              <input id="vehicle-model" type="text" autoComplete="off" maxLength={80}
                placeholder="Civic" className={fieldClass} value={vehicle.model || ""} onChange={updateLookup("model")}
                data-testid="vehicle-model" />
            </div>
          </div>
          <div className="flex flex-col-reverse gap-3 sm:flex-row sm:items-center sm:justify-between">
            <p className="text-xs leading-relaxed text-muted-foreground">Your progress is saved on this device only. Nothing is submitted.</p>
            <button type="submit" className="t4t-btn-primary w-full sm:w-auto" disabled={!lookupReady} data-testid="continue-vehicle-lookup">
              Continue <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </button>
          </div>
        </form>
      ) : (
        <form className="mt-5 space-y-5" onSubmit={submit} noValidate>
          {guidanceNeeded && (
            <p className="text-sm leading-relaxed text-muted-foreground">Not sure which type you need? Leave tire type set to Any (New / Used) and you will see both.</p>
          )}
          <WheelSizeWidget />
          <div>
            <div className="flex items-baseline justify-between gap-3">
              <label htmlFor="wizard-tire-size" className={labelClass}>Tire size</label>
              <span className="mb-2 text-xs text-[hsl(var(--t4t-slate))]">Example: 225/65R17</span>
            </div>
            <input ref={sizeInput} id="wizard-tire-size" type="text" autoComplete="off" maxLength={40}
              placeholder="205/55R16" className={`${fieldClass} t4t-price h-14 text-lg font-semibold tracking-[0.02em]`} value={tireSize} onChange={update("tireSize")}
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
            <label htmlFor="wizard-tire-type" className={labelClass}>Tire type <span className="font-normal text-muted-foreground">(optional)</span></label>
            <select id="wizard-tire-type" className={fieldClass} value={vehicle.tireType} onChange={update("tireType")}>
              {TIRE_TYPE_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>{option.label}</option>
              ))}
            </select>
          </div>
          <div className="flex flex-col-reverse gap-3 sm:flex-row sm:items-center sm:justify-between">
            <p className="text-xs leading-relaxed text-muted-foreground">Your progress is saved on this device only. Nothing is submitted.</p>
            <button type="submit" className="t4t-btn-primary w-full sm:w-auto" data-testid="continue-vehicle">
              See prices <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </button>
          </div>
        </form>
      )}
    </div>
  );
}

function StepHeader({ heading, onBack, title }) {
  return (
    <>
      <button type="button" onClick={onBack} data-testid="wizard-back"
        className="t4t-focus -ml-2 mb-4 inline-flex min-h-10 items-center gap-2 rounded-lg px-2 text-sm font-medium text-muted-foreground hover:text-foreground">
        <ArrowLeft className="h-4 w-4" aria-hidden="true" /> Back
      </button>
      <p className="t4t-eyebrow">Tire size</p>
      {/* Focused on a mode switch so a screen reader hears the new question. The UA focus ring is
          dropped again: on a heading it drew a box that read like an empty text field. */}
      <h1 ref={heading} tabIndex={-1} className="mt-2 outline-none text-[1.7rem] font-bold leading-tight tracking-[-0.025em] sm:text-[2rem]" data-testid="step-heading">
        {title}
      </h1>
    </>
  );
}
