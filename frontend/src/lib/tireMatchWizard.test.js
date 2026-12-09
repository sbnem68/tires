// The wizard fills in the tire size when a driver types it nearly right. These tests pin down what
// "nearly right" means: separators and spacing are forgiven, numbers are never invented, and a size
// outside the plausible range is left alone rather than guessed at.
import { guessTireSize, normalizeTireSize } from "@/lib/tireMatchWizard";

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
