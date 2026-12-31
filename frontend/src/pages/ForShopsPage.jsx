import { useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  Camera,
  Check,
  CheckCircle2,
  Clock,
  Loader2,
  MapPin,
  RefreshCw,
  ShieldCheck,
  Smartphone,
  Wrench,
} from "lucide-react";
import { PageShell } from "@/components/site/PageShell";
import { focusQuietly } from "@/lib/landing";
import { Seo } from "@/components/site/Seo";
import { useSite } from "@/context/SiteContext";
import { submitShopApplication } from "@/lib/shopApi";

const LOOP_STEPS = [
  {
    icon: Camera,
    title: "Snap & post once — right from the bay",
    desc: "Pick the size, brand, new or used, your all-in installed price, and take a couple of phone photos. Under a minute, no desktop needed.",
  },
  {
    icon: RefreshCw,
    title: "Shown fresh daily — zero re-posting",
    desc: "No deleting and re-uploading every morning Monday to Thursday. While it sits on your rack, it presents fresh to local drivers every day with one weekly tap.",
  },
  {
    icon: MapPin,
    title: "Matched to local drivers already looking",
    desc: "Instead of waiting for someone to call or stumble on a classified ad, drivers putting out a feeler for that exact size are routed straight to your shop.",
  },
  {
    icon: Wrench,
    title: "Confirm, install, get paid — tap to reload",
    desc: "We check with your counter before anyone drives over. Drivers pay you directly at install. Sold that pair? Tap Sold — reload to drop in the next set.",
  },
];

const CAPACITY_PRESETS = ["2", "4", "6", "8", "12"];

const inputClass = (invalid) =>
  `t4t-focus mt-1 min-h-12 w-full rounded-xl border bg-background px-3.5 text-base ${
    invalid ? "border-destructive" : "border-[hsl(var(--input))]"
  }`;

