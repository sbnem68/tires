// The tire size lookup, framed.
//
// An embedded TireShopper lookup (Sam, 2026-12-13). It replaces the Wheel-Size widget and its
// attribution line. The frame is the only thing here that talks to another host, and it is boxed in
// so a driver cannot be taken off the wizard from inside it. The sandbox grants only what the
// embed's own code was read to need (AG-0148): scripts, and same-origin so its relative calls to
// /api/finder/* and /embed/api/sizes on tireshopper.com are not cross-origin. It has no real form
// submission (the form's submit is prevented), so allow-forms is not granted. Its two links
// ("Full details on TireShopper.com", "Powered by") open with target=_blank, which needs
// allow-popups; that is withheld on purpose, so they do nothing rather than take the driver away. Typing the size below always works, with or without the frame.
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

export default function TireSizeLookup() {
  return (
    <section aria-labelledby="size-lookup-heading" data-testid="tire-size-lookup"
      className="rounded-xl border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] p-4">
      <div className="flex items-baseline justify-between gap-3">
        <p id="size-lookup-heading" className="text-sm font-semibold">Not sure of your size? Look it up</p>
        <span className="text-[11px] font-medium uppercase tracking-[0.08em] text-[hsl(var(--t4t-slate))]">Optional</span>
      </div>
      <div className="mt-3 flex justify-center">
        {/* The strip covers the frame's bottom edge, where its own credit link sits, and takes the
            click so nothing under it can be pressed. The credit is restated below as plain text. */}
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
          <div aria-hidden="true" data-testid="tire-size-lookup-cover"
            className="absolute inset-x-0 bottom-0" style={{ height: 48, background: FRAME_GROUND }} />
        </div>
      </div>
      <p className="mt-2 text-center text-[11px] text-[hsl(var(--t4t-slate))]" data-testid="tire-size-lookup-credit">
        Powered by TireShopper.com
      </p>
    </section>
  );
}
