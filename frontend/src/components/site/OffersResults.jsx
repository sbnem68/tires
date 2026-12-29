import { useEffect, useState } from "react";
import { ArrowLeft, ArrowRight, Check, ShieldCheck, Tag, Wrench } from "lucide-react";
import OfferPhotos from "@/components/site/OfferPhotos";
import { fetchPublicOffers } from "@/lib/offersApi";
import { DESK_PROMISE } from "@/lib/desk";
import {
  apiNeedFor, offerTitle, formatPrice, fourForLine, freshnessLine, packageForNeed,
  packageNoun, packageWord, tireCountFor, tireCountLabel,
} from "@/lib/offers";

// Per-tire figures are exact division results, so they keep cents: $142.50, never $142.5.
const formatPerTire = (cents, count) => `$${(cents / count / 100).toFixed(2)}`;

const BADGE = "inline-flex items-center gap-1 rounded-full border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] px-2.5 py-1 text-[11px] font-semibold text-[hsl(var(--t4t-slate))]";
const BADGE_STRONG = "inline-flex items-center gap-1 rounded-full bg-[hsl(var(--t4t-cta))] px-2.5 py-1 text-[11px] font-semibold text-white";

/**
 * One offer, read top down: what it is, who stands behind it, and the number. The price sits opposite
 * the title on every card, so five offers can be compared by scanning one edge of the deck instead of
 * reading five paragraphs.
 */
function OfferCard({ offer, showLowestBadge, badgeLabel = "Best match", differentiator = null, onRequest, index, four, budgetCapCents = null }) {
  const tireCount = tireCountFor(offer.package_type);
  const word = packageWord(offer.package_type);
  // The availability line is built around "this", so it needs the noun without its article.
  const noun = packageNoun(offer.package_type) || word;
  const freshness = freshnessLine(offer);
  const hasPhotos = (offer.photos || []).some((photo) => photo && photo.url);
  const isBlind = Boolean(offer.shop_identity_hidden);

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
            {showLowestBadge && (
              <span className={BADGE_STRONG} data-testid="offer-badge-lowest">{badgeLabel}</span>
            )}
            {!showLowestBadge && differentiator && (
              <span className={BADGE} data-testid="offer-diff-pill">{differentiator}</span>
            )}
            {tireCount && (
              <span className={BADGE} data-testid="offer-tire-count">{tireCountLabel(offer.package_type)}</span>
            )}
            {offer.condition === "used" && (
              <span className={BADGE} data-testid="offer-badge-used">Used</span>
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

      {/* The driver's own cap, answered on the card it applies to. Only ever a real price against a
          stated limit, so the deck never invents a ceiling. Said in words rather than drawn as a
          filled track: the useful fact is the room left, and a bar makes "near the cap" look like
          trouble when the offer is simply still inside the budget. Placed directly under the price
          so the answer sits against the number it qualifies. */}
      {typeof budgetCapCents === "number" && budgetCapCents > 0 && offer.price_all_in_cents <= budgetCapCents && (
        <p
          className="mt-2.5 flex items-start gap-1.5 text-[12px] font-medium leading-snug text-[hsl(var(--t4t-slate))]"
          data-testid="offer-budget-line"
        >
          <Check className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
          {offer.price_all_in_cents < budgetCapCents ? (
            <span>
              <span className="font-semibold text-foreground">
                {formatPrice(budgetCapCents - offer.price_all_in_cents)} under
              </span>{" "}
              your {formatPrice(budgetCapCents)} budget
            </span>
          ) : (
            <span>
              <span className="font-semibold text-foreground">Right at</span> your{" "}
              {formatPrice(budgetCapCents)} budget cap
            </span>
          )}
        </p>
      )}

      {hasPhotos && (
        <div className="mt-4 border-t border-[hsl(var(--t4t-hairline))] pt-3">
          <OfferPhotos
            photos={offer.photos}
            alt={`${offer.brand} ${offer.package_label} in ${offer.city_name}`}
          />
        </div>
      )}

      {/* The same shop, the same tires, four of them. Shown only when that price exists and matches,
          and only compared against this card's own two-tire price, so the arithmetic is checkable. */}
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
        <p className="text-[13px]" data-testid="offer-shop">
          <span className="font-semibold text-foreground">{offer.shop_name}</span>
          <span className="text-[hsl(var(--t4t-slate))]" data-testid="offer-city">
            {isBlind
              ? ` · Installed in ${offer.city_name} · Name & address sent when booked`
              : ` · Verified price · Installed in ${offer.city_name}`}
          </span>
        </p>
        {offer.partner_area && !String(offer.shop_name || "").toLowerCase().includes(String(offer.partner_area).toLowerCase()) && (
          <p className="text-[13px] text-[hsl(var(--t4t-slate))]" data-testid="offer-area">
            Area: {offer.partner_area}
          </p>
        )}
        {freshness && (
          <p className="inline-flex items-center gap-1.5 text-[12px] font-medium text-[hsl(var(--t4t-cta))]" data-testid="offer-freshness">
            <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
            {freshness}
          </p>
        )}
      </div>

      <div className="mt-3 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        {/* Per-tire is how people compare, so it stays - but folded away and labelled as a guide, because
            a second big number beside the real price reads like a second charge. */}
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
              Check availability
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </button>
            <p className="mt-1.5 text-center text-[11px] leading-snug text-[hsl(var(--t4t-slate))]" data-testid="offer-ask-note">
              {isBlind
                ? `We verify this ${noun} is still available — shop name & address follow when booked.`
                : `Checks this ${noun} with ${offer.shop_name} first.`}
            </p>
          </div>
        )}
      </div>
    </article>
  );
}

