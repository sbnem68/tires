/**
 * Coming-soon interest rules, shared by the dialog and its tests.
 *
 * Minimum data: one way to reach the driver, nothing else required. The server holds the same
 * rules and stays the authority. Interest is never a lead: it creates no request, contacts no
 * shop and promises no availability.
 */

export const CONSENT_TEXT = "I agree to be contacted when Tires4Today opens in my city.";

const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$/;

export const isValidEmail = (value = "") => EMAIL_RE.test(String(value).trim());

/** Field problems keyed the way the API keys them, so one message list serves both. */
export const interestProblems = ({ email = "", phone = "", consent = false } = {}) => {
  const problems = {};
  if (!String(email).trim()) problems.email = "An email is the quickest way to reach you.";
  else if (!isValidEmail(email)) problems.email = "That email address does not look right.";
  if (String(phone).trim() && String(phone).replace(/\D/g, "").replace(/^1/, "").length !== 10) {
    problems.phone = "Enter a 10-digit Canadian or US mobile number, or leave this blank.";
  }
  if (consent !== true) problems.consent = "We need your agreement before we can contact you.";
  return problems;
};

export const canSubmitInterest = (values) => Object.keys(interestProblems(values)).length === 0;
