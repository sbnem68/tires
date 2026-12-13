// What "ready" means for a shop, in one place so the list and the shop's own page cannot disagree.
//
// The repository has no written acceptance criteria for the readiness check (AG-0138 recorded that), so
// this is deliberately built only from facts the API already returns and the product model already
// requires: a shop can act on prices, has room to take a car, has a price a driver can actually see, and
// can be reached by email when a driver asks. Nothing here is a score, a threshold or an invented number.
//
// Two gates defer to the backend for their wording rather than restating it: the price gate uses the
// shop's own `not_showing_reason` when there is one, because `shop_visibility_reason` already names a
// paused or onboarding shop and this screen should not invent different words for the same refusal; and
// the email gate says the ask can still be phoned, because `routing.send_alert` refuses an ask without an
// address but tells the operator a call works and can be recorded as "asked by phone".
// The API returns these as text; a blank or whitespace-only address is no address, which is also what
// `notifications.py` assumes when it strips to decide who to write to.
const text = (value) => (typeof value === "string" ? value.trim() : "");

// The price gate's reason, preferring the sentence the backend already wrote for this shop.
const priceReason = (shop, fallback) => text(shop?.not_showing_reason) || fallback;

export const READINESS_GATES = [
  {
    key: "link",
    short: "No link yet",
    label: "A link the shop can open",
    why: "Nobody at the shop can add or change a price until it has its link.",
    ok: (shop) => shop?.has_intake_link === true || text(shop?.intake_url) !== "",
  },
  {
    key: "capacity",
    short: "No installs a day",
    label: "An install capacity above zero",
    why: "A shop with no capacity shows nothing to drivers, however many prices it holds.",
    ok: (shop) => Number(shop?.install_capacity_per_day || 0) > 0,
  },
  {
    key: "price",
    short: "No price a driver can see",
    label: "At least one price a driver can see",
    why: "A published price, still fresh enough for the public results to show it.",
    ok: (shop) => Number(shop?.showing || 0) > 0,
  },
  {
    key: "email",
    short: "No email",
    label: "An email for the ask and the receipt",
    why: "An ask has to be phoned by hand instead of emailed, and the weekly receipt cannot be sent. A call still reaches the shop, so this is not a dead end.",
    ok: (shop) => text(shop?.email) !== "",
  },
];

export function readiness(shop) {
  const gates = READINESS_GATES.map((gate) => ({
    key: gate.key,
    short: gate.short,
    label: gate.label,
    why: gate.key === "price" ? priceReason(shop, gate.why) : gate.why,
    ok: gate.ok(shop),
  }));
  const missing = gates.filter((gate) => !gate.ok);
  return { ready: missing.length === 0, gates, missing, passed: gates.length - missing.length };
}
