import axios from "axios";

// Kept out of lib/api.js so the wizard's API client stays read-only (guarded by TireMatchPage test 15).
const BACKEND_URL = process.env.REACT_APP_BACKEND_URL?.replace(/\/+$/, "");
const API = BACKEND_URL ? `${BACKEND_URL}/api` : "/api";

export const fetchPublicOffers = ({ city, need, size, condition, maxPriceCents, tireType, shop }) =>
  axios.get(`${API}/public/offers`, {
    params: {
      city,
      need,
      size,
      ...(condition ? { condition } : {}),
      ...(maxPriceCents ? { max_price: Math.floor(maxPriceCents / 100) } : {}),
      ...(tireType && tireType !== "any" ? { tire_type: tireType } : {}),
      ...(shop ? { shop } : {}),
    },
  }).then((r) => {
    const list = Array.isArray(r.data?.offers) ? r.data.offers : [];
    list.unconfirmedMatchCount = Number(r.data?.unconfirmed_match_count || 0);
    return list;
  });

export const fetchCityOffers = (citySlug, { packageType, condition, size, tireType, shop, limit } = {}) =>
  axios.get(`${API}/public/cities/${encodeURIComponent(citySlug)}/offers`, {
    params: {
      ...(packageType ? { package: packageType } : {}),
      ...(condition ? { condition } : {}),
      ...(size ? { size } : {}),
      ...(tireType && tireType !== "any" ? { tire_type: tireType } : {}),
      ...(shop ? { shop } : {}),
      ...(limit ? { limit } : {}),
    },
  }).then((r) => r.data);

export const fetchPublicShop = (citySlug, shopSlug) =>
  axios.get(`${API}/public/cities/${encodeURIComponent(citySlug)}/shops/${encodeURIComponent(shopSlug)}`).then((r) => r.data);

// Admin intake (bearer token, kept in memory only). The database stays the source of truth.
const admin = (token) => ({ headers: { Authorization: `Bearer ${token}` } });
export const adminImportCsv = (token, csvText, confirm) =>
  axios.post(`${API}/admin/offers/import`, csvText, {
    ...admin(token), params: { confirm }, headers: { ...admin(token).headers, "Content-Type": "text/csv" },
  }).then((r) => r.data);
export const adminListOffers = (token, status = "") =>
  axios.get(`${API}/admin/offers`, { ...admin(token), params: status ? { status } : {} }).then((r) => r.data.offers);
export const adminPublishOffer = (token, id) => axios.post(`${API}/admin/offers/${id}/publish`, null, admin(token)).then((r) => r.data);
export const adminPauseOffer = (token, id) => axios.post(`${API}/admin/offers/${id}/pause`, null, admin(token)).then((r) => r.data);
export const adminConfirmOffer = (token, id) => axios.post(`${API}/admin/offers/${id}/confirm`, null, admin(token)).then((r) => r.data);

// Offer photographs (Checkpoint 8). The shop sends pictures of the set it is offering; the operator
// attaches them here. Uploads are re-encoded and shrunk by the backend before they are stored.
export const adminListOfferPhotos = (token, offerId) =>
  axios.get(`${API}/admin/offers/${offerId}/photos`, admin(token)).then((r) => r.data);
export const adminUploadOfferPhoto = (token, offerId, file, caption = "") => {
  const body = new FormData();
  body.append("file", file);
  body.append("caption", caption);
  return axios.post(`${API}/admin/offers/${offerId}/photos`, body, admin(token)).then((r) => r.data);
};
export const adminDeleteOfferPhoto = (token, offerId, photoId) =>
  axios.delete(`${API}/admin/offers/${offerId}/photos/${photoId}`, admin(token)).then((r) => r.data);
export const adminOrderOfferPhotos = (token, offerId, photoIds) =>
  axios.post(`${API}/admin/offers/${offerId}/photos/order`, { photo_ids: photoIds }, admin(token)).then((r) => r.data);
