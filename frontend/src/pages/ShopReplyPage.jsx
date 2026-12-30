import { useCallback, useEffect, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { CheckCircle2, CircleSlash, RefreshCw, ThumbsUp } from "lucide-react";
import { Seo } from "@/components/site/Seo";
import { answerShopReply, getShopReply, shopReplyProblem } from "@/lib/shopReplyApi";

/**
 * The shop's answer to an ask, opened from the link in the email (AG-0037).
 *
 * What this page may do, per ROADMAP.md section 1a: record that the shop still has the set at the
 * listed price, that it has something different, or that it has gone. What it must never do: promise
 * the driver an appointment, take a payment, or publish a price onto the site. Confirming here only
 * tells us what the shop said; the driver is messaged by a person afterwards.
 *
 * Opening the link reads and nothing else, because corporate mail scanners open links before the
 * shop does. The choice in the URL only preselects; the tap on the button records it.
 */

const CHOICE_ICONS = {
  confirmed: CheckCircle2,
  alternative: RefreshCw,
  unavailable: CircleSlash,
};

const money = (cents) =>
  typeof cents === "number" ? `$${(cents / 100).toLocaleString("en-CA", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}` : "";

const shortChoice = { yes: "confirmed", change: "alternative", gone: "unavailable" };

function Row({ label, value, testId }) {
  if (!value) return null;
  return (
    <div className="flex items-baseline justify-between gap-4 border-b py-3 last:border-b-0">
      <dt className="text-sm text-muted-foreground">{label}</dt>
      <dd className="text-right text-sm font-medium" data-testid={testId}>{value}</dd>
    </div>
  );
}

export default function ShopReplyPage() {
  const { token } = useParams();
  const [params] = useSearchParams();
  const preselected = shortChoice[params.get("choice")] || "";

  const [state, setState] = useState(null);
  const [loading, setLoading] = useState(true);
  const [problem, setProblem] = useState("");
  const [choice, setChoice] = useState(preselected);
  const [note, setNote] = useState("");
  const [window, setWindow] = useState("");
  const [price, setPrice] = useState("");
  const [adjustPrice, setAdjustPrice] = useState(false);
  const [sending, setSending] = useState(false);
  const [sendProblem, setSendProblem] = useState("");
  const [confirmRetraction, setConfirmRetraction] = useState(false);

  const load = useCallback(() => {
    let live = true;
    setLoading(true);
    setProblem("");
    getShopReply(token)
      .then((data) => { if (live) setState(data); })
      .catch((error) => { if (live) setProblem(shopReplyProblem(error)); })
      .finally(() => { if (live) setLoading(false); });
    return () => { live = false; };
  }, [token]);

  useEffect(() => load(), [load]);

  const offer = state?.offer;
  const request = state?.request;

  const send = (event) => {
    event.preventDefault();
    if (!choice) return;
    const body = { outcome: choice };
    // The browser blocks an empty required field, but the rule belongs here too: a "different set"
    // with no sentence is not an option the driver can act on, and a "yes" with no price is not one.
    if (choice === "alternative") {
      if (!note.trim()) {
        setSendProblem("Add a line about what you can do instead.");
        return;
      }
      body.note = note.trim();
    }
    if (choice === "confirmed" && window) body.window = window;
    if (choice === "confirmed" && (state?.price_required || (adjustPrice && price.trim()))) {
      const cents = Math.round(parseFloat(price.replace(/[^0-9.]/g, "")) * 100);
      if (!Number.isFinite(cents) || cents <= 0) {
        setSendProblem("Add the all-in installed price so the driver has a number.");
        return;
      }
      body.price_all_in_cents = cents;
    }
    setSending(true);
    setSendProblem("");
    answerShopReply(token, body)
      .then((data) => setState(data))
      .catch((error) => {
        setSendProblem(shopReplyProblem(error));
        // The refusal may be about state (somebody answered already), so re-read it.
        load();
      })
      .finally(() => setSending(false));
  };

  const answered = state?.answer;
  const Icon = answered ? CHOICE_ICONS[answered.outcome] || CheckCircle2 : CheckCircle2;

  const retract = async () => {
    setSending(true);
    setSendProblem("");
    try {
      const data = await answerShopReply(token, { outcome: "unavailable", retract_confirmed: true });
      setState(data);
      setConfirmRetraction(false);
    } catch (error) {
      setSendProblem(shopReplyProblem(error));
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="min-h-screen bg-background" data-testid="shop-reply-page">
      <Seo title="Answer a tire request" indexable={false} />
      <header className="border-b bg-background">
        <div className="t4t-container flex h-16 items-center justify-between">
          <Link to="/" className="t4t-focus rounded-md font-heading text-xl font-bold tracking-tight" data-testid="reply-wordmark">
            Tires<span className="text-[hsl(var(--t4t-cta))]">4</span>Today
          </Link>
          {state?.reference && (
            <span className="text-xs text-muted-foreground" data-testid="reply-reference">
              Request {state.reference}
            </span>
          )}
        </div>
      </header>

      <main className="t4t-container max-w-2xl py-10">
        {loading && (
          <div className="h-64 animate-pulse rounded-2xl border bg-muted" data-testid="reply-loading" />
        )}

        {!loading && problem && (
          <div className="rounded-2xl border bg-card p-6" data-testid="reply-problem">
            <h1 className="font-heading text-2xl font-bold tracking-tight">We can’t open this link</h1>
            <p className="mt-2 text-sm text-muted-foreground">{problem}</p>
            <p className="mt-4 text-sm">Reply to the email and Sam will send a fresh one.</p>
          </div>
        )}

        {!loading && state && (
          <>
            <h1 className="font-heading text-3xl font-bold tracking-tight" data-testid="reply-heading">
              {state.state === "answered" ? "Thanks — that’s recorded"
                : state.state === "closed" ? "This request is closed" : "Still have these tires?"}
            </h1>
            <p className="mt-2 text-sm text-muted-foreground" data-testid="reply-intro">
              {state.state === "answered"
                ? "Your recorded answer is shown below. If it changes, update it or contact the desk."
                : state.state === "closed"
                  ? "Nothing more to answer on this one. Reply to the email if you think that is wrong."
                  : `A driver near ${state.city} is asking about a set we have listed with you. One tap is enough.`}
            </p>

            <section className="mt-6 rounded-2xl border bg-card p-6" aria-labelledby="reply-set">
              <h2 id="reply-set" className="font-heading text-lg font-semibold">The ask</h2>
              <dl className="mt-2">
                <Row label="Set" value={offer?.label || request?.need} testId="reply-set-line" />
                <Row label="Vehicle" value={request?.vehicle} testId="reply-vehicle" />
                <Row label="Condition" value={offer?.condition} testId="reply-condition" />
                <Row
                  label="Tire size"
                  value={request?.tire_size
                    ? `${request.tire_size}${request.tire_size_source === "manual" ? " (driver typed)" : ""}`
                    : ""}
                  testId="reply-size"
                />
                <Row label="Timing" value={request?.timing} testId="reply-timing" />
                <Row label="Driver’s budget" value={request?.budget} testId="reply-budget" />
              </dl>
              {offer?.price_display && (
                <p className="mt-4 flex items-baseline gap-2">
                  <span className="font-heading text-3xl font-bold" data-testid="reply-price">{offer.price_display}</span>
                  <span className="text-sm text-muted-foreground">the price we have listed for you</span>
                </p>
              )}
              {offer?.all_in && (
                <p className="mt-2 text-sm text-muted-foreground" data-testid="reply-all-in">{offer.all_in}</p>
              )}
            </section>

            {answered && (
              <section className="mt-4 rounded-2xl border border-[hsl(var(--t4t-cta))] bg-card p-6" data-testid="reply-answer">
                <p className="flex items-center gap-2 font-semibold">
                  <Icon className="h-5 w-5 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                  {answered.label}
                </p>
                {answered.window && (
                  <p className="mt-2 text-sm" data-testid="reply-window-saved">
                    You said they could come {answered.window}. The desk will pass that on.
                  </p>
                )}
                {answered.note && (
                  <p className="mt-2 text-sm text-muted-foreground" data-testid="reply-answer-note">{answered.note}</p>
                )}
                <p className="mt-2 text-sm text-muted-foreground">
                  {answered.counts_as_confirmation
                    ? "Your answer is recorded. The desk will follow up with the driver. The driver pays you in person."
                    : answered.outcome === "unavailable"
                      ? "We recorded that these tires are gone. The desk will review other options and follow up."
                      : "The desk will review the different set before offering it to the driver."}
                </p>
                {state.can_retract && (
                  <div className="mt-4">
                    {!confirmRetraction ? (
                      <button type="button" className="t4t-btn-secondary t4t-focus"
                        onClick={() => setConfirmRetraction(true)} data-testid="reply-retract">
                        These tires are no longer available
                      </button>
                    ) : (
                      <div>
                        <p className="text-sm">Withdraw your earlier yes? The desk must follow up with the driver.</p>
                        <button type="button" className="t4t-btn-primary t4t-focus mt-2"
                          onClick={retract} disabled={sending} data-testid="reply-retract-confirm">
                          {sending ? "Recording…" : "Yes, they are gone"}
                        </button>
                        <button type="button" className="t4t-btn-secondary t4t-focus mt-2 ml-2"
                          onClick={() => setConfirmRetraction(false)} disabled={sending}>Keep my yes</button>
                      </div>
                    )}
                    {sendProblem && <p role="alert" className="mt-2 text-sm text-destructive">{sendProblem}</p>}
                  </div>
                )}
              </section>
            )}

            {state.can_answer && (
              <form className="mt-4 rounded-2xl border bg-card p-6" onSubmit={send} data-testid="reply-form">
                <h2 className="font-heading text-lg font-semibold">Your answer</h2>
                <div className="mt-3 space-y-2">
                  {state.choices.map((item) => {
                    const ChoiceIcon = CHOICE_ICONS[item.outcome] || CheckCircle2;
                    const active = choice === item.outcome;
                    return (
                      <button
                        key={item.outcome}
                        type="button"
                        onClick={() => setChoice(item.outcome)}
                        aria-pressed={active}
                        className={`t4t-focus flex w-full items-start gap-3 rounded-xl border p-4 text-left transition ${
                          active ? "border-[hsl(var(--t4t-cta))] bg-muted" : "bg-background hover:bg-muted"
                        }`}
                        data-testid={`reply-choice-${item.outcome}`}
                      >
                        <ChoiceIcon className="mt-0.5 h-5 w-5 shrink-0" aria-hidden="true" />
                        <span>
                          <span className="block text-sm font-semibold">{item.label}</span>
                          <span className="mt-0.5 block text-xs text-muted-foreground">{item.hint}</span>
                        </span>
                      </button>
                    );
                  })}
                </div>

                {choice === "confirmed" && state.windows?.length > 0 && (
                  <div className="mt-4" data-testid="reply-windows">
                    <p className="text-sm font-medium">
                      When could they come? <span className="font-normal text-muted-foreground">Optional.</span>
                    </p>
                    <div className="mt-2 flex flex-wrap gap-2">
                      {state.windows.map((item) => (
                        <button
                          key={item.key}
                          type="button"
                          onClick={() => setWindow(window === item.key ? "" : item.key)}
                          aria-pressed={window === item.key}
                          className={`t4t-focus rounded-full border px-3 py-1.5 text-xs ${
                            window === item.key ? "border-[hsl(var(--t4t-cta))] bg-muted font-semibold" : "bg-background hover:bg-muted"
                          }`}
                          data-testid={`reply-window-${item.key}`}
                        >
                          {item.label}
                        </button>
                      ))}
                    </div>
                  </div>
                )}

                {choice === "alternative" && (
                  <label className="mt-4 block text-sm font-medium" htmlFor="reply-note">
                    What can you do instead?
                    <textarea
                      id="reply-note"
                      value={note}
                      onChange={(event) => setNote(event.target.value)}
                      rows={3}
                      required
                      className="t4t-focus mt-1 w-full rounded-md border bg-background p-3 text-sm"
                      placeholder="A brand, a size or a price — one line is enough."
                      data-testid="reply-note-input"
                    />
                  </label>
                )}

                {choice === "confirmed" && !state.price_required && offer?.price_all_in_cents && (
                  <div className="mt-3">
                    <button
                      type="button"
                      onClick={() => {
                        setAdjustPrice((cur) => !cur);
                        if (adjustPrice) setPrice("");
                      }}
                      className="t4t-focus text-xs font-medium text-[hsl(var(--t4t-cta))] underline underline-offset-4"
                      data-testid="reply-adjust-price-toggle"
                    >
                      {adjustPrice ? "Use listed price instead" : "Price changed slightly? Update all-in price"}
                    </button>
                  </div>
                )}

                {choice === "confirmed" && (state.price_required || adjustPrice) && (
                  <label className="mt-4 block text-sm font-medium" htmlFor="reply-price-input">
                    {state.price_required
                      ? "All-in installed price, taxes and disposal included"
                      : "Updated all-in installed price, taxes and disposal included"}
                    <input
                      id="reply-price-input"
                      value={price}
                      onChange={(event) => setPrice(event.target.value)}
                      inputMode="decimal"
                      required={state.price_required}
                      className="t4t-focus mt-1 w-full rounded-md border bg-background p-3 text-sm"
                      placeholder={offer?.price_all_in_cents ? (offer.price_all_in_cents / 100).toFixed(2) : "520.00"}
                      data-testid="reply-price-input"
                    />
                  </label>
                )}

                <button
                  type="submit"
                  disabled={!choice || sending}
                  className="t4t-btn-primary t4t-focus mt-4 w-full min-h-[48px] disabled:opacity-60"
                  data-testid="reply-submit"
                >
                  {sending ? "Sending…" : "Send my answer"}
                </button>
                {sendProblem && (
                  <p className="mt-2 text-sm font-medium text-red-600" role="alert" data-testid="reply-send-problem">
                    {sendProblem}
                  </p>
                )}
                <p className="mt-3 text-xs text-muted-foreground">
                  This answers one request. It takes no payment and books nothing — the driver pays you
                  when they come in.
                </p>
              </form>
            )}

            <p className="mt-6 flex items-center gap-2 text-xs text-muted-foreground">
              <ThumbsUp className="h-3.5 w-3.5" aria-hidden="true" />
              {money(offer?.price_all_in_cents) && offer?.price_all_in_cents
                ? `You are answering about the ${money(offer.price_all_in_cents)} set above.`
                : "You are answering about the request above."}
            </p>
          </>
        )}
      </main>
    </div>
  );
}
