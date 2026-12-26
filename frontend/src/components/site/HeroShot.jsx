import { useEffect, useRef, useState } from "react";
import { HERO_PHOTOS } from "@/constants/exampleTires";

/**
 * The photograph in the hero, turning through Sam's own supplied pictures.
 *
 * Why it exists: the city list used to be the first thing under the headline, so a visitor on a phone
 * met a page of words and a button before seeing a single tire, and the photographs only began below
 * the fold. A driver with a tire problem decides in seconds whether the site is about their problem;
 * a real set on cracked asphalt settles it faster than any sentence. The reasoning behind that,
 * including why the pictures are unretouched, is in `docs/LANDING_TIRE_IMAGES_PLAN.md`.
 *
 * Why it moves: Sam asked for the tires to rotate in what a visitor sees when they land, because
 * motion is what separates a live tool from a brochure. The pictures cross-fade rather than slide, the
 * next one is fetched before it is shown, and the motion stops when the tab is hidden and never starts
 * at all if the device asks for reduced motion.
 *
 * What it deliberately does not do: no price, shop, city, condition, tread depth or stock claim, and
 * no caption. The "Sold" tag is the same one the recently sold cards carry, so the photograph can
 * never be read as stock a driver could buy.
 */
const DWELL_MS = 5200;

const stillMotion = () => {
  if (typeof window === "undefined" || !window.matchMedia) return true;
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
};

export default function HeroShot({ className = "" }) {
  const [photo, setPhoto] = useState(0);
  const [still, setStill] = useState(stillMotion);
  const shown = useRef(0);
  const count = HERO_PHOTOS.length;

  // A device that asks for less movement can change its mind mid-session.
  useEffect(() => {
    if (typeof window === "undefined" || !window.matchMedia) return undefined;
    const query = window.matchMedia("(prefers-reduced-motion: reduce)");
    const sync = () => setStill(query.matches);
    sync();
    query.addEventListener("change", sync);
    return () => query.removeEventListener("change", sync);
  }, []);

  useEffect(() => {
    if (still || count < 2) return undefined;
    let timer;
    let cancelled = false;
    const schedule = (delay) => {
      timer = window.setTimeout(() => {
        if (document.hidden) {
          schedule(600);
          return;
        }
        const next = (shown.current + 1) % count;
        // Fetch the next picture before showing it: a cross-fade to a file the browser has not decoded
        // yet is a blank rectangle exactly where the visitor is looking.
        const preload = new window.Image();
        let swapped = false;
        const swap = () => {
          if (cancelled || swapped) return;
          swapped = true;
          shown.current = next;
          setPhoto(next);
          schedule(DWELL_MS);
        };
        preload.onload = swap;
        preload.onerror = swap;
        preload.src = HERO_PHOTOS[next].src;
        if (preload.complete) swap();
      }, delay);
    };
    schedule(DWELL_MS);
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [still, count]);

  // Only the photograph on screen and the one after it are mounted. The hero used to mount all six,
  // and a phone paid for every one of them before it painted: they sit in the first screen, so the
  // browser fetched them immediately whatever their `loading` said. Two frames are all the cross-fade
  // needs - the outgoing one is replaced as the next becomes opaque - and the one after that is
  // fetched by the timer above before it is shown, so nothing on the way is a blank rectangle.
  const nextPhoto = (photo + 1) % count;
  const frames = count === 1 || nextPhoto === photo ? [photo] : [photo, nextPhoto];

  return (
    <div
      className={`relative max-w-md w-full overflow-hidden rounded-2xl bg-[hsl(var(--t4t-surface-2))] lg:max-w-none ${className}`}
      data-testid="hero-shot"
    >
      <span className="relative block aspect-[4/5] lg:aspect-[3/4]">
        {frames.map((index) => {
          const item = HERO_PHOTOS[index];
          const current = index === photo;
          return (
            <img
              key={item.src}
              src={item.src}
              alt={item.alt}
              width={item.width}
              height={item.height}
              loading={current ? "eager" : "lazy"}
              fetchPriority={current ? "high" : undefined}
              decoding="async"
              className={`absolute inset-0 h-full w-full object-cover transition-opacity duration-700 ease-out ${
                current ? "opacity-100" : "opacity-0"
              }`}
              data-testid={index === 0 ? "hero-shot-photo" : undefined}
              aria-hidden={current ? undefined : "true"}
            />
          );
        })}
        <span className="absolute left-3 top-3 rounded-full bg-white/90 px-2.5 py-1 text-[11px] font-semibold uppercase tracking-[0.08em] text-[hsl(var(--t4t-slate))] shadow-[0_1px_2px_rgba(15,23,42,0.08)]">
          Sold
        </span>
      </span>
    </div>
  );
}
