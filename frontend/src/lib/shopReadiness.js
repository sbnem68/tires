// What "ready" means for a shop, in one place so the list and the shop's own page cannot disagree.
//
// The repository has no written acceptance criteria for the readiness check (AG-0138 recorded that), so
// this is deliberately built only from facts the API already returns and the product model already
// requires: a shop can act on prices, has room to take a car, has a price a driver can actually see, and
// can be reached by email when a driver asks. Nothing here is a score, a threshold or an invented number.
export const READINESS_GATES = [
  {
    key: "link",
    short: "No link yet",
    label: "A link the shop can open",
    why: "Nobody at the shop can add or change a price until it has its link.",
    ok: (shop) => Boolean(shop?.has_intake_link),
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
    why: "Without an address an ask cannot be emailed to the shop, and the weekly receipt cannot be sent.",
    ok: (shop) => Boolean(shop?.email),
  },
];

export function readiness(shop) {
  const gates = READINESS_GATES.map((gate) => ({
    key: gate.key,
    short: gate.short,
    label: gate.label,
    why: gate.why,
    ok: gate.ok(shop),
  }));
  const missing = gates.filter((gate) => !gate.ok);
  return { ready: missing.length === 0, gates, missing, passed: gates.length - missing.length };
}
