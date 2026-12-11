import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import AdminNav from "@/components/admin/AdminNav";
import { adminPipeline } from "@/lib/pipelineApi";
import { readAdminToken } from "@/lib/adminSession";

const msg = (error) => {
  const detail = error?.response?.data?.detail;
  if (error?.response?.status === 401) return "Admin token rejected.";
  return Array.isArray(detail) ? detail.join(" ") : typeof detail === "string" ? detail : "Request failed.";
};

// Age in the unit a person would say it in: minutes while it is still today, hours while it is still
// this week, days after that. One number, never "1d 4h 12m".
const age = (minutes) => {
  if (minutes === null || minutes === undefined) return "";
  if (minutes < 60) return `${minutes}m`;
  if (minutes < 60 * 24) return `${Math.floor(minutes / 60)}h`;
  return `${Math.floor(minutes / (60 * 24))}d`;
};

const input = "t4t-focus min-h-11 w-full rounded-lg border bg-background px-3 text-base";

function Tag({ children, tone = "border-muted text-muted-foreground" }) {
  return (
    <span className={`rounded-full border px-2 py-0.5 text-[11px] font-medium uppercase tracking-wide ${tone}`}>
      {children}
    </span>
  );
}

function Card({ lead }) {
  const title = lead.vehicle || lead.need_label || "Request";
  return (
    <Link
      to={`/admin/leads?lead=${lead.id}`}
      data-testid="pipeline-card"
      className="t4t-focus block rounded-xl border border-muted bg-background p-3 hover:border-foreground"
    >
      <div className="flex items-baseline justify-between gap-2">
        <span className="text-sm font-semibold tabular-nums">{lead.reference}</span>
        <span className="text-xs text-muted-foreground tabular-nums">{age(lead.age_minutes)}</span>
      </div>
      <p className="mt-1 line-clamp-2 text-sm">{title}</p>
      <p className="mt-0.5 text-xs text-muted-foreground">
        {[lead.tire_size, lead.city].filter(Boolean).join(" · ") || "No size or city on file"}
      </p>
      {lead.shop ? <p className="mt-1 text-xs text-muted-foreground">With {lead.shop}</p> : null}
      <div className="mt-2 flex flex-wrap gap-1">
        {lead.recheck_requested ? <Tag tone="border-amber-500/60 text-amber-700">Recheck asked</Tag> : null}
        {lead.released ? <Tag tone="border-emerald-600/60 text-emerald-700">Released</Tag> : null}
        {lead.asked && !lead.released ? <Tag>Asked</Tag> : null}
        {lead.is_demo ? <Tag>Demo</Tag> : null}
      </div>
    </Link>
  );
}

// The pipeline: every request in the stage it stands in, oldest first inside each column, so the top of
// a column is the thing that has waited longest. It is an index, not a workspace - clicking a card opens
// the lead's own panel, because a lead must not be editable in two places.
export default function AdminPipelinePage() {
  const [token] = useState(readAdminToken);
  const [city, setCity] = useState("");
  const [applied, setApplied] = useState("");
  const [board, setBoard] = useState(null);
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(async (citySlug = applied) => {
    if (!token) {
      setNotice("Enter the admin token to open the board.");
      return;
    }
    setBusy(true);
    setNotice("");
    try {
      setBoard(await adminPipeline(token, { city: citySlug }));
    } catch (error) {
      setNotice(msg(error));
      setBoard(null);
    } finally {
      setBusy(false);
    }
  }, [token, applied]);

  // A signed-in tab opens on the board, the same way the desk opens on the day.
  useEffect(() => {
    if (token) load("");
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const apply = (event) => {
    event.preventDefault();
    setApplied(city.trim());
    load(city.trim());
  };

  const stages = board?.stages || [];

  return (
    <main className="mx-auto max-w-7xl px-4 py-8" data-testid="admin-pipeline">
      <meta name="robots" content="noindex" />
      <AdminNav />
      <h1 className="text-2xl font-semibold">Pipeline</h1>
      <p className="mt-1 max-w-2xl text-sm text-muted-foreground">
        Every request in the stage it stands in, oldest first. The top of a column is the request that
        has waited longest. Read-only: open a card to work the lead on its own panel.
      </p>

      <form onSubmit={apply} className="mt-4 flex flex-col gap-2 sm:flex-row">
        <input
          className={`${input} sm:max-w-[12rem]`}
          placeholder="City (blank = all)"
          value={city}
          onChange={(event) => setCity(event.target.value)}
          data-testid="pipeline-city"
        />
        <button
          type="submit"
          disabled={busy}
          className="t4t-focus min-h-11 rounded-lg bg-foreground px-4 font-medium text-background disabled:opacity-50"
        >
          {busy ? "Loading..." : "Load board"}
        </button>
      </form>

      {notice ? <p className="mt-3 text-sm" data-testid="pipeline-notice">{notice}</p> : null}

      {board ? (
        <p className="mt-4 text-sm text-muted-foreground" data-testid="pipeline-total">
          {board.total} request{board.total === 1 ? "" : "s"} in {board.city}
          {board.truncated ? " (showing the most recent 200)" : ""}.
        </p>
      ) : null}

      {board ? (
        <div className="mt-4 overflow-x-auto pb-2">
          <div className="grid auto-cols-[minmax(13rem,1fr)] grid-flow-col gap-3">
            {stages.map((stage) => (
              <section
                key={stage.key}
                data-testid={`pipeline-column-${stage.key}`}
                className="rounded-2xl border border-muted bg-muted/20 p-3"
              >
                <div className="flex items-baseline justify-between gap-2">
                  <h2 className="text-sm font-semibold uppercase tracking-wide">{stage.label}</h2>
                  <span className="text-sm tabular-nums text-muted-foreground">{stage.count}</span>
                </div>
                <p className="mt-0.5 text-[11px] text-muted-foreground">
                  {stage.count === 0 ? "Nothing here" : `Oldest ${age(stage.oldest_minutes) || "—"}`}
                </p>
                <div className="mt-2 space-y-2">
                  {stage.leads.map((lead) => <Card key={lead.id} lead={lead} />)}
                </div>
              </section>
            ))}
          </div>
        </div>
      ) : null}
    </main>
  );
}
