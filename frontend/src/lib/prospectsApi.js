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
export const adminListProspects = (token, { city = "", status = "", search = "", offset = 0, limit = 200 } = {}) =>
  axios
    .get(`${API}/admin/prospects`, { headers: admin(token), params: { city, status, search, offset, limit } })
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

/** Live call/email/DM/dead-stock pitch scripts built from real local demand (zero driver PII). */
export const adminGetProspectPitchKit = (token, id, days = 30) =>
  axios
    .get(`${API}/admin/prospects/${id}/pitch-kit`, { headers: admin(token), params: { days } })
    .then((response) => response.data);

/** Send the honest 'reply with 1 photo' teaser email to a prospective shop with an email on file. */
export const adminSendProspectPitch = (token, id, days = 30) =>
  axios
    .post(`${API}/admin/prospects/${id}/send-pitch`, {}, { headers: admin(token), params: { days } })
    .then((response) => response.data);

/** Addresses that asked us to stop outreach, with where each request came from. */
export const adminListOutreachSuppressions = (token, includeReleased = false) =>
  axios
    .get(`${API}/admin/outreach-suppressions`, {
      headers: admin(token),
      params: includeReleased ? { include_released: true } : {},
    })
    .then((response) => response.data);

/** Record a do-not-contact request an operator took by phone, mail, or reply. */
export const adminAddOutreachSuppression = (token, body) =>
  axios
    .post(`${API}/admin/outreach-suppressions`, body, { headers: admin(token) })
    .then((response) => response.data);

/** Release an address with a recorded reason; the original request stays in the history. */
export const adminReleaseOutreachSuppression = (token, id, note = "") =>
  axios
    .post(`${API}/admin/outreach-suppressions/${id}/release`, { note }, { headers: admin(token) })
    .then((response) => response.data);

/** Aggregate, zero-PII CASL-opted-in audience cohorts for recruiting and sponsor pitches. */
export const adminGetAudienceSegments = (token, { city = "", days = 365 } = {}) =>
  axios
    .get(`${API}/admin/audience/segments`, { headers: admin(token), params: { ...(city ? { city } : {}), days } })
    .then((response) => response.data);

/** Preview how many opted-in drivers match a shop's fresh rack offers. */
export const adminPreviewRackDrop = (token, shopId, cooldownDays = 14) =>
  axios
    .get(`${API}/admin/audience/rack-drop-preview`, {
      headers: admin(token),
      params: { shop_id: shopId, cooldown_days: cooldownDays },
    })
    .then((response) => response.data);

/** Send a Tires4Today-branded Rack Drop alert to opted-in drivers matching a shop's live sizes. */
export const adminSendRackDrop = (token, body) =>
  axios
    .post(`${API}/admin/audience/rack-drop-send`, body, { headers: admin(token) })
    .then((response) => response.data);

