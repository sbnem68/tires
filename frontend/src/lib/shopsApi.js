import axios from "axios";

// The supply side, as the operator works it: the list of signed shops, the link each one owns, and the
// decisions only the operator can make - capacity, launch status, contact details, listing slots, and
// delivering links/receipts. Publishing a price stays on /admin/offers.
const BACKEND_URL = process.env.REACT_APP_BACKEND_URL?.replace(/\/+$/, "");
const API = BACKEND_URL ? `${BACKEND_URL}/api` : "/api";

const admin = (token) => ({ headers: { Authorization: `Bearer ${token}` } });

export const adminListShops = (token, { city = "", status = "" } = {}) =>
  axios.get(`${API}/admin/shops`, { ...admin(token), params: { city, status } }).then((r) => r.data);

// One shop with its history and automation readiness ladder. Read-only.
export const adminGetShop = (token, shopId) =>
  axios.get(`${API}/admin/shops/${shopId}`, admin(token)).then((r) => r.data);

// Capacity, status, email, phone, address, contact_name, sells_used_tires. `status: "active"` is the launch switch.
export const adminUpdateShop = (token, shopId, body) =>
  axios.patch(`${API}/admin/shops/${shopId}`, body, admin(token)).then((r) => r.data);

// A new link. This is also how a leaked link is revoked, so it is never called by accident.
export const adminIssueIntakeLink = (token, shopId) =>
  axios.post(`${API}/admin/shops/${shopId}/intake-link`, {}, admin(token)).then((r) => r.data);

// Every shop without a link, in one pass. `confirm: false` is a pure read and returns the same list and
// count without writing; `confirm: true` mints one link per shop and never replaces a link a shop already
// holds, so a shop's page is never rotated behind it. Rotation stays a one-shop decision elsewhere.
export const adminIssueIntakeLinks = (token, { status = "onboarding", city = "", confirm = false, limit = 500 } = {}) =>
  axios.post(`${API}/admin/shops/intake-links`, null, { ...admin(token), params: { status, city, confirm, limit } })
    .then((r) => r.data);

// Send the shop its link, while the person who said yes is still on the phone. Same link, not a new one:
// re-sending is a reminder, replacing the page the shop is already looking at is not.
export const adminSendWelcome = (token, shopId) =>
  axios.post(`${API}/admin/shops/${shopId}/welcome`, {}, admin(token)).then((r) => r.data);

// Honour a shop's "stop reminders" request right from the desk.
export const adminStopShopNudges = (token, shopId) =>
  axios.post(`${API}/admin/shops/${shopId}/nudge-stop`, {}, admin(token)).then((r) => r.data);
