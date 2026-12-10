// AG-0115: a driver who starts from a city page is not asked "Which city are you in?" again, and the
// staging review bar is drawn only for a signed-in desk tab.
import { INITIAL_WIZARD_STATE, wizardReducer } from "@/lib/tireMatchWizard";
import { hasDeskSession } from "@/lib/deskPresence";
import { ADMIN_SESSION_KEY } from "@/lib/adminSession";

describe("the city from a city page", () => {
  test("a URL city on the first step moves straight to the need step", () => {
    const next = wizardReducer({ ...INITIAL_WIZARD_STATE, step: 1 }, { type: "hydrate-city", value: "hamilton", fromUrl: true });
    expect(next.citySlug).toBe("hamilton");
    expect(next.step).toBe(2);
  });

  test("a city from saved progress alone does not skip anything", () => {
    const next = wizardReducer({ ...INITIAL_WIZARD_STATE, step: 1 }, { type: "hydrate-city", value: "hamilton" });
    expect(next.step).toBe(1);
  });

  test("a URL city that replaces a different saved city still returns to the city step", () => {
    const next = wizardReducer(
      { ...INITIAL_WIZARD_STATE, step: 3 },
      { type: "hydrate-city", value: "toronto", fromUrl: true, returnToLocation: true },
    );
    expect(next.step).toBe(1);
  });
});

describe("the review bar is for the desk", () => {
  afterEach(() => window.sessionStorage.clear());

  test("no desk session, no review tools", () => {
    expect(hasDeskSession()).toBe(false);
  });

  test("a signed-in desk tab gets them", () => {
    window.sessionStorage.setItem(ADMIN_SESSION_KEY, JSON.stringify({ token: "t", name: "Sam" }));
    expect(hasDeskSession()).toBe(true);
  });
});
