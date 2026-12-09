import { useEffect, useState } from "react";
import { ArrowLeft, Check } from "lucide-react";
import { fetchPublicOffers } from "@/lib/offersApi";
import { apiNeedFor, offerTitle, formatPrice, packageForNeed } from "@/lib/offers";

function OfferCard({ offer }) {
  return (
    <article className="rounded-xl border bg-card p-5 shadow-sm" data-testid="offer-card" data-package={offer.package_type}>
      <h3 className="text-lg font-bold" data-testid="offer-title">{offerTitle(offer)}</h3>
      <p className="mt-1 text-sm text-muted-foreground">
        {offer.condition === "used" ? "Used tires" : "New tires"} &middot; {offer.brand_tier === "well_known" ? "Well-known brand" : "Value brand"}
      </p>
      <p className="mt-3 text-sm font-semibold">Includes:</p>
      <ul className="mt-1 grid gap-1 text-sm" data-testid="offer-includes">
        {offer.includes.map((item) => (
          <li key={item} className="flex items-center gap-2">
            <Check className="h-4 w-4 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
            {item}
          </li>
        ))}
      </ul>
      <p className="mt-3 text-sm" data-testid="offer-shop">
        <span className="font-semibold">{offer.shop_name}</span>
        <span data-testid="offer-city"> &middot; Installed in {offer.city_name}</span>
      </p>
    </article>
  );
}

// Offer results (Checkpoint 6). Reached from Step 4. Read-only: no lead, no server write, no appointment
// or inventory promise. The "Request This Offer" action arrives with Checkpoint 7 lead capture.
export default function OffersResults({ city, need, needLabel, tireSize, condition, maxPriceCents, tireType, shop, onBack }) {
  const [state, setState] = useState({ status: "loading", offers: [] });
  const package_ = packageForNeed(need);

  useEffect(() => {
    if (!package_) return undefined;
    let cancelled = false;
    setState({ status: "loading", offers: [] });
    fetchPublicOffers({ city, need: apiNeedFor(need), size: tireSize, condition, maxPriceCents, tireType, shop })
      .then((offers) => !cancelled && setState({ status: "done", offers }))
      .catch(() => !cancelled && setState({ status: "error", offers: [] }));
    return () => { cancelled = true; };
  }, [city, need, tireSize, condition, maxPriceCents, tireType, shop, package_]);

  return (
    <section aria-labelledby="wizard-results-heading" data-testid="wizard-results">
      <p className="text-sm font-semibold text-muted-foreground">Your matches</p>
      <h2 id="wizard-results-heading" className="mt-1 text-2xl font-bold tracking-tight sm:text-3xl">
        {package_ ? `${package_ === "pair" ? "Pair" : "Set of 4"} offers for ${tireSize}` : "We can help you find the right option"}
      </h2>
      {package_ && (
        <p className="mt-2 text-sm leading-relaxed text-muted-foreground" data-testid="results-summary">
          {[needLabel, `exact size ${tireSize}`].filter(Boolean).join(" · ")}
        </p>
      )}

      {!package_ && (
        <p className="mt-3 text-sm leading-relaxed text-muted-foreground" data-testid="results-review-needed">
          We don’t have confirmed offers to show for this option yet. Nothing has been sent.
        </p>
      )}
      {package_ && state.status === "loading" && <p className="mt-4 text-sm" role="status">Checking confirmed offers…</p>}
      {package_ && state.status === "error" && (
        <p className="mt-4 text-sm font-medium text-destructive" role="alert" data-testid="results-error">
          We couldn’t load offers. Please go back and try again.
        </p>
      )}
      {package_ && state.status === "done" && state.offers.length === 0 && (
        <div className="mt-4 rounded-xl border bg-secondary p-4 text-sm" data-testid="results-empty">
          <p className="block font-semibold">No exact match for {tireSize} right now.</p>
          <p className="mt-2">We can still check nearby sizes and partner-shop inventory. Requesting options opens soon.</p>
          <p className="mt-2 text-muted-foreground">Nothing has been sent. Offers are confirmed by shops and may change.</p>
        </div>
      )}
      {package_ && state.status === "done" && state.offers.length > 0 && (
        <div className="mt-5 grid gap-4" data-testid="results-list">
          <p className="text-sm text-muted-foreground">Exact size matches, lowest all-in price first.</p>
          {state.offers.map((offer) => (
            <OfferCard key={offer.id} offer={offer} />
          ))}
        </div>
      )}

      <div className="mt-7">
        {onBack && <button type="button" onClick={onBack} className="t4t-btn-secondary t4t-focus w-full sm:w-auto" data-testid="wizard-back-to-preferences">
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          Change my preferences
        </button>}
      </div>
    </section>
  );
}