// When 2-4+ shops match the same size, lead secondary options with distinct local partner areas
// so one multi-tier shop does not crowd out competing areas in the city.
function orderSecondaryOffers(primary, rest) {
  if (!primary || rest.length <= 1) return rest;
  const seen = new Set(primary.shop_name ? [primary.shop_name] : []);
  const distinct = [];
  const sameArea = [];
  for (const offer of rest) {
    if (offer.shop_name && !seen.has(offer.shop_name)) {
      seen.add(offer.shop_name);
      distinct.push(offer);
    } else {
      sameArea.push(offer);
    }
  }
  return [...distinct, ...sameArea];
}

// One honest reason a backup card is worth a look, drawn from data the card already carries.
// Used condition has its own badge, so the pill never repeats it. Area comes before shop name
// because two partners in one FSA now carry different neutral letters over the same area.
function fsaOf(value = "") {
  const cleaned = String(value || "").replace(/[^A-Za-z0-9]/g, "").toUpperCase();
  return /^[A-Z]\d[A-Z]/.test(cleaned) ? cleaned.slice(0, 3) : "";
}

function isNearDriver(offer, driverFsa) {
  if (!driverFsa || !offer?.partner_area) return false;
  return String(offer.partner_area).toUpperCase().includes(driverFsa);
}

function secondaryDifferentiator(offer, primary, driverFsa = "") {
  if (!offer || !primary) return null;
  if (offer.price_all_in_cents < primary.price_all_in_cents) return "Lower price";
  if (driverFsa && isNearDriver(offer, driverFsa) && !isNearDriver(primary, driverFsa)) return "Near you";
  if (offer.brand_tier === "well_known" && primary.brand_tier !== "well_known") return "Well-known brand";
  if (offer.partner_area && primary.partner_area && offer.partner_area !== primary.partner_area) {
    return "Different area";
  }
  if (offer.shop_name && primary.shop_name && offer.shop_name !== primary.shop_name) {
    return "Another local partner";
  }
  return null;
}

const INITIAL_SECONDARY_LIMIT = 3;

