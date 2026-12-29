import { Link, useLocation } from "react-router-dom";
import { ChevronDown, MapPin } from "lucide-react";
import { CitySelector } from "@/components/site/CitySelector";
import { InterestDialog } from "@/components/site/InterestDialog";
import { ReviewBar } from "@/components/site/ReviewBar";
import { useSite } from "@/context/SiteContext";

/**
 * Internal links keep the current query string so attribution parameters pass through.
 *
 * A path may name a fragment (`/terms#shops`) or its own query string
 * (`/tire-match?city=hamilton`). React Router refuses an object `to` whose `pathname` contains `#`
 * or `?`, so both are split out: the fragment becomes `hash`, and the target's own parameters are
 * merged over the ones already on the page (the target wins, everything else still carries) and
 * handed back as `search`. A plain path is unchanged apart from the carried query string.
 */
export const useCarry = () => {
  const { search } = useLocation();
  return (target) => {
    const [location, hash] = target.split("#");
    const queryAt = location.indexOf("?");
    const pathname = queryAt === -1 ? location : location.slice(0, queryAt);
    const own = queryAt === -1 ? "" : location.slice(queryAt + 1);
    const merged = new URLSearchParams(search || "");
    if (own) new URLSearchParams(own).forEach((value, key) => merged.set(key, value));
    const carried = merged.toString();
    const mergedSearch = carried ? `?${carried}` : "";
    return hash
      ? { pathname, search: mergedSearch, hash: `#${hash}` }
      : { pathname, search: mergedSearch };
  };
};

const SiteHeader = ({ city }) => {
  const { openSelector, stateOf } = useSite();
  const carry = useCarry();
  const isLive = city && stateOf(city) === "live";

  return (
    <header className="sticky top-0 z-40 border-b border-[hsl(var(--t4t-hairline))] bg-background/85 backdrop-blur-md supports-[backdrop-filter]:bg-background/70" data-testid="site-header">
      <div className="t4t-container flex h-16 items-center justify-between gap-3">
        <Link to={carry("/")} className="t4t-focus rounded-md font-heading text-xl font-bold tracking-tight" data-testid="site-wordmark">
          Tires<span className="text-[hsl(var(--t4t-cta))]">4</span>Today
        </Link>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={openSelector}
            className="t4t-focus inline-flex min-h-[44px] items-center gap-2 rounded-full border border-[hsl(var(--t4t-hairline))] bg-card px-3.5 text-sm font-medium shadow-[0_1px_2px_rgba(15,23,42,0.04)] transition-colors duration-150 hover:border-[hsl(var(--t4t-cta))]/40 hover:bg-muted"
            data-testid="city-selector-trigger"
          >
            <MapPin className="h-4 w-4 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
            <span data-testid="header-current-city">{city ? city.name : "Choose city"}</span>
            <ChevronDown className="h-4 w-4 text-muted-foreground" aria-hidden="true" />
          </button>
          {isLive && (
            <Link
              to={carry("/tire-match")}
              className="t4t-btn-primary t4t-focus hidden min-h-[44px] px-4 text-sm md:inline-flex"
              data-testid="primary-cta-header"
            >
              Find My Tire Match
            </Link>
          )}
        </div>
      </div>
    </header>
  );
};

