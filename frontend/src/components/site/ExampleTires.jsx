import { useCallback, useEffect, useMemo, useState } from "react";
import { ArrowRight } from "lucide-react";
import PhotoViewer from "@/components/site/PhotoViewer";
import { EXAMPLE_TIRES } from "@/constants/exampleTires";

/**
 * Real sets, shown to a driver who has not asked for anything yet.
 *
 * Why it exists: a visitor decides in seconds whether this site is real and whether it can help. A
 * photograph of a set on cracked asphalt, taken by hand, answers both faster than any sentence. The
 * reasoning, the wording and the picture rules are in `docs/LANDING_TIRE_IMAGES_PLAN.md`.
 *
 * What it deliberately does not do: no price, city, shop, condition, tread depth, stock, countdown or
 * "available" on a card, because none of it is true of a set that is only an example. The small
 * "Example" tag stays for the same reason - without it these read as sets a driver can buy.
 *
 * Why it moves: Sam asked for the page to feel like it is kept current. Two mechanisms, both quiet:
 * the sets are ordered by the calendar date, so the page leads with different work each day, and on a
 * wide screen the strip steps one card every eight seconds while the section is idle. It stops on
 * hover, on focus, when a picture is open, when the tab is hidden, and when the visitor pauses it; and
 * it never starts at all if the device asks for reduced motion. Nothing is asserted about how often
 * the photos change - they are examples, not a feed.
 */
const VISIBLE = 3;
const ADVANCE_MS = 8000;
const DAY_MS = 86400000;

const rotate = (list, offset) => {
  const count = list.length;
  const first = ((offset % count) + count) % count;
  return [...list.slice(first), ...list.slice(0, first)];
};

/**
 * The sets, dealt out so no three in a row share a size where the supply allows otherwise.
 *
 * Four of the seven sets are 225/55R17. Left in folder order, the strip reads as one size repeated and
 * looks like a bug rather than a range. Grouping by size and taking one from each group in turn keeps
 * the visible three varied; the tie is broken by the order in `exampleTires.js` so the result is the
 * same for every visitor on the same day.
 */
const dealBySize = (list) => {
  const sized = list.filter((set) => set.size);
  const unsized = list.filter((set) => !set.size);
  const groups = new Map();
  sized.forEach((set) => {
    if (!groups.has(set.size)) groups.set(set.size, []);
    groups.get(set.size).push(set);
  });
  const queues = [...groups.values()];
  const dealt = [];
  while (dealt.length < sized.length) {
    queues.forEach((queue) => { if (queue.length) dealt.push(queue.shift()); });
  }
  // A set whose folder does not name a size keeps its place on the page but never leads the strip:
  // "Tire set" under a photograph tells a driver nothing, and a card without a size cannot be the
  // first thing they read. It appears with the rest under "More examples" until Sam names the size.
  return [...dealt, ...unsized];
};

const sizedCount = (list) => list.filter((set) => set.size).length;

