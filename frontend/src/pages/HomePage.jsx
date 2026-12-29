import { Link, Navigate, useLocation } from "react-router-dom";
import { ArrowRight, CircleCheck, MapPin, Receipt, ShieldCheck, Wrench } from "lucide-react";
import { StatusBadge } from "@/components/site/CitySelector";
import ExampleTires from "@/components/site/ExampleTires";
import HeroShot from "@/components/site/HeroShot";
import { PageShell, useCarry } from "@/components/site/PageShell";
import { Faq, HowItWorks } from "@/components/site/Sections";
import { Seo } from "@/components/site/Seo";
import { useSite } from "@/context/SiteContext";
import { HOME } from "@/constants/testIds";

// The four things the quoted number covers. They are the product's whole promise, so they sit in
// the hero rather than in a footnote: a driver comparing us with a $99 "installation" ad needs to
// see what the other number leaves out.
const INCLUDED = [
  { icon: Receipt, label: "The tires" },
  { icon: Wrench, label: "Mounting and balancing" },
  { icon: CircleCheck, label: "Disposal of the old set" },
  { icon: ShieldCheck, label: "Taxes" },
];

export default function HomePage() {
  const { config, previewState, cities, loading, error, reload, stateOf, findCity, openSelector } = useSite();
  const { search } = useLocation();
  const carry = useCarry();

  // /?city=ottawa goes straight to that city's page. The original URL was already captured.
  const requested = findCity(new URLSearchParams(search).get("city"));
  if (requested) return <Navigate to={{ pathname: `/${requested.slug}`, search }} replace />;

  const openCities = cities.filter((city) => stateOf(city) === "live");
  const indexable = Boolean(config?.site_indexing_enabled && !previewState);

  return (
    <PageShell>
      <Seo
        title="Local tires, installed — one all-in price"
        description="Pick your city and tire size. Local partner shops confirm real stock and one all-in installed price — tires, mounting, balancing, disposal and taxes included."
        indexable={indexable}
        path="/"
      />
      <section className="t4t-container pt-6 sm:pt-10" data-testid="home-hero">
        <div className="relative overflow-hidden rounded-[20px] border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))]">
          {/* A hairline grid, only behind the headline: it reads as a spec sheet, not decoration. */}
          <div
            aria-hidden="true"
            className="pointer-events-none absolute inset-0 opacity-[0.55] [background-image:linear-gradient(to_right,rgba(15,23,42,0.045)_1px,transparent_1px),linear-gradient(to_bottom,rgba(15,23,42,0.045)_1px,transparent_1px)] [background-size:56px_56px] [mask-image:radial-gradient(120%_100%_at_15%_0%,black,transparent_72%)]"
          />
          <div className="relative grid gap-10 px-5 py-10 sm:px-10 sm:py-14 lg:grid-cols-12 lg:items-center lg:gap-14 lg:px-14 lg:py-16">
            <div className="lg:col-span-7">
              <h1 className="max-w-2xl text-balance text-[2.1rem] font-bold leading-[1.04] tracking-[-0.03em] sm:text-5xl lg:text-[3.5rem]" data-testid="hero-title">
                Local tires, installed. One all-in price.
              </h1>
              <p className="mt-5 max-w-xl text-pretty text-[17px] leading-relaxed text-[hsl(var(--t4t-slate))] sm:text-lg">
                Pick your city and tire size. Local partner shops confirm real stock and one total —
                tires, mounting, balancing, disposal and taxes included.
              </p>

              {/* The button owns its own line. Beside it, the city chips wrapped around it and left one
                  chip stranded under the button, which read as a layout fault rather than a choice. */}
              <div className="mt-8 flex flex-col gap-4">
                <button type="button" onClick={openSelector} className="t4t-btn-primary t4t-focus group w-full whitespace-nowrap sm:w-auto" data-testid="home-choose-city-button">
                  <MapPin className="h-5 w-5" aria-hidden="true" />
                  Choose your city
                </button>
                {/* The live cities, one tap away. Choosing a city is the only gate on this page, so
                    it should not require opening a menu to find out which ones exist. On a phone the
                    label takes its own line so the chips sit together rather than one being stranded
                    beside the button. */}
                {!loading && openCities.length > 0 && (
                  <div className="flex flex-wrap items-center gap-2" data-testid="home-quick-cities">
                    <span className="w-full text-sm text-[hsl(var(--t4t-slate))] sm:w-auto">or start in</span>
                    {openCities.map((city) => (
                      <Link
                        key={city.slug}
                        to={carry(`/${city.slug}`)}
                        className="t4t-focus inline-flex min-h-11 items-center rounded-full border border-[hsl(var(--t4t-hairline))] bg-card px-4 text-sm font-semibold shadow-[0_1px_2px_rgba(15,23,42,0.04)] transition-colors hover:border-[hsl(var(--t4t-cta))] hover:text-[hsl(var(--t4t-cta))]"
                        data-testid={`home-quick-city-${city.slug}`}
                      >
                        {city.name}
                      </Link>
                    ))}
                  </div>
                )}
              </div>

              <p className="mt-6 flex max-w-xl items-start gap-2 text-sm leading-relaxed text-[hsl(var(--t4t-slate))]" data-testid="hero-trust-line">
                <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                <span>No cost to request a quote. You are not booked until the shop confirms a time.</span>
              </p>
            </div>

            {/* A real set, turning through Sam's own photographs. A driver with a tire problem needs
                to see a tire to believe the site is about their problem, and on a phone this is now
                the first picture on the page rather than one that waited below the fold. */}
            <div className="lg:col-span-5">
              <HeroShot />
            </div>
          </div>
        </div>
      </section>

      {/* The price promise, itemised, kept immediately under the hero so the number a driver is asked
          to accept still reads as one number covering the whole job. */}
      <section className="t4t-container pt-4 sm:pt-6" data-testid="home-included" aria-labelledby="included-title">
        <div className="rounded-2xl border border-[hsl(var(--t4t-hairline))] bg-card p-5 shadow-[0_1px_2px_rgba(15,23,42,0.03)] sm:p-6">
          <div className="grid items-center gap-5 lg:grid-cols-[minmax(0,1fr)_20rem]">
            <div>
              <h2 id="included-title" className="text-base font-semibold text-foreground">One all-in price — everything included</h2>
              <ul className="mt-3 grid grid-cols-1 gap-x-6 sm:grid-cols-2 lg:grid-cols-4" data-testid="home-included-list">
                {INCLUDED.map(({ icon: Icon, label }) => (
                  <li key={label} className="flex items-center gap-3 py-2">
                    <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-[hsl(var(--t4t-surface-2))]">
                      <Icon className="h-4 w-4 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                    </span>
                    <span className="text-sm text-foreground">{label}</span>
                  </li>
                ))}
              </ul>
              <p className="mt-3 border-t border-[hsl(var(--t4t-hairline))] pt-4 text-sm leading-relaxed text-[hsl(var(--t4t-slate))]">
                Nothing is added at the counter. The number you accept is the number you pay the shop.
              </p>
            </div>
            <figure
              className="overflow-hidden rounded-xl border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] p-2"
              data-testid="home-visual-all-in"
            >
              <img
                src="/images/driver/all-in-price-bundle.webp"
                alt="Illustration of a set of four tires bundled under one all-in price tag, with mounting, balancing, disposal and wheel icons"
                width={1152}
                height={864}
                loading="lazy"
                className="aspect-[4/3] w-full rounded-lg object-cover"
              />
            </figure>
          </div>
        </div>
      </section>

      {/* Real sets, before the city list: a visitor who does not yet know what this site does sees
          the kind of tire it is about before being asked where they are. */}
      <ExampleTires onStart={openSelector} />

      <section className="t4t-container pt-14 sm:pt-16" data-testid="home-locations" aria-labelledby="locations-title">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <h2 id="locations-title" className="text-2xl font-bold tracking-tight sm:text-3xl">Locations</h2>
            <p className="mt-2 text-sm text-[hsl(var(--t4t-slate))]">
              We open a city only when local shops are ready to quote.
            </p>
          </div>
        </div>
        {loading && (
          <div className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3" data-testid="locations-loading">
            {[0, 1, 2].map((i) => <div key={i} className="t4t-skeleton h-[104px] rounded-2xl" />)}
            <span className="sr-only">Loading locations…</span>
          </div>
        )}
        {error && (
          <div className="mt-6 rounded-xl border bg-card p-5 text-sm" data-testid="locations-error">
            We couldn&rsquo;t load the list of locations.{" "}
            <button type="button" className="font-semibold text-[hsl(var(--t4t-cta))] underline" onClick={reload} data-testid="locations-retry-button">
              Try again
            </button>
          </div>
        )}
        {!loading && !error && (
          <>
            {cities.every((c) => stateOf(c) !== "live") && (
              <p className="mt-4 max-w-2xl text-base text-muted-foreground" data-testid="home-none-available">
                No locations are open for tire-match requests yet. These are the cities we are preparing first.
              </p>
            )}
            {/* Open cities first and alone. A list where half the cards say "not open yet" teaches a
                driver that most of the page is a dead end, so the cities that can actually quote get
                the weight and the rest are demoted to one quiet line below. */}
            <ul className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {openCities.map((c) => (
                <li key={c.slug}>
                  <Link
                    to={carry(`/${c.slug}`)}
                    className="t4t-focus group flex min-h-[112px] flex-col justify-between gap-3 rounded-2xl border border-[hsl(var(--t4t-hairline))] bg-card p-5 shadow-[0_1px_2px_rgba(15,23,42,0.03)] transition-[border-color,box-shadow,transform] duration-200 hover:-translate-y-0.5 hover:border-[hsl(var(--t4t-cta))]/40 hover:shadow-[var(--t4t-shadow-lift)]"
                    data-testid={`home-city-card-${c.slug}`}
                  >
                    <span className="flex items-start justify-between gap-2">
                      <span className="block font-heading text-xl font-semibold">{c.name}</span>
                      <span className="mt-0.5"><StatusBadge state={stateOf(c)} testId={`home-city-status-${c.slug}`} /></span>
                    </span>
                    <span className="flex items-center justify-between gap-2 text-sm font-semibold text-[hsl(var(--t4t-cta))]">
                      Get an all-in price
                      <ArrowRight className="h-4 w-4 transition-transform duration-200 group-hover:translate-x-1" aria-hidden="true" />
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
            {cities.some((c) => stateOf(c) !== "live") && (
              <div className="mt-5 flex flex-col gap-2 border-t border-[hsl(var(--t4t-hairline))] pt-5 sm:flex-row sm:items-baseline sm:gap-4">
                <p className="shrink-0 text-xs font-semibold uppercase tracking-[0.1em] text-[hsl(var(--t4t-slate))]">
                  Coming soon
                </p>
                <ul className="flex flex-wrap items-center gap-x-4 gap-y-2" data-testid="home-coming-soon">
                  {cities.filter((c) => stateOf(c) !== "live").map((c) => (
                    <li key={c.slug}>
                      <Link
                        to={carry(`/${c.slug}`)}
                        className="t4t-focus rounded text-sm text-[hsl(var(--t4t-slate))] underline decoration-[hsl(var(--t4t-hairline))] underline-offset-4 transition-colors hover:text-[hsl(var(--t4t-cta))] hover:decoration-[hsl(var(--t4t-cta))]"
                        data-testid={`home-city-coming-${c.slug}`}
                      >
                        {c.name}
                      </Link>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </>
        )}
      </section>

      {/* The two ways backstage, kept deliberately quiet. A driver scrolling for a price should read
          this as a door for somebody else, not as a fourth thing to click; a shop owner who was told
          "go to the site and sign in" needs to find it without opening a menu.
          Both go to /access, which is the only place that mints or spends a sign-in link - so the
          entry points cannot drift away from the method. */}
      <section className="t4t-container pt-14 sm:pt-16" data-testid={HOME.signInRegion} aria-labelledby="signin-title">
        <div className="flex flex-col gap-4 rounded-2xl border border-dashed border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] p-5 sm:flex-row sm:items-center sm:justify-between sm:p-6">
          <div>
            <h2 id="signin-title" className="font-heading text-base font-semibold">Run a local shop?</h2>
            <p className="mt-1 max-w-xl text-sm leading-relaxed text-[hsl(var(--t4t-slate))]">
              Get confirmed tire-and-install buyers at your own all-in price — $0 to join, $0 a month.
              Existing shops and desk staff sign in by one-time email link.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link
              to="/for-shops"
              className="t4t-focus inline-flex min-h-11 items-center rounded-full border border-[hsl(var(--t4t-cta))] bg-[hsl(var(--t4t-wash-1))] px-4 text-sm font-semibold text-foreground shadow-[0_1px_2px_rgba(15,23,42,0.04)] transition-colors hover:border-[hsl(var(--t4t-cta-hover))] hover:text-[hsl(var(--t4t-cta))]"
              data-testid="home-for-shops"
            >
              List your shop
            </Link>
            <Link
              to={carry("/terms#shops")}
              className="t4t-focus inline-flex min-h-11 items-center rounded-full border border-[hsl(var(--t4t-hairline))] bg-card px-4 text-sm font-semibold shadow-[0_1px_2px_rgba(15,23,42,0.04)] transition-colors hover:border-[hsl(var(--t4t-cta))] hover:text-[hsl(var(--t4t-cta))]"
              data-testid="home-partner-terms"
            >
              Partner terms
            </Link>
            <Link
              to="/access?mode=shop"
              className="t4t-focus inline-flex min-h-11 items-center rounded-full border border-[hsl(var(--t4t-hairline))] bg-card px-4 text-sm font-semibold shadow-[0_1px_2px_rgba(15,23,42,0.04)] transition-colors hover:border-[hsl(var(--t4t-cta))] hover:text-[hsl(var(--t4t-cta))]"
              data-testid={HOME.signInShop}
            >
              Shop sign-in
            </Link>
            <Link
              to="/access?mode=desk"
              className="t4t-focus inline-flex min-h-11 items-center rounded-full border border-[hsl(var(--t4t-hairline))] bg-card px-4 text-sm font-semibold shadow-[0_1px_2px_rgba(15,23,42,0.04)] transition-colors hover:border-[hsl(var(--t4t-cta))] hover:text-[hsl(var(--t4t-cta))]"
              data-testid={HOME.signInDesk}
            >
              Desk sign-in
            </Link>
          </div>
        </div>
      </section>

      <HowItWorks />

      {/* The last door on the page. A driver who has read the process and the photos but not yet
          acted gets one more chance to start, in the same words as the top of the page, without
          scrolling back up. */}
      <section className="t4t-container pb-2 pt-4 sm:pt-6" data-testid="home-closing-cta" aria-labelledby="closing-title">
        <div className="flex flex-col gap-6 rounded-2xl border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] p-6 sm:p-8 lg:flex-row lg:items-center lg:justify-between">
          <div className="max-w-xl">
            <h2 id="closing-title" className="text-2xl font-bold tracking-tight sm:text-3xl">
              Ready when you are
            </h2>
            <p className="mt-2 text-sm leading-relaxed text-[hsl(var(--t4t-slate))] sm:text-base">
              Tell us your vehicle and tire size. Two minutes, no account, no payment, and no
              obligation to accept the price that comes back.
            </p>
          </div>
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center lg:shrink-0">
            <button type="button" onClick={openSelector} className="t4t-btn-primary t4t-focus group whitespace-nowrap" data-testid="home-closing-cta-button">
              <MapPin className="h-5 w-5" aria-hidden="true" />
              Choose your city
            </button>
            <Link
              to={carry("/tire-match")}
              className="t4t-focus inline-flex min-h-11 items-center justify-center gap-2 rounded-full px-2 text-sm font-semibold text-[hsl(var(--t4t-cta))] underline decoration-[hsl(var(--t4t-cta))]/40 underline-offset-4 hover:decoration-[hsl(var(--t4t-cta))]"
              data-testid="home-closing-size-link"
            >
              Find my tire size
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
          </div>
        </div>
      </section>

      <Faq />
    </PageShell>
  );
}
