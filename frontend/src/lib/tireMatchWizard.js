import { canSubmitContact as contactIsComplete } from "@/lib/contact";

export const WIZARD_STORAGE_KEY = "t4t.tire_match_wizard.v1";
/** Session marker: the URL city that has already been applied in this browser session. */
export const URL_CITY_SESSION_KEY = "t4t.tire_match_wizard.url_city.v1";

export const NEED_OPTIONS = [
  { value: "buy_2", label: "Buy 2 tires" },
  { value: "buy_4", label: "Buy 4 tires" },
  { value: "changeover", label: "Winter tire changeover" },
  { value: "repair", label: "Tire repair or inspection" },
  { value: "unsure", label: "I’m not sure — help me choose" },
];

export const RADIUS_OPTIONS = [
  { value: "10", label: "Within 10 km" },
  { value: "25", label: "Within 25 km" },
  { value: "50", label: "Within 50 km" },
  { value: "flexible", label: "Flexible" },
];

export const INITIAL_WIZARD_STATE = {
  step: 1,
  citySlug: "",
  postalCode: "",
  radius: "",
  need: "",
  winterNeedsNewTires: null,
  issueDescription: "",
  outcome: null,
  vehicle: { tireSize: "", tireType: "any", saved: false, sizeUnknown: false, year: "", make: "", model: "" },
  preferences: { priority: "", budget: "", urgency: "" },
  // Checkpoint 7. Held in memory only: contact details are never written to localStorage.
  contact: { firstName: "", phone: "", email: "", method: "", consent: false, notes: "" },
  selectedOffer: null,
  request: { status: "idle", problem: null, confirmation: null },
};

export const PRIORITY_OPTIONS = [
  { value: "lowest_price", label: "Lowest price" },
  { value: "known_brand", label: "Known brand" },
  { value: "quality_used", label: "Quality used option" },
  { value: "fastest_appointment", label: "Fastest appointment" },
  { value: "best_value", label: "Best value" },
];

// Budget is a ceiling, not a band: every option with a cap is "anything up to this". The labels say
// so, because a chip reading "$600-$800" that still shows a $390 price looks like a broken filter.
export const BUDGET_OPTIONS = [
  { value: "under_400", label: "Under $400", maxPriceCents: 40000 },
  { value: "400_600", label: "Under $600", maxPriceCents: 60000 },
  { value: "600_800", label: "Under $800", maxPriceCents: 80000 },
  { value: "800_1000", label: "Under $1,000", maxPriceCents: 100000 },
  { value: "over_1000", label: "Over $1,000", maxPriceCents: null },
  { value: "not_sure", label: "Not sure", maxPriceCents: null },
];

export const URGENCY_OPTIONS = [
  { value: "today", label: "Today" },
  { value: "tomorrow", label: "Tomorrow" },
  { value: "this_week", label: "This week" },
  { value: "next_week", label: "Next week" },
  { value: "flexible", label: "Flexible" },
];

// The driver names a tire type only if they know one. "any" is the default and asks the matcher for
// new and used offers alike, so the label says so instead of "Unknown".
export const TIRE_TYPE_OPTIONS = [
  { value: "any", label: "Any (New / Used)" },
  { value: "winter", label: "Winter" },
  { value: "all_season", label: "All-season" },
  { value: "summer", label: "Summer" },
  { value: "performance", label: "Performance" },
];
export const TIRE_TYPES = TIRE_TYPE_OPTIONS.map((option) => option.value);

export const normalizeTireSize = (value = "") => {
  if (typeof value !== "string") return "";
  const compact = value.trim().toUpperCase().replace(/\s+/g, "");
  // Accept metric, flotation, and older inch-based sidewall formats without
  // trying to infer whether a size is appropriate for a particular vehicle.
  const metric = /^(?:P|LT|ST|T)?[1-9]\d{2}\/[1-9]\d(?:ZR|R|D|B)[1-9]\d(?:\.\d)?C?(?:\d{2,3}(?:\/\d{2,3})?[A-Z])?(?:XL)?$/;
  const flotation = /^(?:LT)?\d{2,3}(?:\.\d{1,2})?X\d{1,2}(?:\.\d{1,2})?(?:ZR|R|D|B)[1-9]\d(?:LT)?(?:\d{2,3}(?:\/\d{2,3})?[A-Z])?(?:XL|C)?$/;
  const inchBased = /^(?:LT)?[1-9]\d?\.\d{1,2}(?:-|ZR|R|D|B)[1-9]\d(?:LT)?(?:\d{2,3}(?:\/\d{2,3})?[A-Z])?(?:XL|C)?$/;
  return metric.test(compact) || flotation.test(compact) || inchBased.test(compact) ? compact : "";
};

