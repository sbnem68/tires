import axios from "axios";

// Admin shop onboarding (Checkpoint 8). The token lives in page memory only and is never stored.
const BACKEND_URL = process.env.REACT_APP_BACKEND_URL?.replace(/\/+$/, "");
const API = BACKEND_URL ? `${BACKEND_URL}/api` : "/api";
const admin = (token) => ({ Authorization: `Bearer ${token}` });

/** Preview (confirm=false) or save (confirm=true) a shop list. Body is the CSV text. */
export const adminImportProspects = (token, csvText, confirm) =>
  axios
    .post(`${API}/admin/prospects/import`, csvText, {
      headers: { ...admin(token), "Content-Type": "text/csv" },
      params: { confirm },
    })
    .then((response) => response.data);

/** The call list plus the per-city onboarding order. */
export const adminListProspects = (token, { city = "", status = "", limit = 200 } = {}) =>
  axios
    .get(`${API}/admin/prospects`, { headers: admin(token), params: { city, status, limit } })
    .then((response) => response.data);

/** Record a call: status and note. A status the list cannot produce is refused by the server. */
export const adminUpdateProspect = (token, id, changes) =>
  axios
    .patch(`${API}/admin/prospects/${id}`, changes, { headers: admin(token) })
    .then((response) => response.data);

/** The shop said yes: create the partner record, still onboarding and not public. */
export const adminConvertProspect = (token, id, body = {}) =>
  axios
    .post(`${API}/admin/prospects/${id}/convert`, body, { headers: admin(token) })
    .then((response) => response.data);

/** Inbound self-onboarding shop requests from `/for-shops` across any geographical location. */
export const adminListShopApplications = (token, status = "") =>
  axios
    .get(`${API}/admin/shop-applications`, { headers: admin(token), params: status ? { status } : {} })
    .then((response) => response.data);

/** Approve an inbound shop application: creates Shop, mints token, emails `/shop/{token}/start`. */
export const adminApproveShopApplication = (token, id, body = {}) =>
  axios
    .post(`${API}/admin/shop-applications/${id}/approve`, body, { headers: admin(token) })
    .then((response) => response.data);

/** Decline an inbound shop application with an optional note. */
export const adminDeclineShopApplication = (token, id, body = {}) =>
  axios
    .post(`${API}/admin/shop-applications/${id}/decline`, body, { headers: admin(token) })
    .then((response) => response.data);
