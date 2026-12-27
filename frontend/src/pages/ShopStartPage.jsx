import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowRight, CheckCircle2, Loader2 } from "lucide-react";
import { Seo } from "@/components/site/Seo";
import { formatPrice } from "@/lib/offers";
import {
  addOffer,
  confirmAllOffers,
  getShopStart,
  saveNumbers,
  saveProfile,
  setQuiet,
  setStep,
  shopProblem,
} from "@/lib/shopApi";

/**
 * The first ten minutes, in four beats, on the phone the shop actually answers.
 *
 * The four things a shop needs to see before signing was worth it were already in the product, spread
 * across four screens nobody opened. This page puts them in the order a shop cares about: what a set
 * goes for here, that number appearing for drivers, the one tap a week, and what arrives by email.
 *
 * Two rules hold the page together. Nothing is invented: the arithmetic multiplies what the shop
 * typed and stops, and the card is the same serializer a driver's deck uses, so a shop comparing the
 * two never finds a difference. And nothing is a booking, an order or a payment.
 */

const BEATS = [
  { step: 1, kicker: "One", title: "What does a set go for here?" },
  { step: 2, kicker: "Two", title: "Put your first price up" },
  { step: 3, kicker: "Three", title: "One tap a week keeps it true" },
  { step: 4, kicker: "Four", title: "What lands in your inbox" },
];

const PACKAGE_OPTIONS = [
  { value: "pair", label: "Pair (2 tires)" },
  { value: "set_of_4", label: "Set of 4" },
];

const TIER_OPTIONS = [
  { value: "well_known", label: "Well-known brand" },
  { value: "semi_known", label: "Lesser-known brand" },
];

// The same five the prices page offers. Without one, the first price is stored as "unknown", which the
// shop's own card then renders as "type not set" and which a driver filtering for all-season or winter
// never matches: a price that is live and unfindable at the same time.
const TIRE_TYPE_OPTIONS = [
  { value: "all_season", label: "All-season" },
  { value: "winter", label: "Winter" },
  { value: "summer", label: "Summer" },
  { value: "performance", label: "Performance" },
  { value: "unknown", label: "Not sure" },
];

const firstBeat = (view) => Math.min(Math.max(view?.onboarding_step || 1, 1), 4);

