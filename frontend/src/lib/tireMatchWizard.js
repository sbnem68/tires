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
  vehicle: {
    tireSize: "",
    tireType: "any",
    conditions: [],
    year: "",
    make: "",
    model: "",
    trim: "",
    saved: false,
  },
  preferences: { priority: "", budget: "", urgency: "" },
  // Checkpoint 7. Held in memory only: contact details are never written to localStorage.
  contact: {
    firstName: "",
    phone: "",
    email: "",
    method: "",
    consent: false,
    marketingOptIn: false,
    notes: "",
  },
  selectedOffer: null,
  // Direct ?offer=... landings lock into Step 6 for that single offer so drivers don't reopen a closed sale.
  offerLocked: false,
  request: { status: "idle", problem: null, confirmation: null },
};

export const PRIORITY_OPTIONS = [
  { value: "lowest_price", label: "Lowest price" },
  { value: "known_brand", label: "Known brand" },
  { value: "fastest_appointment", label: "Fastest appointment" },
  { value: "best_value", label: "Best value" },
];

export const BUDGET_OPTIONS = [
  { value: "under_400", label: "Under $400", maxPriceCents: 40000 },
  { value: "400_600", label: "$400–$600", maxPriceCents: 60000 },
  { value: "600_800", label: "$600–$800", maxPriceCents: 80000 },
  { value: "800_1000", label: "$800–$1,000", maxPriceCents: 100000 },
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

// The driver names a tire type only if they know one. "any" is the default and means no preference.
// New / used is a separate optional check box (see CONDITION_OPTIONS), not a tire type.
export const TIRE_TYPE_OPTIONS = [
  { value: "any", label: "No preference" },
  { value: "winter", label: "Winter" },
  { value: "all_season", label: "All-season" },
  { value: "summer", label: "Summer" },
  { value: "performance", label: "Performance" },
];
// Most partner shops stock new tires, so searches show new tires by default.
// Drivers opt in to include used tires alongside new ones rather than picking "New" explicitly.
export const CONDITION_OPTIONS = [
  { value: "used", label: "Also include used tires in my search" },
];
// Unchecked -> "new" (new tires only). Checked ("used") -> "" (both new and used included).
export const conditionFilter = (conditions) => {
  const list = Array.isArray(conditions) ? conditions : [];
  return list.includes("used") ? "" : "new";
};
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
  const field = (name, limit) => (typeof value?.[name] === "string" ? value[name].slice(0, limit) : "");
  const tireSize = field("tireSize", 40);
  return {
    tireSize,
    tireType: TIRE_TYPES.includes(value?.tireType) ? value.tireType : "any",
    conditions: Array.isArray(value?.conditions) ? CONDITION_OPTIONS.map((o) => o.value).filter((v) => value.conditions.includes(v)) : [],
    year: field("year", 4).replace(/\D/g, ""),
    make: field("make", 80),
    model: field("model", 80),
    trim: field("trim", 120),
    saved: value?.saved === true && Boolean(normalizeTireSize(tireSize)),
  };
};

/** Build a compact display label like "2020 Ford Explorer Limited" from optional vehicle fields. */
export const formatVehicleSummary = (vehicle = {}) =>
  [vehicle.year, vehicle.make, vehicle.model, vehicle.trim]
    .map((part) => String(part || "").trim())
    .filter(Boolean)
    .join(" ");

/**
 * Parse a single quick-type line like "2020 Ford Explorer Limited" into optional vehicle fields.
 * Leaves unknown slots empty instead of guessing.
 */
