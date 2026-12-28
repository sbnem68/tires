import React, { act } from "react";
import { createRoot } from "react-dom/client";
import { Seo } from "@/components/site/Seo";
import { fetchPublicConfig } from "@/lib/api";
import { resetSiteAddress } from "@/lib/siteAddress";

jest.mock("@/lib/api", () => ({ fetchPublicConfig: jest.fn() }));

/**
 * The canonical address a page names.
 *
 * The site answers on more than one domain, so a canonical built from whichever host the visitor
 * arrived on makes each domain vouch for itself and neither consolidates with the other. These tests
 * hold the fix: the address comes from the one stored value the product already uses for every emailed
 * link, and a site with no stored address keeps naming its own rather than inventing one.
 *
 * The resolved address is remembered for the life of the page, by design - one request per page load,
 * however many pages ask - so each test forgets it rather than inheriting the last answer.
 */

const canonical = () => document.head.querySelector('link[rel="canonical"]')?.getAttribute("href");
const robots = () => document.head.querySelector('meta[name="robots"]')?.getAttribute("content");

const flush = async () => {
  await act(async () => { await Promise.resolve(); });
  await act(async () => { await Promise.resolve(); });
};

const render = async (props, config) => {
  if (config instanceof Error) fetchPublicConfig.mockRejectedValue(config);
  else fetchPublicConfig.mockResolvedValue(config);
  const host = document.createElement("div");
  document.body.appendChild(host);
  const root = createRoot(host);
  await act(async () => { root.render(<Seo {...props} />); });
  await flush();
  return root;
};

beforeEach(() => {
  jest.clearAllMocks();
  resetSiteAddress();
  document.head.querySelectorAll('link[rel="canonical"]').forEach((tag) => tag.remove());
  document.head.querySelectorAll('meta[name="robots"]').forEach((tag) => tag.remove());
});

test("a page names the site's own address, not the domain the visitor arrived on", async () => {
  const root = await render(
    { title: "Winter tires", description: "All-in prices", indexable: true, path: "/tires" },
    { site_url: "https://tires4today.ca", preview_enabled: false }
  );
  expect(canonical()).toBe("https://tires4today.ca/tires");
  await act(async () => { root.unmount(); });
});

test("a stored address with a trailing slash does not become a double slash", async () => {
  const root = await render({ path: "/tires" }, { site_url: "https://tires4today.ca/" });
  expect(canonical()).toBe("https://tires4today.ca/tires");
  await act(async () => { root.unmount(); });
});

test("with no stored address a page names its own, as it did before", async () => {
  const root = await render({ path: "/tires" }, { site_url: "" });
  expect(canonical()).toBe(`${window.location.origin}/tires`);
  await act(async () => { root.unmount(); });
});

test("a config that cannot be read leaves the page usable and naming its own address", async () => {
  const root = await render({ title: "Tires", path: "/tires" }, new Error("network down"));
  expect(canonical()).toBe(`${window.location.origin}/tires`);
  expect(document.title).toBe("Tires | Tires4Today");
  // Still closed to indexing, which is the default and must survive a failed lookup.
  expect(robots()).toBe("noindex, nofollow");
  await act(async () => { root.unmount(); });
});

test("the path defaults to the page's own address when none is given", async () => {
  const root = await render({}, { site_url: "https://tires4today.ca" });
  expect(canonical()).toBe(`https://tires4today.ca${window.location.pathname}`);
  await act(async () => { root.unmount(); });
});

test("one request answers every page, not one per page", async () => {
  fetchPublicConfig.mockResolvedValue({ site_url: "https://tires4today.ca" });
  const first = document.createElement("div");
  const second = document.createElement("div");
  document.body.append(first, second);
  const a = createRoot(first);
  const b = createRoot(second);
  await act(async () => { a.render(<Seo path="/one" />); });
  await flush();
  await act(async () => { b.render(<Seo path="/two" />); });
  await flush();
  expect(fetchPublicConfig).toHaveBeenCalledTimes(1);
  expect(canonical()).toBe("https://tires4today.ca/two");
  await act(async () => { a.unmount(); b.unmount(); });
});

test("emits Open Graph image and Schema.org JSON-LD and removes JSON-LD on unmount", async () => {
  const root = await render(
    {
      title: "Steel City Tires",
      description: "Verified all-in offers",
      indexable: true,
      path: "/hamilton/shops/steel-city",
      ogImage: "/api/public/offers/1/photos/2",
      jsonLd: { "@context": "https://schema.org", "@type": "AutoRepair", name: "Steel City Tires" },
    },
    { site_url: "https://tires4today.ca", preview_enabled: false },
  );

  expect(document.head.querySelector('meta[property="og:image"]')?.getAttribute("content")).toBe(
    "https://tires4today.ca/api/public/offers/1/photos/2",
  );
  const ld = document.head.querySelector('script[type="application/ld+json"][data-t4t-seo="true"]');
  expect(ld).not.toBeNull();
  expect(ld.textContent).toContain("Steel City Tires");

  await act(async () => { root.unmount(); });
  expect(document.head.querySelector('script[type="application/ld+json"][data-t4t-seo="true"]')).toBeNull();
});