// Drivers type sizes many ways: "225 65 17", "225-65-17", "225/65/17", "2256517", "225 65 r 17",
// "33x12.5R15". normalizeTireSize is the strict gate the matcher uses; this reads a near miss and
// returns the size the driver meant, so the field can be filled in for them instead of rejected.
// It only ever takes digits that are already there - it never invents a missing number - and it
// checks the pieces are plausible before agreeing.
const PLAUSIBLE = { width: [125, 355], aspect: [25, 95], rim: [12, 26] };

const plausibleMetric = (width, aspect, rim) => {
  const w = Number(width), a = Number(aspect), r = Number(rim);
  return w >= PLAUSIBLE.width[0] && w <= PLAUSIBLE.width[1]
    && a >= PLAUSIBLE.aspect[0] && a <= PLAUSIBLE.aspect[1]
    && r >= PLAUSIBLE.rim[0] && r <= PLAUSIBLE.rim[1];
};

export const guessTireSize = (value = "") => {
  if (typeof value !== "string") return "";
  const typed = value.trim().toUpperCase();
  if (!typed) return "";

  const already = normalizeTireSize(typed);
  if (already) return already;

  // Keep letters and digits only, so "205 / 55 r 16", "205-55-16" and "2055516" all become the same
  // seven digits, while flotation sizes keep their X and decimal because they carry one.
  const squashed = typed.replace(/[\s./\\_-]+/g, "");
  // A light-truck or passenger prefix ("LT", "P") changes what the size means, so it is kept.
  const prefix = squashed.match(/^(P|LT|ST|T)(?=\d)/)?.[1] || "";
  const metric = squashed.slice(prefix.length).match(/^(\d{3})(\d{2})(ZR|R|D|B)?(\d{2})(?:\d{2,3})?(?:XL)?$/);
  if (metric) {
    const [, width, aspect, , rim] = metric;
    if (plausibleMetric(width, aspect, rim)) return `${prefix}${width}/${aspect}R${rim}`;
  }

  // Flotation and inch sizes keep their shape; only the separator is forgiven.
  const flotation = typed.replace(/\s+/g, "").replace(/[xX]/g, "X").match(
    /^(LT)?(\d{2}(?:\.\d{1,2})?)X(\d{1,2}(?:\.\d{1,2})?)(ZR|R|D|B)(\d{2})(LT)?(XL|C)?$/
  );
  if (flotation) {
    const candidate = `${flotation[1] || ""}${flotation[2]}X${flotation[3]}${flotation[4]}${flotation[5]}${flotation[6] || ""}`;
    if (normalizeTireSize(candidate)) return candidate;
  }

  return "";
};

const readVehicle = (value) => {
  const field = (name, limit) => typeof value?.[name] === "string" ? value[name].slice(0, limit) : "";
  const tireSize = field("tireSize", 40);
  const sizeUnknown = value?.sizeUnknown === true;
  return {
    tireSize,
    tireType: TIRE_TYPES.includes(value?.tireType) ? value.tireType : "any",
    sizeUnknown,
    year: field("year", 4),
    make: field("make", 80),
    model: field("model", 80),
    // A "saved" size means a normalized size on hand; the "I don't know" path is saved once the
    // driver has given a year, make and model instead.
    saved: sizeUnknown
      ? Boolean(field("year", 4) && field("make", 80) && field("model", 80))
      : value?.saved === true && Boolean(normalizeTireSize(tireSize)),
  };
};

const safeStorage = (providedStorage) => {
  if (providedStorage) return providedStorage;
  if (typeof window === "undefined") return null;
  try {
    return window.localStorage;
  } catch (error) {
    return null;
  }
};

// Steps 2-4 restore safely. Step 5 (the request) is never restored as itself: it asks for personal
// details, which are never written to storage. A refresh while on step 5 lands back on the prices
// list with every answer intact, so the driver only has to re-enter the contact form.
const validStep = (step) => (step >= 2 && step <= 5 ? Math.min(step, 4) : 1);

const readPreferences = (value) => ({
  priority: PRIORITY_OPTIONS.some((o) => o.value === value?.priority) ? value.priority : "",
  budget: BUDGET_OPTIONS.some((o) => o.value === value?.budget) ? value.budget : "",
  urgency: URGENCY_OPTIONS.some((o) => o.value === value?.urgency) ? value.urgency : "",
});

