import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowRight, CheckCircle2, Loader2, Lock, Plus } from "lucide-react";
import { Seo } from "@/components/site/Seo";
import { formatPrice } from "@/lib/offers";
import { addOffer, confirmAllOffers, confirmOffer, getShop, pauseOffer, saveProfile, setQuiet, shopProblem } from "@/lib/shopApi";

/**
 * The shop's own page, opened from the private link we email them (Checkpoint 9).
 *
 * One request answers everything, because the person using it is standing behind a counter on a
 * phone. The only action that matters is the weekly one: "still this price?" A shop can also change
 * a price, take a set down, or add a size — but it can never publish itself, because a typo in a
 * price is a promise we would have to honour.
 *
 * Nothing here is a booking, an order or a payment: the shop is telling us what it sells, and we
 * show it to drivers only after the operator has published it.
 *
 * This page is the base, not a copy of an email. A shop should be able to open it cold, on any day,
 * and find everything: the prices that need a tap, the ones showing, the details we hold, and the
 * week's numbers. So the one thing that used to live elsewhere - the four details that decide
 * whether any price can show - is edited here, beside the prices it unblocks. An email that says
 * "your address is missing" sends someone here to fix it; it never asks them to reply with the
 * answer, because a reply is a second place to look.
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

function OfferCard({ offer, busy, onConfirm, onPause }) {
  const [price, setPrice] = useState("");
  const [showPrice, setShowPrice] = useState(false);
  const needsTap = offer.needs_confirmation;
  const canConfirm = offer.state !== "draft";
  const canPause = offer.state === "live" || offer.state === "expiring" || offer.state === "unconfirmed";

  return (
    <article
      className={`rounded-2xl border p-4 ${STATE_STYLES[offer.state] || "bg-card"}`}
      data-testid={`shop-offer-${offer.id}`}
      data-state={offer.state}
    >
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="flex flex-wrap items-center gap-2 font-semibold" data-testid={`shop-offer-title-${offer.id}`}>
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
          <p className="text-sm text-muted-foreground">
            {offer.brand} · {offer.condition === "used" ? "used" : "new"} ·{" "}
            {offer.tire_type === "unknown" ? "type not set" : offer.tire_type.replace(/_/g, " ")}
          </p>
        </div>
        <p className="shrink-0 text-right font-semibold tabular-nums" data-testid={`shop-offer-price-${offer.id}`}>
          {formatPrice(offer.price_all_in_cents)}
          <span className="block text-xs font-normal text-muted-foreground">all in</span>
        </p>
      </div>

      <p className="mt-2 text-xs font-medium" data-testid={`shop-offer-state-${offer.id}`}>
        {offer.state_label}
      </p>

      <div className="mt-3 flex flex-col gap-2 sm:flex-row">
        {canConfirm && (
          <button
            type="button"
            onClick={() => onConfirm(offer, price)}
            disabled={busy}
            className={`t4t-focus inline-flex min-h-[44px] items-center justify-center gap-2 rounded-xl px-4 text-sm font-semibold disabled:opacity-60 ${
              needsTap ? "t4t-btn-primary" : "border bg-card"
            }`}
            data-testid={`shop-offer-confirm-${offer.id}`}
          >
            {busy ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" /> : <CheckCircle2 className="h-4 w-4" aria-hidden="true" />}
            {price ? "Send new price" : "Still this price"}
          </button>
        )}
        {canConfirm && (
          <button
            type="button"
            onClick={() => setShowPrice((current) => !current)}
            className="t4t-focus inline-flex min-h-[44px] items-center justify-center rounded-xl border bg-card px-4 text-sm font-medium"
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
            className="t4t-focus inline-flex min-h-[44px] items-center justify-center rounded-xl border bg-card px-4 text-sm font-medium text-muted-foreground disabled:opacity-60"
            data-testid={`shop-offer-pause-${offer.id}`}
          >
            We don’t have this
          </button>
        )}
      </div>

      {showPrice && canConfirm && (
        <div className="mt-3">
          <label htmlFor={`price-${offer.id}`} className="mb-1 block text-xs font-semibold">
            New all-in price for this {offer.package_label.toLowerCase()} (fitted, taxes included)
          </label>
          <input
            id={`price-${offer.id}`}
            inputMode="decimal"
            value={price}
            onChange={(event) => setPrice(event.target.value)}
            placeholder={formatPrice(offer.price_all_in_cents)}
            className="t4t-focus min-h-12 w-full rounded-xl border bg-background px-3 text-base"
            data-testid={`shop-offer-price-input-${offer.id}`}
          />
          <p className="mt-1 text-xs text-muted-foreground">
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

function AddOfferForm({ token, canAdd, capacity, onAdded }) {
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
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState("");
  const [added, setAdded] = useState("");

  const set = (field, value) => setForm((current) => ({ ...current, [field]: value }));

  const submit = async (event) => {
    event.preventDefault();
    setBusy(true);
    setProblem("");
    setAdded("");
    try {
      const result = await addOffer(token, form);
      setAdded(result.message || "Added. We’ll check it and put it on the site.");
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
        className="t4t-focus inline-flex min-h-[44px] items-center gap-2 rounded-xl border bg-card px-4 text-sm font-semibold"
        data-testid="shop-add-open"
      >
        <Plus className="h-4 w-4" aria-hidden="true" />
        Add a size you stock
      </button>
    );
  }

  return (
    <form onSubmit={submit} className="rounded-2xl border bg-card p-4" data-testid="shop-add-form">
      <h2 className="font-heading text-lg font-semibold">Add a size you stock</h2>
      <p className="mt-1 text-xs text-muted-foreground">
        All-in means tires, mounting, balancing, disposal and taxes — the one price a driver sees.
        We check it before it goes on the site.
      </p>

      <div className="mt-4 grid gap-3 sm:grid-cols-2">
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
          <input id="add-size" value={form.tire_size} onChange={(event) => set("tire_size", event.target.value)} placeholder="205/55R16" className="t4t-focus min-h-12 w-full rounded-xl border bg-background px-3 text-base" data-testid="shop-add-size" />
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
          <input id="add-note" value={form.availability_note} onChange={(event) => set("availability_note", event.target.value)} placeholder="In stock today" className="t4t-focus min-h-12 w-full rounded-xl border bg-background px-3 text-base" />
        </div>
      </div>

      {problem && (
        <p className="mt-3 text-sm font-medium text-red-600" role="alert" data-testid="shop-add-problem">{problem}</p>
      )}
      {added && <p className="mt-3 text-sm font-medium" data-testid="shop-add-added">{added}</p>}

      <div className="mt-4 flex flex-col gap-2 sm:flex-row">
        <button type="submit" disabled={busy} className="t4t-btn-primary t4t-focus min-h-[44px] px-4 text-sm font-semibold disabled:opacity-60" data-testid="shop-add-submit">
          {busy ? "Sending…" : "Send to us"}
        </button>
        <button type="button" onClick={() => setOpen(false)} className="t4t-focus min-h-[44px] rounded-xl border bg-card px-4 text-sm font-medium">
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

  const shop = view?.shop;
  const summary = view?.summary;
  const capacity = view?.capacity;
  const week = view?.week;
  const offers = view?.offers || [];
  const needing = offers.filter((offer) => offer.needs_confirmation);
  const live = offers.filter((offer) => !offer.needs_confirmation && (offer.state === "live"));
  const rest = offers.filter((offer) => !needing.includes(offer) && !live.includes(offer));

  return (
    <div className="min-h-screen bg-background" data-testid="shop-page">
      <Seo title="Your prices" indexable={false} />
      <header className="border-b bg-background">
        <div className="t4t-container flex h-16 items-center">
          <Link to="/" className="t4t-focus rounded-md font-heading text-xl font-bold tracking-tight" data-testid="shop-wordmark">
            Tires<span className="text-[hsl(var(--t4t-cta))]">4</span>Today
          </Link>
        </div>
      </header>

      <main className="t4t-container max-w-2xl py-8">
        {loading && <div className="h-64 animate-pulse rounded-2xl border bg-muted" data-testid="shop-loading" />}

        {!loading && problem && (
          <div className="rounded-2xl border bg-card p-6" data-testid="shop-problem">
            <h1 className="font-heading text-2xl font-bold tracking-tight">We can’t open this link</h1>
            <p className="mt-2 text-sm text-muted-foreground">{problem}</p>
          </div>
        )}

        {!loading && view && (
          <>
            <h1 className="font-heading text-3xl font-bold tracking-tight" data-testid="shop-heading">
              {shop.name}
            </h1>
            <p className="mt-1 text-sm text-muted-foreground" data-testid="shop-city">
              {shop.city} · prices stay live for {summary.window_days} days after each tap
            </p>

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

            {view.driver_link && (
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
            )}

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
                    />
                  ))}
                </div>
              </section>
            )}

            <section className="mt-6">
              <AddOfferForm token={token} canAdd={view.can_add || []} capacity={capacity} onAdded={load} />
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
    </div>
  );
}
