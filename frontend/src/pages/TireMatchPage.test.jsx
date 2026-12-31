import React, { act } from "react";
import axios from "axios";
import { createRoot } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import { useSite } from "@/context/SiteContext";
import TireMatchPage from "@/pages/TireMatchPage";
import {
  canContinueNeed,
  canContinuePreferences,
  createInitialWizardState,
  getNeedOutcome,
  INITIAL_WIZARD_STATE,
  maxPriceCentsFor,
  normalizeTireSize,
  outcomeCopy,
  readWizardProgress,
  saveWizardProgress,
  WIZARD_STORAGE_KEY,
  wizardReducer,
} from "@/lib/tireMatchWizard";
import { captureAttribution, clearAttribution, getAttribution, getAttributionRecord, getSelectedCity, setSelectedCity } from "@/lib/attribution";

jest.mock("@/components/site/PageShell", () => ({
  PageShell: ({ children }) => children,
  useCarry: () => (pathname) => ({ pathname }),
}));

jest.mock("@/components/site/Seo", () => ({ Seo: () => null }));

jest.mock("@/context/SiteContext", () => ({ useSite: jest.fn() }));

const cities = [
  { slug: "hamilton", name: "Hamilton", launch_status: "planned" },
  { slug: "ottawa", name: "Ottawa", launch_status: "onboarding" },
  { slug: "toronto", name: "Toronto", launch_status: "planned" },
];

let container;
let root;
let mockSelectCity;
let mockReload;

const mockSite = (initialSelectedCitySlug = null) => {
  // Behaves like the real context: selecting a city updates the selected city.
  let selectedCitySlug = initialSelectedCitySlug;
  mockSelectCity = jest.fn((slug) => {
    selectedCitySlug = slug;
  });
  mockReload = jest.fn();
  useSite.mockImplementation(() => ({
    cities,
    loading: false,
    error: false,
    reload: mockReload,
    findCity: (slug) => cities.find((city) => city.slug === slug) || null,
    selectedCitySlug,
    selectCity: mockSelectCity,
    stateOf: () => "coming_soon",
  }));
};

const renderPage = async (entry = "/tire-match") => {
  container = document.createElement("div");
  document.body.appendChild(container);
  root = createRoot(container);
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={[entry]}>
        <TireMatchPage />
      </MemoryRouter>,
    );
  });
  return container;
};

const click = async (selector) => {
  const element = container.querySelector(selector);
  if (!element) throw new Error(`Missing element: ${selector}`);
  await act(async () => element.click());
};

const setValue = async (selector, value) => {
  const element = container.querySelector(selector);
  if (!element) throw new Error(`Missing element: ${selector}`);
  const setter = Object.getOwnPropertyDescriptor(element.constructor.prototype, "value")?.set;
  await act(async () => {
    if (setter) setter.call(element, value);
    else element.value = value;
    element.dispatchEvent(new Event("input", { bubbles: true }));
    element.dispatchEvent(new Event("change", { bubbles: true }));
  });
};

const goToNeedStep = async () => {
  await setValue('[data-testid="city-select"]', "ottawa");
  await click('[data-testid="continue-location"]');
};

/**
 * Tests 15 and 16 run the page against the real SiteProvider and the real API client (axios).
 * Only the network transport is replaced, by a recorder that answers the two public read
 * endpoints and logs every request the app issues.
 */
const renderWithRealClient = async (entry = "/tire-match") => {
  const actualSite = jest.requireActual("@/context/SiteContext");
  useSite.mockImplementation(actualSite.useSite);
  const requests = [];
  const originalAdapter = axios.defaults.adapter;
  axios.defaults.adapter = async (config) => {
    const method = (config.method || "get").toUpperCase();
    // Compare by path so the test is the same with or without a configured backend origin.
    const url = new URL(config.url, "http://local.test").pathname;
    requests.push({ method, url, hasBody: config.data !== undefined && config.data !== null });
    const data = config.url.endsWith("/public/locations")
      ? { cities: cities.map((city) => ({ ...city, subareas: [] })) }
      : { environment: "production", preview_enabled: false, site_indexing_enabled: false };
    return { data, status: 200, statusText: "OK", headers: {}, config, request: {} };
  };
  const fetchSpy = jest.fn(() => Promise.reject(new Error("fetch must not be used")));
  const beaconSpy = jest.fn(() => true);
  const xhrSpy = jest.spyOn(window.XMLHttpRequest.prototype, "open");
  const originalFetch = global.fetch;
  const originalBeacon = window.navigator.sendBeacon;
  global.fetch = fetchSpy;
  window.navigator.sendBeacon = beaconSpy;

  container = document.createElement("div");
  document.body.appendChild(container);
  root = createRoot(container);
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={[entry]}>
        <actualSite.SiteProvider>
          <TireMatchPage />
        </actualSite.SiteProvider>
      </MemoryRouter>,
    );
  });
  await act(async () => {
    await Promise.resolve();
  });

  const restore = () => {
    axios.defaults.adapter = originalAdapter;
    global.fetch = originalFetch;
    window.navigator.sendBeacon = originalBeacon;
    xhrSpy.mockRestore();
  };
  return { requests, fetchSpy, beaconSpy, xhrSpy, restore };
};

const completeBothSteps = async () => {
  await setValue('[data-testid="city-select"]', "ottawa");
  await setValue('[data-testid="postal-code-input"]', "K1A 0B1");
  await setValue('[data-testid="travel-radius-select"]', "25");
  await click('[data-testid="continue-location"]');
  await click('[data-testid="need-option-repair"] input');
  await setValue('[data-testid="issue-description"]', "Slow leak in the front tire");
  await click('[data-testid="continue-need"]');
  await click('[data-testid="edit-need"]');
  await click('[data-testid="change-need"]');
  await click('[data-testid="need-option-buy_4"] input');
  await click('[data-testid="continue-need"]');
};

beforeEach(() => {
  window.localStorage.clear();
  window.sessionStorage.clear();
  window.history.replaceState({}, "", "/");
  clearAttribution();
  mockSite();
});

afterEach(async () => {
  if (root) {
    await act(async () => root.unmount());
    root = null;
  }
  if (container?.parentNode) container.parentNode.removeChild(container);
  container = null;
});

test("1. Step 1 loads with the city and location fields", async () => {
  await renderPage();
  expect(container.querySelector('[data-testid="location-step"]')).not.toBeNull();
  expect(container.querySelector('[data-testid="step-heading"]').textContent).toBe("Which city are you in?");
  expect(container.querySelector('[data-testid="wizard-progress-label"]').textContent).toBe("Step 1 of 6");
});

