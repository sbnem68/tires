import { formatPrice } from "@/lib/offers";
import { guessTireSize } from "@/lib/tireMatchWizard";

/**
 * Shared helpers for the shop's 4-slot Marketplace rack board and photo-first listing composer.
 *
 * Kept pure and dependency-light so ShopPage and ShopStartPage share the exact same brand inference,
 * Ontario quick-pick sizes, tread/rim note chips, live counter-keep math, and 1-tap share copy.
 */

export const POPULAR_BRANDS = [
  "Michelin",
  "Bridgestone",
  "Goodyear",
  "Continental",
  "Toyo",
  "Hankook",
  "Firestone",
  "BFGoodrich",
  "Pirelli",
  "Yokohama",
  "Falken",
  "Cooper",
];

const WELL_KNOWN_BRANDS = new Set([
  "michelin",
  "bridgestone",
  "goodyear",
  "continental",
  "pirelli",
  "bfgoodrich",
  "bf goodrich",
  "toyo",
  "hankook",
  "firestone",
  "yokohama",
  "dunlop",
  "cooper",
  "falken",
  "kumho",
  "nokian",
  "general",
  "general tire",
  "uniroyal",
  "kelly",
  "nexen",
  "nitto",
  "hercules",
  "sumitomo",
]);

export function inferBrandTier(brand = "") {
  const normalized = String(brand || "").trim().toLowerCase().replace(/\s+/g, " ");
  if (!normalized) return "well_known";
  if (WELL_KNOWN_BRANDS.has(normalized)) return "well_known";
  for (const known of WELL_KNOWN_BRANDS) {
    if (normalized.startsWith(`${known} `)) return "well_known";
  }
  return "semi_known";
}

export const COMMON_RACK_SIZES = [
  "205/55R16",
  "225/65R17",
  "215/60R16",
  "215/55R17",
  "235/65R18",
  "265/70R17",
];

export const QUICK_NOTE_CHIPS = {
  used: [
    '9/32" (~90% tread)',
    '8/32" (~80% tread)',
    '7/32" (~70% tread)',
    "Mounted on rims",
    "Matched set",
  ],
  new: [
    "Brand new in stock",
    "Same-day install",
    "Mounted on rims",
    "Recent DOT",
  ],
};

export function formatTireSizeInput(raw = "") {
  const guessed = guessTireSize(raw);
  return guessed || String(raw || "").trim().toUpperCase();
}

export function appendQuickNote(existing = "", chip = "") {
  const current = String(existing || "").trim();
  const addition = String(chip || "").trim();
  if (!addition) return current;
  if (current.toLowerCase().includes(addition.toLowerCase())) return current;
  const next = current ? `${current}, ${addition}` : addition;
  return next.slice(0, 200);
}

export function parsePriceCents(raw) {
  if (raw === null || raw === undefined || raw === "") return 0;
  const cleaned = String(raw).replace(/[$,\s]/g, "");
  const num = Number(cleaned);
  if (!Number.isFinite(num) || num <= 0) return 0;
  return Math.round(num * 100);
}

export function estimateShopKeep(priceInput, packageType = "set_of_4", terms = null) {
  const grossCents = parsePriceCents(priceInput);
  if (grossCents <= 0) return null;
  const defaultFee = packageType === "pair" ? 2000 : 3500;
  const rawFee = packageType === "pair" ? terms?.fee_pair_cents : terms?.fee_set_cents;
  const feeCents = rawFee === null || rawFee === undefined ? defaultFee : Number(rawFee);
  return {
    grossCents,
    feeCents,
    keepCents: Math.max(0, grossCents - feeCents),
  };
}

const SLOT_HOLDING_STATES = new Set(["live", "expiring", "unconfirmed", "draft"]);

/**
 * Organizes the shop's offers into its visual 4-slot rack board (2 Pairs + 2 Sets of 4 by default).
 * Never drops extra or legacy offers: slots past the standard cap still render cleanly in the main list.
 */
export function buildFourSlotBoard(offers = [], capacity = null) {
  const perPackage = capacity?.per_package_cap || 2;
  const holding = offers.filter((o) => SLOT_HOLDING_STATES.has(o.state));
  const pairs = holding.filter((o) => o.package_type === "pair");
  const sets = holding.filter((o) => o.package_type === "set_of_4");

  const makeSlots = (items, packageType, label) => {
    const count = Math.max(perPackage, items.length);
    const slots = [];
    for (let i = 0; i < count; i += 1) {
      slots.push({
        key: `${packageType}-${i + 1}`,
        slotNumber: i + 1,
        packageType,
        slotLabel: `${label} #${i + 1}`,
        offer: items[i] || null,
      });
    }
    return slots;
  };

  return {
    pairSlots: makeSlots(pairs, "pair", "Pair"),
    setSlots: makeSlots(sets, "set_of_4", "Set of 4"),
  };
}

/**
 * Builds a clean, ready-to-paste Facebook / Kijiji / Google Business Profile post featuring the
 * shop's active offers and its $0-fee own customer link.
 */
export function buildShopSharePost({ shopName, city, offers = [], driverLink = "" }) {
  const active = offers.filter((o) => o.state === "live" || o.state === "expiring");
  const source = active.length > 0 ? active : offers.filter((o) => SLOT_HOLDING_STATES.has(o.state));
  const lines = [
    `${shopName || "Our shop"} — featured tires in stock & installed all-in${city ? ` (${city})` : ""}:`,
    "",
  ];
  if (source.length === 0) {
    lines.push("• Ask us for current pairs & sets of 4 installed all-in (tires, mounting, balancing, disposal & tax).");
  } else {
    source.slice(0, 4).forEach((o) => {
      const cond = o.condition === "used" ? "Used" : "New";
      const note = o.availability_note ? ` — ${o.availability_note}` : "";
      lines.push(
        `• ${o.package_label} ${o.tire_size || ""} ${o.brand} (${cond}) — ${formatPrice(o.price_all_in_cents)} installed all-in${note}`
      );
    });
  }
  lines.push("");
  lines.push("Price includes tires, mounting, balancing, disposal & tax.");
  if (driverLink) {
    lines.push(`See photos & request install: ${driverLink}`);
  }
  return lines.join("\n");
}