// Offer results (Checkpoint 6), plus the Checkpoint 7 hand-off into lead capture.
// Presents 1 Primary Best Match first ("don't re-open a closed sale") and tucks competing local
// alternatives behind progressive disclosure so 2, 3, or 4+ competing locations stay scannable
// without choice overload or silently dropping option #4.
export default function OffersResults({
  city,
  need,
  needLabel,
  tireSize,
  condition,
  maxPriceCents,
  tireType,
  priority = "",
  postalCode = "",
  shop,
  onBack,
  onChangeSize,
  onRequestOffer,
  onSwitchNeed,
}) {
  const [result, setResult] = useState({ status: "loading", offers: [] });
  const [showOverBudget, setShowOverBudget] = useState(false);
  const [showUsed, setShowUsed] = useState(false);
  const [showMoreOffers, setShowMoreOffers] = useState(false);
  const [showAllSecondary, setShowAllSecondary] = useState(false);
  // Filled only when a pair search finds nothing and the same shops offer sets of four instead.
  const [biggerPackage, setBiggerPackage] = useState(null);
  // The same shops' four-tire prices, fetched only when a pair search has results, so a pair card can
  // point at the set of four without a second screen.
  const [fourSets, setFourSets] = useState([]);
  const package_ = packageForNeed(need);
  // Only ever the bigger package. A driver who asked for four is not helped by being talked down to
  // two tires, but a driver who asked for two may well take four rather than walk away.
  const biggerNeed = apiNeedFor(need) === "buy_2_tires" ? "buy_4" : null;

  useEffect(() => {
    if (!package_) return undefined;
    let cancelled = false;
    const activeCondition = showUsed ? "" : condition;
    const base = { city, need: apiNeedFor(need), size: tireSize, condition: activeCondition, tireType, shop };
    const cap = showOverBudget ? null : maxPriceCents;

    setResult({ status: "loading", offers: [] });
    setBiggerPackage(null);
    setFourSets([]);
    setShowMoreOffers(false);
    setShowAllSecondary(false);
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
        // If the driver searched new tires only and none are posted, check once whether local shops
        // have used sets for this exact size so they know used options exist without dead-ending.
        if (offers.length === 0 && activeCondition === "new") {
          const withUsed = await fetchPublicOffers({ ...base, condition: "", maxPriceCents: cap });
          if (cancelled) return;
          if (withUsed.length > 0) {
            setResult({ status: "done", offers: [], usedAvailable: withUsed });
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
        if (!cancelled) {
          setResult({
            status: "done",
            offers,
            unconfirmedCount: Number(offers?.unconfirmedMatchCount || 0),
          });
        }
        // A pair with results may still be the smaller half of a better deal next door. Same budget,
        // same size: if this read fails the deck simply shows what it already had.
        if (!cancelled && offers.length > 0 && apiNeedFor(need) === "buy_2_tires") {
          try {
            const sets = await fetchPublicOffers({ ...base, need: "buy_4_tires", maxPriceCents: cap });
            if (!cancelled) setFourSets(sets || []);
          } catch {
            if (!cancelled) setFourSets([]);
          }
        }
      } catch {
        if (!cancelled) setResult({ status: "error", offers: [], unconfirmedCount: 0 });
      }
    })();
    return () => { cancelled = true; };
  }, [city, need, tireSize, condition, maxPriceCents, tireType, shop, package_, showOverBudget, showUsed, biggerNeed]);

  const driverFsa = fsaOf(postalCode);
  // Honor every driver priority truthfully from real data on the offer card (never invented scores):
  // - known_brand: well-known tier first, then lowest price
  // - fastest_appointment: open bay today first, then most recently confirmed, then lowest price
  // - best_value: offers with real photos & well-known tier / lowest price balance
  // - lowest_price / default: lowest all-in price, breaking ties by matching postal FSA
  const offers = [...(result.offers || [])].sort((a, b) => {
    if (priority === "known_brand") {
      const aKnown = a.brand_tier === "well_known" ? 0 : 1;
      const bKnown = b.brand_tier === "well_known" ? 0 : 1;
      if (aKnown !== bKnown) return aKnown - bKnown;
    } else if (priority === "fastest_appointment") {
      const aOpen = a.has_open_bay_today === false ? 1 : 0;
      const bOpen = b.has_open_bay_today === false ? 1 : 0;
      if (aOpen !== bOpen) return aOpen - bOpen;
      const aConf = a.confirmed_at ? new Date(a.confirmed_at).getTime() : 0;
      const bConf = b.confirmed_at ? new Date(b.confirmed_at).getTime() : 0;
      if (aConf !== bConf) return bConf - aConf;
    } else if (priority === "best_value") {
      const aScore = (a.photos?.length > 0 ? 0 : 1) + (a.brand_tier === "well_known" ? 0 : 1);
      const bScore = (b.photos?.length > 0 ? 0 : 1) + (b.brand_tier === "well_known" ? 0 : 1);
      if (aScore !== bScore) return aScore - bScore;
    }
    if (a.price_all_in_cents !== b.price_all_in_cents) {
      return a.price_all_in_cents - b.price_all_in_cents;
    }
    if (driverFsa) {
      const aNear = isNearDriver(a, driverFsa) ? 0 : 1;
      const bNear = isNearDriver(b, driverFsa) ? 0 : 1;
      if (aNear !== bNear) return aNear - bNear;
    }
    return 0;
  });
  const primaryOffer = offers[0] || null;
  const secondaryOffers = orderSecondaryOffers(primaryOffer, offers.slice(1));
  const visibleSecondaryOffers = showAllSecondary
    ? secondaryOffers
    : secondaryOffers.slice(0, INITIAL_SECONDARY_LIMIT);
  const hiddenSecondaryCount = Math.max(0, secondaryOffers.length - visibleSecondaryOffers.length);
  const overBudget = [...(result.overBudget || [])].sort((a, b) => a.price_all_in_cents - b.price_all_in_cents);
  const usedAvailable = [...(result.usedAvailable || [])].sort((a, b) => a.price_all_in_cents - b.price_all_in_cents);
  const unconfirmedCount = Number(result.unconfirmedCount || 0);
  const cheapest = offers.length > 0 ? Math.min(...offers.map((o) => o.price_all_in_cents)) : undefined;
  const primaryBadge = priority === "known_brand" && primaryOffer?.brand_tier === "well_known"
    ? "Best brand match"
    : priority === "fastest_appointment" && primaryOffer?.has_open_bay_today !== false
      ? "Fastest local match"
      : priority === "best_value"
        ? "Best value match"
        : driverFsa && isNearDriver(primaryOffer, driverFsa)
          ? "Best match · Near you"
          : "Best match";

  return (
    <section aria-labelledby="wizard-results-heading" data-testid="wizard-results" className="pb-24 sm:pb-0">
      <p className="t4t-eyebrow">Your best match</p>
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

      {!package_ && (
        <p className="mt-3 text-[15px] leading-relaxed text-[hsl(var(--t4t-slate))]" data-testid="results-review-needed">
          We don’t have an available offer for this option yet. Nothing has been sent.
        </p>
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
          {overBudget.length === 0 && usedAvailable.length === 0 && !biggerPackage && unconfirmedCount > 0 ? (
            <div data-testid="results-unconfirmed-match">
              <p className="font-semibold text-foreground">
                Local partner shops carry {tireSize} — we’re confirming today’s all-in price.
              </p>
              <p className="mt-2 text-[hsl(var(--t4t-slate))]">
                We only show prices a shop has confirmed this week so you never see an outdated number.
                Send a quick request below and we’ll verify the current all-in price directly with{" "}
                {unconfirmedCount === 1 ? "our local partner" : `${unconfirmedCount} local partner offers`}{" "}
                for you.
              </p>
            </div>
          ) : (
            <p className="font-semibold text-foreground">No exact match for {tireSize} right now.</p>
          )}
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
          ) : usedAvailable.length > 0 ? (
            <>
              <p className="mt-2 text-[hsl(var(--t4t-slate))]" data-testid="results-used-available">
                No new offer is posted for {tireSize} right now, but {usedAvailable.length}{" "}
                {usedAvailable.length === 1 ? "used offer is" : "used offers are"} available from{" "}
                {formatPrice(usedAvailable[0].price_all_in_cents)} all-in.
              </p>
              <button
                type="button"
                onClick={() => setShowUsed(true)}
                className="t4t-btn-secondary t4t-focus mt-3 w-full sm:w-auto"
                data-testid="results-show-used"
              >
                Show used {usedAvailable.length === 1 ? "offer" : "offers"}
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
            <p className="mt-2 text-[hsl(var(--t4t-slate))]">
              Local shops carry far more sizes than they post online. Send a quick request and we’ll
              check nearby partners for a confirmed all-in installed price on {tireSize}.
            </p>
          )}
          <p className="mt-2 text-xs font-medium text-foreground">{DESK_PROMISE}</p>
          <p className="mt-1.5 text-xs text-[hsl(var(--t4t-slate))]">Nothing has been sent yet. Offers are confirmed by shops and may change.</p>
          {onRequestOffer && (
            <button
              type="button"
              onClick={() => onRequestOffer(null)}
              className="t4t-btn-primary t4t-focus mt-3 w-full sm:w-auto"
              data-testid="results-request-options"
            >
              {overBudget.length > 0 || usedAvailable.length > 0 || biggerPackage
                ? "Ask about these options"
                : `Check local shops for ${tireSize}`}
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </button>
          )}
        </div>
      )}

      {package_ && result.status === "done" && primaryOffer && (
        <div className="mt-5 grid gap-4" data-testid="results-list">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <p className="text-sm font-medium text-foreground" data-testid="results-count">
              {secondaryOffers.length === 0
                ? "Top match in your city"
                : "Top match ready to confirm"}
              <span className="font-normal text-[hsl(var(--t4t-slate))]">
                {secondaryOffers.length > 0 ? ` (+ ${secondaryOffers.length} other local ${secondaryOffers.length === 1 ? "option" : "options"} available).` : "."}
              </span>
              {showOverBudget && <span className="font-normal text-[hsl(var(--t4t-slate))]"> Your budget cap is lifted.</span>}
            </p>
            {cheapest && (
              <p className="t4t-price text-sm text-[hsl(var(--t4t-slate))]">
                From <span className="font-bold text-foreground">{formatPrice(cheapest)}</span> all-in
              </p>
            )}
          </div>
          <p className="-mt-1 text-xs leading-relaxed text-[hsl(var(--t4t-slate))]" data-testid="results-availability">
            These are posted offers, not locked stock. We confirm availability with the partner shop when you
            ask — shop name, street address, and phone unlock with your Arrival Code once booked.
          </p>

          <OfferCard
            key={primaryOffer.id}
            offer={primaryOffer}
            index={0}
            showLowestBadge={true}
            badgeLabel={primaryBadge}
            onRequest={onRequestOffer}
            four={fourForLine(primaryOffer, fourSets)}
            budgetCapCents={showOverBudget ? null : maxPriceCents}
          />

          {secondaryOffers.length > 0 && (
            <div>
              <button
                type="button"
                onClick={() => {
                  if (showMoreOffers) setShowAllSecondary(false);
                  setShowMoreOffers((cur) => !cur);
                }}
                className="t4t-btn-secondary t4t-focus w-full text-sm sm:w-auto"
                data-testid="results-compare-more"
                aria-expanded={showMoreOffers}
              >
                {showMoreOffers
                  ? "Hide other local options"
                  : `Compare ${secondaryOffers.length} other local ${secondaryOffers.length === 1 ? "option" : "options"}`}
              </button>
              {showMoreOffers && (
                <div className="mt-3 grid gap-4" data-testid="results-secondary-list">
                  {visibleSecondaryOffers.map((offer, idx) => (
                    <OfferCard
                      key={offer.id}
                      offer={offer}
                      index={idx + 1}
                      showLowestBadge={false}
                      differentiator={secondaryDifferentiator(offer, primaryOffer, driverFsa)}
                      onRequest={onRequestOffer}
                      four={fourForLine(offer, fourSets)}
                      budgetCapCents={showOverBudget ? null : maxPriceCents}
                    />
                  ))}
                  {hiddenSecondaryCount > 0 && (
                    <button
                      type="button"
                      onClick={() => setShowAllSecondary(true)}
                      className="t4t-btn-secondary t4t-focus w-full text-sm sm:w-auto"
                      data-testid="results-show-all-more"
                    >
                      Show {hiddenSecondaryCount} more local {hiddenSecondaryCount === 1 ? "option" : "options"}
                    </button>
                  )}
                </div>
              )}
            </div>
          )}

          {onRequestOffer && (
            <div className="rounded-xl border border-[hsl(var(--t4t-hairline))] bg-card px-4 py-3" data-testid="results-ask-note">
              <div className="flex items-start gap-3">
                <img
                  src="/images/driver/private-quote-no-spam.webp"
                  alt="Illustration of a driver holding a phone with one verified quote, protected by a shield that turns away incoming phone calls"
                  width={1152}
                  height={864}
                  loading="lazy"
                  data-testid="results-ask-visual"
                  className="hidden w-28 shrink-0 rounded-lg border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] object-cover sm:block"
                />
                <div>
                  <p className="text-[13px] leading-relaxed text-[hsl(var(--t4t-slate))]">
                    Your contact info stays with us — never sent to shops before you book. A real person
                    confirms stock and price with the partner, then replies with a yes or the closest alternatives.
                  </p>
                  <p className="mt-1 text-[13px] font-medium text-foreground" data-testid="offer-desk-promise">{DESK_PROMISE}</p>
                </div>
              </div>
            </div>
          )}
          {onRequestOffer && (
            <button
              type="button"
              onClick={() => onRequestOffer(null)}
              className="t4t-btn-secondary t4t-focus w-full sm:w-auto"
              data-testid="results-request-options"
            >
              {offers.length >= 2
                ? `Have us check all ${offers.length} local options`
                : "Have us check all local options"}
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </button>
          )}
        </div>
      )}

      {package_ && result.status === "done" && (
        <ul className="mt-5 grid gap-2.5 rounded-xl border border-[hsl(var(--t4t-hairline))] bg-card p-4 text-[13px] text-[hsl(var(--t4t-slate))] sm:grid-cols-3" data-testid="results-trust">
          <li className="flex items-start gap-2"><Tag className="mt-0.5 h-4 w-4 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />One all-in price</li>
          <li className="flex items-start gap-2"><Wrench className="mt-0.5 h-4 w-4 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />Installed by the shop</li>
          <li className="flex items-start gap-2"><ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />Prices re-confirmed weekly</li>
        </ul>
      )}

      <div className="mt-6 flex flex-col gap-2.5 sm:flex-row">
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

      {/* On a phone the primary match action follows the thumb directly into Step 6. */}
      {onRequestOffer && primaryOffer && (
        <div className="fixed inset-x-0 bottom-0 z-30 border-t border-[hsl(var(--t4t-hairline))] bg-card/95 px-4 py-3 backdrop-blur sm:hidden" data-testid="results-sticky-bar">
          <div className="flex items-center justify-between gap-3">
            <div>
              <p className="text-[11px] font-medium uppercase tracking-[0.08em] text-[hsl(var(--t4t-slate))]">
                Best match · all-in
              </p>
              <p className="t4t-price text-xl font-bold leading-none">{formatPrice(primaryOffer.price_all_in_cents)}</p>
            </div>
            <button type="button" onClick={() => onRequestOffer(primaryOffer)} className="t4t-btn-primary t4t-focus flex-1 max-w-[220px]">
              Check availability
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </button>
          </div>
        </div>
      )}
    </section>
  );
}
