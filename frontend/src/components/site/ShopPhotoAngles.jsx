import { useEffect, useState } from "react";
import { Camera, Check, ImagePlus, ShieldCheck, Star, X } from "lucide-react";

/**
 * The four angles drivers look for on real local tire listings (Kijiji / Facebook Marketplace /
 * Craigslist) — turned into 1-tap camera tiles so any bay tech or counter person immediately knows
 * what to snap without writing descriptions or thinking about layout.
 *
 * Each angle label is saved straight into `OfferPhoto.caption` (already stored and serialized by
 * `backend/photos.py` and shown to drivers), so zero schema or API changes are needed.
 */
export const TIRE_PHOTO_ANGLES = [
  { key: "full_set", label: "Full set", hint: "All tires together (cover)" },
  { key: "tread", label: "Tread depth", hint: "Close-up of grooves" },
  { key: "sidewall", label: "Sidewall size", hint: "Shows size e.g. 225/65R17" },
  { key: "dot_extra", label: "DOT / extra", hint: "Date code, rim or 2nd angle" },
];

export const ANGLE_LABELS = TIRE_PHOTO_ANGLES.map((a) => a.label);
export const MAX_SHOP_PHOTO_BYTES = 8 * 1024 * 1024;

/** Return the canonical allow-listed angle label for a caption, or "" for anything else. */
export function knownAngleLabel(caption) {
  const clean = (caption || "").trim().toLowerCase();
  if (!clean) return "";
  return ANGLE_LABELS.find((label) => label.toLowerCase() === clean) || "";
}

/** Separate valid image files from files that exceed the 8 MB upload cap. */
export function filterValidPhotoFiles(files, maxBytes = MAX_SHOP_PHOTO_BYTES) {
  const accepted = [];
  const rejected = [];
  for (const file of Array.from(files || [])) {
    if (file && typeof file.size === "number" && file.size > maxBytes) {
      rejected.push(file);
    } else if (file) {
      accepted.push(file);
    }
  }
  return { accepted, rejected };
}

export function nextAngleLabel(current) {
  const idx = ANGLE_LABELS.indexOf(current);
  if (idx === -1) return ANGLE_LABELS[0];
  if (idx === ANGLE_LABELS.length - 1) return "";
  return ANGLE_LABELS[idx + 1];
}

export function normalizePhotoEntries(items) {
  return (items || []).map((item) =>
    item && typeof item === "object" && "file" in item
      ? { file: item.file, caption: item.caption || "" }
      : { file: item, caption: "" }
  );
}

/** Suggest the next missing angle caption when batch-picking photos from camera roll. */
export function assignDefaultAngleCaptions(existingEntries, incomingFiles, explicitCaption = "") {
  const taken = new Set(
    normalizePhotoEntries(existingEntries)
      .map((entry) => (entry.caption || "").trim().toLowerCase())
      .filter(Boolean)
  );
  const available = ANGLE_LABELS.filter((label) => !taken.has(label.toLowerCase()));
  let cursor = 0;
  return Array.from(incomingFiles || []).map((file) => {
    if (explicitCaption) return { file, caption: explicitCaption };
    const caption = cursor < available.length ? available[cursor++] : "";
    return { file, caption };
  });
}

