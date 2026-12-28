import { useCallback, useEffect, useState } from "react";
import { adminEmails, adminSendDigest } from "@/lib/deskApi";

/**
 * The wire, as the desk sees it: what the product has written, to whom, and whether it left the server.
 *
 * Kept compact so the operator can audit outbound emails without scrolling through a wall of prose,
 * with a direct shortcut to Email settings whenever delivery is not connected.
 */

const stamp = (iso) => {
  if (!iso) return "";
  const when = new Date(iso);
  return `${when.toLocaleDateString(undefined, { month: "short", day: "numeric" })} ${when.toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit" })}`;
};

const STATUS_TONE = {
  sent: "border-emerald-300 bg-emerald-50 text-emerald-900",
  failed: "border-destructive/40 bg-destructive/10 text-destructive",
  held: "border-amber-300 bg-amber-50 text-amber-900",
  skipped: "border-muted text-muted-foreground",
};

const STATUS_WORDS = {
  sent: "sent",
  failed: "failed",
  held: "held",
  skipped: "no address",
};

const AUDIENCES = [
  { key: "", label: "All" },
  { key: "driver", label: "Driver" },
  { key: "shop", label: "Shop" },
  { key: "admin", label: "Desk" },
];

export default function EmailPanel({ token }) {
  const [wire, setWire] = useState(null);
  const [audience, setAudience] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(async (selectedAudience = audience) => {
    if (!token || typeof adminEmails !== "function") return;
    try {
      const data = selectedAudience
        ? await adminEmails(token, 10, { audience: selectedAudience })
        : await adminEmails(token, 10);
      setWire(data);
    } catch (error) {
      setNotice(error?.response?.data?.detail || "Could not read the email record.");
    }
  }, [token, audience]);

  useEffect(() => { load(); }, [load]);

  const digest = async (dryRun) => {
    if (typeof adminSendDigest !== "function") return;
    setBusy(true);
    setNotice("");
    try {
      const result = await adminSendDigest(token, dryRun);
      setNotice(
        dryRun
          ? `Preview: ${result.subject}`
          : result.deduped
            ? "Today's digest has already gone."
            : result.sent
              ? `Digest sent to ${result.recipients} ${result.recipients === 1 ? "person" : "people"}.`
              : "The digest did not send. Check the email settings."
      );
      if (!dryRun) await load();
    } catch (error) {
      setNotice(error?.response?.data?.detail || "The digest did not send.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="rounded-2xl border bg-card p-4" data-testid="email-panel">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 className="text-base font-semibold">What we&rsquo;ve sent</h2>
        <span className="text-xs text-muted-foreground">Exact outbound log · read-only</span>
      </div>
      <p className="mt-1 text-xs text-muted-foreground">
        Every driver, shop, and desk email, with the exact words. Nothing here resends: whether a driver
        or shop heard from us can be checked from one place, not guessed at.
      </p>

      <div className="mt-2.5 flex flex-wrap gap-1.5" role="group" aria-label="Filter emails by audience">
        {AUDIENCES.map((item) => (
          <button
            key={item.key || "all"}
            type="button"
            onClick={() => setAudience(item.key)}
            className={`t4t-focus rounded-full border px-2.5 py-0.5 text-xs font-medium ${
              audience === item.key
                ? "border-foreground bg-foreground text-background"
                : "bg-background text-muted-foreground hover:border-foreground"
            }`}
            data-testid={`email-filter-${item.key || "all"}`}
          >
            {item.label}
          </button>
        ))}
      </div>

      {wire && !wire.delivers ? (
        <div
          className="mt-2.5 flex flex-wrap items-center justify-between gap-2 rounded-lg border border-amber-300 bg-amber-50 px-3 py-2 text-xs text-amber-900"
          data-testid="email-transport-warning"
        >
          <span>
            {wire.configured
              ? `Email transport (${wire.transport}) is configured but not verified by a successful send yet.`
              : `Email is not connected on this deployment (${wire.transport}). Messages are recorded in full but nothing leaves the server yet.`}
          </span>
          <a href="/admin/settings" className="shrink-0 font-semibold underline">
            {wire.configured ? "Verify mailbox" : "Connect mailbox"}
          </a>
        </div>
      ) : null}

      <div className="mt-3 max-h-72 space-y-1.5 overflow-y-auto pr-0.5">
        {(wire?.messages || []).map((message) => (
          <details key={message.id} className="rounded-xl border border-muted px-3 py-2 text-xs sm:text-sm" data-testid="email-row">
            <summary className="cursor-pointer">
              <span className="font-medium">{message.label}</span>
              {" · "}
              <span className="text-muted-foreground">{message.to || "no address"}</span>
              {" · "}
              <span className={`rounded-full border px-2 py-0.5 text-[11px] ${STATUS_TONE[message.status] || ""}`}>
                {STATUS_WORDS[message.status] || message.status}
              </span>
              {" · "}
              <span className="text-muted-foreground">{stamp(message.created_at)}</span>
            </summary>
            <p className="mt-2 font-medium">{message.subject}</p>
            <pre className="mt-1.5 whitespace-pre-wrap break-words font-sans text-xs text-muted-foreground" data-testid="email-body">
              {message.body}
            </pre>
            {message.error ? (
              <p className="mt-1 text-xs text-destructive">Transport said: {message.error}</p>
            ) : null}
          </details>
        ))}
        {wire && wire.messages.length === 0 ? (
          <p className="text-sm text-muted-foreground" data-testid="email-empty">
            Nothing has been sent yet. The first message goes out with the first request or receipt.
          </p>
        ) : null}
      </div>

      <div className="mt-3 flex flex-wrap items-center gap-2 border-t pt-3">
        <button
          type="button"
          className="t4t-focus min-h-9 rounded-lg border px-3 text-xs font-medium hover:border-foreground disabled:opacity-50"
          onClick={() => digest(false)}
          disabled={busy}
          data-testid="email-digest-send"
        >
          Send today&rsquo;s digest
        </button>
        <button
          type="button"
          className="t4t-focus min-h-9 rounded-lg px-2 text-xs underline disabled:opacity-50"
          onClick={() => digest(true)}
          disabled={busy}
          data-testid="email-digest-preview"
        >
          Preview it
        </button>
        <span className="text-xs text-muted-foreground">One message a day, to whoever works the desk.</span>
      </div>
      {notice ? (
        <p className="mt-2 text-xs font-medium" data-testid="email-notice">{notice}</p>
      ) : null}
    </section>
  );
}
