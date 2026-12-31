import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useCarry } from "@/components/site/PageShell";
import { formatInstant } from "@/lib/dateTime";
import {
  ArrowRight,
  Camera,
  Check,
  CheckCircle2,
  Copy,
  Eye,
  Loader2,
  Lock,
  Pencil,
  Plus,
  RefreshCw,
  Share2,
  ShieldCheck,
  Smartphone,
  Sparkles,
  Trash2,
  X,
} from "lucide-react";
import { Seo } from "@/components/site/Seo";
import {
  assignDefaultAngleCaptions,
  knownAngleLabel,
  nextAngleLabel,
  normalizePhotoEntries,
  OfferAngleQuickAdd,
  ShopPhotoAngleComposer,
} from "@/components/site/ShopPhotoAngles";
import { formatPrice } from "@/lib/offers";
import {
  appendQuickNote,
  buildFourSlotBoard,
  buildShopSharePost,
  COMMON_RACK_SIZES,
  estimateShopKeep,
  formatTireSizeInput,
  inferBrandTier,
  POPULAR_BRANDS,
  QUICK_NOTE_CHIPS,
} from "@/lib/shopListing";
import {
  addOffer,
  answerShopRequest,
  confirmAllOffers,
  confirmOffer,
  deleteShopDraftOffer,
  deleteShopOfferPhoto,
  getShop,
  pauseOffer,
  saveProfile,
  setQuiet,
  shopProblem,
  updateShopDraftOffer,
  uploadShopOfferPhoto,
} from "@/lib/shopApi";

/**
 * The shop's own counter tool, opened from the private link we email them.
 *
 * Built to feel as fast and familiar as posting on Kijiji or Facebook Marketplace — centered around
 * 4 featured rack slots (2 pairs + 2 sets of 4), photo-first listing, auto-shop quick chips, and
 * one-tap weekly confirmation. No login, no booking/checkout promises, and working shop-token photo
 * thumbnails even on draft or unconfirmed offers.
 */

const STATE_STYLES = {
  live: "border-[hsl(var(--t4t-cta))]/35 bg-card",
  expiring: "border-amber-400/70 bg-amber-50/60",
  unconfirmed: "border-amber-400/70 bg-amber-50/60",
  draft: "border-dashed border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))]",
  paused: "border-[hsl(var(--t4t-hairline))] bg-muted/50",
  expired: "border-[hsl(var(--t4t-hairline))] bg-muted/50",
};

const STATE_BADGES = {
  live: { text: "Live", cls: "bg-[hsl(var(--t4t-wash-1))] text-[hsl(var(--t4t-cta))]" },
  expiring: { text: "Tap to keep live", cls: "bg-amber-100 text-amber-900" },
  unconfirmed: { text: "Needs weekly tap", cls: "bg-amber-100 text-amber-900" },
  draft: { text: "Quick check", cls: "bg-secondary text-foreground" },
  paused: { text: "Paused", cls: "bg-muted text-muted-foreground" },
  expired: { text: "Expired", cls: "bg-muted text-muted-foreground" },
};

const PACKAGE_OPTIONS = [
  { value: "pair", label: "Pair (2 tires)" },
  { value: "set_of_4", label: "Set of 4" },
];

const TIER_OPTIONS = [
  { value: "well_known", label: "Well-known brand" },
  { value: "semi_known", label: "Lesser-known brand" },
];

const TIRE_TYPE_OPTIONS = [
  { value: "all_season", label: "All-season" },
  { value: "winter", label: "Winter" },
  { value: "summer", label: "Summer" },
  { value: "performance", label: "Performance" },
  { value: "unknown", label: "Not sure" },
];

function RetractionCard({ item, busy, onAnswer }) {
  const [confirming, setConfirming] = useState(false);
  return (
    <div className="mt-3 rounded-xl border p-3" data-testid={`shop-retract-${item.id}`}>
      <p className="text-sm font-semibold">{item.reference} · {item.offer?.label || item.request?.tire_size || "Request"}</p>
      {item.driver_notified && (
        <p className="mt-1 text-xs font-semibold text-destructive">A driver already has this price — tell us right away.</p>
      )}
      {!confirming ? (
        <button type="button" className="t4t-btn-secondary mt-2" onClick={() => setConfirming(true)}>This set is gone</button>
      ) : (
        <div className="mt-2 text-sm">
          <p role="alert">Withdraw your earlier confirmation? We will notify the desk and follow up with the driver.</p>
          <button type="button" className="t4t-btn-primary mt-2 mr-2" disabled={busy}
            onClick={() => onAnswer(item, { outcome: "unavailable", retract_confirmed: true },
              "Withdrawal recorded. The desk has been alerted and will contact the driver.")}>Yes, withdraw confirmation</button>
          <button type="button" className="t4t-btn-secondary mt-2" disabled={busy} onClick={() => setConfirming(false)}>Keep it confirmed</button>
        </div>
      )}
    </div>
  );
}

function PendingRequestCard({ item, busy, onAnswer }) {
  const [mode, setMode] = useState("");
  const [note, setNote] = useState("");
  const [price, setPrice] = useState("");
  const [windowKey, setWindowKey] = useState("");

  const submitConfirmed = () => {
    const body = { outcome: "confirmed" };
    if (windowKey) body.window = windowKey;
    if (item.price_required && price.trim()) {
      const parsed = Math.round(Number(price.replace(/[$,]/g, "")) * 100);
      if (parsed > 0) body.price_all_in_cents = parsed;
    }
    onAnswer(item, body);
  };

  return (
    <article className="rounded-2xl border border-amber-400/60 bg-amber-50/70 p-4" data-testid={`shop-pending-req-${item.id}`}>
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <p className="text-sm font-semibold text-foreground">
          {item.request?.tire_size || "Size needed"} · {item.request?.need}
          {item.request?.vehicle ? ` · ${item.request.vehicle}` : ""}
        </p>
        <span className="t4t-price text-xs font-semibold text-muted-foreground">#{item.reference}</span>
      </div>
      {item.offer && (
        <p className="mt-1 text-xs text-muted-foreground">
          Listed: {item.offer.label} · {item.offer.price_display}
        </p>
      )}
      {(item.request?.timing || item.request?.budget) && (
        <p className="mt-1 text-xs text-muted-foreground">
          {[item.request.timing && `Timing: ${item.request.timing}`, item.request.budget && `Budget: ${item.request.budget}`]
            .filter(Boolean)
            .join(" · ")}
        </p>
      )}

      {item.windows?.length > 0 && (
        <div className="mt-2.5 flex flex-wrap gap-1.5">
          {item.windows.map((w) => (
            <button
              key={w.key}
              type="button"
              onClick={() => setWindowKey((cur) => (cur === w.key ? "" : w.key))}
              className={`t4t-focus min-h-[36px] rounded-lg border px-2.5 text-xs font-medium ${
                windowKey === w.key
                  ? "border-[hsl(var(--t4t-cta))] bg-[hsl(var(--t4t-wash-1))] text-[hsl(var(--t4t-cta))]"
                  : "bg-card text-foreground"
              }`}
            >
              {w.label}
            </button>
          ))}
        </div>
      )}

      {item.price_required && (
        <input
          type="text"
          inputMode="decimal"
          value={price}
          onChange={(e) => setPrice(e.target.value)}
          placeholder="All-in price ($)"
          className="t4t-focus mt-2.5 min-h-11 w-full rounded-xl border bg-background px-3 text-sm"
        />
      )}

      <div className="mt-3 grid grid-cols-3 gap-2">
        <button
          type="button"
          disabled={busy || (item.price_required && !price.trim())}
          onClick={submitConfirmed}
          className="t4t-btn-primary t4t-focus min-h-[44px] px-2 text-xs font-semibold disabled:opacity-60"
          data-testid={`shop-pending-yes-${item.id}`}
        >
          Still available
        </button>
        <button
          type="button"
          disabled={busy}
          onClick={() => setMode((cur) => (cur === "alt" ? "" : "alt"))}
          className="t4t-focus min-h-[44px] rounded-xl border bg-card px-2 text-xs font-semibold"
          data-testid={`shop-pending-alt-${item.id}`}
        >
          Different set
        </button>
        <button
          type="button"
          disabled={busy}
          onClick={() => onAnswer(item, { outcome: "unavailable", reason_code: "no_stock" })}
          className="t4t-focus min-h-[44px] rounded-xl border bg-card px-2 text-xs font-medium text-muted-foreground"
          data-testid={`shop-pending-gone-${item.id}`}
        >
          Gone
        </button>
      </div>

      {mode === "alt" && (
        <div className="mt-2.5 flex flex-col gap-2 sm:flex-row">
          <input
            type="text"
            value={note}
            onChange={(e) => setNote(e.target.value)}
            placeholder="What brand/size/price can you offer instead?"
            className="t4t-focus min-h-11 flex-1 rounded-xl border bg-background px-3 text-sm"
          />
          <button
            type="button"
            disabled={busy || !note.trim()}
            onClick={() => onAnswer(item, { outcome: "alternative", note: note.trim(), reason_code: "other_brand" })}
            className="t4t-btn-primary t4t-focus min-h-11 shrink-0 px-4 text-xs font-semibold disabled:opacity-60"
          >
            Send option
          </button>
        </div>
      )}
    </article>
  );
}

function formatVisitWhen(iso, zone) {
  if (!iso) return "Time confirmed with the desk";
  return formatInstant(iso, zone);
}

/**
 * On-page counter view of confirmed upcoming driver arrivals (zero driver PII).
 * Ensures the shop never depends solely on email to know a driver is coming to the bay.
 */
function UpcomingVisitsSection({ visits }) {
  const [codeFilter, setCodeFilter] = useState("");
  if (!visits || visits.length === 0) return null;
  const q = codeFilter.trim().toUpperCase();
  const visible = q
    ? visits.filter((v) =>
        `${v.arrival_reference || ""} ${v.tire_size || ""} ${v.vehicle || ""} ${v.brand || ""}`
          .toUpperCase()
          .includes(q)
      )
    : visits;
  return (
    <section
      className="mt-5 rounded-2xl border-2 border-[hsl(var(--t4t-cta))]/40 bg-[hsl(var(--t4t-wash-1))]/60 p-4"
      aria-labelledby="shop-upcoming-visits-heading"
      data-testid="shop-upcoming-visits"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 id="shop-upcoming-visits-heading" className="font-heading text-base font-bold text-foreground">
            Upcoming confirmed visits ({visits.length})
          </h2>
          <span className="text-xs font-medium text-muted-foreground">
            Match the Arrival Code when the driver pulls in
          </span>
        </div>
        {visits.length >= 2 && (
          <input
            type="search"
            value={codeFilter}
            onChange={(e) => setCodeFilter(e.target.value)}
            placeholder="Filter by Arrival Code or size..."
            aria-label="Filter upcoming visits by Arrival Code"
            className="t4t-focus min-h-[38px] w-full rounded-xl border bg-card px-3 text-xs sm:w-56"
            data-testid="shop-visits-search"
          />
        )}
      </div>
      {visible.length === 0 && (
        <p className="mt-3 rounded-xl border bg-card p-3 text-xs text-muted-foreground" data-testid="shop-visits-empty-filter">
          No upcoming visit matches “{codeFilter}”.
        </p>
      )}
      <div className="mt-3 grid gap-2.5">
        {visible.map((visit) => (
          <article
            key={visit.lead_id}
            className="rounded-xl border border-[hsl(var(--t4t-hairline))] bg-card p-3.5"
            data-testid={`shop-visit-card-${visit.lead_id}`}
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap items-center gap-2">
                {visit.arrival_reference && (
                  <span
                    className="t4t-price rounded-lg bg-foreground px-2.5 py-1 text-xs font-bold tracking-wider text-background"
                    data-testid={`shop-visit-code-${visit.lead_id}`}
                  >
                    {visit.arrival_reference}
                  </span>
                )}
                {visit.is_today && (
                  <span className="rounded-full bg-[hsl(var(--t4t-cta))]/15 px-2 py-0.5 text-[11px] font-semibold text-[hsl(var(--t4t-cta))]">
                    Today
                  </span>
                )}
              </div>
              <span className="text-xs font-semibold text-foreground">
                {formatVisitWhen(visit.appointment_at, visit.timezone)}
              </span>
            </div>

            <div className="mt-2 flex flex-wrap items-baseline justify-between gap-2">
              <p className="text-sm font-semibold text-foreground">
                {[visit.package_label, visit.tire_size, visit.brand].filter(Boolean).join(" · ")}
                {visit.condition === "used" ? " (Used)" : ""}
              </p>
              {visit.price_all_in_cents ? (
                <p className="t4t-price text-sm font-bold text-[hsl(var(--t4t-cta))]">
                  {formatPrice(visit.price_all_in_cents)}{" "}
                  <span className="text-[11px] font-normal text-muted-foreground">all in</span>
                </p>
              ) : null}
            </div>

            {visit.vehicle && (
              <p className="mt-1 text-xs text-muted-foreground">Vehicle: {visit.vehicle}</p>
            )}
          </article>
        ))}
      </div>
      <p className="mt-2.5 text-[11px] text-muted-foreground">
        Driver contact details stay private with the desk. Confirm the Arrival Code at the counter.
      </p>
    </section>
  );
}

