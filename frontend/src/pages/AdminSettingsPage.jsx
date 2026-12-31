import { useCallback, useEffect, useState } from "react";
import AdminNav from "@/components/admin/AdminNav";
import DriverDataPanel from "@/components/admin/DriverDataPanel";
import { readAdminToken } from "@/lib/adminSession";
import { formatInstant } from "@/lib/dateTime";
import {
  adminGetEmailProviders,
  adminGetEmailSettings,
  adminCheckPublicLinks,
  adminSaveEmailSettings,
  adminTestEmail,
} from "@/lib/settingsApi";

/**
 * The mailbox, owned from the desk.
 *
 * Every message the product sends - the ask to a shop, the quote to a driver, the sign-in link, the
 * Monday receipt - leaves through one transport, and until this screen existed that transport could
 * only be changed by whoever had the host's environment. The consequence was measurable: a desk that
 * could say "the ask did not send" and had no way to fix it.
 *
 * So the form is deliberately literal. Each field shows the value in use, and where that value came
 * from: saved here, taken from the deployment's environment, or not set at all. Clearing a field is
 * not a way to switch something off by accident - it hands the setting back to the environment.
 * The password is the one field that never comes back: blank means "keep the saved one", and there is
 * a separate, deliberate button to remove it.
 */

const msg = (error) => {
  const detail = error?.response?.data?.detail;
  if (error?.response?.status === 403) {
    return "Only an owner can change the mailbox. Ask an owner to make the change.";
  }
  if (error?.response?.status === 401) return "That session ended. Sign in again.";
  if (detail && typeof detail === "object" && detail.message) {
    return detail.field ? `${detail.message}` : detail.message;
  }
  if (typeof detail === "string") return detail;
  return "The settings could not be saved. Check the connection and try again.";
};

const when = (value) => {
  if (!value) return "never";
  return formatInstant(value);
};

const input = "t4t-focus min-h-11 w-full rounded-lg border bg-background px-3 text-base";

const LINK_TONE = {
  ok: "border-emerald-300 bg-emerald-50 text-emerald-900",
  bad: "border-amber-300 bg-amber-50 text-amber-900",
  unknown: "border-muted bg-muted/30 text-muted-foreground",
};

// Three states, because "we have not asked yet" is not the same sentence as "we asked and it is fine",
// and an operator deciding whether to trust a link deserves to know which one they are reading.
const linkTone = (check) => {
  if (!check) return "unknown";
  if (check.failed) return "unknown";
  return check.reachable ? "ok" : "bad";
};

// The address in the bar above the person reading this screen. It is the one address known to work from
// where they are sitting, which is why it is offered rather than described: the field's own placeholder
// used to name the very host that had stopped answering.
const currentAddress = () => (typeof window !== "undefined" ? window.location.origin : "");

const offerCurrentAddress = (check) => {
  if (!window?.location?.origin) return false;
  if (!/^https?:$/.test(window.location.protocol)) return false;
  // Only when something is wrong, and only when the answer is a different address than the page's own.
  if (!check || check.failed) return false;
  if (check.reachable) return false;
  return currentAddress().replace(/\/+$/, "") !== String(check.url || "").replace(/\/+$/, "");
};

// When both the current page and the stored link URL are live public HTTPS domains (for example
// tires4today.ca vs tires4today.com), admin sessions will not cross origins. Surface a clear switch
// button without triggering on localhost dev/test runs.
const hasOriginMismatch = (check) => {
  if (!window?.location?.origin) return false;
  if (window.location.protocol !== "https:") return false;
  const host = (window.location.hostname || "").toLowerCase();
  if (!host || host === "localhost" || host === "127.0.0.1") return false;
  if (!check || check.failed || !check.reachable || !check.url) return false;
  return currentAddress().replace(/\/+$/, "") !== String(check.url || "").replace(/\/+$/, "");
};

const linksSentence = (check, checking) => {
  if (!check) return checking ? "Checking where the email links point..." : "Where the email links point: not checked yet.";
  if (check.failed) return "Could not check that address just now. Nothing in the product changed because of this - try again.";
  const where = check.configured && check.url ? `Links point at ${check.url}. ` : "";
  return `${where}${check.detail || ""}`.trim();
};

