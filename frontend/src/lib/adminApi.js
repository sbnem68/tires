import axios from "axios";

// Identity, and the account management the desk needs. Sign-in is one call to /me: if the token is
// real the API answers with a name and a role, and if it is not, the screen says so and keeps the
// person out. Nothing else in the admin area is reachable until this answers.
const BACKEND_URL = process.env.REACT_APP_BACKEND_URL?.replace(/\/+$/, "");
const API = BACKEND_URL ? `${BACKEND_URL}/api` : "/api";

const admin = (token) => ({ headers: { Authorization: `Bearer ${token}` } });

export const adminMe = (token) => axios.get(`${API}/admin/me`, admin(token)).then((r) => r.data);
