import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { adminAskMessage, adminDesk, adminRunReceipts, adminSendReceipt } from "@/lib/deskApi";
import AdminNav from "@/components/admin/AdminNav";
import ConversionPanel from "@/components/admin/ConversionPanel";
import EmailPanel from "@/components/admin/EmailPanel";
import { readAdminToken } from "@/lib/adminSession";

const msg = (error) => {
  const detail = error?.response?.data?.detail;
  if (error?.response?.status === 401) return "Admin token rejected.";
  return Array.isArray(detail) ? detail.join(" ") : typeof detail === "string" ? detail : "Request failed.";
};

const money = (cents) => (typeof cents === "number" ? `$${(cents / 100).toLocaleString(undefined, { maximumFractionDigits: 0 })}` : "");
const clock = (minutes) => {
  if (minutes === null || minutes === undefined) return "";
  if (minutes < 60) return `${minutes}m`;
  const hours = Math.floor(minutes / 60);
  return hours < 24 ? `${hours}h` : `${Math.floor(hours / 24)}d`;
};

const input = "t4t-focus min-h-11 w-full rounded-lg border bg-background px-3 text-base";

function Count({ value, label, tone = "" }) {
  return (
    <div className={`rounded-xl border px-3 py-2 ${tone || "border-muted"}`}>
      <div className="text-2xl font-semibold tabular-nums" data-testid="desk-count-value">{value}</div>
      <div className="text-xs uppercase tracking-wide text-muted-foreground">{label}</div>
    </div>
  );
}

function Section({ title, note, children, testId }) {
  return (
    <section className="mt-8" data-testid={testId}>
      <h2 className="text-lg font-semibold">{title}</h2>
      {note ? <p className="mt-1 max-w-2xl text-sm text-muted-foreground">{note}</p> : null}
      <div className="mt-3 space-y-2">{children}</div>
    </section>
  );
}

