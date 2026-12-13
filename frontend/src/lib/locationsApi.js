import axios from "axios";

// Where the business is, market by market. Read-only: this view reports the expansion gate, it never
// opens a city.
const BACKEND_URL = process.env.REACT_APP_BACKEND_URL?.replace(/\/+$/, "");
const API = BACKEND_URL ? `${BACKEND_URL}/api` : "/api";

export const adminLocations = (token) =>
  axios.get(`${API}/admin/locations`, { headers: { Authorization: `Bearer ${token}` } })
    .then((r) => r.data);
