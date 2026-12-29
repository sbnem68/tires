import { ArrowDown } from "lucide-react";

// The tire size lookup, framed.
//
// An embedded TireShopper lookup (Sam, 2026-12-13). It replaces the Wheel-Size widget and its
// attribution line. The frame is the only thing here that talks to another host, and it is boxed in
// so a driver cannot be taken off the wizard from inside it. The sandbox grants only what the
// embed's own code was read to need (AG-0148): scripts, and same-origin so its relative calls to
// /api/finder/* and /embed/api/sizes on tireshopper.com are not cross-origin. It has no real form
// submission (the form's submit is prevented), so allow-forms is not granted. Its two links
// ("Full details on TireShopper.com", "Powered by") open with target=_blank, which needs
// allow-popups; that is withheld on purpose, so they cannot open a new window.
//
// Defense-in-depth on the results zone (AG-0218): the Year/Make/Model/Trim dropdowns occupy the
// top ~255px of the 460px frame, while the read-only "Factory tire size" result and the "Full
// details on TireShopper.com" link sit below them. A transparent shield from top: 268px to
// bottom: 48px keeps every tire size readable while absorbing left-clicks, middle-clicks,
// right-clicks and hover on the in-frame link, and clicking it jumps straight to the size box
// below so a driver never hits a dead link or leaves the flow.
//
// The theme is one constant so the frame can be matched to the page in one place.
// Light, with the site's own button blue (hsl 214 88% 40%) as the accent, so the frame reads as part
// of the page: TireShopper draws a strip of that colour across the top and uses it on its borders.
export const LOOKUP_THEME = "light";
export const LOOKUP_ACCENT = "0c60c0";
export const LOOKUP_SRC = `https://tireshopper.com/embed/tire-size?theme=${LOOKUP_THEME}&accent=${LOOKUP_ACCENT}`;

// The frame's own page is this colour in light mode, so a strip of it can sit over the frame's bottom
// edge without showing as a box.
const FRAME_GROUND = "#f6f7f6";

export default function TireSizeLookup({ onJumpToInput } = {}) {
  return (
    <section aria-labelledby="size-lookup-heading" data-testid="tire-size-lookup"
      className="rounded-xl border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] p-4">
      <div className="flex items-baseline justify-between gap-3">
        <p id="size-lookup-heading" className="text-sm font-semibold">Not sure of your size? Look it up</p>
        <span className="text-[11px] font-medium uppercase tracking-[0.08em] text-[hsl(var(--t4t-slate))]">Optional</span>
      </div>
      <p className="mt-1 text-xs leading-relaxed text-[hsl(var(--t4t-slate))] text-pretty" data-testid="tire-size-lookup-guide">
        Use this finder to check your size, then type the result in the required box below to continue.
      </p>
      <div className="mt-3 flex justify-center">
        {/* The bottom strip covers the frame's own credit link; the transparent shield above it
            keeps the results readable while blocking all clicks and right-clicks on the in-frame
            "Full details on TireShopper.com" link and routing a tap straight to the size box. */}
        <div className="relative w-full overflow-hidden rounded-lg border border-[hsl(var(--t4t-hairline))] shadow-sm" style={{ maxWidth: 420, background: FRAME_GROUND }}>
          <iframe
            src={LOOKUP_SRC}
            width="100%"
            height="460"
            style={{ border: 0, maxWidth: 420, display: "block" }}
            title="Tire size lookup by TireShopper"
            loading="lazy"
            sandbox="allow-scripts allow-same-origin"
            referrerPolicy="no-referrer"
            data-testid="tire-size-lookup-frame"
          />
          <div
            aria-hidden="true"
            data-testid="tire-size-lookup-result-shield"
            className="absolute inset-x-0"
            style={{ top: 268, bottom: 48, background: "transparent", cursor: onJumpToInput ? "pointer" : "default" }}
            title="Type your tire size in the box below to continue"
            onClick={() => onJumpToInput?.()}
            onContextMenu={(event) => event.preventDefault()}
          />
          <div aria-hidden="true" data-testid="tire-size-lookup-cover"
            className="absolute inset-x-0 bottom-0" style={{ height: 48, background: FRAME_GROUND }} />
        </div>
      </div>
      <div
        className="mt-3 flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[hsl(var(--t4t-cta))]/25 bg-[hsl(var(--t4t-wash-1))] px-3 py-2.5"
        data-testid="tire-size-lookup-handoff"
      >
        <p className="flex items-center gap-2 text-xs font-semibold text-foreground text-pretty">
          <ArrowDown className="h-4 w-4 shrink-0 text-[hsl(var(--t4t-cta))]" aria-hidden="true" />
          Got your size? Type it in the box below to continue. Check it against your tire sidewall.
        </p>
        {onJumpToInput && (
          <button
            type="button"
            onClick={onJumpToInput}
            data-testid="tire-size-lookup-jump"
            className="t4t-focus shrink-0 rounded-md px-2 py-1 text-xs font-semibold text-[hsl(var(--t4t-cta))] underline underline-offset-4 hover:opacity-80"
          >
            Go to size box
          </button>
        )}
      </div>
      <p className="mt-2 text-center text-[11px] text-[hsl(var(--t4t-slate))]" data-testid="tire-size-lookup-credit">
        Powered by TireShopper.com
      </p>
    </section>
  );
}
