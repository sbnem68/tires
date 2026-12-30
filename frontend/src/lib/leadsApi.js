import axios from "axios";

// Lead submission (Checkpoint 7). Kept in its own module so lib/api.js stays the read-only client.
const BACKEND_URL = process.env.REACT_APP_BACKEND_URL?.replace(/\/+$/, "");
const API = BACKEND_URL ? `${BACKEND_URL}/api` : "/api";

/**
 * Sends the request. Resolves with {lead, confirmation, duplicate}.
 * A 422 rejects with the field problems attached to the error for inline display.
 */
export const submitLead = (payload) =>
  axios.post(`${API}/public/leads`, payload).then((response) => response.data);

/** Field problems from a rejected submission, keyed like the form fields. */
export const problemsFrom = (error) => {
  const detail = error?.response?.data?.detail;
  const list = Array.isArray(detail?.problems) ? detail.problems : [];
  return list.reduce((acc, problem) => ({ ...acc, [problem.field]: problem.message }), {});
};

// Admin lead view (bearer token, held in memory only).
const admin = (token) => ({ headers: { Authorization: `Bearer ${token}` } });

export const adminListLeads = (token, { status = "", city = "", limit = 50, includeDemo = null } = {}) =>
  axios.get(`${API}/admin/leads`, {
    ...admin(token),
    params: {
      status,
      city,
      limit,
      ...(typeof includeDemo === "boolean" ? { include_demo: includeDemo } : {}),
    },
  }).then((r) => r.data);

export const adminGetLead = (token, id) =>
  axios.get(`${API}/admin/leads/${id}`, admin(token)).then((r) => r.data);

export const adminCloseLead = (token, id, reason = "") =>
  axios.post(`${API}/admin/leads/${id}/close`, { reason }, admin(token)).then((r) => r.data);

// The availability conversation (Checkpoint 8). Asking a shop is not promising a driver anything:
// these four calls record who was asked, that the ask went out, and what the shop said back.
export const adminGetAvailability = (token, id) =>
  axios.get(`${API}/admin/leads/${id}/availability`, admin(token)).then((r) => r.data);

export const adminAssignLead = (token, id, body = {}) =>
  axios.post(`${API}/admin/leads/${id}/assign`, body, admin(token)).then((r) => r.data);

export const adminVerifyLegacyOffer = (token, id, offerId) =>
  axios.post(`${API}/admin/leads/${id}/verify-legacy-offer`, { offer_id: offerId, verified: true }, admin(token)).then((r) => r.data);

export const adminAskShop = (token, id, body = {}) =>
  axios.post(`${API}/admin/leads/${id}/ask`, body, admin(token)).then((r) => r.data);

export const adminRecordAnswer = (token, id, body = {}) =>
  axios.post(`${API}/admin/leads/${id}/availability`, body, admin(token)).then((r) => r.data);

// The quote and the booking (Checkpoint 8, fourth slice). A quote needs a shop's confirmation, and
// a booking needs the driver to have accepted an unexpired quote: both refusals come from the API.
export const adminGetQuote = (token, id, appointmentAt = "") =>
  axios.get(`${API}/admin/leads/${id}/quote`, {
    ...admin(token),
    ...(appointmentAt ? { params: { appointment_at: appointmentAt } } : {}),
  }).then((r) => r.data);

export const adminCreateQuote = (token, id, body = {}) =>
  axios.post(`${API}/admin/leads/${id}/quote`, body, admin(token)).then((r) => r.data);

// The driver notification. It emails the link to the address the driver already gave; it collects
// nothing new, it promises nothing the shop has not confirmed, and it returns the link for the
// operator to read out when email is not available.
export const adminSendQuoteLink = (token, quoteId) =>
  axios.post(`${API}/admin/quotes/${quoteId}/send`, {}, admin(token)).then((r) => r.data);

export const adminMarkQuoteLinkCopied = (token, quoteId, body = {}) =>
  axios.post(`${API}/admin/quotes/${quoteId}/copied`, body, admin(token)).then((r) => r.data);

export const adminLeadEmails = (token, leadId, limit = 25) =>
  axios.get(`${API}/admin/emails`, { ...admin(token), params: { lead_id: leadId, limit } })
    .then((r) => r.data);

export const adminAcceptQuote = (token, quoteId, body = {}) =>
  axios.post(`${API}/admin/quotes/${quoteId}/accept`, body, admin(token)).then((r) => r.data);

export const adminBookLead = (token, id, body = {}) =>
  axios.post(`${API}/admin/leads/${id}/booking`, body, admin(token)).then((r) => r.data);

// After the visit (Checkpoint 10). One recording, once: "came" creates the install the shop is billed
// for, "did not come" closes the lead as lost. The refusal to record it twice comes from the API.
export const adminGetVisit = (token, id) =>
  axios.get(`${API}/admin/leads/${id}/visit`, admin(token)).then((r) => r.data);

export const adminRecordVisit = (token, id, body = {}) =>
  axios.post(`${API}/admin/leads/${id}/visit`, body, admin(token)).then((r) => r.data);
