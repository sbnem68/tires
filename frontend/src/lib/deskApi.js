import axios from "axios";

// The operator's desk. One read for the day, and the two actions the desk is allowed to take: copy the
// exact words to send, and send the receipts that are owed. Everything else stays on the lead's own
// panel, so there is still only one place a lead can be changed.
const BACKEND_URL = process.env.REACT_APP_BACKEND_URL?.replace(/\/+$/, "");
const API = BACKEND_URL ? `${BACKEND_URL}/api` : "/api";

const admin = (token) => ({ headers: { Authorization: `Bearer ${token}` } });
const cityParam = (city) => (city ? { city } : {});

export const adminDesk = (token, city = "") =>
  axios.get(`${API}/admin/desk`, { ...admin(token), params: cityParam(city) }).then((r) => r.data);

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

// The funnel, counted by the backend from its own audit trail. Read-only and first-party: nothing here
// sends a visitor anywhere or records one.
export const adminMetrics = (token, days = 30, city = "") =>
  axios.get(`${API}/admin/metrics`, { ...admin(token), params: { ...cityParam(city), days } })
    .then((r) => r.data);

// The wire, read-only: what the product has written and whether a transport took it. Composing a digest
// is the only write, and it is idempotent per day and per person, so a double-tap sends one message.
export const adminEmails = (token, limit = 10) =>
  axios.get(`${API}/admin/emails`, { ...admin(token), params: { limit } }).then((r) => r.data);

export const adminSendDigest = (token, dryRun = false) =>
  axios.post(`${API}/admin/emails/digest`, null, {
    ...admin(token), params: { dry_run: dryRun },
  }).then((r) => r.data);