export const parseVehicleLine = (raw = "") => {
  const tokens = String(raw || "").trim().split(/\s+/).filter(Boolean);
  if (tokens.length === 0) return null;
  let year = "";
  let idx = 0;
  if (/^(19|20)\d{2}$/.test(tokens[0])) {
    year = tokens[0];
    idx = 1;
  }
  const make = tokens[idx] || "";
  const model = tokens[idx + 1] || "";
  const trim = tokens.slice(idx + 2).join(" ").slice(0, 120);
  if (!year && !make && !model) return null;
  return { year, make: make.slice(0, 80), model: model.slice(0, 80), trim };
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

// Steps 2-5 restore safely. Step 6 is never restored as itself: it asks for personal details, which
// are never written to storage. A refresh while on step 6 lands back on the prices list with every
// answer intact, so the driver only has to re-enter the contact form rather than start over.
const validStep = (step) => (step >= 2 && step <= 6 ? Math.min(step, 5) : 1);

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
        ? { ...state, vehicle: { ...state.vehicle, tireSize, saved: true } }
        : state;
    }
    case "save-and-continue-vehicle": {
      const tireSize = normalizeTireSize(state.vehicle.tireSize);
      return state.step === 3 && tireSize
        ? { ...state, step: 4, vehicle: { ...state.vehicle, tireSize, saved: true } }
        : state;
    }
    case "edit-vehicle":
      return state.step === 3 || state.step === 4 || state.step === 5
        ? { ...state, step: 3, vehicle: { ...state.vehicle, saved: false } }
        : state;
    case "continue-vehicle":
      return state.step === 3 && state.vehicle.saved ? { ...state, step: 4 } : state;
    case "set-preference":
      return { ...state, preferences: { ...state.preferences, [action.field]: action.value } };
    case "continue-preferences":
      return state.step === 4 && canContinuePreferences(state) ? { ...state, step: 5 } : state;
    // A driver who asked for two tires but was only quoted sets of four can take the set without
    // walking back through the wizard. The need itself changes, so the request records what they
    // accepted rather than what they first asked for.
    case "switch-package": {
      if (state.step !== 5) return state;
      const other = state.need === "buy_2" ? "buy_4" : state.need === "buy_4" ? "buy_2" : null;
      return other ? { ...state, need: other, selectedOffer: null } : state;
    }
    // Checkpoint 7: pick an offer (or none) and move to the request step.
    case "request-offer":
      return state.step === 5
        ? { ...state, step: 6, selectedOffer: action.value || null, offerLocked: false, request: { status: "idle", problem: null, confirmation: null } }
        : state;
    case "set-contact-field":
      return state.step === 6 && Object.hasOwn(INITIAL_WIZARD_STATE.contact, action.field)
        ? { ...state, contact: { ...state.contact, [action.field]: action.value } }
        : state;
    case "submit-start":
      return state.step === 6 && canSubmitContact(state)
        ? { ...state, request: { status: "submitting", problem: null, confirmation: null } }
        : state;
    case "submit-success":
      return state.step === 6
        ? { ...state, request: { status: "sent", problem: null, confirmation: action.value } }
        : state;
    case "submit-error":
      return state.step === 6
        ? { ...state, request: { status: "error", problem: action.value || {}, confirmation: null } }
        : state;
    case "back-from-request":
      if (state.offerLocked) return state;
      return state.step === 6 && state.request.status !== "sent" ? { ...state, step: 5 } : state;
    case "back":
      return { ...state, step: Math.max(1, state.step - 1), outcome: null };
    case "edit-need":
      return { ...state, step: 2, outcome: null };
    // The summary rail lets a driver step back to an earlier answer without walking the whole
    // wizard. It only ever moves backwards, so a half-filled step can never be skipped past.
    case "goto-step": {
      if (state.offerLocked) return state;
      const target = Number(action.step);
      if (!Number.isInteger(target) || target < 1 || target > 6 || target > state.step) return state;
      if (target === 3) return { ...state, step: 3, vehicle: { ...state.vehicle, saved: false }, outcome: null };
      return { ...state, step: target, outcome: null };
    }
    case "hydrate-city": {
      if (action.returnToLocation || !action.value) {
        return { ...state, citySlug: action.value, step: 1, outcome: null };
      }
      if (state.step === 3 || state.step === 4) {
        const outcome = getNeedOutcome(state);
        return canContinueNeed(state) && entersVehicleStep(outcome)
          ? { ...state, citySlug: action.value, outcome, step: state.step === 4 ? 4 : state.step }
          : { ...state, citySlug: action.value, step: 2, outcome: null };
      }
      return { ...state, citySlug: action.value };
    }
    case "hydrate-offer": {
      const offer = action.offer;
      if (!offer || !action.citySlug) return state;
      const need = offer.package_type === "pair" ? "buy_2" : "buy_4";
      const tireSize = normalizeTireSize(offer.tire_size || "") || offer.tire_size || "";
      const tireType = TIRE_TYPES.includes(offer.tire_type) ? offer.tire_type : "any";
      const conditions = offer.condition === "used" ? ["used"] : [];
      return {
        ...state,
        step: 6,
        citySlug: action.citySlug,
        need,
        outcome: "vehicle_tire_size",
        vehicle: {
          tireSize,
          tireType,
          conditions,
          year: state.vehicle?.year || "",
          make: state.vehicle?.make || "",
          model: state.vehicle?.model || "",
          trim: state.vehicle?.trim || "",
          saved: Boolean(tireSize),
        },
        preferences: {
          priority: state.preferences.priority || "best_value",
          budget: state.preferences.budget || "not_sure",
          urgency: state.preferences.urgency || "this_week",
        },
        selectedOffer: offer,
        offerLocked: true,
        request: { status: "idle", problem: null, confirmation: null },
      };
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
  changeover_request: "Winter tire changeover noted — online matching for changeovers without new tires is coming soon.",
  repair_inspection: "Tire repair or inspection noted — online matching for repairs is coming soon.",
};