/**
 * 4-Slot Visual Rack Board (2 Pairs + 2 Sets of 4).
 * Lets counter staff see all 4 featured offers at a glance and tap any empty slot to post in ~30 sec.
 */
function FourSlotRackBoard({ offers, capacity, onSelectEmptySlot, onFocusOffer }) {
  const { pairSlots, setSlots } = useMemo(
    () => buildFourSlotBoard(offers, capacity),
    [offers, capacity],
  );
  const perCap = capacity?.per_package_cap || 2;
  const totalSlots = capacity?.limit || 4;
  const usedSlots = capacity?.used ?? offers.filter((o) => ["live", "expiring", "unconfirmed", "draft"].includes(o.state)).length;

  const renderSlot = (slot) => {
    const item = slot.offer;
    if (!item) {
      const pkgLeft = capacity?.packages?.[slot.packageType]?.left;
      const canPostSlot = !capacity?.full && (pkgLeft === undefined || pkgLeft > 0);
      if (!canPostSlot) {
        return (
          <div
            key={slot.key}
            className="flex min-h-[112px] flex-col items-center justify-center gap-1 rounded-2xl border border-dashed border-[hsl(var(--t4t-hairline))] bg-card/60 p-3.5 text-center text-xs text-muted-foreground"
            data-testid={`shop-rack-locked-${slot.key}`}
          >
            <span className="font-semibold text-foreground">{slot.slotLabel}</span>
            <span>Listing cap reached — pause a sold set to swap in a new one</span>
          </div>
        );
      }
      return (
        <button
          key={slot.key}
          type="button"
          onClick={() => onSelectEmptySlot(slot.packageType)}
          className="t4t-focus flex min-h-[112px] flex-col items-center justify-center gap-1.5 rounded-2xl border-2 border-dashed border-[hsl(var(--t4t-cta))]/40 bg-[hsl(var(--t4t-wash-1))]/50 p-3.5 text-center transition-colors hover:border-[hsl(var(--t4t-cta))] hover:bg-[hsl(var(--t4t-wash-1))]"
          data-testid={`shop-rack-empty-${slot.key}`}
        >
          <span className="flex h-9 w-9 items-center justify-center rounded-full bg-[hsl(var(--t4t-cta))] text-white">
            <Plus className="h-5 w-5" aria-hidden="true" />
          </span>
          <span className="text-sm font-semibold text-foreground">Post {slot.slotLabel}</span>
          <span className="text-[11px] text-muted-foreground">Snap photos + all-in price</span>
        </button>
      );
    }

    const cover = item.photos?.[0];
    const badge = STATE_BADGES[item.state] || STATE_BADGES.live;
    return (
      <button
        key={slot.key}
        type="button"
        onClick={() => onFocusOffer(item.id)}
        className="t4t-focus flex min-h-[112px] items-center gap-3 rounded-2xl border border-[hsl(var(--t4t-hairline))] bg-card p-3 text-left transition-colors hover:border-[hsl(var(--t4t-cta))]/60"
        data-testid={`shop-rack-filled-${slot.key}`}
      >
        <div className="relative h-20 w-20 shrink-0 overflow-hidden rounded-xl border bg-[hsl(var(--t4t-surface-2))]">
          {cover ? (
            <img
              src={cover.url}
              alt={`${item.brand} ${item.tire_size}`}
              className="h-full w-full object-cover"
            />
          ) : (
            <div className="flex h-full w-full flex-col items-center justify-center text-muted-foreground">
              <Camera className="h-5 w-5" aria-hidden="true" />
              <span className="mt-0.5 text-[10px] font-medium">No photo</span>
            </div>
          )}
          {item.photos?.length > 1 && (
            <span className="absolute bottom-1 right-1 rounded bg-black/70 px-1.5 py-0.5 text-[10px] font-semibold text-white">
              {item.photos.length}
            </span>
          )}
        </div>
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-1.5">
            <span className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${badge.cls}`}>
              {badge.text}
            </span>
            {item.condition === "used" && (
              <span className="rounded-full bg-[hsl(var(--t4t-surface-2))] px-1.5 py-0.5 text-[10px] font-semibold text-foreground">
                Used
              </span>
            )}
          </div>
          <p className="t4t-price mt-1 truncate text-sm font-bold text-foreground">
            {item.tire_size || "Size"} · {item.brand}
          </p>
          <p className="t4t-price mt-0.5 text-base font-bold text-[hsl(var(--t4t-cta))]">
            {formatPrice(item.price_all_in_cents)}{" "}
            <span className="text-[11px] font-normal text-muted-foreground">all in</span>
          </p>
        </div>
      </button>
    );
  };

  return (
    <section
      id="shop-rack-board"
      className="mt-5 rounded-2xl border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] p-4"
      aria-labelledby="shop-rack-board-heading"
      data-testid="shop-rack-board"
    >
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <div>
          <h2 id="shop-rack-board-heading" className="font-heading text-base font-bold text-foreground">
            Your {totalSlots} featured rack slots
          </h2>
          <p className="text-xs text-muted-foreground">
            {perCap} pairs + {perCap} sets of 4 — post once like Kijiji or Marketplace, tap once a week.
            Select a filled slot to refresh it or reload a size that did not move.
          </p>
        </div>
        <span className="t4t-price rounded-full border border-[hsl(var(--t4t-hairline))] bg-card px-2.5 py-0.5 text-xs font-semibold text-foreground">
          {usedSlots > totalSlots
            ? `${usedSlots} active (${totalSlots} standard)`
            : `${usedSlots} / ${totalSlots} filled`}
        </span>
      </div>

      <div className="mt-3 space-y-3">
        <div>
          <p className="mb-1.5 text-[11px] font-semibold uppercase tracking-[0.06em] text-muted-foreground">
            Sets of 4 ({setSlots.filter((s) => s.offer).length}/{setSlots.length})
          </p>
          <div className="grid gap-2.5 sm:grid-cols-2">
            {setSlots.slice(0, Math.max(perCap, 2)).map(renderSlot)}
          </div>
        </div>
        <div>
          <p className="mb-1.5 text-[11px] font-semibold uppercase tracking-[0.06em] text-muted-foreground">
            Pairs — 2 tires ({pairSlots.filter((s) => s.offer).length}/{pairSlots.length})
          </p>
          <div className="grid gap-2.5 sm:grid-cols-2">
            {pairSlots.slice(0, Math.max(perCap, 2)).map(renderSlot)}
          </div>
        </div>
      </div>
    </section>
  );
}

function OfferCard({
  offer,
  busy,
  terms,
  shopCity = "",
  onConfirm,
  onPause,
  onReload,
  onUpdateDraft,
  onWithdrawDraft,
  onUploadPhotos,
  onDeletePhoto,
}) {
  const [price, setPrice] = useState("");
  const [showPrice, setShowPrice] = useState(false);
  const [showPreview, setShowPreview] = useState(false);
  const [editingDraft, setEditingDraft] = useState(false);
  const [draftForm, setDraftForm] = useState(() => ({
    package_type: offer.package_type || "set_of_4",
    tire_size: offer.tire_size || "",
    brand: offer.brand || "",
    tire_type: offer.tire_type || "all_season",
    condition: offer.condition || "new",
    price_all_in: offer.price_all_in_cents ? String(offer.price_all_in_cents / 100) : "",
    availability_note: offer.availability_note || "",
  }));

  const needsTap = offer.needs_confirmation;
  const isDraft = offer.state === "draft";
  const isPaused = offer.state === "paused" || offer.state === "expired";
  const canConfirm = !isDraft;
  const canEditDraft = Boolean(onUpdateDraft && (offer.can_edit_draft ?? (isDraft || isPaused)));
  const canWithdrawDraft = Boolean(onWithdrawDraft && (offer.can_withdraw_draft ?? isDraft));
  const canPause =
    offer.state === "live" ||
    offer.state === "expiring" ||
    offer.state === "unconfirmed" ||
    offer.state === "expired";
  const photos = offer.photos || [];
  const badge = STATE_BADGES[offer.state] || STATE_BADGES.live;
  const reviewSteps = offer.review_stage?.steps || (isDraft
    ? [
        { num: 1, label: "Saved", done: true },
        { num: 2, label: "Desk check", done: false, current: true },
        { num: 3, label: "Live to drivers", done: false, current: false },
      ]
    : null);
  const checks = offer.review_checks || {
    has_price: Boolean(offer.price_all_in_cents > 0),
    has_photos: photos.length > 0,
    photo_count: photos.length,
    recommended_photos: 3,
    clean_photo_reminder: "Keep shop signs, counter phone numbers, and street addresses out of tire photos.",
  };
  const preview = offer.driver_preview || {
    shop_name: `Verified Partner · ${shopCity || "Local area"}`,
    shop_identity_hidden: true,
    package_label: offer.package_label,
    tire_size: offer.tire_size,
    brand: offer.brand,
    condition: offer.condition,
    tire_type: offer.tire_type,
    price_all_in_cents: offer.price_all_in_cents,
    includes: [
      `${offer.package_type === "pair" ? 2 : 4} tires`,
      "Mounting",
      "Balancing",
      "Disposal",
      "Taxes",
    ],
    availability_note: offer.availability_note,
    photos,
  };
  const draftKeepMath = useMemo(
    () => (editingDraft ? estimateShopKeep(draftForm.price_all_in, draftForm.package_type, terms) : null),
    [editingDraft, draftForm.price_all_in, draftForm.package_type, terms],
  );

  const openDraftEditor = () => {
    setDraftForm({
      package_type: offer.package_type || "set_of_4",
      tire_size: offer.tire_size || "",
      brand: offer.brand || "",
      tire_type: offer.tire_type || "all_season",
      condition: offer.condition || "new",
      price_all_in: offer.price_all_in_cents ? String(offer.price_all_in_cents / 100) : "",
      availability_note: offer.availability_note || "",
    });
    setEditingDraft(true);
  };

  const submitDraftEdit = async (event) => {
    event.preventDefault();
    if (!onUpdateDraft) return;
    const ok = await onUpdateDraft(offer, {
      ...draftForm,
      tire_size: formatTireSizeInput(draftForm.tire_size),
    });
    if (ok) setEditingDraft(false);
  };

  return (
    <article
      id={`offer-${offer.id}`}
      className={`rounded-2xl border p-4 shadow-[var(--t4t-shadow-card)] ${STATE_STYLES[offer.state] || "bg-card"}`}
      data-testid={`shop-offer-${offer.id}`}
      data-state={offer.state}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="flex min-w-0 items-start gap-3">
          {photos.length > 0 && (
            <img
              src={photos[0].url}
              alt={`${offer.brand} ${offer.tire_size}`}
              className="h-16 w-16 shrink-0 rounded-xl border object-cover"
            />
          )}
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-1.5">
              <span className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${badge.cls}`}>
                {badge.text}
              </span>
              {offer.condition === "used" && (
                <span
                  className="rounded-full border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] px-2 py-0.5 text-[11px] font-semibold uppercase tracking-[0.06em] text-[hsl(var(--t4t-slate))]"
                  data-testid={`shop-offer-used-${offer.id}`}
                >
                  Used
                </span>
              )}
            </div>
            <p className="mt-1 flex flex-wrap items-center gap-2 text-base font-semibold leading-snug" data-testid={`shop-offer-title-${offer.id}`}>
              <span>{offer.package_label} · {offer.tire_size || "size on request"}</span>
            </p>
            <p className="mt-0.5 text-sm text-muted-foreground">
              {offer.brand} · {offer.condition === "used" ? "used" : "new"} ·{" "}
              {offer.tire_type === "unknown" ? "type not set" : offer.tire_type.replace(/_/g, " ")}
            </p>
            {offer.availability_note && (
              <p className="mt-1 text-xs text-foreground">{offer.availability_note}</p>
            )}
          </div>
        </div>
        <p className="shrink-0 text-right text-lg font-bold tabular-nums leading-tight" data-testid={`shop-offer-price-${offer.id}`}>
          {formatPrice(offer.price_all_in_cents)}
          <span className="block text-xs font-normal text-muted-foreground">all in</span>
        </p>
      </div>

      <p className="mt-2 text-xs font-medium text-muted-foreground" data-testid={`shop-offer-state-${offer.id}`}>
        {offer.state_label}
      </p>

      {/* 3-Stage Admin Unison Progress Tracker + Readiness Checks for Drafts */}
      {isDraft && reviewSteps && (
        <div
          className="mt-2.5 rounded-xl border border-[hsl(var(--t4t-hairline))] bg-card p-3"
          data-testid={`shop-offer-stage-${offer.id}`}
        >
          <ol className="flex flex-wrap items-center gap-2 text-[11px] font-semibold">
            {reviewSteps.map((st, idx) => (
              <li key={st.num} className="inline-flex items-center gap-1.5">
                <span
                  className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 ${
                    st.done
                      ? "bg-[hsl(var(--t4t-wash-1))] text-[hsl(var(--t4t-cta))]"
                      : st.current
                        ? "border border-[hsl(var(--t4t-cta))] bg-[hsl(var(--t4t-wash-1))]/60 text-[hsl(var(--t4t-cta))]"
                        : "bg-muted text-muted-foreground"
                  }`}
                >
                  {st.done ? <Check className="h-3 w-3" aria-hidden="true" /> : <span>{st.num}.</span>}
                  {st.label}
                </span>
                {idx < reviewSteps.length - 1 && (
                  <span className="text-muted-foreground" aria-hidden="true">&rarr;</span>
                )}
              </li>
            ))}
          </ol>
          <ul
            className="mt-2 flex flex-wrap gap-x-3 gap-y-1 text-[11px] text-muted-foreground"
            data-testid={`shop-offer-checks-${offer.id}`}
          >
            <li className="inline-flex items-center gap-1">
              <Check className="h-3 w-3 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
              All-in price set
            </li>
            <li className="inline-flex items-center gap-1">
              <Check
                className={`h-3 w-3 ${checks.has_photos ? "text-[hsl(var(--t4t-cta))]" : "text-amber-600"}`}
                aria-hidden="true"
              />
              Photos ({checks.photo_count}/{checks.recommended_photos} recommended)
            </li>
            <li className="inline-flex items-center gap-1">
              <ShieldCheck className="h-3 w-3 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
              {checks.clean_photo_reminder}
            </li>
          </ul>
        </div>
      )}

      <OfferAngleQuickAdd offer={offer} photos={photos} busy={busy} onUpload={onUploadPhotos} />

      {photos.length > 0 && (
        <div className="mt-3 flex flex-wrap items-start gap-3 pt-1" data-testid={`shop-offer-photos-${offer.id}`}>
          {photos.map((photo, idx) => (
            <div key={photo.id} className="w-16">
              <div className="relative h-16 w-16">
                <img
                  src={photo.url}
                  alt={photo.caption || `${offer.brand} ${offer.tire_size}`}
                  className="h-16 w-16 rounded-xl border object-cover"
                />
                {idx === 0 && (
                  <span className="pointer-events-none absolute bottom-1 left-1 z-[1] rounded bg-black/75 px-1 py-0.5 text-[9px] font-semibold text-white">
                    Cover
                  </span>
                )}
                {onDeletePhoto && (
                  <button
                    type="button"
                    disabled={busy}
                    aria-label="Remove photo"
                    onClick={() => onDeletePhoto(offer, photo.id)}
                    className="t4t-focus absolute -right-1.5 -top-1.5 z-10 flex h-6 w-6 items-center justify-center rounded-full border bg-card text-foreground shadow-sm"
                    data-testid={`shop-offer-photo-delete-${photo.id}`}
                  >
                    <X className="h-3.5 w-3.5" aria-hidden="true" />
                  </button>
                )}
              </div>
              {photo.caption && (
                <p className="mt-1 truncate text-[10px] leading-tight text-muted-foreground" title={photo.caption}>
                  {photo.caption}
                </p>
              )}
            </div>
          ))}
          {onUploadPhotos && photos.length < 11 && (
            <label
              className="t4t-focus flex h-16 w-16 cursor-pointer flex-col items-center justify-center rounded-xl border border-dashed border-[hsl(var(--t4t-hairline))] bg-card text-[11px] font-semibold text-[hsl(var(--t4t-cta))]"
              aria-label="Add another photo"
            >
              <Camera className="h-4 w-4" aria-hidden="true" />
              <span className="mt-0.5">Add</span>
              <input
                type="file"
                accept="image/*"
                multiple
                disabled={busy}
                className="sr-only"
                onChange={(event) => {
                  const files = Array.from(event.target.files || []);
                  event.target.value = "";
                  if (files.length > 0) onUploadPhotos(offer, files);
                }}
              />
            </label>
          )}
        </div>
      )}

      <div className="mt-3.5 grid grid-cols-2 gap-2 sm:flex sm:flex-wrap">
        {canConfirm && (
          <button
            type="button"
            onClick={() => onConfirm(offer, price)}
            disabled={busy}
            className={`t4t-focus inline-flex min-h-[46px] items-center justify-center gap-2 rounded-xl px-3.5 text-sm font-semibold disabled:opacity-60 ${
              needsTap ? "t4t-btn-primary col-span-2 sm:w-auto" : "border bg-card"
            }`}
            data-testid={`shop-offer-confirm-${offer.id}`}
          >
            {busy ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" /> : <CheckCircle2 className="h-4 w-4" aria-hidden="true" />}
            {price ? "Send new price" : "Still this price"}
          </button>
        )}
        {canEditDraft && (
          <button
            type="button"
            disabled={busy}
            onClick={() => (editingDraft ? setEditingDraft(false) : openDraftEditor())}
            className="t4t-focus inline-flex min-h-[46px] items-center justify-center gap-1.5 rounded-xl border border-[hsl(var(--t4t-cta))]/50 bg-card px-3 text-sm font-semibold text-[hsl(var(--t4t-cta))] disabled:opacity-60"
            data-testid={`shop-offer-edit-${offer.id}`}
          >
            <Pencil className="h-4 w-4 shrink-0" aria-hidden="true" />
            {editingDraft ? "Cancel edit" : isDraft ? "Edit draft" : "Reopen & edit"}
          </button>
        )}
        {onUploadPhotos && photos.length < 11 && (
          <label
            className="t4t-focus inline-flex min-h-[46px] cursor-pointer items-center justify-center gap-1.5 rounded-xl border bg-card px-3 text-sm font-medium"
            data-testid={`shop-offer-photo-label-${offer.id}`}
          >
            <Camera className="h-4 w-4 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
            <span>{photos.length > 0 ? `Photos (${photos.length}/11)` : "Add photos"}</span>
            <input
              type="file"
              accept="image/*"
              multiple
              disabled={busy}
              className="sr-only"
              onChange={(event) => {
                const files = Array.from(event.target.files || []);
                event.target.value = "";
                if (files.length > 0) onUploadPhotos(offer, files);
              }}
              data-testid={`shop-offer-photo-input-${offer.id}`}
            />
          </label>
        )}
        <button
          type="button"
          onClick={() => setShowPreview((cur) => !cur)}
          className="t4t-focus inline-flex min-h-[46px] items-center justify-center gap-1.5 rounded-xl border bg-card px-3 text-sm font-medium"
          data-testid={`shop-offer-preview-toggle-${offer.id}`}
          aria-expanded={showPreview}
        >
          <Eye className="h-4 w-4 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
          {showPreview ? "Hide preview" : "Preview driver card"}
        </button>
        {canPause && onReload && (
          <button
            type="button"
            onClick={() => onReload(offer)}
            disabled={busy}
            className="t4t-focus inline-flex min-h-[46px] items-center justify-center gap-1.5 rounded-xl border border-[hsl(var(--t4t-cta))]/40 bg-card px-3 text-sm font-semibold text-[hsl(var(--t4t-cta))] disabled:opacity-60"
            data-testid={`shop-offer-reload-${offer.id}`}
          >
            <RefreshCw className="h-4 w-4 shrink-0" aria-hidden="true" />
            Sold — reload
          </button>
        )}
        {canConfirm && (
          <button
            type="button"
            onClick={() => setShowPrice((current) => !current)}
            className="t4t-focus inline-flex min-h-[46px] items-center justify-center rounded-xl border bg-card px-3 text-sm font-medium"
            data-testid={`shop-offer-change-${offer.id}`}
          >
            {showPrice ? "Cancel" : "Change price"}
          </button>
        )}
        {canWithdrawDraft && (
          <button
            type="button"
            disabled={busy}
            onClick={() => onWithdrawDraft(offer)}
            className="t4t-focus col-span-2 inline-flex min-h-[44px] items-center justify-center gap-1.5 rounded-xl border bg-card px-3.5 text-xs font-medium text-muted-foreground hover:text-destructive disabled:opacity-60 sm:col-span-1 sm:text-sm"
            data-testid={`shop-offer-withdraw-${offer.id}`}
          >
            <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
            Withdraw draft
          </button>
        )}
        {canPause && (
          <button
            type="button"
            onClick={() => onPause(offer)}
            disabled={busy}
            className="t4t-focus col-span-2 inline-flex min-h-[44px] items-center justify-center rounded-xl border bg-card px-3.5 text-xs font-medium text-muted-foreground disabled:opacity-60 sm:col-span-1 sm:text-sm"
            data-testid={`shop-offer-pause-${offer.id}`}
          >
            We don’t have this
          </button>
        )}
      </div>

      {/* Inline Draft Editor */}
      {editingDraft && canEditDraft && (
        <form
          onSubmit={submitDraftEdit}
          className="mt-3 rounded-xl border border-[hsl(var(--t4t-cta))]/40 bg-background p-3.5"
          data-testid={`shop-offer-edit-form-${offer.id}`}
        >
          <p className="text-xs font-semibold text-foreground">
            Edit draft details — stays queued for quick desk check
          </p>
          <div className="mt-2.5 grid gap-2.5 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-[11px] font-semibold">Package</label>
              <select
                value={draftForm.package_type}
                onChange={(e) => setDraftForm((cur) => ({ ...cur, package_type: e.target.value }))}
                className="t4t-focus min-h-11 w-full rounded-xl border bg-background px-3 text-sm"
                data-testid={`shop-offer-edit-pkg-${offer.id}`}
              >
                {PACKAGE_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>{opt.label}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-[11px] font-semibold">Condition</label>
              <select
                value={draftForm.condition}
                onChange={(e) => setDraftForm((cur) => ({ ...cur, condition: e.target.value }))}
                className="t4t-focus min-h-11 w-full rounded-xl border bg-background px-3 text-sm"
                data-testid={`shop-offer-edit-cond-${offer.id}`}
              >
                <option value="new">New</option>
                <option value="used">Used</option>
              </select>
            </div>
            <div>
              <label className="mb-1 block text-[11px] font-semibold">Tire size</label>
              <input
                type="text"
                autoCapitalize="characters"
                value={draftForm.tire_size}
                onChange={(e) => setDraftForm((cur) => ({ ...cur, tire_size: e.target.value }))}
                onBlur={() =>
                  setDraftForm((cur) => ({
                    ...cur,
                    tire_size: cur.tire_size.trim() ? formatTireSizeInput(cur.tire_size) : cur.tire_size,
                  }))
                }
                className="t4t-focus t4t-price min-h-11 w-full rounded-xl border bg-background px-3 text-sm font-semibold"
                data-testid={`shop-offer-edit-size-${offer.id}`}
              />
            </div>
            <div>
              <label className="mb-1 block text-[11px] font-semibold">Brand</label>
              <input
                type="text"
                value={draftForm.brand}
                onChange={(e) => setDraftForm((cur) => ({ ...cur, brand: e.target.value }))}
                className="t4t-focus min-h-11 w-full rounded-xl border bg-background px-3 text-sm"
                data-testid={`shop-offer-edit-brand-${offer.id}`}
              />
            </div>
            <div>
              <label className="mb-1 block text-[11px] font-semibold">Season / tire type</label>
              <select
                value={draftForm.tire_type}
                onChange={(e) => setDraftForm((cur) => ({ ...cur, tire_type: e.target.value }))}
                className="t4t-focus min-h-11 w-full rounded-xl border bg-background px-3 text-sm"
                data-testid={`shop-offer-edit-type-${offer.id}`}
              >
                {TIRE_TYPE_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>{opt.label}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-[11px] font-semibold">All-in installed price ($)</label>
              <input
                type="text"
                inputMode="decimal"
                value={draftForm.price_all_in}
                onChange={(e) => setDraftForm((cur) => ({ ...cur, price_all_in: e.target.value }))}
                className="t4t-focus t4t-price min-h-11 w-full rounded-xl border bg-background px-3 text-sm font-bold"
                data-testid={`shop-offer-edit-price-${offer.id}`}
              />
            </div>
            <div className="sm:col-span-2">
              <label className="mb-1 block text-[11px] font-semibold">Tread / rim note (optional)</label>
              <input
                type="text"
                value={draftForm.availability_note}
                onChange={(e) => setDraftForm((cur) => ({ ...cur, availability_note: e.target.value }))}
                className="t4t-focus min-h-11 w-full rounded-xl border bg-background px-3 text-sm"
                data-testid={`shop-offer-edit-note-${offer.id}`}
              />
              <p className="mt-1 text-xs text-muted-foreground">Only quick-note choices can appear to drivers; other notes stay with your shop and the desk.</p>
            </div>
          </div>
          {draftKeepMath && (
            <p className="mt-2 rounded-lg bg-[hsl(var(--t4t-wash-1))] px-2.5 py-1.5 text-xs font-medium text-foreground">
              Driver pays you <strong>{formatPrice(draftKeepMath.grossCents)}</strong> at install · Fee{" "}
              <strong>{formatPrice(draftKeepMath.feeCents)}</strong> only if installed &rarr;{" "}
              <strong className="text-[hsl(var(--t4t-cta))]">You keep {formatPrice(draftKeepMath.keepCents)}</strong>
            </p>
          )}
          <div className="mt-3 flex flex-wrap gap-2">
            <button
              type="submit"
              disabled={busy}
              className="t4t-btn-primary t4t-focus min-h-11 px-4 text-sm font-semibold disabled:opacity-60"
              data-testid={`shop-offer-edit-save-${offer.id}`}
            >
              {busy ? "Saving…" : "Save changes"}
            </button>
            <button
              type="button"
              onClick={() => setEditingDraft(false)}
              className="t4t-focus min-h-11 rounded-xl border bg-card px-4 text-sm font-medium"
            >
              Cancel
            </button>
          </div>
        </form>
      )}

      {/* Exact Blind Driver Card Preview */}
      {showPreview && (
        <div
          className="mt-3 rounded-xl border border-[hsl(var(--t4t-cta))]/35 bg-card p-3.5"
          data-testid={`shop-offer-driver-preview-${offer.id}`}
        >
          <p className="text-[11px] font-semibold uppercase tracking-[0.08em] text-[hsl(var(--t4t-cta))]">
            Exact driver card preview (before booking)
          </p>
          <div className="mt-2 rounded-xl border border-[hsl(var(--t4t-hairline))] bg-background p-3.5">
            <div className="flex items-start justify-between gap-3">
              <div className="min-w-0">
                <div className="flex flex-wrap items-center gap-1.5">
                  <span className="t4t-price rounded-md bg-[hsl(var(--t4t-wash-1))] px-2 py-0.5 text-xs font-bold text-[hsl(var(--t4t-cta))]">
                    {preview.tire_size || "Size"}
                  </span>
                  <span className="rounded-md border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] px-2 py-0.5 text-xs font-semibold">
                    {preview.condition === "used" ? "Used" : "New"}
                  </span>
                  <span className="text-xs text-muted-foreground">{preview.package_label}</span>
                </div>
                <p className="mt-1.5 text-base font-bold text-foreground">{preview.brand}</p>
                <p className="text-xs font-medium text-muted-foreground" data-testid={`shop-offer-preview-partner-${offer.id}`}>
                  {preview.shop_name}
                </p>
              </div>
              <div className="shrink-0 text-right">
                <p className="t4t-price text-xl font-bold text-foreground">
                  {formatPrice(preview.price_all_in_cents)}
                </p>
                <p className="text-[11px] text-muted-foreground">all in</p>
              </div>
            </div>
            {preview.photos?.length > 0 && (
              <div className="mt-2.5 flex gap-2 overflow-x-auto">
                {preview.photos.slice(0, 4).map((ph) => {
                  const angle = knownAngleLabel(ph.caption);
                  return (
                    <div key={ph.id} className="relative h-16 w-20 shrink-0 overflow-hidden rounded-lg border">
                      <img
                        src={ph.url}
                        alt={`${preview.brand} ${preview.tire_size}`}
                        className="h-16 w-20 object-cover"
                      />
                      {angle && (
                        <span
                          className="absolute bottom-0 left-0 right-0 truncate bg-background/90 px-1 py-0.5 text-[9px] font-medium leading-tight text-foreground"
                          data-testid={`shop-offer-preview-angle-${offer.id}`}
                        >
                          {angle}
                        </span>
                      )}
                    </div>
                  );
                })}
              </div>
            )}
            <ul className="mt-2.5 flex flex-wrap gap-x-3 gap-y-1 text-[11px] text-muted-foreground">
              {(preview.includes || []).map((inc) => (
                <li key={inc} className="inline-flex items-center gap-1">
                  <Check className="h-3 w-3 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                  {inc}
                </li>
              ))}
            </ul>
          </div>
          <p className="mt-2 flex items-start gap-1.5 text-[11px] leading-relaxed text-muted-foreground">
            <ShieldCheck className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
            <span>
              Your shop name, street address, and phone stay private until a driver accepts your
              confirmed price and books with an Arrival Code — protecting your counter from
              tire-kicker calls.
            </span>
          </p>
        </div>
      )}

      {showPrice && canConfirm && (() => {
        const parsed = parseFloat(String(price || "").replace(/[^0-9.]/g, ""));
        const newCents = Number.isFinite(parsed) && parsed > 0 ? Math.round(parsed * 100) : null;
        const prevCents = Number(offer.price_all_in_cents || 0);
        const maxDelta = prevCents > 0 ? Math.min(30000, Math.max(2500, Math.round(prevCents * 0.2))) : 0;
        const outsideBand = Boolean(
          offer.status === "active" && newCents && prevCents > 0 && Math.abs(newCents - prevCents) > maxDelta
        );
        return (
          <div className="mt-3 rounded-xl border bg-background p-3">
            <label htmlFor={`price-${offer.id}`} className="mb-1 block text-xs font-semibold">
              New all-in price for this {offer.package_label.toLowerCase()} (fitted, taxes included)
            </label>
            <div className="flex flex-col gap-2 sm:flex-row">
              <input
                id={`price-${offer.id}`}
                inputMode="decimal"
                value={price}
                onChange={(event) => setPrice(event.target.value)}
                placeholder={formatPrice(offer.price_all_in_cents)}
                className="t4t-focus min-h-12 w-full rounded-xl border bg-background px-3 text-base"
                data-testid={`shop-offer-price-input-${offer.id}`}
              />
              <button
                type="button"
                disabled={busy || !price.trim()}
                onClick={() => onConfirm(offer, price)}
                className="t4t-btn-primary t4t-focus min-h-12 shrink-0 px-4 text-sm font-semibold disabled:opacity-50"
              >
                Save price
              </button>
            </div>
            {outsideBand ? (
              <p
                className="mt-2 rounded-lg border border-amber-400/60 bg-amber-50 px-3 py-2 text-xs font-medium text-amber-950"
                role="status"
                data-testid={`shop-offer-band-warning-${offer.id}`}
              >
                Heads up: changes over 20% (or $300) pause this listing briefly while our desk checks it before showing drivers again.
              </p>
            ) : (
              <p className="mt-1.5 text-xs text-muted-foreground">
                Most changes go up straight away. One big enough to look like a misplaced decimal waits
                for a person to check it first.
              </p>
            )}
          </div>
        );
      })()}
    </article>
  );
}

const DETAIL_FIELDS = [
  { key: "email", label: "The email for the one message a week", type: "email", placeholder: "shop@example.com" },
  { key: "address", label: "Address a driver is sent to", type: "text", placeholder: "123 Main St W" },
  { key: "phone", label: "Phone a driver should call", type: "tel", placeholder: "905 555 0100" },
  { key: "contact_name", label: "Who to ask for", type: "text", placeholder: "Dev" },
  { key: "capacity", label: "Sets you can take on a normal day", type: "capacity", placeholder: "4" },
];

function missingLine(profile) {
  if (!profile) return "";
  if (!profile.has_capacity) {
    return "The sets you can take on a normal day is blank, and that is the line holding your prices back. One number fixes it.";
  }
  if (!profile.has_address) {
    return "The address a driver is sent to is blank, and that is the line keeping your listing off the site. One line fixes it.";
  }
  if (!profile.has_email) return "There is no email on file, so the one message a week has nowhere to go.";
  return "";
}

const fieldsFrom = (profile) => (profile ? {
  email: profile.email || "",
  address: profile.address || "",
  phone: profile.phone || "",
  contact_name: profile.contact_name || "",
  capacity: profile.capacity ?? "",
  sells_used_tires: Boolean(profile.sells_used_tires),
} : null);

function DetailsCard({ token, profile, onSaved }) {
  const line = missingLine(profile);
  const [open, setOpen] = useState(Boolean(line));
  const [form, setForm] = useState(() => fieldsFrom(profile));
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState("");

  const start = () => {
    setForm(fieldsFrom(profile));
    setProblem("");
  };

  const toggle = () => {
    if (!open) start();
    setOpen((current) => !current);
  };

  const submit = async (event) => {
    event.preventDefault();
    if (!form) return;
    setBusy(true);
    setProblem("");
    try {
      const edits = {};
      DETAIL_FIELDS.forEach(({ key }) => {
        const before = key === "capacity" ? profile?.capacity ?? "" : profile?.[key] || "";
        if (String(form[key]).trim() !== String(before).trim()) {
          edits[key] = key === "capacity"
            ? (String(form[key]).trim() === "" ? null : Number(form[key]))
            : String(form[key]).trim();
        }
      });
      if (Boolean(form.sells_used_tires) !== Boolean(profile?.sells_used_tires)) {
        edits.sells_used_tires = Boolean(form.sells_used_tires);
      }
      if (Object.keys(edits).length === 0) {
        setOpen(false);
        return;
      }
      const result = await saveProfile(token, edits);
      onSaved(result?.visibility?.showing === false && result.visibility.reason
        ? `Saved. ${result.visibility.reason}`
        : "Saved. This is what we hold about your shop.");
    } catch (error) {
      setProblem(shopProblem(error));
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="mt-4 rounded-2xl border bg-card p-4" data-testid="shop-details">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <h2 className="font-heading text-lg font-semibold">Your shop details</h2>
          <p className="mt-1 text-xs text-muted-foreground" data-testid="shop-details-line">
            {line || "What we hold about your shop: where a driver is sent, how to reach you, and how many sets you can take in a day."}
          </p>
        </div>
        <button
          type="button"
          onClick={toggle}
          className="t4t-focus min-h-[44px] shrink-0 rounded-xl border bg-card px-4 text-sm font-medium"
          data-testid="shop-details-toggle"
        >
          {open ? "Close" : line ? "Fill this in" : "Check or change"}
        </button>
      </div>

      {open && form && (
        <form onSubmit={submit} className="mt-4" data-testid="shop-details-form">
          <div className="grid gap-3 sm:grid-cols-2">
            {DETAIL_FIELDS.map(({ key, label, type, placeholder }) => (
              <label key={key} className={`block text-sm font-medium ${key === "capacity" || key === "address" ? "sm:col-span-2" : ""}`}>
                {label}
                <input
                  className="t4t-focus mt-1 min-h-12 w-full rounded-xl border bg-background px-3 text-base"
                  type={type === "capacity" ? "text" : type}
                  inputMode={type === "capacity" ? "numeric" : undefined}
                  value={form[key]}
                  onChange={(event) => setForm({ ...form, [key]: event.target.value })}
                  placeholder={placeholder}
                  data-testid={`shop-details-${key}`}
                />
              </label>
            ))}
          </div>
          <label className="mt-3 flex min-h-11 cursor-pointer items-center gap-2.5 text-sm font-medium">
            <input
              type="checkbox"
              className="h-4 w-4 accent-[hsl(var(--t4t-cta))]"
              checked={Boolean(form.sells_used_tires)}
              onChange={(event) => setForm({ ...form, sells_used_tires: event.target.checked })}
              data-testid="shop-details-used"
            />
            We also sell used tires
          </label>
          <p className="mt-2 text-xs text-muted-foreground">
            Editing one line leaves the rest as they are. Prices are separate and stay exactly where
            you confirmed them.
          </p>
          {problem && (
            <p className="mt-3 text-sm font-medium text-red-600" role="alert" data-testid="shop-details-problem">{problem}</p>
          )}
          <div className="mt-3 flex flex-col gap-2 sm:flex-row">
            <button
              type="submit"
              disabled={busy}
              className="t4t-btn-primary t4t-focus min-h-[44px] px-4 text-sm font-semibold disabled:opacity-60"
              data-testid="shop-details-save"
            >
              {busy ? "Saving…" : "Save these details"}
            </button>
            <button
              type="button"
              onClick={() => setOpen(false)}
              className="t4t-focus min-h-[44px] rounded-xl border bg-card px-4 text-sm font-medium"
            >
              Close
            </button>
          </div>
        </form>
      )}
    </section>
  );
}

const newSubmissionKey = () =>
  globalThis.crypto?.randomUUID
    ? globalThis.crypto.randomUUID()
    : `sub-${Date.now()}-${Math.random().toString(16).slice(2)}`;


/**
 * Marketplace-style Photo-First Offer Composer.
 * Designed for a busy counter phone: photos at the top (like Kijiji / FB Marketplace),
 * 1-tap Pair/Set & Used/New & Season pills, auto-formatted tire sizes, quick brand & tread chips,
 * auto brand-tier inference, and instant "what you keep" counter math.
 */
function AddOfferForm({ token, capacity, terms, localDemand, prefill, onAdded }) {
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({
    package_type: "set_of_4",
    tire_size: "",
    brand: "",
    brand_tier: "well_known",
    tire_type: "all_season",
    // No default: new-vs-used changes what the price means, so the shop has to say which it is.
    condition: "",
    price_all_in: "",
    availability_note: "",
  });
  const [tierManual, setTierManual] = useState(false);
  const [photos, setPhotos] = useState([]);
  // One key per submission: a save retried after a lost response returns the price already saved.
  const submissionKey = useRef(newSubmissionKey());
  // A saved price with photos still to attach. Kept separately from `problem`, because the price
  // itself succeeded and only the pictures did not.
  const [pendingPhotos, setPendingPhotos] = useState([]);
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState("");
  const [added, setAdded] = useState("");

  useEffect(() => {
    if (!prefill) return;
    setOpen(true);
    setAdded("");
    setProblem("");
    setForm((current) => ({
      ...current,
      package_type: prefill.package_type || current.package_type,
      tire_size: prefill.tire_size !== undefined ? prefill.tire_size : current.tire_size,
      condition: prefill.condition || current.condition,
    }));
  }, [prefill]);

  const set = (field, value) => {
    setForm((current) => {
      const next = { ...current, [field]: value };
      if (field === "brand" && !tierManual) {
        next.brand_tier = inferBrandTier(value);
      }
      return next;
    });
  };

  const addSelectedPhotos = (fileList, explicitCaption = "") => {
    const incoming = Array.from(fileList || []);
    if (!incoming.length) return;
    setPhotos((current) => [
      ...normalizePhotoEntries(current),
      ...assignDefaultAngleCaptions(current, incoming, explicitCaption),
    ].slice(0, 11));
  };

  const removeSelectedPhoto = (index) => {
    setPhotos((current) => current.filter((_, i) => i !== index));
  };

  const cycleSelectedPhotoAngle = (index) => {
    setPhotos((current) =>
      normalizePhotoEntries(current).map((item, i) =>
        i === index ? { ...item, caption: nextAngleLabel(item.caption) } : item
      )
    );
  };

  const makeSelectedPhotoCover = (index) => {
    setPhotos((current) => {
      const list = normalizePhotoEntries(current);
      if (index <= 0 || index >= list.length) return list;
      return [list[index], ...list.slice(0, index), ...list.slice(index + 1)];
    });
  };

  const keepMath = useMemo(
    () => estimateShopKeep(form.price_all_in, form.package_type, terms),
    [form.price_all_in, form.package_type, terms],
  );

  const noteChips = QUICK_NOTE_CHIPS[form.condition === "used" ? "used" : "new"] || QUICK_NOTE_CHIPS.new;

  const retryPhoto = async (entry) => {
    setPendingPhotos((current) =>
      current.map((item) => (item.id === entry.id ? { ...item, busy: true, error: "" } : item))
    );
    try {
      await uploadShopOfferPhoto(token, entry.offerId, entry.file, entry.caption);
      setPendingPhotos((current) => current.filter((item) => item.id !== entry.id));
    } catch (error) {
      setPendingPhotos((current) =>
        current.map((item) =>
          item.id === entry.id ? { ...item, busy: false, error: shopProblem(error) } : item
        )
      );
    }
  };

  const submit = async (event) => {
    event.preventDefault();
    if (!form.condition) {
      setProblem("Choose whether the tires are new or used.");
      return;
    }
    setBusy(true);
    setProblem("");
    setAdded("");
    try {
      const formattedSize = formatTireSizeInput(form.tire_size);
      const payload = {
        ...form,
        tire_size: formattedSize,
        brand_tier: tierManual ? form.brand_tier : inferBrandTier(form.brand),
        submission_key: submissionKey.current,
      };
      const result = await addOffer(token, payload);
      // The price exists now, so the next distinct submission gets its own key even if photos fail.
      submissionKey.current = newSubmissionKey();
      let uploaded = 0;
      const failed = [];
      const offerId = result?.offer?.id;
      if (offerId && photos.length > 0) {
        for (const [index, entry] of normalizePhotoEntries(photos).entries()) {
          try {
            await uploadShopOfferPhoto(token, offerId, entry.file, entry.caption);
            uploaded += 1;
          } catch (error) {
            // Keep going so one unreadable photo never blocks the saved offer, and keep the file so
            // the shop can retry it without re-entering the price.
            failed.push({
              id: `${Date.now()}-${index}`,
              offerId,
              file: entry.file,
              caption: entry.caption,
              error: shopProblem(error),
              busy: false,
            });
          }
        }
        setPhotos([]);
      }
      if (failed.length > 0) setPendingPhotos((current) => [...current, ...failed]);
      const failedPhotos = failed.length;
      const parts = [result.message || "Added. We’ll check it and put it on the site."];
      if (uploaded > 0) parts.push(`${uploaded} ${uploaded === 1 ? "photo" : "photos"} attached.`);
      if (failedPhotos > 0) {
        parts.push(
          `Price saved. ${failedPhotos} ${failedPhotos === 1 ? "photo is" : "photos are"} still pending — retry ${failedPhotos === 1 ? "it" : "them"} below.`
        );
      }
      if (result.matching_drivers > 0) {
        parts.push(
          `${result.matching_drivers} local ${result.matching_drivers === 1 ? "driver" : "drivers"} recently asked for this size.`
        );
      }
      setAdded(parts.join(" "));
      setTierManual(false);
      setForm((current) => ({ ...current, tire_size: "", brand: "", price_all_in: "", availability_note: "" }));
      onAdded?.();
    } catch (error) {
      setProblem(shopProblem(error));
    } finally {
      setBusy(false);
    }
  };

  if (capacity?.full) {
    return (
      <p className="rounded-2xl border border-dashed bg-muted/40 p-4 text-sm" data-testid="shop-add-full">
        {capacity.upsell}
      </p>
    );
  }

  if (!open) {
    return (
      <button
        type="button"
        onClick={() => setOpen(true)}
        className="t4t-focus flex min-h-[58px] w-full items-center justify-between gap-3 rounded-2xl border-2 border-dashed border-[hsl(var(--t4t-cta))]/50 bg-[hsl(var(--t4t-wash-1))]/60 px-4 py-3 text-left sm:w-auto sm:justify-start"
        data-testid="shop-add-open"
      >
        <span className="flex items-center gap-3">
          <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[hsl(var(--t4t-cta))] text-white">
            <Plus className="h-5 w-5" aria-hidden="true" />
          </span>
          <span>
            <span className="block text-sm font-semibold text-foreground">Post a pair or set from your rack</span>
            <span className="block text-xs text-muted-foreground">
              Snap photos + all-in price in ~30 sec — like Kijiji or Marketplace, without re-posting daily
            </span>
          </span>
        </span>
      </button>
    );
  }

  return (
    <form
      onSubmit={submit}
      className="rounded-2xl border border-[hsl(var(--t4t-cta))]/35 bg-card p-4 shadow-[var(--t4t-shadow-card)] sm:p-5"
      data-testid="shop-add-form"
    >
      <div className="flex items-start justify-between gap-3">
        <div>
          <h2 className="font-heading text-lg font-bold">
            {prefill?.mode === "reload" ? "Reload this rack slot" : "Post a pair or set"}
          </h2>
          <p className="mt-0.5 text-xs leading-relaxed text-muted-foreground">
            Snap photos, tap the basics, drop one all-in installed price (tires + mount + balance + disposal + tax).
          </p>
        </div>
        <button
          type="button"
          onClick={() => setOpen(false)}
          aria-label="Close listing form"
          className="t4t-focus flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border bg-background text-muted-foreground"
        >
          <X className="h-4 w-4" aria-hidden="true" />
        </button>
      </div>

      {/* 1. GUIDED 4-ANGLE PHOTO COMPOSER (Kijiji / Facebook Marketplace habit, 1-tap camera) */}
      <div className="mt-4">
        <ShopPhotoAngleComposer
          entries={photos}
          onAddFiles={addSelectedPhotos}
          onRemove={removeSelectedPhoto}
          onCycleCaption={cycleSelectedPhotoAngle}
          onMakeCover={makeSelectedPhotoCover}
          inputId="add-photos"
          inputTestId="shop-add-photos"
          disabled={busy}
        />
      </div>

      {/* 2. FAST MARKETPLACE PILLS: PAIR/SET + NEW/USED */}
      <div className="mt-4 grid gap-3 sm:grid-cols-2">
        <div>
          <span className="mb-1.5 block text-xs font-semibold">What are you listing?</span>
          <div className="grid grid-cols-2 gap-2">
            {PACKAGE_OPTIONS.map((option) => (
              <button
                key={option.value}
                type="button"
                onClick={() => set("package_type", option.value)}
                className={`t4t-focus min-h-[44px] rounded-xl border px-3 text-sm font-semibold transition-colors ${
                  form.package_type === option.value
                    ? "border-[hsl(var(--t4t-cta))] bg-[hsl(var(--t4t-cta))] text-white"
                    : "border-[hsl(var(--t4t-hairline))] bg-background text-foreground"
                }`}
                data-testid={`shop-add-pkg-pill-${option.value}`}
              >
                {option.label}
              </button>
            ))}
          </div>
        </div>

        <div>
          <label htmlFor="add-condition" className="mb-1.5 block text-xs font-semibold">
            New or used <span className="font-normal text-muted-foreground">(required)</span>
          </label>
          <div className="grid grid-cols-2 gap-2">
            {[
              { value: "new", label: "New" },
              { value: "used", label: "Used" },
            ].map((option) => (
              <button
                key={option.value}
                type="button"
                onClick={() => set("condition", option.value)}
                className={`t4t-focus min-h-[44px] rounded-xl border px-3 text-sm font-semibold transition-colors ${
                  form.condition === option.value
                    ? "border-[hsl(var(--t4t-cta))] bg-[hsl(var(--t4t-cta))] text-white"
                    : "border-[hsl(var(--t4t-hairline))] bg-background text-foreground"
                }`}
                data-testid={`shop-add-cond-pill-${option.value}`}
              >
                {option.label}
              </button>
            ))}
          </div>
          <select
            id="add-condition"
            data-testid="shop-add-condition"
            value={form.condition}
            onChange={(event) => set("condition", event.target.value)}
            className="sr-only"
            aria-label="New or used"
          >
            <option value="">Choose new or used</option>
            <option value="new">New</option>
            <option value="used">Used</option>
          </select>
          <p className="mt-1 text-[11px] leading-relaxed text-muted-foreground" data-testid="shop-add-condition-help">
            Mark Used to list extra used sets you stock — drivers who include used tires in search will see them.
          </p>
        </div>
      </div>

      {/* 3. SEASON / TIRE TYPE PILLS */}
      <div className="mt-3.5">
        <span className="mb-1.5 block text-xs font-semibold">Season / tire type</span>
        <div className="flex flex-wrap gap-1.5">
          {TIRE_TYPE_OPTIONS.filter((o) => o.value !== "unknown").map((option) => (
            <button
              key={option.value}
              type="button"
              onClick={() => set("tire_type", option.value)}
              className={`t4t-focus min-h-[40px] rounded-xl border px-3.5 text-xs font-semibold transition-colors ${
                form.tire_type === option.value
                  ? "border-[hsl(var(--t4t-cta))] bg-[hsl(var(--t4t-wash-1))] text-[hsl(var(--t4t-cta))]"
                  : "border-[hsl(var(--t4t-hairline))] bg-background text-foreground"
              }`}
            >
              {option.label}
            </button>
          ))}
        </div>
      </div>

      {/* 4. SIZE, BRAND, PRICE */}
      <div className="mt-4 grid gap-3.5 sm:grid-cols-2">
        <div className="sm:col-span-2">
          <label htmlFor="add-size" className="mb-1 block text-xs font-semibold">
            Tire size <span className="font-normal text-muted-foreground">(type 2055516 or tap below)</span>
          </label>
          <input
            id="add-size"
            autoCapitalize="characters"
            value={form.tire_size}
            onChange={(event) => set("tire_size", event.target.value)}
            onBlur={() => {
              if (form.tire_size.trim()) set("tire_size", formatTireSizeInput(form.tire_size));
            }}
            placeholder="205/55R16"
            className="t4t-focus t4t-price min-h-12 w-full rounded-xl border bg-background px-3.5 text-base font-semibold"
            data-testid="shop-add-size"
          />
          <div className="mt-2 flex flex-wrap items-center gap-1.5">
            {(localDemand?.sizes || []).slice(0, 3).map((item) => (
              <button
                key={`dem-${item.tire_size}`}
                type="button"
                onClick={() => set("tire_size", item.tire_size)}
                className="t4t-focus t4t-price inline-flex min-h-[34px] items-center gap-1 rounded-lg border border-[hsl(var(--t4t-cta))]/40 bg-[hsl(var(--t4t-wash-1))] px-2.5 text-xs font-semibold text-[hsl(var(--t4t-cta))]"
              >
                <Sparkles className="h-3 w-3" aria-hidden="true" />
                {item.tire_size} ({item.asked})
              </button>
            ))}
            {COMMON_RACK_SIZES.map((sz) => (
              <button
                key={sz}
                type="button"
                onClick={() => set("tire_size", sz)}
                className={`t4t-focus t4t-price inline-flex min-h-[34px] items-center rounded-lg border px-2.5 text-xs font-semibold ${
                  form.tire_size.trim().toUpperCase() === sz
                    ? "border-[hsl(var(--t4t-cta))] bg-[hsl(var(--t4t-wash-1))] text-[hsl(var(--t4t-cta))]"
                    : "border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] text-foreground"
                }`}
              >
                {sz}
              </button>
            ))}
          </div>
        </div>

        <div className="sm:col-span-2">
          <label htmlFor="add-brand" className="mb-1 block text-xs font-semibold">Brand</label>
          <input
            id="add-brand"
            value={form.brand}
            onChange={(event) => set("brand", event.target.value)}
            placeholder="Michelin, Bridgestone, Toyo…"
            className="t4t-focus min-h-12 w-full rounded-xl border bg-background px-3.5 text-base"
            data-testid="shop-add-brand"
          />
          <div className="mt-2 flex flex-wrap gap-1.5">
            {POPULAR_BRANDS.slice(0, 8).map((brand) => (
              <button
                key={brand}
                type="button"
                onClick={() => set("brand", brand)}
                className={`t4t-focus inline-flex min-h-[34px] items-center rounded-lg border px-2.5 text-xs font-medium ${
                  form.brand.trim().toLowerCase() === brand.toLowerCase()
                    ? "border-[hsl(var(--t4t-cta))] bg-[hsl(var(--t4t-wash-1))] font-semibold text-[hsl(var(--t4t-cta))]"
                    : "border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] text-foreground"
                }`}
              >
                {brand}
              </button>
            ))}
          </div>
        </div>

        <div>
          <label htmlFor="add-price" className="mb-1 block text-xs font-semibold">
            All-in installed price ($)
          </label>
          <input
            id="add-price"
            inputMode="decimal"
            value={form.price_all_in}
            onChange={(event) => set("price_all_in", event.target.value)}
            placeholder={form.package_type === "pair" ? "240" : "480"}
            className="t4t-focus t4t-price min-h-12 w-full rounded-xl border bg-background px-3.5 text-lg font-bold"
            data-testid="shop-add-price"
          />
          {keepMath && (
            <p
              className="mt-1.5 rounded-lg bg-[hsl(var(--t4t-wash-1))] px-2.5 py-1.5 text-xs font-medium text-foreground"
              data-testid="shop-add-keep-math"
            >
              Driver pays you <strong>{formatPrice(keepMath.grossCents)}</strong> at install · Fee{" "}
              <strong>{formatPrice(keepMath.feeCents)}</strong> only if installed &rarr;{" "}
              <strong className="text-[hsl(var(--t4t-cta))]">You keep {formatPrice(keepMath.keepCents)}</strong>
            </p>
          )}
        </div>

        <div>
          <label htmlFor="add-note" className="mb-1 block text-xs font-semibold">
            Tread / rim note <span className="font-normal text-muted-foreground">(optional)</span>
          </label>
          <input
            id="add-note"
            value={form.availability_note}
            onChange={(event) => set("availability_note", event.target.value)}
            placeholder={form.condition === "used" ? 'e.g. 8/32" tread, matched set' : "e.g. In stock, same-day mount"}
            className="t4t-focus min-h-12 w-full rounded-xl border bg-background px-3.5 text-sm"
          />
          <p className="mt-1 text-xs text-muted-foreground">Only the quick-note choices below can appear to drivers. Other notes stay with your shop and the desk.</p>
          <div className="mt-1.5 flex flex-wrap gap-1">
            {noteChips.map((chip) => (
              <button
                key={chip}
                type="button"
                onClick={() => set("availability_note", appendQuickNote(form.availability_note, chip))}
                className="t4t-focus rounded-md border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] px-2 py-1 text-[11px] font-medium text-foreground hover:border-[hsl(var(--t4t-cta))]"
              >
                + {chip}
              </button>
            ))}
          </div>
        </div>
      </div>

      <details className="mt-3 rounded-xl border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] px-3 py-2 text-xs">
        <summary className="cursor-pointer font-medium text-muted-foreground">
          Brand tier (auto-set to {form.brand_tier === "well_known" ? "Well-known" : "Lesser-known"})
        </summary>
        <div className="mt-2">
          <select
            id="add-tier"
            value={form.brand_tier}
            onChange={(event) => {
              setTierManual(true);
              set("brand_tier", event.target.value);
            }}
            className="t4t-focus min-h-10 w-full rounded-lg border bg-background px-3 text-sm"
          >
            {TIER_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>{option.label}</option>
            ))}
          </select>
        </div>
      </details>

      {problem && (
        <p className="mt-3 text-sm font-medium text-red-600" role="alert" data-testid="shop-add-problem">{problem}</p>
      )}
      {added && <p className="mt-3 text-sm font-medium text-[hsl(var(--t4t-cta))]" data-testid="shop-add-added">{added}</p>}
      {pendingPhotos.length > 0 && (
        <div className="mt-3 rounded-xl border border-amber-400/60 bg-amber-50/70 p-3" data-testid="shop-photo-pending">
          <p className="text-xs font-semibold text-foreground">
            Your price is saved. These photos are still pending — retry each one here.
          </p>
          <ul className="mt-2 space-y-2">
            {pendingPhotos.map((entry, index) => (
              <li key={entry.id} className="flex flex-wrap items-center gap-2 text-xs" data-testid={`shop-photo-pending-${index}`}>
                <span className="min-w-0 flex-1 truncate font-medium">{entry.file?.name || "Photo"}</span>
                <button
                  type="button"
                  onClick={() => retryPhoto(entry)}
                  disabled={entry.busy}
                  className="t4t-focus inline-flex min-h-9 items-center gap-1 rounded-lg border bg-card px-2.5 font-semibold disabled:opacity-60"
                  data-testid={`shop-photo-retry-${index}`}
                >
                  <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
                  {entry.busy ? "Retrying…" : "Retry"}
                </button>
                {entry.error && (
                  <span className="w-full text-[11px] text-red-600" role="alert" data-testid={`shop-photo-pending-error-${index}`}>
                    {entry.error}
                  </span>
                )}
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="mt-4 flex flex-col gap-2 sm:flex-row">
        <button type="submit" disabled={busy} className="t4t-btn-primary t4t-focus min-h-12 px-5 text-sm font-semibold disabled:opacity-60" data-testid="shop-add-submit">
          {busy ? "Posting…" : "Post this offer"}
        </button>
        <button type="button" onClick={() => setOpen(false)} className="t4t-focus min-h-12 rounded-xl border bg-card px-4 text-sm font-medium">
          Close
        </button>
      </div>
    </form>
  );
}

export default function ShopPage() {
  const { token } = useParams();
  const carry = useCarry();
  const [view, setView] = useState(null);
  const [loading, setLoading] = useState(true);
  const [problem, setProblem] = useState("");
  const [busyId, setBusyId] = useState("");
  const [notice, setNotice] = useState("");
  const [addPrefill, setAddPrefill] = useState(null);
  const addSectionRef = useRef(null);

  const load = useCallback((quiet = false) => {
    let live = true;
    if (!quiet) setLoading(true);
    setProblem("");
    getShop(token)
      .then((data) => { if (live) setView(data); })
      .catch((error) => { if (live) setProblem(shopProblem(error)); })
      .finally(() => { if (live && !quiet) setLoading(false); });
    return () => { live = false; };
  }, [token]);

  useEffect(() => load(), [load]);

  // The weekly receipt deep-links to `#shop-rack-board` (`receipt._price_board_link`), but this page
  // only paints the board after the shop's numbers arrive, so the browser's own anchor jump has
  // nothing to land on. Scroll once the board exists rather than trusting the hash.
  useEffect(() => {
    if (!view || window.location.hash !== "#shop-rack-board") return;
    document.getElementById("shop-rack-board")?.scrollIntoView?.({ block: "start" });
  }, [view]);

  const act = async (offer, fn, price) => {
    setBusyId(offer.id);
    setNotice("");
    try {
      const result = await fn(token, offer.id, price);
      setNotice(result.message || "");
      load();
    } catch (error) {
      setNotice(shopProblem(error));
    } finally {
      setBusyId("");
    }
  };

  const reloadOffer = async (offer) => {
    setBusyId(offer.id);
    setNotice("");
    try {
      const result = await pauseOffer(token, offer.id, "Sold — reloaded");
      setNotice(`${result.message || "Marked sold."} Slot freed; add the next pair or set below.`);
      setAddPrefill({
        key: Date.now(),
        mode: "reload",
        package_type: offer.package_type || "set_of_4",
        tire_size: "",
        condition: offer.condition || "new",
      });
      load();
      setTimeout(() => {
        addSectionRef.current?.scrollIntoView?.({ behavior: "smooth", block: "center" });
      }, 60);
    } catch (error) {
      setNotice(shopProblem(error));
    } finally {
      setBusyId("");
    }
  };

  const uploadOfferPhotos = async (offer, items) => {
    setBusyId(offer.id);
    setNotice("");
    let uploaded = 0;
    let failed = 0;
    let lastError = "";
    const entries = normalizePhotoEntries(items);
    try {
      for (const entry of entries) {
        try {
          await uploadShopOfferPhoto(token, offer.id, entry.file, entry.caption);
          uploaded += 1;
        } catch (error) {
          failed += 1;
          lastError = shopProblem(error);
        }
      }
      if (uploaded > 0) {
        const failNote = failed > 0 ? ` (${failed} failed${lastError ? `: ${lastError}` : ""})` : "";
        setNotice(`Attached ${uploaded} ${uploaded === 1 ? "photo" : "photos"} to ${offer.brand} ${offer.tire_size}.${failNote}`);
        load();
      } else if (lastError) {
        setNotice(lastError);
      }
    } finally {
      setBusyId("");
    }
  };

  const removeOfferPhoto = async (offer, photoId) => {
    setBusyId(offer.id);
    setNotice("");
    try {
      await deleteShopOfferPhoto(token, offer.id, photoId);
      setNotice("Photo removed.");
      load();
    } catch (error) {
      setNotice(shopProblem(error));
    } finally {
      setBusyId("");
    }
  };

  const updateDraft = async (offer, body) => {
    setBusyId(offer.id);
    setNotice("");
    try {
      const result = await updateShopDraftOffer(token, offer.id, body);
      setNotice(result.message || "Draft updated.");
      load();
      return true;
    } catch (error) {
      setNotice(shopProblem(error));
      return false;
    } finally {
      setBusyId("");
    }
  };

  const withdrawDraft = async (offer) => {
    setBusyId(offer.id);
    setNotice("");
    try {
      const result = await deleteShopDraftOffer(token, offer.id);
      setNotice(result.message || "Draft withdrawn and rack slot freed.");
      load();
    } catch (error) {
      setNotice(shopProblem(error));
    } finally {
      setBusyId("");
    }
  };

  const prefillDemandSize = (tireSize) => {
    setAddPrefill({ key: Date.now(), mode: "demand", tire_size: tireSize });
    setTimeout(() => {
      addSectionRef.current?.scrollIntoView?.({ behavior: "smooth", block: "center" });
    }, 60);
  };

  const confirmAll = async () => {
    setBusyId("all");
    setNotice("");
    try {
      const result = await confirmAllOffers(token);
      setNotice(result.message || "");
      load();
    } catch (error) {
      setNotice(shopProblem(error));
    } finally {
      setBusyId("");
    }
  };

  const toggleReminders = async () => {
    setBusyId("quiet");
    setNotice("");
    try {
      const result = await setQuiet(token, !(shop?.nudge_opt_in ?? true));
      setNotice(result.message || "");
      load();
    } catch (error) {
      setNotice(shopProblem(error));
    } finally {
      setBusyId("");
    }
  };

  const answerPending = async (item, body, successMessage) => {
    setBusyId(`req-${item.id}`);
    setNotice("");
    try {
      const result = await answerShopRequest(token, item.id, body);
      setNotice(successMessage || result.message || "Reply recorded. Thank you.");
      load();
    } catch (error) {
      setNotice(shopProblem(error));
    } finally {
      setBusyId("");
    }
  };

  const shop = view?.shop;
  const summary = view?.summary;
  const capacity = view?.capacity;
  const week = view?.week;
  const offers = view?.offers || [];
  const pendingRequests = view?.pending_requests || [];
  const retractableRequests = view?.retractable_requests || [];
  const needing = offers.filter((offer) => offer.needs_confirmation);
  const live = offers.filter((offer) => !offer.needs_confirmation && offer.state === "live");
  const drafts = offers.filter((offer) => offer.state === "draft");
  const paused = offers.filter(
    (offer) => !needing.includes(offer) && !live.includes(offer) && !drafts.includes(offer),
  );
  const hasBlockingMissingDetail = Boolean(missingLine(view?.profile));

  const openAddForm = (packageType) => {
    setAddPrefill({
      key: Date.now(),
      mode: "add",
      ...(packageType ? { package_type: packageType } : {}),
    });
    setTimeout(() => {
      addSectionRef.current?.scrollIntoView?.({ behavior: "smooth", block: "center" });
    }, 60);
  };

  const focusOfferCard = (offerId) => {
    if (typeof document === "undefined") return;
    document.getElementById(`offer-${offerId}`)?.scrollIntoView?.({ behavior: "smooth", block: "center" });
  };

  const copyPortalLink = () => {
    const url =
      typeof window !== "undefined" ? `${window.location.origin}/shop/${token}` : `/shop/${token}`;
    if (navigator?.clipboard?.writeText) {
      navigator.clipboard.writeText(url).catch(() => {});
    }
    setNotice("Copied your private counter link — bookmark or text it to whoever handles tires.");
  };

  const copySharePost = () => {
    const text = buildShopSharePost({
      shopName: shop?.name,
      city: shop?.city,
      offers,
      driverLink: view?.driver_link || "",
    });
    if (navigator?.clipboard?.writeText) {
      navigator.clipboard.writeText(text).catch(() => {});
    }
    setNotice("Copied a ready-to-paste Facebook / Kijiji / Google post with your $0-fee customer link.");
  };

  return (
    <div className="min-h-screen bg-background" data-testid="shop-page">
      <Seo title="Your prices" indexable={false} />
      <header className="sticky top-0 z-20 border-b bg-background/95 backdrop-blur">
        <div className="t4t-container flex h-14 items-center justify-between gap-3 sm:h-16">
          <Link to="/" className="t4t-focus rounded-md font-heading text-xl font-bold tracking-tight" data-testid="shop-wordmark">
            Tires<span className="text-[hsl(var(--t4t-cta))]">4</span>Today
          </Link>
          {!loading && view && !capacity?.full && (
            <button
              type="button"
              onClick={() => openAddForm()}
              className="t4t-focus inline-flex min-h-[40px] items-center gap-1.5 rounded-xl border border-[hsl(var(--t4t-cta))]/40 bg-[hsl(var(--t4t-wash-1))] px-3 text-xs font-semibold text-[hsl(var(--t4t-cta))] sm:text-sm"
              data-testid="shop-header-add"
            >
              <Plus className="h-4 w-4" aria-hidden="true" />
              Post offer
            </button>
          )}
        </div>
      </header>

      <main className="t4t-container max-w-2xl pb-24 pt-6 sm:py-8">
        {loading && <div className="h-64 animate-pulse rounded-2xl border bg-muted" data-testid="shop-loading" />}

        {!loading && problem && (
          <div className="rounded-2xl border bg-card p-6" data-testid="shop-problem">
            <h1 className="font-heading text-2xl font-bold tracking-tight">We can’t open this link</h1>
            <p className="mt-2 text-sm text-muted-foreground">{problem}</p>
          </div>
        )}

        {!loading && view && (
          <>
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <h1 className="font-heading text-2xl font-bold tracking-tight sm:text-3xl" data-testid="shop-heading">
                  {shop.name}
                </h1>
                <p className="mt-1 text-sm text-muted-foreground" data-testid="shop-city">
                  {shop.city} · prices stay live for {summary.window_days} days after each tap
                </p>
              </div>
              <button
                type="button"
                onClick={copyPortalLink}
                className="t4t-focus inline-flex min-h-[40px] items-center gap-1.5 rounded-xl border bg-card px-3 text-xs font-semibold text-foreground"
                data-testid="shop-copy-portal-link"
              >
                <Smartphone className="h-3.5 w-3.5 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                Copy link for counter
              </button>
            </div>

            {(shop.needs_setup !== undefined
              ? Boolean(shop.needs_setup)
              : (shop.onboarding_step !== undefined && shop.onboarding_step < 5)) && (
              <Link
                to={`/shop/${token}/start`}
                className="t4t-focus mt-4 flex items-center justify-between rounded-2xl border border-dashed p-4 text-sm"
                data-testid="shop-start-banner"
              >
                <span>
                  You haven’t finished setting up. Four short steps — your numbers, your first price, the
                  week, and what lands in your inbox.
                </span>
                <ArrowRight className="ml-3 h-4 w-4 shrink-0" />
              </Link>
            )}

            {notice && (
              <p className="mt-4 rounded-xl border border-[hsl(var(--t4t-cta))]/35 bg-[hsl(var(--t4t-wash-1))] p-3 text-sm font-medium" role="status" data-testid="shop-notice">
                {notice}
              </p>
            )}

            <section className="mt-4 rounded-2xl border bg-card p-4" data-testid="shop-summary">
              <p className="text-sm">
                <strong data-testid="shop-summary-live">
                  {view.visibility && view.visibility.showing === false ? 0 : summary.live}
                </strong> of{" "}
                <strong data-testid="shop-summary-total">{summary.total}</strong> prices are showing to
                drivers{view.visibility && view.visibility.showing === false ? " yet" : ""}.
                {summary.needs_confirmation > 0 && (
                  <>
                    {" "}
                    <strong data-testid="shop-summary-needing">{summary.needs_confirmation}</strong> need a
                    tap this week.
                  </>
                )}
              </p>
              {week && (
                <p className="mt-1.5 text-xs text-muted-foreground" data-testid="shop-week">
                  Last {week.days} days: we sent you {week.asked}{" "}
                  {week.asked === 1 ? "request" : "requests"}, you answered {week.answered}
                  {week.open > 0 ? `, ${week.open} still waiting` : ""}.
                </p>
              )}
              {view.visibility && view.visibility.showing === false && (
                <div className="mt-3 rounded-xl border border-dashed p-3 text-xs" data-testid="shop-visibility">
                  <p className="font-medium">Drivers can’t see these prices yet.</p>
                  <p className="mt-1 text-muted-foreground">
                    {view.visibility.reason} One confirmed price, how many installs a day you can take,
                    and your address are what make the listing live — nothing else is needed.
                  </p>
                </div>
              )}
              {view.visibility && view.visibility.showing && summary.live > 0 && (
                <p className="mt-1.5 text-xs text-muted-foreground" data-testid="shop-visibility">
                  {view.visibility.went_live_at
                    ? "Your prices are showing to drivers. This listing went live on the day you confirmed your first price."
                    : "Your prices are showing to drivers."}
                </p>
              )}
              {view.visibility && view.visibility.showing && summary.live === 0 && (
                <p className="mt-1.5 text-xs text-muted-foreground" data-testid="shop-visibility">
                  {summary.needs_confirmation > 0
                    ? "Nothing is showing to drivers right now, because no price has been confirmed this week. One tap below brings them back."
                    : "Nothing is showing to drivers right now."}
                </p>
              )}
              {view.bay_today && view.bay_today.capacity > 0 && (
                <p
                  className={`mt-2 inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium ${
                    view.bay_today.full
                      ? "border-amber-400 bg-amber-50 text-amber-950"
                      : "bg-[hsl(var(--t4t-surface-2))] text-foreground"
                  }`}
                  data-testid="shop-bay-today"
                >
                  <span>
                    Today&rsquo;s bay:{" "}
                    {view.bay_today.full
                      ? `Full (${view.bay_today.booked}/${view.bay_today.capacity} installs)`
                      : `${view.bay_today.booked} / ${view.bay_today.capacity} installs`}
                  </span>
                </p>
              )}
              {capacity && (
                <p className="mt-2 text-xs text-muted-foreground" data-testid="shop-capacity">
                  {capacity.used > capacity.limit ? (
                    <>
                      Your listing: {capacity.used} active prices ({capacity.limit} included in standard
                      listing — {capacity.packages.pair.used} pairs,{" "}
                      {capacity.packages.set_of_4.used} sets of 4). Pause older sets or reply to expand
                      your listing.
                    </>
                  ) : (
                    <>
                      Your listing: {capacity.used} of {capacity.limit} prices used
                      {" — "}
                      {capacity.packages.pair.used} of {capacity.packages.pair.cap} pairs,{" "}
                      {capacity.packages.set_of_4.used} of {capacity.packages.set_of_4.cap} sets of 4.
                    </>
                  )}
                </p>
              )}
              <div className="mt-3 flex items-center justify-between gap-3 rounded-xl border bg-[hsl(var(--t4t-surface-2))] px-3 py-2.5">
                <div>
                  <p className="text-xs font-semibold">Remind me when a price needs a tap</p>
                  <p className="text-[11px] text-muted-foreground">
                    At most once a week, only when something is about to lapse.
                  </p>
                </div>
                <button
                  type="button"
                  role="switch"
                  aria-checked={shop.nudge_opt_in ?? true}
                  aria-label="Remind me when a price needs a tap"
                  disabled={busyId === "quiet"}
                  onClick={toggleReminders}
                  data-testid="shop-reminders"
                  className="t4t-focus min-h-[40px] min-w-[60px] shrink-0 rounded-full border bg-card px-3 text-xs font-semibold disabled:opacity-60"
                >
                  {(shop.nudge_opt_in ?? true) ? "On" : "Off"}
                </button>
              </div>
            </section>

            {/* Show DetailsCard up top only if a blocking detail is missing; otherwise below offers */}
            {hasBlockingMissingDetail && (
              <DetailsCard
                token={token}
                profile={view.profile}
                onSaved={(message) => { setNotice(message); load(); }}
              />
            )}

            <UpcomingVisitsSection visits={view.upcoming_visits || []} />

            {pendingRequests.length > 0 && (
              <section className="mt-6" aria-labelledby="shop-pending-heading" data-testid="shop-pending-requests">
                <h2 id="shop-pending-heading" className="font-heading text-lg font-semibold">
                  Waiting for your yes or no ({pendingRequests.length})
                </h2>
                <p className="mt-1 text-xs text-muted-foreground">
                  Answer here so we can send the driver a confirmed price right away — no driver contact info is shown until it is booked.
                </p>
                <div className="mt-3 grid gap-3">
                  {pendingRequests.map((item) => (
                    <PendingRequestCard
                      key={item.id}
                      item={item}
                      busy={busyId === `req-${item.id}`}
                      onAnswer={answerPending}
                    />
                  ))}
                </div>
              </section>
            )}

            {retractableRequests.length > 0 && (
              <section className="mt-6 rounded-2xl border p-4" aria-label="Requests no longer available">
                <h2 className="font-heading text-lg font-semibold">No longer available? Tell us right away</h2>
                <p className="mt-1 text-xs text-muted-foreground">If a set sold or is no longer in stock, tell us immediately so the driver does not travel for it.</p>
                {retractableRequests.map((item) => (
                  <RetractionCard key={item.id} item={item} busy={busyId === `req-${item.id}`} onAnswer={answerPending} />
                ))}
              </section>
            )}

            {/* 4-SLOT RACK BOARD */}
            <FourSlotRackBoard
              offers={offers}
              capacity={capacity}
              onSelectEmptySlot={(packageType) => openAddForm(packageType)}
              onFocusOffer={focusOfferCard}
            />

            {/* PHOTO-FIRST MARKETPLACE COMPOSER */}
            <section className="mt-5" ref={addSectionRef}>
              <AddOfferForm
                token={token}
                capacity={capacity}
                terms={view.terms}
                localDemand={view.local_demand}
                prefill={addPrefill}
                onAdded={() => load(true)}
              />
            </section>

            {needing.length > 0 && (
              <section className="mt-6" aria-labelledby="shop-needing">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h2 id="shop-needing" className="font-heading text-lg font-semibold">Needs a tap this week</h2>
                  <button
                    type="button"
                    onClick={confirmAll}
                    disabled={busyId === "all"}
                    data-testid="shop-confirm-all"
                    className="t4t-btn-primary t4t-focus min-h-[44px] px-4 text-sm font-semibold disabled:opacity-60"
                  >
                    {busyId === "all" ? "Confirming…" : "These are still right — confirm all"}
                  </button>
                </div>
                <div className="mt-3 grid gap-3">
                  {needing.map((offer) => (
                    <OfferCard
                      key={offer.id}
                      offer={offer}
                      busy={busyId === offer.id}
                      terms={view.terms}
                      shopCity={shop.city}
                      onConfirm={(item, price) => act(item, confirmOffer, price)}
                      onPause={(item) => act(item, pauseOffer)}
                      onReload={reloadOffer}
                      onUpdateDraft={updateDraft}
                      onWithdrawDraft={withdrawDraft}
                      onUploadPhotos={uploadOfferPhotos}
                      onDeletePhoto={removeOfferPhoto}
                    />
                  ))}
                </div>
              </section>
            )}

            <section className="mt-6" aria-labelledby="shop-live">
              <h2 id="shop-live" className="font-heading text-lg font-semibold">Showing now</h2>
              {live.length === 0 ? (
                <p className="mt-2 text-sm text-muted-foreground" data-testid="shop-live-empty">
                  Nothing is showing to drivers right now.
                </p>
              ) : (
                <div className="mt-3 grid gap-3">
                  {live.map((offer) => (
                    <OfferCard
                      key={offer.id}
                      offer={offer}
                      busy={busyId === offer.id}
                      terms={view.terms}
                      shopCity={shop.city}
                      onConfirm={(item, price) => act(item, confirmOffer, price)}
                      onPause={(item) => act(item, pauseOffer)}
                      onReload={reloadOffer}
                      onUpdateDraft={updateDraft}
                      onWithdrawDraft={withdrawDraft}
                      onUploadPhotos={uploadOfferPhotos}
                      onDeletePhoto={removeOfferPhoto}
                    />
                  ))}
                </div>
              )}
            </section>

            {drafts.length > 0 && (
              <section className="mt-6" aria-labelledby="shop-drafts" data-testid="shop-drafts-section">
                <h2 id="shop-drafts" className="font-heading text-lg font-semibold">
                  Drafts awaiting desk check ({drafts.length})
                </h2>
                <p className="mt-1 text-xs text-muted-foreground">
                  Edit price, size, photos, or preview the blind driver card anytime while our desk checks it.
                </p>
                <div className="mt-3 grid gap-3">
                  {drafts.map((offer) => (
                    <OfferCard
                      key={offer.id}
                      offer={offer}
                      busy={busyId === offer.id}
                      terms={view.terms}
                      shopCity={shop.city}
                      onConfirm={(item, price) => act(item, confirmOffer, price)}
                      onPause={(item) => act(item, pauseOffer)}
                      onReload={reloadOffer}
                      onUpdateDraft={updateDraft}
                      onWithdrawDraft={withdrawDraft}
                      onUploadPhotos={uploadOfferPhotos}
                      onDeletePhoto={removeOfferPhoto}
                    />
                  ))}
                </div>
              </section>
            )}

            {paused.length > 0 && (
              <details
                className="mt-6 rounded-2xl border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] p-4"
                data-testid="shop-paused-drawer"
              >
                <summary className="t4t-focus cursor-pointer font-heading text-base font-semibold text-foreground">
                  Paused &amp; past offers ({paused.length})
                </summary>
                <p className="mt-1 text-xs text-muted-foreground">
                  Past or sold offers don&rsquo;t use a rack slot. Tap &ldquo;Reopen &amp; edit&rdquo; on any card to queue it again.
                </p>
                <div className="mt-3 grid gap-3">
                  {paused.map((offer) => (
                    <OfferCard
                      key={offer.id}
                      offer={offer}
                      busy={busyId === offer.id}
                      terms={view.terms}
                      shopCity={shop.city}
                      onConfirm={(item, price) => act(item, confirmOffer, price)}
                      onPause={(item) => act(item, pauseOffer)}
                      onReload={reloadOffer}
                      onUpdateDraft={updateDraft}
                      onWithdrawDraft={withdrawDraft}
                      onUploadPhotos={uploadOfferPhotos}
                      onDeletePhoto={removeOfferPhoto}
                    />
                  ))}
                </div>
              </details>
            )}

            {view.local_demand?.sizes?.length > 0 && (
              <section
                className="mt-6 rounded-2xl border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-wash-1))] p-4"
                aria-labelledby="shop-demand-heading"
                data-testid="shop-local-demand"
              >
                <p className="text-[11px] font-semibold uppercase tracking-[0.08em] text-[hsl(var(--t4t-cta))]">
                  Local driver feelers · last {view.local_demand.days} days
                </p>
                <h2 id="shop-demand-heading" className="mt-1 font-heading text-base font-semibold">
                  Sizes {view.local_demand.city || shop.city} drivers asked for with no local price up yet
                </h2>
                <p className="mt-1 text-xs leading-relaxed text-muted-foreground">
                  Real requests from drivers in your area. Tap any size sitting on your rack to load it into
                  the listing form.
                </p>
                <div className="mt-3 flex flex-wrap gap-2">
                  {view.local_demand.sizes.map((item) => (
                    <button
                      key={item.tire_size}
                      type="button"
                      onClick={() => prefillDemandSize(item.tire_size)}
                      className="t4t-focus inline-flex min-h-[40px] items-center gap-2 rounded-xl border border-[hsl(var(--t4t-hairline))] bg-card px-3 py-1.5 text-xs font-semibold hover:border-[hsl(var(--t4t-cta))]"
                      data-testid={`shop-demand-size-${item.tire_size.replace("/", "-")}`}
                    >
                      <span className="t4t-price">{item.tire_size}</span>
                      <span className="text-muted-foreground">
                        · {item.asked} {item.asked === 1 ? "driver" : "drivers"}
                      </span>
                    </button>
                  ))}
                </div>
              </section>
            )}

            {view.driver_link ? (
              <section
                className="mt-6 rounded-2xl border bg-[hsl(var(--t4t-wash-1))] p-4"
                data-testid="shop-driver-link-card"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="min-w-0 flex-1">
                    <p className="text-sm font-semibold text-foreground">
                      Your unlisted $0-fee flyer link
                    </p>
                    <p className="mt-1 text-xs leading-relaxed text-muted-foreground">
                      Share directly with your own customers on Facebook, Kijiji, Instagram, or your
                      website — anyone who comes through your link is always $0 referral fee. On the
                      Tires4Today marketplace, your shop name and address stay private until a visit is
                      booked with an Arrival Code.
                    </p>
                    <p
                      className="mt-2 break-all rounded-lg border bg-background px-3 py-2 font-mono text-xs text-foreground"
                      data-testid="shop-driver-link-url"
                    >
                      {view.driver_link}
                    </p>
                  </div>
                </div>
                <div className="mt-3 flex flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={() => {
                      if (navigator?.clipboard?.writeText) {
                        navigator.clipboard.writeText(view.driver_link).catch(() => {});
                      }
                      setNotice("Copied your free customer link.");
                    }}
                    className="t4t-focus inline-flex min-h-[44px] items-center justify-center gap-1.5 rounded-xl border bg-card px-4 text-sm font-semibold"
                    data-testid="shop-driver-link-copy"
                  >
                    <Copy className="h-4 w-4 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                    Copy link
                  </button>
                  <button
                    type="button"
                    onClick={copySharePost}
                    className="t4t-focus inline-flex min-h-[44px] items-center justify-center gap-1.5 rounded-xl border border-[hsl(var(--t4t-cta))]/40 bg-card px-4 text-sm font-semibold text-[hsl(var(--t4t-cta))]"
                    data-testid="shop-share-post-copy"
                  >
                    <Share2 className="h-4 w-4" aria-hidden="true" />
                    Copy Facebook / Kijiji post
                  </button>
                </div>
                {view.terms && (
                  <p className="mt-3 text-xs text-muted-foreground" data-testid="shop-terms-line">
                    Tires4Today referrals: {formatPrice(view.terms.fee_set_cents)} per set of four ·{" "}
                    {formatPrice(view.terms.fee_pair_cents)} per pair — $0 listing fee, $0 monthly fee,{" "}
                    {view.terms.founding_partner
                      ? `first ${view.terms.founding_free_installs ?? 2} completed installs free (founding partner), `
                      : ""}
                    only owed when a driver actually turns up.
                  </p>
                )}
              </section>
            ) : view.shop?.city_public === false ? (
              <section
                className="mt-6 rounded-2xl border border-dashed bg-card p-4 text-xs leading-relaxed text-muted-foreground"
                data-testid="shop-driver-link-pending"
              >
                <p className="font-semibold text-foreground">Your free customer link unlocks at city launch</p>
                <p className="mt-1">
                  {shop.city} isn’t public to drivers yet. You can add rack photos and confirm prices
                  now so you’re ready the moment local drivers open.
                </p>
              </section>
            ) : null}

            {!hasBlockingMissingDetail && (
              <DetailsCard
                token={token}
                profile={view.profile}
                onSaved={(message) => { setNotice(message); load(); }}
              />
            )}

            <p className="mt-6 flex items-start gap-2 text-xs leading-relaxed text-muted-foreground">
              <Lock className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
              <span>
                This link is private to your shop: anyone who has it can see and update these prices. If
                it was shared by mistake, ask us for a new one and the old link stops working.{" "}
                <Link to={carry("/terms#shops")} className="t4t-focus underline" data-testid="shop-page-terms-link">
                  Partner terms
                </Link>
                {" · "}
                <Link to="/contact" className="t4t-focus underline" data-testid="shop-page-contact-link">
                  Contact desk
                </Link>
              </span>
            </p>
          </>
        )}
      </main>

      {!loading && view && (needing.length > 0 || !capacity?.full) && (
        <div
          className="fixed inset-x-0 bottom-0 z-20 border-t bg-background/95 px-4 py-3 backdrop-blur sm:hidden"
          data-testid="shop-mobile-bar"
        >
          <div className="mx-auto flex max-w-2xl items-center justify-between gap-3">
            {needing.length > 0 ? (
              <button
                type="button"
                onClick={confirmAll}
                disabled={busyId === "all"}
                className="t4t-btn-primary t4t-focus min-h-12 w-full text-sm font-semibold disabled:opacity-60"
              >
                {busyId === "all"
                  ? "Confirming…"
                  : `Confirm all ${needing.length} for this week`}
              </button>
            ) : (
              <>
                <span className="text-xs font-medium text-muted-foreground">
                  <strong className="text-foreground">{live.length}</strong> showing daily
                </span>
                <button
                  type="button"
                  onClick={() => openAddForm()}
                  className="t4t-btn-primary t4t-focus min-h-12 flex-1 text-sm font-semibold"
                >
                  <Plus className="h-4 w-4" aria-hidden="true" />
                  Post pair or set
                </button>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
