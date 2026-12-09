import axios from "axios";

// The mailbox the whole desk sends through. Owner-only on the server: these three calls are the only
// way the transport, the From address or the desk address change without a redeploy, and the password
// never comes back out of them - only whether one is on file.
const BACKEND_URL = process.env.REACT_APP_BACKEND_URL?.replace(/\/+$/, "");
const API = BACKEND_URL ? `${BACKEND_URL}/api` : "/api";

const admin = (token) => ({ headers: { Authorization: `Bearer ${token}` } });

export const adminGetEmailSettings = (token) =>
  axios.get(`${API}/admin/settings/email`, admin(token)).then((r) => r.data);

export const adminSaveEmailSettings = (token, values) =>
  axios.put(`${API}/admin/settings/email`, values, admin(token)).then((r) => r.data);

export const adminTestEmail = (token, to = "") =>
  axios.post(`${API}/admin/settings/email/test`, { to }, admin(token)).then((r) => r.data);
