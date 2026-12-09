import React, { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Lock } from "lucide-react";
import { Seo } from "@/components/site/Seo";
import { getShop, setQuiet, shopProblem } from "@/lib/shopApi";

/**
 * The one-tap reminder switch, reachable from every email's footer without a login.
 *
 * It does exactly one thing and it is reversible in the same number of taps: reminders off, or back
 * on. The weekly numbers email is not a reminder and is not stopped here - the page says so, because a
 * shop that thinks it has unsubscribed from its own report would be right to be annoyed.
 */
export default function ShopQuietPage() {
  const { token } = useParams();
  const [shop, setShop] = useState(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState("");
  const [notice, setNotice] = useState("");

  const load = useCallback(() => {
    let live = true;
    setLoading(true);
    setProblem("");
    getShop(token)
      .then((data) => { if (live) setShop(data.shop); })
      .catch((error) => { if (live) setProblem(shopProblem(error)); })
      .finally(() => { if (live) setLoading(false); });
    return () => { live = false; };
  }, [token]);

  useEffect(() => load(), [load]);

  const toggle = async () => {
    setBusy(true);
    setNotice("");
    try {
      const result = await setQuiet(token, !(shop?.nudge_opt_in ?? true));
      setNotice(result.message || "");
      setShop((current) => ({ ...current, nudge_opt_in: result.nudge_opt_in }));
    } catch (error) {
      setNotice(shopProblem(error));
    } finally {
      setBusy(false);
    }
  };

  const on = shop?.nudge_opt_in ?? true;

  return (
    <div className="min-h-screen bg-background" data-testid="shop-quiet-page">
      <Seo title="Reminders" indexable={false} />
      <header className="border-b bg-background">
        <div className="t4t-container flex h-16 items-center">
          <Link to="/" className="t4t-focus rounded-md font-heading text-xl font-bold tracking-tight">
            Tires<span className="text-[hsl(var(--t4t-cta))]">4</span>Today
          </Link>
        </div>
      </header>

      <main className="t4t-container max-w-xl py-10">
        {loading && <div className="h-40 animate-pulse rounded-2xl border bg-muted" data-testid="shop-quiet-loading" />}

        {!loading && problem && (
          <div className="rounded-2xl border bg-card p-6" data-testid="shop-quiet-problem">
            <h1 className="font-heading text-2xl font-bold tracking-tight">We can’t open this link</h1>
            <p className="mt-2 text-sm text-muted-foreground">{problem}</p>
          </div>
        )}

        {!loading && shop && (
          <section className="rounded-2xl border bg-card p-6">
            <h1 className="font-heading text-2xl font-bold tracking-tight" data-testid="shop-quiet-heading">
              {on ? "Reminders are on" : "Reminders are off"}
            </h1>
            <p className="mt-2 text-sm text-muted-foreground">
              {on
                ? "We email you at most once a week, and only when a price is actually about to stop showing to drivers."
                : "You will not get reminder emails. Your weekly numbers still arrive — that is the report of requests we sent you, not marketing."}
            </p>
            <button
              type="button"
              onClick={toggle}
              disabled={busy}
              data-testid="shop-quiet-toggle"
              className="t4t-btn-primary t4t-focus mt-5 min-h-[44px] px-5 text-sm font-semibold disabled:opacity-60"
            >
              {on ? "Turn reminders off" : "Turn them back on"}
            </button>
            {notice && (
              <p className="mt-3 text-sm font-medium" role="status" data-testid="shop-quiet-notice">
                {notice}
              </p>
            )}
            <p className="mt-6 flex items-start gap-2 text-xs leading-relaxed text-muted-foreground">
              <Lock className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
              This link is private to your shop.{" "}
              <Link to={`/shop/${token}`} className="underline underline-offset-2" data-testid="shop-quiet-back">
                Back to your prices
              </Link>
            </p>
          </section>
        )}
      </main>
    </div>
  );
}
