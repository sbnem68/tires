import { useEffect, useMemo, useState } from "react";
import { ArrowLeft, ArrowRight, Check, Clock, EyeOff, MapPin, ShieldCheck, Tag, Wrench } from "lucide-react";
import OfferPhotos from "@/components/site/OfferPhotos";
import { fetchPublicOffers } from "@/lib/offersApi";
import { DESK_PROMISE } from "@/lib/desk";
import { BUDGET_OPTIONS, maxPriceCentsFor } from "@/lib/tireMatchWizard";
import {
  apiNeedFor, offerTitle, formatPrice, fourForLine, freshnessLine, packageForNeed,
  shopAreaLabel, tireCountFor, tireCountLabel,
} from "@/lib/offers";

// Per-tire figures are exact division results, so they keep cents: $142.50, never $142.5.
const formatPerTire = (cents, count) => `$${(cents / count / 100).toFixed(2)}`;

const BADGE = "inline-flex items-center gap-1 rounded-full border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] px-2.5 py-1 text-[11px] font-semibold text-[hsl(var(--t4t-slate))]";
const BADGE_STRONG = "inline-flex items-center gap-1 rounded-full bg-[hsl(var(--t4t-cta))] px-2.5 py-1 text-[11px] font-semibold text-white";

const CONDITION_FILTERS = [
  { value: "any", label: "New & used" },
  { value: "new", label: "New only" },
  { value: "used", label: "Used only" },
];

// The plain reason a card is worth a look, drawn from real data only: the cheapest, a quality pick,
// or the one a shop confirmed most recently. Never invented.
const REASON_LABELS = {
  lowest: "Lowest price",
  best: "Best match",
  soonest: "Soonest fit",
};

/**
 * One offer, read top down: what it is, roughly where, and the number. The shop's name is never on
 * the card - a driver sees the area and an all-in price, and the name is revealed only once a price
 * and time are accepted. The button is a concierge check, not a hand-off.
 *
 * Exported because the shop page previews its own slot with this exact card (AG-0116), so what a shop
 * checks is what a driver sees.
 */