export default function ExampleTires({ onStart, className = "" }) {
  // One rotation per day, from the date alone: no storage, no clock skew between visitors on the same
  // day, and a returning driver sees the page lead with something else.
  const ordered = useMemo(() => {
    const dealt = dealBySize(EXAMPLE_TIRES);
    const lead = rotate(dealt.slice(0, sizedCount(EXAMPLE_TIRES)), Math.floor(Date.now() / DAY_MS));
    return [...lead, ...dealt.slice(sizedCount(EXAMPLE_TIRES))];
  }, []);
  const [start, setStart] = useState(0);
  const [expanded, setExpanded] = useState(false);
  const [held, setHeld] = useState(false);
  const [paused, setPaused] = useState(false);
  const [canRotate, setCanRotate] = useState(false);
  const [open, setOpen] = useState(null);

  // Stepping the strip is motion the visitor did not ask for, so it is limited to wide screens and
  // switched off for anyone whose device asks for less movement.
  useEffect(() => {
    if (typeof window === "undefined" || !window.matchMedia) return undefined;
    const wide = window.matchMedia("(min-width: 1024px)");
    const still = window.matchMedia("(prefers-reduced-motion: reduce)");
    const sync = () => setCanRotate(wide.matches && !still.matches);
    sync();
    wide.addEventListener("change", sync);
    still.addEventListener("change", sync);
    return () => {
      wide.removeEventListener("change", sync);
      still.removeEventListener("change", sync);
    };
  }, []);

  const rotating = canRotate && !paused && !held && !expanded && open === null;
  useEffect(() => {
    if (!rotating) return undefined;
    const id = window.setInterval(() => {
      if (document.hidden) return;
      setStart((current) => (current + 1) % ordered.length);
    }, ADVANCE_MS);
    return () => window.clearInterval(id);
  }, [rotating, ordered.length]);

  const shown = expanded
    ? ordered
    : Array.from({ length: Math.min(VISIBLE, ordered.length) }, (_, index) => ordered[(start + index) % ordered.length]);

  const closeViewer = useCallback(() => setOpen(null), []);
  const stepViewer = useCallback((delta) => {
    setOpen((current) => {
      if (!current) return current;
      const next = current.photo + delta;
      if (next < 0 || next >= current.set.photos.length) return current;
      return { ...current, photo: next };
    });
  }, []);

  if (ordered.length === 0) return null;

  const remaining = ordered.length - VISIBLE;

  return (
    <section
      className={`t4t-container pt-14 sm:pt-16 ${className}`}
      aria-labelledby="examples-title"
      data-testid="example-tires"
      onMouseEnter={() => setHeld(true)}
      onMouseLeave={() => setHeld(false)}
      onFocusCapture={() => setHeld(true)}
      onBlurCapture={() => setHeld(false)}
    >
      <h2 id="examples-title" className="text-2xl font-bold tracking-tight sm:text-3xl">
        Find tires like these
      </h2>
      <p className="mt-2 max-w-xl text-sm text-[hsl(var(--t4t-slate))]">
        Examples. Add your city and size, and we will check what is near you.
      </p>

      {/* Phones swipe this sideways with the next card peeking, so the first screen still reaches the
          button; from `sm` up it is the plain three-up grid. */}
      <div
        key={start}
        className="t4t-example-step -mx-4 mt-6 flex snap-x snap-mandatory scroll-pl-4 gap-4 overflow-x-auto px-4 pb-2 sm:mx-0 sm:grid sm:grid-cols-2 sm:overflow-visible sm:px-0 sm:pb-0 lg:grid-cols-3"
      >
        {shown.map((set) => {
          const label = set.size || "Tire set";
          const count = set.photos.length;
          return (
            <button
              key={set.id}
              type="button"
              onClick={() => setOpen({ set, photo: 0 })}
              className="t4t-focus group relative block w-[78%] shrink-0 snap-start overflow-hidden rounded-2xl sm:w-full sm:shrink border border-[hsl(var(--t4t-hairline))] bg-card text-left shadow-[0_1px_2px_rgba(15,23,42,0.04)] transition-[border-color,box-shadow,transform] duration-200 hover:-translate-y-0.5 hover:border-[hsl(var(--t4t-cta))]/40 hover:shadow-[var(--t4t-shadow-lift)]"
              aria-label={`${label}, example. Look at ${count} ${count === 1 ? "photo" : "photos"}`}
              data-testid="example-tire-card"
            >
              <span className="relative block aspect-[4/3] overflow-hidden bg-[hsl(var(--t4t-surface-2))]">
                <img
                  src={set.photos[0].src}
                  alt={set.photos[0].alt}
                  width={set.photos[0].width}
                  height={set.photos[0].height}
                  loading="lazy"
                  decoding="async"
                  className="h-full w-full object-cover transition-transform duration-300 group-hover:scale-[1.02]"
                  data-testid="example-tire-photo"
                />
                <span className="absolute left-2 top-2 rounded-full bg-white/90 px-2 py-0.5 text-[11px] font-semibold uppercase tracking-[0.08em] text-[hsl(var(--t4t-slate))] shadow-[0_1px_2px_rgba(15,23,42,0.08)]">
                  Example
                </span>
              </span>
              <span className="flex items-baseline justify-between gap-2 px-3.5 py-3">
                <span className="text-sm font-semibold text-foreground">{label}</span>
                <span className="text-xs text-[hsl(var(--t4t-slate))]">
                  {count} {count === 1 ? "photo" : "photos"}
                </span>
              </span>
            </button>
          );
        })}
      </div>

      <div className="mt-5 flex flex-wrap items-center gap-x-4 gap-y-3">
        <button type="button" onClick={onStart} className="t4t-btn-primary t4t-focus group" data-testid="example-tires-cta">
          Find my tires
          <ArrowRight className="h-5 w-5" aria-hidden="true" />
        </button>
        {remaining > 0 && (
          <button
            type="button"
            onClick={() => setExpanded((current) => !current)}
            className="t4t-focus text-sm font-semibold text-[hsl(var(--t4t-cta))] underline decoration-[hsl(var(--t4t-cta))]/40 underline-offset-4 hover:decoration-[hsl(var(--t4t-cta))]"
            data-testid="example-tires-more"
          >
            {expanded ? "Fewer examples" : `More examples (${remaining})`}
          </button>
        )}
        {canRotate && !expanded && (
          <button
            type="button"
            onClick={() => setPaused((current) => !current)}
            className="t4t-focus text-xs text-[hsl(var(--t4t-slate))] underline underline-offset-4"
            aria-pressed={paused}
            data-testid="example-tires-pause"
          >
            {paused ? "Resume examples" : "Pause examples"}
          </button>
        )}
      </div>

      {open && (
        <PhotoViewer
          photos={open.set.photos.map((photo) => ({ ...photo, url: photo.src }))}
          index={open.photo}
          alt={`${open.set.size || "Tire"} example set`}
          testId="example-tires-photos"
          onClose={closeViewer}
          onStep={stepViewer}
        />
      )}
    </section>
  );
}
