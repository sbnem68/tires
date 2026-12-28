import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowRight, CheckCircle2, Copy, ImagePlus, Loader2, RefreshCw, Smartphone, X } from "lucide-react";
import { Seo } from "@/components/site/Seo";
import { formatPrice } from "@/lib/offers";
import {
  appendQuickNote,
  COMMON_RACK_SIZES,
  estimateShopKeep,
  formatTireSizeInput,
  inferBrandTier,
  POPULAR_BRANDS,
  QUICK_NOTE_CHIPS,
} from "@/lib/shopListing";
import {
  addOffer,
  confirmAllOffers,
  getShopStart,
  saveNumbers,
  saveProfile,
  setQuiet,
  setStep,
  shopProblem,
  uploadShopOfferPhoto,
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

const AVG_SET_PRESETS = ["480", "600", "750", "900"];
const WANTED_SETS_PRESETS = ["3", "5", "10", "15"];

const FIELD_CLASS = "t4t-focus mt-1 min-h-12 w-full rounded-xl border bg-background px-3.5 text-base";

const firstBeat = (view) => Math.min(Math.max(view?.onboarding_step || 1, 1), 4);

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
    availability_note: "",
  });
  const [tierManual, setTierManual] = useState(false);
  const [selectedPhotos, setSelectedPhotos] = useState([]);
  const photoPreviews = useLocalPhotoPreviews(selectedPhotos);
  const keepMath = useMemo(
    () => estimateShopKeep(form.price_all_in, form.package_type, view?.terms),
    [form.price_all_in, form.package_type, view?.terms],
  );
  const setOfferField = (field, value) => {
    setForm((current) => {
      const next = { ...current, [field]: value };
      if (field === "brand" && !tierManual) {
        next.brand_tier = inferBrandTier(value);
      }
      return next;
    });
  };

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
    if (typeof window !== "undefined" && typeof window.scrollTo === "function") {
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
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
        tire_size: formatTireSizeInput(form.tire_size),
        brand_tier: tierManual ? form.brand_tier : inferBrandTier(form.brand),
        condition: form.condition || "new",
        price_all_in: form.price_all_in.trim(),
      });
      let uploaded = 0;
      const offerId = result?.offer?.id;
      if (offerId && selectedPhotos.length > 0) {
        for (const file of selectedPhotos) {
          try {
            await uploadShopOfferPhoto(token, offerId, file);
            uploaded += 1;
          } catch {
            // Keep going so one unreadable image never blocks the saved offer.
          }
        }
        setSelectedPhotos([]);
      }
      const refreshed = await getShopStart(token);
      setView(refreshed);
      const parts = [result.message || ""];
      if (uploaded > 0) parts.push(`${uploaded} ${uploaded === 1 ? "photo" : "photos"} attached.`);
      if (result.matching_drivers > 0) {
        parts.push(
          `${result.matching_drivers} local ${result.matching_drivers === 1 ? "driver" : "drivers"} recently asked for this exact size.`
        );
      }
      setNotice(parts.filter(Boolean).join(" "));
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

  const copyText = (value, message) => {
    if (navigator?.clipboard?.writeText) {
      navigator.clipboard.writeText(value).catch(() => {});
    }
    setNotice(message);
  };

  const addSelectedPhotos = (fileList) => {
    const incoming = Array.from(fileList || []);
    if (!incoming.length) return;
    setSelectedPhotos((current) => [...current, ...incoming].slice(0, 11));
  };

  const removeSelectedPhoto = (index) => {
    setSelectedPhotos((current) => current.filter((_, i) => i !== index));
  };

  const arithmetic = view?.arithmetic;
  const current = BEATS.find((b) => b.step === beat) || BEATS[0];
  const portalUrl =
    typeof window !== "undefined" ? `${window.location.origin}/shop/${token}` : `/shop/${token}`;

  return (
    <div className="min-h-screen bg-background" data-testid="shop-start-page">
      <Seo title="Get started" indexable={false} />
      <header className="sticky top-0 z-20 border-b bg-background/95 backdrop-blur">
        <div className="t4t-container flex h-14 items-center justify-between sm:h-16">
          <Link to="/" className="t4t-focus rounded-md font-heading text-xl font-bold tracking-tight">
            Tires<span className="text-[hsl(var(--t4t-cta))]">4</span>Today
          </Link>
          <Link
            to={`/shop/${token}`}
            className="t4t-focus inline-flex min-h-[40px] items-center rounded-xl border border-[hsl(var(--t4t-hairline))] bg-card px-3 text-xs font-semibold text-foreground sm:text-sm"
          >
            Your prices
          </Link>
        </div>
        {!loading && !problem && view && (
          <div className="t4t-container max-w-2xl pb-2.5">
            <div className="grid grid-cols-4 gap-1.5" role="progressbar" aria-valuenow={beat} aria-valuemin={1} aria-valuemax={4} aria-label="Onboarding progress">
              {BEATS.map((b) => (
                <button
                  key={b.step}
                  type="button"
                  onClick={() => goTo(b.step)}
                  aria-label={`Step ${b.step}: ${b.title}`}
                  className={`t4t-focus h-2 rounded-full transition-colors ${
                    b.step <= beat ? "bg-[hsl(var(--t4t-cta))]" : "bg-[hsl(var(--t4t-hairline))]"
                  }`}
                />
              ))}
            </div>
          </div>
        )}
      </header>

      <main className="t4t-container max-w-2xl py-6 sm:py-10">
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
            <h1 className="mt-1.5 font-heading text-2xl font-bold tracking-tight sm:text-3xl">{current.title}</h1>

            {notice && (
              <p className="mt-4 rounded-xl border border-[hsl(var(--t4t-cta))]/30 bg-[hsl(var(--t4t-wash-1))] p-3.5 text-sm font-medium" role="status" data-testid="shop-start-notice">
                {notice}
              </p>
            )}

            {beat === 1 && (
              <form className="mt-5 space-y-4" onSubmit={submitNumbers} data-testid="shop-start-beat-1">
                <section className="rounded-2xl border border-[hsl(var(--t4t-cta))]/30 bg-[hsl(var(--t4t-wash-1))] p-4 text-sm" data-testid="shop-start-how-it-moves">
                  <p className="flex items-center gap-1.5 font-semibold text-foreground">
                    <Smartphone className="h-4 w-4 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                    Move the pairs and sets sitting on your racks — right from a phone
                  </p>
                  <p className="mt-1.5 text-xs leading-relaxed text-muted-foreground">
                    No login, no app to install, and no re-posting ads every morning. Snap a photo and post one
                    all-in price once — it stays fresh daily for local drivers until it sells, then one tap reloads
                    the next set. Safe to bookmark on the counter phone for anyone on the team.
                  </p>
                </section>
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
                        className={FIELD_CLASS}
                        type="email"
                        inputMode="email"
                        autoComplete="email"
                        value={profile.email}
                        onChange={(event) => setProfile({ ...profile, email: event.target.value })}
                        placeholder="owner@shop.com"
                        data-testid="shop-start-profile-email"
                      />
                      <span className="mt-1 block text-xs font-normal text-muted-foreground">
                        Can be the owner or the counter inbox. We send one Monday summary and any driver price checks here — nothing else.
                      </span>
                    </label>
                    <label className="mt-3 block text-sm font-medium">
                      Who should we ask for?
                      <input
                        className={FIELD_CLASS}
                        autoComplete="name"
                        value={profile.contact_name}
                        onChange={(event) => setProfile({ ...profile, contact_name: event.target.value })}
                        placeholder="Name at the counter"
                        data-testid="shop-start-profile-contact"
                      />
                    </label>
                    <details className="mt-4 rounded-xl border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] p-3" data-testid="shop-start-profile-more">
                      <summary className="t4t-focus flex min-h-[36px] cursor-pointer items-center text-sm font-medium underline">
                        Also on file — check anything that is off
                      </summary>
                      <label className="mt-3 block text-sm font-medium">
                        Address
                        <input
                          className={FIELD_CLASS}
                          autoComplete="street-address"
                          value={profile.address}
                          onChange={(event) => setProfile({ ...profile, address: event.target.value })}
                          placeholder="123 Main St W"
                          data-testid="shop-start-profile-address"
                        />
                      </label>
                      <label className="mt-3 block text-sm font-medium">
                        Phone a driver should call
                        <input
                          className={FIELD_CLASS}
                          type="tel"
                          inputMode="tel"
                          autoComplete="tel"
                          value={profile.phone}
                          onChange={(event) => setProfile({ ...profile, phone: event.target.value })}
                          placeholder="905 555 0100"
                          data-testid="shop-start-profile-phone"
                        />
                      </label>
                      <label className="mt-3 block text-sm font-medium">
                        Sets you can take on a normal day
                        <input
                          className={FIELD_CLASS}
                          inputMode="numeric"
                          value={profile.capacity ?? ""}
                          onChange={(event) => setProfile({ ...profile, capacity: event.target.value })}
                          placeholder="4"
                          data-testid="shop-start-profile-capacity"
                        />
                      </label>
                      <label className="mt-3 flex min-h-11 cursor-pointer items-center gap-2.5 text-sm font-medium">
                        <input
                          type="checkbox"
                          className="h-5 w-5 accent-[hsl(var(--t4t-cta))]"
                          checked={Boolean(profile.sells_used_tires)}
                          onChange={(event) => setProfile({ ...profile, sells_used_tires: event.target.checked })}
                          data-testid="shop-start-profile-used"
                        />
                        We also sell used tires
                      </label>
                    </details>
                  </section>
                )}

                <section className="rounded-2xl border bg-card p-4">
                  <p className="text-sm text-muted-foreground">
                    Two quick questions, both optional — tap a preset or type your own so we can do the math with your numbers instead of ours.
                  </p>
                  <label className="mt-4 block text-sm font-medium">
                    What does a set of four usually run, all in?
                    <div className="mt-2 flex flex-wrap gap-2">
                      {AVG_SET_PRESETS.map((val) => (
                        <button
                          key={val}
                          type="button"
                          onClick={() => setAvgSet(val)}
                          className={`t4t-focus inline-flex min-h-[38px] items-center rounded-xl border px-3 text-xs font-semibold ${
                            avgSet === val
                              ? "border-[hsl(var(--t4t-cta))] bg-[hsl(var(--t4t-wash-1))] text-[hsl(var(--t4t-cta))]"
                              : "border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] text-foreground"
                          }`}
                        >
                          ${val}
                        </button>
                      ))}
                    </div>
                    <input
                      className={FIELD_CLASS}
                      inputMode="decimal"
                      value={avgSet}
                      onChange={(event) => setAvgSet(event.target.value)}
                      placeholder="640"
                      data-testid="shop-start-avg-set"
                    />
                  </label>
                  <label className="mt-4 block text-sm font-medium">
                    How many extra sets a week would you like to add?
                    <div className="mt-2 flex flex-wrap gap-2">
                      {WANTED_SETS_PRESETS.map((val) => (
                        <button
                          key={val}
                          type="button"
                          onClick={() => setWantedSets(val)}
                          className={`t4t-focus inline-flex min-h-[38px] items-center rounded-xl border px-3 text-xs font-semibold ${
                            wantedSets === val
                              ? "border-[hsl(var(--t4t-cta))] bg-[hsl(var(--t4t-wash-1))] text-[hsl(var(--t4t-cta))]"
                              : "border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] text-foreground"
                          }`}
                        >
                          {val}/wk
                        </button>
                      ))}
                    </div>
                    <input
                      className={FIELD_CLASS}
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
                </section>

                <div className="flex flex-col gap-2.5 sm:flex-row sm:items-center">
                  <button type="submit" className="t4t-btn-primary t4t-focus min-h-12 w-full sm:w-auto" disabled={busy} data-testid="shop-start-numbers-submit">
                    {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <ArrowRight className="h-4 w-4" />}
                    Continue
                  </button>
                  <button type="button" className="t4t-focus min-h-12 w-full rounded-xl border border-[hsl(var(--t4t-hairline))] px-4 text-sm font-medium underline sm:w-auto sm:border-0" onClick={() => goTo(2)} data-testid="shop-start-skip">
                    Skip this
                  </button>
                </div>
              </form>
            )}

            {beat === 2 && (
              <div className="mt-5 space-y-5" data-testid="shop-start-beat-2">
                <p className="text-sm leading-relaxed text-muted-foreground">
                  {view.visibility && view.visibility.showing === false ? (
                    <>
                      One price, all in — tires, mounting, balancing, disposal and tax. We’ll hold it ready
                      while you add the missing detail: {view.visibility.reason}
                    </>
                  ) : (
                    <>
                      One price, all in — tires, mounting, balancing, disposal and tax. Put up a pair or
                      set already sitting on your rack — your first one goes up right away and stays fresh
                      for local drivers every day until it sells.
                    </>
                  )}
                </p>

                {view.local_demand?.sizes?.length > 0 && (
                  <div className="rounded-2xl border border-[hsl(var(--t4t-cta))]/35 bg-[hsl(var(--t4t-wash-1))] p-4" data-testid="shop-start-local-demand">
                    <p className="text-sm font-semibold text-foreground">
                      Drivers in {view.local_demand.city} already asking (last {view.local_demand.days} days)
                    </p>
                    <p className="mt-1 text-xs text-muted-foreground">
                      Real unmatched feelers in your city right now. Tap a size sitting on your rack to fill it in:
                    </p>
                    <div className="mt-3 flex flex-wrap gap-2">
                      {view.local_demand.sizes.map((item) => {
                        const active = form.tire_size.trim().toUpperCase() === item.tire_size.toUpperCase();
                        return (
                          <button
                            key={item.tire_size}
                            type="button"
                            onClick={() => setForm((current) => ({ ...current, tire_size: item.tire_size }))}
                            className={`t4t-focus t4t-price inline-flex min-h-[42px] items-center rounded-xl border px-3 text-xs font-semibold ${
                              active
                                ? "border-[hsl(var(--t4t-cta))] bg-[hsl(var(--t4t-cta))] text-white"
                                : "border-[hsl(var(--t4t-hairline))] bg-card text-foreground hover:border-[hsl(var(--t4t-cta))]"
                            }`}
                            data-testid={`shop-start-demand-${item.tire_size.replace("/", "-")}`}
                          >
                            {item.tire_size} &middot; {item.asked} asking
                          </button>
                        );
                      })}
                    </div>
                  </div>
                )}

                <p className="rounded-xl border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] px-3.5 py-2.5 text-xs leading-relaxed text-muted-foreground" data-testid="shop-start-visibility-disclosure">
                  Drivers searching that size in your city see your shop name, tire photos, and all-in price.
                  Your street address and phone number are shared only after a driver accepts a confirmed quote
                  and a visit is booked.
                </p>

                <form className="space-y-4 rounded-2xl border border-[hsl(var(--t4t-cta))]/35 bg-card p-4 shadow-[var(--t4t-shadow-card)] sm:p-5" onSubmit={submitOffer} data-testid="shop-start-offer-form">
                  {view.capacity && (
                    <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] px-3 py-2 text-xs" data-testid="shop-start-slot-progress">
                      <span className="font-semibold text-foreground">
                        4 featured rack slots (2 pairs + 2 sets of 4)
                      </span>
                      <span className="t4t-price font-semibold text-[hsl(var(--t4t-cta))]">
                        {view.capacity.used} / {view.capacity.limit} filled
                      </span>
                    </div>
                  )}

                  {/* 1. PHOTO-FIRST DROPZONE (Kijiji / Facebook Marketplace style) */}
                  <div className="rounded-2xl border-2 border-dashed border-[hsl(var(--t4t-cta))]/45 bg-[hsl(var(--t4t-wash-1))]/60 p-3.5">
                    <label className="t4t-focus flex min-h-[60px] cursor-pointer flex-col items-center justify-center gap-1 rounded-xl border border-[hsl(var(--t4t-hairline))] bg-card px-4 py-3 text-center">
                      <span className="inline-flex items-center gap-2 text-sm font-semibold text-foreground">
                        <ImagePlus className="h-5 w-5 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                        {selectedPhotos.length > 0
                          ? `Add more bay photos (${selectedPhotos.length}/11)`
                          : "Tap to snap or pick tire photos from your phone"}
                      </span>
                      <span className="text-[11px] text-muted-foreground">
                        3–6 photos (tread + sidewall size) help drivers say yes fast · GPS stripped automatically
                      </span>
                      <input
                        type="file"
                        accept="image/*"
                        multiple
                        className="sr-only"
                        onChange={(event) => {
                          addSelectedPhotos(event.target.files);
                          event.target.value = "";
                        }}
                        data-testid="shop-start-photos"
                      />
                    </label>
                    {selectedPhotos.length > 0 && (
                      <div className="mt-2.5">
                        <p className="text-xs font-semibold text-[hsl(var(--t4t-cta))]" data-testid="shop-start-photos-count">
                          {selectedPhotos.length} {selectedPhotos.length === 1 ? "photo" : "photos"} ready to upload with this offer.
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
                                {idx === 0 && (
                                  <span className="absolute bottom-1 left-1 rounded bg-black/75 px-1 py-0.5 text-[9px] font-semibold text-white">
                                    Cover
                                  </span>
                                )}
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

                  <div className="grid gap-3.5 sm:grid-cols-2">
                    <label className="block text-sm font-medium">
                      Pair or set
                      <select
                        className={FIELD_CLASS}
                        value={form.package_type}
                        onChange={(event) => setOfferField("package_type", event.target.value)}
                        data-testid="shop-start-package"
                      >
                        {PACKAGE_OPTIONS.map((option) => (
                          <option key={option.value} value={option.value}>{option.label}</option>
                        ))}
                      </select>
                    </label>
                    <label className="block text-sm font-medium">
                      New or used
                      <select
                        className={FIELD_CLASS}
                        value={form.condition}
                        onChange={(event) => setOfferField("condition", event.target.value)}
                        data-testid="shop-start-condition"
                      >
                        <option value="new">New (default)</option>
                        <option value="used">Used</option>
                      </select>
                      <span className="mt-1 block text-xs font-normal text-muted-foreground">
                        Mark Used if listing a used set — drivers who include used tires in search will see it.
                      </span>
                    </label>
                    <div className="sm:col-span-2">
                      <label className="block text-sm font-medium">
                        Size <span className="text-xs font-normal text-muted-foreground">(type 2055516 or tap below)</span>
                        <input
                          className={`${FIELD_CLASS} t4t-price font-semibold`}
                          autoCapitalize="characters"
                          value={form.tire_size}
                          onChange={(event) => setOfferField("tire_size", event.target.value)}
                          onBlur={() => {
                            if (form.tire_size.trim()) setOfferField("tire_size", formatTireSizeInput(form.tire_size));
                          }}
                          placeholder="205/55R16"
                          data-testid="shop-start-size"
                        />
                      </label>
                      <div className="mt-2 flex flex-wrap items-center gap-1.5">
                        <span className="text-[11px] font-medium text-muted-foreground">Common sizes:</span>
                        {COMMON_RACK_SIZES.map((sz) => (
                          <button
                            key={sz}
                            type="button"
                            onClick={() => setOfferField("tire_size", sz)}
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
                      <label className="block text-sm font-medium">
                        Brand
                        <input
                          className={FIELD_CLASS}
                          value={form.brand}
                          onChange={(event) => setOfferField("brand", event.target.value)}
                          placeholder="Michelin"
                          data-testid="shop-start-brand"
                        />
                      </label>
                      <div className="mt-2 flex flex-wrap gap-1.5">
                        {POPULAR_BRANDS.slice(0, 8).map((brand) => (
                          <button
                            key={brand}
                            type="button"
                            onClick={() => setOfferField("brand", brand)}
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
                      <label className="block text-sm font-medium">
                        All-in price for that {form.package_type === "pair" ? "pair" : "set"}
                        <input
                          className={`${FIELD_CLASS} t4t-price font-bold`}
                          inputMode="decimal"
                          value={form.price_all_in}
                          onChange={(event) => setOfferField("price_all_in", event.target.value)}
                          placeholder={form.package_type === "pair" ? "240" : "480"}
                          data-testid="shop-start-price"
                        />
                      </label>
                      {keepMath && (
                        <p className="mt-1.5 rounded-lg bg-[hsl(var(--t4t-wash-1))] px-2.5 py-1.5 text-xs font-medium text-foreground">
                          You keep <strong className="text-[hsl(var(--t4t-cta))]">{formatPrice(keepMath.keepCents)}</strong> after{" "}
                          {formatPrice(keepMath.feeCents)} flat fee (first 2 installs $0).
                        </p>
                      )}
                    </div>
                    <label className="block text-sm font-medium">
                      Tire type
                      <select
                        className={FIELD_CLASS}
                        value={form.tire_type}
                        onChange={(event) => setOfferField("tire_type", event.target.value)}
                        data-testid="shop-start-type"
                      >
                        {TIRE_TYPE_OPTIONS.map((option) => (
                          <option key={option.value} value={option.value}>{option.label}</option>
                        ))}
                      </select>
                    </label>
                    <div className="sm:col-span-2">
                      <label className="block text-sm font-medium">
                        Tread / rim note <span className="text-xs font-normal text-muted-foreground">(optional)</span>
                        <input
                          className={FIELD_CLASS}
                          value={form.availability_note}
                          onChange={(event) => setOfferField("availability_note", event.target.value)}
                          placeholder={form.condition === "used" ? 'e.g. 8/32" tread, matched set' : "e.g. In stock, same-day mount"}
                        />
                      </label>
                      <div className="mt-1.5 flex flex-wrap gap-1">
                        {(QUICK_NOTE_CHIPS[form.condition === "used" ? "used" : "new"] || QUICK_NOTE_CHIPS.new).map((chip) => (
                          <button
                            key={chip}
                            type="button"
                            onClick={() => setOfferField("availability_note", appendQuickNote(form.availability_note, chip))}
                            className="t4t-focus rounded-md border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] px-2 py-1 text-[11px] font-medium text-foreground hover:border-[hsl(var(--t4t-cta))]"
                          >
                            + {chip}
                          </button>
                        ))}
                      </div>
                    </div>
                  </div>

                  <details className="rounded-xl border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] px-3 py-2 text-xs">
                    <summary className="cursor-pointer font-medium text-muted-foreground">
                      Brand tier (auto-set to {form.brand_tier === "well_known" ? "Well-known" : "Lesser-known"})
                    </summary>
                    <select
                      className={FIELD_CLASS}
                      value={form.brand_tier}
                      onChange={(event) => {
                        setTierManual(true);
                        setOfferField("brand_tier", event.target.value);
                      }}
                      data-testid="shop-start-tier"
                    >
                      {TIER_OPTIONS.map((option) => (
                        <option key={option.value} value={option.value}>{option.label}</option>
                      ))}
                    </select>
                  </details>

                  <button type="submit" className="t4t-btn-primary t4t-focus min-h-12 w-full sm:w-auto" disabled={busy} data-testid="shop-start-offer-submit">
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
                    {view.preview.photos?.length > 0 && (
                      <div className="mt-3 flex flex-wrap gap-2" data-testid="shop-start-preview-photos">
                        {view.preview.photos.slice(0, 4).map((photo) => (
                          <img
                            key={photo.id}
                            src={photo.url}
                            alt={`${view.preview.brand} ${view.preview.tire_size}`}
                            className="h-16 w-16 rounded-lg border object-cover"
                          />
                        ))}
                      </div>
                    )}
                    <p className="mt-2 text-2xl font-bold">{formatPrice(view.preview.price_all_in_cents)} <span className="text-sm font-normal text-muted-foreground">all-in</span></p>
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
              <div className="mt-5 space-y-4" data-testid="shop-start-beat-3">
                <div className="rounded-2xl border bg-card p-5 space-y-3">
                  <p className="text-sm leading-relaxed text-muted-foreground">
                    No daily re-uploading and no deleting ads. While a pair or set is sitting on your rack,
                    it presents fresh to local drivers every day. Once a week we ask one question — is this
                    still your price? — and one tap answers it for every price you have.
                  </p>
                  <div className="grid gap-2.5 sm:grid-cols-2">
                    <div className="rounded-xl border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] p-3 text-xs">
                      <p className="flex items-center gap-1.5 font-semibold text-foreground">
                        <CheckCircle2 className="h-4 w-4 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                        Still on the rack?
                      </p>
                      <p className="mt-1 text-muted-foreground">Tap once a week — stays active every day without touching it.</p>
                    </div>
                    <div className="rounded-xl border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] p-3 text-xs">
                      <p className="flex items-center gap-1.5 font-semibold text-foreground">
                        <RefreshCw className="h-4 w-4 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                        Sold &amp; installed?
                      </p>
                      <p className="mt-1 text-muted-foreground">Tap Sold — reload to free the slot and drop in the next pair or set.</p>
                    </div>
                  </div>
                </div>
                <div className="flex flex-col gap-2.5 sm:flex-row sm:items-center">
                  <button type="button" className="t4t-btn-primary t4t-focus min-h-12 w-full sm:w-auto" disabled={busy} onClick={confirmAll} data-testid="shop-start-confirm-all">
                    {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <CheckCircle2 className="h-4 w-4" />}
                    These are still right — confirm all
                  </button>
                  <button type="button" className="t4t-focus min-h-12 w-full rounded-xl border border-[hsl(var(--t4t-hairline))] px-4 text-sm font-medium underline sm:w-auto sm:border-0" onClick={() => goTo(4)} data-testid="shop-start-next">
                    Next
                  </button>
                </div>
                <p className="text-xs leading-relaxed text-muted-foreground">
                  When a pair or set sells and gets installed, tap <strong>Sold — reload</strong> on your{" "}
                  <Link to={`/shop/${token}`} className="t4t-focus underline">prices page</Link> to free
                  the slot and drop in the next set that came in.
                </p>
              </div>
            )}

            {beat === 4 && (
              <div className="mt-5 space-y-5" data-testid="shop-start-beat-4">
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

                <div className="rounded-2xl border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] p-4" data-testid="shop-start-handoff">
                  <p className="text-sm font-semibold text-foreground">
                    Handing this off to someone at the counter?
                  </p>
                  <p className="mt-1 text-xs leading-relaxed text-muted-foreground">
                    Bookmark your private shop page on the counter phone or tablet — no login or password needed,
                    so whoever handles tires can snap photos or tap Confirm in seconds.
                  </p>
                  <button
                    type="button"
                    onClick={() => copyText(portalUrl, "Copied your private shop page link — text or bookmark it on the counter phone.")}
                    className="t4t-focus mt-3 inline-flex min-h-[44px] w-full items-center justify-center gap-2 rounded-xl border bg-card px-4 text-sm font-semibold sm:w-auto"
                    data-testid="shop-start-copy-portal"
                  >
                    <Copy className="h-4 w-4 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                    Copy shop link for counter phone
                  </button>
                </div>

                <div className="rounded-2xl border bg-[hsl(var(--t4t-wash-1))] p-5" data-testid="shop-start-terms">
                  <p className="text-xs font-semibold uppercase tracking-widest text-muted-foreground">
                    Your deal in plain terms
                  </p>
                  <p className="mt-2 text-sm font-medium text-foreground">
                    $0 listing fee · $0 monthly fee · $0 if nobody comes.
                  </p>
                  <p className="mt-1 text-sm text-muted-foreground">
                    Founding partner shops get their{" "}
                    <strong className="text-foreground">
                      first {view.terms?.founding_free_installs ?? 2} completed installs at $0 fee
                    </strong>{" "}
                    so you see real bay revenue first. After that, flat fee only when a driver we bring you
                    actually turns up and gets tires put on:{" "}
                    <strong>{formatPrice(view.terms?.fee_set_cents ?? 3500)}</strong> per set of four or{" "}
                    <strong>{formatPrice(view.terms?.fee_pair_cents ?? 2000)}</strong> per pair.
                  </p>
                  {view.driver_link ? (
                    <div className="mt-3 rounded-xl border border-[hsl(var(--t4t-hairline))] bg-card p-3" data-testid="shop-start-driver-link">
                      <p className="text-xs text-muted-foreground">
                        Your own customer link is always <strong className="text-foreground">$0 fee</strong>:
                      </p>
                      <p className="mt-1 break-all font-mono text-xs text-foreground">{view.driver_link}</p>
                      <button
                        type="button"
                        onClick={() => copyText(view.driver_link, "Copied your $0 own-customer link.")}
                        className="t4t-focus mt-2 inline-flex min-h-[38px] items-center gap-1.5 rounded-lg border bg-background px-3 text-xs font-semibold"
                      >
                        <Copy className="h-3.5 w-3.5" aria-hidden="true" />
                        Copy customer link
                      </button>
                    </div>
                  ) : view.shop?.city_public === false ? (
                    <p className="mt-3 rounded-xl border border-dashed border-[hsl(var(--t4t-hairline))] bg-card p-3 text-xs text-muted-foreground" data-testid="shop-start-driver-link-pending">
                      Your free $0 own-customer link activates as soon as {view.shop?.city || "your city"} opens to drivers — your posted sets are saved and ready.
                    </p>
                  ) : null}
                  <p className="mt-3 text-xs leading-relaxed text-muted-foreground">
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
                    className="t4t-focus mt-4 min-h-12 w-full rounded-xl border px-4 py-3 text-sm font-medium sm:w-auto"
                    disabled={busy}
                    onClick={toggleReminders}
                    data-testid="shop-start-reminders"
                  >
                    Reminder emails are {view.shop?.nudge_opt_in ?? true ? "on" : "off"} — turn them {view.shop?.nudge_opt_in ?? true ? "off" : "on"}
                  </button>
                </div>
                <Link to={`/shop/${token}`} className="t4t-btn-primary t4t-focus inline-flex min-h-12 w-full sm:w-auto" data-testid="shop-start-finish">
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
