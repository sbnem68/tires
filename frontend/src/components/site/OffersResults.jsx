import { useEffect, useState } from "react";
import { ArrowLeft, ArrowRight, Check, ShieldCheck, Tag, Wrench } from "lucide-react";
import OfferPhotos from "@/components/site/OfferPhotos";
import { fetchPublicOffers } from "@/lib/offersApi";
import { DESK_PROMISE } from "@/lib/desk";
import {
  apiNeedFor, offerTitle, formatPrice, freshnessLine, packageForNeed,
  packageWord, tireCountFor, tireCountLabel,
} from "@/lib/offers";

// Per-tire figures are exact division results, so they keep cents: $142.50, never $142.5.
const formatPerTire = (cents, count) => `$${(cents / count / 100).toFixed(2)}`;

const CARD_BADGE = "inline-flex items-center gap-1 rounded-full bg-[hsl(var(--t4t-wash-1))] px-2.5 py-1 text-xs font-semibold text-[hsl(var(--t4t-cta))]";

function OfferCard({ offer, showLowestBadge, onRequest }) {
  // "Pair" and "set of 4" are shop words. The count is what a driver and a shop actually agree on, so
  // it is on the card in plain numbers, and the per-tire figure is a guide rather than a price tag.
  const tireCount = tireCountFor(offer.package_type);
  const word = packageWord(offer.package_type);
  // The whole difference between this and a classified ad: a person at the shop stood behind this price
  // inside the last week. It says who checked and when, and still promises nothing about stock.
  const freshness = freshnessLine(offer);
  return (
    <article
      className="rounded-xl border bg-card p-5 shadow-sm sm:p-6"
      data-testid="offer-card"
      data-package={offer.package_type}
    >
      <div className="flex items-start justify-between gap-3">
        <div>
          <h3 className="text-base font-bold leading-snug" data-testid="offer-title">{offerTitle(offer)}</h3>
          <p className="mt-1 text-sm text-muted-foreground">
            {offer.condition === "used" ? "Used tires" : "New tires"} &middot;{" "}
            {offer.brand_tier === "well_known" ? "Well-known brand" : "Value brand"}
          </p>
        </div>
        <div className="flex shrink-0 flex-col items-end gap-1.5">
          {tireCount && (
            <span className={CARD_BADGE} data-testid="offer-tire-count">{tireCountLabel(offer.package_type)}</span>
          )}
          {showLowestBadge && (
            <span className={CARD_BADGE} data-testid="offer-badge-lowest">Lowest price</span>
          )}
        </div>
      </div>

      <OfferPhotos
        photos={offer.photos}
        alt={`${offer.brand} ${offer.package_label} at ${offer.shop_name}`}
        className="mt-4"
      />

      <div className="mt-4 flex flex-wrap items-end gap-x-3 gap-y-1">
        <p className="text-3xl font-bold tracking-tight tabular-nums" data-testid="offer-price">
          {formatPrice(offer.price_all_in_cents)}
        </p>
        <p className="pb-1 text-sm font-medium text-muted-foreground">
          all-in for {tireCount ? `${tireCount} tires` : "the job"}
        </p>
      </div>
      <p className="mt-1 text-xs text-muted-foreground">Taxes, mounting, balancing and disposal included. Nothing added at the counter.</p>
      {/* Per-tire is how people compare, so it stays - but folded away and labelled as a guide, because
          a second big number beside the real price reads like a second charge. */}
      {tireCount && (
        <details className="mt-2 rounded-lg bg-secondary/60 px-3 py-2" data-testid="offer-per-tire">
          <summary className="t4t-focus cursor-pointer text-sm font-medium text-muted-foreground">
            About {formatPerTire(offer.price_all_in_cents, tireCount)} a tire
          </summary>
          <p className="mt-1.5 text-xs leading-relaxed text-muted-foreground">
            {formatPrice(offer.price_all_in_cents)} is the whole job for {tireCount} tires, so that is{" "}
            {formatPerTire(offer.price_all_in_cents, tireCount)} each. It is a guide for comparing offers,
            not a separate charge - and you are not paying {tireCount} times anything at the counter.
          </p>
        </details>
      )}

      <p className="mt-4 text-sm font-semibold">Included</p>
      <ul className="mt-2 grid grid-cols-2 gap-1.5 text-sm" data-testid="offer-includes">
        {offer.includes.map((item) => (
          <li key={item} className="flex items-center gap-2">
            <Check className="h-4 w-4 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
            {item}
          </li>
        ))}
      </ul>

      <p className="mt-3 border-t pt-3 text-sm" data-testid="offer-shop">
        <span className="font-semibold">{offer.shop_name}</span>
        <span data-testid="offer-city"> &middot; gave us this price &middot; Installed in {offer.city_name}</span>
      </p>
      {freshness && (
        <p className="mt-1 text-xs font-medium text-[hsl(var(--t4t-cta))]" data-testid="offer-freshness">
          <ShieldCheck className="mr-1 inline h-3.5 w-3.5 align-[-2px]" aria-hidden="true" />
          {freshness}
        </p>
      )}

      {onRequest && (
        <button
          type="button"
          onClick={() => onRequest(offer)}
          className="t4t-btn-primary t4t-focus mt-4 w-full"
          data-testid="offer-request"
        >
          Ask about this offer
          <ArrowRight className="h-4 w-4" aria-hidden="true" />
        </button>
      )}
      {onRequest && (
        <>
        <p className="mt-2 text-xs text-muted-foreground" data-testid="offer-ask-note">
          Asking sends your details to us, not to the shop. A person rings {offer.shop_name} and
          checks these {tireCount ? `${tireCount} tires (${word})` : "tires"} in with them, then replies
          with a yes, or with the closest alternatives.
        </p>
        {/* The other half of the decision: who answers, and how long they wait. Said here because
            this is the moment "ask" competes with phoning the shop directly. */}
        <p className="mt-1 text-xs font-medium text-muted-foreground" data-testid="offer-desk-promise">
          {DESK_PROMISE}
        </p>
        </>
      )}
    </article>
  );
}

