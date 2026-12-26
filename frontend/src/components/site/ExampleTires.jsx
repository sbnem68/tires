import { useCallback, useEffect, useMemo, useRef, useState } from "react";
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
 * Naming: the files are the copies under `public/examples/`, so the data module and this component
 * keep that name. What the page calls them changed on 26 December 2026, when Sam asked for the
 * section to read "Recently sold" rather than "Examples": proof that real work happens here converts
 * a cold visitor better than the word "example", which reads like a placeholder. Every set shown is
 * one Sam supplied and sold; that is the condition of the heading and it must stay true. If a set in
 * `exampleTires.js` was never sold, it does not belong under this heading.
 *
 * What it deliberately does not do: no price, city, shop, condition, tread depth, stock, countdown or
 * "available" on a card, and no number of sets sold, because none of it is known per card. A sold set
 * cannot be mistaken for stock in the way an unlabelled listing could.
 *
 * Why it moves: Sam asked for the page to feel like a tool that is kept current, because motion is
 * what separates a live search from a brochure. Every card therefore steps through its own
 * photographs, staggered so the wall never changes all at once. The motion stops on hover, on focus
 * within the wall, while a picture is open, when the tab is hidden, when the visitor pauses it, and
 * never starts at all if the device asks for reduced motion.
 *
 * Why a window of cards rather than every set: the catalogue is forty-one sold sets holding five
 * hundred and forty-six photographs, and a wall that long buries the search box, costs a phone several megabytes
 * before the first picture is readable, and reads as a catalogue rather than a tool. So the wall shows
 * eight sets a day and the window walks through the whole catalogue, a day at a time, so a returning
 * visitor sees different sets and every photograph in `exampleTires.js` is reached in rotation. The
 * heading and the invitation to search stay above the cards, which is the action the wall exists to
 * earn.
 */
const PHOTO_MS = 5200;
const WALL_CARDS = 8;
const STAGGER_MS = 850;

const stillMotion = () => {
  if (typeof window === "undefined" || !window.matchMedia) return true;
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
};

/**
 * The sets, dealt out so no three in a row share a size where the supply allows otherwise.
 *
 * Four of the seven sets are 225/55R17. Left in folder order, the wall reads as one size repeated and
 * looks like a bug rather than a range. Grouping by size and taking one from each group in turn keeps
 * neighbours varied; the tie is broken by the order in `exampleTires.js` so the result is the same for
 * every visitor.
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
  // A set whose folder does not name a size keeps its place in the wall but sorts last: a card a
  // driver cannot read a size from is a weaker first impression than one they can.
  return [...dealt, ...unsized];
};

/**
 * The sets the wall shows today.
 *
 * Eight cards is two rows on a wide screen and four on a phone, which is as much as a driver scans
 * before deciding. The window starts at a different place each day so the catalogue is walked through
 * in rotation rather than the same eight leading forever, and the choice is made from the date alone -
 * no clock, no random number - so every visitor on a given day sees the same wall and nothing reorders
 * while a page is open.
 */
export const setsForDay = (list, count, date = new Date()) => {
  if (list.length <= count) return list;
  const day = Math.floor(date.getTime() / 86400000);
  const start = ((day % list.length) + list.length) % list.length;
  return Array.from({ length: count }, (_, offset) => list[(start + offset) % list.length]);
};

/**
 * One card's photograph, stepping through that set's pictures on its own clock.
 *
 * A card with a single picture never starts a timer, and the first step is delayed by the card's
 * position so seven cards do not all change on the same beat. All of a set's pictures are stacked and
 * cross-faded rather than swapped, so a slow connection shows the previous frame instead of a gap.
 */
