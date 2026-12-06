import axios from "axios";

const BACKEND_URL = (process.env.REACT_APP_BACKEND_URL || "").replace(/\/+$/, "");
const API = `${BACKEND_URL}/api`;

export const fetchPublicConfig = () => axios.get(`${API}/public/config`).then((r) => r.data);
export const fetchLocations = () => axios.get(`${API}/public/locations`).then((r) => r.data.cities);
export const fetchHealth = () => axios.get(`${API}/health`).then((r) => r.data);
export const fetchArchitecture = () => axios.get(`${API}/system/architecture`).then((r) => r.data);
export const fetchOffers = (city, { packageType, size } = {}) =>
  axios
    .get(`${API}/public/offers`, { params: { city, package: packageType || undefined, size: size || undefined } })
    .then((r) => r.data);
