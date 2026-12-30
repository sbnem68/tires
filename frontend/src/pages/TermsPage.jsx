import { Link } from "react-router-dom";
import { Check, ShieldCheck, Wrench } from "lucide-react";
import { PageShell, useCarry } from "@/components/site/PageShell";
import { Seo } from "@/components/site/Seo";
import { useSite } from "@/context/SiteContext";

export default function TermsPage() {
  const { config, previewState } = useSite();
  const carry = useCarry();
  const indexable = Boolean(config?.site_indexing_enabled && !previewState);

  return (
    <PageShell>
      <Seo
        title="Terms and partner deal"
        description="Plain-English terms for drivers using Tires4Today and for independent local partner tire shops."
        indexable={indexable}
        path="/terms"
      />
      <article className="t4t-container max-w-3xl py-10 sm:py-14" data-testid="terms-page">
        <h1 className="text-balance text-[2rem] font-bold leading-tight tracking-[-0.025em] sm:text-4xl">
          Terms in plain language
        </h1>
        <p className="mt-4 text-pretty text-[15px] leading-relaxed text-[hsl(var(--t4t-slate))]">
          Tires4Today connects drivers in Ontario with independent local tire shops. Below is how the
          service works for drivers and the exact deal for partner shops.
        </p>

        <div className="mt-8 space-y-6">
          <section id="drivers" className="rounded-2xl border border-[hsl(var(--t4t-hairline))] bg-card p-6" data-testid="terms-drivers">
            <h2 className="flex items-center gap-2 text-lg font-semibold">
              <ShieldCheck className="h-5 w-5 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
              For drivers
            </h2>
            <ul className="mt-4 space-y-3 text-[15px] leading-relaxed text-[hsl(var(--t4t-slate))]">
              <li className="flex items-start gap-2.5">
                <Check className="mt-1 h-4 w-4 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                <span>
                  <strong className="text-foreground">Free to request, pay the shop at install.</strong>{" "}
                  Tires4Today never charges you and never takes payment details online. You pay the partner
                  shop directly when your tires are installed.
                </span>
              </li>
              <li className="flex items-start gap-2.5">
                <Check className="mt-1 h-4 w-4 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                <span>
                  <strong className="text-foreground">All-in installed pricing.</strong> Every quote covers
                  the tires, mounting, balancing, disposal of your old tires, and taxes.
                </span>
              </li>
              <li className="flex items-start gap-2.5">
                <Check className="mt-1 h-4 w-4 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                <span>
                  <strong className="text-foreground">Confirmed before you drive over.</strong> Posted
                  prices are not locked stock. After you send a request, we confirm availability and timing
                  with the shop and send you a quote. Nothing is booked until you accept and the shop
                  confirms your appointment.
                </span>
              </li>
              <li className="flex items-start gap-2.5">
                <Check className="mt-1 h-4 w-4 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                <span>
                  <strong className="text-foreground">Independent installation.</strong> Partner shops are
                  independent businesses responsible for supplying and fitting the tires and for their
                  workmanship and manufacturer warranties.
                </span>
              </li>
            </ul>
          </section>

          <section id="shops" className="rounded-2xl border border-[hsl(var(--t4t-hairline))] bg-card p-6" data-testid="terms-shops">
            <h2 className="flex items-center gap-2 text-lg font-semibold">
              <Wrench className="h-5 w-5 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
              For partner shops
            </h2>
            <ul className="mt-4 space-y-3 text-[15px] leading-relaxed text-[hsl(var(--t4t-slate))]">
              <li className="flex items-start gap-2.5">
                <Check className="mt-1 h-4 w-4 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                <span>
                  <strong className="text-foreground">$0 listing fee, $0 monthly fee, $0 if nobody comes.</strong>{" "}
                  There is no subscription and no setup cost.
                </span>
              </li>
              <li className="flex items-start gap-2.5">
                <Check className="mt-1 h-4 w-4 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                <span>
                  <strong className="text-foreground">Flat referral fee only on completed installs.</strong>{" "}
                  Founding partner shops receive their first 2 completed installs at $0 fee. Our standard
                  fee after that is $35 per set of four tires ($20 per pair), payable only when a driver
                  we bring you actually turns up and gets tires put on. Drivers who come through your
                  shop&rsquo;s own customer link are always $0 fee.
                </span>
              </li>
              <li className="flex items-start gap-2.5">
                <Check className="mt-1 h-4 w-4 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                <span>
                  <strong className="text-foreground">What is public and what stays private.</strong> Your
                  city area and confirmed all-in prices appear on marketplace listings without your shop
                  name. Your share-only shop page names your business; anyone with its link can share it.
                  For a marketplace booking, your street address and phone are released with the arrival
                  details after a visit is booked. Photos and any information you share directly may identify your business.
                </span>
              </li>
              <li className="flex items-start gap-2.5">
                <Check className="mt-1 h-4 w-4 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                <span>
                  <strong className="text-foreground">Weekly reconciliation and fair disputes.</strong>{" "}
                  Every weekly statement lists the specific drivers and arrival references billed. If a
                  driver did not show up or did not buy tires, reply to the statement and we remove the
                  charge immediately.
                </span>
              </li>
              <li className="flex items-start gap-2.5">
                <Check className="mt-1 h-4 w-4 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
                <span>
                  <strong className="text-foreground">No lock-in — pause or leave any time.</strong> You
                  can pause any price from your shop page in one tap, turn off reminder emails, or ask us
                  to take your shop offline at any time. Unconfirmed prices expire automatically after
                  seven days so stale numbers are never shown.
                </span>
              </li>
            </ul>
            <div className="mt-6 flex flex-wrap gap-3 border-t border-[hsl(var(--t4t-hairline))] pt-5">
              <Link to={carry("/contact")} className="t4t-btn-primary t4t-focus text-sm">
                List your shop
              </Link>
              <Link to="/access?mode=shop" className="t4t-btn-secondary t4t-focus text-sm">
                Existing shop sign-in
              </Link>
            </div>
          </section>
        </div>
      </article>
    </PageShell>
  );
}
