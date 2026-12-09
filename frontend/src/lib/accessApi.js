import axios from "axios";

// The way in, for the two people who need one and cannot remember a password.
//
// Nothing here authenticates on its own: asking for a link only asks, and the answer is the same whether
// the address is on file or not. The credential is the message that arrives, and it is spent on the
// route below. The frontend never decides who someone is - it hands the link's token to the API and
// stores whatever the API says the session is.
const BACKEND_URL = process.env.REACT_APP_BACKEND_URL?.replace(/\/+$/, "");
const API = BACKEND_URL ? `${BACKEND_URL}/api` : "/api";

/** What this deployment can honestly do. Read on load, so the screen never promises an inbox it lacks. */
export const getAccessState = () => axios.get(`${API}/access/state`).then((response) => response.data);

/** Ask for a desk sign-in link. The response is the same sentence for a known and an unknown address. */
export const requestAdminLink = (email) =>
  axios.post(`${API}/access/admin`, { email }).then((response) => response.data);

/** Ask a shop to be sent the page link it already has. Nothing new is created. */
export const requestShopLink = (email) =>
  axios.post(`${API}/access/shop`, { email }).then((response) => response.data);

/** Spend a link. An admin link comes back as a session token, a name and a role. */
export const verifyAccessLink = (token) =>
  axios.post(`${API}/access/verify`, { token }).then((response) => response.data);
