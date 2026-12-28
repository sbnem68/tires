import { Link } from "react-router-dom";
import { motion, useReducedMotion } from "framer-motion";
import { ArrowRight, Check, Clock, MapPin, PauseCircle, Receipt, ShieldCheck, Wrench } from "lucide-react";
import { useCarry } from "@/components/site/PageShell";
import { useSite } from "@/context/SiteContext";

const useEnter = () => {
  const reduce = useReducedMotion();
  return {
    initial: reduce ? false : { opacity: 0, y: 8 },
    animate: { opacity: 1, y: 0 },
    transition: { duration: 0.35, ease: [0.22, 1, 0.36, 1] },
  };
};

const HeroFrame = ({ children, testId, state }) => (
  <section className="t4t-container pt-6 sm:pt-10" data-testid={testId} data-city-state={state}>
    <div className="relative overflow-hidden rounded-[20px] border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))]">
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 opacity-[0.55] [background-image:linear-gradient(to_right,rgba(15,23,42,0.045)_1px,transparent_1px),linear-gradient(to_bottom,rgba(15,23,42,0.045)_1px,transparent_1px)] [background-size:56px_56px] [mask-image:radial-gradient(120%_100%_at_15%_0%,black,transparent_72%)]"
      />
      <div className="relative px-5 py-10 sm:px-10 sm:py-14 lg:px-14 lg:py-16">{children}</div>
    </div>
  </section>
);

const ASKS = [
  { icon: Receipt, label: "One all-in installed price", detail: "Tires, mounting, balancing, disposal and taxes" },
  { icon: Wrench, label: "The shop that fits them", detail: "Name, address and phone, so you can call ahead" },
  { icon: Clock, label: "A time they can take you", detail: "Held for a few days, not an open-ended estimate" },
];

/** Live city: the approved hero copy. Only rendered when the city state is live. */
export const LiveHero = ({ city, activeSize = "" }) => {
  const enter = useEnter();
  const carry = useCarry();
  const { openSelector } = useSite();

  return (
    <HeroFrame testId="hero-live" state="live">
      <div className="grid grid-cols-1 gap-10 lg:grid-cols-12 lg:items-center lg:gap-14">
        <motion.div className="lg:col-span-7" {...enter}>
          <p className="t4t-eyebrow" data-testid="hero-eyebrow">
            {city.name}, {city.province_code || "ON"} &middot; {activeSize ? `${activeSize} installed` : "all-season, winter & used tires"}
          </p>
          <h1 className="mt-4 text-balance text-[2.1rem] font-bold leading-[1.04] tracking-[-0.03em] sm:text-5xl lg:text-[3.4rem]" data-testid="hero-title">
            {activeSize ? `${activeSize} Tires Installed in ${city.name}` : `Tires Installed in ${city.name}`}
          </h1>
          <p className="mt-4 font-heading text-lg font-semibold text-[hsl(var(--t4t-cta))] sm:text-xl" data-testid="hero-subhead">
            Real all-in prices, confirmed by the shop that fits them.
          </p>
          <p className="mt-5 max-w-xl text-[17px] leading-relaxed text-[hsl(var(--t4t-slate))] sm:text-lg" data-testid="hero-body">
            {activeSize
              ? `Compare verified ${activeSize} pairs and sets from partner shops in ${city.name}, or ask for another option at one clear all-in installed price.`
              : `Tell us your vehicle and tire needs. We check with partner shops in ${city.name} and come back with one installed price you can accept in a tap.`}
          </p>
          <div className="mt-8 flex flex-col gap-3 sm:flex-row sm:items-center">
            <Link to={carry("/tire-match")} className="t4t-btn-primary t4t-focus group w-full sm:w-auto" data-testid="primary-cta-hero">
              Find My Tire Match
              <ArrowRight className="h-5 w-5" aria-hidden="true" />
            </Link>
            <button type="button" onClick={openSelector} className="t4t-btn-secondary t4t-focus w-full sm:w-auto" data-testid="hero-change-city-button">
              <MapPin className="h-4 w-4" aria-hidden="true" />
              Change location
            </button>
          </div>
          <div className="mt-6 flex flex-wrap items-center gap-x-5 gap-y-2 text-sm text-[hsl(var(--t4t-slate))]" data-testid="hero-trust-line">
            <span className="inline-flex items-center gap-1.5">
              <ShieldCheck className="h-4 w-4 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
              No cost to ask
            </span>
            <span className="inline-flex items-center gap-1.5">
              <Check className="h-4 w-4 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
              Nothing to pay now
            </span>
            <span className="inline-flex items-center gap-1.5">
              <Clock className="h-4 w-4 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
              Booked only once the shop confirms
            </span>
          </div>
        </motion.div>

        <motion.aside className="lg:col-span-5" {...enter} transition={{ ...enter.transition, delay: 0.08 }}>
          {/* What comes back is the thing being sold, so the card shows the shape of the answer
              rather than the shape of the form. No price is invented: the numbers are placeholders
              only in the sense that the shop fills them in. */}
          <div className="rounded-2xl border border-[hsl(var(--t4t-hairline))] bg-card p-6 shadow-[var(--t4t-shadow-card)]" data-testid="hero-what-we-ask">
            <div className="flex items-center justify-between gap-3">
              <h2 className="text-base font-semibold">What comes back to you</h2>
              <span className="rounded-full bg-[hsl(var(--t4t-surface-2))] px-2.5 py-1 text-[11px] font-semibold uppercase tracking-[0.08em] text-[hsl(var(--t4t-slate))]">
                One message
              </span>
            </div>
            <ul className="mt-5 space-y-4">
              {ASKS.map(({ icon: Icon, label, detail }) => (
                <li key={label} className="flex items-start gap-3">
                  <span className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))]">
                    <Icon className="h-[18px] w-[18px] text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                  </span>
                  <span>
                    <span className="block text-sm font-semibold">{label}</span>
                    <span className="block text-sm leading-relaxed text-[hsl(var(--t4t-slate))]">{detail}</span>
                  </span>
                </li>
              ))}
            </ul>
            <p className="mt-5 flex items-start gap-2 border-t border-[hsl(var(--t4t-hairline))] pt-4 text-sm text-[hsl(var(--t4t-slate))]">
              <Check className="mt-0.5 h-4 w-4 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
              Confirmed with the shop, not estimated by us.
            </p>
          </div>
        </motion.aside>
      </div>
    </HeroFrame>
  );
};

