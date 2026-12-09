import axios from "axios";

// Kept out of lib/api.js so the wizard's API client stays read-only (guarded by TireMatchPage test 15).
const BACKEND_URL = process.env.REACT_APP_BACKEND_URL?.replace(/\/+$/, "");
const API = BACKEND_URL ? `${BACKEND_URL}/api` : "/api";

export const fetchPublicOffers = ({ city, need, size, condition, maxPriceCents, tireType, shop }) =>
  axios.get(`${API}/public/offers`, {
    params: {
      city,
      need,
      size,
      ...(condition ? { condition } : {}),
      ...(maxPriceCents ? { max_price: Math.floor(maxPriceCents / 100) } : {}),
      ...(tireType && tireType !== "Unknown" ? { tire_type: tireType.toLowerCase().replace(/-/g, "_") } : {}),
      ...(shop ? { shop } : {}),
    },
  }).then((r) => r.data.offers);

// Admin intake (bearer token, kept in memory only). The database stays the source of truth.
const admin = (token) => ({ headers: { Authorization: `Bearer ${token}` } });
export const adminImportCsv = (token, csvText, confirm) =>
  axios.post(`${API}/admin/offers/import`, csvText, {
    ...admin(token), params: { confirm }, headers: { ...admin(token).headers, "Content-Type": "text/csv" },
  }).then((r) => r.data);
export const adminListOffers = (token, status = "") =>
  axios.get(`${API}/admin/offers`, { ...admin(token), params: status ? { status } : {} }).then((r) => r.data.offers);
export const adminPublishOffer = (token, id) => axios.post(`${API}/admin/offers/${id}/publish`, null, admin(token)).then((r) => r.data);
export const adminPauseOffer = (token, id) => axios.post(`${API}/admin/offers/${id}/pause`, null, admin(token)).then((r) => r.data);