function useEntryPreviews(entries) {
  // The caller rebuilds `entries` on every render, so depending on the array itself would create a
  // new object URL, set state and render again, forever. The signature changes only when a file or
  // its caption actually changes.
  const signature = (entries || []).map((entry) => {
    const file = entry?.file || entry;
    return [file?.name || "", file?.size || 0, file?.lastModified || 0, entry?.caption || ""].join(":");
  }).join("|");
  const [previews, setPreviews] = useState([]);
  useEffect(() => {
    const normalized = normalizePhotoEntries(entries);
    if (!normalized.length || typeof URL === "undefined" || typeof URL.createObjectURL !== "function") {
      setPreviews([]);
      return undefined;
    }
    const items = normalized.map((entry) => ({
      name: entry.file?.name || "tire-photo.jpg",
      caption: entry.caption || "",
      url: URL.createObjectURL(entry.file),
    }));
    setPreviews(items);
    return () => {
      items.forEach((item) => {
        if (typeof URL.revokeObjectURL === "function") URL.revokeObjectURL(item.url);
      });
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [signature]);
  return previews;
}

/**
 * Guided 4-angle bay photo composer for `AddOfferForm` (`ShopPage.jsx`) and Beat 2 (`ShopStartPage.jsx`).
 *
 * Supports both:
 *  - 1-tap rear-camera angle slots (`capture="environment"`) that auto-tag the photo's angle
 *  - Batch multi-select from camera roll (preserving the existing `inputTestId` for tests)
 */
export function ShopPhotoAngleComposer({
  entries = [],
  onAddFiles,
  onRemove,
  onCycleCaption,
  onMakeCover,
  inputId = "add-photos",
  inputTestId = "shop-add-photos",
  countTestId = "",
  maxPhotos = 11,
  disabled = false,
}) {
  const [sizeWarning, setSizeWarning] = useState("");
  const normalized = normalizePhotoEntries(entries);
  const previews = useEntryPreviews(normalized);
  const remaining = Math.max(0, maxPhotos - normalized.length);
  const capturedSet = new Set(
    normalized.map((e) => (e.caption || "").trim().toLowerCase()).filter(Boolean)
  );
  const nextMissingKey = TIRE_PHOTO_ANGLES.find((a) => !capturedSet.has(a.label.toLowerCase()))?.key || "";
  const strength =
    normalized.length >= 3
      ? "Marketplace-ready — real multi-angle photos earn faster driver replies"
      : normalized.length > 0
        ? `Add ${3 - normalized.length} more ${3 - normalized.length === 1 ? "angle" : "angles"} (tread + sidewall) so drivers say yes fast`
        : "Tap any angle below to open your camera — takes ~20 seconds at the rack";

  const handleIncoming = (files, explicitCaption) => {
    const { accepted, rejected } = filterValidPhotoFiles(files);
    if (rejected.length > 0) {
      const names = rejected.slice(0, 2).map((f) => f.name || "photo").join(", ");
      const extra = rejected.length > 2 ? ` (+${rejected.length - 2} more)` : "";
      setSizeWarning(`Skipped ${names}${extra} — over the 8 MB limit. Snap a standard phone photo instead.`);
    } else {
      setSizeWarning("");
    }
    if (accepted.length > 0) onAddFiles?.(accepted, explicitCaption);
  };

  return (
    <div
      className="rounded-2xl border-2 border-dashed border-[hsl(var(--t4t-cta))]/45 bg-[hsl(var(--t4t-wash-1))]/60 p-3.5"
      data-testid="shop-photo-angle-composer"
    >
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <p className="text-xs font-bold uppercase tracking-wide text-foreground">
          Snap tire angles right from the bay
        </p>
        <span className="t4t-price text-xs font-semibold text-[hsl(var(--t4t-cta))]">
          {normalized.length}/{maxPhotos} photos
        </span>
      </div>
      <p className="mt-0.5 text-[11px] leading-relaxed text-muted-foreground">{strength}</p>

      {/* Subtle 4-segment visual progress bar showing bay-angle coverage at a glance */}
      <div className="mt-2 grid grid-cols-4 gap-1.5" aria-hidden="true" data-testid="shop-photo-angle-progress">
        {TIRE_PHOTO_ANGLES.map((angle) => {
          const done = capturedSet.has(angle.label.toLowerCase());
          return (
            <span
              key={angle.key}
              className={`h-1 rounded-full transition-colors ${
                done ? "bg-[hsl(var(--t4t-cta))]" : "bg-[hsl(var(--t4t-hairline))]"
              }`}
            />
          );
        })}
      </div>

      {/* 4 thumb-friendly camera angle tiles */}
      <div className="mt-2.5 grid grid-cols-2 gap-2 sm:grid-cols-4" data-testid="shop-photo-angle-tiles">
        {TIRE_PHOTO_ANGLES.map((angle) => {
          const done = capturedSet.has(angle.label.toLowerCase());
          const isNext = !done && angle.key === nextMissingKey && remaining > 0 && !disabled;
          const tileDisabled = disabled || remaining <= 0;
          return (
            <label
              key={angle.key}
              className={`t4t-focus relative flex min-h-[76px] flex-col items-center justify-center rounded-xl border px-2 py-2 text-center transition-colors ${
                tileDisabled ? "cursor-not-allowed opacity-50" : "cursor-pointer"
              } ${
                done
                  ? "border-[hsl(var(--t4t-cta))] bg-card text-foreground shadow-xs"
                  : isNext
                    ? "border-[hsl(var(--t4t-cta))]/70 bg-card text-foreground ring-1 ring-[hsl(var(--t4t-cta))]/25 hover:border-[hsl(var(--t4t-cta))]"
                    : "border-[hsl(var(--t4t-hairline))] bg-card/90 text-foreground hover:border-[hsl(var(--t4t-cta))]"
              }`}
              data-testid={`shop-angle-tile-${angle.key}`}
            >
              {isNext && (
                <span className="absolute -top-2 rounded-full bg-[hsl(var(--t4t-cta))] px-1.5 py-0.2 text-[9px] font-bold uppercase tracking-wide text-white">
                  Next
                </span>
              )}
              <span className="inline-flex items-center gap-1 text-xs font-semibold">
                {done ? (
                  <Check className="h-3.5 w-3.5 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                ) : (
                  <Camera className="h-3.5 w-3.5 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                )}
                {angle.label}
              </span>
              <span className="mt-0.5 text-[10px] leading-tight text-muted-foreground">
                {done ? "Captured · tap to add" : angle.hint}
              </span>
              <input
                type="file"
                accept="image/*"
                capture="environment"
                disabled={tileDisabled}
                className="sr-only"
                onChange={(event) => {
                  const files = event.target.files;
                  if (files && files.length > 0) handleIncoming(files, angle.label);
                  event.target.value = "";
                }}
                data-testid={`shop-angle-input-${angle.key}`}
              />
            </label>
          );
        })}
      </div>

      {/* Multi-select camera-roll picker (preserves existing input testId & multi-file workflow) */}
      <label
        htmlFor={inputId}
        className={`t4t-focus mt-2.5 flex min-h-[46px] items-center justify-center gap-2 rounded-xl border border-[hsl(var(--t4t-hairline))] bg-card px-3 py-2 text-center text-xs font-semibold text-foreground ${
          disabled || remaining <= 0 ? "cursor-not-allowed opacity-50" : "cursor-pointer hover:border-[hsl(var(--t4t-cta))]"
        }`}
      >
        <ImagePlus className="h-4 w-4 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
        <span>
          {normalized.length > 0
            ? `Or pick more from camera roll (${remaining} left)`
            : "Or pick multiple photos from camera roll"}
        </span>
      </label>
      <input
        id={inputId}
        type="file"
        accept="image/*"
        multiple
        disabled={disabled || remaining <= 0}
        onChange={(event) => {
          const files = event.target.files;
          if (files && files.length > 0) handleIncoming(files, "");
          event.target.value = "";
        }}
        className="sr-only"
        data-testid={inputTestId}
      />

      {sizeWarning && (
        <p
          className="mt-2 rounded-lg border border-amber-400/70 bg-amber-50 px-2.5 py-1.5 text-[11px] font-medium text-amber-950"
          role="alert"
          data-testid="shop-photo-size-warning"
        >
          {sizeWarning}
        </p>
      )}

      <p className="mt-2 flex items-start gap-1.5 text-[11px] leading-snug text-muted-foreground">
        <ShieldCheck className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
        <span>Frame tires only — keep shop signs and phone numbers out of shot. GPS metadata is stripped automatically.</span>
      </p>

      {normalized.length > 0 && (
        <div className="mt-3 border-t border-[hsl(var(--t4t-cta))]/20 pt-2.5">
          <p
            className="text-xs font-semibold text-[hsl(var(--t4t-cta))]"
            data-testid={countTestId || undefined}
          >
            {normalized.length} {normalized.length === 1 ? "photo" : "photos"} ready — photo #1 is your cover. Tap a tag to adjust the angle.
          </p>
          {previews.length > 0 && (
            <div className="mt-2 flex flex-wrap gap-2.5">
              {previews.map((item, idx) => (
                <div key={`${item.name}-${idx}`} className="w-[74px]">
                  <div className="relative h-[74px] w-[74px]">
                    <img
                      src={item.url}
                      alt={item.caption || item.name}
                      className="h-[74px] w-[74px] rounded-xl border object-cover"
                    />
                    {idx === 0 ? (
                      <span className="absolute bottom-1 left-1 rounded bg-black/75 px-1.5 py-0.5 text-[9px] font-semibold text-white">
                        Cover
                      </span>
                    ) : onMakeCover ? (
                      <button
                        type="button"
                        onClick={() => onMakeCover(idx)}
                        title="Make cover photo"
                        className="t4t-focus absolute bottom-1 left-1 inline-flex items-center gap-0.5 rounded bg-black/70 px-1 py-0.5 text-[9px] font-semibold text-white hover:bg-black"
                      >
                        <Star className="h-2.5 w-2.5" aria-hidden="true" />
                        Cover
                      </button>
                    ) : null}
                    <button
                      type="button"
                      aria-label="Remove selected photo"
                      onClick={() => onRemove?.(idx)}
                      className="t4t-focus absolute -right-2 -top-2 flex h-6 w-6 items-center justify-center rounded-full border bg-card text-foreground shadow-sm"
                    >
                      <X className="h-3.5 w-3.5" aria-hidden="true" />
                    </button>
                  </div>
                  {onCycleCaption && (
                    <button
                      type="button"
                      onClick={() => onCycleCaption(idx)}
                      className="t4t-focus mt-1 block w-full truncate rounded-md border border-[hsl(var(--t4t-hairline))] bg-card px-1.5 py-0.5 text-center text-[10px] font-medium text-foreground hover:border-[hsl(var(--t4t-cta))]"
                      title="Tap to change angle label"
                      data-testid={`shop-photo-angle-tag-${idx}`}
                    >
                      {item.caption || "+ Angle tag"}
                    </button>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

/**
 * 1-tap missing-angle camera chips shown directly on existing offer cards in `ShopPage.jsx`.
 * Lets a tech walking past the rack tap "+ Tread depth" or "+ Sidewall size" and attach that exact
 * shot in seconds without opening a form.
 */
export function OfferAngleQuickAdd({ offer, photos = [], busy = false, onUpload }) {
  const [warn, setWarn] = useState("");
  if (!onUpload || photos.length >= 11) return null;
  const captured = new Set(
    photos.map((p) => (p.caption || "").trim().toLowerCase()).filter(Boolean)
  );
  const missing = TIRE_PHOTO_ANGLES.filter((a) => !captured.has(a.label.toLowerCase()));
  if (missing.length === 0) return null;

  return (
    <div className="mt-2.5" data-testid={`shop-offer-quick-angles-${offer.id}`}>
      <div className="flex flex-wrap items-center gap-1.5">
        <span className="text-[11px] font-medium text-muted-foreground">Quick snap:</span>
        {missing.map((angle) => (
          <label
            key={angle.key}
            className={`t4t-focus inline-flex min-h-[34px] items-center gap-1 rounded-full border border-dashed border-[hsl(var(--t4t-cta))]/55 bg-[hsl(var(--t4t-wash-1))]/60 px-2.5 text-[11px] font-semibold text-foreground ${
              busy ? "cursor-not-allowed opacity-50" : "cursor-pointer hover:border-[hsl(var(--t4t-cta))]"
            }`}
            data-testid={`shop-offer-quick-angle-${offer.id}-${angle.key}`}
          >
            <Camera className="h-3 w-3 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
            <span>+ {angle.label}</span>
            <input
              type="file"
              accept="image/*"
              capture="environment"
              disabled={busy}
              className="sr-only"
              onChange={(event) => {
                const { accepted, rejected } = filterValidPhotoFiles(event.target.files);
                event.target.value = "";
                if (rejected.length > 0) {
                  setWarn("That photo is over 8 MB — snap a standard phone photo instead.");
                } else {
                  setWarn("");
                }
                if (accepted.length > 0) {
                  onUpload(offer, accepted.map((file) => ({ file, caption: angle.label })));
                }
              }}
            />
          </label>
        ))}
      </div>
      {warn && (
        <p className="mt-1 text-[11px] font-medium text-amber-900" role="alert">
          {warn}
        </p>
      )}
    </div>
  );
}
