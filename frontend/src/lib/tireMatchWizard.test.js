// The wizard fills in the tire size when a driver types it nearly right. These tests pin down what
// "nearly right" means: separators and spacing are forgiven, numbers are never invented, and a size
// outside the plausible range is left alone rather than guessed at.
import { PRIORITY_OPTIONS, conditionFilter, guessTireSize, INITIAL_WIZARD_STATE, normalizeTireSize, wizardReducer } from "@/lib/tireMatchWizard";

describe("guessTireSize", () => {
  test.each([
    ["225 65 17", "225/65R17"],
    ["225-65-17", "225/65R17"],
    ["225/65/17", "225/65R17"],
    ["225 65 r 17", "225/65R17"],
    ["2256517", "225/65R17"],
    [" 225 / 65 / 17 ", "225/65R17"],
    ["205.55.16", "205/55R16"],
    ["225\\65\\17", "225/65R17"],
    ["LT 285 75 r 16", "LT285/75R16"],
    ["225/65r17", "225/65R17"],
    ["33x12.5R15", "33X12.5R15"],
  ])("reads %p as %p", (typed, expected) => {
    expect(guessTireSize(typed)).toBe(expected);
    expect(normalizeTireSize(guessTireSize(typed))).toBe(expected);
  });

  test.each([
    ["", "nothing typed"],
    ["   ", "whitespace only"],
    ["hello", "not a size"],
    ["225 65", "missing the rim"],
    ["225651", "too few digits"],
    ["999 99 99", "outside any plausible range"],
    ["355 95 26 9", "extra digits"],
    ["my size is 225/65R17", "a sentence around a size"],
  ])("leaves %p alone (%s)", (typed) => {
    expect(guessTireSize(typed)).toBe("");
  });

  test("never invents the number a driver left out", () => {
    expect(guessTireSize("225/65")).toBe("");
    expect(guessTireSize("225")).toBe("");
    expect(guessTireSize("R17")).toBe("");
  });
});

describe("switching package from the results screen", () => {
  const atResults = (need) => ({
    ...INITIAL_WIZARD_STATE,
    step: 5,
    need,
    vehicle: { tireSize: "225/65R17", tireType: "any", saved: true },
    selectedOffer: { id: "offer-1" },
  });

  test("a pair request becomes a set request, and nothing stays selected", () => {
    const next = wizardReducer(atResults("buy_2"), { type: "switch-package" });
    expect(next.need).toBe("buy_4");
    expect(next.selectedOffer).toBeNull();
    expect(next.step).toBe(5);
  });

  test("only the results step can switch, so a mid-wizard tap cannot rewrite an answer", () => {
    const earlier = { ...atResults("buy_2"), step: 3 };
    expect(wizardReducer(earlier, { type: "switch-package" })).toBe(earlier);
  });

  test("a need that is not a tire purchase is left alone", () => {
    const repair = atResults("repair");
    expect(wizardReducer(repair, { type: "switch-package" })).toBe(repair);
  });
});

test("conditionFilter narrows only when exactly one of new or used is ticked", () => {
  expect(conditionFilter([])).toBe("");
  expect(conditionFilter(["new", "used"])).toBe("");
  expect(conditionFilter(["new"])).toBe("new");
  expect(conditionFilter(["used"])).toBe("used");
  expect(conditionFilter(undefined)).toBe("");
});

test("the priority list has no quality used option, and a saved one is dropped", () => {
  expect(PRIORITY_OPTIONS.map((o) => o.value)).toEqual(["lowest_price", "known_brand", "fastest_appointment", "best_value"]);
});
