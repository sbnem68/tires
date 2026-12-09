import { useCallback, useEffect, useState } from "react";
import { adminEmails, adminSendDigest } from "@/lib/deskApi";

/**
 * The wire, as the desk sees it: what the product has written, to whom, and whether it left the server.
 *
 * It is one panel rather than a screen of its own because the operator's question is always the same -
 * "did that shop get the thing we said we sent?" - and it is asked from the desk, not from a mail
 * console. The list is short and the words are the words: a shop's email is never summarised back to an
 * operator, because a summary is how two people end up believing different things were promised.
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

export default function EmailPanel({ token }) {
  const [wire, setWire] = useState(null);
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    if (!token) return;
    try {
      setWire(await adminEmails(token, 10));
    } catch (error) {
      setNotice(error?.response?.data?.detail || "Could not read the email record.");
    }
  }, [token]);

  useEffect(() => { load(); }, [load]);

  const digest = async (dryRun) => {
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
    <section className="mt-8" data-testid="email-panel">
      <h2 className="text-lg font-semibold">What we&rsquo;ve sent</h2>
      <p className="mt-1 max-w-2xl text-sm text-muted-foreground">
        Every shop email and desk alert, with the exact words. Nothing here resends: a shop that says it
        never arrived can be checked, not guessed at.
      </p>

      {wire && !wire.delivers ? (
        <p className="mt-2 rounded-lg border border-amber-300 bg-amber-50 p-3 text-sm text-amber-900" data-testid="email-transport-warning">
          Email is not connected on this deployment ({wire.transport}). Messages are recorded in full but
          nothing leaves the server yet.
        </p>
      ) : null}

      <div className="mt-3 space-y-2">
        {(wire?.messages || []).map((message) => (
          <details key={message.id} className="rounded-xl border border-muted p-3 text-sm" data-testid="email-row">
            <summary className="cursor-pointer">
              <span className="font-medium">{message.label}</span>
              {" · "}
              <span className="text-muted-foreground">{message.to || "no address"}</span>
              {" · "}
              <span className={`rounded-full border px-2 py-0.5 text-xs ${STATUS_TONE[message.status] || ""}`}>
                {STATUS_WORDS[message.status] || message.status}
              </span>
              {" · "}
              <span className="text-muted-foreground">{stamp(message.created_at)}</span>
            </summary>
            <p className="mt-2 font-medium">{message.subject}</p>
            <pre className="mt-2 whitespace-pre-wrap break-words font-sans text-muted-foreground" data-testid="email-body">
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

      <div className="mt-3 flex flex-wrap items-center gap-3">
        <button
          type="button"
          className="t4t-focus min-h-11 rounded-lg border px-4 font-medium disabled:opacity-50"
          onClick={() => digest(false)}
          disabled={busy}
          data-testid="email-digest-send"
        >
          Send today&rsquo;s digest
        </button>
        <button
          type="button"
          className="t4t-focus min-h-11 rounded-lg px-2 underline disabled:opacity-50"
          onClick={() => digest(true)}
          disabled={busy}
          data-testid="email-digest-preview"
        >
          Preview it
        </button>
        <span className="text-xs text-muted-foreground">One message a day, to whoever works the desk.</span>
      </div>
      {notice ? (
        <p className="mt-2 text-sm" data-testid="email-notice">{notice}</p>
      ) : null}
    </section>
  );
}
