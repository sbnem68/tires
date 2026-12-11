import axios from "axios";

// The board: every request in the stage it stands in. One read, no writes - a lead is still changed on
// its own panel, so the board can never become a second place where a lead means something different.
const BACKEND_URL = process.env.REACT_APP_BACKEND_URL?.replace(/\/+$/, "");
const API = BACKEND_URL ? `${BACKEND_URL}/api` : "/api";

const admin = (token) => ({ headers: { Authorization: `Bearer ${token}` } });

export const adminPipeline = (token, { city = "", limit = 200 } = {}) =>
  axios.get(`${API}/admin/pipeline`, {
    ...admin(token),
    params: { ...(city ? { city } : {}), limit },
  }).then((r) => r.data);