export const readWizardProgress = (providedStorage) => {
  const storage = safeStorage(providedStorage);
  if (!storage) return null;

  try {
    const parsed = JSON.parse(storage.getItem(WIZARD_STORAGE_KEY) || "null");
    if (!parsed || parsed.version !== 1 || !parsed.state || typeof parsed.state !== "object") return null;

    const stored = parsed.state;
    return {
      step: validStep(stored.step),
      citySlug: typeof stored.citySlug === "string" ? stored.citySlug : "",
      postalCode: typeof stored.postalCode === "string" ? stored.postalCode : "",
      radius: RADIUS_OPTIONS.some((option) => option.value === stored.radius) ? stored.radius : "",
      need: NEED_OPTIONS.some((option) => option.value === stored.need) ? stored.need : "",
      winterNeedsNewTires: typeof stored.winterNeedsNewTires === "boolean" ? stored.winterNeedsNewTires : null,
      issueDescription: typeof stored.issueDescription === "string" ? stored.issueDescription.slice(0, 300) : "",
      outcome: typeof stored.outcome === "string" ? stored.outcome : null,
      vehicle: readVehicle(stored.vehicle),
      preferences: readPreferences(stored.preferences),
    };
  } catch (error) {
    return null;
  }
};

export const saveWizardProgress = (state, providedStorage) => {
  const storage = safeStorage(providedStorage);
  if (!storage) return false;

  const persisted = {
    version: 1,
    state: {
      step: validStep(state.step),
      citySlug: state.citySlug || "",
      postalCode: state.postalCode || "",
      radius: state.radius || "",
      need: state.need || "",
      winterNeedsNewTires: typeof state.winterNeedsNewTires === "boolean" ? state.winterNeedsNewTires : null,
      issueDescription: (state.issueDescription || "").slice(0, 300),
      outcome: state.outcome || null,
      vehicle: readVehicle(state.vehicle),
      preferences: readPreferences(state.preferences),
    },
  };

  try {
    storage.setItem(WIZARD_STORAGE_KEY, JSON.stringify(persisted));
    return true;
  } catch (error) {
    return false;
  }
};

const sessionStore = () => {
  if (typeof window === "undefined") return null;
  try {
    return window.sessionStorage;
  } catch (error) {
    return null;
  }
};

/** The `city` URL parameter, lower-cased. Empty when absent. Validity is checked against the API list. */
export const requestedCityFrom = (search = "") =>
  new URLSearchParams(search).get("city")?.trim().toLowerCase() || "";

export const readAppliedUrlCity = () => {
  try {
    return sessionStore()?.getItem(URL_CITY_SESSION_KEY) || "";
  } catch (error) {
    return "";
  }
};

/**
 * Records that the URL city has been applied (or deliberately replaced by the driver) in this
 * session, so a refresh or in-app navigation does not undo a later manual city change.
 * This never touches the attribution record.
 */
export const markUrlCityApplied = (slug) => {
  if (!slug) return;
  try {
    sessionStore()?.setItem(URL_CITY_SESSION_KEY, slug);
  } catch (error) {
    /* storage unavailable: the URL city is simply applied again on the next load */
  }
};

export const createInitialWizardState = ({
  search = "",
  savedProgress = readWizardProgress(),
} = {}) => {
  const requestedCity = requestedCityFrom(search);
  const base = savedProgress || INITIAL_WIZARD_STATE;
  return {
    ...INITIAL_WIZARD_STATE,
    ...base,
    // Provisional until the city list has loaded; resolveInitialCity() makes the final decision.
    citySlug: requestedCity || savedProgress?.citySlug || "",
    savedCitySlug: savedProgress?.citySlug || "",
    hasSavedProgress: Boolean(savedProgress),
  };
};

/**
 * Decides the selected city once the listed cities are known.
 *
 * Strict precedence (approved by Sam, 2026-11-24):
 *   1. A valid listed city in the URL.
 *   2. Saved wizard progress.
 *   3. Nothing selected: the driver must choose.
 *
 * The city the driver chose elsewhere on the site, or on a previous visit, is never used.
 *
 * A URL city is applied once per browser session, so a refresh does not undo a manual city
 * change made afterwards. When a URL city replaces a different saved city the wizard returns
 * to the location step and keeps every other answer.
 * The original attribution record is never read or written here.
 */
