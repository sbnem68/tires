import { useEffect, useRef, useState } from "react";
import { Camera, CheckCircle2, ImagePlus, Loader2, Plus, RotateCcw, Sparkles, X } from "lucide-react";
import { OfferCard as DriverCard } from "@/components/site/OffersResults";
import { formatPrice } from "@/lib/offers";
import {
  addOffer, deleteOfferPhoto, photoSrc, saveProfile, shopProblem, uploadOfferPhoto,
} from "@/lib/shopApi";
import { guessBrandTier, normalizeSize, priceToCents, shrinkPhoto } from "@/lib/shopPhotos";

/**
 * The shop's listing as a template of slots, not a blank form (AG-0115).
 *
 * A shop's listing is four prices - two pairs and two sets of four (`intake.SLOTS_PER_PACKAGE`, more
 * when the desk raises `offer_slot_limit`). The page used to show the prices a shop already had and
 * one "Add a size you stock" button with eight fields behind it. Counter staff on a phone did not
 * know what a listing was meant to look like, so most stopped at one price.
 *
 * Now the page opens on the slots themselves, already labelled, and an empty slot asks for four
 * things: size, brand, new or used, and the all-in price. Everything else has a default the shop can
 * see in the driver preview under the form (winter tires; the brand tier its brand implies), and the
 * preview is the real driver card (`OffersResults.OfferCard`), so what the shop checks is exactly
 * what a driver will read.
 *
 * Photos come from the shop's own phone: "Take photos" opens the camera. They are shrunk in the
 * browser and re-encoded by the server, which strips EXIF and GPS. A slot can be saved without
 * pictures - nothing is blocked - but it says "add photos to stand out" until it has 3.
 *
 * Nothing here publishes a price beyond the rules in `intake.py`: the first price goes live, later
 * ones wait for the desk, and a big change on a live price waits for a person.
 */

const STATE_STYLES = {
  live: "border-[hsl(var(--t4t-cta))]/40 bg-[hsl(var(--t4t-wash-1))]",
  expiring: "border-amber-400/60 bg-amber-50",
  unconfirmed: "border-amber-400/60 bg-amber-50",
  draft: "border-dashed bg-muted",
  paused: "bg-muted/60",
  expired: "bg-muted/60",
};

const PACKAGE_COPY = {
  pair: { heading: "Pairs", label: "Pair", tires: 2, example: "$420" },
  set_of_4: { heading: "Sets of 4", label: "Set of 4", tires: 4, example: "$880" },
};

const TIRE_TYPES = [
  { value: "winter", label: "Winter" },
  { value: "all_season", label: "All-season" },
  { value: "summer", label: "Summer" },
];

// Placeholders are examples, never values: a lighter grey keeps "205/55R16" from reading as a size
// already entered, and stops a prefilled-looking "$390" from looking like a price on the price
// (AG-0124).
const INPUT = "t4t-focus min-h-12 w-full rounded-xl border bg-background px-3 text-base placeholder:text-muted-foreground/60";
const BTN_SECONDARY = "t4t-focus inline-flex min-h-[48px] items-center justify-center gap-2 rounded-xl border bg-card px-4 text-sm font-semibold";

/**
 * The driver's card for a slot, built from what the shop typed, so the preview is never a guess.
 *
 * A preview carries only the confirmation date the price really has. An empty slot has none, so the
 * card's trust line is absent and `DriverPreview` says why underneath, instead of stamping "Confirmed
 * by the shop today" on a price nobody has confirmed yet (AG-0119).
 */
export function previewOffer({ packageType, size, brand, brandTier, condition, cents, shop, photos = [], confirmedAt = null, state = null }) {
  const tires = PACKAGE_COPY[packageType]?.tires || 4;
  // Only a price drivers can actually see may show a confirmation date. The date itself can be real
  // while the state is not - a price waiting for the desk, or one taken down, still carries the
  // stamp of when it was written - so the state decides, not the timestamp (AG-0124).
  const carriesDate = state === "live" || state === "expiring";
  return {
    id: "preview",
    package_type: packageType,
    package_label: PACKAGE_COPY[packageType]?.label || "Set of 4",
    tire_size: size,
    brand,
    brand_tier: brandTier,
    condition,
    price_all_in_cents: cents,
    includes: [`${tires} tires`, "Mounting", "Balancing", "Disposal", "Taxes"],
    // The public API sends the area and an opaque key, never the name, so the preview is built the
    // same way. `shop_name` is kept only because a shop's own desk screens read the object.
    shop_name: shop?.name || "Your shop",
    shop_area: shop?.subarea || shop?.city || "",
    shop_key: "preview",
    city_name: shop?.city || "",
    preview: true,
    freshness: carriesDate && confirmedAt ? { confirmed_at: confirmedAt } : {},
    photos,
  };
}

