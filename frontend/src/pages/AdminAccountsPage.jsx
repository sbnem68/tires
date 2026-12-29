import { useCallback, useEffect, useState } from "react";
import AdminNav from "@/components/admin/AdminNav";
import { adminCreateAccount, adminListAccounts, adminRevokeAccount, adminSetRole } from "@/lib/accountsApi";
import { readAdminToken } from "@/lib/adminSession";

const msg = (error) => {
  const d = error?.response?.data?.detail;
  if (error?.response?.status === 401) return "That token was rejected.";
  if (error?.response?.status === 403) {
    return "This account cannot manage accounts. Ask an owner to add or revoke.";
  }
  return Array.isArray(d) ? d.join(" ") : typeof d === "string" ? d : "Request failed.";
};

const when = (value) => {
  if (!value) return "never";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
};

const input = "t4t-focus min-h-11 w-full rounded-lg border bg-background px-3 text-base";

const ROLE_LABELS = {
  operator: "Operator - works the desk",
  owner: "Owner - can also add and revoke",
  scheduler: "Scheduler - starts receipt, nudge and check-in runs only",
  agent: "Agent - AI/automation assistant (read + audited triage)",
};

function AccountRow({ account, token, you, onChanged }) {
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const isYou = you && you.name === account.name;

  const changeRole = async (role) => {
    if (!role || role === account.role) return;
    setBusy(true);
    setNotice("");
    try {
      await adminSetRole(token, account.id, role);
      setNotice(`Role changed to ${role}. Their token still works, with the new doors.`);
      onChanged?.();
    } catch (error) {
      setNotice(msg(error));
    } finally {
      setBusy(false);
    }
  };

  const revoke = async () => {
    setBusy(true);
    setNotice("");
    try {
      await adminRevokeAccount(token, account.id);
      setNotice("Revoked. That token stopped working.");
      onChanged?.();
    } catch (error) {
      setNotice(msg(error));
    } finally {
      setBusy(false);
    }
  };

  return (
    <article className="rounded-xl border p-4" data-testid="admin-account">
      <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
        <h2 className="text-base font-bold" data-testid="admin-account-name">
          {account.name}
          {isYou ? <span className="ml-2 text-sm font-normal text-muted-foreground">you</span> : null}
        </h2>
        <span className="text-xs font-medium uppercase tracking-wide text-muted-foreground" data-testid="admin-account-role">
          {account.role}
        </span>
      </div>

      <p className="mt-1 text-sm text-muted-foreground" data-testid="admin-account-detail">
        Token ending {account.token_hint || "----"} · last used {when(account.last_seen_at)}
        {account.email ? ` · ${account.email}` : ""}
      </p>

      {account.active ? (
        <div className="mt-2 flex flex-wrap items-center gap-2">
          <button
            type="button"
            className="t4t-focus rounded-lg border px-3 py-2 text-sm"
            onClick={revoke}
            disabled={busy}
            data-testid="admin-account-revoke"
          >
            Revoke
          </button>
          <select
            className="t4t-focus min-h-9 rounded-lg border bg-background px-2 text-sm"
            value={account.role}
            onChange={(event) => changeRole(event.target.value)}
            disabled={busy}
            aria-label={`Role for ${account.name}`}
            data-testid="admin-account-role-select"
          >
            {Object.entries(ROLE_LABELS).map(([value, label]) => (
              <option key={value} value={value}>{label}</option>
            ))}
          </select>
          <span className="text-xs text-muted-foreground">
            Revoking stops this token. What they already recorded keeps their name.
          </span>
        </div>
      ) : (
        <p className="mt-2 text-sm font-medium text-muted-foreground" data-testid="admin-account-revoked">
          Revoked {when(account.revoked_at)}
        </p>
      )}

      {notice && (
        <p className="mt-2 text-sm text-muted-foreground" data-testid="admin-account-notice">{notice}</p>
      )}
    </article>
  );
}