export const resolveInitialCity = ({ state, cities, search = "", appliedUrlCity = readAppliedUrlCity() }) => {
  const available = new Set(cities.map((city) => city.slug));
  const valid = (slug) => Boolean(slug) && available.has(slug);
  const requestedCity = requestedCityFrom(search);
  const savedCity = state.hasSavedProgress ? state.savedCitySlug : "";

  if (valid(requestedCity) && requestedCity !== appliedUrlCity) {
    return {
      citySlug: requestedCity,
      source: "url",
      returnToLocation: valid(savedCity) && savedCity !== requestedCity,
    };
  }
  if (valid(savedCity)) return { citySlug: savedCity, source: "saved", returnToLocation: false };
  // The URL city was already applied this session and nothing has been saved since.
  if (valid(requestedCity)) return { citySlug: requestedCity, source: "url", returnToLocation: false };
  return { citySlug: "", source: "none", returnToLocation: false };
};

export const canContinueLocation = (state) => Boolean(state.citySlug);

export const getNeedOutcome = (state) => {
  if (state.need === "buy_2" || state.need === "buy_4") return "vehicle_tire_size";
  if (state.need === "unsure") return "guidance_needed";
  if (state.need === "repair") return "repair_inspection";
  if (state.need === "changeover" && state.winterNeedsNewTires === true) return "vehicle_tire_size";
  if (state.need === "changeover" && state.winterNeedsNewTires === false) return "changeover_request";
  return null;
};

/** Every preference is required: the matcher uses priority, budget and urgency together. */
export const canContinuePreferences = (state) => {
  const p = state.preferences || {};
  return Boolean(p.priority && p.budget && p.urgency);
};

/** The "I don't know my size" path is ready once a year, make and model are all given. */
export const canSaveVehicleLookup = (vehicle = {}) =>
  Boolean(String(vehicle.year || "").trim() && String(vehicle.make || "").trim() && String(vehicle.model || "").trim());

/** Budget bucket -> the cap sent to the public matcher. "Over $1,000" and "Not sure" send no cap. */
export const maxPriceCentsFor = (budget) =>
  BUDGET_OPTIONS.find((option) => option.value === budget)?.maxPriceCents ?? null;

export const canContinueNeed = (state) => {
  if (!state.need) return false;
  if (state.need === "changeover") return typeof state.winterNeedsNewTires === "boolean";
  if (state.need === "repair") return Boolean(state.issueDescription.trim());
  return true;
};

const entersVehicleStep = (outcome) => outcome === "vehicle_tire_size" || outcome === "guidance_needed";

