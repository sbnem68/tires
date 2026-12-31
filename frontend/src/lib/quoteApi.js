import axios from "axios";

// The driver's own quote (Checkpoint 8, fifth slice). No token in a header, no cookie, no analytics:
// the link's unguessable token is the whole credential, and it reaches exactly one quote.
const BACKEND_URL = process.env.REACT_APP_BACKEND_URL?.replace(/\/+$/, "");
const API = BACKEND_URL ? `${BACKEND_URL}/api` : "/api";

const url = (token) => `${API}/public/quotes/${encodeURIComponent(token)}`;

/** Reads the quote behind the link. Rejects with a 404 for a link that is not valid. */
export const getQuote = (token) => axios.get(url(token)).then((response) => response.data);

/**
 * The driver accepting. Idempotent on the server, so a double tap is not an error.
 * This books nothing and takes no payment: it tells us the driver intends to come.
 */
export const acceptQuote = (token, timingNote = "") => {
  const clean = typeof timingNote === "string" ? timingNote.trim() : "";
  return (clean
    ? axios.post(`${url(token)}/accept`, { timing_note: clean })
    : axios.post(`${url(token)}/accept`)
  ).then((response) => response.data);
};

/**
 * The driver asking us to confirm an aged price again (AG-0039). One tap, one stamp, and the desk is
 * told; the shop still answers, so this promises nothing except that we will ask.
 */
export const requestRecheck = (token) =>
  axios.post(`${url(token)}/recheck`).then((response) => response.data);

/**
 * The driver asking for the same link again (AG-0116). Mail is delayed or filtered, and the page is
 * the only other route back to the price. Same message, same address, and the server rate limits it.
 */
export const resendQuote = (token) =>
  axios.post(`${url(token)}/resend`).then((response) => response.data);

/**
 * The driver's one-tap answer to the day-before reminder. It records the answer and nothing else:
 * "another_time" asks the desk for a call and never moves the appointment, because a new time is
 * agreed with the shop by a person.
 */
export const answerReminder = (token, answer) =>
  axios.post(`${url(token)}/reminder-reply`, { answer }).then((response) => response.data);

/** A sentence to show for a rejected read or acceptance, taken from the API when it sends one. */
export const quoteProblem = (error) => {
  const detail = error?.response?.data?.detail;
  if (typeof detail === "string" && detail.trim()) return detail;
  if (error?.response?.status === 404) return "That quote link is not valid. Ask for a fresh one.";
  return "We couldn’t reach the quote just now. Try again in a moment.";
};
