import { useEffect, useState } from "react";
import { ArrowLeft, Check } from "lucide-react";
import { fetchPublicOffers } from "@/lib/api";
import { offerTitle, formatPrice, packageForNeed } from "@/lib/offers";

function OfferCard({ offer, selected, onSelect }) {
  return (
    <article className="rounded-xl border bg-card p-5 shadow-sm" data-testid="offer-card" data-package={offer.package_type}>
      <h3 className="text-lg font-bold" data-testid="offer-title">{offerTitle(offer)}</h3>
      <p className="mt-1 text-sm text-muted-foreground">
        {offer.condition === "used" ? "Used tires" : "New tires"} &middot; {offer.brand_tier === "well_known" ? "Well-known brand" : "Semi-known brand"}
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
        {offer.availability_note ? <span className="text-muted-foreground"> &middot; {offer.availability_note}</span> : null}
      </p>
      <button
        type="button"
        onClick={() => onSelect(offer)}
        className="t4t-btn-primary t4t-focus mt-4 w-full sm:w-auto"
        data-testid="offer-request"
      >
        {selected ? "Offer selected" : "Request This Offer"}
      </button>
      {selected && (
        <p className="mt-3 rounded-lg bg-[hsl(var(--t4t-wash-1))] p-3 text-sm" role="status" data-testid="offer-request-note">
          Saved on this device. Your request will be submitted in the next step. Nothing has been sent yet.
        </p>
      )}
    </article>
  );
}

// Step 4: confirmed offers for the driver's city, size and need. Read-only; no lead is created.
export default function OffersResults({ city, need, tireSize, shop, selectedOfferId, onSelectOffer, onBack }) {
  const [state, setState] = useState({ status: "loading", offers: [] });
  const package_ = packageForNeed(need);

  useEffect(() => {
    if (!package_) return undefined;
    let cancelled = false;
    setState({ status: "loading", offers: [] });
    fetchPublicOffers({ city, need, size: tireSize, shop })
      .then((offers) => !cancelled && setState({ status: "done", offers }))
      .catch(() => !cancelled && setState({ status: "error", offers: [] }));
    return () => { cancelled = true; };
  }, [city, need, tireSize, shop, package_]);

  return (
    <section aria-labelledby="wizard-results-heading" data-testid="wizard-results">
      <p className="text-sm font-semibold text-muted-foreground">Your matches</p>
      <h2 id="wizard-results-heading" className="mt-1 text-2xl font-bold tracking-tight sm:text-3xl">
        {package_ ? `${package_ === "pair" ? "Pair" : "Set of 4"} offers for ${tireSize}` : "We can help you find the right option"}
      </h2>

      {!package_ && (
        <p className="mt-3 text-sm leading-relaxed text-muted-foreground" data-testid="results-review-needed">
          We can help you find the right option. Submit your request and we’ll review available options with you.
          Nothing has been sent yet.
        </p>
      )}
      {package_ && state.status === "loading" && <p className="mt-4 text-sm" role="status">Checking confirmed offers…</p>}
      {package_ && state.status === "error" && (
        <p className="mt-4 text-sm font-medium text-destructive" role="alert" data-testid="results-error">
          We couldn’t load offers. Please go back and try again.
        </p>
      )}
      {package_ && state.status === "done" && state.offers.length === 0 && (
        <p className="mt-4 rounded-xl border bg-secondary p-4 text-sm" data-testid="results-empty">
          <span className="block font-semibold">No exact match for {tireSize} right now.</span>
          <span className="mt-2 block">
            We can still check nearby sizes and partner-shop inventory. Submit your request and we’ll text you available options.
          </span>
        </p>
      )}
      {package_ && state.status === "done" && state.offers.length > 0 && (
        <div className="mt-5 grid gap-4" data-testid="results-list">
          <p className="text-sm text-muted-foreground">Exact size matches, lowest all-in price first.</p>
          {state.offers.map((offer) => (
            <OfferCard key={offer.id} offer={offer} selected={offer.id === selectedOfferId} onSelect={onSelectOffer} />
          ))}
        </div>
      )}

      <div className="mt-7">
        <button type="button" onClick={onBack} className="t4t-btn-secondary t4t-focus w-full sm:w-auto" data-testid="wizard-back-to-step-three">
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          Change tire size
        </button>
      </div>
    </section>
  );
}
