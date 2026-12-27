import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { adminMe } from "@/lib/adminApi";
import { clearAdminSession, readAdminSession, saveAdminSession } from "@/lib/adminSession";

const input = "t4t-focus min-h-11 w-full rounded-lg border bg-background px-3 text-base";

function refusal(error) {
  const status = error?.response?.status;
  if (status === 401) return "That token was not accepted. Check it and try again.";
  if (status === 429) return "Too many attempts. Wait a minute, then try again.";
  if (status === 403) return "That account cannot use this part of the desk.";
  return "The desk could not be reached. Check the connection and try again.";
}

// The front door. One token, typed once, for every admin screen.
//
// Before this, each of the six screens asked for the token in its own box: six pastes a day, and a
// refresh in the middle of a call meant finding the token again. The gate verifies the token against
// /api/admin/me before it renders a single screen, keeps it in sessionStorage for the length of the
// tab, and shows whose name is on the work.
//
// The email is a second lock, not decoration: a person who types the wrong email with a right token
// is told the token belongs to someone else, which is the sentence that stops a shared token being
// passed around the desk as if it were a password.
export default function AdminGate({ children, role }) {
  const [session, setSession] = useState(readAdminSession);
  const [email, setEmail] = useState("");
  const [token, setToken] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    // A token revoked while a tab is open must not keep working: /me is cheap and decides.
    let cancelled = false;
    if (!session?.token) return () => { cancelled = true; };
    adminMe(session.token)
      .then((me) => {
        if (!cancelled && me?.name) setSession((current) => ({ ...current, ...me }));
      })
      .catch((error) => {
        if (!cancelled && error?.response?.status === 401) {
          clearAdminSession();
          setSession(null);
          setNotice("Your session ended. Sign in again.");
        }
      });
    return () => { cancelled = true; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [session?.token]);

  async function signIn(event) {
    event.preventDefault();
    const typedEmail = email.trim().toLowerCase();
    if (!token.trim()) {
      setNotice("Paste the token you were given.");
      return;
    }
    setBusy(true);
    setNotice("");
    try {
      const me = await adminMe(token.trim());
      if (me?.email && typedEmail && me.email.toLowerCase() !== typedEmail) {
        setNotice("That token belongs to a different account. Check the email address.");
        return;
      }
      const next = { token: token.trim(), name: me.name, role: me.role, email: me.email || typedEmail };
      saveAdminSession(next);
      setSession(next);
      setToken("");
      setEmail("");
    } catch (error) {
      setNotice(refusal(error));
    } finally {
      setBusy(false);
    }
  }

  function signOut() {
    clearAdminSession();
    setSession(null);
    setNotice("Signed out.");
  }

  if (session?.token && role && session.role !== role) {
    // The API already refuses this; saying so here means the owner's screen is not shown to someone
    // who would only see it fail.
    return (
      <main className="mx-auto max-w-md px-4 py-12" data-testid="admin-forbidden">
        <h1 className="text-2xl font-semibold">Owner only</h1>
        <p className="mt-2 text-sm text-muted-foreground">
          You are signed in as {session.name} ({session.role}). Accounts, roles and tokens are the
          owner's to hand out, so this screen stays shut.
        </p>
      </main>
    );
  }

  if (session?.token) {
    return (
      <div data-testid="admin-session">
        <div className="sticky top-0 z-30 border-b bg-background/95 backdrop-blur">
          <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-2 px-4 py-2.5 text-sm">
            <div className="flex flex-wrap items-center gap-3">
              <Link
                to="/admin/desk"
                className="t4t-focus rounded font-heading text-base font-bold tracking-tight text-foreground"
              >
                Tires<span className="text-[hsl(var(--t4t-cta))]">4</span>Today{" "}
                <span className="text-xs font-medium text-muted-foreground">Desk</span>
              </Link>
              <span aria-hidden="true" className="hidden text-muted-foreground/40 sm:inline">|</span>
              <p data-testid="admin-who" className="text-xs text-muted-foreground sm:text-sm">
                Signed in as <strong className="text-foreground">{session.name}</strong>
                {session.role ? (
                  <span className="text-muted-foreground"> ({session.role})</span>
                ) : null}
              </p>
            </div>
            <div className="flex items-center gap-3 text-xs sm:text-sm">
              <Link to="/" className="t4t-focus rounded px-2 py-1 text-muted-foreground hover:text-foreground">
                Public site
              </Link>
              <button
                type="button"
                onClick={signOut}
                className="t4t-focus rounded border px-2.5 py-1 font-medium hover:border-foreground"
              >
                Sign out
              </button>
            </div>
          </div>
        </div>
        {children}
      </div>
    );
  }

  return (
    <main className="mx-auto max-w-md px-4 py-12" data-testid="admin-signin">
      <meta name="robots" content="noindex" />
      <h1 className="text-2xl font-semibold">The desk</h1>
      <p className="mt-2 text-sm leading-relaxed text-muted-foreground">
        Sign in with the email your account was set up with and the token you were given. One sign-in
        opens every screen in this tab until you close it.
      </p>
      <form className="mt-6 space-y-4" onSubmit={signIn}>
        <label className="block text-sm font-semibold">
          Email
          <input type="email" className={input} value={email} autoComplete="username"
            onChange={(event) => setEmail(event.target.value)} data-testid="admin-email" />
        </label>
        <label className="block text-sm font-semibold">
          Token
          <input type="password" className={input} value={token} autoComplete="current-password"
            onChange={(event) => setToken(event.target.value)} data-testid="admin-token" />
        </label>
        {notice ? (
          <p role="status" className="text-sm text-destructive" data-testid="admin-signin-notice">{notice}</p>
        ) : null}
        <button type="submit" className="t4t-btn-primary w-full" disabled={busy} data-testid="admin-signin-submit">
          {busy ? "Checking..." : "Sign in"}
        </button>
      </form>
      <p className="mt-4 text-sm">
        <Link className="t4t-focus underline underline-offset-4" to="/access" data-testid="admin-signin-link">
          Email me a sign-in link instead
        </Link>
      </p>
      <p className="mt-6 text-sm text-muted-foreground">
        No token? Ask whoever runs the desk to make you an account. Each person gets their own, and
        it is revoked on its own. A link is the same thing said once, so there is nothing to keep.
      </p>
    </main>
  );
}