export function OfferCard({ offer, reason, showLowestBadge, onRequest, index, four }) {
  const tireCount = tireCountFor(offer.package_type);
  const freshness = freshnessLine(offer);
  const hasPhotos = (offer.photos || []).some((photo) => photo && photo.url);

  return (
    <article
      className="group overflow-hidden rounded-2xl border border-[hsl(var(--t4t-hairline))] bg-card p-4 shadow-[var(--t4t-shadow-card)] transition-shadow duration-200 hover:shadow-[var(--t4t-shadow-lift)] sm:p-5"
      data-testid="offer-card"
      data-package={offer.package_type}
      style={{ animationDelay: `${Math.min(index, 4) * 40}ms` }}
    >
      <div className="flex items-start justify-between gap-4">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-1.5">
            {reason && (
              <span className={BADGE_STRONG} data-testid={`offer-reason-${reason}`}>{REASON_LABELS[reason]}</span>
            )}
            {tireCount && (
              <span className={BADGE} data-testid="offer-tire-count">{tireCountLabel(offer.package_type)}</span>
            )}
          </div>
          <h3 className="mt-2 text-[16px] font-bold leading-snug tracking-[-0.01em]" data-testid="offer-title">
            {offerTitle(offer)}
          </h3>
          <p className="mt-1 text-[13px] text-[hsl(var(--t4t-slate))]">
            {offer.condition === "used" ? "Used tires" : "New tires"} &middot;{" "}
            {offer.brand_tier === "well_known" ? "Well-known brand" : "Value brand"}
          </p>
        </div>

        <div className="shrink-0 text-right">
          <p className="t4t-price text-[1.75rem] font-bold leading-none sm:text-[2rem]" data-testid="offer-price">
            {formatPrice(offer.price_all_in_cents)}
          </p>
          <p className="mt-1.5 text-[12px] font-medium leading-tight text-[hsl(var(--t4t-slate))]">
            all-in for {tireCount ? `${tireCount} tires` : "the job"}
          </p>
          <p className="mt-1 hidden text-[11px] leading-snug text-[hsl(var(--t4t-slate))] sm:block">
            Taxes, mounting, balancing and disposal included.
          </p>
        </div>
      </div>

      {hasPhotos && (
        <div className="mt-4 border-t border-[hsl(var(--t4t-hairline))] pt-3">
          <OfferPhotos
            photos={offer.photos}
            alt={`${offer.brand} ${offer.package_label}, ${offer.tire_size}`}
          />
        </div>
      )}

      {four && (
        <p className="mt-3 text-[13px] font-medium text-[hsl(var(--t4t-slate))]" data-testid="offer-four-line">
          The same shop does four of these for {formatPrice(four.set_price_cents)} all-in
          {four.saving_cents > 0 ? ` — ${formatPrice(four.saving_cents)} less than two pairs.` : "."}
        </p>
      )}

      <ul className="mt-4 flex flex-wrap items-center gap-x-3 gap-y-1.5 text-[13px] text-[hsl(var(--t4t-slate))]" data-testid="offer-includes">
        {offer.includes.map((item) => (
          <li key={item} className="inline-flex items-center gap-1.5">
            <Check className="h-3.5 w-3.5 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
            {item}
          </li>
        ))}
      </ul>

      <div className="mt-3 flex flex-wrap items-center justify-between gap-x-3 gap-y-1.5 border-t border-[hsl(var(--t4t-hairline))] pt-3">
        <p className="inline-flex items-center gap-1.5 text-[13px]" data-testid="offer-shop">
          <MapPin className="h-3.5 w-3.5 shrink-0 text-[hsl(var(--t4t-slate))]" aria-hidden="true" />
          <span className="font-semibold text-foreground">{shopAreaLabel(offer)}</span>
        </p>
        {freshness && (
          <p className="inline-flex items-center gap-1.5 text-[12px] font-medium text-[hsl(var(--t4t-cta))]" data-testid="offer-freshness">
            <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
            {freshness}
          </p>
        )}
      </div>

      <div className="mt-3 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div className="min-w-0 flex-1">
          {tireCount && (
            <details className="rounded-lg bg-[hsl(var(--t4t-surface-2))] px-3 py-2" data-testid="offer-per-tire">
              <summary className="t4t-focus cursor-pointer text-[13px] font-medium text-[hsl(var(--t4t-slate))]">
                About {formatPerTire(offer.price_all_in_cents, tireCount)} a tire
              </summary>
              <p className="mt-1.5 text-xs leading-relaxed text-[hsl(var(--t4t-slate))]">
                {formatPrice(offer.price_all_in_cents)} is the whole job for {tireCount} tires, so that is{" "}
                {formatPerTire(offer.price_all_in_cents, tireCount)} each. It is a guide for comparing offers,
                not a separate charge - and you are not paying {tireCount} times anything at the counter.
              </p>
            </details>
          )}
        </div>
        {onRequest && (
          <div className="sm:w-[210px] sm:shrink-0">
            <button
              type="button"
              onClick={() => onRequest(offer)}
              className="t4t-btn-primary t4t-focus w-full text-sm"
              data-testid="offer-request"
            >
              Check it&rsquo;s still there for me
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </button>
            <p className="mt-1.5 text-center text-[11px] leading-snug text-[hsl(var(--t4t-slate))]" data-testid="offer-ask-note">
              A person confirms these tires with the shop before you drive anywhere.
            </p>
          </div>
        )}
      </div>
    </article>
  );
}

const FilterChip = ({ active, onClick, children, testId }) => (
  <button
    type="button"
    onClick={onClick}
    aria-pressed={active}
    className={`t4t-focus inline-flex min-h-11 items-center rounded-full border px-3.5 py-2 text-[13px] font-semibold transition-colors ${
      active
        ? "border-[hsl(var(--t4t-cta))] bg-[hsl(var(--t4t-cta))] text-white"
        : "border-[hsl(var(--t4t-hairline))] bg-card text-[hsl(var(--t4t-slate))] hover:border-[hsl(var(--t4t-cta))]/40"
    }`}
    data-testid={testId}
  >
    {children}
  </button>
);

const INITIAL_VISIBLE = 3;

