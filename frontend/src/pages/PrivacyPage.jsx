import { Link } from "react-router-dom";
import { Lock, ShieldCheck } from "lucide-react";
import { PageShell, useCarry } from "@/components/site/PageShell";
import { Seo } from "@/components/site/Seo";
import { useSite } from "@/context/SiteContext";

export default function PrivacyPage() {
  const { config, previewState } = useSite();
  const carry = useCarry();
  const indexable = Boolean(config?.site_indexing_enabled && !previewState);

  return (
    <PageShell>
      <Seo
        title="Privacy policy"
        description="How Tires4Today handles your tire request details. No account, no tracking cookies, and no payment details."
        indexable={indexable}
        path="/privacy"
      />
      <article className="t4t-container max-w-3xl py-10 sm:py-14" data-testid="privacy-page">
        <h1 className="text-balance text-[2rem] font-bold leading-tight tracking-[-0.025em] sm:text-4xl">
          Privacy policy
        </h1>
        <p className="mt-4 text-pretty text-[15px] leading-relaxed text-[hsl(var(--t4t-slate))]">
          Tires4Today is built to collect as little personal information as possible. You never need an
          account to browse or request a tire price, and we never take payment details on this site.
        </p>

        <div className="mt-8 space-y-6">
          <section className="rounded-2xl border border-[hsl(var(--t4t-hairline))] bg-card p-6">
            <h2 className="flex items-center gap-2 text-base font-semibold">
              <Lock className="h-4 w-4 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
              What we collect — and when
            </h2>
            <p className="mt-3 text-pretty text-[15px] leading-relaxed text-[hsl(var(--t4t-slate))]">
              While you walk through the Tire Match steps (city, need, tire size, and preferences), your
              answers stay in your browser only and are not saved to our servers. Nothing is stored until
              you submit the final request step with your consent.
            </p>
            <p className="mt-3 text-pretty text-[15px] leading-relaxed text-[hsl(var(--t4t-slate))]">
              When you submit a request, we store only what is needed to reply with confirmed all-in
              installed prices: your city, tire size, preferences, your chosen contact detail (email
              address or mobile number), optional first name, and any note you add.
            </p>
          </section>

          <section className="rounded-2xl border border-[hsl(var(--t4t-hairline))] bg-card p-6">
            <h2 className="flex items-center gap-2 text-base font-semibold">
              <ShieldCheck className="h-4 w-4 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
              No tracking, no third-party ads, no data sales
            </h2>
            <ul className="mt-3 list-disc space-y-2 pl-5 text-[15px] leading-relaxed text-[hsl(var(--t4t-slate))]">
              <li>We do not run advertising pixels, session recorders, or third-party analytics scripts.</li>
              <li>We do not sell, rent, or broker your contact details to call centres or lead networks.</li>
              <li>
                When you ask about an offer, our desk checks availability with the local partner shop first
                without handing your phone number out to a list of shops. Once you accept a quote and a
                visit is booked, we share your booking details with the shop fitting your tires.
              </li>
            </ul>
          </section>

          <section className="rounded-2xl border border-[hsl(var(--t4t-hairline))] bg-card p-6">
            <h2 className="text-base font-semibold">Access, corrections, and deletion</h2>
            <p className="mt-3 text-pretty text-[15px] leading-relaxed text-[hsl(var(--t4t-slate))]">
              You can ask us to stop contacting you or to delete your request details at any time. Reply
              to any message from us, or reach us through our{" "}
              <Link to={carry("/contact")} className="t4t-focus font-semibold text-[hsl(var(--t4t-cta))] underline underline-offset-4">
                contact page
              </Link>
              .
            </p>
          </section>
        </div>
      </article>
    </PageShell>
  );
}