test("1b. The progress line counts what is left without repeating the stage's name", async () => {
  await renderPage();
  const remaining = container.querySelector('[data-testid="wizard-progress-remaining"]').textContent;
  expect(remaining).toBe("5 to go");
  // The stage's name is already in the list below and in the heading under it; saying it a third
  // time beside the count is what Sam asked to remove.
  expect(container.querySelector('[data-testid="wizard-progress"]').textContent).not.toMatch(/City\s*5 to go/);
});

test("2. City can be selected manually", async () => {
  await renderPage();
  await setValue('[data-testid="city-select"]', "toronto");
  expect(container.querySelector('[data-testid="city-select"]').value).toBe("toronto");
  expect(mockSelectCity).toHaveBeenCalledWith("toronto");
});

test("3. City is preselected from the URL", async () => {
  expect(
    createInitialWizardState({ search: "?city=toronto", savedProgress: null }).citySlug,
  ).toBe("toronto");
  await renderPage("/tire-match?city=toronto");
  expect(container.querySelector('[data-testid="city-select"]').value).toBe("toronto");
  expect(mockSelectCity).toHaveBeenCalledWith("toronto");
});

test("3b. A valid URL city wins over saved progress, and original attribution is unchanged", async () => {
  // First visit: organic landing with no parameters. This is the original attribution.
  window.history.replaceState({}, "", "/toronto");
  captureAttribution();
  const original = getAttribution();
  const originalRecord = JSON.stringify(getAttributionRecord().original);
  expect(original.city).toBeNull();

  // The driver had already saved Toronto progress, on step 2 with a need chosen.
  saveWizardProgress({ step: 2, citySlug: "toronto", postalCode: "M5V 2T6", radius: "25", need: "buy_4" });
  setSelectedCity("toronto");
  mockSite("toronto");

  // Later they arrive with ?city=ottawa.
  await renderPage("/tire-match?city=ottawa");

  expect(container.querySelector('[data-testid="city-select"]').value).toBe("ottawa");
  expect(container.querySelector('[data-testid="wizard-progress-label"]').textContent).toBe("Step 1 of 6");
  expect(readWizardProgress()).toMatchObject({ citySlug: "ottawa", postalCode: "M5V 2T6", radius: "25", need: "buy_4" });
  expect(mockSelectCity).toHaveBeenCalledWith("ottawa");

  // Original attribution, including the original landing city and landing URL, is untouched.
  expect(getAttribution()).toEqual(original);
  expect(JSON.stringify(getAttributionRecord().original)).toBe(originalRecord);
  expect(getAttribution().landing_url).toContain("/toronto");
});

test("3c. No URL city: saved wizard progress restores the saved city", async () => {
  saveWizardProgress({ step: 1, citySlug: "toronto" });
  await renderPage("/tire-match");
  expect(container.querySelector('[data-testid="city-select"]').value).toBe("toronto");
  await act(async () => root.unmount());
  root = null;
  container.remove();

  // An unlisted URL city is not a valid URL city, so saved progress still applies.
  saveWizardProgress({ step: 1, citySlug: "hamilton" });
  window.sessionStorage.clear();
  mockSite();
  await renderPage("/tire-match?city=gatineau");
  expect(container.querySelector('[data-testid="city-select"]').value).toBe("hamilton");
});

test("3c-strict. No URL city and no saved progress leaves the city unselected, whatever was chosen elsewhere", async () => {
  // The driver visited /toronto earlier, so the site-wide selected city is Toronto.
  setSelectedCity("toronto");
  mockSite("toronto");
  await renderPage("/tire-match");

  const select = container.querySelector('[data-testid="city-select"]');
  expect(select.value).toBe("");
  expect(select.options[select.selectedIndex].textContent).toBe("Choose a city");
  expect(container.querySelector('[data-testid="continue-location"]').disabled).toBe(true);
  expect(mockSelectCity).not.toHaveBeenCalled();
  expect(readWizardProgress().citySlug).toBe("");
});

test("3d. Manual city change after a URL preselect is kept, and survives a refresh", async () => {
  await renderPage("/tire-match?city=ottawa");
  expect(container.querySelector('[data-testid="city-select"]').value).toBe("ottawa");
  await setValue('[data-testid="city-select"]', "hamilton");
  expect(container.querySelector('[data-testid="city-select"]').value).toBe("hamilton");
  expect(readWizardProgress().citySlug).toBe("hamilton");
  await act(async () => root.unmount());

  root = createRoot(container);
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={["/tire-match?city=ottawa"]}>
        <TireMatchPage />
      </MemoryRouter>,
    );
  });
  expect(container.querySelector('[data-testid="city-select"]').value).toBe("hamilton");
});

test("3e. The city chosen elsewhere on the site never overrides the URL city or saved progress", async () => {
  setSelectedCity("toronto");
  mockSite("toronto");
  await renderPage("/tire-match?city=ottawa");
  expect(container.querySelector('[data-testid="city-select"]').value).toBe("ottawa");
  await act(async () => root.unmount());
  root = null;
  container.remove();

  window.sessionStorage.clear();
  saveWizardProgress({ step: 1, citySlug: "hamilton" });
  setSelectedCity("toronto");
  mockSite("toronto");
  await renderPage("/tire-match");
  expect(container.querySelector('[data-testid="city-select"]').value).toBe("hamilton");
});

test("4. Postal code is optional", async () => {
  await renderPage();
  await setValue('[data-testid="city-select"]', "ottawa");
  expect(container.querySelector('[data-testid="postal-code-input"]').value).toBe("");
  expect(container.querySelector('[data-testid="continue-location"]').disabled).toBe(false);
  await click('[data-testid="continue-location"]');
  expect(container.querySelector('[data-testid="need-step"]')).not.toBeNull();
});

test("5. Travel radius can be selected", async () => {
  await renderPage();
  await setValue('[data-testid="travel-radius-select"]', "25");
  expect(container.querySelector('[data-testid="travel-radius-select"]').value).toBe("25");
});

test("6. Step 2 loads after continuing from location", async () => {
  await renderPage();
  await goToNeedStep();
  expect(container.querySelector('[data-testid="step-heading"]').textContent).toBe("What do you need today?");
  expect(container.querySelector('[data-testid="wizard-progress-label"]').textContent).toBe("Step 2 of 6");
});

