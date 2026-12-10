import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowRight, CheckCircle2, Lock, Plus } from "lucide-react";
import { Seo } from "@/components/site/Seo";
import ShopSlots, { firstEmptySlot } from "@/components/shop/ShopSlots";
import { SHOP_STEPS } from "@/lib/shopSteps";
import { confirmAllOffers, confirmOffer, getShop, pauseOffer, restoreOffer, saveProfile, setQuiet, shopProblem } from "@/lib/shopApi";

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
 *
 * AG-0115 (shops first): the prices are a template of labelled slots (`components/shop/ShopSlots`),
 * two pairs and two sets of four, each with its own photos and a driver preview; the weekly
 * "Still right?" tap sits in the status card; "What drivers asked for" shows real request counts
 * with "Add it"; reminders and the listing count moved to the bottom, because they are settings,
 * not the weekly task. A reload keeps the page on screen instead of flashing the skeleton.
 */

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
} : null);

function DetailsCard({ token, profile, onSaved }) {
  const line = missingLine(profile);
  // Open from the first render when a line is the reason nothing shows: that is the visit where the
  // shop needs the form, not the list. A blank email hides no price, so it no longer opens all five
  // fields above the prices on a phone; it gets one field of its own instead (AG-0115).
  const gate = Boolean(profile && (!profile.has_capacity || !profile.has_address));
  const emailOnly = Boolean(profile && !gate && !profile.has_email);
  const [open, setOpen] = useState(gate);
  const [quickEmail, setQuickEmail] = useState("");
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
      if (Object.keys(edits).length === 0) {
        setOpen(false);
        return;
      }
      const result = await saveProfile(token, edits);
      setOpen(false);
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

  const saveQuickEmail = async (event) => {
    event.preventDefault();
    if (!quickEmail.trim()) return;
    setBusy(true);
    setProblem("");
    try {
      await saveProfile(token, { email: quickEmail.trim() });
      setQuickEmail("");
      onSaved("Saved. The one message a week now goes to that address.");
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
          {open ? "Close" : gate ? "Fill this in" : "Check or change"}
        </button>
      </div>

      {!open && emailOnly && (
        <form onSubmit={saveQuickEmail} className="mt-3 flex flex-col gap-2 sm:flex-row" data-testid="shop-details-email-quick">
          <label htmlFor="shop-quick-email" className="sr-only">The email for the one message a week</label>
          <input
            id="shop-quick-email"
            type="email"
            inputMode="email"
            autoComplete="email"
            value={quickEmail}
            onChange={(event) => setQuickEmail(event.target.value)}
            placeholder="shop@example.com"
            className="t4t-focus min-h-12 w-full rounded-xl border bg-background px-3 text-base"
            data-testid="shop-details-email-quick-input"
          />
          <button type="submit" disabled={busy || !quickEmail.trim()} className="t4t-btn-primary t4t-focus min-h-[48px] shrink-0 px-4 text-sm disabled:opacity-60" data-testid="shop-details-email-quick-save">
            {busy ? "Saving…" : "Save email"}
          </button>
        </form>
      )}
      {!open && problem && (
        <p className="mt-2 text-sm font-medium text-red-600" role="alert">{problem}</p>
      )}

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

export default function ShopPage() {
  const { token } = useParams();
  const [view, setView] = useState(null);
  const [loading, setLoading] = useState(true);
  const [problem, setProblem] = useState("");
  const [busyId, setBusyId] = useState("");
  const [notice, setNotice] = useState("");
  // Which empty slot is open, if any: set by tapping the slot, or by "Add it" on a demand line.
  const [openSlot, setOpenSlot] = useState(null);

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

  // A price's own action answers beside that price, not at the top of the page: the confirmation
  // used to render 393px above the viewport while the change panel stayed open, so the tap looked
  // ignored (AG-0124). The message is returned to the card that asked; page-level actions (the
  // weekly tap, the details form, reminders) keep the notice under the summary.
  const act = async (offer, fn, price) => {
    setBusyId(offer.id);
    setNotice("");
    try {
      const result = await fn(token, offer.id, price);
      load();
      return result.message || "";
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
  const demand = view?.demand || [];
  // What a driver can actually see, never the number of rows the shop has: a price waiting for the
  // desk or taken down is not showing to anyone, and "1 of 4" counted them as if it were (AG-0124).
  const showing = view?.visibility && view.visibility.showing === false ? 0 : (summary?.live || 0);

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
        {loading && !view && <div className="h-64 animate-pulse rounded-2xl border bg-muted" data-testid="shop-loading" />}

        {!view && !loading && problem && (
          <div className="rounded-2xl border bg-card p-6" data-testid="shop-problem">
            <h1 className="font-heading text-2xl font-bold tracking-tight">We can’t open this link</h1>
            <p className="mt-2 text-sm text-muted-foreground">{problem}</p>
          </div>
        )}

        {view && (
          <>
            <h1 className="font-heading text-3xl font-bold tracking-tight" data-testid="shop-heading">
              {shop.name}
            </h1>
            <p className="mt-1 text-sm text-muted-foreground" data-testid="shop-city">
              {shop.city} · prices checked {summary.window_days}-day window
            </p>

            {shop.onboarding_step !== undefined && shop.onboarding_step < 5 && (
              <Link
                to={`/shop/${token}/start`}
                className="t4t-focus mt-4 flex items-center justify-between rounded-2xl border border-dashed p-4 text-sm"
                data-testid="shop-start-banner"
              >
                <span>
                  {(() => {
                    // Four steps is only true before the first is done. Say where the shop is and
                    // which steps are behind it, so a shop that is nearly there is not told to start
                    // (AG-0124).
                    const at = Math.min(Math.max(shop.onboarding_step || 1, 1), SHOP_STEPS.length);
                    const current = SHOP_STEPS.find((item) => item.step === at) || SHOP_STEPS[0];
                    const done = SHOP_STEPS.filter((item) => item.step < at).map((item) => item.title);
                    return `You haven’t finished setting up. Step ${at} of ${SHOP_STEPS.length}: ${current.title}.${
                      done.length ? ` Done: ${done.join(", ")}.` : ""
                    }`;
                  })()}
                </span>
                <ArrowRight className="ml-3 h-4 w-4 shrink-0" />
              </Link>
            )}

            <section className="mt-4 rounded-2xl border bg-card p-4" data-testid="shop-summary">
              <p className="text-sm">
                {summary.total === 0 ? (
                  <span data-testid="shop-summary-empty">
                    No prices yet. Add your first pair or set of four below — one price is all it takes
                    to be on the site.
                  </span>
                ) : (
                  <>
                    <strong data-testid="shop-summary-live">{showing}</strong>{" "}
                    {showing === 1 ? "price is" : "prices are"} showing to drivers
                    {view.visibility && view.visibility.showing === false ? " yet" : ""}.
                  </>
                )}
                {summary.needs_confirmation > 0 && (
                  <>
                    {" "}
                    <strong data-testid="shop-summary-needing">{summary.needs_confirmation}</strong>{" "}
                    {summary.needs_confirmation === 1 ? "needs a tap" : "need a tap"} this week.
                  </>
                )}
              </p>
              {summary.needs_confirmation > 0 && (
                <button
                  type="button"
                  onClick={confirmAll}
                  disabled={busyId === "all"}
                  data-testid="shop-confirm-all"
                  className="t4t-btn-primary t4t-focus mt-3 w-full disabled:opacity-60 sm:w-auto"
                >
                  <CheckCircle2 className="h-5 w-5" aria-hidden="true" />
                  {busyId === "all"
                    ? "Confirming…"
                    : `Still right? Confirm ${summary.needs_confirmation === 1 ? "it" : `all ${summary.needs_confirmation}`}`}
                </button>
              )}
              {summary.needs_confirmation > 0 && (
                <p className="mt-1 text-xs text-muted-foreground">To change one price instead, tap “Change price” on that price below.</p>
              )}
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
              {/* One status sentence, not two: a just-saved price used to stack its "showing to
                  drivers now" confirmation on top of this line, roughly 200px of the same claim
                  before the demand card the page exists to show (AG-0124). */}
              {!notice && view.visibility && view.visibility.showing && summary.live > 0 && (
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
                    ? "Nothing is showing to drivers right now, because no price has been confirmed this week. The button above brings them back in one tap."
                    : "Nothing is showing to drivers right now."}
                </p>
              )}
            </section>

            {problem && (
              <p className="mt-3 rounded-xl border border-red-200 bg-red-50 p-3 text-sm font-medium text-red-700" role="alert" data-testid="shop-reload-problem">
                {problem}
              </p>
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

            {/* What drivers asked for: real request counts from this shop's city, never a padded
                number. Hidden entirely when there is nothing true to say (AG-0115). */}
            {demand.length > 0 && (
              <section className="mt-4 rounded-2xl border border-[hsl(var(--t4t-cta))]/30 bg-[hsl(var(--t4t-wash-1))] p-4" data-testid="shop-demand">
                <h2 className="font-heading text-lg font-semibold">What drivers asked for</h2>
                <ul className="mt-2 grid gap-3">
                  {demand.map((line) => {
                    const slot = firstEmptySlot(view, line.package_type);
                    return (
                      <li key={line.tire_size} className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between" data-testid={`shop-demand-${line.tire_size}`}>
                        <p className="text-sm">{line.line}</p>
                        {slot ? (
                          <button
                            type="button"
                            onClick={() => setOpenSlot({ packageType: line.package_type, number: slot, prefill: { tire_size: line.tire_size } })}
                            className="t4t-btn-primary t4t-focus min-h-[48px] shrink-0 px-4 text-sm"
                            data-testid={`shop-demand-add-${line.tire_size}`}
                          >
                            <Plus className="h-4 w-4" aria-hidden="true" />
                            Add it
                          </button>
                        ) : (
                          <p className="text-xs text-muted-foreground" data-testid={`shop-demand-full-${line.tire_size}`}>
                            Your {line.package_label.toLowerCase()} slots are full. Take one down to make room.
                          </p>
                        )}
                      </li>
                    );
                  })}
                </ul>
              </section>
            )}

            <ShopSlots
              token={token}
              view={view}
              busyId={busyId}
              onConfirm={(item, price) => act(item, confirmOffer, price)}
              onPause={(item) => act(item, pauseOffer)}
              onRestore={(item) => act(item, restoreOffer)}
              onReload={load}
              onNotice={setNotice}
              openSlot={openSlot}
              setOpenSlot={setOpenSlot}
            />

            <section className="mt-8 rounded-2xl border bg-card p-4" data-testid="shop-settings">
              <div className="flex items-center justify-between gap-3 rounded-xl border p-3">
                <div>
                  <p className="text-sm font-medium [text-wrap:pretty]">Remind me when a price needs a tap</p>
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

            <p className="mt-6 flex items-start gap-2 text-xs leading-relaxed text-muted-foreground">
              <Lock className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
              This link is private to your shop: anyone who has it can see and update these prices. If
              it was shared by mistake, ask us for a new one and the old link stops working.
            </p>
          </>
        )}
      </main>
    </div>
  );
}
