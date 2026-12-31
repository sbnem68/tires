import { Link } from "react-router-dom";
import { ArrowRight, Mail, MapPin, Wrench } from "lucide-react";
import { PageShell, useCarry } from "@/components/site/PageShell";
import { Seo } from "@/components/site/Seo";
import { useSite } from "@/context/SiteContext";
import { DESK_NAME, DESK_PROMISE } from "@/lib/desk";

const CONTACT_OVERRIDE = (process.env.REACT_APP_CONTACT_EMAIL || "").trim();

export default function ContactPage() {
  const { config, previewState } = useSite();
  const carry = useCarry();
  // Follows the sending address, so it only moves to a domain that mail is already leaving from.
  const contactEmail = CONTACT_OVERRIDE || config?.contact_email || "sam@tires4today.com";
  const indexable = Boolean(config?.site_indexing_enabled && !previewState);

  return (
    <PageShell>
      <Seo
        title="Contact Tires4Today"
        description="Reach the Tires4Today desk in Hamilton, Ontario for driver tire requests or partner shop onboarding."
        indexable={indexable}
        path="/contact"
      />
      <section className="t4t-container max-w-3xl py-10 sm:py-14" data-testid="contact-page">
        <h1 className="text-balance text-[2rem] font-bold leading-tight tracking-[-0.025em] sm:text-4xl">
          Contact Tires4Today
        </h1>
        <p className="mt-4 text-pretty text-[15px] leading-relaxed text-[hsl(var(--t4t-slate))]">
          Tires4Today is run from Hamilton, Ontario. {DESK_PROMISE}
        </p>

        <div className="mt-8 grid gap-5 sm:grid-cols-2">
          <div className="rounded-2xl border border-[hsl(var(--t4t-hairline))] bg-card p-6">
            <h2 className="flex items-center gap-2 text-base font-semibold">
              <Mail className="h-4 w-4 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
              Email the desk
            </h2>
            <p className="mt-2 text-sm leading-relaxed text-[hsl(var(--t4t-slate))]">
              Questions about a quote, a tire size, or a partner shop listing? Write directly to{" "}
              {DESK_NAME} — a real person reads every message.
            </p>
            <p className="mt-4">
              <a
                href={`mailto:${contactEmail}`}
                className="t4t-focus font-semibold text-[hsl(var(--t4t-cta))] underline underline-offset-4"
                data-testid="contact-email-link"
              >
                {contactEmail}
              </a>
            </p>
          </div>

          <div className="rounded-2xl border border-[hsl(var(--t4t-hairline))] bg-card p-6">
            <h2 className="flex items-center gap-2 text-base font-semibold">
              <MapPin className="h-4 w-4 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
              Where we operate
            </h2>
            <p className="mt-2 text-sm leading-relaxed text-[hsl(var(--t4t-slate))]">
              Based in Hamilton, Ontario and expanding city by city across Ontario as independent
              partner shops come on board.
            </p>
            <p className="mt-4 text-xs text-[hsl(var(--t4t-slate))]">
              Already received a quote or request email? You can also reply straight to that message.
            </p>
          </div>
        </div>

        <div className="mt-6 grid gap-5 sm:grid-cols-2">
          <div className="rounded-2xl border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] p-6">
            <h2 className="text-base font-semibold">Need tires installed?</h2>
            <p className="mt-2 text-sm leading-relaxed text-[hsl(var(--t4t-slate))]">
              The fastest way to get a confirmed all-in installed price is the two-minute Tire Match
              form — no account and no payment online.
            </p>
            <Link to={carry("/tire-match")} className="t4t-btn-primary t4t-focus mt-4 inline-flex text-sm" data-testid="contact-start-match">
              Find My Tire Match
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
          </div>

          <div className="rounded-2xl border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] p-6">
            <h2 className="flex items-center gap-2 text-base font-semibold">
              <Wrench className="h-4 w-4 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
              Run a local tire shop?
            </h2>
            <p className="mt-2 text-sm leading-relaxed text-[hsl(var(--t4t-slate))]">
              $0 listing fee, $0 monthly fee, and a flat referral fee only when a driver we bring you
              turns up and gets tires put on.
            </p>
            <div className="mt-4 flex flex-wrap gap-3">
              <Link to={carry("/terms#shops")} className="t4t-btn-secondary t4t-focus inline-flex text-sm">
                Read partner terms
              </Link>
              <Link to="/access?mode=shop" className="t4t-focus inline-flex min-h-11 items-center text-sm font-semibold text-[hsl(var(--t4t-cta))] underline underline-offset-4">
                Shop sign-in
              </Link>
            </div>
          </div>
        </div>
      </section>
    </PageShell>
  );
}
