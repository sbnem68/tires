import axios from "axios";

// The money a shop owes us, and whether it arrived. One read with filters, and one write that records
// a payment status with the person who said so. No driver contact detail is requested or returned.
const BACKEND_URL = process.env.REACT_APP_BACKEND_URL?.replace(/\/+$/, "");
const API = BACKEND_URL ? `${BACKEND_URL}/api` : "/api";

const admin = (token) => ({ headers: { Authorization: `Bearer ${token}` } });

export const adminReferrals = (token, { status = "", city = "", week = "", includeDemo = false } = {}) =>
  axios.get(`${API}/admin/referrals`, {
    ...admin(token),
    params: {
      ...(status ? { status } : {}),
      ...(city ? { city } : {}),
      ...(week ? { week } : {}),
      ...(includeDemo ? { include_demo: true } : {}),
    },
  }).then((r) => r.data);

export const adminSetReferralPayment = (token, installId, status, note = "") =>
  axios.post(`${API}/admin/installs/${installId}/payment`, { status, ...(note ? { note } : {}) }, admin(token))
    .then((r) => r.data);

export const adminReferralStatement = (token, shopId, week) =>
  axios.get(`${API}/admin/referrals/statement`, { ...admin(token), params: { shop_id: shopId, week } })
    .then((r) => r.data);

export const adminSendReferralStatement = (token, shopId, week) =>
  axios.post(`${API}/admin/referrals/statement/send`, { shop_id: shopId, week }, admin(token))
    .then((r) => r.data);

export const adminMarkReferralWeekPaid = (token, shopId, week, note = "") =>
  axios.post(
    `${API}/admin/referrals/statement/paid`,
    { shop_id: shopId, week, ...(note ? { note } : {}) },
    admin(token),
  ).then((r) => r.data);
