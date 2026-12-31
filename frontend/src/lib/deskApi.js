import axios from "axios";

// The operator's desk. One read for the day, plus the safe operational triggers: copy the exact words
// to send, send owed receipts, preview/run due shop nudges, and read the read-only AI/agent briefing.
const BACKEND_URL = process.env.REACT_APP_BACKEND_URL?.replace(/\/+$/, "");
const API = BACKEND_URL ? `${BACKEND_URL}/api` : "/api";

const admin = (token) => ({ headers: { Authorization: `Bearer ${token}` } });
const cityParam = (city) => (city ? { city } : {});

export const adminRecoverWithdrawnBooking = (token, id, note, { driverContacted = true, shopContacted = true } = {}) =>
  axios.post(`${API}/admin/leads/${encodeURIComponent(id)}/withdrawn-booking/recover`,
    { driver_contacted: driverContacted, shop_contacted: shopContacted, note },
    { headers: { Authorization: `Bearer ${token}` } }).then((response) => response.data);

export const adminResolveDriverFollowup = (token, id, note) =>
  axios.post(`${API}/admin/driver-followups/${encodeURIComponent(id)}/resolve`, { note },
    { headers: { Authorization: `Bearer ${token}` } }).then((response) => response.data);

export const adminDesk = (token, city = "", includeDemo = null) =>
  axios.get(`${API}/admin/desk`, {
    ...admin(token),
    params: {
      ...cityParam(city),
      ...(typeof includeDemo === "boolean" ? { include_demo: includeDemo } : {}),
    },
  }).then((r) => r.data);

// Tomorrow's booked appointments, for the day-before call list: who confirmed, who asked for another
// time, who has not answered, and who got no reminder at all. Read-only.
export const adminTomorrowAppointments = (token) =>
  axios.get(`${API}/admin/reminders/tomorrow`, admin(token)).then((r) => r.data);

// The words, not a summary of them: whatever is copied here is what the shop reads, so the operator
// never has to paraphrase a request into existence.
export const adminAskMessage = (token, leadId, shopId = "") =>
  axios.get(`${API}/admin/leads/${leadId}/ask-message`, {
    ...admin(token), params: shopId ? { shop_id: shopId } : {},
  }).then((r) => r.data);

export const adminRunReceipts = (token, city = "", confirm = true) =>
  axios.post(`${API}/admin/receipts/run`, null, {
    ...admin(token), params: { ...cityParam(city), confirm },
  }).then((r) => r.data);

export const adminSendReceipt = (token, shopId) =>
  axios.post(`${API}/admin/shops/${shopId}/receipt/send`, null, admin(token)).then((r) => r.data);

// Shop freshness nudges: dry preview first, confirm=true only after explicit operator press.
export const adminNudgesDue = (token) =>
  axios.get(`${API}/admin/nudges/due`, admin(token)).then((r) => r.data);

export const adminRunNudges = (token, confirm = false) =>
  axios.post(`${API}/admin/nudges/run`, null, {
    ...admin(token), params: { confirm },
  }).then((r) => r.data);

// AI / agent autopilot supervisor reads: grounded briefing + PII-free event feed.
export const adminAgentBriefing = (token, city = "") =>
  axios.get(`${API}/admin/agent/briefing`, { ...admin(token), params: cityParam(city) }).then((r) => r.data);

export const adminAgentEvents = (token, limit = 15, since = "") =>
  axios.get(`${API}/admin/agent/events`, {
    ...admin(token), params: { limit, ...(since ? { since } : {}) },
  }).then((r) => r.data);

// The funnel, counted by the backend from its own audit trail. Read-only and first-party: nothing here
// sends a visitor anywhere or records one.
export const adminMetrics = (token, days = 30, city = "") =>
  axios.get(`${API}/admin/metrics`, { ...admin(token), params: { ...cityParam(city), days } })
    .then((r) => r.data);

// The wire, read-only: what the product has written and whether a transport took it. Composing a digest
// is the only write, and it is idempotent per day and per person, so a double-tap sends one message.
export const adminEmails = (token, limit = 10, filters = {}) => {
  const params = { limit };
  if (filters?.audience) params.audience = filters.audience;
  if (filters?.lead_id) params.lead_id = filters.lead_id;
  if (filters?.status) params.status = filters.status;
  return axios.get(`${API}/admin/emails`, { ...admin(token), params }).then((r) => r.data);
};

export const adminSendDigest = (token, dryRun = false) =>
  axios.post(`${API}/admin/emails/digest`, null, {
    ...admin(token), params: { dry_run: dryRun },
  }).then((r) => r.data);