test("7. All five need options can be selected", async () => {
  await renderPage();
  await goToNeedStep();

  for (const need of ["buy_2", "buy_4", "changeover", "repair", "unsure"]) {
    await click(`[data-testid="need-option-${need}"] input`);
    if (need === "changeover") {
      expect(container.querySelector('[data-testid="winter-question"]')).not.toBeNull();
      expect(container.querySelectorAll('[data-testid="winter-question"] input[type="radio"]')).toHaveLength(2);
      await click('[data-testid="change-need"]');
    } else if (need === "repair") {
      expect(container.querySelector('[data-testid="issue-description"]')).not.toBeNull();
      await click('[data-testid="change-need"]');
    } else {
      expect(container.querySelector(`[data-testid="need-option-${need}"] input`).checked).toBe(true);
    }
  }
});

test("8. Each need type resolves to its correct next route", () => {
  const cases = [
    [{ need: "buy_2" }, "vehicle_tire_size"],
    [{ need: "buy_4" }, "vehicle_tire_size"],
    [{ need: "changeover", winterNeedsNewTires: true }, "vehicle_tire_size"],
    [{ need: "changeover", winterNeedsNewTires: false }, "changeover_request"],
    [{ need: "repair", issueDescription: "Slow leak" }, "repair_inspection"],
    [{ need: "unsure" }, "guidance_needed"],
  ];

  cases.forEach(([state, outcome]) => {
    expect(canContinueNeed(state)).toBe(true);
    expect(getNeedOutcome(state)).toBe(outcome);
  });
  expect(canContinueNeed({ need: "repair", issueDescription: "   " })).toBe(false);
});

test("Step 2 sends purchases, new-tire changeovers, and guidance to manual entry only", () => {
  const cases = [
    [{ need: "buy_2" }, 3, "vehicle_tire_size"],
    [{ need: "buy_4" }, 3, "vehicle_tire_size"],
    [{ need: "changeover", winterNeedsNewTires: true }, 3, "vehicle_tire_size"],
    [{ need: "unsure" }, 3, "guidance_needed"],
    [{ need: "changeover", winterNeedsNewTires: false }, 2, "changeover_request"],
    [{ need: "repair", issueDescription: "Slow leak" }, 2, "repair_inspection"],
  ];

  for (const [selection, step, outcome] of cases) {
    const result = wizardReducer(
      { ...INITIAL_WIZARD_STATE, step: 2, citySlug: "ottawa", ...selection },
      { type: "continue-need" },
    );
    expect(result).toMatchObject({ step, outcome });
  }
});

test("tire-size normalization accepts common sidewall formats and rejects malformed values", () => {
  expect(normalizeTireSize(" 205 / 55 r16 ")).toBe("205/55R16");
  expect(normalizeTireSize("LT 245/75 ZR 16 120/116Q")).toBe("LT245/75ZR16120/116Q");
  expect(normalizeTireSize("LT 31 x 10.50 R 15")).toBe("LT31X10.50R15");
  expect(normalizeTireSize("7.50-16")).toBe("7.50-16");
  expect(normalizeTireSize("205/55R")).toBe("");
  expect(normalizeTireSize(null)).toBe("");
});

test("9. Back navigation keeps the user's selections", async () => {
  await renderPage();
  await setValue('[data-testid="city-select"]', "ottawa");
  await setValue('[data-testid="postal-code-input"]', "K1A 0B1");
  await setValue('[data-testid="travel-radius-select"]', "25");
  await click('[data-testid="continue-location"]');
  await click('[data-testid="need-option-buy_4"] input');
  await click('[data-testid="wizard-back"]');

  expect(container.querySelector('[data-testid="city-select"]').value).toBe("ottawa");
  expect(container.querySelector('[data-testid="postal-code-input"]').value).toBe("K1A 0B1");
  expect(container.querySelector('[data-testid="travel-radius-select"]').value).toBe("25");
  await click('[data-testid="continue-location"]');
  expect(container.querySelector('[data-testid="need-option-buy_4"] input').checked).toBe(true);
});

test("10. The progress indicator changes from step 1 to step 2", async () => {
  await renderPage();
  expect(container.querySelector('[data-testid="wizard-progress-label"]').textContent).toBe("Step 1 of 6");
  await goToNeedStep();
  expect(container.querySelector('[data-testid="wizard-progress-label"]').textContent).toBe("Step 2 of 6");
  expect(container.querySelector('[role="progressbar"]').getAttribute("aria-valuenow")).toBe("2");
});

test("11. Partial progress is saved in local storage", async () => {
  await renderPage();
  await setValue('[data-testid="city-select"]', "hamilton");
  await setValue('[data-testid="postal-code-input"]', "L8P 1A1");
  await setValue('[data-testid="travel-radius-select"]', "50");
  await click('[data-testid="continue-location"]');

  const saved = readWizardProgress();
  expect(window.localStorage.getItem(WIZARD_STORAGE_KEY)).not.toBeNull();
  expect(saved).toMatchObject({
    step: 2,
    citySlug: "hamilton",
    postalCode: "L8P 1A1",
    radius: "50",
  });
});

test("12. Mobile-first markup: single column, full-width primary action, and no fixed widths", async () => {
  // jsdom has no layout engine, so this test covers markup only. Real viewport behaviour
  // (no horizontal scroll at 390px, tap-target sizes, full-width action on mobile and
  // auto-width on desktop) is measured in a real browser by tests/e2e/checkpoint2_browser.py.
  await renderPage();
  const action = container.querySelector('[data-testid="continue-location"]');
  expect(action.className).toContain("w-full");
  expect(action.className).toContain("sm:w-auto");
  container.querySelectorAll("select, input, textarea").forEach((field) => {
    // `t4t-input` is the shared field class and carries `w-full` and `min-h-[52px]` itself, so a
    // field meets the same rule without repeating the utilities in its own className.
    const shared = field.className.includes("t4t-input");
    if (!shared) {
      expect(field.className).toContain("w-full");
      expect(field.className).toContain("min-h-12");
    }
  });
  expect(container.innerHTML).not.toMatch(/(^|[\s"])w-\[\d+px\]/);
  // No more than six fields or choices on the screen.
  expect(container.querySelectorAll("select, input, textarea").length).toBeLessThanOrEqual(6);
});

test("13. Saved progress is restored after a refresh", async () => {
  await renderPage();
  await setValue('[data-testid="city-select"]', "toronto");
  await setValue('[data-testid="postal-code-input"]', "M5V 2T6");
  await click('[data-testid="continue-location"]');
  await click('[data-testid="need-option-buy_2"] input');
  await act(async () => root.unmount());

  root = createRoot(container);
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={["/tire-match"]}>
        <TireMatchPage />
      </MemoryRouter>,
    );
  });

  expect(container.querySelector('[data-testid="wizard-progress-label"]').textContent).toBe("Step 2 of 6");
  expect(container.querySelector('[data-testid="need-option-buy_2"] input').checked).toBe(true);
  expect(readWizardProgress().postalCode).toBe("M5V 2T6");
});

