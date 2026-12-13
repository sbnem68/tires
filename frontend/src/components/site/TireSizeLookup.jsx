// The tire size lookup, framed.
//
// An embedded TireShopper lookup (Sam, 2026-12-13). It replaces the Wheel-Size widget and its
// attribution line. The frame is the only thing here that talks to another host, and it is boxed in
// so a driver cannot be taken off the wizard from inside it: the sandbox grants scripts and forms
// but not popups, top-level navigation or downloads, so a link inside the frame has nowhere to go
// that is not the frame itself. Typing the size below always works, with or without the frame.
//
// The theme is one constant so the frame can be matched to the page in one place.
export const LOOKUP_THEME = "dark";
export const LOOKUP_SRC = `https://tireshopper.com/embed/tire-size?theme=${LOOKUP_THEME}`;

export default function TireSizeLookup() {
  return (
    <section aria-labelledby="size-lookup-heading" data-testid="tire-size-lookup"
      className="rounded-xl border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] p-4">
      <div className="flex items-baseline justify-between gap-3">
        <p id="size-lookup-heading" className="text-sm font-semibold">Not sure of your size? Look it up</p>
        <span className="text-[11px] font-medium uppercase tracking-[0.08em] text-[hsl(var(--t4t-slate))]">Optional</span>
      </div>
      <div className="mt-3 flex justify-center">
        <iframe
          src={LOOKUP_SRC}
          width="100%"
          height="460"
          style={{ border: 0, maxWidth: 420 }}
          title="Tire size lookup by TireShopper"
          loading="lazy"
          sandbox="allow-scripts allow-same-origin allow-forms"
          referrerPolicy="no-referrer"
          data-testid="tire-size-lookup-frame"
        />
      </div>
      <p className="mt-2 text-sm text-[hsl(var(--t4t-slate))]">Then type the size below. Typing it yourself always works.</p>
    </section>
  );
}
