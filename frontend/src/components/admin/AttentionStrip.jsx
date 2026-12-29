import { Link } from "react-router-dom";
import { TONE_DOT, TONE_DOT_SELECTED, TONE_PILL, TONE_PILL_SELECTED } from "@/components/admin/StatusPill";

// One shared "needs attention" strip for the admin screens.
//
// The desk already had a health strip; the offers screen had a lone "stale" button. This is the one
// primitive both should use, so every screen surfaces the few things that need a person *today* in the
// same place and the same voice. It renders nothing when nothing needs attention, so a clean day is
// quiet rather than empty.
//
// items: [{ key, value, label, tone ("good"|"attention"|"danger"|"neutral"), to? (route) |
//          onSelect? (callback), selected? (bool), testId? }]. Give `to` or `onSelect` to make an
//          item actionable; omit both for a read-only chip. Zero-value items are hidden.
//
// `selected` only means something on an `onSelect` item: it marks a pill whose filter is currently
// applied, so the table it narrowed never changes without the control saying why. A `to` link
// navigates instead of toggling, so it stays unpressed.
export default function AttentionStrip({ title = "Needs attention", items = [], testId = "attention-strip" }) {
  const visible = (items || []).filter((item) => item && Number(item.value) > 0);
  if (visible.length === 0) return null;

  const pill = (tone, selected) => {
    if (selected) return TONE_PILL_SELECTED[tone] || TONE_PILL_SELECTED.neutral;
    return TONE_PILL[tone] || TONE_PILL.neutral;
  };
  const dot = (tone, selected) => {
    if (selected) return TONE_DOT_SELECTED[tone] || TONE_DOT_SELECTED.neutral;
    return TONE_DOT[tone] || TONE_DOT.neutral;
  };
  const chip = (item, selected) => (
    <>
      <span aria-hidden="true" className={`h-1.5 w-1.5 shrink-0 rounded-full ${dot(item.tone, selected)}`} />
      {item.value} {item.label}
    </>
  );

  return (
    <div
      className="mt-3 flex flex-wrap items-center gap-2 rounded-xl border bg-muted/25 px-3 py-2 text-xs"
      data-testid={testId}
    >
      <span className="font-semibold uppercase tracking-[0.08em] text-muted-foreground">{title}</span>
      {visible.map((item) => {
        if (item.to) {
          return (
            <Link
              key={item.key}
              to={item.to}
              className={`t4t-focus inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 font-semibold ${pill(item.tone, false)}`}
              data-testid={item.testId}
            >
              {chip(item, false)}
            </Link>
          );
        }
        if (item.onSelect) {
          const selected = Boolean(item.selected);
          return (
            <button
              key={item.key}
              type="button"
              onClick={item.onSelect}
              aria-pressed={selected}
              className={`t4t-focus inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 font-semibold ${pill(item.tone, selected)}`}
              data-testid={item.testId}
            >
              {chip(item, selected)}
            </button>
          );
        }
        return (
          <span
            key={item.key}
            className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 font-semibold ${pill(item.tone, false)}`}
            data-testid={item.testId}
          >
            {chip(item, false)}
          </span>
        );
      })}
    </div>
  );
}
