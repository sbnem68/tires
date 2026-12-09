export const NEED_TO_PACKAGE = { buy_2_tires: "pair", buy_4_tires: "set_of_4" };
export const packageForNeed = (need) => NEED_TO_PACKAGE[need] || null;

export const formatPrice = (cents) => `$${(cents / 100).toLocaleString("en-CA", { maximumFractionDigits: 2 })}`;

// "Set of 4 — Goodyear 205/55R16 $570 all-in"
export const offerTitle = (offer) =>
  `${offer.package_label} — ${offer.brand} ${offer.tire_size} ${formatPrice(offer.price_all_in_cents)} all-in`;
