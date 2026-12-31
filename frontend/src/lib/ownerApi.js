import axios from "axios";

// Owner-only actions: opening or closing a city, and deleting a driver's data. The API enforces the
// role; the screens only avoid offering what would be refused.
const BACKEND_URL = process.env.REACT_APP_BACKEND_URL?.replace(/\/+$/, "");
const API = BACKEND_URL ? `${BACKEND_URL}/api` : "/api";

const post = (token, path, body) =>
  axios.post(`${API}/admin${path}`, body || {}, { headers: { Authorization: `Bearer ${token}` } })
    .then((r) => r.data);

export const adminSetCityOpen = (token, slug, open) =>
  post(token, `/cities/${encodeURIComponent(slug)}/${open ? "open" : "close"}`);

export const adminPreviewErasure = (token, who) => post(token, "/privacy/preview", who);

export const adminEraseDriver = (token, who) =>
  post(token, "/privacy/erase", { ...who, confirm: "DELETE" });
