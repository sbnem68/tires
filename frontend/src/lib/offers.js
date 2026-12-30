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

// How current a price is. The backend only returns offers the shop stood behind inside its active
// 7-day window, so while a pair or set is still on the rack it presents each day as today's active
// offer rather than aging into "4 days ago" mid-week. Never invents a stamp or claims locked stock.
export const freshnessLine = (offer) => {
  const confirmedAt = offer?.freshness?.confirmed_at || offer?.confirmed_at;
  if (!confirmedAt) return null;
  const checked = new Date(confirmedAt);
  if (Number.isNaN(checked.getTime())) return null;
  const days = Math.floor((Date.now() - checked.getTime()) / 86400000);
  if (days < 7) return "Active today · confirmed by the shop";
  return "Confirmed by the shop this week";
};

// How many tires a package is, and the words for it. The backend carries the same map; this copy is
// the one a driver reads, and "a pair" or "a set" on its own is where a driver and a shop end up
// counting differently at the counter. Every surface that names a package also names the count.
export const PACKAGE_TIRES = { pair: 2, set_of_4: 4 };
export const PACKAGE_WORD = { pair: "a pair", set_of_4: "a set of four" };

// The same words without the article, for a sentence that already carries one - "this a set of four"
// is not English, and it reached a driver on every four-tire result before this existed. The count
// still travels with the noun, so the reason PACKAGE_WORD carries it is kept.
export const PACKAGE_NOUN = { pair: "pair", set_of_4: "set of four" };

export const tireCountFor = (packageType) => PACKAGE_TIRES[packageType] || null;

/** "2 tires" / "4 tires", for chips, receipts and headings. */
export const tireCountLabel = (packageType) => {
  const count = tireCountFor(packageType);
  return count ? `${count} tires` : null;
};

/** "a pair" / "a set of four" — the word, for sentences that already carry the number. */
export const packageWord = (packageType) => PACKAGE_WORD[packageType] || null;

/** "pair" / "set of four" — the noun alone, for sentences built around "this" or "the". */
export const packageNoun = (packageType) => PACKAGE_NOUN[packageType] || null;

/**
 * When a driver is looking at a pair and the same shop also lists a set of four for the same brand,
 * size and condition, four tires is one line of arithmetic away from being worth it. This finds that
 * offer so the card can say so. Matching is strict on purpose: a different brand or condition is a
 * different tire, and a comparison there would be a claim the product cannot stand behind.
 */
export const fourForLine = (pairOffer, setOffers = []) => {
  if (!pairOffer || pairOffer.package_type !== "pair" || pairOffer.shop_identity_hidden) return null;
  const match = (setOffers || []).find((set) =>
    set?.package_type === "set_of_4" &&
    !set.shop_identity_hidden &&
    set.shop_name === pairOffer.shop_name &&
    set.brand === pairOffer.brand &&
    set.condition === pairOffer.condition &&
    set.tire_size === pairOffer.tire_size
  );
  if (!match) return null;
  const twoPairs = pairOffer.price_all_in_cents * 2;
  const saving = twoPairs - match.price_all_in_cents;
  return {
    set_price_cents: match.price_all_in_cents,
    two_pairs_cents: twoPairs,
    saving_cents: saving > 0 ? saving : 0,
  };
};

/** "205/55R16" -> "205-55r16" for clean, indexable city + size URLs. */
export const sizeToSlug = (size = "") =>
  String(size || "").trim().toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");

/** "205-55r16" -> "205/55R16", or "" when malformed. */
export const slugToSize = (slug = "") => {
  const raw = String(slug || "").trim().toUpperCase();
  if (!raw) return "";
  const match = raw.match(/^(P|LT|ST|T)?-?(\d{3})-(\d{2})([A-Z]{0,2})(\d{2})$/);
  if (!match) return "";
  const [, prefix, w, aspect, letter, rim] = match;
  const width = Number(w);
  const aspectNum = Number(aspect);
  const rimNum = Number(rim);
  if (width < 125 || width > 355 || aspectNum < 20 || aspectNum > 90 || rimNum < 12 || rimNum > 26) {
    return "";
  }
  return `${prefix || ""}${w}/${aspect}${letter || "R"}${rim}`;
};