const RotatingPhoto = ({ set, paused, still, index, onOpen }) => {
  const [photo, setPhoto] = useState(0);
  const shown = useRef(0);
  const count = set.photos.length;

  // A card only fetches pictures once it is near the screen. The wall is eight cards, four rows on a
  // phone, and the browser's own lazy loading still reaches more than a screen ahead: measured on the
  // live site, every card on the wall downloaded its photographs at once, 2.2 MB in total before the
  // first screen had settled. A card that has not been scrolled to has a plain tinted panel behind it
  // and nothing to read, which is the same thing a not-yet-loaded picture looked like, so deferring
  // it costs the visitor nothing and takes that weight off the first paint. Environments without an
  // observer (the test runner, and any browser old enough to lack one) start as if in view, which is
  // exactly the behaviour this component had before.
  const [near, setNear] = useState(() => typeof IntersectionObserver === "undefined");
  const holder = useRef(null);

  useEffect(() => {
    if (near) return undefined;
    const element = holder.current;
    if (!element || typeof IntersectionObserver === "undefined") {
      setNear(true);
      return undefined;
    }
    const observer = new IntersectionObserver((entries) => {
      if (entries.some((entry) => entry.isIntersecting)) {
        setNear(true);
        observer.disconnect();
      }
    }, { rootMargin: "400px 0px" });
    observer.observe(element);
    return () => observer.disconnect();
  }, [near]);

  useEffect(() => {
    if (!near || paused || still || count < 2) return undefined;
    let timer;
    let cancelled = false;
    const step = () => {
      const next = (shown.current + 1) % count;
      // The next picture is fetched before it is shown. A cross-fade to a picture the browser has not
      // decoded yet is a white rectangle for as long as the download takes, which on a phone is the
      // exact moment a driver decides whether the site is broken.
      const preload = new window.Image();
      let swapped = false;
      const swap = () => {
        if (cancelled || swapped) return;
        swapped = true;
        shown.current = next;
        setPhoto(next);
        schedule(PHOTO_MS);
      };
      preload.onload = swap;
      preload.onerror = swap;
      preload.src = set.photos[next].src;
      if (preload.complete) swap();
    };
    const schedule = (delay) => {
      timer = window.setTimeout(() => {
        if (document.hidden) schedule(600);
        else step();
      }, delay);
    };
    schedule(PHOTO_MS + ((index * STAGGER_MS) % (PHOTO_MS * count)));
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [near, paused, still, count, index, set]);

  // Only the frame on screen and the one after it are mounted, and only once the card is near the
  // screen. A card can hold thirty photographs, and mounting them all would make a phone download the
  // whole set to show the first frame - the opposite of what a wall of proof is for. The next frame is
  // fetched ahead of time, so the step is a swap rather than a blank rectangle while a picture arrives.
  const nextFrame = (photo + 1) % count;
  const frames = !near ? [] : count === 1 || nextFrame === photo ? [photo] : [photo, nextFrame];

  return (
    <button
      type="button"
      ref={holder}
      onClick={onOpen}
      className="t4t-focus group relative block w-full overflow-hidden rounded-2xl border border-[hsl(var(--t4t-hairline))] bg-card text-left shadow-[0_1px_2px_rgba(15,23,42,0.04)] transition-[border-color,box-shadow,transform] duration-200 hover:-translate-y-0.5 hover:border-[hsl(var(--t4t-cta))]/40 hover:shadow-[var(--t4t-shadow-lift)]"
      aria-label={`${set.size || "Tire set"}, recently sold. Look at ${count} ${count === 1 ? "photo" : "photos"}`}
      data-testid="example-tire-card"
    >
      <span className="relative block aspect-[3/4] overflow-hidden bg-[hsl(var(--t4t-surface-2))]">
        {frames.map((photoIndex) => {
          const item = set.photos[photoIndex];
          const current = photoIndex === photo;
          return (
            <img
              key={item.src}
              src={item.src}
              alt={item.alt}
              width={item.width}
              height={item.height}
              loading={current ? "eager" : "lazy"}
              decoding="async"
              className={`absolute inset-0 h-full w-full object-cover transition-opacity duration-500 ease-out group-hover:scale-[1.02] ${
                current ? "opacity-100" : "opacity-0"
              }`}
              data-testid={photoIndex === 0 ? "example-tire-photo" : undefined}
              aria-hidden={current ? undefined : "true"}
            />
          );
        })}
        <span className="absolute left-2 top-2 rounded-full bg-white/90 px-2 py-0.5 text-[11px] font-semibold uppercase tracking-[0.08em] text-[hsl(var(--t4t-slate))] shadow-[0_1px_2px_rgba(15,23,42,0.08)]">
          Sold
        </span>
      </span>
      <span className="flex items-baseline justify-between gap-2 px-3.5 py-3">
        <span className="text-sm font-semibold text-foreground">{set.size || "Tire set"}</span>
        <span className="text-xs text-[hsl(var(--t4t-slate))]">
          {count} {count === 1 ? "photo" : "photos"}
        </span>
      </span>
    </button>
  );
};

export default function ExampleTires({ onStart, className = "" }) {
  const ordered = useMemo(() => setsForDay(dealBySize(EXAMPLE_TIRES), WALL_CARDS), []);
  const [paused, setPaused] = useState(false);
  const [still, setStill] = useState(stillMotion);
  const [held, setHeld] = useState(false);
  const [open, setOpen] = useState(null);

  // A device that asks for less movement can change its mind mid-session, and this is the only
  // setting that decides whether anything on the wall moves.
  useEffect(() => {
    if (typeof window === "undefined" || !window.matchMedia) return undefined;
    const query = window.matchMedia("(prefers-reduced-motion: reduce)");
    const sync = () => setStill(query.matches);
    sync();
    query.addEventListener("change", sync);
    return () => query.removeEventListener("change", sync);
  }, []);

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

  const moving = !paused && !still && !held && open === null;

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
      <div className="flex flex-wrap items-end justify-between gap-x-6 gap-y-3">
        <div className="max-w-xl">
          <h2 id="examples-title" className="text-2xl font-bold tracking-tight sm:text-3xl">
            Recently sold
          </h2>
          <p className="mt-2 text-sm leading-relaxed text-[hsl(var(--t4t-slate))] sm:text-base">
            Real tires, fitted for drivers in Ontario. Add your city and size, and we will check what
            is near you.
          </p>
        </div>
        {/* The action sits with the heading on a wide screen so it is reachable without scanning the
            whole wall; on a phone it drops below the cards with the other controls. */}
        <button
          type="button"
          onClick={onStart}
          className="t4t-btn-primary t4t-focus group hidden shrink-0 sm:inline-flex"
          data-testid="example-tires-cta"
        >
          Find my tires
          <ArrowRight className="h-5 w-5" aria-hidden="true" />
        </button>
      </div>

      <ul
        className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-3 sm:gap-4 lg:grid-cols-4"
        data-testid="example-tire-grid"
      >
        {ordered.map((set, index) => (
          <li key={set.id}>
            <RotatingPhoto
              set={set}
              paused={!moving}
              still={still}
              index={index}
              onOpen={() => setOpen({ set, photo: 0 })}
            />
          </li>
        ))}
      </ul>

      <div className="mt-5 flex flex-wrap items-center gap-x-4 gap-y-3">
        <button
          type="button"
          onClick={onStart}
          className="t4t-btn-primary t4t-focus group w-full sm:hidden"
          data-testid="example-tires-cta-mobile"
        >
          Find my tires
          <ArrowRight className="h-5 w-5" aria-hidden="true" />
        </button>
        <p className="text-sm text-[hsl(var(--t4t-slate))]">
          Every set above is sold. Yours starts with your city and size.
        </p>
        {!still && (
          <button
            type="button"
            onClick={() => setPaused((current) => !current)}
            className="t4t-focus text-xs text-[hsl(var(--t4t-slate))] underline underline-offset-4"
            aria-pressed={paused}
            data-testid="example-tires-pause"
          >
            {paused ? "Resume photos" : "Pause photos"}
          </button>
        )}
      </div>

      {open && (
        <PhotoViewer
          photos={open.set.photos.map((photo) => ({ ...photo, url: photo.src }))}
          index={open.photo}
          alt={`${open.set.size || "Tire"} set, recently sold`}
          testId="example-tires-photos"
          onClose={closeViewer}
          onStep={stepViewer}
        />
      )}
    </section>
  );
}
