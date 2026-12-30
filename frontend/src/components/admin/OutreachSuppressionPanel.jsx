import { useEffect, useState } from "react";
import {
  adminAddOutreachSuppression,
  adminListOutreachSuppressions,
  adminReleaseOutreachSuppression,
} from "@/lib/prospectsApi";

const REASONS = [
  ["stop_reply", "Asked us to stop"],
  ["unsubscribe", "Unsubscribed"],
  ["operator_request", "Taken by phone or in person"],
  ["complaint", "Complaint"],
  ["import", "Carried over from another list"],
];
const SOURCES = [
  ["shop_reply", "Shop replied"],
  ["prospect_reply", "Prospect replied"],
  ["driver_reply", "Driver replied"],
  ["public_unsubscribe", "Unsubscribe link"],
  ["admin", "Desk recorded it"],
  ["import", "Imported list"],
];

const msg = (error) => {
  const detail = error?.response?.data?.detail;
  if (error?.response?.status === 401) return "Admin token rejected.";
  return typeof detail === "string" ? detail : "Request failed.";
};

/**
 * The do-not-contact list an operator can see and change.
 *
 * It is collapsed by default so the call list stays the page's subject; opening it is what loads the
 * addresses. A release needs a note because the original request stays in the history either way.
 */
export default function OutreachSuppressionPanel({ token }) {
  const [open, setOpen] = useState(false);
  const [loaded, setLoaded] = useState(false);
  const [rows, setRows] = useState([]);
  const [email, setEmail] = useState("");
  const [reason, setReason] = useState("stop_reply");
  const [source, setSource] = useState("shop_reply");
  const [note, setNote] = useState("");
  const [releaseNote, setReleaseNote] = useState({});
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [loading, setLoading] = useState(false);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!open || loaded || !token) return undefined;
    let alive = true;
    setLoading(true);
    adminListOutreachSuppressions(token)
      .then((data) => {
        if (!alive) return;
        setRows(data.suppressions || []);
        setLoaded(true);
      })
      .catch((err) => alive && setError(msg(err)))
      .finally(() => alive && setLoading(false));
    return () => { alive = false; };
  }, [open, loaded, token]);

  const add = async (event) => {
    event.preventDefault();
    if (!email.trim()) return;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const result = await adminAddOutreachSuppression(token, { email, reason, source, note });
      setNotice(result.already_suppressed
        ? `${result.email} was already on the list. Nothing changed.`
        : `${result.email} will not receive outreach.`);
      setEmail("");
      setNote("");
      const data = await adminListOutreachSuppressions(token);
      setRows(data.suppressions || []);
      setLoaded(true);
    } catch (err) {
      setError(msg(err));
    } finally {
      setBusy(false);
    }
  };

  const release = async (row) => {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await adminReleaseOutreachSuppression(token, row.id, releaseNote[row.id] || "");
      setNotice(`${row.email} can receive outreach again. The original request stays in the history.`);
      setRows((current) => current.filter((item) => item.id !== row.id));
    } catch (err) {
      setError(msg(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="mt-4 rounded-2xl border bg-card" data-testid="outreach-suppression-panel">
      <button
        type="button"
        className="flex w-full items-center justify-between gap-3 px-4 py-3 text-left"
        onClick={() => setOpen((value) => !value)}
        aria-expanded={open}
        data-testid="outreach-suppression-toggle"
      >
        <span>
          <span className="text-sm font-semibold">Do not contact</span>
          <span className="ml-2 text-xs text-muted-foreground">Addresses that asked us to stop outreach</span>
        </span>
        <span className="text-xs font-medium text-muted-foreground">{open ? "Hide" : "Open"}</span>
      </button>

      {open && (
        <div className="border-t px-4 py-3">
          <p className="text-xs text-muted-foreground">
            A stop here blocks pitches, shop requests, nudges and rack-drop notes. Booking directions,
            receipts and other mail the person asked for still send.
          </p>

          {error && (
            <p className="mt-2 rounded-lg border bg-muted/40 px-3 py-2 text-sm font-medium text-destructive"
               role="alert" data-testid="outreach-suppression-error">
              {error}
            </p>
          )}
          {notice && (
            <p className="mt-2 rounded-lg border bg-muted/40 px-3 py-2 text-sm font-medium" role="status"
               data-testid="outreach-suppression-notice">
              {notice}
            </p>
          )}

          <form className="mt-3 grid gap-2 sm:grid-cols-2" onSubmit={add}>
            <label className="text-xs font-medium">
              Email address
              <input
                className="mt-1 min-h-10 w-full rounded-lg border bg-background px-3 text-sm"
                type="email"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                placeholder="owner@shop.example"
                data-testid="outreach-suppression-email"
              />
            </label>
            <label className="text-xs font-medium">
              Why
              <select
                className="mt-1 min-h-10 w-full rounded-lg border bg-background px-3 text-sm"
                value={reason}
                onChange={(event) => setReason(event.target.value)}
                data-testid="outreach-suppression-reason"
              >
                {REASONS.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
              </select>
            </label>
            <label className="text-xs font-medium">
              Where they asked
              <select
                className="mt-1 min-h-10 w-full rounded-lg border bg-background px-3 text-sm"
                value={source}
                onChange={(event) => setSource(event.target.value)}
                data-testid="outreach-suppression-source"
              >
                {SOURCES.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
              </select>
            </label>
            <label className="text-xs font-medium">
              Note
              <input
                className="mt-1 min-h-10 w-full rounded-lg border bg-background px-3 text-sm"
                value={note}
                onChange={(event) => setNote(event.target.value)}
                placeholder="Optional detail for the record"
                data-testid="outreach-suppression-note"
              />
            </label>
            <button
              type="submit"
              className="t4t-focus min-h-10 rounded-lg border bg-foreground px-4 text-sm font-semibold text-background disabled:opacity-50 sm:col-span-2"
              disabled={busy || !email.trim()}
              data-testid="outreach-suppression-add"
            >
              Add to do not contact
            </button>
          </form>

          <div className="mt-4">
            {loading && !rows.length ? (
              <p className="text-sm text-muted-foreground">Loading the list…</p>
            ) : rows.length === 0 ? (
              <p className="text-sm text-muted-foreground" data-testid="outreach-suppression-empty">
                No addresses are suppressed. Outreach can reach every address on file.
              </p>
            ) : (
              <ul className="space-y-2">
                {rows.map((row) => (
                  <li key={row.id} className="rounded-xl border p-3" data-testid="outreach-suppression-row">
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <div>
                        <p className="text-sm font-semibold">{row.email}</p>
                        <p className="mt-0.5 text-xs text-muted-foreground">
                          {REASONS.find(([value]) => value === row.reason)?.[1] || row.reason}
                          {" · "}
                          {SOURCES.find(([value]) => value === row.source)?.[1] || row.source}
                          {row.created_by ? ` · recorded by ${row.created_by}` : ""}
                        </p>
                        {row.note && <p className="mt-1 text-xs">{row.note}</p>}
                      </div>
                      <div className="flex flex-wrap items-center gap-2">
                        <input
                          className="min-h-9 rounded-lg border bg-background px-2 text-xs"
                          placeholder="Why release it"
                          value={releaseNote[row.id] || ""}
                          onChange={(event) => setReleaseNote((current) => ({
                            ...current, [row.id]: event.target.value,
                          }))}
                          aria-label={`Release note for ${row.email}`}
                          data-testid="outreach-suppression-release-note"
                        />
                        <button
                          type="button"
                          className="t4t-focus min-h-9 rounded-lg border px-3 text-xs font-semibold disabled:opacity-50"
                          onClick={() => release(row)}
                          disabled={busy}
                          data-testid="outreach-suppression-release"
                        >
                          Release
                        </button>
                      </div>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      )}
    </section>
  );
}
