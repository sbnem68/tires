/**
 * Contact rules for Checkpoint 7, shared by the step, the tests and the submit payload.
 *
 * These mirror the server exactly; the server is still the authority. Anything this module accepts,
 * the API must accept too, and anything it rejects must never reach the network.
 *
 * Email first: a driver can leave an address and nothing else. Name and phone are optional, and the
 * channel is inferred from whatever they gave us, so the step asks for one thing instead of five.
 */

export const CONSENT_TEXT = "I agree to be contacted about my tire request.";

export const MARKETING_CONSENT_TEXT =
  "Email me seasonal tire deals, changeover reminders, and local shop offers matched to my vehicle (unsubscribe anytime).";

export const CONTACT_METHODS = ["email", "text", "call"];

/**
 * Ordered by how little the driver has to hand over: email alone, then text, then a call.
 * `needs` says which detail the channel depends on, so the step can point at the right field.
 */
export const CONTACT_METHOD_OPTIONS = [
  {
    value: "email",
    label: "Email me",
    hint: "No phone number needed. We email the all-in prices for your size.",
    needs: "email",
    fastest: false,
  },
  {
    value: "text",
    label: "Text me",
    hint: "Fastest reply. Add a mobile number and we text the options.",
    needs: "phone",
    fastest: true,
  },
  {
    value: "call",
    label: "Call me",
    hint: "Talk to a rep. Add a mobile number and we call once with the options.",
    needs: "phone",
    fastest: false,
  },
];

export const CONTACT_METHOD_LABELS = {
  email: "Email",
  text: "Text message",
  call: "Phone call",
};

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

/** The channel the driver actually picked, or the one their details imply. Mirrors the server. */
export const effectiveContactMethod = (contact = {}) => {
  const chosen = String(contact.method || "");
  if (CONTACT_METHODS.includes(chosen)) return chosen;
  const hasEmail = Boolean(String(contact.email || "").trim());
  const hasPhone = Boolean(String(contact.phone || "").trim());
  if (!hasEmail && hasPhone) return "text";
  return "email";
};

/**
 * Field-level problems, keyed the same way the API keys them, so one message list serves both.
 * An empty object means the form may be submitted. Only one channel is required; email counts alone.
 */
export const contactProblems = (contact = {}) => {
  const problems = {};
  const first = String(contact.firstName || "").trim();
  if (first && /^\d+$/.test(first)) problems["contact.first_name"] = "Enter a name, not a number.";

  const phoneRaw = String(contact.phone || "").trim();
  const phone = phoneRaw ? normalizePhone(phoneRaw) : "";
  if (phoneRaw && !phone) {
    problems["contact.phone"] = "That mobile number does not look complete. Check it, or leave it blank and use email.";
  }

  const email = String(contact.email || "").trim();
  if (email && !isValidEmail(email)) problems["contact.email"] = "That email address does not look right.";

  if (!phone && !email) {
    problems["contact.email"] = "Leave an email address (or a mobile number) so we can send your options.";
  }

  const method = String(contact.method || "");
  if (method && !CONTACT_METHODS.includes(method)) {
    problems["contact.preferred_contact_method"] = "Choose email, text or call.";
  } else if (method === "email" && !email) {
    problems["contact.email"] = "Add an email address, or choose text or call instead.";
  } else if ((method === "text" || method === "call") && !phone) {
    problems["contact.phone"] = "Add a mobile number to be texted or called, or choose email instead.";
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