export default function ShopStartPage() {
  const { token } = useParams();
  const [view, setView] = useState(null);
  const [loading, setLoading] = useState(true);
  const [problem, setProblem] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [beat, setBeat] = useState(1);

  const [avgSet, setAvgSet] = useState("");
  const [profile, setProfile] = useState(null);
  const [wantedSets, setWantedSets] = useState("");
  const [form, setForm] = useState({
    package_type: "set_of_4",
    tire_size: "",
    brand: "",
    brand_tier: "well_known",
    tire_type: "all_season",
    condition: "new",
    price_all_in: "",
  });

  const load = useCallback(() => {
    let live = true;
    setLoading(true);
    setProblem("");
    getShopStart(token)
      .then((data) => {
        if (!live) return;
        setView(data);
        setBeat(firstBeat(data));
        setProfile(data.profile || null);
        setAvgSet(data.numbers?.avg_set_cents ? String(data.numbers.avg_set_cents / 100) : "");
        setWantedSets(
          data.numbers?.wanted_sets_week === null || data.numbers?.wanted_sets_week === undefined
            ? ""
            : String(data.numbers.wanted_sets_week)
        );
      })
      .catch((error) => { if (live) setProblem(shopProblem(error)); })
      .finally(() => { if (live) setLoading(false); });
    return () => { live = false; };
  }, [token]);

  useEffect(() => load(), [load]);

  // The last beat is the end of the first ten minutes, and `intake.ONBOARDING_LAST_STEP` is 5 - but the
  // beats themselves only ever numbered 1 to 4, so nothing ever wrote 5 and the shop's own page kept a
  // "You haven't finished setting up" banner over a shop that had finished everything. Reaching beat four
  // is finishing: it is the last thing the four steps have to say. Written once, and never a reason to
  // interrupt the shop if it fails - the banner is a convenience, the prices are the point.
  useEffect(() => {
    if (beat !== 4 || !view || (view.onboarding_step || 0) >= 5) return;
    let live = true;
    const finish = async () => {
      try {
        const result = await setStep(token, 5);
        if (live) setView((current) => (current ? { ...current, onboarding_step: result.onboarding_step } : current));
      } catch {
        // Nothing here is worth an error message: the prices are saved, the banner is a convenience.
      }
    };
    finish();
    return () => { live = false; };
  }, [beat, token, view]);

  const goTo = async (next) => {
    setBeat(next);
    setNotice("");
    try {
      const result = await setStep(token, next);
      setView((current) => (current ? { ...current, onboarding_step: result.onboarding_step } : current));
    } catch {
      // The step is a convenience for the next phone that opens this link. Losing it costs the shop
      // nothing, so a failed save never interrupts the beat the shop is reading.
    }
  };

  /** Only what the shop actually changed goes back, so an untouched screen is one silent no-op. */
  const profileEdits = () => {
    if (!profile || !view?.profile) return null;
    const edits = {};
    for (const field of ["email", "phone", "address", "contact_name"]) {
      if ((profile[field] ?? "").trim() !== (view.profile[field] ?? "").trim()) {
        edits[field] = (profile[field] ?? "").trim();
      }
    }
    if (String(profile.capacity ?? "") !== String(view.profile.capacity ?? "")) {
      edits.capacity = profile.capacity === "" ? null : Number(profile.capacity);
    }
    if (Boolean(profile.sells_used_tires) !== Boolean(view.profile.sells_used_tires)) {
      edits.sells_used_tires = Boolean(profile.sells_used_tires);
    }
    return Object.keys(edits).length ? edits : null;
  };

  const submitNumbers = async (event) => {
    event.preventDefault();
    setBusy(true);
    setNotice("");
    try {
      const edits = profileEdits();
      if (edits) {
        const saved = await saveProfile(token, edits);
        setView((current) => (current ? {
          ...current,
          profile: saved.profile,
          visibility: saved.visibility,
          onboarding_step: saved.onboarding_step,
        } : current));
        setProfile(saved.profile);
      }
      const result = await saveNumbers(token, {
        avg_set: avgSet.trim() || null,
        wanted_sets_week: wantedSets.trim() === "" ? null : Number(wantedSets),
      });
      setView((current) => (current ? {
        ...current,
        numbers: {
          avg_set_cents: result.avg_set_cents,
          wanted_sets_week: result.wanted_sets_week,
        },
        onboarding_step: result.onboarding_step,
      } : current));
      await goTo(2);
    } catch (error) {
      setNotice(shopProblem(error));
    } finally {
      setBusy(false);
    }
  };

  const submitOffer = async (event) => {
    event.preventDefault();
    setBusy(true);
    setNotice("");
    try {
      const result = await addOffer(token, {
        ...form,
        condition: form.condition || "new",
        price_all_in: form.price_all_in.trim(),
      });
      const refreshed = await getShopStart(token);
      setView(refreshed);
      setNotice(result.message || "");
      await goTo(3);
    } catch (error) {
      setNotice(shopProblem(error));
    } finally {
      setBusy(false);
    }
  };

  const confirmAll = async () => {
    setBusy(true);
    setNotice("");
    try {
      const result = await confirmAllOffers(token);
      setNotice(result.message || "");
    } catch (error) {
      setNotice(shopProblem(error));
    } finally {
      setBusy(false);
    }
  };

  const toggleReminders = async () => {
    setBusy(true);
    setNotice("");
    try {
      const result = await setQuiet(token, !(view?.shop?.nudge_opt_in ?? true));
      setView((current) => (current ? {
        ...current,
        shop: { ...current.shop, nudge_opt_in: result.nudge_opt_in },
      } : current));
      setNotice(result.message || "");
    } catch (error) {
      setNotice(shopProblem(error));
    } finally {
      setBusy(false);
    }
  };

  const arithmetic = view?.arithmetic;
  const current = BEATS.find((b) => b.step === beat) || BEATS[0];

  return (
    <div className="min-h-screen bg-background" data-testid="shop-start-page">
      <Seo title="Get started" indexable={false} />
      <header className="border-b bg-background">
        <div className="t4t-container flex h-16 items-center justify-between">
          <Link to="/" className="t4t-focus rounded-md font-heading text-xl font-bold tracking-tight">
            Tires<span className="text-[hsl(var(--t4t-cta))]">4</span>Today
          </Link>
          <Link
            to={`/shop/${token}`}
            className="t4t-focus rounded-md text-sm text-muted-foreground underline"
          >
            Your prices
          </Link>
        </div>
      </header>

      <main className="t4t-container max-w-2xl py-10">
        {loading && <div className="h-40 animate-pulse rounded-2xl border bg-muted" data-testid="shop-start-loading" />}

        {!loading && problem && (
          <div className="rounded-2xl border bg-card p-6" data-testid="shop-start-problem">
            <h1 className="font-heading text-2xl font-bold tracking-tight">We can’t open this link</h1>
            <p className="mt-2 text-sm text-muted-foreground">{problem}</p>
          </div>
        )}

        {!loading && !problem && view && (
          <>
            <p className="text-xs font-semibold uppercase tracking-widest text-muted-foreground">
              {current.kicker} of four · {view.shop?.name}
              {view.shop?.city ? `, ${view.shop.city}` : ""}
            </p>
            <h1 className="mt-2 font-heading text-3xl font-bold tracking-tight">{current.title}</h1>

            {notice && (
              <p className="mt-4 rounded-xl border bg-[hsl(var(--t4t-wash-1))] p-3 text-sm" data-testid="shop-start-notice">
                {notice}
              </p>
            )}

            {beat === 1 && (
              <form className="mt-6 space-y-4" onSubmit={submitNumbers} data-testid="shop-start-beat-1">
                {profile && (
                  <section className="rounded-2xl border bg-card p-4" data-testid="shop-start-profile">
                    <p className="text-xs font-semibold uppercase tracking-widest text-muted-foreground">
                      From our call
                    </p>
                    <p className="mt-1 text-sm text-muted-foreground">
                      This is what we wrote down. Change anything we got wrong — nothing here is a
                      commitment.
                    </p>
                    <label className="mt-4 block text-sm font-medium">
                      The email for the one message a week
                      <input
                        className="t4t-focus mt-1 w-full rounded-lg border bg-background p-3"
                        type="email"
                        autoComplete="email"
                        value={profile.email}
                        onChange={(event) => setProfile({ ...profile, email: event.target.value })}
                        placeholder="owner@shop.com"
                        data-testid="shop-start-profile-email"
                      />
                      <span className="mt-1 block text-xs font-normal text-muted-foreground">
                        Whoever reads this one. We send one Monday summary and any driver price checks here — nothing else.
                      </span>
                    </label>
                    <label className="mt-3 block text-sm font-medium">
                      Who should we ask for?
                      <input
                        className="t4t-focus mt-1 w-full rounded-lg border bg-background p-3"
                        value={profile.contact_name}
                        onChange={(event) => setProfile({ ...profile, contact_name: event.target.value })}
                        placeholder="Name at the counter"
                        data-testid="shop-start-profile-contact"
                      />
                    </label>
                    <details className="mt-4" data-testid="shop-start-profile-more">
                      <summary className="t4t-focus cursor-pointer text-sm underline">
                        Also on file — check anything that is off
                      </summary>
                      <label className="mt-3 block text-sm font-medium">
                        Address
                        <input
                          className="t4t-focus mt-1 w-full rounded-lg border bg-background p-3"
                          value={profile.address}
                          onChange={(event) => setProfile({ ...profile, address: event.target.value })}
                          placeholder="123 Main St W"
                          data-testid="shop-start-profile-address"
                        />
                      </label>
                      <label className="mt-3 block text-sm font-medium">
                        Phone a driver should call
                        <input
                          className="t4t-focus mt-1 w-full rounded-lg border bg-background p-3"
                          type="tel"
                          value={profile.phone}
                          onChange={(event) => setProfile({ ...profile, phone: event.target.value })}
                          placeholder="905 555 0100"
                          data-testid="shop-start-profile-phone"
                        />
                      </label>
                      <label className="mt-3 block text-sm font-medium">
                        Sets you can take on a normal day
                        <input
                          className="t4t-focus mt-1 w-full rounded-lg border bg-background p-3"
                          inputMode="numeric"
                          value={profile.capacity ?? ""}
                          onChange={(event) => setProfile({ ...profile, capacity: event.target.value })}
                          placeholder="4"
                          data-testid="shop-start-profile-capacity"
                        />
                      </label>
                      <label className="mt-3 flex items-center gap-2 text-sm font-medium">
                        <input
                          type="checkbox"
                          checked={Boolean(profile.sells_used_tires)}
                          onChange={(event) => setProfile({ ...profile, sells_used_tires: event.target.checked })}
                          data-testid="shop-start-profile-used"
                        />
                        We also sell used tires
                      </label>
                    </details>
                  </section>
                )}

                <p className="text-sm text-muted-foreground">
                  Two questions about the work itself, both optional. We ask because the rest of this page
                  can do the sums with your numbers instead of ours.
                </p>
                <label className="block text-sm font-medium">
                  What does a set of four usually run, all in?
                  <input
                    className="t4t-focus mt-1 w-full rounded-lg border bg-background p-3"
                    inputMode="decimal"
                    value={avgSet}
                    onChange={(event) => setAvgSet(event.target.value)}
                    placeholder="640"
                    data-testid="shop-start-avg-set"
                  />
                </label>
                <label className="block text-sm font-medium">
                  How many extra sets a week would you like to add?
                  <input
                    className="t4t-focus mt-1 w-full rounded-lg border bg-background p-3"
                    inputMode="numeric"
                    value={wantedSets}
                    onChange={(event) => setWantedSets(event.target.value)}
                    placeholder="10"
                    data-testid="shop-start-wanted-sets"
                  />
                  <span className="mt-1 block text-xs font-normal text-muted-foreground">
                    Or your normal weekly volume — we only use it to show what you keep after our flat fee.
                  </span>
                </label>
                <div className="flex flex-wrap gap-3">
                  <button type="submit" className="t4t-btn-primary t4t-focus" disabled={busy} data-testid="shop-start-numbers-submit">
                    {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <ArrowRight className="h-4 w-4" />}
                    Continue
                  </button>
                  <button type="button" className="t4t-focus rounded-lg px-4 py-3 text-sm underline" onClick={() => goTo(2)} data-testid="shop-start-skip">
                    Skip this
                  </button>
                </div>
              </form>
            )}

            {beat === 2 && (
              <div className="mt-6 space-y-6" data-testid="shop-start-beat-2">
                <p className="text-sm text-muted-foreground">
                  {view.visibility && view.visibility.showing === false ? (
                    <>
                      One price, all in — tires, mounting, balancing, disposal and tax. We’ll hold it ready
                      while you add the missing detail: {view.visibility.reason}
                    </>
                  ) : (
                    <>
                      One price, all in — tires, mounting, balancing, disposal and tax. Your first one goes
                      up as soon as you send it, because you are the one standing behind it.
                    </>
                  )}
                </p>
                <p className="rounded-xl border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] px-3.5 py-2.5 text-xs leading-relaxed text-muted-foreground" data-testid="shop-start-visibility-disclosure">
                  Drivers searching that size in your city see your shop name and all-in price. Your street
                  address and phone number are shared only after a driver accepts a confirmed quote and a
                  visit is booked.
                </p>
                <form className="space-y-3" onSubmit={submitOffer} data-testid="shop-start-offer-form">
                  <div className="grid gap-3 sm:grid-cols-2">
                    <label className="block text-sm font-medium">
                      Pair or set
                      <select
                        className="t4t-focus mt-1 w-full rounded-lg border bg-background p-3"
                        value={form.package_type}
                        onChange={(event) => setForm({ ...form, package_type: event.target.value })}
                        data-testid="shop-start-package"
                      >
                        {PACKAGE_OPTIONS.map((option) => (
                          <option key={option.value} value={option.value}>{option.label}</option>
                        ))}
                      </select>
                    </label>
                    <label className="block text-sm font-medium">
                      Size
                      <input
                        className="t4t-focus mt-1 w-full rounded-lg border bg-background p-3"
                        value={form.tire_size}
                        onChange={(event) => setForm({ ...form, tire_size: event.target.value })}
                        placeholder="205/55R16"
                        data-testid="shop-start-size"
                      />
                    </label>
                    <label className="block text-sm font-medium">
                      Brand
                      <input
                        className="t4t-focus mt-1 w-full rounded-lg border bg-background p-3"
                        value={form.brand}
                        onChange={(event) => setForm({ ...form, brand: event.target.value })}
                        placeholder="Michelin"
                        data-testid="shop-start-brand"
                      />
                    </label>
                    <label className="block text-sm font-medium">
                      Brand tier
                      <select
                        className="t4t-focus mt-1 w-full rounded-lg border bg-background p-3"
                        value={form.brand_tier}
                        onChange={(event) => setForm({ ...form, brand_tier: event.target.value })}
                        data-testid="shop-start-tier"
                      >
                        {TIER_OPTIONS.map((option) => (
                          <option key={option.value} value={option.value}>{option.label}</option>
                        ))}
                      </select>
                    </label>
                    <label className="block text-sm font-medium">
                      Tire type
                      <select
                        className="t4t-focus mt-1 w-full rounded-lg border bg-background p-3"
                        value={form.tire_type}
                        onChange={(event) => setForm({ ...form, tire_type: event.target.value })}
                        data-testid="shop-start-type"
                      >
                        {TIRE_TYPE_OPTIONS.map((option) => (
                          <option key={option.value} value={option.value}>{option.label}</option>
                        ))}
                      </select>
                    </label>
                    <label className="block text-sm font-medium">
                      New or used
                      <select
                        className="t4t-focus mt-1 w-full rounded-lg border bg-background p-3"
                        value={form.condition}
                        onChange={(event) => setForm({ ...form, condition: event.target.value })}
                        data-testid="shop-start-condition"
                      >
                        <option value="new">New (default)</option>
                        <option value="used">Used</option>
                      </select>
                      <span className="mt-1 block text-xs font-normal text-muted-foreground">
                        Mark Used if listing a used set — drivers who include used tires in search will see it.
                      </span>
                    </label>
                  </div>
                  <label className="block text-sm font-medium">
                    All-in price for that {form.package_type === "pair" ? "pair" : "set"}
                    <input
                      className="t4t-focus mt-1 w-full rounded-lg border bg-background p-3"
                      inputMode="decimal"
                      value={form.price_all_in}
                      onChange={(event) => setForm({ ...form, price_all_in: event.target.value })}
                      placeholder={form.package_type === "pair" ? "320" : "640"}
                      data-testid="shop-start-price"
                    />
                  </label>
                  <button type="submit" className="t4t-btn-primary t4t-focus" disabled={busy} data-testid="shop-start-offer-submit">
                    {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <ArrowRight className="h-4 w-4" />}
                    Put it up
                  </button>
                </form>

                {view.preview && (
                  <div className="rounded-2xl border bg-card p-5" data-testid="shop-start-preview">
                    <p className="text-xs font-semibold uppercase tracking-widest text-muted-foreground">
                      {view.preview.is_preview ? "The card a driver sees" : "On the site"}
                    </p>
                    <p className="mt-2 font-heading text-lg font-semibold">
                      {view.preview.package_label} — {view.preview.brand} {view.preview.tire_size}
                    </p>
                    <p className="mt-0.5 text-xs font-medium text-muted-foreground" data-testid="shop-start-preview-condition">
                      {view.preview.condition === "used" ? "Used tires" : "New tires"}
                    </p>
                    <p className="mt-1 text-2xl font-bold">{formatPrice(view.preview.price_all_in_cents)} <span className="text-sm font-normal text-muted-foreground">all-in</span></p>
                    <p className="mt-1 text-sm text-muted-foreground">{view.preview.includes.join(" · ")}</p>
                    <p className="mt-3 text-sm" data-testid="shop-start-showing">
                      {view.visibility.showing
                        ? "That is showing to drivers in your city now."
                        : view.visibility.reason}
                    </p>
                  </div>
                )}
              </div>
            )}

            {beat === 3 && (
              <div className="mt-6 space-y-4" data-testid="shop-start-beat-3">
                <p className="text-sm text-muted-foreground">
                  Once a week we ask one question: is this still your price? One tap answers it for every
                  price you have. Nothing else is required of you, and nothing here is a booking.
                </p>
                <button type="button" className="t4t-btn-primary t4t-focus" disabled={busy} onClick={confirmAll} data-testid="shop-start-confirm-all">
                  {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <CheckCircle2 className="h-4 w-4" />}
                  These are still right — confirm all
                </button>
                <p className="text-sm text-muted-foreground">
                  If a price does stop being right, you can change it on your{" "}
                  <Link to={`/shop/${token}`} className="t4t-focus underline">prices page</Link>. Most
                  changes go up straight away; one big enough to look like a misplaced decimal waits for
                  a person to check it first.
                </p>
                <button type="button" className="t4t-focus rounded-lg px-4 py-3 text-sm underline" onClick={() => goTo(4)} data-testid="shop-start-next">
                  Next
                </button>
              </div>
            )}

            {beat === 4 && (
              <div className="mt-6 space-y-5" data-testid="shop-start-beat-4">
                {arithmetic ? (
                  <div className="rounded-2xl border bg-card p-5" data-testid="shop-start-arithmetic">
                    <p className="text-sm text-muted-foreground">
                      Your numbers, at {formatPrice(arithmetic.avg_set_cents)} a set and{" "}
                      {arithmetic.sets_per_week} sets a week — {arithmetic.sets_per_month} sets a month:
                    </p>
                    <p className="mt-2 font-heading text-2xl font-bold">
                      {formatPrice(arithmetic.monthly_work_cents)} of work a month
                    </p>
                    {arithmetic.avg_set_cents > arithmetic.fee_per_set_cents && (
                      <p className="mt-1 text-sm font-semibold text-foreground" data-testid="shop-start-net-kept">
                        You keep {formatPrice(arithmetic.avg_set_cents - arithmetic.fee_per_set_cents)} on
                        every set ({formatPrice(arithmetic.monthly_work_cents - arithmetic.fee_if_all_came_cents)}{" "}
                        a month if all {arithmetic.sets_per_month} came through us).
                      </p>
                    )}
                    <p className="mt-2 text-sm" data-testid="shop-start-fee-note">
                      Our fee is {formatPrice(arithmetic.fee_per_set_cents)} a set —{" "}
                      {formatPrice(arithmetic.fee_if_all_came_cents)} if every one of those came through us.
                      {" "}{arithmetic.note}
                    </p>
                  </div>
                ) : (
                  <p className="rounded-2xl border border-dashed p-5 text-sm text-muted-foreground" data-testid="shop-start-no-arithmetic">
                    You skipped the two questions, so there is no sum to show. Nothing else changes.
                  </p>
                )}
                <div className="rounded-2xl border bg-[hsl(var(--t4t-wash-1))] p-5" data-testid="shop-start-terms">
                  <p className="text-xs font-semibold uppercase tracking-widest text-muted-foreground">
                    Your deal in plain terms
                  </p>
                  <p className="mt-2 text-sm font-medium text-foreground">
                    $0 listing fee · $0 monthly fee · $0 if nobody comes.
                  </p>
                  <p className="mt-1 text-sm text-muted-foreground">
                    Flat fee only when a driver we bring you actually turns up and gets tires put on:{" "}
                    <strong>{formatPrice(view.terms?.fee_set_cents ?? 4500)}</strong> per set of four or{" "}
                    <strong>{formatPrice(view.terms?.fee_pair_cents ?? 2250)}</strong> per pair.
                  </p>
                  {view.driver_link && (
                    <p className="mt-2 text-sm text-muted-foreground" data-testid="shop-start-driver-link">
                      Your own customer link is always <strong>$0 fee</strong>:{" "}
                      <span className="break-all font-mono text-xs text-foreground">{view.driver_link}</span>
                    </p>
                  )}
                  <p className="mt-2 text-xs leading-relaxed text-muted-foreground">
                    Pause any price in one tap, leave any time with no lock-in, and review every billed
                    arrival on your weekly statement.{" "}
                    <Link to="/terms#shops" className="t4t-focus font-medium underline" data-testid="shop-start-terms-link">
                      Read full partner terms
                    </Link>
                  </p>
                </div>
                <div className="rounded-2xl border bg-card p-5">
                  <p className="text-sm text-muted-foreground">
                    Every Monday you get one email: how many drivers asked, and the one tap that keeps your
                    prices true. Nothing is charged until a driver actually turns up and gets tires put on.
                  </p>
                  <p className="mt-2 text-sm" data-testid="shop-start-sending-to">
                    {view.profile?.email ? (
                      <>
                        It goes to <span className="font-medium">{view.profile.email}</span>.{" "}
                        <button
                          type="button"
                          className="t4t-focus underline"
                          onClick={() => goTo(1)}
                          data-testid="shop-start-change-email"
                        >
                          Not the right address?
                        </button>
                      </>
                    ) : (
                      <>
                        We do not have an address for you yet.{" "}
                        <button
                          type="button"
                          className="t4t-focus underline"
                          onClick={() => goTo(1)}
                          data-testid="shop-start-change-email"
                        >
                          Add one now
                        </button>
                      </>
                    )}
                  </p>
                  <button
                    type="button"
                    role="switch"
                    aria-checked={view.shop?.nudge_opt_in ?? true}
                    className="t4t-focus mt-4 rounded-lg border px-4 py-3 text-sm"
                    disabled={busy}
                    onClick={toggleReminders}
                    data-testid="shop-start-reminders"
                  >
                    Reminder emails are {view.shop?.nudge_opt_in ?? true ? "on" : "off"} — turn them {view.shop?.nudge_opt_in ?? true ? "off" : "on"}
                  </button>
                </div>
                <Link to={`/shop/${token}`} className="t4t-btn-primary t4t-focus inline-flex" data-testid="shop-start-finish">
                  Go to your prices
                </Link>
              </div>
            )}
          </>
        )}
      </main>
    </div>
  );
}
