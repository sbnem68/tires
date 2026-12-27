import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowRight, Camera, CheckCircle2, Copy, Loader2, Lock, Plus, RefreshCw, Smartphone, X } from "lucide-react";
import { Seo } from "@/components/site/Seo";
import { formatPrice } from "@/lib/offers";
import {
  addOffer,
  answerShopRequest,
  confirmAllOffers,
  confirmOffer,
  deleteShopOfferPhoto,
  getShop,
  pauseOffer,
  saveProfile,
  setQuiet,
  shopProblem,
  uploadShopOfferPhoto,
} from "@/lib/shopApi";

/**
 * The shop's own page, opened from the private link we email them (Checkpoint 9).
 *
 * One request answers everything, because the person using it is standing behind a counter on a
 * phone. The only action that matters is the weekly one: "still this price?" A shop can also change
 * a price, attach phone photos from the bay, mark a set sold and reload the next one, or add a size.
 *
 * Nothing here is a booking, an order or a payment: the shop is telling us what it sells, and we
 * show it to drivers only after the operator has published it.
 *
 * This page is the base, not a copy of an email. A shop should be able to open it cold, on any day,
 * and find everything: the prices that need a tap, the ones showing, local driver feelers in its city,
 * the details we hold, and the week's numbers.
 */

const STATE_STYLES = {
  live: "border-[hsl(var(--t4t-cta))]/40 bg-[hsl(var(--t4t-wash-1))]",
  expiring: "border-amber-400/60 bg-amber-50",
  unconfirmed: "border-amber-400/60 bg-amber-50",
  draft: "border-dashed bg-muted",
  paused: "bg-muted/60",
  expired: "bg-muted/60",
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

const COMMON_RACK_SIZES = ["205/55R16", "215/55R17", "225/65R17", "235/60R18"];

function useLocalPhotoPreviews(files) {
  const [previews, setPreviews] = useState([]);
  useEffect(() => {
    if (!files.length || typeof URL === "undefined" || typeof URL.createObjectURL !== "function") {
      setPreviews([]);
      return undefined;
    }
    const items = files.map((file) => ({ name: file.name, url: URL.createObjectURL(file) }));
    setPreviews(items);
    return () => {
      items.forEach((item) => {
        if (typeof URL.revokeObjectURL === "function") URL.revokeObjectURL(item.url);
      });
    };
  }, [files]);
  return previews;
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
              className={`t4t-focus min-h-[34px] rounded-lg border px-2.5 text-xs font-medium ${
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

function OfferCard({ offer, busy, onConfirm, onPause, onReload, onUploadPhotos, onDeletePhoto }) {
  const [price, setPrice] = useState("");
  const [showPrice, setShowPrice] = useState(false);
  const needsTap = offer.needs_confirmation;
  const canConfirm = offer.state !== "draft";
  const canPause =
    offer.state === "live" ||
    offer.state === "expiring" ||
    offer.state === "unconfirmed" ||
    offer.state === "expired";
  const photos = offer.photos || [];

  return (
    <article
      className={`rounded-2xl border p-4 ${STATE_STYLES[offer.state] || "bg-card"}`}
      data-testid={`shop-offer-${offer.id}`}
      data-state={offer.state}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="flex flex-wrap items-center gap-2 text-base font-semibold leading-snug" data-testid={`shop-offer-title-${offer.id}`}>
            <span>{offer.package_label} · {offer.tire_size || "size on request"}</span>
            {offer.condition === "used" && (
              <span
                className="rounded-full border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] px-2 py-0.5 text-[11px] font-semibold uppercase tracking-[0.06em] text-[hsl(var(--t4t-slate))]"
                data-testid={`shop-offer-used-${offer.id}`}
              >
                Used
              </span>
            )}
          </p>
          <p className="mt-0.5 text-sm text-muted-foreground">
            {offer.brand} · {offer.condition === "used" ? "used" : "new"} ·{" "}
            {offer.tire_type === "unknown" ? "type not set" : offer.tire_type.replace(/_/g, " ")}
          </p>
        </div>
        <p className="shrink-0 text-right text-lg font-bold tabular-nums leading-tight" data-testid={`shop-offer-price-${offer.id}`}>
          {formatPrice(offer.price_all_in_cents)}
          <span className="block text-xs font-normal text-muted-foreground">all in</span>
        </p>
      </div>

      <p className="mt-2 text-xs font-medium" data-testid={`shop-offer-state-${offer.id}`}>
        {offer.state_label}
      </p>

      {photos.length > 0 && (
        <div className="mt-3 flex flex-wrap items-center gap-2.5" data-testid={`shop-offer-photos-${offer.id}`}>
          {photos.map((photo) => (
            <div key={photo.id} className="relative">
              <img
                src={photo.url}
                alt={`${offer.brand} ${offer.tire_size}`}
                className="h-16 w-16 rounded-xl border object-cover"
              />
              {onDeletePhoto && (
                <button
                  type="button"
                  disabled={busy}
                  aria-label="Remove photo"
                  onClick={() => onDeletePhoto(offer, photo.id)}
                  className="t4t-focus absolute -right-2 -top-2 flex h-7 w-7 items-center justify-center rounded-full border bg-card text-foreground shadow-sm"
                  data-testid={`shop-offer-photo-delete-${photo.id}`}
                >
                  <X className="h-3.5 w-3.5" aria-hidden="true" />
                </button>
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

      {showPrice && canConfirm && (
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
          <p className="mt-1.5 text-xs text-muted-foreground">
            Most changes go up straight away. One big enough to look like a misplaced decimal waits
            for a person to check it first.
          </p>
        </div>
      )}
    </article>
  );
}

/**
 * The four lines we hold about the shop, editable where they matter.
 *
 * Two of them decide whether a driver can see anything at all: with no address the listing cannot
 * go live, and with no installs-a-day figure every price is hidden. Before this, the page said so
 * and the fix lived one screen away, behind a banner, in a wizard with four beats. A shop standing
 * behind a counter does not walk four beats to correct one number.
 *
 * Closed when nothing is missing, so the weekly page stays about prices. Open, and saying which
 * line is the reason, when something is - that is the one case where a shop needs a form more than
 * it needs a list.
 */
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
  // A phone number is worth having and is not a gate: requests reach the shop through us. A blank one
  // stays editable under "Check or change" and is never the reason the form opens - the same rule the
  // nudges follow, that a screen does not ask about a non-problem.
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
  // Open from the first render when a line is the reason nothing shows: that is the visit where the
  // shop needs the form, not the list.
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
      // Only what differs is sent: the rest keeps what we already had, so a shop correcting one
      // line never rewrites the others with a stale copy of the page.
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
      // The page reloads to show the new state, which unmounts this card - so the confirmation is
      // handed to the page's own notice rather than kept here where it would be thrown away.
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

function AddOfferForm({ token, canAdd, capacity, prefill, onAdded }) {
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({
    package_type: "set_of_4",
    tire_size: "",
    brand: "",
    brand_tier: "well_known",
    tire_type: "all_season",
    condition: "new",
    price_all_in: "",
    availability_note: "",
  });
  const [photos, setPhotos] = useState([]);
  const photoPreviews = useLocalPhotoPreviews(photos);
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

  const set = (field, value) => setForm((current) => ({ ...current, [field]: value }));

  const addSelectedPhotos = (fileList) => {
    const incoming = Array.from(fileList || []);
    if (!incoming.length) return;
    setPhotos((current) => [...current, ...incoming].slice(0, 11));
  };

  const removeSelectedPhoto = (index) => {
    setPhotos((current) => current.filter((_, i) => i !== index));
  };

  const submit = async (event) => {
    event.preventDefault();
    setBusy(true);
    setProblem("");
    setAdded("");
    try {
      const result = await addOffer(token, form);
      let uploaded = 0;
      const offerId = result?.offer?.id;
      if (offerId && photos.length > 0) {
        for (const file of photos) {
          try {
            await uploadShopOfferPhoto(token, offerId, file);
            uploaded += 1;
          } catch {
            // Keep going so one unreadable photo never blocks the saved offer.
          }
        }
        setPhotos([]);
      }
      const parts = [result.message || "Added. We’ll check it and put it on the site."];
      if (uploaded > 0) parts.push(`${uploaded} ${uploaded === 1 ? "photo" : "photos"} attached.`);
      if (result.matching_drivers > 0) {
        parts.push(
          `${result.matching_drivers} local ${result.matching_drivers === 1 ? "driver" : "drivers"} recently asked for this size.`
        );
      }
      setAdded(parts.join(" "));
      setForm((current) => ({ ...current, tire_size: "", brand: "", price_all_in: "", availability_note: "" }));
      onAdded?.();
    } catch (error) {
      setProblem(shopProblem(error));
    } finally {
      setBusy(false);
    }
  };

  if (capacity?.full) {
    // No form and no dead button: the shop is at its listing, and the next step is a reply, not a page.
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
        className="t4t-focus flex min-h-[56px] w-full items-center justify-between gap-3 rounded-2xl border border-dashed border-[hsl(var(--t4t-cta))]/50 bg-[hsl(var(--t4t-wash-1))]/60 px-4 py-3 text-left sm:w-auto sm:justify-start"
        data-testid="shop-add-open"
      >
        <span className="flex items-center gap-2.5">
          <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-[hsl(var(--t4t-cta))] text-white">
            <Plus className="h-5 w-5" aria-hidden="true" />
          </span>
          <span>
            <span className="block text-sm font-semibold text-foreground">Add a size you stock</span>
            <span className="block text-xs text-muted-foreground">Snap a rack photo + all-in price in ~30 sec</span>
          </span>
        </span>
      </button>
    );
  }

  return (
    <form onSubmit={submit} className="rounded-2xl border bg-card p-4 sm:p-5" data-testid="shop-add-form">
      <h2 className="font-heading text-lg font-semibold">
        {prefill?.mode === "reload" ? "Reload this slot with the next pair or set" : "Add a size you stock"}
      </h2>
      <p className="mt-1 text-xs leading-relaxed text-muted-foreground">
        All-in means tires, mounting, balancing, disposal and taxes — the one price a driver sees.
        Post once and it presents fresh daily until it sells.
      </p>

      <div className="mt-4 grid gap-3.5 sm:grid-cols-2">
        <div>
          <label htmlFor="add-package" className="mb-1 block text-xs font-semibold">Package</label>
          <select id="add-package" value={form.package_type} onChange={(event) => set("package_type", event.target.value)} className="t4t-focus min-h-12 w-full rounded-xl border bg-background px-3 text-base">
            {PACKAGE_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>{option.label}</option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor="add-size" className="mb-1 block text-xs font-semibold">Tire size</label>
          <input id="add-size" autoCapitalize="characters" value={form.tire_size} onChange={(event) => set("tire_size", event.target.value)} placeholder="205/55R16" className="t4t-focus min-h-12 w-full rounded-xl border bg-background px-3 text-base" data-testid="shop-add-size" />
        </div>
        <div className="sm:col-span-2">
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="text-[11px] font-medium text-muted-foreground">Common sizes:</span>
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
        <div>
          <label htmlFor="add-brand" className="mb-1 block text-xs font-semibold">Brand</label>
          <input id="add-brand" value={form.brand} onChange={(event) => set("brand", event.target.value)} placeholder="Michelin" className="t4t-focus min-h-12 w-full rounded-xl border bg-background px-3 text-base" data-testid="shop-add-brand" />
        </div>
        <div>
          <label htmlFor="add-price" className="mb-1 block text-xs font-semibold">All-in price</label>
          <input id="add-price" inputMode="decimal" value={form.price_all_in} onChange={(event) => set("price_all_in", event.target.value)} placeholder="$680.00" className="t4t-focus min-h-12 w-full rounded-xl border bg-background px-3 text-base" data-testid="shop-add-price" />
        </div>
        <div>
          <label htmlFor="add-tier" className="mb-1 block text-xs font-semibold">Brand type</label>
          <select id="add-tier" value={form.brand_tier} onChange={(event) => set("brand_tier", event.target.value)} className="t4t-focus min-h-12 w-full rounded-xl border bg-background px-3 text-base">
            {TIER_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>{option.label}</option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor="add-type" className="mb-1 block text-xs font-semibold">Tire type</label>
          <select id="add-type" value={form.tire_type} onChange={(event) => set("tire_type", event.target.value)} className="t4t-focus min-h-12 w-full rounded-xl border bg-background px-3 text-base">
            {TIRE_TYPE_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>{option.label}</option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor="add-condition" className="mb-1 block text-xs font-semibold">New or used</label>
          <select id="add-condition" data-testid="shop-add-condition" value={form.condition} onChange={(event) => set("condition", event.target.value)} className="t4t-focus min-h-12 w-full rounded-xl border bg-background px-3 text-base">
            <option value="new">New (default)</option>
            <option value="used">Used</option>
          </select>
          <p className="mt-1 text-xs leading-relaxed text-muted-foreground" data-testid="shop-add-condition-help">
            Mark Used to list extra used sets you stock — drivers who include used tires in search will see them.
          </p>
        </div>
        <div>
          <label htmlFor="add-note" className="mb-1 block text-xs font-semibold">Note for drivers (optional)</label>
          <input id="add-note" value={form.availability_note} onChange={(event) => set("availability_note", event.target.value)} placeholder="e.g. 9/32 tread, ready for mount" className="t4t-focus min-h-12 w-full rounded-xl border bg-background px-3 text-base" />
        </div>
        <div className="sm:col-span-2">
          <div className="rounded-xl border border-dashed border-[hsl(var(--t4t-cta))]/40 bg-[hsl(var(--t4t-wash-1))]/60 p-3">
            <label
              htmlFor="add-photos"
              className="t4t-focus flex min-h-[52px] cursor-pointer items-center justify-center gap-2 rounded-xl border border-[hsl(var(--t4t-hairline))] bg-card px-4 py-2.5 text-sm font-semibold text-foreground"
            >
              <Camera className="h-5 w-5 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
              <span>
                {photos.length > 0 ? `Add more bay photos (${photos.length}/11)` : "Snap or pick tire photos (optional)"}
              </span>
            </label>
            <input
              id="add-photos"
              type="file"
              accept="image/*"
              multiple
              onChange={(event) => {
                addSelectedPhotos(event.target.files);
                event.target.value = "";
              }}
              className="sr-only"
              data-testid="shop-add-photos"
            />
            <p className="mt-1.5 text-xs text-muted-foreground">
              Auto-resized and EXIF/GPS metadata stripped before drivers see them.
            </p>
            {photos.length > 0 && (
              <div className="mt-2">
                <p className="text-xs font-medium text-[hsl(var(--t4t-cta))]">
                  {photos.length} {photos.length === 1 ? "photo" : "photos"} ready to upload.
                </p>
                {photoPreviews.length > 0 && (
                  <div className="mt-2 flex flex-wrap gap-2">
                    {photoPreviews.map((item, idx) => (
                      <div key={`${item.name}-${idx}`} className="relative">
                        <img
                          src={item.url}
                          alt={item.name}
                          className="h-16 w-16 rounded-lg border object-cover"
                        />
                        <button
                          type="button"
                          aria-label="Remove selected photo"
                          onClick={() => removeSelectedPhoto(idx)}
                          className="t4t-focus absolute -right-2 -top-2 flex h-6 w-6 items-center justify-center rounded-full border bg-card text-foreground shadow-sm"
                        >
                          <X className="h-3.5 w-3.5" aria-hidden="true" />
                        </button>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      </div>

      {problem && (
        <p className="mt-3 text-sm font-medium text-red-600" role="alert" data-testid="shop-add-problem">{problem}</p>
      )}
      {added && <p className="mt-3 text-sm font-medium" data-testid="shop-add-added">{added}</p>}

      <div className="mt-4 flex flex-col gap-2 sm:flex-row">
        <button type="submit" disabled={busy} className="t4t-btn-primary t4t-focus min-h-12 px-5 text-sm font-semibold disabled:opacity-60" data-testid="shop-add-submit">
          {busy ? "Sending…" : "Send to us"}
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
  const [view, setView] = useState(null);
  const [loading, setLoading] = useState(true);
  const [problem, setProblem] = useState("");
  const [busyId, setBusyId] = useState("");
  const [notice, setNotice] = useState("");
  const [addPrefill, setAddPrefill] = useState(null);
  const addSectionRef = useRef(null);

  const load = useCallback(() => {
    let live = true;
    setLoading(true);
    setProblem("");
    getShop(token)
      .then((data) => { if (live) setView(data); })
      .catch((error) => { if (live) setProblem(shopProblem(error)); })
      .finally(() => { if (live) setLoading(false); });
    return () => { live = false; };
  }, [token]);

  useEffect(() => load(), [load]);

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
      await pauseOffer(token, offer.id, "Sold — reloaded");
      setNotice("Marked sold and slot freed. Drop in the next pair or set below.");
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

  const uploadOfferPhotos = async (offer, files) => {
    setBusyId(offer.id);
    setNotice("");
    let uploaded = 0;
    let lastError = "";
    try {
      for (const file of files) {
        try {
          await uploadShopOfferPhoto(token, offer.id, file);
          uploaded += 1;
        } catch (error) {
          lastError = shopProblem(error);
        }
      }
      if (uploaded > 0) {
        setNotice(`Attached ${uploaded} ${uploaded === 1 ? "photo" : "photos"} to ${offer.brand} ${offer.tire_size}.`);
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

  const answerPending = async (item, body) => {
    setBusyId(`req-${item.id}`);
    setNotice("");
    try {
      const result = await answerShopRequest(token, item.id, body);
      setNotice(result.message || "Reply recorded. Thank you.");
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
  const needing = offers.filter((offer) => offer.needs_confirmation);
  const live = offers.filter((offer) => !offer.needs_confirmation && (offer.state === "live"));
  const rest = offers.filter((offer) => !needing.includes(offer) && !live.includes(offer));

  const openAddForm = () => {
    setAddPrefill({ key: Date.now(), mode: "add" });
    setTimeout(() => {
      addSectionRef.current?.scrollIntoView?.({ behavior: "smooth", block: "center" });
    }, 60);
  };

  const copyPortalLink = () => {
    const url =
      typeof window !== "undefined" ? `${window.location.origin}/shop/${token}` : `/shop/${token}`;
    if (navigator?.clipboard?.writeText) {
      navigator.clipboard.writeText(url).catch(() => {});
    }
    setNotice("Copied your private counter link — bookmark or text it to whoever handles tires.");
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
              onClick={openAddForm}
              className="t4t-focus inline-flex min-h-[40px] items-center gap-1.5 rounded-xl border border-[hsl(var(--t4t-cta))]/40 bg-[hsl(var(--t4t-wash-1))] px-3 text-xs font-semibold text-[hsl(var(--t4t-cta))] sm:text-sm"
              data-testid="shop-header-add"
            >
              <Plus className="h-4 w-4" aria-hidden="true" />
              Add set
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
            <h1 className="font-heading text-2xl font-bold tracking-tight sm:text-3xl" data-testid="shop-heading">
              {shop.name}
            </h1>
            <p className="mt-1 text-sm text-muted-foreground" data-testid="shop-city">
              {shop.city} · prices stay live for {summary.window_days} days after each tap
            </p>

            <div
              className="mt-3 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] px-3.5 py-2.5 text-xs"
              data-testid="shop-counter-handoff"
            >
              <span className="inline-flex items-center gap-1.5 text-muted-foreground">
                <Smartphone className="h-3.5 w-3.5 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                No login needed — bookmark on the shop phone or counter tablet.
              </span>
              <button
                type="button"
                onClick={copyPortalLink}
                className="t4t-focus inline-flex min-h-[34px] items-center gap-1.5 rounded-lg border bg-card px-2.5 text-xs font-semibold text-foreground"
                data-testid="shop-copy-portal-link"
              >
                <Copy className="h-3.5 w-3.5 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                Copy link for counter
              </button>
            </div>

            {shop.onboarding_step !== undefined && shop.onboarding_step < 5 && (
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
              <p className="mt-1 text-xs text-muted-foreground">
                Prices stay up for {summary.window_days} days from the last confirmation. Confirming is
                one tap, and it is the only thing that keeps a price on the site.
              </p>
              {week && (
                <p className="mt-2 text-xs text-muted-foreground" data-testid="shop-week">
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
                <p className="mt-2 text-xs text-muted-foreground" data-testid="shop-visibility">
                  {view.visibility.went_live_at
                    ? "Your prices are showing to drivers. This listing went live on the day you confirmed your first price."
                    : "Your prices are showing to drivers."}
                </p>
              )}
              {/* A shop with nothing confirmed this week is structurally visible and showing nothing, and
                  the line above used to claim otherwise directly over a list of prices marked "Hidden until
                  you confirm this price for this week". The two facts are separate, so they are said
                  separately. */}
              {view.visibility && view.visibility.showing && summary.live === 0 && (
                <p className="mt-2 text-xs text-muted-foreground" data-testid="shop-visibility">
                  {summary.needs_confirmation > 0
                    ? "Nothing is showing to drivers right now, because no price has been confirmed this week. One tap below brings them back."
                    : "Nothing is showing to drivers right now."}
                </p>
              )}
              <div className="mt-3 flex items-center justify-between gap-3 rounded-xl border p-3">
                <div>
                  <p className="text-sm font-medium">Remind me when a price needs a tap</p>
                  <p className="mt-0.5 text-xs text-muted-foreground">
                    At most once a week, and only when something is actually about to stop showing.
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
                  className="t4t-focus min-h-[44px] min-w-[64px] shrink-0 rounded-full border px-3 text-sm font-semibold disabled:opacity-60"
                >
                  {(shop.nudge_opt_in ?? true) ? "On" : "Off"}
                </button>
              </div>
              {capacity && (
                <p className="mt-2 text-xs text-muted-foreground" data-testid="shop-capacity">
                  Your listing: {capacity.used} of {capacity.limit} prices used
                  {" — "}
                  {capacity.packages.pair.used} of {capacity.packages.pair.cap} pairs,{" "}
                  {capacity.packages.set_of_4.used} of {capacity.packages.set_of_4.cap} sets of 4.
                </p>
              )}
            </section>

            {view.driver_link ? (
              <section
                className="mt-4 rounded-2xl border bg-[hsl(var(--t4t-wash-1))] p-4"
                data-testid="shop-driver-link-card"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="min-w-0 flex-1">
                    <p className="text-sm font-semibold text-foreground">
                      Your free customer link ($0 fee)
                    </p>
                    <p className="mt-1 text-xs leading-relaxed text-muted-foreground">
                      Share this on your website, Google profile, or texts. Drivers who come through your
                      own link see your prices first and are never billed a referral fee.
                    </p>
                    <p
                      className="mt-2 break-all rounded-lg border bg-background px-3 py-2 font-mono text-xs text-foreground"
                      data-testid="shop-driver-link-url"
                    >
                      {view.driver_link}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => {
                      if (navigator?.clipboard?.writeText) {
                        navigator.clipboard.writeText(view.driver_link).catch(() => {});
                      }
                      setNotice("Copied your free customer link.");
                    }}
                    className="t4t-focus inline-flex min-h-[44px] shrink-0 items-center justify-center rounded-xl border bg-card px-4 text-sm font-semibold"
                    data-testid="shop-driver-link-copy"
                  >
                    Copy link
                  </button>
                </div>
                {view.terms && (
                  <p className="mt-2 text-xs text-muted-foreground" data-testid="shop-terms-line">
                    Tires4Today referrals: {formatPrice(view.terms.fee_set_cents)} per set of four ·{" "}
                    {formatPrice(view.terms.fee_pair_cents)} per pair — $0 listing fee, $0 monthly fee,
                    only owed when a driver actually turns up.
                  </p>
                )}
              </section>
            ) : view.shop?.city_public === false ? (
              <section
                className="mt-4 rounded-2xl border border-dashed bg-card p-4 text-xs leading-relaxed text-muted-foreground"
                data-testid="shop-driver-link-pending"
              >
                <p className="font-semibold text-foreground">Your free customer link unlocks at city launch</p>
                <p className="mt-1">
                  {shop.city} isn’t public to drivers yet. You can add rack photos and confirm prices
                  now so you’re ready the moment local drivers open.
                </p>
              </section>
            ) : null}

            {notice && (
              <p className="mt-3 rounded-xl border bg-card p-3 text-sm font-medium" role="status" data-testid="shop-notice">
                {notice}
              </p>
            )}

            {/* The details sit with the prices, not on a screen of their own: the two lines that
                decide whether anything shows are the same two lines a shop comes here to act on,
                and the fix should not be a walk away. */}
            <DetailsCard
              token={token}
              profile={view.profile}
              onSaved={(message) => { setNotice(message); load(); }}
            />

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
                  the form below — once posted, it presents fresh each day without re-uploading.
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
                      onConfirm={(item, price) => act(item, confirmOffer, price)}
                      onPause={(item) => act(item, pauseOffer)}
                      onReload={reloadOffer}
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
                      onConfirm={(item, price) => act(item, confirmOffer, price)}
                      onPause={(item) => act(item, pauseOffer)}
                      onReload={reloadOffer}
                      onUploadPhotos={uploadOfferPhotos}
                      onDeletePhoto={removeOfferPhoto}
                    />
                  ))}
                </div>
              )}
            </section>

            {rest.length > 0 && (
              <section className="mt-6" aria-labelledby="shop-rest">
                <h2 id="shop-rest" className="font-heading text-lg font-semibold">Drafts and paused</h2>
                <div className="mt-3 grid gap-3">
                  {rest.map((offer) => (
                    <OfferCard
                      key={offer.id}
                      offer={offer}
                      busy={busyId === offer.id}
                      onConfirm={(item, price) => act(item, confirmOffer, price)}
                      onPause={(item) => act(item, pauseOffer)}
                      onReload={reloadOffer}
                      onUploadPhotos={uploadOfferPhotos}
                      onDeletePhoto={removeOfferPhoto}
                    />
                  ))}
                </div>
              </section>
            )}

            <section className="mt-6" ref={addSectionRef}>
              <AddOfferForm
                token={token}
                canAdd={view.can_add || []}
                capacity={capacity}
                prefill={addPrefill}
                onAdded={load}
              />
            </section>

            <p className="mt-6 flex items-start gap-2 text-xs leading-relaxed text-muted-foreground">
              <Lock className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
              <span>
                This link is private to your shop: anyone who has it can see and update these prices. If
                it was shared by mistake, ask us for a new one and the old link stops working.{" "}
                <Link to="/terms#shops" className="t4t-focus underline" data-testid="shop-page-terms-link">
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
                  onClick={openAddForm}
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
