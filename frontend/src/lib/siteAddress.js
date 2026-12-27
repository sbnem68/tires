import { fetchPublicConfig } from "@/lib/api";

/**
 * The address this site calls itself.
 *
 * One stored value builds every link the product emails, and the same value is published as `site_url`,
 * so a page can name one canonical address instead of accepting whichever host the visitor arrived on.
 * That matters because the site answers on more than one domain: with the visitor's host in the
 * canonical, each domain vouches for itself and neither consolidates with the other.
 *
 * Kept in one place, and asked once. A page load renders many pages' worth of `Seo`, and none of them
 * should become a request. The answer is remembered for the life of the page, including the answer "no
 * address is stored", so a site without one is not asked again on every navigation.
 *
 * Nothing here guesses: until the answer arrives, and on a site with no stored address, a page names
 * its own address, which is what it did before this existed.
 */

let value = null;
let asked = false;
let request = null;

export const siteAddress = () => ({ known: asked, url: value || "" });

export const loadSiteAddress = () => {
  if (!request) {
    request = fetchPublicConfig()
      .then((config) => String(config?.site_url || "").replace(/\/+$/, ""))
      .catch(() => "")
      .then((url) => {
        value = url;
        asked = true;
        return url;
      });
  }
  return request;
};

/** Forget the answer. For tests, which must not inherit the previous case's site. */
export const resetSiteAddress = () => {
  value = null;
  asked = false;
  request = null;
};
