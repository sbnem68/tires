import { useEffect, useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, ArrowRight, Check, MapPin, ShieldCheck, Wrench } from "lucide-react";
import OfferPhotos from "@/components/site/OfferPhotos";
import { PageShell, useCarry } from "@/components/site/PageShell";
import { Seo } from "@/components/site/Seo";
import { useSite } from "@/context/SiteContext";
import { formatPrice, sizeToSlug } from "@/lib/offers";
import { fetchPublicShop } from "@/lib/offersApi";
import NotFoundPage from "@/pages/NotFoundPage";

/**
 * Public SEO Showcase Page for one active partner shop (`/:citySlug/shops/:shopSlug`).
 *
 * Gives every partner shop "one clean link to their shop page" to share on Google Business Profile,
 * Facebook, Kijiji, and their own website — with real tire photos, all-in installed prices, local
 * neighbourhoods served, and Schema.org AutoRepair / OfferCatalog markup.
 *
 * Privacy & §1a guarantees:
 * - Never exposes street address, counter phone, email, or private token before a visit is booked.
 * - Never promises locked stock or online booking: drivers tap "Ask about this set" and the shop
 *   confirms availability first.
 * - Links into Tire Match with `shop={shop.slug}&source=shop_link` so the shop's own customer
 *   traffic always stays $0 referral fee.
 */