/** Why the card has no trust line, in the words of the state the price is actually in. */
const noDateLine = (state) => {
  if (state === "paused") return "This price is off the site, so drivers see nothing from it.";
  if (state === "draft") return "Drivers do not see this price until we publish it.";
  if (state === "unconfirmed") return "This price is not showing this week, so no driver sees it until it is confirmed.";
  return "A driver’s card carries the date the shop last confirmed the price. This price has no date yet, so drivers do not see it until it is saved and confirmed.";
};

function DriverPreview({ offer, testId, state = null }) {
  const dated = Boolean(offer?.freshness?.confirmed_at);
  return (
    <div className="mt-3" data-testid={testId}>
      <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-muted-foreground">
        What a driver sees
      </p>
      {/* Said out loud, because a shop that reads its own preview expects to find its name in it. */}
      <p className="mb-2 text-xs leading-relaxed text-muted-foreground" data-testid={`${testId}-area-note`}>
        Drivers see your area, not your shop’s name, until they accept a price and a time. That is
        when we introduce you.
      </p>
      <div className="pointer-events-none select-none" aria-hidden="true">
        <DriverCard offer={offer} index={0} />
      </div>
      {offer?.preview && !dated && (
        <p className="mt-2 text-xs text-muted-foreground" data-testid={`${testId}-no-date`}>
          {noDateLine(state)}
        </p>
      )}
    </div>
  );
}

/** "Take photos" opens the camera; "choose from your phone" picks several at once from the gallery. */
function PhotoPickers({ onFiles, disabled, testId }) {
  const cameraRef = useRef(null);
  const galleryRef = useRef(null);
  const pick = (event) => {
    const files = Array.from(event.target.files || []);
    event.target.value = "";
    if (files.length) onFiles(files);
  };
  return (
    <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
      <button
        type="button"
        onClick={() => cameraRef.current?.click()}
        disabled={disabled}
        className={`${BTN_SECONDARY} disabled:opacity-60`}
        data-testid={`${testId}-camera`}
      >
        <Camera className="h-4 w-4" aria-hidden="true" />
        Take photos
      </button>
      <button
        type="button"
        onClick={() => galleryRef.current?.click()}
        disabled={disabled}
        className="t4t-focus inline-flex min-h-[44px] items-center justify-center gap-2 rounded-xl px-3 text-sm font-medium text-[hsl(var(--t4t-cta))] disabled:opacity-60"
        data-testid={`${testId}-gallery`}
      >
        <ImagePlus className="h-4 w-4" aria-hidden="true" />
        or choose from your phone
      </button>
      <input ref={cameraRef} type="file" accept="image/*" capture="environment" className="hidden" onChange={pick} data-testid={`${testId}-camera-input`} />
      <input ref={galleryRef} type="file" accept="image/*" multiple className="hidden" onChange={pick} data-testid={`${testId}-gallery-input`} />
    </div>
  );
}

/**
 * What the shop is told about its pictures, in the state the price is actually in (AG-0119).
 *
 * Only a price drivers can see may promise drivers. A draft says "once this price shows"; a
 * taken-down price says nothing about drivers at all, because there are none to speak of.
 */
function photoLine(count, rules, state) {
  const min = rules?.minimum ?? 3;
  const photos = count === 1 ? "photo" : "photos";
  if (state === "paused") {
    return count === 0 ? "No photos yet." : `${count} ${photos}.`;
  }
  if (state === "draft") {
    return count === 0
      ? `No photos yet. Add ${min} or more, and drivers see them once this price shows.`
      : `${count} of ${min} photos. Drivers see them once this price shows.`;
  }
  if (count === 0) return `No photos yet. Add ${min} or more to stand out: tread, sidewall and the size stamp.`;
  if (count < min) return `${count} of ${min} photos. Add ${min - count} more to stand out.`;
  return `${count} photos. Drivers see these on your price.`;
}