// Access is the quietest part of the product and the one that decides who can promise what. This screen
// does one thing: names a person, hands them a token once, and takes it back when they stop.
export default function AdminAccountsPage() {
  // The token is the tab's session now, verified once by the gate before this screen loads.
  const [token] = useState(readAdminToken);
  const [data, setData] = useState(null);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [role, setRole] = useState("operator");
  const [issued, setIssued] = useState(null);
  const [copied, setCopied] = useState(false);
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  // Which roles this API will actually accept, so the screen never offers one it would refuse.
  const roles = data?.roles || [];

  const load = useCallback(async () => {
    if (!token) {
      setNotice("Enter your token to see who has access.");
      return;
    }
    setBusy(true);
    setNotice("");
    try {
      setData(await adminListAccounts(token));
    } catch (error) {
      setNotice(msg(error));
      setData(null);
    } finally {
      setBusy(false);
    }
  }, [token]);

  useEffect(() => {
    if (token) load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  const create = async (event) => {
    event.preventDefault();
    setBusy(true);
    setNotice("");
    setIssued(null);
    setCopied(false);
    try {
      const created = await adminCreateAccount(token, { name, email: email || null, role });
      setIssued(created);
      setName("");
      setEmail("");
      setRole("operator");
      await load();
    } catch (error) {
      setNotice(msg(error));
    } finally {
      setBusy(false);
    }
  };

  const copy = async () => {
    if (!issued?.token) return;
    if (navigator.clipboard?.writeText) await navigator.clipboard.writeText(issued.token);
    setCopied(true);
  };

  const accounts = data?.accounts || [];

  return (
    <main className="mx-auto max-w-6xl px-4 py-6">
      <meta name="robots" content="noindex" />
      <AdminNav />
      <div className="flex flex-wrap items-end justify-between gap-2">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Accounts</h1>
          <p className="mt-0.5 max-w-2xl text-sm text-muted-foreground">
            Everyone who works the desk — human or AI agent — gets their own revocable token, and every action carries their name.
          </p>
        </div>
        <button
          type="button"
          onClick={load}
          disabled={busy}
          className="t4t-focus min-h-10 rounded-lg border px-4 text-sm font-medium hover:border-foreground disabled:opacity-50"
          data-testid="admin-accounts-load"
        >
          {busy ? "Loading" : "Load accounts"}
        </button>
      </div>

      {notice && (
        <p className="mt-3 text-sm font-medium text-destructive" role="alert" data-testid="admin-accounts-notice">
          {notice}
        </p>
      )}

      <div className="mt-3 space-y-1 text-xs text-muted-foreground">
        {data?.roles?.includes("scheduler") && (
          <p data-testid="admin-accounts-scheduler-note">
            A scheduler account is a machine&apos;s key: it can run scheduled receipt, shop-nudge and
            post-visit check-in jobs, and nothing else. Make one for the scheduled workflows and put
            its token in the repository secret SCHEDULER_TOKEN.
          </p>
        )}
        {data?.roles?.includes("agent") && (
          <p data-testid="admin-accounts-agent-note">
            An agent account is a revocable key for AI assistants and automation: every triage action carries its
            account name in the lead audit trail, while account and email settings stay owner-only. Endpoints:{" "}
            <code>/api/admin/agent/briefing</code>, <code>/events</code>, <code>/shops/&#123;id&#125;/readiness</code>,{" "}
            <code>/requests/&#123;id&#125;/packet</code>.
          </p>
        )}
        {data?.shared_token && (
          <p data-testid="admin-accounts-shared">
            {data.shared_token.still_works
              ? "The old shared token still works. It stops working on its own once an owner account exists."
              : "The old shared token is off. Everyone signs in with their own token now."}
          </p>
        )}
      </div>

      {issued?.token && (
        <div className="mt-4 rounded-xl border border-foreground bg-card p-4" data-testid="admin-accounts-issued">
          <h2 className="text-base font-bold">Token for {issued.account?.name}</h2>
          <div className="mt-2 flex flex-wrap gap-2">
            <input
              className={`${input} flex-1 font-mono text-sm`}
              readOnly
              value={issued.token}
              data-testid="admin-accounts-token-value"
            />
            <button
              type="button"
              className="t4t-btn-secondary t4t-focus"
              onClick={copy}
              data-testid="admin-accounts-copy"
            >
              {copied ? "Copied" : "Copy"}
            </button>
          </div>
          <p className="mt-2 text-xs text-muted-foreground">
            Shown once. Send it to them now — it cannot be looked up again, only replaced with a new account.
          </p>
        </div>
      )}

      <div className="mt-5 grid gap-5 lg:grid-cols-[1fr_1.35fr] lg:items-start">
        <form onSubmit={create} className="grid gap-3 rounded-2xl border bg-card p-4">
          <h2 className="text-base font-bold">Add someone</h2>
          <label className="block text-sm">
            Name
            <input
              className={input}
              value={name}
              onChange={(event) => setName(event.target.value)}
              data-testid="admin-accounts-name"
            />
          </label>
          <label className="block text-sm">
            Email (optional)
            <input
              className={input}
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              data-testid="admin-accounts-email"
            />
          </label>
          <label className="block text-sm">
            Role
            <select
              className={input}
              value={role}
              onChange={(event) => setRole(event.target.value)}
              data-testid="admin-accounts-role"
            >
              {(roles.length ? roles : ["operator", "owner"]).map((value) => (
                <option key={value} value={value}>{ROLE_LABELS[value] || value}</option>
              ))}
            </select>
          </label>
          <button
            type="submit"
            className="t4t-btn-primary t4t-focus min-h-11"
            disabled={busy || !name.trim()}
            data-testid="admin-accounts-create"
          >
            Create account
          </button>
        </form>

        <div className="grid gap-3">
          {accounts.map((account) => (
            <AccountRow
              key={account.id}
              account={account}
              token={token}
              you={data?.you}
              onChanged={load}
            />
          ))}
        </div>
      </div>
    </main>
  );
}
