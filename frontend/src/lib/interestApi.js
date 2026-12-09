import axios from "axios";

// Coming-soon interest (Checkpoint 7). Kept beside leadsApi so the read-only api client stays read-only.
const BACKEND_URL = process.env.REACT_APP_BACKEND_URL?.replace(/\/+$/, "");
const API = BACKEND_URL ? `${BACKEND_URL}/api` : "/api";

/** Records interest. Resolves with {registration, confirmation, duplicate}; 422 rejects with problems. */
export const submitInterest = (payload) =>
  axios.post(`${API}/public/interest`, payload).then((response) => response.data);

/** Field problems from a rejected submission, keyed like the form fields. */
export const problemsFrom = (error) => {
  const detail = error?.response?.data?.detail;
  const list = Array.isArray(detail?.problems) ? detail.problems : [];
  return list.reduce((acc, problem) => ({ ...acc, [problem.field]: problem.message }), {});
};

// Admin demand view (bearer token, held in memory only).
export const adminListInterest = (token, { city = "", limit = 100 } = {}) =>
  axios
    .get(`${API}/admin/interest`, {
      headers: { Authorization: `Bearer ${token}` },
      params: { city, limit },
    })
    .then((response) => response.data);