test("14. No customer contact information fields are present", async () => {
  await renderPage();
  expect(container.querySelector('input[type="email"], input[type="tel"], input[name*="email"], input[name*="phone"]')).toBeNull();
});

test("15. No lead is created: no request reaches a lead endpoint and no lead record is stored", async () => {
  window.history.replaceState({}, "", "/tire-match?city=ottawa&utm_source=first");
  captureAttribution();
  const { requests, restore } = await renderWithRealClient("/tire-match?city=ottawa&utm_source=first");
  try {
    await completeBothSteps();

    // Nothing the real API client sent goes anywhere near a lead, request, quote or registration.
    expect(requests.length).toBeGreaterThan(0);
    requests.forEach((request) => {
      expect(request.url).not.toMatch(/lead|request|quote|interest|register|submit|contact/i);
    });
    // The API client exposes no function that could create one.
    const api = jest.requireActual("@/lib/api");
    expect(Object.keys(api).sort()).toEqual(["fetchArchitecture", "fetchHealth", "fetchLocations", "fetchPublicConfig"]);
    // Browser storage holds only attribution, the selected city and wizard progress.
    const keys = Object.keys(window.localStorage).sort();
    expect(keys).toEqual(["t4t.attribution.v1", "t4t.selected_city.v1", WIZARD_STORAGE_KEY].sort());
    expect(JSON.stringify(window.localStorage)).not.toMatch(/lead_id|idempotency|first_name|phone|email/i);
    expect(container.querySelector('[data-testid="vehicle-step"]')).not.toBeNull();
    // The old promise is gone on purpose: step 6 now does send a request, so the note names the step.
    expect(container.querySelector('[data-testid="privacy-note"]').textContent).toContain("on the last step");
  } finally {
    restore();
  }
});

test("16. No server write: the real HTTP client issues only the two read-only GET requests", async () => {
  const { requests, fetchSpy, beaconSpy, xhrSpy, restore } = await renderWithRealClient("/tire-match");
  try {
    await completeBothSteps();
    await click('[data-testid="wizard-back"]'); // Step 3 to Step 2.
    await click('[data-testid="wizard-back"]');
    await setValue('[data-testid="city-select"]', "toronto");
    await click('[data-testid="continue-location"]');

    // Every request made through axios, the client the app really uses.
    expect(requests.map((request) => `${request.method} ${request.url}`).sort()).toEqual([
      "GET /api/public/config",
      "GET /api/public/locations",
    ]);
    requests.forEach((request) => expect(request.hasBody).toBe(false));
    // And nothing went around axios.
    expect(fetchSpy).not.toHaveBeenCalled();
    expect(beaconSpy).not.toHaveBeenCalled();
    expect(xhrSpy).not.toHaveBeenCalled();
  } finally {
    restore();
  }
});

test("17. Changing the selected city does not change original attribution", async () => {
  window.history.replaceState({}, "", "/tire-match?city=ottawa&utm_source=first");
  clearAttribution();
  captureAttribution();
  const original = getAttribution();

  await renderPage("/tire-match?city=ottawa&utm_source=first");
  await setValue('[data-testid="city-select"]', "toronto");
  setSelectedCity("toronto");

  expect(getAttribution()).toEqual(original);
  expect(getAttribution().city).toBe("ottawa");
  // The selected city lives under its own key, apart from the original landing city.
  expect(getSelectedCity()).toBe("toronto");
});

test("18. Original attribution remains locked for later touches within 30 days", () => {
  const loadFreshAttribution = () => {
    let module;
    jest.isolateModules(() => {
      module = require("@/lib/attribution");
    });
    return module;
  };

  window.history.replaceState({}, "", "/tire-match?city=ottawa&utm_source=first");
  const firstVisit = loadFreshAttribution();
  firstVisit.clearAttribution();
  firstVisit.captureAttribution();

  window.history.replaceState({}, "", "/tire-match?city=toronto&utm_source=second");
  const laterVisit = loadFreshAttribution();
  laterVisit.captureAttribution();

  expect(laterVisit.getAttribution().city).toBe("ottawa");
  expect(laterVisit.getAttribution().utm_source).toBe("first");
  expect(laterVisit.getAttributionRecord().last_touch.utm_source).toBe("second");
});

test("Driver-facing wording contains no internal development language", async () => {
  await renderPage();
  await goToNeedStep();
  for (const need of ["buy_2", "unsure"]) {
    await click(`[data-testid="need-option-${need}"] input`);
    await click('[data-testid="continue-need"]');
    expect(container.querySelector('[data-testid="wizard-progress-label"]').textContent).toBe("Step 3 of 6");
    expect(container.textContent).toContain("What tire size do you need?");
    expect(container.textContent).not.toMatch(/checkpoint|not implemented|todo|not built|are built|outside/i);
    await click('[data-testid="wizard-back"]');
  }
  Object.values(outcomeCopy).forEach((copy) => {
    expect(copy).not.toMatch(/checkpoint|not implemented|todo|built|outside/i);
  });
});

test("manual tire size can be corrected, normalized, saved and edited without vehicle details", async () => {
  await renderPage();
  await goToNeedStep();
  await click('[data-testid="need-option-buy_2"] input');
  await click('[data-testid="continue-need"]');
  await setValue("#wizard-tire-size", "205");
  await click('[data-testid="vehicle-step"] button[type="submit"]');
  expect(container.querySelector('[role="alert"]').textContent).toContain("Enter the full tire size");
  expect(document.activeElement.id).toBe("wizard-tire-size");
  await setValue("#wizard-tire-size", " 205 / 55 r16 ");
  await click('[data-testid="vehicle-step"] button[type="submit"]');
  expect(readWizardProgress().vehicle).toMatchObject({ tireSize: "205/55R16", tireType: "any", saved: true });
  expect(container.querySelector('[data-testid="preferences-step"]')).not.toBeNull();
  await click('[data-testid="wizard-back"]');
  await click('[data-testid="vehicle-saved"] button');
  await setValue("#wizard-tire-size", "225/65R17");
  await click('[data-testid="vehicle-step"] button[type="submit"]');
  expect(readWizardProgress().vehicle).toMatchObject({ tireSize: "225/65R17", saved: true });
});

