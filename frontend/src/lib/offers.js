export const NEED_TO_PACKAGE = { buy_2_tires: "pair", buy_4_tires: "set_of_4" };

/** The wizard stores `buy_2` / `buy_4`; the public matcher expects `buy_2_tires` / `buy_4_tires`. */
export const WIZARD_NEED_TO_API = { buy_2: "buy_2_tires", buy_4: "buy_4_tires" };

/** Wizard need -> the need value the public API accepts, or null when the need cannot match an offer. */
export const apiNeedFor = (need) => WIZARD_NEED_TO_API[need] || (NEED_TO_PACKAGE[need] ? need : null);

export const packageForNeed = (need) => NEED_TO_PACKAGE[apiNeedFor(need)] || null;

export const formatPrice = (cents) => `$${(cents / 100).toLocaleString("en-CA", { maximumFractionDigits: 2 })}`;

// "Set of 4 — Goodyear 205/55R16". The price is deliberately not part of the heading: the card shows
// it once, large, in its own block so the number is not read twice.
export const offerTitle = (offer) => `${offer.package_label} — ${offer.brand} ${offer.tire_size}`;

// "Set of 4 — Goodyear 205/55R16 — $570 all-in", for contexts without the price block (titles, a11y).
export const offerFullTitle = (offer) => `${offerTitle(offer)} — ${formatPrice(offer.price_all_in_cents)} all-in`;

// How current a price is. The backend only returns offers the shop has stood behind inside the window,
// so this is a trust line, not a warning: it says who checked and when, and never implies stock.
export const freshnessLine = (offer) => {
  const confirmedAt = offer?.freshness?.confirmed_at || offer?.confirmed_at;
  if (!confirmedAt) return null;
  const checked = new Date(confirmedAt);
  if (Number.isNaN(checked.getTime())) return null;
  const days = Math.floor((Date.now() - checked.getTime()) / 86400000);
  if (days <= 0) return "Confirmed by the shop today";
  if (days === 1) return "Confirmed by the shop yesterday";
  if (days < 7) return `Confirmed by the shop ${days} days ago`;
  return "Confirmed by the shop this week";
};