export default function PublicShopPage() {
  const { citySlug, shopSlug } = useParams();
  const carry = useCarry();
  const { previewState, selectCity } = useSite();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [notFound, setNotFound] = useState(false);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setNotFound(false);
    fetchPublicShop(citySlug, shopSlug)
      .then((res) => {
        if (!active) return;
        setData(res);
        if (res?.city?.slug) selectCity(res.city.slug);
      })
      .catch((err) => {
        if (!active) return;
        if (err?.response?.status === 404) setNotFound(true);
        setData(null);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [citySlug, shopSlug, selectCity]);

  const city = data?.city;
  const shop = data?.shop;
  const offers = useMemo(() => data?.offers || [], [data]);
  const availableSizes = useMemo(() => data?.available_sizes || [], [data]);
  const subareas = useMemo(
    () => (city?.subareas || []).map((s) => s.name).filter(Boolean),
    [city],
  );

  // Unlisted private $0-fee flyer for the shop to share with its own followers — always noindex so
  // marketplace searchers land on blind city+size pages and stay inside the Tires4Today relay.
  const indexable = false;
  const firstPhoto = offers.find((o) => o.photos?.length > 0)?.photos?.[0]?.url || null;

  const jsonLd = useMemo(() => {
    if (!city || !shop) return null;
    const areaNames = [city.name, ...subareas].slice(0, 12);
    return {
      "@context": "https://schema.org",
      "@type": "AutoRepair",
      name: shop.name,
      areaServed: areaNames.map((area) => ({
        "@type": "Place",
        name: `${area}, ${city.province_code}`,
      })),
      hasOfferCatalog: {
        "@type": "OfferCatalog",
        name: `Installed Tires at ${shop.name}`,
        itemListElement: offers.slice(0, 10).map((offer) => ({
          "@type": "Offer",
          name: `${offer.package_label} ${offer.tire_size} ${offer.brand} (${offer.condition})`,
          priceCurrency: "CAD",
          price: ((offer.price_all_in_cents || 0) / 100).toFixed(2),
          itemCondition:
            offer.condition === "used"
              ? "https://schema.org/UsedCondition"
              : "https://schema.org/NewCondition",
        })),
      },
    };
  }, [city, shop, offers, subareas]);

  if (notFound) return <NotFoundPage />;

  if (loading) {
    return (
      <PageShell>
        <Seo title="Partner tire shop" indexable={false} />
        <div className="t4t-container py-14" data-testid="public-shop-loading">
          <div className="h-72 animate-pulse rounded-2xl border bg-muted" />
        </div>
      </PageShell>
    );
  }

  if (!city || !shop) return <NotFoundPage />;

  const sizeListText = availableSizes.slice(0, 4).join(", ");
  const subareaListText = subareas.slice(0, 6).join(", ");
  const description = `Verified all-in installed tire offers from ${shop.name} in ${city.name}, ${city.province_code} — tires, mounting, balancing, disposal, and taxes.${sizeListText ? ` Posted sizes: ${sizeListText}.` : ""}${subareaListText ? ` Serving ${subareaListText}.` : ""}`;

  return (
    <PageShell city={city}>
      <Seo
        title={`${shop.name} — Tires Installed in ${city.name}, ${city.province_code}`}
        description={description}
        indexable={indexable}
        path={`/${city.slug}/shops/${shop.slug}`}
        ogImage={firstPhoto}
        jsonLd={jsonLd}
      />
      <div className="t4t-container py-8 sm:py-12" data-testid="public-shop-page">
        <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
          <Link
            to={carry(`/${city.slug}`)}
            className="t4t-focus inline-flex min-h-11 items-center gap-2 rounded-lg px-2 text-sm font-medium text-muted-foreground hover:text-foreground"
            data-testid="public-shop-back-city"
          >
            <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            All {city.name} installed prices
          </Link>
          <span className="inline-flex items-center gap-1.5 rounded-full border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] px-3 py-1 text-xs font-medium text-[hsl(var(--t4t-slate))]">
            <MapPin className="h-3.5 w-3.5 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
            {city.name}, {city.province_code}
          </span>
        </div>

        <section className="rounded-[20px] border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] p-6 sm:p-10">
          <h1
            className="text-balance text-3xl font-bold tracking-tight text-foreground sm:text-4xl"
            data-testid="public-shop-heading"
          >
            {shop.name} &mdash; Tires Installed in {city.name}
          </h1>
          <p className="mt-3 max-w-2xl text-pretty text-base leading-relaxed text-[hsl(var(--t4t-slate))]">
            Weekly-verified tire pairs and sets of four installed all-in — tires, mounting,
            balancing, disposal, and taxes included. Availability is confirmed with the shop after
            you ask; street address and phone are shared once your visit is booked.
          </p>
          <div className="mt-5 flex flex-wrap items-center gap-3">
            <Link
              to={carry(`/tire-match?city=${city.slug}&shop=${shop.slug}&source=shop_link`)}
              className="t4t-btn-primary t4t-focus inline-flex items-center gap-2 text-sm"
              data-testid="public-shop-ask-other"
            >
              Request a quote from {shop.name}
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
            {shop.sells_used_tires && (
              <span className="inline-flex items-center gap-1.5 rounded-full border border-[hsl(var(--t4t-hairline))] bg-card px-3 py-1.5 text-xs font-semibold text-foreground">
                <Wrench className="h-3.5 w-3.5 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                Stocks new &amp; quality used tires
              </span>
            )}
          </div>
        </section>

        <section className="mt-8" aria-labelledby="public-shop-offers-heading">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <h2 id="public-shop-offers-heading" className="text-2xl font-bold tracking-tight">
              Posted installed prices ({offers.length})
            </h2>
            {availableSizes.length > 0 && (
              <div className="flex flex-wrap gap-1.5">
                {availableSizes.map((sz) => (
                  <Link
                    key={sz}
                    to={carry(`/${city.slug}/tires/${sizeToSlug(sz)}`)}
                    className="t4t-focus t4t-price inline-flex min-h-[38px] items-center rounded-lg border border-[hsl(var(--t4t-hairline))] bg-card px-3 text-xs font-semibold text-foreground hover:border-[hsl(var(--t4t-cta))]"
                  >
                    {sz} in {city.name}
                  </Link>
                ))}
              </div>
            )}
          </div>

          {offers.length === 0 ? (
            <div className="mt-4 rounded-2xl border border-dashed border-[hsl(var(--t4t-hairline))] bg-card p-6 text-sm text-[hsl(var(--t4t-slate))]">
              No installed prices are posted by {shop.name} right now. Send your tire size above and
              we’ll check what they have available.
            </div>
          ) : (
            <div className="mt-5 grid gap-5 sm:grid-cols-2">
              {offers.map((offer) => (
                <article
                  key={offer.id}
                  className="flex flex-col justify-between rounded-2xl border border-[hsl(var(--t4t-hairline))] bg-card p-5 shadow-[var(--t4t-shadow-card)]"
                  data-testid={`public-shop-offer-${offer.id}`}
                >
                  <div>
                    <div className="flex items-start justify-between gap-3">
                      <div className="min-w-0">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <span className="t4t-price rounded-md bg-[hsl(var(--t4t-wash-1))] px-2 py-0.5 text-xs font-bold text-[hsl(var(--t4t-cta))]">
                            {offer.tire_size}
                          </span>
                          <span className="rounded-md border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] px-2 py-0.5 text-xs font-semibold text-foreground">
                            {offer.condition === "used" ? "Used" : "New"}
                          </span>
                          <span className="text-xs font-medium text-[hsl(var(--t4t-slate))]">
                            {offer.package_label}
                          </span>
                        </div>
                        <h3 className="mt-2 text-lg font-bold tracking-tight text-foreground">
                          {offer.brand}
                        </h3>
                        {offer.tire_type && offer.tire_type !== "unknown" && (
                          <p className="text-xs capitalize text-[hsl(var(--t4t-slate))]">
                            {offer.tire_type.replace(/_/g, " ")}
                          </p>
                        )}
                      </div>
                      <div className="shrink-0 text-right">
                        <p className="t4t-price text-2xl font-bold text-foreground">
                          {formatPrice(offer.price_all_in_cents)}
                        </p>
                        <p className="text-xs text-[hsl(var(--t4t-slate))]">all in</p>
                      </div>
                    </div>

                    {offer.photos?.length > 0 && (
                      <OfferPhotos
                        photos={offer.photos}
                        label={`${offer.brand} ${offer.tire_size}`}
                      />
                    )}

                    {offer.availability_note && (
                      <p className="mt-3 text-xs leading-relaxed text-foreground">
                        {offer.availability_note}
                      </p>
                    )}

                    <ul className="mt-3 flex flex-wrap gap-x-3 gap-y-1 text-xs text-[hsl(var(--t4t-slate))]">
                      {(offer.includes || []).map((inc) => (
                        <li key={inc} className="inline-flex items-center gap-1">
                          <Check className="h-3.5 w-3.5 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                          {inc}
                        </li>
                      ))}
                    </ul>
                  </div>

                  <div className="mt-4 border-t border-[hsl(var(--t4t-hairline))] pt-4">
                    <Link
                      to={carry(`/tire-match?city=${city.slug}&shop=${shop.slug}&offer=${offer.id}&source=shop_link`)}
                      state={{ preselectedOffer: offer }}
                      className="t4t-btn-primary t4t-focus flex min-h-[46px] w-full items-center justify-center gap-2 text-sm font-semibold"
                      data-testid={`public-shop-ask-${offer.id}`}
                    >
                      Ask about this {offer.package_type === "pair" ? "pair" : "set"}
                      <ArrowRight className="h-4 w-4" aria-hidden="true" />
                    </Link>
                    <p className="mt-2 flex items-center justify-center gap-1 text-[11px] text-[hsl(var(--t4t-slate))]">
                      <ShieldCheck className="h-3.5 w-3.5 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                      Confirmed with {shop.name} first &middot; pay at install
                    </p>
                  </div>
                </article>
              ))}
            </div>
          )}
        </section>

        {subareas.length > 0 && (
          <section className="mt-10 border-t border-[hsl(var(--t4t-hairline))] pt-8" aria-labelledby="public-shop-areas">
            <h2 id="public-shop-areas" className="text-lg font-bold tracking-tight">
              Areas served in {city.name}, {city.province_code}
            </h2>
            <p className="mt-1.5 text-sm text-[hsl(var(--t4t-slate))]">
              Drivers near {subareas.join(", ")} can request any pair or set above. We confirm stock
              and an install time with {shop.name}, then send the street address and phone when booked.
            </p>
          </section>
        )}
      </div>
    </PageShell>
  );
}
