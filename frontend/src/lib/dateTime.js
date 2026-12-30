// Instants are UTC on the wire; appointments are displayed in the market's IANA zone.
// Older API records may omit an offset: they were stored as UTC, not browser-local time.
const asDate = (value) => {
  if (!value) return null;
  const text = String(value);
  const normalized = /(?:Z|[+-]\d\d:\d\d)$/i.test(text) ? text : `${text}Z`;
  const date = new Date(normalized);
  return Number.isNaN(date.getTime()) ? null : date;
};

export function formatInstant(value, timeZone) {
  const date = asDate(value);
  if (!date) return value || "";
  try {
    return new Intl.DateTimeFormat("en-CA", {
      ...(timeZone ? { timeZone } : {}), year: "numeric", month: "short", day: "numeric",
      hour: "numeric", minute: "2-digit", timeZoneName: "short",
    }).format(date);
  } catch (_) {
    return `${date.toISOString().replace("T", " ").slice(0, 16)} UTC`;
  }
}

export function instantToLocalInput(value, timeZone) {
  const date = asDate(value);
  if (!date || !timeZone) return "";
  try {
    const parts = new Intl.DateTimeFormat("en-CA", {
      timeZone, year: "numeric", month: "2-digit", day: "2-digit",
      hour: "2-digit", minute: "2-digit", hourCycle: "h23",
    }).formatToParts(date);
    const part = (type) => parts.find((p) => p.type === type)?.value;
    return `${part("year")}-${part("month")}-${part("day")}T${part("hour")}:${part("minute")}`;
  } catch (_) { return ""; }
}
