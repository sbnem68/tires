import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, Check, MapPin, ShieldCheck, Store } from "lucide-react";
import OfferPhotos from "@/components/site/OfferPhotos";
import { useCarry } from "@/components/site/PageShell";
import { formatPrice, sizeToSlug } from "@/lib/offers";
import { fetchCityOffers } from "@/lib/offersApi";

const PACKAGE_FILTERS = [
  { value: "", label: "All offers" },
  { value: "set_of_4", label: "Sets of 4" },
  { value: "pair", label: "Pairs (2)" },
];

const CONDITION_FILTERS = [
  { value: "", label: "New & used" },
  { value: "used", label: "Used" },
  { value: "new", label: "New" },
];

/**
 * Live verified rack wall for open cities (`/:citySlug` and `/:citySlug/tires/:sizeSlug`).
 *
 * Renders crawlable links to every partner shop's SEO showcase page (`/:citySlug/shops/:shopSlug`),
 * city+size SEO pages (`/:citySlug/tires/:sizeSlug`), and local service subareas while keeping
 * ROADMAP.md §1a intact: availability is confirmed with the shop after the driver asks, and
 * street addresses stay private until booked.
 */
export function CityOfferWall({ city, activeSize = "", onOffersLoaded }) {
  const carry = useCarry();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [pkg, setPkg] = useState("");
  const [cond, setCond] = useState("");
  const [sizeFilter, setSizeFilter] = useState(activeSize || "");

  useEffect(() => {
    setSizeFilter(activeSize || "");
  }, [activeSize]);

  useEffect(() => {
    let active = true;
    setLoading(true);
    fetchCityOffers(city.slug)
      .then((res) => {
        if (!active) return;
        setData(res);
        onOffersLoaded?.(res?.offers || []);
      })
      .catch(() => {
        if (!active) return;
        setData(null);
        onOffersLoaded?.([]);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [city.slug, onOffersLoaded]);

  const allOffers = useMemo(() => data?.offers || [], [data]);
  const availableSizes = useMemo(() => data?.available_sizes || [], [data]);

  const partnerShops = useMemo(() => {
    const seen = new Map();
    allOffers.forEach((o) => {
      if (o.shop_slug && !seen.has(o.shop_slug)) {
        seen.set(o.shop_slug, o.shop_name);
      }
    });
    return Array.from(seen.entries()).map(([slug, name]) => ({ slug, name }));
  }, [allOffers]);

  const subareas = useMemo(
    () => (city?.subareas || []).map((s) => s.name).filter(Boolean),
    [city],
  );

  const visibleOffers = useMemo(() => {
    return allOffers.filter((offer) => {
      if (pkg && offer.package_type !== pkg) return false;
      if (cond && offer.condition !== cond) return false;
      if (sizeFilter && offer.tire_size !== sizeFilter) return false;
      return true;
    });
  }, [allOffers, pkg, cond, sizeFilter]);

  if (loading) {
    return (
      <section className="t4t-section-tight" aria-label={`Live tires in ${city.name}`} data-testid="city-offer-wall-loading">
        <div className="t4t-container">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {[0, 1, 2].map((idx) => (
              <div key={idx} className="h-64 animate-pulse rounded-2xl border bg-muted" />
            ))}
          </div>
        </div>
      </section>
    );
  }

  if (!allOffers.length) {
    return null;
  }

  return (
    <section
      className="t4t-section-tight border-b border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))]"
      aria-labelledby="city-rack-wall-heading"
      data-testid="city-offer-wall"
    >
      <div className="t4t-container">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
          <div className="max-w-2xl">
            <h2
              id="city-rack-wall-heading"
              className="text-balance text-2xl font-bold tracking-tight sm:text-3xl"
            >
              {sizeFilter
                ? `${sizeFilter} tires on local racks in ${city.name}`
                : `This week\u2019s verified tires in ${city.name}`}
            </h2>
            <p className="mt-2 text-pretty text-sm leading-relaxed text-[hsl(var(--t4t-slate))]">
              Real pairs and sets posted by local partner shops. Every price is installed all-in —
              tires, mounting, balancing, disposal, and taxes. Availability is confirmed with the
              shop after you ask; street address is shared only once booked.
            </p>
          </div>
          <Link
            to={carry(`/tire-match?city=${city.slug}`)}
            className="t4t-btn-secondary t4t-focus shrink-0 text-sm"
            data-testid="city-offer-wall-full-search"
          >
            Don&rsquo;t see your size? Ask us
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Link>
        </div>

        <div className="mt-5 flex flex-wrap items-center gap-2" data-testid="city-offer-wall-filters">
          {PACKAGE_FILTERS.map((item) => (
            <button
              key={item.value || "all-pkg"}
              type="button"
              onClick={() => setPkg(item.value)}
              className={`t4t-focus inline-flex min-h-[44px] items-center rounded-full border px-4 text-sm font-semibold transition-colors ${
                pkg === item.value
                  ? "border-[hsl(var(--t4t-cta))] bg-[hsl(var(--t4t-cta))] text-white"
                  : "border-[hsl(var(--t4t-hairline))] bg-card text-foreground hover:border-[hsl(var(--t4t-cta))]"
              }`}
              data-testid={`city-wall-pkg-${item.value || "all"}`}
            >
              {item.label}
            </button>
          ))}
          <span className="mx-1 hidden h-6 w-px bg-[hsl(var(--t4t-hairline))] sm:inline-block" aria-hidden="true" />
          {CONDITION_FILTERS.map((item) => (
            <button
              key={item.value || "all-cond"}
              type="button"
              onClick={() => setCond(item.value)}
              className={`t4t-focus inline-flex min-h-[44px] items-center rounded-full border px-4 text-sm font-medium transition-colors ${
                cond === item.value
                  ? "border-[hsl(var(--t4t-cta))] bg-[hsl(var(--t4t-wash-1))] text-[hsl(var(--t4t-cta))]"
                  : "border-[hsl(var(--t4t-hairline))] bg-card text-foreground hover:border-[hsl(var(--t4t-cta))]"
              }`}
              data-testid={`city-wall-cond-${item.value || "all"}`}
            >
              {item.label}
            </button>
          ))}
        </div>

        {availableSizes.length > 0 && (
          <nav className="mt-3 flex flex-wrap items-center gap-1.5" aria-label={`Browse ${city.name} by tire size`} data-testid="city-offer-wall-sizes">
            <Link
              to={carry(`/${city.slug}`)}
              onClick={() => setSizeFilter("")}
              className={`t4t-focus inline-flex min-h-[38px] items-center rounded-lg border px-3 text-xs font-semibold ${
                sizeFilter === ""
                  ? "border-[hsl(var(--t4t-cta))] bg-[hsl(var(--t4t-wash-1))] text-[hsl(var(--t4t-cta))]"
                  : "border-[hsl(var(--t4t-hairline))] bg-card text-foreground"
              }`}
            >
              All sizes ({allOffers.length})
            </Link>
            {availableSizes.slice(0, 12).map((sz) => (
              <Link
                key={sz}
                to={carry(`/${city.slug}/tires/${sizeToSlug(sz)}`)}
                onClick={() => setSizeFilter(sz)}
                className={`t4t-focus t4t-price inline-flex min-h-[38px] items-center rounded-lg border px-3 text-xs font-semibold ${
                  sizeFilter === sz
                    ? "border-[hsl(var(--t4t-cta))] bg-[hsl(var(--t4t-cta))] text-white"
                    : "border-[hsl(var(--t4t-hairline))] bg-card text-foreground hover:border-[hsl(var(--t4t-cta))]"
                }`}
                data-testid={`city-wall-size-${sz.replace("/", "-")}`}
              >
                {sz}
              </Link>
            ))}
          </nav>
        )}

        {visibleOffers.length === 0 ? (
          <div className="mt-6 rounded-2xl border border-dashed border-[hsl(var(--t4t-hairline))] bg-card p-6 text-sm text-[hsl(var(--t4t-slate))]">
            No verified offers in {city.name} match {sizeFilter || "those filters"} right now.{" "}
            <Link
              to={carry(`/${city.slug}`)}
              onClick={() => {
                setPkg("");
                setCond("");
                setSizeFilter("");
              }}
              className="t4t-focus font-semibold text-[hsl(var(--t4t-cta))] underline"
            >
              Show all {allOffers.length} offers in {city.name}
            </Link>
          </div>
        ) : (
          <div className="mt-6 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {visibleOffers.map((offer) => (
              <article
                key={offer.id}
                className="flex flex-col justify-between rounded-2xl border border-[hsl(var(--t4t-hairline))] bg-card p-5 shadow-[var(--t4t-shadow-card)]"
                data-testid={`city-wall-offer-${offer.id}`}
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
                      <p className="text-xs text-[hsl(var(--t4t-slate))]">
                        {offer.shop_slug ? (
                          <Link
                            to={carry(`/${city.slug}/shops/${offer.shop_slug}`)}
                            className="t4t-focus font-semibold text-foreground underline-offset-2 hover:text-[hsl(var(--t4t-cta))] hover:underline"
                            data-testid={`city-wall-shop-link-${offer.id}`}
                          >
                            {offer.shop_name}
                          </Link>
                        ) : (
                          offer.shop_name
                        )}
                        {offer.tire_type && offer.tire_type !== "unknown"
                          ? ` · ${offer.tire_type.replace(/_/g, " ")}`
                          : ""}
                      </p>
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
                    to={carry(`/tire-match?city=${city.slug}&offer=${offer.id}`)}
                    state={{ preselectedOffer: offer }}
                    className="t4t-btn-primary t4t-focus flex min-h-[46px] w-full items-center justify-center gap-2 text-sm font-semibold"
                    data-testid={`city-wall-ask-${offer.id}`}
                  >
                    Ask about this {offer.package_type === "pair" ? "pair" : "set"}
                    <ArrowRight className="h-4 w-4" aria-hidden="true" />
                  </Link>
                  <p className="mt-2 flex items-center justify-center gap-1 text-[11px] text-[hsl(var(--t4t-slate))]">
                    <ShieldCheck className="h-3.5 w-3.5 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                    Confirmed with the shop first · pay at install
                  </p>
                </div>
              </article>
            ))}
          </div>
        )}

        {(partnerShops.length > 0 || subareas.length > 0) && (
          <div
            className="mt-8 flex flex-col gap-4 border-t border-[hsl(var(--t4t-hairline))] pt-6 sm:flex-row sm:items-start sm:justify-between"
            data-testid="city-local-directory"
          >
            {partnerShops.length > 0 && (
              <div>
                <h3 className="flex items-center gap-1.5 text-sm font-semibold text-foreground">
                  <Store className="h-4 w-4 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                  Partner shops in {city.name}
                </h3>
                <div className="mt-2 flex flex-wrap gap-2">
                  {partnerShops.map((shop) => (
                    <Link
                      key={shop.slug}
                      to={carry(`/${city.slug}/shops/${shop.slug}`)}
                      className="t4t-focus inline-flex min-h-[40px] items-center rounded-xl border border-[hsl(var(--t4t-hairline))] bg-card px-3 text-xs font-semibold text-foreground hover:border-[hsl(var(--t4t-cta))] hover:text-[hsl(var(--t4t-cta))]"
                      data-testid={`city-shop-directory-${shop.slug}`}
                    >
                      {shop.name}
                    </Link>
                  ))}
                </div>
              </div>
            )}
            {subareas.length > 0 && (
              <div className="max-w-md">
                <h3 className="flex items-center gap-1.5 text-sm font-semibold text-foreground">
                  <MapPin className="h-4 w-4 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                  Areas served
                </h3>
                <p className="mt-1.5 text-xs leading-relaxed text-[hsl(var(--t4t-slate))]">
                  {subareas.join(" · ")}
                </p>
              </div>
            )}
          </div>
        )}
      </div>
    </section>
  );
}