// The operator's day. Not a dashboard: a short ordered list of things that turn into appointments, in
// the order they expire. Everything read-only except copying the words to send and sending the
// receipts that are owed - a lead is still changed on its own panel, in one place.
export default function AdminDeskPage() {
  // The token is the tab's session now, verified once by the gate before this screen loads.
  const [token] = useState(readAdminToken);
  const [city, setCity] = useState("");
  const [day, setDay] = useState(null);
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [copied, setCopied] = useState("");
  const [receiptResult, setReceiptResult] = useState(null);

  const load = useCallback(async () => {
    if (!token) {
      setNotice("Enter the admin token to open the desk.");
      return;
    }
    setBusy(true);
    setNotice("");
    try {
      setDay(await adminDesk(token, city));
    } catch (error) {
      setNotice(msg(error));
    } finally {
      setBusy(false);
    }
  }, [token, city]);

  // A signed-in tab opens on the day's work. The operator arrives at 8am to answers, not to a form:
  // the button below stays as a refresh, not as the way in.
  useEffect(() => {
    if (token) load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (day && token) load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [city]);

  const copyAsk = async (item) => {
    try {
      const shopId = item.recommended?.shop_id || "";
      const message = await adminAskMessage(token, item.lead_id, shopId);
      const text = message?.text || "";
      if (navigator.clipboard?.writeText) await navigator.clipboard.writeText(text);
      setCopied(item.lead_id);
      setNotice(`Copied the words for ${message?.shop_name || "this shop"}. Send them however you like.`);
    } catch (error) {
      setNotice(msg(error));
    }
  };

  const sendReceipts = async () => {
    setBusy(true);
    setNotice("");
    try {
      const result = await adminRunReceipts(token, city, true);
      setReceiptResult(result);
      await load();
      // The notice is set after the reload, because loading clears it.
      setNotice(result.sent_count
        ? `Sent ${result.sent_count} receipt${result.sent_count === 1 ? "" : "s"}.`
        : "Nothing was due, so nothing was sent.");
    } catch (error) {
      setNotice(msg(error));
    } finally {
      setBusy(false);
    }
  };

  const sendOne = async (shop) => {
    setBusy(true);
    try {
      await adminSendReceipt(token, shop.shop_id);
      await load();
      setNotice(`Receipt sent to ${shop.shop_name}.`);
    } catch (error) {
      setNotice(msg(error));
    } finally {
      setBusy(false);
    }
  };

  const counts = day?.counts || {};

  return (
    <main className="mx-auto max-w-5xl px-4 py-8">
      <meta name="robots" content="noindex" />
      <AdminNav />
      <h1 className="text-2xl font-semibold">Today</h1>
      <p className="mt-1 max-w-2xl text-sm text-muted-foreground">
        Every request here is a driver with a size, a budget and a day, and a shop with a price for
        it. The work is turning one into the other, before they buy somewhere else.
      </p>

      <div className="mt-4 flex flex-col gap-2 sm:flex-row">
        <input
          className={`${input} sm:max-w-[12rem]`}
          placeholder="City (blank = all)"
          value={city}
          onChange={(event) => setCity(event.target.value)}
        />
        <button
          type="button"
          onClick={load}
          disabled={busy}
          className="t4t-focus min-h-11 rounded-lg bg-foreground px-4 font-medium text-background disabled:opacity-50"
        >
          {busy ? "Loading..." : "Open the desk"}
        </button>
      </div>

      {notice ? <p className="mt-3 text-sm" data-testid="desk-notice">{notice}</p> : null}

      {day ? (
        <>
          <div className="mt-6 rounded-2xl border border-muted bg-muted/20 p-4">
            <p className="text-lg font-medium" data-testid="desk-headline">{day.headline}</p>
            <div className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-4">
              <Count value={counts.recheck || 0} label="Fresh checks" tone="border-primary/40" />
              <Count value={counts.chase || 0} label="Calls now" tone="border-destructive/40" />
              <Count value={counts.gone || 0} label="Said gone" tone="border-amber-500/40" />
              <Count value={counts.waiting || 0} label="To send" />
              <Count value={counts.awaiting_shop || 0} label="With a shop" />
              <Count value={counts.nudge || 0} label="Prices fading" />
              <Count value={counts.receipts_due || 0} label="Receipts owed" />
            </div>
          </div>

          <ConversionPanel token={token} city={city} />

          <Section
            title="Asked for a fresh check"
            testId="desk-recheck"
            note="A driver opened a price we sent and asked us to make it true again. It is the warmest thing on this screen and the only row where somebody is waiting on an answer they already asked for."
          >
            {day.recheck.length === 0 ? (
              <p className="text-sm text-muted-foreground">Nobody has asked for a re-check.</p>
            ) : (
              day.recheck.map((item) => (
                <div key={item.lead_id} className="rounded-xl border border-primary/40 bg-primary/5 p-3">
                  <div className="flex flex-wrap items-baseline justify-between gap-2">
                    <p className="font-medium">
                      {item.reference}
                      {item.tire_size ? ` \u00b7 ${item.tire_size}` : ""}
                      {item.price_all_in_cents ? ` \u00b7 ${money(item.price_all_in_cents)} all-in` : ""}
                    </p>
                    <span className="text-xs text-muted-foreground">waiting {clock(item.waiting_minutes)}</span>
                  </div>
                  <p className="mt-1 text-sm text-muted-foreground">
                    {[item.shop_name, item.city, item.why_now].filter(Boolean).join(" \u00b7 ")}
                  </p>
                  <div className="mt-2 flex flex-wrap gap-3 text-sm">
                    {item.shop_phone ? (
                      <a className="underline" href={`tel:${item.shop_phone}`}>{item.shop_phone}</a>
                    ) : null}
                    <Link className="underline" to={`/admin/leads?lead=${item.lead_id}`}>Make the price true again</Link>
                  </div>
                </div>
              ))
            )}
          </Section>

          <Section
            title="Call now"
            testId="desk-chase"
            note="Asked and quiet. A second email rarely works; a phone call at this point is the whole job."
          >
            {day.chase.length === 0 ? (
              <p className="text-sm text-muted-foreground">Nobody is waiting on a phone call.</p>
            ) : (
              day.chase.map((item) => (
                <div key={item.lead_id} className="rounded-xl border border-destructive/40 bg-destructive/5 p-3">
                  <div className="flex flex-wrap items-baseline justify-between gap-2">
                    <p className="font-medium">
                      {item.shop_name} &middot; {item.reference}
                    </p>
                    <span className="text-xs text-muted-foreground">asked {clock(item.waiting_minutes)} ago</span>
                  </div>
                  <p className="mt-1 text-sm text-muted-foreground">
                    {item.tire_size} &middot; {item.need} &middot; {item.why_now}
                  </p>
                  <div className="mt-2 flex flex-wrap gap-3 text-sm">
                    {item.shop_phone ? (
                      <a className="underline" href={`tel:${item.shop_phone}`}>{item.shop_phone}</a>
                    ) : (
                      <span className="text-muted-foreground">No number on file - email or drive over.</span>
                    )}
                    <Link className="underline" to={`/admin/leads?lead=${item.lead_id}`}>Record the answer</Link>
                  </div>
                </div>
              ))
            )}
          </Section>

          {day.gone.length > 0 ? (
            <Section
              title="The shop said gone"
              testId="desk-gone"
              note="These drivers were told we would come back with the closest alternatives. Here they are, with the shop that said no left out. One click asks the next one."
            >
              {day.gone.map((item) => (
                <div key={item.lead_id} className="rounded-xl border border-amber-500/40 bg-amber-500/5 p-3">
                  <div className="flex flex-wrap items-baseline justify-between gap-2">
                    <p className="font-medium">
                      {item.reference}
                      {item.tire_size ? ` \u00b7 ${item.tire_size}` : ""}
                    </p>
                    <span className="text-xs text-muted-foreground">
                      {item.gone_shop_name} said no{item.waiting_minutes ? ` \u00b7 ${clock(item.waiting_minutes)} ago` : ""}
                    </span>
                  </div>
                  {item.answer_note ? (
                    <p className="mt-1 text-sm text-muted-foreground">{item.answer_note}</p>
                  ) : null}
                  {item.alternatives.length === 0 ? (
                    <p className="mt-2 text-sm">
                      Nothing else in {item.city} is priced for this. This is a shop call, not a click: buy
                      the size or get a shop to price it.
                    </p>
                  ) : (
                    <ul className="mt-2 space-y-1 text-sm">
                      {item.alternatives.map((choice) => (
                        <li key={choice.shop_id}>
                          <span className="font-medium">{choice.shop_name}</span>{" "}
                          {money(choice.price_all_in_cents)} all-in
                          {choice.brand ? ` \u00b7 ${choice.brand}` : ""}
                          {choice.matches ? (
                            <span className="text-muted-foreground"> \u00b7 exact size</span>
                          ) : choice.differences?.length ? (
                            <span className="text-muted-foreground"> \u00b7 {choice.differences.join(" ")}</span>
                          ) : null}
                        </li>
                      ))}
                    </ul>
                  )}
                  <div className="mt-2 flex flex-wrap gap-3 text-sm">
                    <Link className="underline" to={`/admin/leads?lead=${item.lead_id}`}>
                      {item.alternatives.length === 0 ? "Record what happens" : "Ask the next shop"}
                    </Link>
                  </div>
                </div>
              ))}
            </Section>
          ) : null}

          <Section
            title="One message away"
            testId="desk-waiting"
            note="New requests with a shop that can answer them in one line. Copy the words, send them, and the request moves."
          >
            {day.waiting.length === 0 ? (
              <p className="text-sm text-muted-foreground">No unasked request with a price behind it.</p>
            ) : (
              day.waiting.map((item) => (
                <div key={item.lead_id} className="rounded-xl border border-muted p-3">
                  <div className="flex flex-wrap items-baseline justify-between gap-2">
                    <p className="font-medium">
                      {item.reference} &middot; {item.tire_size} &middot; {item.need_label || item.need}
                    </p>
                    <span className="text-xs text-muted-foreground">{clock(item.age_minutes)} old</span>
                  </div>
                  <p className="mt-1 text-sm text-muted-foreground">
                    {[item.budget_label, item.urgency_label, item.city].filter(Boolean).join(" \u00b7 ")}
                  </p>
                  {item.recommended ? (
                    <p className="mt-2 text-sm">
                      <span className="font-medium">{item.recommended.shop_name}</span>{" "}
                      {money(item.recommended.price_all_in_cents)} all-in
                      {item.recommended.brand ? ` \u00b7 ${item.recommended.brand}` : ""}
                      {typeof item.recommended.turn_count === "number"
                        ? ` \u00b7 asked ${item.recommended.turn_count} time${item.recommended.turn_count === 1 ? "" : "s"} this week`
                        : ""}
                    </p>
                  ) : null}
                  <div className="mt-2 flex flex-wrap gap-3 text-sm">
                    <button type="button" className="underline" onClick={() => copyAsk(item)}>
                      {copied === item.lead_id ? "Copied" : "Copy the ask"}
                    </button>
                    <Link className="underline" to={`/admin/leads?lead=${item.lead_id}`}>Open the request</Link>
                  </div>
                </div>
              ))
            )}
          </Section>

          {day.no_offer.length > 0 ? (
            <Section
              title="No price to offer"
              testId="desk-no-offer"
              note="These drivers asked for a size nobody has listed this week. Either a shop can price it, or this is the size to go and buy."
            >
              {day.no_offer.map((item) => (
                <div key={item.lead_id} className="rounded-xl border border-amber-500/40 bg-amber-500/5 p-3 text-sm">
                  {item.reference} &middot; {item.tire_size} &middot; {clock(item.age_minutes)} old
                </div>
              ))}
            </Section>
          ) : null}

          {day.nudge.length > 0 ? (
            <Section
              title="Prices about to leave the site"
              testId="desk-nudge"
              note="A price nobody confirmed this week stops being shown. One call keeps the shop listed."
            >
              {day.nudge.map((shop) => (
                <div key={shop.shop_id} className="flex flex-wrap items-baseline justify-between gap-2 rounded-xl border border-muted p-3 text-sm">
                  <span className="font-medium">{shop.shop_name}</span>
                  <span className="text-muted-foreground">
                    {shop.stale_offers} price{shop.stale_offers === 1 ? "" : "s"} unconfirmed
                    {shop.email ? ` \u00b7 ${shop.email}` : ""}
                  </span>
                </div>
              ))}
            </Section>
          ) : null}

          <Section
            title="Receipts owed"
            testId="desk-receipts"
            note="What each shop's listing produced, counted from events. Send it once a week, before the week starts, and the answer-rate conversation writes itself."
          >
            {day.receipts.due.length === 0 ? (
              <p className="text-sm text-muted-foreground">Every shop has had this week's receipt.</p>
            ) : (
              <>
                {day.receipts.due.map((shop) => (
                  <div key={shop.shop_id} className="flex flex-wrap items-baseline justify-between gap-2 rounded-xl border border-muted p-3 text-sm">
                    <div className="min-w-0">
                      <p className="font-medium">{shop.shop_name}</p>
                      <p className="text-muted-foreground" data-testid="receipt-summary">{shop.summary}</p>
                    </div>
                    <button type="button" className="underline" onClick={() => sendOne(shop)} disabled={busy}>
                      Send
                    </button>
                  </div>
                ))}
                <button
                  type="button"
                  onClick={sendReceipts}
                  disabled={busy}
                  className="t4t-focus min-h-11 rounded-lg border px-4 font-medium disabled:opacity-50"
                  data-testid="desk-send-receipts"
                >
                  Send {day.receipts.due.length} receipt{day.receipts.due.length === 1 ? "" : "s"}
                </button>
              </>
            )}
            {receiptResult?.failed?.length ? (
              <p className="text-sm text-destructive">
                {receiptResult.failed.length} did not send; they stay due for the next run.
              </p>
            ) : null}
            {day.receipts.skipped.length > 0 ? (
              <details className="text-sm text-muted-foreground">
                <summary className="cursor-pointer">{day.receipts.skipped.length} shop(s) not receiving one, with a reason</summary>
                <ul className="mt-2 space-y-1">
                  {day.receipts.skipped.map((shop) => (
                    <li key={shop.shop_id}>
                      {shop.shop_name} &middot; {shop.reason}
                    </li>
                  ))}
                </ul>
              </details>
            ) : null}
          </Section>

          <EmailPanel token={token} />
        </>
      ) : null}
    </main>
  );
}
