import { Link } from "react-router-dom";
import { ArrowRight, CalendarCheck, Car, MapPin, Receipt } from "lucide-react";
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from "@/components/ui/accordion";
import { useCarry } from "@/components/site/PageShell";

const STEPS = [
  { icon: Car, title: "Tell us your vehicle and tire needs", desc: "A short form with just the essentials, so we can match you correctly." },
  { icon: MapPin, title: "We check with local partner shops", desc: "We look for options that fit your vehicle from partner shops in the city you choose." },
  { icon: Receipt, title: "You get a clear all-in installed price", desc: "One price that includes tires, mounting, balancing, disposal, and taxes." },
  { icon: CalendarCheck, title: "The shop confirms your appointment", desc: "Your appointment is set only after the shop confirms availability and timing." },
];

export const HowItWorks = () => {
  const carry = useCarry();
  return (
    <section className="t4t-container py-12 sm:py-16" data-testid="how-it-works-section" aria-labelledby="how-it-works-title">
      <div className="max-w-2xl">
        <p className="t4t-eyebrow">The process</p>
        <h2 id="how-it-works-title" className="mt-3 text-2xl font-bold tracking-tight sm:text-3xl">How it works</h2>
        <p className="mt-2 text-base text-[hsl(var(--t4t-slate))]">
          Four steps, about two minutes of your time. Only the last one asks for a name.
        </p>
      </div>
      <ol className="mt-8 grid grid-cols-1 gap-px overflow-hidden rounded-2xl border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-hairline))] sm:grid-cols-2 lg:grid-cols-4">
        {STEPS.map(({ icon: Icon, title, desc }, index) => (
          <li
            key={title}
            className="group relative bg-card p-6 transition-colors duration-200 hover:bg-[hsl(var(--t4t-surface-2))]"
            data-testid={`how-it-works-step-${index + 1}`}
          >
            <div className="flex items-center justify-between">
              <span className="flex h-10 w-10 items-center justify-center rounded-lg border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))]">
                <Icon className="h-5 w-5 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
              </span>
              <span className="t4t-price text-sm font-semibold text-muted-foreground/70">
                {String(index + 1).padStart(2, "0")}
              </span>
            </div>
            <h3 className="mt-5 text-base font-semibold leading-snug">{title}</h3>
            <p className="mt-2 text-sm leading-relaxed text-[hsl(var(--t4t-slate))]">{desc}</p>
            {/* The first step is the one the driver takes, so it carries the action rather than
                describing it. The carried search keeps the city they were already looking at. */}
            {index === 0 && (
              <Link
                to={carry("/tire-match")}
                className="t4t-btn-primary t4t-focus mt-4 inline-flex w-full items-center justify-center gap-2 sm:w-auto"
                data-testid="how-it-works-find-tire"
              >
                Find my tire
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Link>
            )}
          </li>
        ))}
      </ol>
    </section>
  );
};

const FAQS = [
  {
    slug: "all-in-pricing",
    q: "What does \u201call-in\u201d pricing mean?",
    a: "The price you are quoted includes the tires, mounting, balancing, disposal of your old tires, and taxes. It is the installed price.",
  },
  {
    slug: "cost-to-request",
    q: "Does it cost anything to request a quote?",
    a: "No. There is no cost to request a quote.",
  },
  {
    slug: "who-installs",
    q: "Who installs the tires?",
    a: "A local partner shop in the city you choose. Tires4Today matches your request with a partner shop; the shop supplies and installs the tires.",
  },
  {
    slug: "appointment",
    q: "When is my appointment confirmed?",
    a: "Only after the shop confirms availability and a time. We do not promise an appointment before the shop has confirmed it.",
  },
  {
    slug: "what-info",
    q: "What information do I need?",
    a: "Your vehicle\u2019s year, make and model, and your tire size if you know it. The size is printed on the sidewall of your current tires. If you are not sure, we can help you find it.",
  },
  {
    slug: "my-city",
    q: "Is Tires4Today available in my city?",
    a: "Use the city selector at the top of the page. Cities marked \u201cComing soon\u201d are not taking tire-match requests yet.",
  },
];

export const Faq = () => (
  <section className="t4t-container pb-4 pt-2 sm:pb-8" data-testid="faq-section" aria-labelledby="faq-title">
    <div className="grid gap-8 lg:grid-cols-12 lg:gap-12">
      <div className="lg:col-span-4">
        <p className="t4t-eyebrow">Straight answers</p>
        <h2 id="faq-title" className="mt-3 text-2xl font-bold tracking-tight sm:text-3xl">Common questions</h2>
        <p className="mt-3 text-sm leading-relaxed text-[hsl(var(--t4t-slate))]">
          If something is not covered here, reply to any message from us and a person answers it.
        </p>
      </div>
      <Accordion type="single" collapsible className="overflow-hidden rounded-2xl border border-[hsl(var(--t4t-hairline))] bg-card lg:col-span-8">
        {FAQS.map(({ slug, q, a }) => (
          <AccordionItem key={slug} value={slug} className="border-b border-[hsl(var(--t4t-hairline))] px-5 last:border-b-0 sm:px-6" data-testid={`faq-item-${slug}`}>
            <AccordionTrigger className="py-5 text-left text-[15px] font-semibold hover:no-underline sm:text-base" data-testid={`faq-trigger-${slug}`}>
              {q}
            </AccordionTrigger>
            <AccordionContent className="pb-5 pr-6 text-sm leading-relaxed text-[hsl(var(--t4t-slate))] sm:text-[15px]" data-testid={`faq-answer-${slug}`}>
              {a}
            </AccordionContent>
          </AccordionItem>
        ))}
      </Accordion>
    </div>
  </section>
);
