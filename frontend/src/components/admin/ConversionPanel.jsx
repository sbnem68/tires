import { useEffect, useState } from "react";
import { adminMetrics } from "@/lib/deskApi";

// Did the work turn into fittings? One line per stage, each rate counted against the stage before it
// by the backend, so the screen never does arithmetic of its own and two people never read different
// numbers off the same week.
//
// A dash means "nothing to divide by", which is a different fact from zero: no shop was asked yet is
// not the same as shops asked and none answered.
const rate = (value) => (typeof value === "number" ? `${value}%` : "\u2014");

export default function ConversionPanel({ token, city = "", days = 30 }) {
  const [data, setData] = useState(null);

  useEffect(() => {
    let live = true;
    if (!token || typeof adminMetrics !== "function") return undefined;
    (async () => {
      try {
        const result = await adminMetrics(token, days, city);
        if (live) setData(result);
      } catch (error) {
        // The funnel is context, not the work: if it cannot load, the desk still opens.
        if (live) setData(null);
      }
    })();
    return () => {
      live = false;
    };
  }, [token, city, days]);

  if (!data || !Array.isArray(data.stages)) return null;

  const requests = data.stages[0]?.count ?? 0;
  const came = data.stages[data.stages.length - 1]?.count ?? 0;
  const maxCount = Math.max(1, ...data.stages.map((s) => s.count || 0));
  const quality = data.quality || {};
  const notes = [];
  if (data.median_hours_to_first_answer !== null && data.median_hours_to_first_answer !== undefined) {
    notes.push(`Half of shops answer within ${data.median_hours_to_first_answer}h of being asked.`);
  }
  if (quality.leads_without_events) {
    notes.push(`${quality.leads_without_events} request${quality.leads_without_events === 1 ? "" : "s"} were never asked anywhere.`);
  }
  if (quality.demo_leads_excluded) {
    notes.push(`${quality.demo_leads_excluded} demo request${quality.demo_leads_excluded === 1 ? "" : "s"} left out.`);
  }
  const broken = (quality.quoted_without_confirmation || 0) + (quality.accepted_without_quote || 0)
    + (quality.booked_without_accepted_quote || 0) + (quality.came_without_booking || 0);

  return (
    <section className="rounded-2xl border bg-card p-4" data-testid="conversion-panel">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 className="text-base font-semibold">The last {data.window?.days || days} days</h2>
        <p className="text-xs text-muted-foreground">
          {requests === 0
            ? "No requests in this window, so there is no rate to show yet."
            : `${requests} requested, ${came} came in. Counted once per driver, from the day they asked.`}
        </p>
      </div>
      <div className="mt-3 overflow-hidden rounded-xl border border-muted">
        <table className="w-full text-sm">
          <thead className="bg-muted/30 text-left text-[11px] uppercase tracking-wide text-muted-foreground">
            <tr>
              <th className="px-3 py-1.5 font-medium">Stage</th>
              <th className="px-3 py-1.5 text-right font-medium">Drivers</th>
              <th className="px-3 py-1.5 text-right font-medium">From step before</th>
            </tr>
          </thead>
          <tbody>
            {data.stages.map((stage) => {
              const pct = requests > 0 ? Math.round(((stage.count || 0) / maxCount) * 100) : 0;
              return (
                <tr key={stage.key} className="border-t border-muted/70" data-testid="conversion-stage">
                  <td className="px-3 py-1.5">
                    <div className="flex items-center gap-2">
                      <span className="min-w-0 flex-1">{stage.label}</span>
                      {requests > 0 && (
                        <span
                          aria-hidden="true"
                          className="hidden h-1.5 w-16 overflow-hidden rounded-full bg-muted sm:inline-block"
                        >
                          <span
                            className="block h-full rounded-full bg-foreground/70"
                            style={{ width: `${pct}%` }}
                          />
                        </span>
                      )}
                    </div>
                  </td>
                  <td className="px-3 py-1.5 text-right font-medium tabular-nums" data-testid="conversion-count">
                    {stage.count}
                  </td>
                  <td className="px-3 py-1.5 text-right tabular-nums text-muted-foreground" data-testid="conversion-rate">
                    {rate(stage.rate_from_previous)}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      {notes.length > 0 ? (
        <p className="mt-2 text-xs text-muted-foreground" data-testid="conversion-notes">{notes.join(" ")}</p>
      ) : null}
      {broken > 0 ? (
        <p className="mt-1 text-xs text-destructive" data-testid="conversion-broken">
          {broken} row{broken === 1 ? "" : "s"} skip a step in the pipeline. The count above can be read,
          but the cause is worth a look.
        </p>
      ) : null}
    </section>
  );
}
