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

export const adminListLeads = (token, { status = "", city = "", limit = 50 } = {}) =>
  axios.get(`${API}/admin/leads`, { ...admin(token), params: { status, city, limit } }).then((r) => r.data);

export const adminGetLead = (token, id) =>
  axios.get(`${API}/admin/leads/${id}`, admin(token)).then((r) => r.data);