test("a tire size typed with the wrong spacing or separators is filled in rather than rejected", async () => {
  await renderPage();
  await goToNeedStep();
  await click('[data-testid="need-option-buy_2"] input');
  await click('[data-testid="continue-need"]');
  await setValue("#wizard-tire-size", "225 65 17");
  // Moving on to the next field is what fills it in; Enter takes the same path through submit().
  await act(async () => {
    container.querySelector("#wizard-tire-size").dispatchEvent(new FocusEvent("focusout", { bubbles: true }));
  });
  expect(container.querySelector("#wizard-tire-size").value).toBe("225/65R17");
  expect(container.querySelector('[data-testid="tire-size-repair"]').textContent).toContain("225 65 17");
  expect(container.querySelector("#wizard-size-error")).toBeNull();
  await click('[data-testid="vehicle-step"] button[type="submit"]');
  expect(readWizardProgress().vehicle).toMatchObject({ tireSize: "225/65R17", saved: true });
  expect(container.querySelector('[data-testid="vehicle-saved"]').textContent).toContain("225/65R17");
});

test("a size that cannot be read is still refused, and nothing is invented for it", async () => {
  await renderPage();
  await goToNeedStep();
  await click('[data-testid="need-option-buy_2"] input');
  await click('[data-testid="continue-need"]');
  await setValue("#wizard-tire-size", "225 65");
  await click('[data-testid="vehicle-step"] button[type="submit"]');
  expect(container.querySelector('[role="alert"]').textContent).toContain("Enter the full tire size");
  expect(container.querySelector("#wizard-tire-size").value).toBe("225 65");
  expect(readWizardProgress().vehicle).toMatchObject({ tireSize: "225 65", saved: false });
});

test("the step asks for a tire size and type, with vehicle details optional and folded away", async () => {
  await renderPage();
  await goToNeedStep();
  await click('[data-testid="need-option-buy_2"] input');
  await click('[data-testid="continue-need"]');
  const step = container.querySelector('[data-testid="vehicle-step"]');
  // The current-condition field stays gone, as asked for when the step was last trimmed.
  expect(step.querySelector("#wizard-tire-condition")).toBeNull();
  expect(step.querySelector('[data-testid="condition-new"]')).toBeNull();
  // Vehicle details are offered for the shop's sake, but folded away: nothing is asked until opened,
  // and the step still saves without any of them.
  expect(step.querySelector('[data-testid="vehicle-details-optional"]')).not.toBeNull();
  expect(step.querySelector('[data-testid="vehicle-fields-grid"]')).toBeNull();
  await click('[data-testid="vehicle-fields-toggle"]');
  expect(step.querySelector('[data-testid="vehicle-fields-grid"]')).not.toBeNull();
  const typeSelect = step.querySelector("#wizard-tire-type");
  expect([...typeSelect.options].map((option) => option.textContent)).toEqual([
    "No preference", "Winter", "All-season", "Summer", "Performance",
  ]);
  expect(typeSelect.value).toBe("any");
});

test("used tires are a single optional opt-in check box, with no redundant New box", async () => {
  await renderPage();
  await goToNeedStep();
  await click('[data-testid="need-option-buy_2"] input');
  await click('[data-testid="continue-need"]');
  expect(container.querySelector('[data-testid="condition-new"]')).toBeNull();
  const usedBox = container.querySelector('[data-testid="condition-used"]');
  expect(usedBox).not.toBeNull();
  expect(usedBox.checked).toBe(false);
  await click('[data-testid="condition-used"]');
  expect(readWizardProgress().vehicle.conditions).toEqual(["used"]);
  await click('[data-testid="condition-used"]');
  expect(readWizardProgress().vehicle.conditions).toEqual([]);
});

test("changing to repair does not allow saved tire details to bypass its approved path", async () => {
  await renderPage();
  await goToNeedStep();
  await click('[data-testid="need-option-buy_4"] input');
  await click('[data-testid="continue-need"]');
  await setValue("#wizard-tire-size", "225/65R17");
  await click('[data-testid="wizard-back"]');
  await click('[data-testid="need-option-repair"] input');
  await setValue('[data-testid="issue-description"]', "Slow leak");
  await click('[data-testid="continue-need"]');
  expect(container.querySelector('[data-testid="next-step-notice"]').dataset.outcome).toBe("repair_inspection");
  expect(container.querySelector('[data-testid="vehicle-step"]')).toBeNull();
  expect(readWizardProgress().vehicle.tireSize).toBe("225/65R17");
});

// ---- Checkpoint 4: preferences step, and its handoff to Checkpoint 6 results ----

const goToVehicleStep = async () => {
  await renderPage();
  await goToNeedStep();
  await click('[data-testid="need-option-buy_4"] input');
  await click('[data-testid="continue-need"]');
};

const goToPreferencesStep = async () => {
  await goToVehicleStep();
  await setValue("#wizard-tire-size", "205/55R16");
  await click('[data-testid="vehicle-step"] button[type="submit"]');
};

test("19. Saved tire size hands off to the preferences step, and all three answers are required", async () => {
  await goToPreferencesStep();
  expect(container.querySelector('[data-testid="preferences-step"]')).not.toBeNull();
  expect(container.querySelector('[data-testid="wizard-progress-label"]').textContent).toBe("Step 4 of 6");

  const next = container.querySelector('[data-testid="continue-preferences"]');
  expect(next.disabled).toBe(true);

  await click('[data-testid="priority-lowest_price"] input');
  expect(next.disabled).toBe(true);
  await click('[data-testid="budget-600_800"] input');
  expect(next.disabled).toBe(true);
  await click('[data-testid="urgency-this_week"] input');
  expect(next.disabled).toBe(false);
});

test("20. Preferences survive a refresh and back navigation keeps every answer", async () => {
  await goToPreferencesStep();
  await click('[data-testid="priority-best_value"] input');
  await click('[data-testid="budget-under_400"] input');
  await click('[data-testid="urgency-flexible"] input');

  expect(readWizardProgress().preferences).toEqual({
    priority: "best_value", budget: "under_400", urgency: "flexible",
  });

  await click('[data-testid="wizard-back"]');
  expect(container.querySelector('[data-testid="vehicle-step"]')).not.toBeNull();
  await click('[data-testid="continue-vehicle"]');
  expect(container.querySelector('[data-testid="priority-best_value"] input').checked).toBe(true);
});

