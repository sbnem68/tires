import { useEffect, useRef, useState } from "react";
import { ArrowLeft, Check } from "lucide-react";
import TireSizeLookup from "@/components/site/TireSizeLookup";
import {
  CONDITION_OPTIONS,
  formatVehicleSummary,
  guessTireSize,
  normalizeTireSize,
  parseVehicleLine,
  TIRE_TYPE_OPTIONS,
} from "@/lib/tireMatchWizard";

const COMMON_SIZES = ["205/55R16", "215/60R16", "225/65R17", "225/55R17", "235/55R18"];

const fieldClass = "t4t-focus min-h-12 w-full rounded-xl border border-[hsl(var(--t4t-hairline))] bg-background px-3 text-base shadow-[inset_0_1px_1px_rgba(15,23,42,0.03)]";
const labelClass = "mb-2 block text-sm font-semibold";

// A driver who types "225 65 17" or "225/65/17" meant 225/65R17. Rather than bounce them with an
// error, the field is filled in with the size they meant and the correction is said out loud, so
// they can still overrule it. The matcher itself only ever sees a fully normalized size.
export default function VehicleTireStep({ vehicle, guidanceNeeded, dispatch }) {
  const [showError, setShowError] = useState(false);
  const [repair, setRepair] = useState(null);
  const [vehicleQuick, setVehicleQuick] = useState(() => formatVehicleSummary(vehicle));
  const [showVehicleFields, setShowVehicleFields] = useState(() =>
    Boolean(vehicle.year || vehicle.make || vehicle.model || vehicle.trim)
  );
  const sizeInput = useRef(null);
  const heading = useRef(null);
  const { saved, tireSize } = vehicle;
  const normalized = normalizeTireSize(tireSize);
  const invalid = showError && !normalized;
  const savedVehicleLine = formatVehicleSummary(vehicle);
  const update = (field) => (event) => {
    if (field === "tireSize") setRepair(null);
    dispatch({ type: "set-vehicle-field", field, value: event.target.value });
  };

  function applyQuickVehicle(raw, expand = false) {
    const parsed = parseVehicleLine(raw);
    if (!parsed) return;
    if (parsed.year) dispatch({ type: "set-vehicle-field", field: "year", value: parsed.year });
    if (parsed.make) dispatch({ type: "set-vehicle-field", field: "make", value: parsed.make });
    if (parsed.model) dispatch({ type: "set-vehicle-field", field: "model", value: parsed.model });
    if (parsed.trim) dispatch({ type: "set-vehicle-field", field: "trim", value: parsed.trim });
    if (expand) setShowVehicleFields(true);
  }

  useEffect(() => {
    // Focus moves here so a keyboard or screen-reader user starts at the question; the scroll belongs
    // to the wizard, which lands the whole step. Letting focus scroll too made the two take turns and
    // the page jump twice on the way in.
    heading.current?.focus({ preventScroll: true });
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

  function jumpToSizeInput() {
    sizeInput.current?.scrollIntoView?.({ behavior: "smooth", block: "center" });
    sizeInput.current?.focus();
  }

  function submit(event) {
    event.preventDefault();
    if (vehicleQuick.trim() && !vehicle.make && !vehicle.model) {
      applyQuickVehicle(vehicleQuick, false);
    }
    if (normalized) {
      setShowError(false);
      // If we just repaired a mistyped size, pause on the confirmation card so the driver can verify
      // it matches the sidewall; otherwise advance directly to preferences in one click.
      dispatch({ type: repair ? "save-vehicle" : "save-and-continue-vehicle" });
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
      <p className="t4t-eyebrow">Tire size</p>
      <h1 ref={heading} tabIndex={-1} className="mt-2 text-[1.7rem] font-bold leading-tight tracking-[-0.025em] sm:text-[2rem] text-balance" data-testid="step-heading">
        {saved ? "Tire size saved" : "What tire size do you need?"}
      </h1>
      {!saved && (
        <p className="mt-2 text-[15px] leading-relaxed text-[hsl(var(--t4t-slate))] text-pretty">
          Enter one size from your tire sidewall so shops can quote the exact fit.
        </p>
      )}
      {saved ? (
        <div className="mt-5 rounded-xl border border-[hsl(var(--t4t-cta))]/25 bg-[hsl(var(--t4t-wash-1))] p-4" data-testid="vehicle-saved">
          <p className="flex items-center gap-2">
            <Check className="h-5 w-5 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
            <span className="t4t-price text-xl font-bold">{normalized}</span>
            <span className="rounded-full bg-card/70 px-2 py-0.5 text-[11px] font-semibold uppercase tracking-[0.08em] text-[hsl(var(--t4t-cta))]">Saved</span>
          </p>
          {savedVehicleLine && (
            <p className="mt-1.5 text-sm font-medium text-foreground" data-testid="vehicle-saved-car">
              Vehicle: {savedVehicleLine}
            </p>
          )}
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
            <p className="text-sm leading-relaxed text-muted-foreground">Not sure which type you need? Leave tire type on No preference and you will see every type.</p>
          )}
          <TireSizeLookup onJumpToInput={jumpToSizeInput} />
          <div
            className="rounded-xl border border-[hsl(var(--t4t-cta))]/35 bg-[hsl(var(--t4t-wash-1))] p-4"
            data-testid="tire-size-entry-box"
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <label htmlFor="wizard-tire-size" className="text-base font-bold text-foreground">
                Enter tire size
              </label>
              {normalized ? (
                <span
                  className="inline-flex items-center gap-1 rounded-full bg-card px-2.5 py-0.5 text-xs font-semibold text-[hsl(var(--t4t-cta))]"
                  data-testid="size-ready-badge"
                >
                  <Check className="h-3.5 w-3.5" aria-hidden="true" /> Ready to save
                </span>
              ) : (
                <span
                  className="rounded-full bg-card px-2.5 py-0.5 text-xs font-semibold text-[hsl(var(--t4t-cta))]"
                  data-testid="size-ready-badge"
                >
                  Required to continue
                </span>
              )}
            </div>
            <p id="size-still-required" className="mt-1.5 text-sm leading-relaxed text-foreground text-pretty" data-testid="size-still-required">
              Type your size here to see local prices — whether you read it off the sidewall or used the finder above (example: <span className="t4t-price font-semibold">225/65R17</span>).
            </p>
            <input
              ref={sizeInput}
              id="wizard-tire-size"
              type="text"
              autoComplete="off"
              maxLength={40}
              placeholder="Type your tire size, e.g. 205/55R16"
              className={`${fieldClass} t4t-price mt-3 h-14 border-2 text-lg font-semibold tracking-[0.02em] ${
                invalid
                  ? "border-destructive"
                  : normalized
                    ? "border-[hsl(var(--t4t-cta))]"
                    : "border-[hsl(var(--t4t-cta))]/60"
              }`}
              value={tireSize}
              onChange={update("tireSize")}
              onBlur={handleBlur}
              aria-describedby={`size-still-required wizard-size-help${invalid ? " wizard-size-error" : ""}`}
              aria-invalid={invalid}
              required
            />
            {repairNote}
            {invalid && (
              <p id="wizard-size-error" role="alert" className="mt-2 text-sm font-semibold text-destructive">
                {tireSize.trim()
                  ? "Enter the full tire size, for example 205/55R16."
                  : "Enter the full tire size to continue, for example 205/55R16. If you used the finder above, type the size it showed here."}
              </p>
            )}
            <div className="mt-3 flex flex-wrap items-center gap-1.5" data-testid="common-tire-sizes">
              <span className="mr-1 text-xs font-medium text-[hsl(var(--t4t-slate))]">Common sizes:</span>
              {COMMON_SIZES.map((size) => (
                <button
                  key={size}
                  type="button"
                  onClick={() => {
                    setRepair(null);
                    setShowError(false);
                    dispatch({ type: "set-vehicle-field", field: "tireSize", value: size });
                  }}
                  className={`t4t-focus t4t-price inline-flex min-h-[44px] items-center rounded-full border px-3 text-xs font-semibold transition-colors ${
                    normalized === size
                      ? "border-[hsl(var(--t4t-cta))] bg-[hsl(var(--t4t-cta))] text-white"
                      : "border-[hsl(var(--t4t-hairline))] bg-card text-foreground hover:border-[hsl(var(--t4t-cta))] hover:text-[hsl(var(--t4t-cta))]"
                  }`}
                  data-testid={`quick-size-${size.replace("/", "-")}`}
                >
                  {size}
                </button>
              ))}
            </div>

            {/* Optional quick vehicle capture — solves cross-origin lookup iframe isolation cleanly */}
            <div className="mt-4 border-t border-[hsl(var(--t4t-cta))]/20 pt-3.5" data-testid="vehicle-details-optional">
              <div className="flex flex-wrap items-baseline justify-between gap-2">
                <label htmlFor="wizard-vehicle-quick" className="text-sm font-semibold text-foreground">
                  What do you drive? <span className="font-normal text-[hsl(var(--t4t-slate))]">(optional)</span>
                </label>
                <button
                  type="button"
                  onClick={() => setShowVehicleFields((v) => !v)}
                  className="t4t-focus text-xs font-semibold text-[hsl(var(--t4t-cta))] underline underline-offset-2"
                  data-testid="vehicle-fields-toggle"
                >
                  {showVehicleFields ? "Hide fields" : "Enter year / make / model"}
                </button>
              </div>
              <p className="mt-0.5 text-xs leading-relaxed text-[hsl(var(--t4t-slate))]">
                Helps the shop double-check load rating and clearance before you drive over.
              </p>
              <input
                id="wizard-vehicle-quick"
                type="text"
                autoComplete="off"
                maxLength={120}
                placeholder="e.g. 2020 Ford Explorer Limited"
                className={`${fieldClass} mt-2 h-11 text-sm`}
                value={vehicleQuick}
                onChange={(event) => setVehicleQuick(event.target.value)}
                onBlur={(event) => applyQuickVehicle(event.target.value)}
                data-testid="vehicle-quick-input"
              />
              {showVehicleFields && (
                <div className="mt-2.5 grid grid-cols-2 gap-2 sm:grid-cols-4" data-testid="vehicle-fields-grid">
                  <input
                    type="text"
                    inputMode="numeric"
                    maxLength={4}
                    placeholder="Year"
                    aria-label="Vehicle year"
                    className={`${fieldClass} h-10 text-sm`}
                    value={vehicle.year || ""}
                    onChange={update("year")}
                    data-testid="vehicle-year"
                  />
                  <input
                    type="text"
                    maxLength={80}
                    placeholder="Make"
                    aria-label="Vehicle make"
                    className={`${fieldClass} h-10 text-sm`}
                    value={vehicle.make || ""}
                    onChange={update("make")}
                    data-testid="vehicle-make"
                  />
                  <input
                    type="text"
                    maxLength={80}
                    placeholder="Model"
                    aria-label="Vehicle model"
                    className={`${fieldClass} h-10 text-sm`}
                    value={vehicle.model || ""}
                    onChange={update("model")}
                    data-testid="vehicle-model"
                  />
                  <input
                    type="text"
                    maxLength={120}
                    placeholder="Trim"
                    aria-label="Vehicle trim"
                    className={`${fieldClass} h-10 text-sm`}
                    value={vehicle.trim || ""}
                    onChange={update("trim")}
                    data-testid="vehicle-trim"
                  />
                </div>
              )}
            </div>

            <details className="mt-3 rounded-lg border border-[hsl(var(--t4t-hairline))] bg-card px-3 py-2" data-testid="size-help-details">
              <summary className="t4t-focus cursor-pointer text-sm font-semibold">Where do I find my tire size?</summary>
              <p id="wizard-size-help" className="mt-2 text-sm leading-relaxed text-muted-foreground">
                Look for a size like 205/55R16 on the sidewall. To check the recommended size, see the label inside the driver’s door or your owner’s manual.
              </p>
              <figure className="mb-1 mt-3 overflow-hidden rounded-lg border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] p-1.5" data-testid="size-help-visual">
                <img
                  src="/images/driver/tire-sidewall-size-guide.webp"
                  alt="Illustration of a tire sidewall with the size 205/55R16 circled, and an open car door showing the door jamb label"
                  width={1152}
                  height={864}
                  loading="lazy"
                  className="aspect-[4/3] w-full rounded-md object-cover"
                />
              </figure>
            </details>
          </div>
          <div>
            <label htmlFor="wizard-tire-type" className={labelClass}>Tire type <span className="font-normal text-muted-foreground">(optional)</span></label>
            <select id="wizard-tire-type" className={fieldClass} value={vehicle.tireType} onChange={update("tireType")}>
              {TIRE_TYPE_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>{option.label}</option>
              ))}
            </select>
          </div>
          <fieldset data-testid="condition-filter">
            <legend className={labelClass}>Used tires <span className="font-normal text-muted-foreground">(optional)</span></legend>
            <div className="flex flex-wrap gap-4">
              {CONDITION_OPTIONS.map((option) => (
                <label key={option.value} className="flex min-h-12 cursor-pointer items-center gap-2.5 text-base font-medium">
                  <input type="checkbox" className="h-5 w-5 accent-[hsl(var(--t4t-cta))]" data-testid={`condition-${option.value}`}
                    checked={vehicle.conditions.includes(option.value)}
                    onChange={(event) => dispatch({ type: "set-vehicle-field", field: "conditions",
                      value: event.target.checked ? [option.value] : [] })} />
                  {option.label}
                </label>
              ))}
            </div>
            <p className="mt-1 text-sm leading-relaxed text-[hsl(var(--t4t-slate))] text-pretty">
              New tires are always shown. Tick this to include used sets local shops have on hand — often a lower all-in price.
            </p>
          </fieldset>
          <div className="flex flex-col-reverse gap-3 sm:flex-row sm:items-center sm:justify-between">
            <p className="text-xs leading-relaxed text-muted-foreground">Your progress is saved on this device only. Nothing is submitted.</p>
            <button
              type="submit"
              onMouseDown={(event) => event.preventDefault()}
              className="t4t-btn-primary w-full sm:w-auto"
            >
              Save &amp; continue
            </button>
          </div>
        </form>
      )}
    </div>
  );
}