// Offer results (Checkpoint 6), plus the Checkpoint 7 hand-off into lead capture. Showing offers still
// writes nothing: a request only leaves this screen when the driver sends their details on step 6.
// Nothing here promises inventory, a booking or an appointment.
export default function OffersResults({
  city,
  need,
  needLabel,
  tireSize,
  condition,
  maxPriceCents,
  tireType,
  shop,
  onBack,
  onChangeSize,
  onRequestOffer,
  onSwitchNeed,
}) {
  const [result, setResult] = useState({ status: "loading", offers: [] });
  const [showOverBudget, setShowOverBudget] = useState(false);
  // Filled only when a pair search finds nothing and the same shops offer sets of four instead.
  const [biggerPackage, setBiggerPackage] = useState(null);
  const package_ = packageForNeed(need);
  // Only ever the bigger package. A driver who asked for four is not helped by being talked down to
  // two tires, but a driver who asked for two may well take four rather than walk away.
  const biggerNeed = apiNeedFor(need) === "buy_2_tires" ? "buy_4" : null;

  useEffect(() => {
    if (!package_) return undefined;
    let cancelled = false;
    const base = { city, need: apiNeedFor(need), size: tireSize, condition, tireType, shop };
    const cap = showOverBudget ? null : maxPriceCents;

    setResult({ status: "loading", offers: [] });
    setBiggerPackage(null);
    (async () => {
      try {
        const offers = await fetchPublicOffers({ ...base, maxPriceCents: cap });
        if (cancelled) return;
        // A hard budget cap must never silently hide the whole market. If the cap empties the
        // results, check once without it so the driver can choose to widen the budget.
        if (offers.length === 0 && maxPriceCents && !showOverBudget) {
          const uncapped = await fetchPublicOffers({ ...base, maxPriceCents: null });
          if (cancelled) return;
          if (uncapped.length > 0) {
            setResult({ status: "done", offers: [], overBudget: uncapped });
            return;
          }
        }
        // Still nothing: the pair may simply not be posted, while a set of four is. Offered inside
        // this screen rather than behind a walk back through the wizard, and never over the budget.
        if (offers.length === 0 && biggerNeed) {
          const sets = await fetchPublicOffers({ ...base, need: apiNeedFor(biggerNeed), maxPriceCents: null });
          if (cancelled) return;
          const affordable = maxPriceCents ? sets.filter((offer) => offer.price_all_in_cents <= maxPriceCents) : sets;
          if (affordable.length > 0) setBiggerPackage(affordable);
        }
        if (!cancelled) setResult({ status: "done", offers });
      } catch {
        if (!cancelled) setResult({ status: "error", offers: [] });
      }
    })();
    return () => { cancelled = true; };
  }, [city, need, tireSize, condition, maxPriceCents, tireType, shop, package_, showOverBudget, biggerNeed]);

  // The list claims "lowest all-in price first", so enforce it rather than trusting input order.
  const offers = [...(result.offers || [])].sort((a, b) => a.price_all_in_cents - b.price_all_in_cents);
  const overBudget = [...(result.overBudget || [])].sort((a, b) => a.price_all_in_cents - b.price_all_in_cents);


  return (
    <section aria-labelledby="wizard-results-heading" data-testid="wizard-results">
      <p className="text-sm font-semibold text-muted-foreground">Your matches</p>
      <h2 id="wizard-results-heading" className="mt-1 text-2xl font-bold tracking-tight sm:text-3xl">
        {package_
          ? `${tireCountLabel(package_)} for ${tireSize}`
          : "We can help you find the right option"}
      </h2>
      {package_ && (
        <p className="mt-2 text-sm leading-relaxed text-muted-foreground" data-testid="results-summary">
          {[needLabel, `exact size ${tireSize}`].filter(Boolean).join(" · ")}
        </p>
      )}

      {!package_ && (
        <p className="mt-3 text-sm leading-relaxed text-muted-foreground" data-testid="results-review-needed">
          We don’t have an available offer for this option yet. Nothing has been sent.
        </p>
      )}
      {package_ && result.status === "loading" && <p className="mt-4 text-sm" role="status">Checking available offers…</p>}
      {package_ && result.status === "error" && (
        <p className="mt-4 text-sm font-medium text-destructive" role="alert" data-testid="results-error">
          We couldn’t load offers. Please go back and try again.
        </p>
      )}

      {package_ && result.status === "done" && offers.length === 0 && (
        <div className="mt-4 rounded-xl border bg-secondary p-4 text-sm" data-testid="results-empty">
          <p className="font-semibold">No exact match for {tireSize} right now.</p>
          {overBudget.length > 0 ? (
            <>
              <p className="mt-2">
                {overBudget.length} confirmed {overBudget.length === 1 ? "offer goes" : "offers go"} over your budget
                {" "}starting at {formatPrice(overBudget[0].price_all_in_cents)} all-in. We held them back so nothing
                comes as a surprise.
              </p>
              <button
                type="button"
                onClick={() => setShowOverBudget(true)}
                className="t4t-btn-secondary t4t-focus mt-3 w-full sm:w-auto"
                data-testid="results-show-over-budget"
              >
                Show those {overBudget.length === 1 ? "prices" : "offers"}
              </button>
            </>
          ) : biggerPackage ? (
            <>
              <p className="mt-2" data-testid="results-bigger-package">
                No pair is posted for {tireSize} right now, but {biggerPackage.length === 1
                  ? "a shop here quotes a set of four"
                  : `${biggerPackage.length} offers here are sets of four`} from{" "}
                {formatPrice(biggerPackage[0].price_all_in_cents)} all-in, and four tires priced
                together usually cost less per tire than a pair.
              </p>
              {onSwitchNeed && (
                <button
                  type="button"
                  onClick={onSwitchNeed}
                  className="t4t-btn-secondary t4t-focus mt-3 w-full sm:w-auto"
                  data-testid="results-show-sets"
                >
                  Show sets of four
                </button>
              )}
            </>
          ) : (
            <p className="mt-2">We can still check nearby sizes and partner-shop inventory.</p>
          )}
          <p className="mt-2 text-muted-foreground">Nothing has been sent. Offers are confirmed by shops and may change.</p>
          {onRequestOffer && (
            <button
              type="button"
              onClick={() => onRequestOffer(null)}
              className="t4t-btn-primary t4t-focus mt-3 w-full sm:w-auto"
              data-testid="results-request-options"
            >
              Ask about these options
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </button>
          )}
        </div>
      )}

      {package_ && result.status === "done" && offers.length > 0 && (
        <div className="mt-5 grid gap-4" data-testid="results-list">
          <p className="text-sm text-muted-foreground" data-testid="results-count">
            {offers.length === 1
              ? "1 available offer in your city."
              : `${offers.length} available offers, lowest all-in price first.`}
            {showOverBudget && " Your budget cap is lifted."}
          </p>
          <p className="-mt-3 text-xs text-muted-foreground" data-testid="results-availability">
            These are posted offers, not locked stock. We confirm availability with the shop when you
            ask - a person checks the tires in - and reply with a yes, or with the closest alternatives.
            Every price here is one the shop stood behind this week.
          </p>
          {offers.map((offer, index) => (
            <OfferCard
              key={offer.id}
              offer={offer}
              showLowestBadge={index === 0 && offers.length > 1}
              onRequest={onRequestOffer}
            />
          ))}
          {onRequestOffer && (
            <button
              type="button"
              onClick={() => onRequestOffer(null)}
              className="t4t-btn-primary t4t-focus w-full sm:w-auto"
              data-testid="results-request-options"
            >
              Ask about these options
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </button>
          )}
        </div>
      )}

      {package_ && result.status === "done" && (
        <ul className="mt-5 grid gap-2 rounded-xl border bg-card p-4 text-sm text-muted-foreground sm:grid-cols-3" data-testid="results-trust">
          <li className="flex items-start gap-2"><Tag className="mt-0.5 h-4 w-4 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />One all-in price</li>
          <li className="flex items-start gap-2"><Wrench className="mt-0.5 h-4 w-4 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />Installed by the shop</li>
          <li className="flex items-start gap-2"><ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />Re-checked with the shop every week</li>
        </ul>
      )}

      <div className="mt-6 flex flex-col gap-3 sm:flex-row">
        {onBack && (
          <button type="button" onClick={onBack} className="t4t-btn-secondary t4t-focus w-full sm:w-auto" data-testid="wizard-back-to-preferences">
            <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            Change my preferences
          </button>
        )}
        {onChangeSize && (
          <button type="button" onClick={onChangeSize} className="t4t-btn-secondary t4t-focus w-full sm:w-auto" data-testid="wizard-back-to-size">
            Change tire size
          </button>
        )}
      </div>
    </section>
  );
}
