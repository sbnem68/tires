import { useEffect, useMemo, useState } from "react";
import { useParams } from "react-router-dom";
import { ComingSoonHero, LiveHero, PausedHero } from "@/components/site/CityHero";
import { CityOfferWall } from "@/components/site/CityOfferWall";
import { PageShell } from "@/components/site/PageShell";
import { Faq, HowItWorks } from "@/components/site/Sections";
import { Seo } from "@/components/site/Seo";
import { useSite } from "@/context/SiteContext";
import { sizeToSlug, slugToSize } from "@/lib/offers";
import NotFoundPage from "@/pages/NotFoundPage";

const HEROES = { live: LiveHero, coming_soon: ComingSoonHero, paused: PausedHero };

export default function CityPage() {
  const { citySlug, sizeSlug } = useParams();
  const { loading, error, reload, findCity, stateOf, previewState, selectCity } = useSite();
  const [liveOffers, setLiveOffers] = useState([]);
  const city = findCity(citySlug);
  const activeSize = sizeSlug ? slugToSize(sizeSlug) : "";

  // Visiting a city page selects that city. Attribution is stored separately and is not touched.
  useEffect(() => {
    if (city) selectCity(city.slug);
  }, [city, selectCity]);

  const jsonLd = useMemo(() => {
    if (!city || stateOf(city) !== "live") return null;
    const subareas = (city.subareas || []).map((s) => s.name).filter(Boolean);
    const areas = [city.name, ...subareas].slice(0, 12);
    const matching = activeSize
      ? liveOffers.filter((o) => o.tire_size === activeSize)
      : liveOffers;
    return {
      "@context": "https://schema.org",
      "@type": "CollectionPage",
      name: activeSize
        ? `${activeSize} Tires Installed in ${city.name}, ${city.province_code}`
        : `Tires Installed in ${city.name}, ${city.province_code}`,
      about: areas.map((area) => ({
        "@type": "Place",
        name: `${area}, ${city.province_code}`,
      })),
      ...(matching.length > 0
        ? {
            mainEntity: {
              "@type": "ItemList",
              numberOfItems: matching.length,
              itemListElement: matching.slice(0, 12).map((o, idx) => ({
                "@type": "Offer",
                position: idx + 1,
                name: `${o.package_label} ${o.tire_size} ${o.brand} (${o.condition})`,
                priceCurrency: "CAD",
                price: ((o.price_all_in_cents || 0) / 100).toFixed(2),
                seller: { "@type": "AutoRepair", name: o.shop_name },
              })),
            },
          }
        : {}),
    };
  }, [city, stateOf, activeSize, liveOffers]);

  if (loading || error) {
    return (
      <PageShell>
        <Seo title="Tires4Today" indexable={false} />
        <div className="t4t-container py-16" data-testid={error ? "city-error" : "city-loading"}>
          {error ? (
            <div className="rounded-xl border bg-card p-6 text-sm">
              We couldn&rsquo;t load this page.{" "}
              <button type="button" className="font-semibold text-[hsl(var(--t4t-cta))] underline" onClick={reload} data-testid="city-retry-button">
                Try again
              </button>
            </div>
          ) : (
            <div className="h-72 animate-pulse rounded-2xl border bg-muted" />
          )}
        </div>
      </PageShell>
    );
  }

  // Unlisted cities (the other 25), unknown slugs, or malformed size slugs have no public page.
  if (!city || (sizeSlug && !activeSize)) return <NotFoundPage />;

  const state = stateOf(city);
  const Hero = HEROES[state];
  const isLive = state === "live";
  const subareaNames = (city.subareas || []).map((s) => s.name).filter(Boolean).slice(0, 6);
  const areaPhrase = subareaNames.length > 0 ? ` Serving ${subareaNames.join(", ")}.` : "";
  const canonicalPath = activeSize
    ? `/${city.slug}/tires/${sizeToSlug(activeSize)}`
    : `/${city.slug}`;
  const firstPhoto = liveOffers.find((o) => o.photos?.length > 0)?.photos?.[0]?.url || null;
  // Index only a genuinely live, approved city. A staging preview is never indexable.
  const indexable = city.indexable && isLive && !previewState;

  return (
    <PageShell city={city}>
      <Seo
        title={
          isLive
            ? activeSize
              ? `${activeSize} Tires Installed in ${city.name}, ${city.province_code}`
              : `Tires Installed in ${city.name}, ${city.province_code}`
            : `Tires4Today in ${city.name}`
        }
        description={
          isLive
            ? activeSize
              ? `Compare ${activeSize} new and used tires installed all-in in ${city.name}, ${city.province_code} — tires, mounting, balancing, disposal, and taxes included.${areaPhrase}`
              : `All-season, winter, and used tires installed in ${city.name}, ${city.province_code}. Real all-in prices including tires, mounting, balancing, disposal, and taxes.${areaPhrase}`
            : `Tires4Today is not taking tire-match requests in ${city.name} yet.`
        }
        indexable={indexable}
        path={canonicalPath}
        ogImage={isLive ? firstPhoto : null}
        jsonLd={jsonLd}
      />
      <div
        data-testid="city-page"
        data-city-slug={city.slug}
        data-city-state={state}
        data-city-size={activeSize || undefined}
      >
        <Hero city={city} activeSize={activeSize} />
        {isLive && (
          <CityOfferWall
            city={city}
            activeSize={activeSize}
            onOffersLoaded={setLiveOffers}
          />
        )}
        <HowItWorks />
        <Faq />
      </div>
    </PageShell>
  );
}
