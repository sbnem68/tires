import { useEffect } from "react";
import { loadSiteAddress, siteAddress } from "@/lib/siteAddress";

const SITE_NAME = "Tires4Today";

const upsertMeta = (name, content, attr = "name") => {
  let tag = document.head.querySelector(`meta[${attr}="${name}"]`);
  if (!tag) {
    tag = document.createElement("meta");
    tag.setAttribute(attr, name);
    document.head.appendChild(tag);
  }
  tag.setAttribute("content", content);
};

const removeMeta = (name, attr = "name") => {
  document.head.querySelectorAll(`meta[${attr}="${name}"]`).forEach((tag) => tag.remove());
};

const upsertCanonical = (href) => {
  let tag = document.head.querySelector('link[rel="canonical"]');
  if (!tag) {
    tag = document.createElement("link");
    tag.setAttribute("rel", "canonical");
    document.head.appendChild(tag);
  }
  tag.setAttribute("href", href);
};

const upsertJsonLd = (data) => {
  const existing = document.head.querySelector('script[type="application/ld+json"][data-t4t-seo="true"]');
  if (!data) {
    if (existing) existing.remove();
    return;
  }
  const script = existing || document.createElement("script");
  script.setAttribute("type", "application/ld+json");
  script.setAttribute("data-t4t-seo", "true");
  script.textContent = JSON.stringify(data);
  if (!existing) document.head.appendChild(script);
};

/**
 * Per-page SEO control. `indexable` must be explicitly true to allow indexing;
 * everything else (including while loading) is noindex. index.html also ships noindex by default
 * (hydrated dynamically by the server on public launch routes when SITE_INDEXING_ENABLED is on).
 *
 * The canonical names the site's own address, read from the one stored value every emailed link is
 * built from, rather than the host this visitor happens to be on - see `siteAddress`.
 */
export const Seo = ({
  title,
  description,
  indexable = false,
  path,
  ogType = "website",
  ogImage = null,
  jsonLd = null,
}) => {
  const jsonLdString = jsonLd ? JSON.stringify(jsonLd) : "";

  useEffect(() => {
    const fullTitle = title ? `${title} | ${SITE_NAME}` : SITE_NAME;
    document.title = fullTitle;
    if (description) upsertMeta("description", description);
    upsertMeta("robots", indexable ? "index, follow" : "noindex, nofollow");

    const address = () => `${siteAddress().url || window.location.origin}${path ?? window.location.pathname}`;
    const syncOriginTags = () => {
      const canonicalUrl = address();
      upsertCanonical(canonicalUrl);
      upsertMeta("og:url", canonicalUrl, "property");
      if (ogImage) {
        const imageHref = ogImage.startsWith("http")
          ? ogImage
          : `${siteAddress().url || window.location.origin}${ogImage}`;
        upsertMeta("og:image", imageHref, "property");
      } else {
        removeMeta("og:image", "property");
      }
    };

    upsertMeta("og:site_name", SITE_NAME, "property");
    upsertMeta("og:type", ogType, "property");
    upsertMeta("og:title", fullTitle, "property");
    if (description) upsertMeta("og:description", description, "property");
    syncOriginTags();

    if (!siteAddress().known) {
      loadSiteAddress().then((url) => {
        if (url) syncOriginTags();
      });
    }

    upsertJsonLd(jsonLdString ? JSON.parse(jsonLdString) : null);
    return () => {
      upsertJsonLd(null);
    };
  }, [title, description, indexable, path, ogType, ogImage, jsonLdString]);

  return null;
};
