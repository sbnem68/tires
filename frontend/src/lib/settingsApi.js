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

// The mailboxes an owner can pick from. Static reference data - a host, a port, whether it speaks
// STARTTLS, what the username is meant to be, and where the provider documents it. Never a credential,
// and `custom` is always in the list so an unlisted provider is still a first-class way to send.
export const adminGetEmailProviders = (token) =>
  axios.get(`${API}/admin/settings/email/providers`, admin(token)).then((r) => r.data);

// Whether the address every email link is built from actually answers. The desk can read the setting
// back all day and learn nothing; this asks the address itself. `force` is the button that means now,
// otherwise the server answers from the check it already did a few minutes ago.
export const adminCheckPublicLinks = (token, force = false) =>
  axios
    .get(`${API}/admin/settings/links/check`, { ...admin(token), params: force ? { force: true } : {} })
    .then((r) => r.data);
