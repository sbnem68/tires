// The operator's one vocabulary for row status.
//
// Before this, each admin screen improvised its own status colour: emerald words here, amber chips
// there, bare text elsewhere. The Ecomiq shipment table is the calm reference: one soft pill with a
// dot, never a loud badge, so a dense table reads at a glance instead of shouting.
//
// Tone is semantic, not decorative:
//   good      — live and proceeding (active, booked, completed)
//   attention — needs a person soon (new, matched, quoted, draft, stale)
//   danger    — blocked or needs review (lost, needs_operator_review)
//   neutral   — parked, not failing (inactive / paused)
export const TONE_PILL = {
  good: "border-emerald-300 bg-emerald-50 text-emerald-900",
  attention: "border-amber-300 bg-amber-50 text-amber-900",
  danger: "border-red-300 bg-red-50 text-red-900",
  neutral:
    "border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] text-[hsl(var(--t4t-slate))]",
};

// The same tone, pressed. A strip that filters the table has to look different once it is filtering,
// or the table changes with nothing on screen explaining why. Solid tone + aria-pressed does that,
// and matches the amber "N active need weekly confirm" button this replaced. The fill sits at the
// 700 step, not 600, because white text on amber-600 and emerald-600 is under 4.5:1 at this size.
export const TONE_PILL_SELECTED = {
  good: "border-emerald-700 bg-emerald-700 text-white",
  attention: "border-amber-700 bg-amber-700 text-white",
  danger: "border-red-700 bg-red-700 text-white",
  neutral: "border-foreground bg-foreground text-background",
};

export const TONE_DOT = {
  good: "bg-emerald-500",
  attention: "bg-amber-500",
  danger: "bg-red-500",
  neutral: "bg-[hsl(var(--t4t-slate))]",
};

export const TONE_DOT_SELECTED = {
  good: "bg-white/80",
  attention: "bg-white/80",
  danger: "bg-white/80",
  neutral: "bg-background/80",
};

/** Map a raw status string to its tone name, so tables and strips never drift apart. */
export function statusTone(status) {
  switch (status) {
    case "active":
    case "booked":
    case "completed":
      return "good";
    case "new":
    case "matched":
    case "quoted":
    case "draft":
    case "stale":
      return "attention";
    case "lost":
    case "needs_operator_review":
      return "danger";
    default:
      return "neutral";
  }
}

/**
 * A read-only status pill. `label` overrides the raw string on screen (e.g. "paused" for
 * "inactive"); the tone is decided from the raw `status`.
 */
export default function StatusPill({ status, label, dot = true, testId }) {
  const tone = statusTone(status);
  return (
    <span
      className={`inline-flex items-center gap-1.5 whitespace-nowrap rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${TONE_PILL[tone]}`}
      data-testid={testId}
    >
      {dot && (
        <span aria-hidden="true" className={`h-1.5 w-1.5 shrink-0 rounded-full ${TONE_DOT[tone]}`} />
      )}
      {label ?? status}
    </span>
  );
}
