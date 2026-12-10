// Pictures a shop takes on its own phone (AG-0115).
//
// A phone photo is 3-6 MB and the server keeps at most a 1600px JPEG of it anyway (backend/photos.py
// re-encodes every upload, which also strips EXIF and the GPS position). Shrinking in the browser first
// means a counter on mobile data sends ~300 KB instead of 5 MB per picture, so "Take photos" finishes
// while the customer is still at the counter. If the browser cannot decode the file here (an old
// browser, a format the canvas does not read), the original is sent and the server decides - the
// shrink is an optimisation, never a gate.

export const MAX_EDGE = 1600;
const QUALITY = 0.85;

const loadImage = (file) =>
  new Promise((resolve, reject) => {
    const url = URL.createObjectURL(file);
    const img = new Image();
    img.onload = () => resolve({ img, url });
    img.onerror = () => {
      URL.revokeObjectURL(url);
      reject(new Error("unreadable"));
    };
    img.src = url;
  });

/** A JPEG blob no larger than MAX_EDGE on its long side, or the original file when that is not possible. */
export async function shrinkPhoto(file) {
  if (!file || typeof document === "undefined" || typeof URL?.createObjectURL !== "function") return file;
  try {
    const { img, url } = await loadImage(file);
    const scale = Math.min(1, MAX_EDGE / Math.max(img.naturalWidth || 1, img.naturalHeight || 1));
    const canvas = document.createElement("canvas");
    canvas.width = Math.round((img.naturalWidth || 1) * scale);
    canvas.height = Math.round((img.naturalHeight || 1) * scale);
    const ctx = canvas.getContext("2d");
    if (!ctx) {
      URL.revokeObjectURL(url);
      return file;
    }
    ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
    URL.revokeObjectURL(url);
    const blob = await new Promise((resolve) => canvas.toBlob(resolve, "image/jpeg", QUALITY));
    return blob && blob.size > 0 ? blob : file;
  } catch {
    return file;
  }
}

// The same size shape the backend accepts (offers.normalize_size): 205/55R16, 205 55 16, 205/55ZR16.
const SIZE = /^(\d{3})[/-]?(\d{2})(?:Z?R|[/-])?(\d{2})$/;

export function normalizeSize(value) {
  const match = SIZE.exec(String(value || "").toUpperCase().replace(/\s+/g, ""));
  if (!match) return "";
  const [w, r, rim] = match.slice(1).map(Number);
  if (w < 125 || w > 355 || r < 20 || r > 90 || rim < 12 || rim > 26) return "";
  return `${w}/${r}R${rim}`;
}

/** "$680", "680.00", "1,240" -> integer cents, or 0 when it is not a price. */
export function priceToCents(value) {
  const text = String(value || "").replace(/[$,\s]/g, "");
  if (!text) return 0;
  const amount = Number(text);
  return Number.isFinite(amount) && amount > 0 ? Math.round(amount * 100) : 0;
}

/** The brand tier the backend would pick for a brand (intake.guess_brand_tier), for the preview. */
export function guessBrandTier(brand, wellKnown = []) {
  const name = String(brand || "").trim().toLowerCase();
  if (!name) return "well_known";
  return wellKnown.some((known) => name.startsWith(String(known).toLowerCase())) ? "well_known" : "semi_known";
}
