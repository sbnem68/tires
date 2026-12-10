import axios from "axios";

// The shop's own side of the marketplace. No login, no cookie, no analytics: the unguessable token
// in the link is the whole credential, and it reaches exactly one shop's own prices.
const BACKEND_URL = process.env.REACT_APP_BACKEND_URL?.replace(/\/+$/, "");
const API = BACKEND_URL ? `${BACKEND_URL}/api` : "/api";

const base = (token) => `${API}/shop/${encodeURIComponent(token)}`;

/** One request answers the whole page: the shop, its summary and every offer. */
export const getShop = (token) => axios.get(base(token)).then((response) => response.data);

/** "Still this price this week." An optional price makes it a change, which goes to us to publish. */
export const confirmOffer = (token, offerId, price) =>
  axios
    .post(`${base(token)}/offers/${encodeURIComponent(offerId)}/confirm`, price ? { price_all_in: price } : {})
    .then((response) => response.data);

/** The first ten minutes: the four beats, the shop's own numbers, and where it stopped. */
export const getShopStart = (token) => axios.get(`${base(token)}/start`).then((response) => response.data);

/** The four details the desk wrote down on the call, corrected by the shop where they are wrong. */
export const saveProfile = (token, profile) =>
  axios.post(`${base(token)}/profile`, profile).then((response) => response.data);

/** Beat 1. Both numbers are optional; the arithmetic only appears if the shop gives them. */
export const saveNumbers = (token, numbers) =>
  axios.post(`${base(token)}/numbers`, numbers).then((response) => response.data);

/** Where the shop stopped. Forward only, so reopening the link never sends it backwards. */
export const setStep = (token, step) =>
  axios.post(`${base(token)}/step`, { step }).then((response) => response.data);

/** The weekly ritual in one tap: every price that needs a tap, confirmed at once. */
export const confirmAllOffers = (token) =>
  axios.post(`${base(token)}/offers/confirm-all`).then((response) => response.data);

/** The reminder switch: on or off, from the page or from an email's footer link. */
export const setQuiet = (token, optIn) =>
  axios.post(`${base(token)}/quiet`, { opt_in: optIn }).then((response) => response.data);

export const pauseOffer = (token, offerId, reason) =>
  axios
    .post(`${base(token)}/offers/${encodeURIComponent(offerId)}/pause`, reason ? { reason } : {})
    .then((response) => response.data);

/** "Put it back." Undoes a take-down; what drivers see depends on the price's own confirmation. */
export const restoreOffer = (token, offerId) =>
  axios
    .post(`${base(token)}/offers/${encodeURIComponent(offerId)}/restore`)
    .then((response) => response.data);

export const addOffer = (token, body) =>
  axios.post(`${base(token)}/offers`, body).then((response) => response.data);

/** One picture onto one of the shop's own prices (AG-0115). One request per picture, on purpose. */
export const uploadOfferPhoto = (token, offerId, blob, name = "photo.jpg") => {
  const form = new FormData();
  form.append("file", blob, name);
  return axios
    .post(`${base(token)}/offers/${encodeURIComponent(offerId)}/photos`, form)
    .then((response) => response.data);
};

export const deleteOfferPhoto = (token, offerId, photoId) =>
  axios
    .delete(`${base(token)}/offers/${encodeURIComponent(offerId)}/photos/${encodeURIComponent(photoId)}`)
    .then((response) => response.data);

/** Where a photo the API serves can be loaded from, on the preview host as well as on the same origin. */
export const photoSrc = (url) => (url && url.startsWith("/api/") && BACKEND_URL ? `${BACKEND_URL}${url}` : url);

/** A sentence to show for a rejected action, taken from the API when it sends one. */
export const shopProblem = (error) => {
  const detail = error?.response?.data?.detail;
  if (typeof detail === "string" && detail.trim()) return detail;
  if (error?.response?.status === 404) return "That link is not valid. Ask us for a fresh one.";
  return "We couldn’t reach your prices just now. Try again in a moment.";
};