test("21. Step 5 asks the matcher with the driver's size, need, budget cap and tire type", async () => {
  const get = jest.spyOn(axios, "get").mockResolvedValue({
    data: {
      offers: [{
        id: "o1", package_type: "set_of_4", package_label: "Set of 4", brand: "Goodyear",
        brand_tier: "well_known", condition: "new", tire_size: "205/55R16", price_all_in_cents: 57000,
        currency: "CAD", includes: ["4 tires", "Mounting", "Balancing", "Disposal", "Taxes"],
        shop_name: "ABC Auto", city_name: "Ottawa", availability_note: "Same-day", valid_until: "2027-04-08",
      }],
    },
  });
  await goToPreferencesStep();
  await click('[data-testid="priority-lowest_price"] input');
  await click('[data-testid="budget-600_800"] input');
  await click('[data-testid="urgency-today"] input');
  await click('[data-testid="continue-preferences"]');

  expect(container.querySelector('[data-testid="wizard-progress-label"]').textContent).toBe("Step 5 of 6");
  expect(get).toHaveBeenCalledWith("/api/public/offers", expect.objectContaining({
    params: { city: "ottawa", need: "buy_4_tires", size: "205/55R16", condition: "new", max_price: 800 },
  }));
  expect(container.querySelector('[data-testid="offer-card"]').textContent).toContain("$570");
  expect(container.querySelector('[data-testid="offer-card"]').textContent).toContain("ABC Auto");
  // Checkpoint 7 added the request action, but showing offers still sends nothing.
  expect(container.querySelector('[data-testid="offer-card"] [data-testid="offer-request"]')).not.toBeNull();
  expect(get).toHaveBeenCalledTimes(1);
  get.mockRestore();
});

test("22. A driver who does not know the tire type sends no tire_type filter, and no match shows the no-match state", async () => {
  const get = jest.spyOn(axios, "get").mockResolvedValue({ data: { offers: [] } });
  await goToPreferencesStep();
  await click('[data-testid="priority-lowest_price"] input');
  await click('[data-testid="budget-not_sure"] input');
  await click('[data-testid="urgency-flexible"] input');
  await click('[data-testid="continue-preferences"]');

  const params = get.mock.calls[0][1].params;
  expect(params).not.toHaveProperty("tire_type");
  expect(params).not.toHaveProperty("max_price"); // "Not sure" sends no cap
  expect(container.querySelector('[data-testid="results-empty"]').textContent).toContain("No exact match for 205/55R16");
  get.mockRestore();
});

test("23. Preferences cannot be reached without a saved tire size, and the step-5 back action returns to step 4", () => {
  const state = { ...INITIAL_WIZARD_STATE, step: 3, citySlug: "ottawa", need: "buy_4", outcome: "vehicle_tire_size" };
  expect(wizardReducer(state, { type: "continue-vehicle" }).step).toBe(3);

  const saved = wizardReducer({ ...state, vehicle: { ...state.vehicle, tireSize: "205/55R16", saved: true } },
    { type: "continue-vehicle" });
  expect(saved.step).toBe(4);

  const complete = { ...saved, preferences: { priority: "lowest_price", budget: "under_400", urgency: "today" } };
  expect(wizardReducer(complete, { type: "continue-preferences" }).step).toBe(5);
  expect(wizardReducer({ ...complete, step: 5 }, { type: "back" }).step).toBe(4);
  expect(maxPriceCentsFor("under_400")).toBe(40000);
  expect(maxPriceCentsFor("over_1000")).toBeNull();
  expect(canContinuePreferences(complete)).toBe(true);
  expect(canContinuePreferences({ ...complete, preferences: { priority: "lowest_price", budget: "", urgency: "today" } })).toBe(false);
});

// ---- Checkpoint 7: choose an offer, request it, and never send it twice ----

const OFFER = {
  id: "o1", package_type: "set_of_4", package_label: "Set of 4", brand: "Goodyear",
  brand_tier: "well_known", condition: "new", tire_size: "205/55R16", price_all_in_cents: 57000,
  currency: "CAD", includes: ["4 tires", "Mounting", "Balancing", "Disposal", "Taxes"],
  shop_name: "ABC Auto", shop_slug: "abc-auto", city_name: "Ottawa",
  availability_note: "Same-day", valid_until: "2027-04-08",
};

const goToResults = async (entry = "/tire-match") => {
  const get = jest.spyOn(axios, "get").mockResolvedValue({ data: { offers: [OFFER] } });
  await renderPage(entry);
  await goToNeedStep();
  await click('[data-testid="need-option-buy_4"] input');
  await click('[data-testid="continue-need"]');
  await setValue("#wizard-tire-size", "205/55R16");
  await click('[data-testid="vehicle-step"] button[type="submit"]');
  await click('[data-testid="priority-lowest_price"] input');
  await click('[data-testid="budget-600_800"] input');
  await click('[data-testid="urgency-this_week"] input');
  await click('[data-testid="continue-preferences"]');
  get.mockRestore();
};

// Email is the one required detail. Name, phone and the channel are all optional.
const fillContact = async ({ email = "dana@example.com", phone = "", name = "", method = "", consent = true } = {}) => {
  await setValue('[data-testid="contact-email"]', email);
  if (phone) await setValue('[data-testid="contact-phone"]', phone);
  if (name) await setValue('[data-testid="contact-first-name"]', name);
  if (method) await click(`[data-testid="contact-method-${method}"] input`);
  if (consent) await click('[data-testid="contact-consent"]');
};

