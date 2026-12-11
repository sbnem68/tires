import axios from "axios";

// Where drivers asked for a size and no shop in their city has a live price for it. One read, no
// writes: the desk acts on a gap by calling a shop, not by editing anything from this screen.
const BACKEND_URL = process.env.REACT_APP_BACKEND_URL?.replace(/\/+$/, "");
const API = BACKEND_URL ? `${BACKEND_URL}/api` : "/api";

const admin = (token) => ({ headers: { Authorization: `Bearer ${token}` } });

export const adminMissedDemand = (token, { city = "", days = 30 } = {}) =>
  axios.get(`${API}/admin/missed-demand`, {
    ...admin(token),
    params: { ...(city ? { city } : {}), days },
  }).then((r) => r.data);