/** Planned and onboarding cities look the same publicly: no availability is implied. */
export const ComingSoonHero = ({ city }) => {
  const enter = useEnter();
  const { openSelector, openInterest } = useSite();

  return (
    <HeroFrame testId="hero-coming-soon" state="coming_soon">
      <motion.div className="max-w-2xl" {...enter}>
        <span
          className="inline-flex items-center gap-2 rounded-full border border-[hsl(var(--t4t-warning-border))] bg-[hsl(var(--t4t-warning-bg))] px-3 py-1 text-sm font-medium text-[hsl(var(--t4t-warning-ink))]"
          data-testid="coming-soon-badge"
        >
          <Clock className="h-4 w-4" aria-hidden="true" />
          Coming soon &mdash; register interest
        </span>
        <h1 className="mt-5 text-4xl font-bold leading-[1.05] tracking-tight sm:text-5xl" data-testid="hero-title">
          Tires4Today is not in {city.name} yet
        </h1>
        <p className="mt-5 text-base leading-relaxed text-foreground sm:text-lg" data-testid="not-launched-message">
          We&rsquo;re not taking tire-match requests in this location yet. You can register interest, or choose an
          available location you&rsquo;re willing to visit.
        </p>
        <div className="mt-8 flex flex-col gap-3 sm:flex-row">
          <button type="button" onClick={() => openInterest(city)} className="t4t-btn-primary t4t-focus w-full sm:w-auto" data-testid="register-interest-button">
            Register interest
          </button>
          <button type="button" onClick={openSelector} className="t4t-btn-secondary t4t-focus w-full sm:w-auto" data-testid="choose-location-button">
            <MapPin className="h-4 w-4" aria-hidden="true" />
            Choose another location
          </button>
        </div>
      </motion.div>
    </HeroFrame>
  );
};

export const PausedHero = ({ city }) => {
  const enter = useEnter();
  const { openSelector } = useSite();

  return (
    <HeroFrame testId="hero-paused" state="paused">
      <motion.div className="max-w-2xl" {...enter}>
        <span className="inline-flex items-center gap-2 rounded-full border bg-muted px-3 py-1 text-sm font-medium text-foreground" data-testid="paused-badge">
          <PauseCircle className="h-4 w-4" aria-hidden="true" />
          Temporarily paused
        </span>
        <h1 className="mt-5 text-4xl font-bold leading-[1.05] tracking-tight sm:text-5xl" data-testid="hero-title">
          Tire-match requests are paused in {city.name}
        </h1>
        <p className="mt-5 text-base leading-relaxed text-foreground sm:text-lg" data-testid="paused-message">
          We&rsquo;re not taking new tire-match requests in this location right now. You can choose an available
          location you&rsquo;re willing to visit.
        </p>
        <div className="mt-8">
          <button type="button" onClick={openSelector} className="t4t-btn-primary t4t-focus w-full sm:w-auto" data-testid="paused-choose-location-button">
            <MapPin className="h-4 w-4" aria-hidden="true" />
            Choose another location
          </button>
        </div>
      </motion.div>
    </HeroFrame>
  );
};
