import axios from "axios";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL?.replace(/\/+$/, "");
const API = BACKEND_URL ? `${BACKEND_URL}/api` : "/api";

const get = (endpoint) => axios.get(`${API}/${endpoint}`);

export const fetchPublicConfig = () => {
  return get("public/config").then((response) => {
    if (!response.data || typeof response.data !== "object" || Array.isArray(response.data)) {
      throw new Error("The public config API returned an invalid response.");
    }
    return response.data;
  });
};

export const fetchLocations = () => {
  return get("public/locations").then((response) => {
    if (!Array.isArray(response.data?.cities)) {
      throw new Error("The public locations API returned an invalid response.");
    }
    return response.data.cities;
  });
};

export const fetchHealth = () => get("health").then((response) => response.data);
export const fetchArchitecture = () => get("system/architecture").then((response) => response.data);

export const fetchPublicOffers = ({ city, need, size, shop }) =>
  axios.get(`${API}/public/offers`, { params: { city, need, size, ...(shop ? { shop } : {}) } }).then((r) => r.data.offers);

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