const SOURCE_WORDS = {
  saved: "saved here",
  environment: "from the deployment",
  auto: "automatic",
  unset: "not set",
};

const SOURCE_TONE = {
  saved: "border-emerald-300 bg-emerald-50 text-emerald-900",
  environment: "border-sky-300 bg-sky-50 text-sky-900",
  auto: "border-muted text-muted-foreground",
  unset: "border-amber-300 bg-amber-50 text-amber-900",
};

const BLANK = {
  transport: "auto",
  smtp_host: "",
  smtp_port: "",
  smtp_user: "",
  smtp_password: "",
  smtp_use_tls: true,
  email_from: "",
  email_reply_to: "",
  desk_email: "",
  public_app_url: "",
};

function Field({ label, hint, source, children, testId }) {
  return (
    <label className="block" data-testid={testId}>
      <span className="flex flex-wrap items-center gap-2 text-sm font-medium">
        {label}
        {source && (
          <span className={`rounded-full border px-2 py-0.5 text-xs font-normal ${SOURCE_TONE[source] || ""}`}>
            {SOURCE_WORDS[source] || source}
          </span>
        )}
      </span>
      {hint && <span className="mt-0.5 block text-xs text-muted-foreground">{hint}</span>}
      <span className="mt-1 block">{children}</span>
    </label>
  );
}