const SiteFooter = () => {
  const { cities, stateOf } = useSite();
  const carry = useCarry();
  const groups = [
    { title: "Available locations", items: cities.filter((c) => stateOf(c) === "live"), empty: "None open yet" },
    { title: "Coming soon", items: cities.filter((c) => stateOf(c) !== "live"), empty: null },
  ];

  return (
    <footer className="mt-20 border-t border-[hsl(var(--t4t-hairline))] bg-card" data-testid="site-footer">
      <div className="t4t-container grid gap-10 py-12 sm:grid-cols-2 lg:grid-cols-12">
        <div className="lg:col-span-5">
          <div className="font-heading text-lg font-bold tracking-tight">
            Tires<span className="text-[hsl(var(--t4t-cta))]">4</span>Today
          </div>
          <p className="mt-3 max-w-sm text-sm leading-relaxed text-[hsl(var(--t4t-slate))]" data-testid="footer-all-in-statement">
            One all-in installed price, confirmed by the local shop that installs them — tires,
            mounting, balancing, disposal and taxes included.
          </p>
          <ul className="mt-5 flex flex-wrap gap-x-5 gap-y-2 text-sm text-[hsl(var(--t4t-slate))]">
            <li>No account</li>
            <li>Pay the shop at install</li>
            <li>No obligation</li>
          </ul>
        </div>
        {groups.map((group) =>
          group.items.length === 0 && !group.empty ? null : (
            <nav key={group.title} className="lg:col-span-2" aria-label={group.title}>
              <div className="text-xs font-semibold uppercase tracking-[0.1em] text-[hsl(var(--t4t-slate))]">{group.title}</div>
              <ul className="mt-3 space-y-2">
                {group.items.length === 0 && <li className="text-sm text-muted-foreground">{group.empty}</li>}
                {group.items.map((c) => (
                  <li key={c.slug}>
                    <Link
                      to={carry(`/${c.slug}`)}
                      className="t4t-focus rounded text-sm font-medium text-foreground/80 hover:text-[hsl(var(--t4t-cta))]"
                      data-testid={`footer-city-link-${c.slug}`}
                    >
                      {c.name}
                    </Link>
                  </li>
                ))}
              </ul>
            </nav>
          )
        )}
        {/* Same two doors as the landing page, on every page that has a footer. Shops live in the
            footer of most sites they buy from; putting it here is the least surprising place. */}
        <nav className="lg:col-span-2" aria-label="Shops and desk staff" data-testid="footer-signin">
          <div className="text-xs font-semibold uppercase tracking-[0.1em] text-[hsl(var(--t4t-slate))]">Shops &amp; desk</div>
          <ul className="mt-3 space-y-2">
            <li>
              <Link to="/for-shops" className="t4t-focus rounded text-sm font-semibold text-[hsl(var(--t4t-cta))] hover:underline" data-testid="footer-for-shops">
                List your shop
              </Link>
            </li>
            <li>
              <Link to={carry("/terms#shops")} className="t4t-focus rounded text-sm font-medium text-foreground/80 hover:text-[hsl(var(--t4t-cta))]" data-testid="footer-partner-terms">
                Partner shop terms
              </Link>
            </li>
            <li>
              <Link to="/access?mode=shop" className="t4t-focus rounded text-sm font-medium text-foreground/80 hover:text-[hsl(var(--t4t-cta))]" data-testid="footer-signin-shop">
                Shop sign-in
              </Link>
            </li>
            <li>
              <Link to="/access?mode=desk" className="t4t-focus rounded text-sm font-medium text-foreground/80 hover:text-[hsl(var(--t4t-cta))]" data-testid="footer-signin-desk">
                Desk sign-in
              </Link>
            </li>
          </ul>
        </nav>
      </div>
      <div className="border-t border-[hsl(var(--t4t-hairline))]">
        <div className="t4t-container flex flex-col gap-3 py-5 text-xs text-[hsl(var(--t4t-slate))] sm:flex-row sm:items-center sm:justify-between">
          <span>&copy; {new Date().getFullYear()} Tires4Today. Tires and installation are provided by independent local partner shops.</span>
          <nav className="flex flex-wrap items-center gap-x-4 gap-y-1" aria-label="Legal and contact" data-testid="footer-trust-links">
            <Link to={carry("/contact")} className="t4t-focus rounded hover:text-[hsl(var(--t4t-cta))]" data-testid="footer-contact-link">
              Contact
            </Link>
            <Link to={carry("/privacy")} className="t4t-focus rounded hover:text-[hsl(var(--t4t-cta))]" data-testid="footer-privacy-link">
              Privacy
            </Link>
            <Link to={carry("/terms")} className="t4t-focus rounded hover:text-[hsl(var(--t4t-cta))]" data-testid="footer-terms-link">
              Terms
            </Link>
            <span>Made in Hamilton, Ontario.</span>
          </nav>
        </div>
      </div>
    </footer>
  );
};

export const PageShell = ({ city = null, children }) => (
  <div className="min-h-screen bg-background text-left text-foreground">
    <ReviewBar />
    <SiteHeader city={city} />
    <main>{children}</main>
    <SiteFooter />
    <CitySelector />
    <InterestDialog />
  </div>
);
