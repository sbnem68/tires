/**
 * The four beats of a shop's first ten minutes, in the order they are walked.
 *
 * Shared by the wizard that asks them (`ShopStartPage`) and the nudge on the shop's own page that
 * says how far the shop has got. One list, so the two cannot name the same step differently or
 * disagree about how many there are (AG-0124).
 */
export const SHOP_STEPS = [
  { step: 1, kicker: "One", title: "What does a set go for here?" },
  { step: 2, kicker: "Two", title: "Put your first price up" },
  { step: 3, kicker: "Three", title: "One tap a week keeps it true" },
  { step: 4, kicker: "Four", title: "What lands in your inbox" },
];
