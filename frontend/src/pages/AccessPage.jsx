import { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { getAccessState, requestAdminLink, requestShopLink, verifyAccessLink } from "@/lib/accessApi";
import { saveAdminSession } from "@/lib/adminSession";

const input = "t4t-focus min-h-11 w-full rounded-lg border bg-background px-3 text-base";

function refusal(error) {
  const status = error?.response?.status;
  if (status === 410) return error.response.data?.detail || "That link is no longer good. Ask for a fresh one.";
  if (status === 403) return error.response.data?.detail || "That account is no longer active.";
  if (status === 429) return "Too many tries. Wait a few minutes and ask for a fresh link.";
  return "The desk could not be reached. Check the connection and try again.";
}

// The front door, without a key.
//
// Two things happen on this page and they are deliberately almost the same:
//
// - Somebody types the address they are already known by. The desk sends a link that works once; a shop
//   is sent the link it has had all along. Neither answer says whether the address was recognised,
//   because the form is public and "yes, that one exists" is a fact worth not giving away.
// - Somebody opens a link. The token in the address bar is spent immediately and, for the desk, becomes
//   a session for the rest of the day, which is what every admin screen already reads.
//
// The page never claims a message was delivered. If the deployment has no mailbox it says so in the
// same place a confirmation would go, because a person waiting for an email that cannot arrive is the
// one failure this page must not cause.
export default function AccessPage() {
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const token = params.get("token") || "";
  // ?mode=shop opens the page already pointed at a shop, which is what the two landing-page links
  // need: someone arriving from "Shop sign-in" should not have to answer "who are you" twice.
  const requestedMode = params.get("mode") === "shop" ? "shop" : "desk";
  const [mode, setMode] = useState(requestedMode);
  const [email, setEmail] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [state, setState] = useState(null);
  const [spent, setSpent] = useState(false);

  // The tab and the address bar say the same thing: a link that names a side opens on that side,
  // and switching tabs rewrites the URL so the page a person copies carries their choice.
  useEffect(() => {
    if (!token) setMode(requestedMode);
  }, [requestedMode, token]);

  useEffect(() => {
    let cancelled = false;
    getAccessState()
      .then((data) => { if (!cancelled) setState(data); })
      .catch(() => { if (!cancelled) setState({ can_email: false, transport: "unknown" }); });
    return () => { cancelled = true; };
  }, []);

  useEffect(() => {
    let cancelled = false;
    if (!token) return () => { cancelled = true; };
    setBusy(true);
    verifyAccessLink(token)
      .then((data) => {
        if (cancelled) return;
        // Only an admin session comes back from a spent link: a shop's link is its page address and was
        // never a one-time token, so "send me my link" re-sends that address instead of minting one.
        saveAdminSession({ token: data.token, name: data.name, role: data.role, email: data.email });
        navigate(data.redirect || "/admin/desk", { replace: true });
      })
      .catch((error) => {
        if (cancelled) return;
        setSpent(true);
        setNotice(refusal(error));
        setBusy(false);
      });
    return () => { cancelled = true; };
  }, [token, navigate]);

  function chooseMode(next) {
    setMode(next);
    setNotice("");
    if (token) return;
    const nextParams = new URLSearchParams(params);
    if (next === "shop") nextParams.set("mode", "shop");
    else nextParams.delete("mode");
    setParams(nextParams, { replace: true });
  }

  async function send(event) {
    event.preventDefault();
    const address = email.trim();
    if (!address) {
      setNotice("Type the email address this account or shop is known by.");
      return;
    }
    setBusy(true);
    setNotice("");
    try {
      const answer = mode === "shop"
        ? await requestShopLink(address)
        : await requestAdminLink(address);
      setNotice(answer?.message || "If that address is on file, a link is on its way.");
    } catch (error) {
      setNotice(refusal(error));
    } finally {
      setBusy(false);
    }
  }

  if (token) {
    return (
      <main className="mx-auto max-w-md px-4 py-12" data-testid="access-page">
        <meta name="robots" content="noindex" />
        <h1 className="text-2xl font-semibold">{busy ? "Opening your link" : "That link did not work"}</h1>
        {notice ? (
          <p role="status" className="mt-4 text-sm text-destructive" data-testid="access-notice">{notice}</p>
        ) : (
          <p className="mt-4 text-sm text-muted-foreground">One moment.</p>
        )}
        {spent ? (
          <p className="mt-6 text-sm text-muted-foreground">
            Links work once and last twenty minutes. <Link className="underline underline-offset-4" to="/access">Ask for a fresh one</Link>.
          </p>
        ) : null}
      </main>
    );
  }

  const noMailbox = state && state.can_email === false;
  // A deployment with no accounts can mint no link, and the landing page now advertises this door.
  // Saying so is the same class of fact as "no mailbox": about the deployment, not about a person.
  const noDesk = mode === "desk" && state?.desk_open === false;

  return (
    <main className="mx-auto max-w-md px-4 py-8 sm:py-12" data-testid="access-page">
      <meta name="robots" content="noindex" />
      <h1 className="text-2xl font-semibold">Get in</h1>
      <p className="mt-2 text-sm leading-relaxed text-muted-foreground">
        {mode === "shop"
          ? "No password to remember or reset. Enter the email address on file for your shop and we will resend your private counter link."
          : "No password to remember. Type the email address this account is already known by, and the link comes to that address. It works once."}
      </p>

      <div className="mt-6 grid grid-cols-2 gap-2" role="tablist" aria-label="Who is signing in">
        <button type="button" role="tab" aria-selected={mode === "desk"} data-testid="access-mode-desk"
          onClick={() => chooseMode("desk")}
          className={`t4t-focus min-h-12 rounded-xl border px-3 text-sm font-semibold ${mode === "desk" ? "bg-foreground text-background" : "bg-background"}`}>
          The desk
        </button>
        <button type="button" role="tab" aria-selected={mode === "shop"} data-testid="access-mode-shop"
          onClick={() => chooseMode("shop")}
          className={`t4t-focus min-h-12 rounded-xl border px-3 text-sm font-semibold ${mode === "shop" ? "bg-foreground text-background" : "bg-background"}`}>
          A shop
        </button>
      </div>

      <form className="mt-6 space-y-4" onSubmit={send}>
        <label className="block text-sm font-semibold">
          Email
          <input type="email" inputMode="email" className={`${input} mt-1 min-h-12 rounded-xl`} value={email} autoComplete="email"
            onChange={(event) => setEmail(event.target.value)} data-testid="access-email" />
        </label>
        <button type="submit" className="t4t-btn-primary min-h-12 w-full" disabled={busy} data-testid="access-submit">
          {busy ? "Sending..." : mode === "shop" ? "Send me my shop link" : "Email me a sign-in link"}
        </button>
      </form>

      {notice ? (
        <p role="status" className="mt-4 rounded-xl border bg-[hsl(var(--t4t-wash-1))] p-3 text-sm" data-testid="access-notice">{notice}</p>
      ) : null}

      {noDesk ? (
        <p className="mt-6 rounded-lg border bg-muted/40 p-3 text-sm leading-relaxed text-muted-foreground" data-testid="access-no-desk">
          No desk account exists on this deployment yet, so there is nobody to send a link to. The first
          owner has to be created on the server; after that this screen works as described.
        </p>
      ) : null}

      {noMailbox ? (
        <p className="mt-6 rounded-lg border bg-muted/40 p-3 text-sm leading-relaxed text-muted-foreground">
          {state.transport === "none"
            ? "This deployment has no mail server set up yet, so a link cannot reach you. Whoever runs the deployment has to set one - until then, the token is the only way in."
            : state.transport === "console"
              ? "This deployment is a preview: messages go to the server log rather than to an inbox, so the link will not arrive by email."
              : "Email sign-in is temporarily unavailable. Contact the desk for help."}
        </p>
      ) : null}

      {mode === "shop" ? (
        <div className="mt-6 rounded-2xl border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] p-4 text-sm text-muted-foreground" data-testid="access-shop-onboard">
          <p className="font-semibold text-foreground">Not listed yet?</p>
          <p className="mt-1 text-xs leading-relaxed">
            Any independent tire shop in any city can join in ~60 seconds — $0 listing fee, no password, runs right from a phone.
          </p>
          <Link
            className="t4t-btn-secondary t4t-focus mt-3 min-h-11 w-full text-sm"
            to="/for-shops"
          >
            Request your shop onboarding link
          </Link>
        </div>
      ) : null}

      <p className="mt-8 text-sm text-muted-foreground">
        Have the token instead? <Link className="underline underline-offset-4" to="/admin/desk">Sign in the old way</Link>.
      </p>
    </main>
  );
}
