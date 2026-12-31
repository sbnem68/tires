/**
 * Where a screen starts.
 *
 * A single-page app never loads a document, so the browser's own landing rules never run: a new route
 * keeps the previous page's scroll offset, and a `#fragment` link scrolls nowhere, because only a
 * document load performs fragment navigation. Each surface had answered that for itself, differently —
 * two wizard steps focused their heading, four did nothing, and one screen scrolled itself — so the
 * same reader arriving at the same kind of screen landed somewhere different depending on which door
 * they came through. A shop following "Read partner terms" is the clearest case: the link names the
 * partner section, and the page opened at the top so the shop had to hunt for it.
 *
 * These two functions are that answer, once, for every screen:
 *
 * - `landAt` puts a block's first line at the top of the readable viewport. The offset that clears the
 *   sticky header lives in `index.css` as `scroll-padding-top`, so a native anchor jump, a scripted
 *   scroll and a browser fragment navigation all agree on where "the top" is.
 * - `focusQuietly` moves the reader's focus with their eyes without a second scroll, so a keyboard or
 *   screen-reader user continues from the new content instead of from the link they just left.
 */

/** Honour the reader's motion preference; anything else animates only when asked to. */
export const prefersReducedMotion = () => {
  if (typeof window === "undefined" || typeof window.matchMedia !== "function") return false;
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches === true;
};

/** Scroll so the element's top edge sits at the top of the readable viewport. */
export const landAt = (element, { smooth = false } = {}) => {
  if (!element || typeof element.scrollIntoView !== "function") return false;
  element.scrollIntoView({
    block: "start",
    behavior: smooth && !prefersReducedMotion() ? "smooth" : "auto",
  });
  return true;
};

/** Move focus to an element without letting the browser scroll the page again. */
export const focusQuietly = (element) => {
  if (!element || typeof element.focus !== "function") return false;
  if (!element.hasAttribute("tabindex")) element.setAttribute("tabindex", "-1");
  element.focus({ preventScroll: true });
  return true;
};