/** Uploads one picture at a time, so a dropped connection loses one picture, not the set. */
async function uploadAll(token, offerId, files, onProgress) {
  let done = 0;
  const problems = [];
  for (const file of files) {
    onProgress?.(done + 1, files.length);
    try {
      const blob = await shrinkPhoto(file);
      await uploadOfferPhoto(token, offerId, blob, (file.name || "photo").replace(/\.[^.]+$/, "") + ".jpg");
      done += 1;
    } catch (error) {
      problems.push(shopProblem(error));
    }
  }
  return { done, problems };
}

// --------------------------------------------------------------------------- a filled slot

function FilledSlot({ token, offer, photos, rules, shop, busy, onConfirm, onPause, onRestore, onChanged }) {
  const [price, setPrice] = useState("");
  const [showPrice, setShowPrice] = useState(false);
  const [showPreview, setShowPreview] = useState(false);
  const [uploading, setUploading] = useState("");
  const [photoProblem, setPhotoProblem] = useState("");
  const [result, setResult] = useState("");
  const [resultProblem, setResultProblem] = useState("");
  const needsTap = offer.needs_confirmation;
  // A draft waits for a person and a taken-down price is out of the list: neither can be confirmed
  // from here, and the backend never republishes a paused price, so offering the button would be a
  // control that visibly does nothing (AG-0119).
  const canConfirm = offer.state !== "draft" && offer.state !== "paused";
  // Both of those can still be wrong, though. A draft's typo is corrected here and goes back to the
  // desk; a taken-down price can be put back. Neither action publishes more than the price already
  // earned (AG-0124).
  const canEdit = canConfirm || offer.state === "draft";
  const canPause = canConfirm || offer.state === "draft";
  const canRestore = offer.state === "paused";
  const max = rules?.maximum ?? 11;
  const list = photos || [];

  /** One place for what an action said, shown beside the price it is about rather than at the top,
   *  and one place that closes the change panel when the change landed (AG-0124). */
  const run = async (fn) => {
    setResult("");
    setResultProblem("");
    try {
      const message = await fn();
      setResult(message);
      setPrice("");
      setShowPrice(false);
    } catch (error) {
      setResultProblem(shopProblem(error));
    }
  };

  const addPhotos = async (files) => {
    setPhotoProblem("");
    const room = Math.max(0, max - list.length);
    const chosen = files.slice(0, room);
    if (chosen.length === 0) {
      setPhotoProblem(`This price already has ${max} photos, which is the most a driver will scroll.`);
      return;
    }
    const { done, problems } = await uploadAll(token, offer.id, chosen, (n, total) => setUploading(`Sending photo ${n} of ${total}…`));
    setUploading("");
    if (problems.length) setPhotoProblem(problems[0]);
    if (done) onChanged?.(`${done} ${done === 1 ? "photo" : "photos"} added to your ${offer.package_label.toLowerCase()}.`);
  };

  const removePhoto = async (photo) => {
    setPhotoProblem("");
    try {
      await deleteOfferPhoto(token, offer.id, photo.id);
      onChanged?.("Photo removed.");
    } catch (error) {
      setPhotoProblem(shopProblem(error));
    }
  };

  return (
    <article
      className={`rounded-2xl border p-4 ${STATE_STYLES[offer.state] || "bg-card"}`}
      data-testid={`shop-offer-${offer.id}`}
      data-state={offer.state}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="font-semibold" data-testid={`shop-offer-title-${offer.id}`}>
            {offer.package_label} · {offer.tire_size || "size on request"}
          </p>
          <p className="text-sm text-muted-foreground">
            {offer.brand} · {offer.condition === "used" ? "used" : "new"}
            {offer.tire_type && offer.tire_type !== "unknown" ? ` · ${offer.tire_type.replace(/_/g, " ")}` : ""}
          </p>
        </div>
        <p className="shrink-0 text-right font-semibold tabular-nums" data-testid={`shop-offer-price-${offer.id}`}>
          {formatPrice(offer.price_all_in_cents)}
          <span className="block text-xs font-normal text-muted-foreground">all in</span>
        </p>
      </div>

      <p className="mt-2 text-sm font-medium" data-testid={`shop-offer-state-${offer.id}`}>
        {offer.state_label}
      </p>

      <div className="mt-3 grid gap-2 sm:flex sm:flex-row">
        {/* A draft cannot be confirmed, but a price typed into its panel still needs a control that
            sends the correction back to the desk (AG-0124). */}
        {(canConfirm || (offer.state === "draft" && Boolean(price))) && (
          <button
            type="button"
            onClick={() => run(() => onConfirm(offer, price))}
            disabled={busy}
            className={`t4t-focus inline-flex min-h-[48px] items-center justify-center gap-2 rounded-xl px-4 text-sm font-semibold disabled:opacity-60 ${
              needsTap || price ? "t4t-btn-primary" : "border bg-card"
            }`}
            data-testid={`shop-offer-confirm-${offer.id}`}
          >
            {busy ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" /> : <CheckCircle2 className="h-4 w-4" aria-hidden="true" />}
            {price ? "Send new price" : "Still this price"}
          </button>
        )}
        {canEdit && (
          <button
            type="button"
            onClick={() => setShowPrice((current) => !current)}
            className="t4t-focus inline-flex min-h-[48px] items-center justify-center rounded-xl border bg-card px-4 text-sm font-medium"
            data-testid={`shop-offer-change-${offer.id}`}
          >
            {showPrice ? "Cancel" : "Change price"}
          </button>
        )}
        {canPause && (
          <button
            type="button"
            onClick={() => run(() => onPause(offer))}
            disabled={busy}
            className="t4t-focus inline-flex min-h-[48px] items-center justify-center rounded-xl border bg-card px-4 text-sm font-medium text-muted-foreground disabled:opacity-60"
            data-testid={`shop-offer-pause-${offer.id}`}
          >
            We don’t have this
          </button>
        )}
        {canRestore && (
          <button
            type="button"
            onClick={() => run(() => onRestore(offer))}
            disabled={busy}
            className="t4t-focus inline-flex min-h-[48px] items-center justify-center gap-2 rounded-xl border bg-card px-4 text-sm font-semibold disabled:opacity-60"
            data-testid={`shop-offer-restore-${offer.id}`}
          >
            {busy ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" /> : <RotateCcw className="h-4 w-4" aria-hidden="true" />}
            Put it back
          </button>
        )}
      </div>

      {(result || resultProblem) && (
        <p
          role={resultProblem ? "alert" : "status"}
          className={`mt-2 rounded-xl border p-2 text-sm font-medium ${resultProblem ? "border-red-200 bg-red-50 text-red-700" : "bg-card"}`}
          data-testid={`shop-offer-result-${offer.id}`}
        >
          {resultProblem || result}
        </p>
      )}

      {showPrice && canEdit && (
        <div className="mt-3">
          <label htmlFor={`price-${offer.id}`} className="mb-1 block text-xs font-semibold">
            New all-in price for this {offer.package_label.toLowerCase()} (fitted, taxes included)
          </label>
          <input
            id={`price-${offer.id}`}
            inputMode="decimal"
            value={price}
            onChange={(event) => setPrice(event.target.value)}
            placeholder={PACKAGE_COPY[offer.package_type]?.example || "$420"}
            className={INPUT}
            data-testid={`shop-offer-price-input-${offer.id}`}
          />
          <p className="mt-1 text-xs text-muted-foreground">
            {offer.state === "draft"
              ? "This one has not been published yet. A correction goes back to us to check before it shows."
              : "Most changes go up straight away. One big enough to look like a misplaced decimal waits for a person to check it first."}
          </p>
        </div>
      )}

      <div className="mt-4 border-t pt-3" data-testid={`shop-offer-photos-${offer.id}`}>
        {list.length > 0 && (
          <ul className="mb-2 flex gap-2 overflow-x-auto pb-1">
            {list.map((photo, index) => (
              <li key={photo.id} className="relative shrink-0">
                <img
                  src={photoSrc(photo.url)}
                  alt={`${offer.brand} ${offer.package_label}, picture ${index + 1}`}
                  className="h-20 w-20 rounded-lg border object-cover"
                  loading="lazy"
                />
                {offer.state !== "paused" && (
                  // 44px, the same tap target as the rest of the page: a thumb on a phone at a
                  // counter is not a mouse (AG-0120). The visible chip is smaller than the target,
                  // so the badge marks the corner instead of covering a quarter of the picture
                  // (AG-0124).
                  <button
                    type="button"
                    onClick={() => removePhoto(photo)}
                    className="t4t-focus absolute -right-1 -top-1 flex h-11 w-11 items-center justify-center rounded-full"
                    aria-label={`Remove picture ${index + 1}`}
                    data-testid={`shop-offer-photo-remove-${photo.id}`}
                  >
                    <span className="flex h-6 w-6 items-center justify-center rounded-full border bg-card shadow-sm">
                      <X className="h-3.5 w-3.5" aria-hidden="true" />
                    </span>
                  </button>
                )}
              </li>
            ))}
          </ul>
        )}
        <p className="mb-2 text-xs text-muted-foreground" data-testid={`shop-offer-photo-line-${offer.id}`}>
          {uploading || photoLine(list.length, rules, offer.state)}
        </p>
        {offer.state !== "paused" && (
          <PhotoPickers onFiles={addPhotos} disabled={Boolean(uploading)} testId={`shop-offer-photo-${offer.id}`} />
        )}
        {photoProblem && (
          <p className="mt-2 text-sm font-medium text-red-600" role="alert">{photoProblem}</p>
        )}
      </div>

      <button
        type="button"
        onClick={() => setShowPreview((current) => !current)}
        className="t4t-focus mt-3 min-h-[44px] text-sm font-medium text-[hsl(var(--t4t-cta))]"
        data-testid={`shop-offer-preview-toggle-${offer.id}`}
      >
        {showPreview ? "Hide the driver’s view" : "See it as a driver does"}
      </button>
      {showPreview && (
        <DriverPreview
          testId={`shop-offer-preview-${offer.id}`}
          state={offer.state}
          offer={previewOffer({
            packageType: offer.package_type, size: offer.tire_size, brand: offer.brand,
            brandTier: offer.brand_tier, condition: offer.condition, cents: offer.price_all_in_cents,
            shop, photos: list, confirmedAt: offer.confirmed_at, state: offer.state,
          })}
        />
      )}
    </article>
  );
}

// --------------------------------------------------------------------------- an empty slot

const blankForm = (prefill = {}) => ({
  tire_size: prefill.tire_size || "",
  brand: "",
  condition: "new",
  price_all_in: "",
  tire_type: "winter",
  brand_tier: "",
});

function EmptySlot({ token, packageType, number, open, prefill, onOpen, onClose, shop, profile, wellKnown, rules, onSaved }) {
  const [form, setForm] = useState(() => blankForm(prefill));
  const [files, setFiles] = useState([]);
  const [busy, setBusy] = useState("");
  const [problem, setProblem] = useState("");
  const ref = useRef(null);
  const copy = PACKAGE_COPY[packageType];
  const testId = `shop-slot-${packageType}-${number}`;

  useEffect(() => {
    if (!open) return;
    setForm(blankForm(prefill));
    setProblem("");
    ref.current?.scrollIntoView?.({ behavior: "smooth", block: "start" });
  }, [open, prefill]);

  // Any edit is an attempt to fix what the message complained about, so the message goes as soon as
  // the shop starts typing. It comes back on the next save if it is still true (AG-0120).
  const set = (field, value) => {
    setForm((current) => ({ ...current, [field]: value }));
    setProblem("");
  };
  const size = normalizeSize(form.tire_size);
  const cents = priceToCents(form.price_all_in);
  const tier = form.brand_tier || guessBrandTier(form.brand, wellKnown);
  const ready = Boolean(size && form.brand.trim() && cents);
  const usedNeedsFlag = form.condition === "used" && profile && !profile.sells_used_tires;

  const submit = async (event) => {
    event.preventDefault();
    setProblem("");
    if (!form.tire_size.trim()) { setProblem("Add the tire size. It is on the sidewall, like 205/55R16."); return; }
    if (!size) { setProblem("That tire size does not look right. It is on the sidewall, like 205/55R16."); return; }
    if (!form.brand.trim()) { setProblem("Add the brand, like Michelin or Nokian."); return; }
    if (!cents) { setProblem("Add the all-in price: tires, fitting, balancing, disposal and taxes."); return; }
    setBusy("Saving…");
    try {
      // A shop listing a used set is a shop that sells used tires; the page says so before saving.
      if (usedNeedsFlag) await saveProfile(token, { sells_used_tires: true });
      const result = await addOffer(token, {
        package_type: packageType, tire_size: size, brand: form.brand.trim(), condition: form.condition,
        price_all_in: form.price_all_in, tire_type: form.tire_type, brand_tier: tier,
      });
      let message = result.message || "Saved.";
      if (files.length && result.offer?.id) {
        const { done, problems } = await uploadAll(token, result.offer.id, files.slice(0, rules?.maximum ?? 11),
          (n, total) => setBusy(`Sending photo ${n} of ${total}…`));
        if (done) message += ` ${done} ${done === 1 ? "photo" : "photos"} added.`;
        if (problems.length) message += ` ${problems.length} could not be sent: ${problems[0]}`;
      }
      setFiles([]);
      onSaved(message);
    } catch (error) {
      setProblem(shopProblem(error));
    } finally {
      setBusy("");
    }
  };

  if (!open) {
    return (
      <button
        type="button"
        onClick={onOpen}
        className="t4t-focus flex min-h-[72px] w-full items-center justify-between gap-3 rounded-2xl border border-dashed bg-card p-4 text-left"
        data-testid={`${testId}-open`}
      >
        <span>
          <span className="block font-semibold">{copy.label} · slot {number}</span>
          <span className="block text-sm text-muted-foreground">Empty. Add a {copy.label.toLowerCase()} you can fit this week.</span>
        </span>
        <span className="inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-[hsl(var(--t4t-cta))] text-white">
          <Plus className="h-5 w-5" aria-hidden="true" />
        </span>
      </button>
    );
  }

  return (
    <form ref={ref} onSubmit={submit} className="rounded-2xl border bg-card p-4" data-testid={`${testId}-form`}>
      <div className="flex items-start justify-between gap-3">
        <h3 className="font-heading text-lg font-semibold">{copy.label} · slot {number}</h3>
        <button type="button" onClick={onClose} className="t4t-focus min-h-[44px] rounded-xl px-3 text-sm font-medium text-muted-foreground" data-testid={`${testId}-close`}>
          Close
        </button>
      </div>

      <div className="mt-3 rounded-xl bg-[hsl(var(--t4t-surface-2))] p-3">
        <p className="text-sm font-medium">1. Photos of the set</p>
        <p className="mt-0.5 text-xs text-muted-foreground">Tread, sidewall and the size stamp. Optional, but priced sets with photos stand out.</p>
        <div className="mt-2">
          <PhotoPickers onFiles={(picked) => setFiles((current) => [...current, ...picked].slice(0, rules?.maximum ?? 11))} disabled={Boolean(busy)} testId={testId} />
        </div>
        {files.length > 0 && (
          <p className="mt-2 text-xs font-medium" data-testid={`${testId}-photo-count`}>
            {files.length} {files.length === 1 ? "photo" : "photos"} ready to send with this price
            {files.length < (rules?.minimum ?? 3) ? `. ${(rules?.minimum ?? 3) - files.length} more to stand out.` : "."}
            {" "}
            <button type="button" onClick={() => setFiles([])} className="t4t-focus underline">Clear</button>
          </p>
        )}
      </div>

      <p className="mt-4 text-sm font-medium">2. The four details</p>
      <div className="mt-2 grid gap-3 sm:grid-cols-2">
        <label className="block text-xs font-semibold">
          Tire size
          <input value={form.tire_size} onChange={(event) => set("tire_size", event.target.value)} placeholder="205/55R16" autoCapitalize="characters" className={`${INPUT} mt-1`} data-testid={`${testId}-size`} />
        </label>
        <label className="block text-xs font-semibold">
          Brand
          <input value={form.brand} onChange={(event) => set("brand", event.target.value)} placeholder="Michelin" className={`${INPUT} mt-1`} data-testid={`${testId}-brand`} />
        </label>
        <fieldset className="block">
          <legend className="text-xs font-semibold">New or used</legend>
          <div className="mt-1 grid grid-cols-2 gap-2">
            {["new", "used"].map((value) => (
              <button
                key={value}
                type="button"
                onClick={() => set("condition", value)}
                aria-pressed={form.condition === value}
                className={`t4t-focus min-h-12 rounded-xl border text-base font-medium ${form.condition === value ? "border-[hsl(var(--t4t-cta))] bg-[hsl(var(--t4t-wash-1))]" : "bg-background"}`}
                data-testid={`${testId}-condition-${value}`}
              >
                {value === "new" ? "New" : "Used"}
              </button>
            ))}
          </div>
        </fieldset>
        <label className="block text-xs font-semibold">
          All-in price for {copy.tires} tires
          <input value={form.price_all_in} onChange={(event) => set("price_all_in", event.target.value)} inputMode="decimal" placeholder={copy.example} className={`${INPUT} mt-1`} data-testid={`${testId}-price`} />
        </label>
      </div>
      {/* The message sits with the four details it is about, not at the bottom of a form that is
          400px longer on a phone: the shop should not have to hunt for why the save did not work
          (AG-0124). It still clears on the first keystroke, like every other message here. */}
      {problem && (
        <p className="mt-2 text-sm font-medium text-red-600" role="alert" data-testid={`${testId}-problem`}>
          {problem}
        </p>
      )}
      {usedNeedsFlag && (
        <p className="mt-2 text-xs text-muted-foreground" data-testid={`${testId}-used-note`}>
          Saving a used set also marks your shop as one that sells used tires.
        </p>
      )}
      <p className="mt-2 text-xs text-muted-foreground">
        All-in means tires, mounting, balancing, disposal and taxes: the one number a driver sees.
      </p>

      <details className="mt-3 rounded-xl border p-3">
        <summary className="t4t-focus cursor-pointer text-sm font-medium">
          Tire type: {TIRE_TYPES.find((t) => t.value === form.tire_type)?.label} · {tier === "well_known" ? "well-known brand" : "value brand"}
        </summary>
        <div className="mt-3 grid gap-3 sm:grid-cols-2">
          <label className="block text-xs font-semibold">
            Tire type
            <select value={form.tire_type} onChange={(event) => set("tire_type", event.target.value)} className={`${INPUT} mt-1`} data-testid={`${testId}-type`}>
              {TIRE_TYPES.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
            </select>
          </label>
          <label className="block text-xs font-semibold">
            Brand type
            <select value={tier} onChange={(event) => set("brand_tier", event.target.value)} className={`${INPUT} mt-1`} data-testid={`${testId}-tier`}>
              <option value="well_known">Well-known brand</option>
              <option value="semi_known">Value brand</option>
            </select>
          </label>
        </div>
      </details>

      {ready ? (
        <DriverPreview
          testId={`${testId}-preview`}
          offer={previewOffer({
            packageType, size, brand: form.brand.trim(), brandTier: tier, condition: form.condition, cents, shop,
          })}
        />
      ) : (
        <p className="mt-3 rounded-xl border border-dashed p-3 text-xs text-muted-foreground" data-testid={`${testId}-preview-empty`}>
          Fill in the size, brand and price to see the card exactly as a driver will.
        </p>
      )}

      <button type="submit" disabled={Boolean(busy)} className="t4t-btn-primary t4t-focus mt-4 w-full disabled:opacity-60" data-testid={`${testId}-save`}>
        {busy || "Save this price"}
      </button>
    </form>
  );
}

// --------------------------------------------------------------------------- the whole listing

/** Which offers hold a slot, in the order a shop wants to act on them: the ones needing a tap first. */
const holding = (offers, packageType) => offers
  .filter((offer) => offer.package_type === packageType && offer.state !== "paused")
  .sort((a, b) => Number(b.needs_confirmation) - Number(a.needs_confirmation));

export default function ShopSlots({
  token, view, busyId, onConfirm, onPause, onRestore, onReload, onNotice, openSlot, setOpenSlot,
}) {
  const offers = view.offers || [];
  const capacity = view.capacity;
  const cap = capacity?.per_package_cap ?? 2;
  const photos = view.photos || {};
  const rules = view.photo_rules;
  const taken = offers.filter((offer) => offer.state === "paused");

  return (
    <section className="mt-6" aria-labelledby="shop-slots-heading" data-testid="shop-slots">
      <h2 id="shop-slots-heading" className="font-heading text-xl font-semibold">
        Your {capacity?.limit ?? 4} prices
      </h2>
      <p className="mt-1 text-sm text-muted-foreground">
        {cap} {cap === 1 ? "pair" : "pairs"} and {cap} {cap === 1 ? "set" : "sets"} of 4. Each one is a card a driver in {view.shop?.city || "your city"} can ask about.
      </p>
      <p className="mt-3 flex items-start gap-2 rounded-xl border border-dashed p-3 text-xs text-muted-foreground" data-testid="shop-ai-soon">
        <Sparkles className="mt-0.5 h-4 w-4 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
        <span><strong className="font-semibold text-foreground">Coming soon:</strong> we read the size and brand from your photos for you. For now, type the four details in.</span>
      </p>

      {["pair", "set_of_4"].map((packageType) => {
        const filled = holding(offers, packageType);
        const empties = Math.max(0, cap - filled.length);
        return (
          <div key={packageType} className="mt-5" data-testid={`shop-slots-${packageType}`}>
            <h3 className="text-sm font-semibold uppercase tracking-wide text-muted-foreground">
              {PACKAGE_COPY[packageType].heading} · {Math.min(filled.length, cap)} of {cap} filled
            </h3>
            <div className="mt-2 grid gap-3">
              {filled.map((offer) => (
                <FilledSlot
                  key={offer.id}
                  token={token}
                  offer={offer}
                  photos={photos[offer.id]}
                  rules={rules}
                  shop={view.shop}
                  busy={busyId === offer.id}
                  onConfirm={onConfirm}
                  onPause={onPause}
                  onRestore={onRestore}
                  onChanged={(message) => { onNotice(message); onReload(); }}
                />
              ))}
              {Array.from({ length: empties }, (_, index) => {
                const number = filled.length + index + 1;
                const isOpen = openSlot?.packageType === packageType && openSlot?.number === number;
                return (
                  <EmptySlot
                    key={`${packageType}-${number}`}
                    token={token}
                    packageType={packageType}
                    number={number}
                    open={isOpen}
                    prefill={isOpen ? openSlot.prefill : undefined}
                    onOpen={() => setOpenSlot({ packageType, number, prefill: {} })}
                    onClose={() => setOpenSlot(null)}
                    shop={view.shop}
                    profile={view.profile}
                    wellKnown={view.well_known_brands || []}
                    rules={rules}
                    onSaved={(message) => { setOpenSlot(null); onNotice(message); onReload(); }}
                  />
                );
              })}
            </div>
          </div>
        );
      })}

      {capacity?.full && (
        <p className="mt-4 rounded-2xl border border-dashed bg-muted/40 p-4 text-sm" data-testid="shop-add-full">
          {capacity.upsell}
        </p>
      )}

      {taken.length > 0 && (
        <div className="mt-6" data-testid="shop-taken-down">
          <h3 className="text-sm font-semibold uppercase tracking-wide text-muted-foreground">Taken down</h3>
          <div className="mt-2 grid gap-3">
            {taken.map((offer) => (
              <FilledSlot
                key={offer.id}
                token={token}
                offer={offer}
                photos={photos[offer.id]}
                rules={rules}
                shop={view.shop}
                busy={busyId === offer.id}
                onConfirm={onConfirm}
                onPause={onPause}
                onRestore={onRestore}
                onChanged={(message) => { onNotice(message); onReload(); }}
              />
            ))}
          </div>
        </div>
      )}
    </section>
  );
}

/** The first empty slot for a package, so "Add it" on a demand line can open the right form. */
export function firstEmptySlot(view, packageType) {
  const cap = view?.capacity?.per_package_cap ?? 2;
  const filled = holding(view?.offers || [], packageType).length;
  return filled < cap ? filled + 1 : null;
}