export default function ForShopsPage() {
  const { config, previewState, cities } = useSite();

  // The jump link scrolls the browser to the form on its own, but leaves the cursor where it was.
  // Focus follows the reader so a keyboard or screen-reader user arrives at the form too; the focus
  // itself is quiet, so it does not pull the scroll a second time.
  const landOnApplyForm = () => {
    const target = document.getElementById("shop-apply-form");
    if (target) focusQuietly(target);
  };
  const indexable = Boolean(config?.site_indexing_enabled && !previewState);

  const [form, setForm] = useState({
    business_name: "",
    contact_name: "",
    email: "",
    phone: "",
    address: "",
    city_name: "",
    region: "",
    install_capacity_per_day: "",
    sells_used_tires: false,
    sample_inventory: "",
  });
  const [problems, setProblems] = useState({});
  const [generalError, setGeneralError] = useState("");
  const [busy, setBusy] = useState(false);
  const [submitted, setSubmitted] = useState(null);

  const set = (field, value) => {
    setForm((current) => ({ ...current, [field]: value }));
    setProblems((current) => {
      if (!current[field]) return current;
      const copy = { ...current };
      delete copy[field];
      return copy;
    });
  };

  const pickListedCity = (city) => {
    setForm((current) => ({
      ...current,
      city_name: city.name,
      region: city.province_code || current.region,
    }));
    setProblems((current) => {
      if (!current.city_name) return current;
      const copy = { ...current };
      delete copy.city_name;
      return copy;
    });
  };

  const onSubmit = async (event) => {
    event.preventDefault();
    setBusy(true);
    setProblems({});
    setGeneralError("");
    try {
      const payload = {
        ...form,
        install_capacity_per_day:
          String(form.install_capacity_per_day).trim() === ""
            ? null
            : Number(form.install_capacity_per_day),
      };
      const result = await submitShopApplication(payload);
      setSubmitted(result);
    } catch (error) {
      const detail = error?.response?.data?.detail;
      if (detail && typeof detail === "object" && detail.problems) {
        setProblems(detail.problems);
      } else if (typeof detail === "string" && detail.trim()) {
        setGeneralError(detail);
      } else {
        setGeneralError("We could not send your request right now. Check your connection and try again.");
      }
    } finally {
      setBusy(false);
    }
  };

  return (
    <PageShell>
      <Seo
        title="Partner tire shops — move pairs and sets on your racks"
        description="Post the pairs and sets sitting on your racks once with phone photos. Shown fresh daily to local drivers with $0 listing fee and $0 monthly fee."
        indexable={indexable}
        path="/for-shops"
      />

      <section className="t4t-container pt-5 sm:pt-10" data-testid="for-shops-page">
        <div className="rounded-[20px] border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] px-4 py-7 sm:px-10 sm:py-12 lg:px-12">
          <div className="grid items-center gap-8 lg:grid-cols-12 lg:gap-10">
            <div className="lg:col-span-7">
              <p className="inline-flex items-center gap-1.5 rounded-full border border-[hsl(var(--t4t-hairline))] bg-card px-3 py-1 text-xs font-semibold text-[hsl(var(--t4t-slate))]">
                <Smartphone className="h-3.5 w-3.5 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                Built to run from a shop phone &middot; No app or password
              </p>
              <h1 className="mt-4 text-balance text-[1.85rem] font-bold leading-[1.08] tracking-[-0.03em] sm:text-5xl" data-testid="for-shops-heading">
                Move the pairs and sets already sitting on your racks
              </h1>
              <p className="mt-4 text-pretty text-base leading-relaxed text-[hsl(var(--t4t-slate))] sm:text-lg">
                Every shop takes in good pairs and sets and waits for the right driver to call. Tires4Today
                puts them in front of local drivers already looking for that exact size — in any city,
                managed in 30 seconds from any phone at the counter, with zero re-posting and zero monthly fees.
              </p>
              <div className="mt-6 flex flex-col gap-3 sm:flex-row sm:items-center">
                <a
                  href="#shop-apply-form"
                  onClick={landOnApplyForm}
                  className="t4t-btn-primary t4t-focus min-h-12 w-full sm:w-auto"
                  data-testid="for-shops-jump-form"
                >
                  Request your shop link (60 sec)
                  <ArrowRight className="h-5 w-5" aria-hidden="true" />
                </a>
                <Link to="/access?mode=shop" className="t4t-btn-secondary t4t-focus min-h-12 w-full sm:w-auto" data-testid="for-shops-existing-signin">
                  Already a partner? Shop sign-in
                </Link>
              </div>
              <ul className="mt-5 grid grid-cols-1 gap-2 text-sm text-[hsl(var(--t4t-slate))] sm:flex sm:flex-wrap sm:gap-x-6 sm:gap-y-2">
                <li className="inline-flex items-center gap-2">
                  <Check className="h-4 w-4 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                  $0 listing fee &middot; $0 monthly fee
                </li>
                <li className="inline-flex items-center gap-2">
                  <Check className="h-4 w-4 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                  Pay only when a driver shows up &amp; installs
                </li>
                <li className="inline-flex items-center gap-2">
                  <Check className="h-4 w-4 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                  Open to independent shops in any location
                </li>
              </ul>
            </div>

            <figure
              className="overflow-hidden rounded-2xl border border-[hsl(var(--t4t-hairline))] bg-card p-2.5 shadow-[var(--t4t-shadow-card)] lg:col-span-5"
              data-testid="for-shops-visual-bay"
            >
              <img
                src="/images/for-shops/shop-desk-bay-lift.webp"
                alt="Illustration of a tire shop counter computer showing a confirmed tire booking alongside an open service bay with a car raised on a lift ready for installation"
                width={1152}
                height={864}
                loading="eager"
                className="aspect-[4/3] w-full rounded-xl object-cover"
              />
              <figcaption className="px-2 pb-1 pt-2.5 text-xs leading-relaxed text-[hsl(var(--t4t-slate))]">
                <strong className="font-semibold text-foreground">Confirmed at your counter first.</strong>{" "}
                We verify the tires and all-in price with your team before anyone drives over — so every car pulling onto your lift is already a sold job.
              </figcaption>
            </figure>
          </div>
        </div>
      </section>

      <section className="t4t-container pt-10 sm:pt-14" aria-labelledby="shop-loop-title">
        <div className="grid items-center gap-6 lg:grid-cols-2">
          <div className="max-w-2xl">
            <h2 id="shop-loop-title" className="text-balance text-2xl font-bold tracking-tight sm:text-3xl">
              Post once, show fresh every day, reload when it installs
            </h2>
            <p className="mt-2 text-pretty text-base text-[hsl(var(--t4t-slate))]">
              Designed so any counter person or bay tech can run it between customers without extra paperwork.
            </p>
          </div>
          <figure
            className="overflow-hidden rounded-2xl border border-[hsl(var(--t4t-hairline))] bg-card p-2.5 shadow-[var(--t4t-shadow-card)]"
            data-testid="for-shops-visual-loop"
          >
            <img
              src="/images/shops/shop-phone-snap-rack.webp"
              alt="Illustration of a smiling shop employee photographing a rack of four tires with a phone, the listing marked live"
              width={1152}
              height={864}
              loading="lazy"
              className="aspect-[4/3] w-full rounded-xl object-cover"
            />
            <figcaption className="px-2 pb-1 pt-2.5 text-xs leading-relaxed text-[hsl(var(--t4t-slate))]">
              <strong className="font-semibold text-foreground">Snap the rack, it’s live.</strong>{" "}
              A phone photo of the set you actually have is all a listing needs — the same thing you would post to Kijiji
              or Marketplace, minus the re-typing whenever the rack changes.
            </figcaption>
          </figure>
        </div>
        <ol className="mt-6 grid grid-cols-1 gap-3 sm:mt-8 sm:grid-cols-2 lg:grid-cols-4">
          {LOOP_STEPS.map(({ icon: Icon, title, desc }, index) => (
            <li key={title} className="rounded-2xl border border-[hsl(var(--t4t-hairline))] bg-card p-5">
              <div className="flex items-center justify-between">
                <span className="flex h-10 w-10 items-center justify-center rounded-xl border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))]">
                  <Icon className="h-5 w-5 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                </span>
                <span className="t4t-price text-xs font-semibold text-muted-foreground">
                  STEP {String(index + 1).padStart(2, "0")}
                </span>
              </div>
              <h3 className="mt-4 text-balance text-base font-semibold leading-snug">{title}</h3>
              <p className="mt-1.5 text-pretty text-sm leading-relaxed text-[hsl(var(--t4t-slate))]">{desc}</p>
            </li>
          ))}
        </ol>
      </section>

      <section className="t4t-container pt-10 sm:pt-14" aria-labelledby="shop-deal-title">
        <div className="grid gap-6 lg:grid-cols-12 lg:gap-8">
          <div className="order-2 space-y-4 lg:order-1 lg:col-span-5">
            <figure
              className="overflow-hidden rounded-2xl border border-[hsl(var(--t4t-hairline))] bg-card p-2.5 shadow-[var(--t4t-shadow-card)]"
              data-testid="for-shops-visual-arrival"
            >
              <img
                src="/images/for-shops/driver-phone-arrival-ref.webp"
                alt="Illustration of a smiling driver at a tire shop counter showing a smartphone with a verified Arrival Code reference for pickup and installation"
                width={1152}
                height={864}
                loading="lazy"
                className="aspect-[4/3] w-full rounded-xl object-cover"
              />
              <figcaption className="px-2 pb-1 pt-2.5 text-xs leading-relaxed text-[hsl(var(--t4t-slate))]">
                <strong className="font-semibold text-foreground">Clean counter handoff with zero guesswork.</strong>{" "}
                Every driver arrives with a verified Arrival Code and agreed all-in price on their phone. You install, they pay you directly — no POS integration or coupons.
              </figcaption>
            </figure>

            <div className="rounded-2xl border border-[hsl(var(--t4t-cta))]/30 bg-[hsl(var(--t4t-wash-1))] p-5 sm:p-6" data-testid="for-shops-delegate-card">
              <div className="flex items-center gap-2">
                <Clock className="h-4 w-4 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                <h2 className="text-base font-semibold text-foreground">Zero hassle for whoever runs the counter</h2>
              </div>
              <p className="mt-1.5 text-xs leading-relaxed text-[hsl(var(--t4t-slate))]">
                Handing this to a service advisor, counter lead, or bay tech? They don’t need training or another login:
              </p>
              <figure
                className="mt-3 overflow-hidden rounded-xl border border-[hsl(var(--t4t-cta))]/20 bg-card p-2"
                data-testid="for-shops-visual-confirm"
              >
                <img
                  src="/images/shops/shop-one-tap-confirm.webp"
                  alt="Illustration of a shop staff member holding a phone that shows a verified 225/65R17 tire request above a green confirm button"
                  width={1152}
                  height={864}
                  loading="lazy"
                  className="aspect-[4/3] w-full rounded-lg object-cover"
                />
              </figure>
              <ul className="mt-3 space-y-2.5 text-sm leading-relaxed text-[hsl(var(--t4t-slate))]">
                <li className="flex items-start gap-2">
                  <Check className="mt-0.5 h-4 w-4 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                  <span><strong className="text-foreground">One bookmarked link:</strong> Works on any phone or counter tablet — no app install, no password resets.</span>
                </li>
                <li className="flex items-start gap-2">
                  <Check className="mt-0.5 h-4 w-4 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                  <span><strong className="text-foreground">Phone photos handled automatically:</strong> Snap straight from the rack; we shrink photos and strip GPS/location metadata.</span>
                </li>
                <li className="flex items-start gap-2">
                  <Check className="mt-0.5 h-4 w-4 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                  <span><strong className="text-foreground">Under a minute a week:</strong> One tap confirms every active price for the week. One tap marks a sold set and reloads the slot.</span>
                </li>
              </ul>
            </div>

            <div className="rounded-2xl border border-[hsl(var(--t4t-hairline))] bg-card p-5 shadow-[var(--t4t-shadow-card)] sm:p-6">
              <h2 id="shop-deal-title" className="text-lg font-semibold">The deal in plain terms</h2>
              <ul className="mt-4 space-y-3 text-sm leading-relaxed text-[hsl(var(--t4t-slate))]">
                <li className="flex items-start gap-2.5">
                  <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                  <span>
                    <strong className="text-foreground">$0 to join, $0 a month, $0 if nobody comes.</strong>{" "}
                    Approved founding partner shops get their{" "}
                    <strong className="text-foreground">first 2 completed installs at $0 fee</strong> so you
                    see real bay revenue first. After that, a flat{" "}
                    <strong className="text-foreground">$35 per set of four</strong> (
                    <strong className="text-foreground">$20 per pair</strong>) — only when a driver we bring
                    you actually turns up and gets tires put on.
                  </span>
                </li>
                <li className="flex items-start gap-2.5">
                  <Check className="mt-0.5 h-4 w-4 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                  <span>
                    <strong className="text-foreground">Customers using your shop link are $0 fee at your shop.</strong>{" "}
                    Every onboarded shop gets its own direct customer link — share it on your website,
                    Google profile, or texts. If an attribution looks wrong, contact the desk for review.
                  </span>
                </li>
                <li className="flex items-start gap-2.5">
                  <Check className="mt-0.5 h-4 w-4 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                  <span>
                    <strong className="text-foreground">Your address stays private until booked.</strong>{" "}
                    Drivers searching your city see your local area (Verified Partner), tire photos, and all-in price. Your
                    shop name, street address, and phone number are released only after a driver accepts a confirmed
                    quote and we book the visit with an arrival reference.
                  </span>
                </li>
                <li className="flex items-start gap-2.5">
                  <Check className="mt-0.5 h-4 w-4 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                  <span>
                    <strong className="text-foreground">No lock-in, any location.</strong>{" "}
                    Whether your city is already open or you will be our first partner in town, pause any
                    price in one tap, or ask us to take your shop offline at any time.
                  </span>
                </li>
              </ul>
            </div>
          </div>

          <div id="shop-apply-form" className="order-1 lg:order-2 lg:col-span-7">
            {submitted ? (
              <div className="rounded-2xl border border-[hsl(var(--t4t-cta))]/40 bg-[hsl(var(--t4t-wash-1))] p-5 sm:p-8" data-testid="shop-apply-success">
                <div className="flex items-start gap-3">
                  <CheckCircle2 className="mt-0.5 h-6 w-6 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                  <div>
                    <h2 className="text-xl font-bold tracking-tight sm:text-2xl">
                      Onboarding request received
                    </h2>
                    <p className="mt-2 text-sm leading-relaxed text-foreground">
                      {submitted.message}
                    </p>
                  </div>
                </div>

                <dl className="mt-5 grid gap-2.5 rounded-xl border border-[hsl(var(--t4t-hairline))] bg-card p-4 text-sm">
                  <div className="flex flex-wrap justify-between gap-2">
                    <dt className="text-muted-foreground">Reference</dt>
                    <dd className="t4t-price font-semibold" data-testid="shop-apply-ref">
                      {submitted.application?.reference}
                    </dd>
                  </div>
                  <div className="flex flex-wrap justify-between gap-2">
                    <dt className="text-muted-foreground">Shop</dt>
                    <dd className="font-semibold">{submitted.application?.business_name}</dd>
                  </div>
                  <div className="flex flex-wrap justify-between gap-2">
                    <dt className="text-muted-foreground">Location</dt>
                    <dd className="font-semibold">
                      {[submitted.application?.city_name, submitted.application?.region].filter(Boolean).join(", ")}
                    </dd>
                  </div>
                  <div className="flex flex-wrap justify-between gap-2">
                    <dt className="text-muted-foreground">Private link will be sent to</dt>
                    <dd className="break-all font-semibold">{submitted.application?.email}</dd>
                  </div>
                </dl>

                {submitted.local_demand?.sizes?.length > 0 ? (
                  <div className="mt-4 rounded-xl border border-[hsl(var(--t4t-hairline))] bg-card p-4" data-testid="shop-apply-local-demand">
                    <p className="text-sm font-semibold text-foreground">
                      Local drivers in {submitted.local_demand.city} already asking (last {submitted.local_demand.days} days)
                    </p>
                    <p className="mt-1 text-xs text-[hsl(var(--t4t-slate))]">
                      Real unmatched tire requests in your city right now — great sizes to snap and post first once your link arrives:
                    </p>
                    <ul className="mt-3 flex flex-wrap gap-2">
                      {submitted.local_demand.sizes.map((item) => (
                        <li
                          key={item.tire_size}
                          className="t4t-price rounded-full border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] px-3 py-1.5 text-xs font-semibold text-foreground"
                        >
                          {item.tire_size} &middot; {item.asked} {item.asked === 1 ? "driver" : "drivers"}
                        </li>
                      ))}
                    </ul>
                  </div>
                ) : (
                  <p className="mt-4 text-sm leading-relaxed text-[hsl(var(--t4t-slate))]" data-testid="shop-apply-new-area-note">
                    {submitted.local_demand?.city_status === "new_area"
                      ? `You are helping open ${submitted.application?.city_name} on Tires4Today. As soon as we review your details, we will email your private shop link so anyone at your counter can post your first pair or set from a phone.`
                      : "As soon as our desk reviews your details, we will email your private onboarding link (no password needed) so anyone at your counter can put up your first pair or set with phone photos."}
                  </p>
                )}
              </div>
            ) : (
              <form
                onSubmit={onSubmit}
                noValidate
                className="rounded-2xl border border-[hsl(var(--t4t-hairline))] bg-card p-5 shadow-[var(--t4t-shadow-card)] sm:p-8"
                data-testid="shop-apply-form"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h2 className="text-xl font-bold tracking-tight sm:text-2xl">
                    Request your private shop link
                  </h2>
                  <span className="rounded-full bg-[hsl(var(--t4t-wash-1))] px-2.5 py-1 text-xs font-semibold text-[hsl(var(--t4t-cta))]">
                    3 quick fields required
                  </span>
                </div>
                <p className="mt-2 text-sm leading-relaxed text-[hsl(var(--t4t-slate))]">
                  No password, no contract, no card. Filling this out for the owner or counter team? Just drop
                  the shop name, the inbox that should receive the link, and your city.
                </p>

                <div className="mt-5 grid gap-4 sm:grid-cols-2">
                  <div className="sm:col-span-2">
                    <label htmlFor="apply-business" className="block text-sm font-semibold">
                      Shop name
                    </label>
                    <input
                      id="apply-business"
                      type="text"
                      autoComplete="organization"
                      enterKeyHint="next"
                      value={form.business_name}
                      onChange={(e) => set("business_name", e.target.value)}
                      placeholder="e.g. Main Street Tire & Auto"
                      className={inputClass(problems.business_name)}
                      data-testid="shop-apply-business"
                      required
                    />
                    {problems.business_name && (
                      <p className="mt-1 text-sm font-medium text-destructive" role="alert">{problems.business_name}</p>
                    )}
                  </div>

                  <div className="sm:col-span-2">
                    <label htmlFor="apply-email" className="block text-sm font-semibold">
                      Email for your private shop link
                    </label>
                    <input
                      id="apply-email"
                      type="email"
                      inputMode="email"
                      autoComplete="email"
                      enterKeyHint="next"
                      value={form.email}
                      onChange={(e) => set("email", e.target.value)}
                      placeholder="counter@yourshop.ca"
                      className={inputClass(problems.email)}
                      data-testid="shop-apply-email"
                      required
                    />
                    <span className="mt-1 block text-xs text-[hsl(var(--t4t-slate))]">
                      Can be the owner’s email or the counter inbox — whoever handles the link.
                    </span>
                    {problems.email && (
                      <p className="mt-1 text-sm font-medium text-destructive" role="alert">{problems.email}</p>
                    )}
                  </div>

                  <div>
                    <label htmlFor="apply-city" className="block text-sm font-semibold">
                      City or town (any location)
                    </label>
                    <input
                      id="apply-city"
                      type="text"
                      autoComplete="address-level2"
                      enterKeyHint="next"
                      value={form.city_name}
                      onChange={(e) => set("city_name", e.target.value)}
                      placeholder="e.g. Hamilton, Calgary, London..."
                      className={inputClass(problems.city_name)}
                      data-testid="shop-apply-city"
                      required
                    />
                    {problems.city_name && (
                      <p className="mt-1 text-sm font-medium text-destructive" role="alert">{problems.city_name}</p>
                    )}
                    {cities.length > 0 && (
                      <div className="mt-2.5 flex flex-wrap items-center gap-1.5">
                        <span className="text-xs text-[hsl(var(--t4t-slate))]">Quick pick:</span>
                        {cities.slice(0, 6).map((c) => {
                          const active = form.city_name.trim().toLowerCase() === c.name.toLowerCase();
                          return (
                            <button
                              key={c.slug}
                              type="button"
                              onClick={() => pickListedCity(c)}
                              className={`t4t-focus inline-flex min-h-[36px] items-center rounded-full border px-3 text-xs font-semibold ${
                                active
                                  ? "border-[hsl(var(--t4t-cta))] bg-[hsl(var(--t4t-wash-1))] text-[hsl(var(--t4t-cta))]"
                                  : "border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] text-foreground hover:border-[hsl(var(--t4t-cta))]"
                              }`}
                            >
                              {c.name}
                            </button>
                          );
                        })}
                      </div>
                    )}
                  </div>

                  <div>
                    <label htmlFor="apply-region" className="block text-sm font-semibold">
                      Province / State <span className="font-normal text-muted-foreground">(optional)</span>
                    </label>
                    <input
                      id="apply-region"
                      type="text"
                      autoComplete="address-level1"
                      enterKeyHint="next"
                      value={form.region}
                      onChange={(e) => set("region", e.target.value)}
                      placeholder="e.g. ON, AB, BC"
                      className={inputClass(problems.region)}
                      data-testid="shop-apply-region"
                    />
                  </div>
                </div>

                <div className="mt-6 border-t border-[hsl(var(--t4t-hairline))] pt-5">
                  <p className="text-xs font-semibold uppercase tracking-[0.08em] text-[hsl(var(--t4t-slate))]">
                    Optional details — skip for now or fill in 20 seconds
                  </p>
                  <div className="mt-3.5 grid gap-4 sm:grid-cols-2">
                    <div>
                      <label htmlFor="apply-contact" className="block text-sm font-semibold">
                        Your name
                      </label>
                      <input
                        id="apply-contact"
                        type="text"
                        autoComplete="name"
                        enterKeyHint="next"
                        value={form.contact_name}
                        onChange={(e) => set("contact_name", e.target.value)}
                        placeholder="Who should we ask for?"
                        className={inputClass(problems.contact_name)}
                        data-testid="shop-apply-contact"
                      />
                    </div>

                    <div>
                      <label htmlFor="apply-phone" className="block text-sm font-semibold">
                        Shop phone
                      </label>
                      <input
                        id="apply-phone"
                        type="tel"
                        inputMode="tel"
                        autoComplete="tel"
                        enterKeyHint="next"
                        value={form.phone}
                        onChange={(e) => set("phone", e.target.value)}
                        placeholder="(905) 555-0100"
                        className={inputClass(problems.phone)}
                        data-testid="shop-apply-phone"
                      />
                      {problems.phone && (
                        <p className="mt-1 text-sm font-medium text-destructive" role="alert">{problems.phone}</p>
                      )}
                    </div>

                    <div className="sm:col-span-2">
                      <label htmlFor="apply-capacity" className="block text-sm font-semibold">
                        Extra installs you can take per day
                      </label>
                      <div className="mt-2 flex flex-wrap gap-2">
                        {CAPACITY_PRESETS.map((n) => {
                          const active = String(form.install_capacity_per_day) === n;
                          return (
                            <button
                              key={n}
                              type="button"
                              onClick={() => set("install_capacity_per_day", n)}
                              className={`t4t-focus inline-flex min-h-[40px] min-w-[48px] items-center justify-center rounded-xl border px-3 text-sm font-semibold ${
                                active
                                  ? "border-[hsl(var(--t4t-cta))] bg-[hsl(var(--t4t-wash-1))] text-[hsl(var(--t4t-cta))]"
                                  : "border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] text-foreground"
                              }`}
                            >
                              {n}/day
                            </button>
                          );
                        })}
                      </div>
                      <input
                        id="apply-capacity"
                        inputMode="numeric"
                        value={form.install_capacity_per_day}
                        onChange={(e) => set("install_capacity_per_day", e.target.value)}
                        placeholder="Or type any number (e.g. 4)"
                        className={inputClass(problems.install_capacity_per_day)}
                        data-testid="shop-apply-capacity"
                      />
                      {problems.install_capacity_per_day && (
                        <p className="mt-1 text-sm font-medium text-destructive" role="alert">
                          {problems.install_capacity_per_day}
                        </p>
                      )}
                    </div>

                    <div className="sm:col-span-2">
                      <label htmlFor="apply-address" className="block text-sm font-semibold">
                        Street address <span className="font-normal text-muted-foreground">(private until booked)</span>
                      </label>
                      <input
                        id="apply-address"
                        type="text"
                        autoComplete="street-address"
                        enterKeyHint="next"
                        value={form.address}
                        onChange={(e) => set("address", e.target.value)}
                        placeholder="123 Main St W"
                        className={inputClass(problems.address)}
                        data-testid="shop-apply-address"
                      />
                    </div>

                    <div className="sm:col-span-2">
                      <label htmlFor="apply-inventory" className="block text-sm font-semibold">
                        Pairs or sets on your racks right now
                      </label>
                      <textarea
                        id="apply-inventory"
                        rows={2}
                        maxLength={800}
                        value={form.sample_inventory}
                        onChange={(e) => set("sample_inventory", e.target.value)}
                        placeholder="e.g. 205/55R16 Michelin pair (used), 225/65R17 Bridgestone set of 4"
                        className="t4t-focus mt-1 w-full resize-y rounded-xl border border-[hsl(var(--input))] bg-background p-3 text-base"
                        data-testid="shop-apply-inventory"
                      />
                    </div>

                    <div className="sm:col-span-2">
                      <label className="flex min-h-12 cursor-pointer items-center gap-3 rounded-xl border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] px-3.5 text-sm font-medium">
                        <input
                          type="checkbox"
                          className="h-5 w-5 shrink-0 accent-[hsl(var(--t4t-cta))]"
                          checked={form.sells_used_tires}
                          onChange={(e) => set("sells_used_tires", e.target.checked)}
                          data-testid="shop-apply-used"
                        />
                        We stock used pairs or sets as well as new tires
                      </label>
                    </div>
                  </div>
                </div>

                {generalError && (
                  <p className="mt-4 rounded-xl border border-destructive/40 bg-destructive/5 p-3 text-sm font-medium text-destructive" role="alert" data-testid="shop-apply-error">
                    {generalError}
                  </p>
                )}

                <div className="mt-6 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                  <button
                    type="submit"
                    disabled={busy}
                    className="t4t-btn-primary t4t-focus min-h-12 w-full sm:w-auto"
                    data-testid="shop-apply-submit"
                  >
                    {busy ? (
                      <>
                        <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                        Sending request…
                      </>
                    ) : (
                      <>
                        Request my shop link
                        <ArrowRight className="h-4 w-4" aria-hidden="true" />
                      </>
                    )}
                  </button>
                  <p className="text-center text-xs text-[hsl(var(--t4t-slate))] sm:text-left">
                    $0 upfront &middot; No password &middot; Cancel any time
                  </p>
                </div>
              </form>
            )}
          </div>
        </div>
      </section>
    </PageShell>
  );
}