export default function AdminSettingsPage() {
  const [token] = useState(readAdminToken);
  const [state, setState] = useState(null);
  const [form, setForm] = useState(BLANK);
  const [notice, setNotice] = useState("");
  const [saved, setSaved] = useState("");
  const [busy, setBusy] = useState(false);
  const [testTo, setTestTo] = useState("");
  const [testResult, setTestResult] = useState(null);
  // The provider list is reference data: if it cannot be read, the form still works and the fields are
  // typed by hand, which is exactly what it was before the picker existed.
  const [providers, setProviders] = useState([]);
  const [providerKey, setProviderKey] = useState("");
  // What the address in the field above did when something actually asked it. Reading the setting back
  // proves only that it was typed; a domain can move and leave every emailed link pointing at nothing.
  const [linkCheck, setLinkCheck] = useState(null);
  const [checking, setChecking] = useState(false);

  const apply = useCallback((payload) => {
    setState(payload);
    const fields = payload?.fields || {};
    setForm({
      transport: fields.transport?.saved || fields.transport?.value || "auto",
      smtp_host: fields.smtp_host?.saved || "",
      smtp_port: fields.smtp_port?.saved ?? "",
      smtp_user: fields.smtp_user?.saved || "",
      smtp_password: "",
      smtp_use_tls: payload?.tls !== false,
      email_from: fields.email_from?.saved || "",
      email_reply_to: fields.email_reply_to?.saved || "",
      desk_email: fields.desk_email?.saved || "",
      public_app_url: fields.public_app_url?.saved || "",
    });
    setTestTo(fields.desk_email?.value || "");
  }, []);

  const load = useCallback(async () => {
    if (!token) return;
    try {
      apply(await adminGetEmailSettings(token));
    } catch (error) {
      setNotice(msg(error));
    }
  }, [token, apply]);

  useEffect(() => { load(); }, [load]);

  useEffect(() => {
    if (!token) return;
    let alive = true;
    adminGetEmailProviders(token)
      .then((body) => { if (alive) setProviders(body?.providers || []); })
      .catch(() => { if (alive) setProviders([]); });
    return () => { alive = false; };
  }, [token]);

  // Filling the field, not saving it: the person still presses Save, so nothing changes by a stray click.
  const useCurrentAddress = () => {
    setForm((current) => ({ ...current, public_app_url: currentAddress() }));
    setSaved("");
    setNotice("");
  };

  const checkLinks = useCallback(async (force = false) => {
    if (!token) return;
    setChecking(true);
    try {
      setLinkCheck(await adminCheckPublicLinks(token, force));
    } catch (error) {
      setLinkCheck({ failed: true });
    } finally {
      setChecking(false);
    }
  }, [token]);

  useEffect(() => { checkLinks(false); }, [checkLinks]);

  // Choosing a provider fills the four values that provider publishes, and nothing else: the password
  // is still typed, the From address is still the deployment's own, and the username is only filled
  // where the provider documents a literal (`apikey`, `resend`) rather than an account-specific value.
  const chooseProvider = (event) => {
    const key = event.target.value;
    setProviderKey(key);
    setSaved("");
    const preset = providers.find((entry) => entry?.key === key);
    if (!preset) return;
    setForm((current) => ({
      ...current,
      smtp_host: preset.host || current.smtp_host,
      smtp_port: preset.port ?? current.smtp_port,
      smtp_use_tls: preset.tls !== false,
      smtp_user: preset.user || current.smtp_user,
      transport: preset.key === "custom" ? current.transport : (preset.transport || "smtp"),
    }));
  };

  const set = (name) => (event) => {
    const value = event.target.type === "checkbox" ? event.target.checked : event.target.value;
    setForm((current) => ({ ...current, [name]: value }));
    setSaved("");
  };

  const save = async (event) => {
    event.preventDefault();
    setBusy(true);
    setNotice("");
    setSaved("");
    try {
      const payload = { ...form, smtp_port: form.smtp_port === "" ? null : form.smtp_port };
      const next = await adminSaveEmailSettings(token, payload);
      apply(next);
      // The address may have just been corrected, so look again rather than keep describing the old one.
      checkLinks(true);
      const isReal = ["smtp", "resend", "postmark"].includes(next.transport);
      setSaved(
        isReal && next.delivers
          ? "Saved. Email is verified and leaving the server."
          : isReal && next.configured
            ? "Saved. Send a test email below to verify that messages actually leave this host."
            : isReal
              ? "Saved, but nothing can leave yet: required credentials are still missing."
              : `Saved. Messages are recorded but not delivered while the transport is ${next.transport}.`
      );
    } catch (error) {
      setNotice(msg(error));
    } finally {
      setBusy(false);
    }
  };

  const sendTest = async () => {
    setBusy(true);
    setNotice("");
    setTestResult(null);
    try {
      const body = await adminTestEmail(token, testTo.trim());
      setTestResult(body);
      setState(body.settings || state);
    } catch (error) {
      setNotice(msg(error));
    } finally {
      setBusy(false);
    }
  };

  const fields = state?.fields || {};
  const source = (name) => fields[name]?.source;
  const valueOf = (name) => fields[name]?.value || "";
  const chosenProvider = providers.find((entry) => entry?.key === providerKey);

  return (
    <main className="mx-auto max-w-6xl px-4 py-6" data-testid="admin-settings">
      <meta name="robots" content="noindex" />
      <AdminNav />
      <h1 className="text-2xl font-bold tracking-tight">Email and delivery</h1>
      <p className="mt-0.5 max-w-3xl text-sm text-muted-foreground">
        Every message the product sends leaves through this mailbox: asks to shops, quotes to drivers,
        sign-in links and the Monday receipts. Saving here changes how the next message is sent, without
        a redeploy.
      </p>

      <section
        className={`mt-4 rounded-2xl border p-4 ${
          state?.delivers
            ? "border-emerald-300 bg-emerald-50/70"
            : "border-amber-300 bg-amber-50/70"
        }`}
        data-testid="settings-status"
        aria-live="polite"
      >
        <p className="text-sm font-semibold">
          {state?.delivers
            ? "Email is leaving the server. Verified by a real send."
            : state?.configured && state?.last_test_ok === false
              ? `Mailbox saved, but the last send failed (${state.last_test_error || "error"}). Email is not verified as delivering.`
              : state?.configured
                ? "Mailbox saved, not verified yet. Send a test email below to confirm mail leaves this host."
                : state?.transport === "console"
                  ? "Development transport: messages are written to the log and kept, not delivered."
                  : state?.transport === "none"
                    ? "No transport: messages are recorded and quietly skipped."
                    : "Mailbox incomplete: messages are recorded but nothing leaves the server yet."}
        </p>
        <p className="mt-1 text-xs text-muted-foreground">
          Transport: {state?.transport || "loading"} · Password on file:{" "}
          {state?.has_password ? "yes" : "no"} · Last changed: {state?.updated_by || "never"}
          {state?.updated_at ? ` (${when(state.updated_at)})` : ""}
        </p>
      </section>

      <form className="mt-5 space-y-4" onSubmit={save}>
        <section className="rounded-xl border p-4">
          <h2 className="font-bold">The mailbox</h2>
          <p className="mt-1 text-sm text-muted-foreground">
            The account the product sends as. A host alone is not enough: most providers need a
            username and an app password.
          </p>

          {providers.length > 0 && (
            <div className="mt-4" data-testid="settings-provider-field">
              <Field
                label="Provider"
                hint="Fills the server, port and username. The password is always typed by hand."
              >
                <select className={input} value={providerKey} onChange={chooseProvider}
                  data-testid="settings-provider">
                  <option value="">Choose a provider, or fill the fields in yourself</option>
                  {providers.map((entry) => (
                    <option key={entry.key} value={entry.key}>{entry.label}</option>
                  ))}
                </select>
              </Field>
              {chosenProvider && (
                <div className="mt-2 rounded-lg border bg-muted/40 p-3 text-xs text-muted-foreground"
                  data-testid="settings-provider-note">
                  <p>{chosenProvider.note}</p>
                  <p className="mt-1">{chosenProvider.user_hint}</p>
                  {chosenProvider.docs && (
                    <a className="mt-1 inline-block font-medium underline" href={chosenProvider.docs}
                      target="_blank" rel="noreferrer" data-testid="settings-provider-docs">
                      The provider's own instructions
                    </a>
                  )}
                </div>
              )}
            </div>
          )}

          <div className="mt-4 grid gap-4 sm:grid-cols-2">
            <Field label="Transport" hint="HTTPS API (Resend/Postmark, port 443) works even where SMTP ports are blocked." source={source("transport")} testId="settings-transport-field">
              <select className={input} value={form.transport} onChange={set("transport")} data-testid="settings-transport">
                <option value="auto">Auto (follow the deployment)</option>
                <option value="resend">Resend HTTPS API (recommended, port 443)</option>
                <option value="postmark">Postmark HTTPS API (port 443)</option>
                <option value="smtp">SMTP (ports 587 / 465)</option>
                <option value="console">Console (record only, development)</option>
                <option value="none">None (record and skip)</option>
              </select>
            </Field>

            <Field label="Server host" hint="For example smtp.postmarkapp.com" source={source("smtp_host")} testId="settings-host-field">
              <input className={input} value={form.smtp_host} onChange={set("smtp_host")}
                placeholder="smtp.example.com" data-testid="settings-host" />
            </Field>

            <Field label="Port" hint="587 for STARTTLS, 465 for implicit TLS." source={source("smtp_port")} testId="settings-port-field">
              <input className={input} inputMode="numeric" value={form.smtp_port} onChange={set("smtp_port")}
                placeholder="587" data-testid="settings-port" />
            </Field>

            <Field label="Username" hint="Usually the full email address." source={source("smtp_user")} testId="settings-user-field">
              <input className={input} value={form.smtp_user} onChange={set("smtp_user")}
                autoComplete="off" data-testid="settings-user" />
            </Field>

            <Field
              label={["resend", "postmark"].includes(form.transport) ? "API key / server token" : "Password"}
              hint={state?.has_password
                ? "A secret is on file. Leave this blank to keep it."
                : ["resend", "postmark"].includes(form.transport)
                  ? "Paste your Resend API key or Postmark Server Token."
                  : "An app password or API key from the provider, not a login password."}
              testId="settings-password-field"
            >
              <input className={input} type="password" value={form.smtp_password} onChange={set("smtp_password")}
                autoComplete="new-password" placeholder={state?.has_password ? "•••••••• (kept)" : ""}
                data-testid="settings-password" />
            </Field>

            <label className="flex items-start gap-2 text-sm" data-testid="settings-tls-field">
              <input type="checkbox" checked={!!form.smtp_use_tls} onChange={set("smtp_use_tls")}
                className="mt-1 h-4 w-4" data-testid="settings-tls" />
              <span>
                Use STARTTLS
                <span className="block text-xs text-muted-foreground">
                  Keep this on unless the provider says otherwise.
                </span>
              </span>
            </label>
          </div>
        </section>

        <section className="rounded-xl border p-4">
          <h2 className="font-bold">What the messages say they are from</h2>
          <p className="mt-1 text-sm text-muted-foreground">
            A driver replying to a quote and a shop replying to an ask both need somewhere real to land.
          </p>
          <div className="mt-4 grid gap-4 sm:grid-cols-2">
            <Field label="From address" hint="What the recipient sees, for example Tires4Today <no-reply@tires4today.com>" source={source("email_from")} testId="settings-from-field">
              <input className={input} value={form.email_from} onChange={set("email_from")}
                placeholder="Tires4Today <no-reply@tires4today.com>" data-testid="settings-from" />
            </Field>
            <Field label="Reply-To" hint="Where a reply actually arrives. Leave blank and replies go nowhere." source={source("email_reply_to")} testId="settings-replyto-field">
              <input className={input} value={form.email_reply_to} onChange={set("email_reply_to")}
                placeholder="sam@tires4today.com" data-testid="settings-replyto" />
            </Field>
          </div>
        </section>

        <section className="rounded-xl border p-4">
          <h2 className="font-bold">Who hears from it</h2>
          <p className="mt-1 text-sm text-muted-foreground">
            Shops are written to at the address on their own shop record, and drivers at the address they
            gave on the request. This is the desk's own address, used for new-request alerts and the daily
            digest alongside every named account.
          </p>
          <div className="mt-4 grid gap-4 sm:grid-cols-2">
            <Field label="Desk address" hint="Alerts and the digest go here as well as to named accounts." source={source("desk_email")} testId="settings-desk-field">
              <input className={input} value={form.desk_email} onChange={set("desk_email")}
                placeholder="sam@tires4today.com" data-testid="settings-desk" />
            </Field>
            <Field label="Public app URL" hint="Every link in an email is built from this, so it must be the live address." source={source("public_app_url")} testId="settings-url-field">
              <input className={input} value={form.public_app_url} onChange={set("public_app_url")}
                placeholder="https://tires4today.com" data-testid="settings-url" />
              <span className="mt-2 flex flex-wrap items-center gap-2 text-sm" role="group" aria-label="Website domain">
                {["com", "ca"].map((ending) => {
                  const url = `https://tires4today.${ending}`;
                  const chosen = form.public_app_url === url;
                  return (
                    <button
                      key={ending}
                      type="button"
                      aria-pressed={chosen}
                      data-testid={`settings-domain-${ending}`}
                      onClick={() => setForm((current) => ({ ...current, public_app_url: url }))}
                      className={`t4t-focus min-h-11 rounded-lg border px-4 font-medium ${chosen ? "border-emerald-500 bg-emerald-50 text-emerald-900" : "bg-background"}`}
                    >
                      .{ending}
                    </button>
                  );
                })}
                <span className="text-muted-foreground">Pick one, then save. Email addresses do not change.</span>
              </span>
            </Field>
          </div>
          <div
            className={`mt-4 rounded-lg border p-3 text-sm ${LINK_TONE[linkTone(linkCheck)]}`}
            data-testid="settings-links-check"
          >
            <div className="flex flex-wrap items-start justify-between gap-3">
              <p data-testid="settings-links-sentence">
                {linksSentence(linkCheck, checking)}
              </p>
              <div className="flex shrink-0 flex-wrap items-center gap-2">
                {offerCurrentAddress(linkCheck) ? (
                  <button
                    type="button"
                    onClick={useCurrentAddress}
                    data-testid="settings-links-use-this"
                    className="t4t-focus min-h-11 rounded-lg border border-emerald-400 bg-background px-3 font-medium text-emerald-900"
                  >
                    Use {currentAddress()}
                  </button>
                ) : hasOriginMismatch(linkCheck) ? (
                  <button
                    type="button"
                    onClick={useCurrentAddress}
                    data-testid="settings-links-switch-origin"
                    className="t4t-focus min-h-11 rounded-lg border border-amber-400 bg-background px-3 font-medium text-amber-950"
                  >
                    Switch links to {currentAddress()}
                  </button>
                ) : null}
                <button
                  type="button"
                  onClick={() => checkLinks(true)}
                  disabled={checking}
                  data-testid="settings-links-recheck"
                  className="t4t-focus min-h-11 shrink-0 rounded-lg border bg-background px-3 font-medium disabled:opacity-60"
                >
                  {checking ? "Checking..." : "Check now"}
                </button>
              </div>
            </div>
            {offerCurrentAddress(linkCheck) ? (
              <p className="mt-1 text-xs" data-testid="settings-links-offer">
                This page is open at {currentAddress()}, which works - use that address for every link.
              </p>
            ) : hasOriginMismatch(linkCheck) ? (
              <p className="mt-1 text-xs text-amber-950" data-testid="settings-links-origin-mismatch">
                You are signed in on {currentAddress()}, but emailed links point at {linkCheck.url}.
                Admin sessions do not cross domains — switch links to this origin and press Save.
              </p>
            ) : null}
            {linkCheck?.checked_at ? (
              <p className="mt-1 text-xs opacity-80">Checked {when(linkCheck.checked_at)}.</p>
            ) : null}
          </div>
          <dl className="mt-4 grid gap-2 text-sm sm:grid-cols-3" data-testid="settings-audience">
            <div>
              <dt className="text-muted-foreground">Named desk accounts</dt>
              <dd className="font-semibold">{state?.audience?.desk_accounts ?? 0}</dd>
            </div>
            <div>
              <dt className="text-muted-foreground">Shops that can be written to</dt>
              <dd className="font-semibold">
                {state?.audience?.shops_with_email ?? 0} of {state?.audience?.shops_total ?? 0}
              </dd>
            </div>
            <div>
              <dt className="text-muted-foreground">Drivers</dt>
              <dd className="font-semibold">at the address on their request</dd>
            </div>
          </dl>
          {state?.audience?.shops_missing_email?.length > 0 && (
            <p className="mt-2 text-xs text-muted-foreground" data-testid="settings-missing-email">
              No address yet on: {state.audience.shops_missing_email.join(", ")}
            </p>
          )}
        </section>

        <div className="flex flex-wrap items-center gap-3">
          <button type="submit" className="t4t-btn-primary t4t-focus" disabled={busy} data-testid="settings-save">
            {busy ? "Saving…" : "Save settings"}
          </button>
          <span className="text-xs text-muted-foreground">Changes apply to the next message sent.</span>
        </div>
        {notice && <p className="text-sm font-medium text-destructive" role="alert" data-testid="settings-notice">{notice}</p>}
        {saved && <p className="text-sm font-medium" data-testid="settings-saved">{saved}</p>}
      </form>

      <section className="mt-6 rounded-xl border p-4">
        <h2 className="font-bold">Prove it before a driver waits on it</h2>
        <p className="mt-1 text-sm text-muted-foreground">
          This sends one real message through the same path every other message takes, and records it
          with the rest. If it fails, the sentence below says what the server said.
        </p>
        <div className="mt-3 flex flex-col gap-2 sm:flex-row">
          <input className={input} value={testTo} onChange={(event) => setTestTo(event.target.value)}
            placeholder="you@example.com" aria-label="Send the test to" data-testid="settings-test-to" />
          <button type="button" className="t4t-btn-secondary t4t-focus" disabled={busy}
            onClick={sendTest} data-testid="settings-test">
            Send a test
          </button>
        </div>
        {testResult && (
          <p
            className={`mt-3 text-sm font-medium ${testResult.result?.ok ? "text-emerald-700" : "text-destructive"}`}
            data-testid="settings-test-result"
          >
            {testResult.result?.ok
              ? `Accepted by the transport (${testResult.result?.transport}) for ${testResult.result?.to}.`
              : `Not sent: ${testResult.result?.error || "the transport refused it"}.`}
          </p>
        )}
        {state?.last_tested_at && (
          <p className="mt-2 text-xs text-muted-foreground" data-testid="settings-last-test">
            Last test {when(state.last_tested_at)}: {state.last_test_ok ? "delivered" : "failed"}
            {state.last_test_error ? ` (${state.last_test_error})` : ""}
          </p>
        )}
        <p className="mt-3 text-xs text-muted-foreground">
          A message the desk already sent can be read in the desk's own email panel, with its status.
        </p>
      </section>

      <DriverDataPanel token={token} />
    </main>
  );
}