export const wizardReducer = (state, action) => {
  switch (action.type) {
    case "set-city":
      return { ...state, citySlug: action.value, outcome: null };
    case "set-postal":
      return { ...state, postalCode: action.value.slice(0, 10) };
    case "set-radius":
      return { ...state, radius: action.value };
    case "set-need":
      return {
        ...state,
        need: action.value,
        winterNeedsNewTires: null,
        issueDescription: "",
        outcome: null,
      };
    case "set-winter-new-tires":
      return { ...state, winterNeedsNewTires: action.value, outcome: null };
    case "set-issue":
      return { ...state, issueDescription: action.value.slice(0, 300), outcome: null };
    case "continue-location":
      return canContinueLocation(state) ? { ...state, step: 2, outcome: null } : state;
    case "continue-need": {
      if (state.step !== 2 || !state.citySlug || !canContinueNeed(state)) return state;
      const outcome = getNeedOutcome(state);
      return { ...state, outcome, step: entersVehicleStep(outcome) ? 3 : 2 };
    }
    case "set-vehicle-field":
      return state.step === 3 && Object.hasOwn(INITIAL_WIZARD_STATE.vehicle, action.field) && action.field !== "saved"
        ? { ...state, vehicle: readVehicle({ ...state.vehicle, [action.field]: action.value, saved: false }) }
        : state;
    case "save-vehicle": {
      const tireSize = normalizeTireSize(state.vehicle.tireSize);
      return state.step === 3 && tireSize
        ? { ...state, vehicle: { ...state.vehicle, tireSize, saved: true, sizeUnknown: false } }
        : state;
    }
    // The "I don't know my size" path. Turning it on clears any half-typed size; turning it off
    // returns to the size field. No dead end: the driver gives a vehicle instead and the desk
    // confirms the size as part of the check.
    case "set-size-unknown":
      return state.step === 3
        ? { ...state, vehicle: { ...state.vehicle, sizeUnknown: action.value === true, saved: false } }
        : state;
    case "set-vehicle-lookup":
      return state.step === 3 && ["year", "make", "model"].includes(action.field)
        ? { ...state, vehicle: readVehicle({ ...state.vehicle, [action.field]: action.value, saved: false }) }
        : state;
    case "edit-vehicle":
      return state.step === 3 || state.step === 4 || state.step === 5
        ? { ...state, step: 3, vehicle: { ...state.vehicle, saved: false } }
        : state;
    case "continue-vehicle":
      // A known size opens the prices screen (step 4). The "don't know" path has no prices to show,
      // so once the vehicle is given it goes straight to the request (step 5) with no offer chosen.
      if (state.step !== 3 || !state.vehicle.saved) return state;
      return state.vehicle.sizeUnknown
        ? { ...state, step: 5, selectedOffer: null, request: { status: "idle", problem: null, confirmation: null } }
        : { ...state, step: 4 };
    case "set-preference":
      return { ...state, preferences: { ...state.preferences, [action.field]: action.value } };
    case "continue-preferences":
      return state.step === 4 && canContinuePreferences(state) ? { ...state, step: 5 } : state;
    // A driver who asked for two tires but was only quoted sets of four can take the set without
    // walking back through the wizard. The need itself changes, so the request records what they
    // accepted rather than what they first asked for.
    case "switch-package": {
      if (state.step !== 4) return state;
      const other = state.need === "buy_2" ? "buy_4" : state.need === "buy_4" ? "buy_2" : null;
      return other ? { ...state, need: other, selectedOffer: null } : state;
    }
    // Pick an offer (or none) and move to the request step.
    case "request-offer":
      return state.step === 4
        ? { ...state, step: 5, selectedOffer: action.value || null, request: { status: "idle", problem: null, confirmation: null } }
        : state;
    case "set-contact-field":
      return state.step === 5 && Object.hasOwn(INITIAL_WIZARD_STATE.contact, action.field)
        ? { ...state, contact: { ...state.contact, [action.field]: action.value } }
        : state;
    case "submit-start":
      return state.step === 5 && canSubmitContact(state)
        ? { ...state, request: { status: "submitting", problem: null, confirmation: null } }
        : state;
    case "submit-success":
      return state.step === 5
        ? { ...state, request: { status: "sent", problem: null, confirmation: action.value } }
        : state;
    case "submit-error":
      return state.step === 5
        ? { ...state, request: { status: "error", problem: action.value || {}, confirmation: null } }
        : state;
    case "back-from-request":
      // Back from the request returns to the prices screen, except on the "don't know" path, which
      // never saw prices and so returns to the size step.
      if (state.step !== 5 || state.request.status === "sent") return state;
      return { ...state, step: state.vehicle.sizeUnknown ? 3 : 4 };
    case "back":
      return { ...state, step: Math.max(1, state.step - 1), outcome: null };
    case "edit-need":
      return { ...state, step: 2, outcome: null };
    // The summary rail lets a driver step back to an earlier answer without walking the whole
    // wizard. It only ever moves backwards, so a half-filled step can never be skipped past.
    case "goto-step": {
      const target = Number(action.step);
      if (!Number.isInteger(target) || target < 1 || target > 5 || target > state.step) return state;
      if (target === 3) return { ...state, step: 3, vehicle: { ...state.vehicle, saved: false }, outcome: null };
      return { ...state, step: target, outcome: null };
    }
    case "hydrate-city": {
      if (action.returnToLocation || !action.value) {
        return { ...state, citySlug: action.value, step: 1, outcome: null };
      }
      // Arrived from a city page (`?city=` is a valid listed city): the city is already answered, so
      // the first question the driver sees is what they need, not "Which city are you in?" again.
      // The city stays one tap away in the summary rail ("City · Change"). AG-0115.
      if (action.fromUrl && state.step === 1) {
        return { ...state, citySlug: action.value, step: 2, outcome: null };
      }
      if (state.step === 3 || state.step === 4) {
        const outcome = getNeedOutcome(state);
        return canContinueNeed(state) && entersVehicleStep(outcome)
          ? { ...state, citySlug: action.value, outcome, step: state.step }
          : { ...state, citySlug: action.value, step: 2, outcome: null };
      }
      return { ...state, citySlug: action.value };
    }
    default:
      return state;
  }
};

/** True when the request step is filled in correctly. Mirrors the server's own checks. */
export const canSubmitContact = (state) => state.request?.status !== "submitting" && contactIsComplete(state.contact);

/** Called once the request is accepted: the browser must not offer to resubmit it. */
export const clearWizardProgress = (providedStorage) => {
  const storage = safeStorage(providedStorage);
  if (!storage) return false;
  try {
    storage.removeItem(WIZARD_STORAGE_KEY);
    return true;
  } catch (error) {
    return false;
  }
};

/** Driver-facing wording only. Internal checkpoint or development language never appears here. */
export const outcomeCopy = {
  changeover_request: "Winter tire changeover noted. The next steps are coming soon.",
  repair_inspection: "Tire repair or inspection noted. The next steps are coming soon.",
};
