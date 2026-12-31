import { useEffect } from "react";
import { useLocation, useNavigationType } from "react-router-dom";
import { focusQuietly, landAt } from "@/lib/landing";

/**
 * The browser's landing rules, restored for a page that never reloads.
 *
 * Three rules, and they are the ones a reader already expects from every ordinary web page:
 *
 * 1. A new destination starts at its top. Without this, tapping "Partner terms" at the bottom of the
 *    home page opens the terms page at the same offset — mid-page, with the section the link named
 *    somewhere above the screen, and the reader scrolling to find it.
 * 2. A link that names a section starts at that section, not at the top of the page it lives on.
 *    `#shops` is the case in the wild: five separate links promise the partner section and only the
 *    address bar knew about it.
 * 3. Back returns to where the reader was, not to the top. That is the one rule the browser performs
 *    for itself on a real page load, so dropping it would make the fix a trade rather than a repair.
 *
 * The scroll offset for each entry is kept in memory for the life of the tab and nowhere else: no
 * storage, no cookie, nothing that outlives the visit. A position it never saw is simply a top.
 */
const positions = new Map();

const targetFor = (hash) => {
  const id = hash ? decodeURIComponent(hash.replace(/^#/, "")) : "";
  return id ? document.getElementById(id) : null;
};

export const ScrollManager = () => {
  const location = useLocation();
  const navigationType = useNavigationType();

  // Back and forward are the one case the browser would handle for us; taking the wheel keeps a single
  // owner of the scroll position, which is what stops the two from fighting on a slow phone.
  useEffect(() => {
    if (typeof window === "undefined" || !("scrollRestoration" in window.history)) return undefined;
    const previous = window.history.scrollRestoration;
    window.history.scrollRestoration = "manual";
    return () => {
      window.history.scrollRestoration = previous;
    };
  }, []);

  // Remember where the reader is on the entry they are on, so Back can put them back.
  useEffect(() => {
    if (typeof window === "undefined") return undefined;
    const remember = () => positions.set(location.key, window.scrollY);
    window.addEventListener("scroll", remember, { passive: true });
    return () => window.removeEventListener("scroll", remember);
  }, [location.key]);

  // Decide where this entry starts.
  useEffect(() => {
    if (typeof window === "undefined") return;

    if (navigationType === "POP" && positions.has(location.key)) {
      window.scrollTo(0, positions.get(location.key));
      return;
    }

    if (location.hash) {
      const target = targetFor(location.hash);
      if (target) {
        landAt(target);
        focusQuietly(target);
        return;
      }
      // The link named a section this page does not have. Starting at the top of the page it does have
      // is still a known place to be, which is better than leaving the reader wherever they were.
    }

    window.scrollTo(0, 0);
  }, [location.key, location.hash, navigationType]);

  return null;
};
