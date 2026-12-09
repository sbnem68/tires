/**
 * Contact rules for Checkpoint 7, shared by the step, the tests and the submit payload.
 *
 * These mirror the server exactly; the server is still the authority. Anything this module accepts,
 * the API must accept too, and anything it rejects must never reach the network.
 */

export const CONSENT_TEXT = "I agree to be contacted about my tire request.";

export const CONTACT_METHOD_OPTIONS = [
  { value: "text", label: "Text me", hint: "Fastest. We text the options to your mobile." },
  { value: "call", label: "Call me", hint: "We call once with the options." },
];

const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$/;

/** Ten digits after an optional country code, with a valid area code and exchange. */
export const normalizePhone = (raw = "") => {
  const digits = String(raw).replace(/\D/g, "");
  const local = digits.length === 11 && digits.startsWith("1") ? digits.slice(1) : digits;
  if (local.length !== 10) return "";
  if (local[0] === "0" || local[0] === "1") return "";
  if (local[3] === "0" || local[3] === "1") return "";
  return `+1${local}`;
};

export const formatPhone = (raw = "") => {
  const digits = String(raw).replace(/\D/g, "");
  const local = digits.length === 11 && digits.startsWith("1") ? digits.slice(1) : digits;
  return local.length === 10 ? `(${local.slice(0, 3)}) ${local.slice(3, 6)}-${local.slice(6)}` : String(raw);
};

export const isValidEmail = (value = "") => EMAIL_RE.test(String(value).trim());

/**
 * Field-level problems, keyed the same way the API keys them, so one message list serves both.
 * An empty object means the form may be submitted.
 */
export const contactProblems = (contact = {}) => {
  const problems = {};
  const first = String(contact.firstName || "").trim();
  if (!first) problems["contact.first_name"] = "Your first name is required.";
  else if (/^\d+$/.test(first)) problems["contact.first_name"] = "Enter a name, not a number.";

  const phone = String(contact.phone || "").trim();
  if (!phone) problems["contact.phone"] = "A mobile number is required so we can send your options.";
  else if (!normalizePhone(phone)) problems["contact.phone"] = "Enter a 10-digit Canadian or US mobile number.";

  if (contact.email && !isValidEmail(contact.email)) {
    problems["contact.email"] = "That email address does not look right.";
  }
  if (!["text", "call"].includes(contact.method)) {
    problems["contact.preferred_contact_method"] = "Choose text or call.";
  }
  if (contact.consent !== true) {
    problems["contact.consent"] = "We need your agreement before we can contact you.";
  }
  return problems;
};

export const canSubmitContact = (contact) => Object.keys(contactProblems(contact)).length === 0;

const KEY_ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789";

/**
 * One key per request, kept for the life of the wizard state. A refresh or a retry reuses it, so the
 * server returns the same lead instead of creating a second one.
 */
export const createIdempotencyKey = () => {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") return crypto.randomUUID();
  let key = "";
  for (let i = 0; i < 32; i += 1) key += KEY_ALPHABET[Math.floor(Math.random() * KEY_ALPHABET.length)];
  return key;
};