test("23. Requesting one offer opens the request step with that offer frozen in", async () => {
  await goToResults();
  await click('[data-testid="offer-request"]');

  expect(container.querySelector('[data-testid="wizard-progress-label"]').textContent).toBe("Step 6 of 6");
  expect(container.querySelector('[data-testid="contact-step"]')).not.toBeNull();
  expect(container.querySelector('[data-testid="request-summary-offer"]').textContent).toContain("$570 all-in");
  const nextSteps = container.querySelector('[data-testid="after-submit-mobile"]');
  const recap = container.querySelector('[data-testid="request-submit-recap"]');
  const submit = container.querySelector('[data-testid="submit-request"]');
  expect(nextSteps.textContent).toContain("Nothing is booked until you approve");
  expect(recap.textContent).toContain("$570 all-in, subject to confirmation");
  expect(recap.textContent).toContain("4 tires");
  expect(nextSteps.compareDocumentPosition(submit) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  expect(recap.compareDocumentPosition(submit) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  expect(readWizardProgress().step).toBe(5);
  expect(JSON.stringify(window.localStorage)).not.toMatch(/first_name|contact|selectedOffer/i);
});

test("23b. The tire count is on the request summary and again on the confirmation", async () => {
  const post = jest.spyOn(axios, "post").mockResolvedValue({
    data: {
      lead: { reference: "AB12CD34", status: "new" },
      duplicate: false,
      confirmation: {
        first_name: "Dana", city: "Ottawa", contact_method: "email", reference: "AB12CD34",
        message: "Thanks, Dana.",
      },
    },
  });
  await goToResults();
  await click('[data-testid="offer-request"]');

  // Before sending: the count is in words the driver can check against what they meant to buy.
  const summary = container.querySelector('[data-testid="request-summary-tires"]').textContent;
  expect(summary).toContain("Tires: 4, a set of four");
  expect(summary).toContain("covers all 4");

  await fillContact({ name: "Dana" });
  await click('[data-testid="submit-request"]');

  // After sending: the same number comes back on the receipt, so the answer and the ask agree.
  expect(container.querySelector('[data-testid="receipt-tires"]').textContent).toBe("4, a set of four");
  post.mockRestore();
});

test("24. The request step asks for nothing until requested and refuses an incomplete form", async () => {
  await goToResults();
  await click('[data-testid="results-request-options"]');

  expect(container.querySelector('[data-testid="request-summary-open"]')).not.toBeNull();
  expect(container.querySelector('[data-testid="request-submit-recap"]')).toBeNull();
  const submit = container.querySelector('[data-testid="submit-request"]');
  expect(submit.disabled).toBe(true);
  // No error is thrown at the driver before they type.
  expect(container.querySelectorAll('[data-testid="contact-error"]').length).toBe(0);

  await setValue('[data-testid="contact-email"]', "dana@example.com");
  await setValue('[data-testid="contact-phone"]', "555-0142");
  expect(container.querySelector('[data-testid="contact-error"]').textContent).toContain("does not look complete");
  expect(container.querySelector('[data-testid="submit-request"]').disabled).toBe(true);

  await setValue('[data-testid="contact-phone"]', "613-555-0142");
  expect(container.querySelector('[data-testid="submit-request"]').disabled).toBe(true); // consent still missing
  await click('[data-testid="contact-consent"]');
  expect(container.querySelector('[data-testid="submit-request"]').disabled).toBe(false);
});

test("25. Sending posts one lead with attribution, consent and a stable idempotency key", async () => {
  window.history.replaceState({}, "", "/tire-match?city=ottawa&utm_source=google&utm_campaign=spring");
  captureAttribution();
  const post = jest.spyOn(axios, "post").mockResolvedValue({
    data: {
      lead: { reference: "AB12CD34", status: "new" },
      duplicate: false,
      confirmation: {
        first_name: "Dana",
        city: "Ottawa",
        contact_method: "text",
        reference: "AB12CD34",
        message: "Thanks, Dana. Your Tire Match request has been received.\n\nWe'll text you shortly with available all-in installed options.",
      },
    },
  });
  await goToResults("/tire-match?city=ottawa&utm_source=google&utm_campaign=spring");
  await click('[data-testid="offer-request"]');
  await fillContact({ name: "Dana", phone: "613-555-0142", method: "text" });
  await click('[data-testid="submit-request"]');

  expect(post).toHaveBeenCalledTimes(1);
  const [url, payload] = post.mock.calls[0];
  expect(url).toBe("/api/public/leads");
  expect(payload).toEqual(expect.objectContaining({
    city: "ottawa",
    need: "buy_4",
    selected_offer_id: "o1",
    idempotency_key: expect.stringMatching(/^[A-Za-z0-9._:-]{8,64}$/),
  }));
  expect(payload.contact).toEqual(expect.objectContaining({
    first_name: "Dana",
    phone: "+16135550142",
    email: "dana@example.com",
    preferred_contact_method: "text",
    consent: true,
  }));
  expect(payload.attribution).toEqual(expect.objectContaining({ utm_source: "google", utm_campaign: "spring" }));

  expect(container.querySelector('[data-testid="request-sent"]')).not.toBeNull();
  expect(container.querySelector('[data-testid="request-receipt"]').textContent).toContain("AB12CD34");
  expect(container.querySelector('[data-testid="request-sent-message"]').textContent).toContain("Thanks, Dana.");
  // The request is sent: nothing about it stays behind in the browser.
  expect(window.localStorage.getItem(WIZARD_STORAGE_KEY)).toBeNull();
  expect(JSON.stringify(window.localStorage)).not.toMatch(/Dana|6135550142|dana@example/);
  post.mockRestore();
});

test.each([
  ["a different source takes no earlier campaign", "&source=facebook", "facebook", null],
  ["a different source takes its own campaign", "&source=facebook&campaign=fb-dec", "facebook", "fb-dec"],
  ["the same source keeps the first campaign", "&source=Kijiji", "Kijiji", "kj-nov"],
])("25c. %s", async (_name, query, source, campaign) => {
  window.history.replaceState({}, "", "/tire-match?city=ottawa&source=kijiji&campaign=kj-nov");
  captureAttribution();
  const post = jest.spyOn(axios, "post").mockResolvedValue({
    data: { lead: { reference: "AB12CD34", status: "new" }, duplicate: false, confirmation: {} },
  });
  await goToResults(`/tire-match?city=ottawa${query}`);
  await click('[data-testid="offer-request"]');
  await fillContact({ name: "Dana", phone: "613-555-0142", method: "text" });
  await click('[data-testid="submit-request"]');
  const { attribution } = post.mock.calls[0][1];
  expect(attribution.source).toBe(source);
  expect(attribution.campaign ?? null).toBe(campaign);
  post.mockRestore();
});

test("25b. Email alone is enough: name, phone and channel are all optional", async () => {
  const post = jest.spyOn(axios, "post").mockResolvedValue({
    data: {
      lead: { reference: "EF34GH56", status: "new" },
      duplicate: false,
      confirmation: {
        first_name: null, city: "Ottawa", contact_method: "email", reference: "EF34GH56",
        message: "Your Tire Match request has been received.\n\nWe'll email you shortly with available all-in installed options.",
      },
    },
  });
  await goToResults();
  await click('[data-testid="offer-request"]');
  await fillContact({ email: "dana@example.com" });
  await click('[data-testid="submit-request"]');

  const [, payload] = post.mock.calls[0];
  expect(payload.contact).toEqual({
    first_name: null,
    phone: null,
    email: "dana@example.com",
    preferred_contact_method: "email",
    consent: true,
    // The marketing box starts unticked, so the lead carries an explicit no rather than nothing.
    marketing_opt_in: false,
    notes: null,
  });
  expect(container.querySelector('[data-testid="request-receipt"]').textContent).toContain("Email");
  post.mockRestore();
});

test("25c. Choosing text without a number points at the phone field instead of blocking silently", async () => {
  await goToResults();
  await click('[data-testid="offer-request"]');
  await setValue('[data-testid="contact-email"]', "dana@example.com");
  await click('[data-testid="contact-method-text"] input');

  expect(container.querySelector('[data-testid="contact-error"]').textContent).toContain("mobile number");
  expect(container.querySelector('[data-testid="submit-request"]').disabled).toBe(true);

  await setValue('[data-testid="contact-phone"]', "613-555-0142");
  await click('[data-testid="contact-consent"]');
  expect(container.querySelector('[data-testid="submit-request"]').disabled).toBe(false);
});

test("26. A failed send keeps the driver's answers and retries with the same key, so no duplicate lead", async () => {
  const post = jest.spyOn(axios, "post")
    .mockRejectedValueOnce(new Error("network"))
    .mockResolvedValueOnce({
      data: {
        lead: { reference: "AB12CD34", status: "new" }, duplicate: true,
        confirmation: { first_name: "Dana", city: "Ottawa", contact_method: "text", reference: "AB12CD34", message: "Thanks, Dana." },
      },
    });
  await goToResults();
  await click('[data-testid="offer-request"]');
  await fillContact({ name: "Dana", phone: "613-555-0142", method: "text" });
  await click('[data-testid="submit-request"]');

  expect(container.querySelector('[data-testid="contact-submit-error"]')).not.toBeNull();
  expect(container.querySelector('[data-testid="contact-first-name"]').value).toBe("Dana");
  expect(container.querySelector('[data-testid="contact-consent"]').checked).toBe(true);

  await click('[data-testid="submit-request"]');
  expect(post).toHaveBeenCalledTimes(2);
  const firstKey = post.mock.calls[0][1].idempotency_key;
  const secondKey = post.mock.calls[1][1].idempotency_key;
  expect(secondKey).toBe(firstKey);
  expect(container.querySelector('[data-testid="request-sent"]')).not.toBeNull();
  post.mockRestore();
});

test("27. A rejected submission shows the field message the server sent, not a generic failure", async () => {
  const post = jest.spyOn(axios, "post").mockRejectedValue({
    response: { status: 422, data: { detail: { problems: [{ field: "contact.phone", message: "Enter a real mobile number." }] } } },
  });
  await goToResults();
  await click('[data-testid="offer-request"]');
  await fillContact();
  await click('[data-testid="submit-request"]');

  expect(container.querySelector('[data-testid="contact-error"]').textContent).toContain("Enter a real mobile number.");
  expect(container.querySelector('[data-testid="contact-submit-error"]')).toBeNull();
  expect(container.querySelector('[data-testid="contact-step"]')).not.toBeNull();
  post.mockRestore();
});

test("28. Reloading after a sent request starts a fresh wizard and sends nothing twice", async () => {
  window.localStorage.setItem(WIZARD_STORAGE_KEY, JSON.stringify({ step: 5, citySlug: "ottawa", contact: { firstName: "Dana" } }));
  await renderPage();
  expect(container.querySelector('[data-testid="location-step"]')).not.toBeNull();
  expect(container.querySelector('[data-testid="contact-step"]')).toBeNull();
});

test("23b. The request step names who answers and how fast, before the driver types", async () => {
  await goToResults();
  await click('[data-testid="offer-request"]');
  const promise = container.querySelector('[data-testid="contact-desk-promise"]');
  expect(promise).not.toBeNull();
  expect(promise.textContent).toContain("answers these personally");
  expect(promise.textContent).toContain("within the hour");
  // It promises our reply, never the shop's stock or a slot.
  expect(promise.textContent.toLowerCase()).not.toMatch(/confirmed|reserved|in stock|booked/);
});

test("Step 3 makes clear the driver must type the size in the box to continue, even after using the finder", async () => {
  await goToVehicleStep();
  const entry = container.querySelector('[data-testid="tire-size-entry-box"]');
  expect(entry).not.toBeNull();
  expect(container.querySelector('[data-testid="size-ready-badge"]').textContent).toContain("Required to continue");
  expect(container.querySelector('[data-testid="size-still-required"]').textContent).toContain("Type your size here to see local prices");

  // The guidance the input points at has to exist, or a screen reader is told nothing.
  const sizeInput = container.querySelector("#wizard-tire-size");
  const describedBy = (sizeInput.getAttribute("aria-describedby") || "").split(/\s+/).filter(Boolean);
  expect(describedBy.length).toBeGreaterThan(0);
  describedBy.forEach((id) => {
    expect(container.querySelector(`#${id}`)).not.toBeNull();
  });
  expect(container.querySelector("#size-still-required").textContent).toContain("Type your size here to see local prices");

  // Pressing the jump control in the finder focuses the required input directly.
  await click('[data-testid="tire-size-lookup-jump"]');
  expect(document.activeElement.id).toBe("wizard-tire-size");

  // Submitting empty points back at the finder and the box.
  await click('[data-testid="vehicle-step"] button[type="submit"]');
  expect(container.querySelector('[role="alert"]').textContent).toContain("Enter the full tire size");
  expect(container.querySelector('[role="alert"]').textContent).toContain("finder above");

  // Typing a valid size switches the badge to Ready to save.
  await setValue("#wizard-tire-size", "225/65R17");
  expect(container.querySelector('[data-testid="size-ready-badge"]').textContent).toContain("Ready to save");
});

test("21b. Ticking Include used tires omits the condition filter so both new and used offers match", async () => {
  const get = jest.spyOn(axios, "get").mockResolvedValue({ data: { offers: [OFFER] } });
  await goToVehicleStep();
  await click('[data-testid="condition-used"]');
  await setValue("#wizard-tire-size", "205/55R16");
  await click('[data-testid="vehicle-step"] button[type="submit"]');
  await click('[data-testid="priority-lowest_price"] input');
  await click('[data-testid="budget-600_800"] input');
  await click('[data-testid="urgency-today"] input');
  await click('[data-testid="continue-preferences"]');

  const params = get.mock.calls[0][1].params;
  expect(params).not.toHaveProperty("condition");
  get.mockRestore();
});

test("blank contact details default to email rather than text with no phone", () => {
  const { effectiveContactMethod } = require("@/lib/contact");
  expect(effectiveContactMethod({})).toBe("email");
  expect(effectiveContactMethod({ phone: "9055550199" })).toBe("text");
  expect(effectiveContactMethod({ email: "driver@example.com", phone: "9055550199" })).toBe("email");
  expect(effectiveContactMethod({ method: "call", phone: "9055550199" })).toBe("call");
});
