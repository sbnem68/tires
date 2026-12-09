/**
 * Who answers, and how fast.
 *
 * A driver looking at a set of tires on a Tuesday afternoon is weighing "ask" against "phone the shop
 * myself". What tips it is knowing that a person is on the other end and roughly how long they will
 * wait, so the card that offers the ask says it, and the last screen before they type says it again.
 *
 * One promise, in one module, so the offer card and the ask can never advertise two different speeds.
 * The name comes from the build so a different operator does not mean a code change, and the sentence
 * deliberately promises only our own reply: never stock, never a slot, never the shop's speed.
 */
const configured = (process.env.REACT_APP_DESK_NAME || "").trim();

export const DESK_NAME = configured || "Sam";

export const DESK_PROMISE = `${DESK_NAME} answers these personally, usually within the hour, 9am-6pm.`;
