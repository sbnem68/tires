import axios from "axios";

// Who works the desk. One token per person instead of one shared secret, so a lost laptop is revoked on
// its own and every recorded action carries a name. A token is shown once, at creation, and never again.
const BACKEND_URL = process.env.REACT_APP_BACKEND_URL?.replace(/\/+$/, "");
const API = BACKEND_URL ? `${BACKEND_URL}/api` : "/api";

const admin = (token) => ({ headers: { Authorization: `Bearer ${token}` } });

export const adminListAccounts = (token) =>
  axios.get(`${API}/admin/accounts`, admin(token)).then((r) => r.data);

// The response carries the token this person will use. It is the only time it exists in readable form.
export const adminCreateAccount = (token, { name, email, role }) =>
  axios.post(`${API}/admin/accounts`, { name, email, role }, admin(token)).then((r) => r.data);

// Moving someone between operator, owner and scheduler does not reissue their token: the same key opens
// more or fewer doors, which is the point of naming the role instead of handing out a new secret.
export const adminSetRole = (token, accountId, role) =>
  axios.patch(`${API}/admin/accounts/${accountId}`, { role }, admin(token)).then((r) => r.data);

// Revoking stops that token immediately. The name stays on what the person already recorded.
export const adminRevokeAccount = (token, accountId) =>
  axios.delete(`${API}/admin/accounts/${accountId}`, admin(token)).then((r) => r.data);
