import axios from "axios";

// The shop's own reply to an ask (AG-0037). No account, no cookie, no analytics: the token in the
// path is the whole credential and it reaches exactly one request. Reading is inert on purpose - a
// mail scanner opening the link must not answer for the shop.
const BACKEND_URL = process.env.REACT_APP_BACKEND_URL?.replace(/\/+$/, "");
const API = BACKEND_URL ? `${BACKEND_URL}/api` : "/api";

const url = (token) => `${API}/public/shop-reply/${encodeURIComponent(token)}`;

/** Reads the ask behind the link. Rejects with a 404 for a link that is not valid. */
export const getShopReply = (token) => axios.get(url(token)).then((response) => response.data);

/**
 * Records the shop's answer: {outcome, note?, price_all_in_cents?}.
 * Repeating the same answer is not an error; the server returns the recorded state either way.
 */
export const answerShopReply = (token, body) =>
  axios.post(`${url(token)}/answer`, body).then((response) => response.data);

/** A sentence to show for a rejected read or answer, taken from the API when it sends one. */
export const shopReplyProblem = (error) => {
  const detail = error?.response?.data?.detail;
  if (typeof detail === "string" && detail.trim()) return detail;
  if (error?.response?.status === 404) return "That reply link is not valid. Ask Sam for a fresh one.";
  return "We couldn’t reach the server just now. Try again in a moment.";
};