// Offer results, plus the hand-off into lead capture. Showing offers still writes nothing: a request
// only leaves this screen when the driver sends their details. Nothing here promises inventory, a
// booking or an appointment.
export default function OffersResults({
  city,
  need,
  needLabel,
  tireSize,
  tireType,
  budget = "",
  onBudgetChange,
  shop,
  onChangeSize,
  onRequestOffer,
  onSwitchNeed,
}) {
  const [result, setResult] = useState({ status: "loading", offers: [] });
  const [showOverBudget, setShowOverBudget] = useState(false);
  const [condition, setCondition] = useState("any");
  const [expanded, setExpanded] = useState(false);
  const [biggerPackage, setBiggerPackage] = useState(null);
  const [fourSets, setFourSets] = useState([]);
  const package_ = packageForNeed(need);
  const maxPriceCents = maxPriceCentsFor(budget);
  const biggerNeed = apiNeedFor(need) === "buy_2_tires" ? "buy_4" : null;
  const conditionParam = condition === "any" ? undefined : condition;

  useEffect(() => {
    if (!package_) return undefined;
    let cancelled = false;
    const base = { city, need: apiNeedFor(need), size: tireSize, condition: conditionParam, tireType, shop };
    const cap = showOverBudget ? null : maxPriceCents;

    setResult({ status: "loading", offers: [] });
    setBiggerPackage(null);
    setFourSets([]);
    setExpanded(false);
    (async () => {
      try {
        const offers = await fetchPublicOffers({ ...base, maxPriceCents: cap });
        if (cancelled) return;
        if (offers.length === 0 && maxPriceCents && !showOverBudget) {
          const uncapped = await fetchPublicOffers({ ...base, maxPriceCents: null });
          if (cancelled) return;
          if (uncapped.length > 0) {
            setResult({ status: "done", offers: [], overBudget: uncapped });
            return;
          }
        }
        if (offers.length === 0 && biggerNeed) {
          const sets = await fetchPublicOffers({ ...base, need: apiNeedFor(biggerNeed), maxPriceCents: null });
          if (cancelled) return;
          const affordable = maxPriceCents ? sets.filter((offer) => offer.price_all_in_cents <= maxPriceCents) : sets;
          if (affordable.length > 0) setBiggerPackage(affordable);
        }
        if (!cancelled) setResult({ status: "done", offers });
        if (!cancelled && offers.length > 0 && apiNeedFor(need) === "buy_2_tires") {
          try {
            const sets = await fetchPublicOffers({ ...base, need: "buy_4_tires", maxPriceCents: cap });
            if (!cancelled) setFourSets(sets || []);
          } catch {
            if (!cancelled) setFourSets([]);
          }
        }
      } catch {
        if (!cancelled) setResult({ status: "error", offers: [] });
      }
    })();
    return () => { cancelled = true; };
  }, [city, need, tireSize, maxPriceCents, tireType, shop, package_, showOverBudget, biggerNeed, conditionParam]);

  // The list claims "lowest all-in price first", so enforce it rather than trusting input order.
  const offers = useMemo(
    () => [...(result.offers || [])].sort((a, b) => a.price_all_in_cents - b.price_all_in_cents),
    [result.offers],
  );
  const overBudget = [...(result.overBudget || [])].sort((a, b) => a.price_all_in_cents - b.price_all_in_cents);
  const cheapest = offers[0]?.price_all_in_cents;

  // Which card gets which plain reason, from real data: cheapest, a quality pick, the freshest.
  const reasons = useMemo(() => {
    if (offers.length === 0) return {};
    const confirmedAt = (o) => new Date(o?.freshness?.confirmed_at || o?.confirmed_at || 0).getTime() || 0;
    const lowest = offers[0];
    const best = offers.find((o) => o.brand_tier === "well_known" && o.condition === "new") || null;
    const soonest = [...offers].sort((a, b) => confirmedAt(b) - confirmedAt(a))[0];
    const map = {};
    if (lowest && offers.length > 1) map[lowest.id] = "lowest";
    if (best && !map[best.id]) map[best.id] = "best";
    if (soonest && !map[soonest.id]) map[soonest.id] = "soonest";
    return map;
  }, [offers]);

  const visibleOffers = expanded ? offers : offers.slice(0, INITIAL_VISIBLE);
  const hiddenCount = offers.length - visibleOffers.length;

  return (
    <section aria-labelledby="wizard-results-heading" data-testid="wizard-results" className="pb-24 sm:pb-0">
      <p className="t4t-eyebrow">Your matches</p>
      <div className="mt-2 flex flex-wrap items-end justify-between gap-3">
        <h2 id="wizard-results-heading" className="text-[1.7rem] font-bold leading-tight tracking-[-0.025em] sm:text-[2rem]">
          {package_
            ? `${tireCountLabel(package_)} for ${tireSize}`
            : "We can help you find the right option"}
        </h2>
        {package_ && (
          <p className="text-[13px] text-[hsl(var(--t4t-slate))]" data-testid="results-summary">
            {[needLabel, `exact size ${tireSize}`].filter(Boolean).join(" · ")}
          </p>
        )}
      </div>

      {/* The reason to go through Tires4Today, stated once, as a benefit rather than a limitation. */}
      {package_ && (
        <p className="mt-3 flex items-start gap-2 rounded-xl border border-[hsl(var(--t4t-cta))]/25 bg-[hsl(var(--t4t-wash-1))] p-3 text-[13px] leading-relaxed text-[hsl(var(--t4t-slate))]" data-testid="results-hidden-shop-note">
          <EyeOff className="mt-0.5 h-4 w-4 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
          <span>We name the shop the moment your tires and time are confirmed, so you never drive to a set that&rsquo;s gone. Until then, every price here is one a shop stood behind this week.</span>
        </p>
      )}

      {!package_ && (
        <p className="mt-3 text-[15px] leading-relaxed text-[hsl(var(--t4t-slate))]" data-testid="results-review-needed">
          We don’t have an available offer for this option yet. Nothing has been sent.
        </p>
      )}

      {/* One-tap filters replace the old questions asked before any price was shown. */}
      {package_ && (
        <div className="mt-4 space-y-2.5" data-testid="results-filters">
          <div className="flex flex-wrap items-center gap-2" data-testid="results-filter-budget">
            <span className="text-[12px] font-semibold uppercase tracking-[0.06em] text-[hsl(var(--t4t-slate))]">Budget</span>
            <FilterChip active={!budget} onClick={() => onBudgetChange && onBudgetChange("")} testId="budget-chip-any">Any</FilterChip>
            {BUDGET_OPTIONS.filter((option) => option.maxPriceCents).map((option) => (
              <FilterChip key={option.value} active={budget === option.value}
                onClick={() => onBudgetChange && onBudgetChange(budget === option.value ? "" : option.value)}
                testId={`budget-chip-${option.value}`}>
                {option.label}
              </FilterChip>
            ))}
          </div>
          <div className="flex flex-wrap items-center gap-2" data-testid="results-filter-condition">
            <span className="text-[12px] font-semibold uppercase tracking-[0.06em] text-[hsl(var(--t4t-slate))]">Tires</span>
            {CONDITION_FILTERS.map((option) => (
              <FilterChip key={option.value} active={condition === option.value}
                onClick={() => setCondition(option.value)} testId={`condition-chip-${option.value}`}>
                {option.label}
              </FilterChip>
            ))}
          </div>
        </div>
      )}

      {package_ && result.status === "loading" && (
        <div className="mt-5 space-y-3" role="status" data-testid="results-loading">
          <span className="sr-only">Checking available offers…</span>
          {[0, 1, 2].map((i) => <div key={i} className="t4t-skeleton h-[168px] rounded-2xl" />)}
        </div>
      )}
      {package_ && result.status === "error" && (
        <p className="mt-4 rounded-xl border border-destructive/30 bg-destructive/5 p-4 text-sm font-medium text-destructive" role="alert" data-testid="results-error">
          We couldn’t load offers. Please go back and try again.
        </p>
      )}

      {package_ && result.status === "done" && offers.length === 0 && (
        <div className="mt-4 rounded-xl border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] p-4 text-sm" data-testid="results-empty">
          <p className="font-semibold text-foreground">No exact match for {tireSize} right now.</p>
          {overBudget.length > 0 ? (
            <>
              <p className="mt-2 text-[hsl(var(--t4t-slate))]">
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
              <p className="mt-2 text-[hsl(var(--t4t-slate))]" data-testid="results-bigger-package">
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
            <p className="mt-2 text-[hsl(var(--t4t-slate))]">We can still check nearby sizes and partner-shop inventory for you.</p>
          )}
          <p className="mt-2 text-[hsl(var(--t4t-slate))]">Nothing has been sent. Offers are confirmed by shops and may change.</p>
          {onRequestOffer && (
            <button
              type="button"
              onClick={() => onRequestOffer(null)}
              className="t4t-btn-primary t4t-focus mt-3 w-full sm:w-auto"
              data-testid="results-request-options"
            >
              Have us check for you
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </button>
          )}
        </div>
      )}

      {package_ && result.status === "done" && offers.length > 0 && (
        <div className="mt-5 grid gap-4" data-testid="results-list">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <p className="text-sm font-medium text-foreground" data-testid="results-count">
              {offers.length === 1
                ? "1 available offer in your city"
                : `${offers.length} available offers`}
              <span className="font-normal text-[hsl(var(--t4t-slate))]">
                {offers.length === 1 ? "." : ", lowest all-in price first."}
              </span>
              {showOverBudget && <span className="font-normal text-[hsl(var(--t4t-slate))]"> Your budget cap is lifted.</span>}
            </p>
            {cheapest && (
              <p className="t4t-price text-sm text-[hsl(var(--t4t-slate))]">
                From <span className="font-bold text-foreground">{formatPrice(cheapest)}</span> all-in
              </p>
            )}
          </div>

          {visibleOffers.map((offer, index) => (
            <OfferCard
              key={offer.id}
              offer={offer}
              index={index}
              reason={reasons[offer.id]}
              onRequest={onRequestOffer}
              four={fourForLine(offer, fourSets)}
            />
          ))}

          {hiddenCount > 0 && (
            <button
              type="button"
              onClick={() => setExpanded(true)}
              className="t4t-btn-secondary t4t-focus w-full sm:w-auto"
              data-testid="results-show-more"
            >
              Show {hiddenCount} other {hiddenCount === 1 ? "option" : "options"}
            </button>
          )}

          {onRequestOffer && (
            <div className="rounded-xl border border-[hsl(var(--t4t-hairline))] bg-card px-4 py-3" data-testid="results-ask-note">
              <p className="text-[13px] leading-relaxed text-[hsl(var(--t4t-slate))]">
                Checking sends your request to us, not to the shop. A person confirms the tires are
                still there, holds the price, and comes back with a time — then names the shop.
              </p>
              <p className="mt-1 text-[13px] font-medium text-foreground" data-testid="offer-desk-promise">{DESK_PROMISE}</p>
            </div>
          )}
        </div>
      )}

      {package_ && result.status === "done" && (
        <ul className="mt-5 grid gap-2.5 rounded-xl border border-[hsl(var(--t4t-hairline))] bg-card p-4 text-[13px] text-[hsl(var(--t4t-slate))] sm:grid-cols-3" data-testid="results-trust">
          <li className="flex items-start gap-2"><Tag className="mt-0.5 h-4 w-4 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />One all-in price</li>
          <li className="flex items-start gap-2"><Wrench className="mt-0.5 h-4 w-4 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />Installed by the shop</li>
          <li className="flex items-start gap-2"><Clock className="mt-0.5 h-4 w-4 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />We check it&rsquo;s there before you go</li>
        </ul>
      )}

      <div className="mt-6 flex flex-col gap-2.5 sm:flex-row">
        {onChangeSize && (
          <button type="button" onClick={onChangeSize} className="t4t-btn-secondary t4t-focus w-full sm:w-auto" data-testid="wizard-back-to-size">
            <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            Change tire size
          </button>
        )}
      </div>

      {/* Sticky, not fixed: the bar belongs to the results and scrolls away with them, so it can
          never sit on top of the footer or the last line of the page on a phone. */}
      {onRequestOffer && offers.length > 0 && (
        <div className="sticky bottom-0 z-30 -mx-5 mt-4 border-t border-[hsl(var(--t4t-hairline))] bg-card/95 px-4 py-3 backdrop-blur sm:hidden" data-testid="results-sticky-bar">
          <div className="flex items-center justify-between gap-3">
            <div>
              <p className="text-[11px] font-medium uppercase tracking-[0.08em] text-[hsl(var(--t4t-slate))]">
                {offers.length} {offers.length === 1 ? "offer" : "offers"} · from
              </p>
              <p className="t4t-price text-xl font-bold leading-none">{formatPrice(cheapest)}</p>
            </div>
            <button type="button" onClick={() => onRequestOffer(offers[0])} className="t4t-btn-primary t4t-focus flex-1 max-w-[240px]">
              Check it&rsquo;s still there for me
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </button>
          </div>
        </div>
      )}

    </section>
  );
}
