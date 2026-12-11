import { useCallback, useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import AdminNav from "@/components/admin/AdminNav";
import { adminIssueIntakeLink, adminListShops, adminSendWelcome, adminUpdateShop } from "@/lib/shopsApi";
import { readAdminToken } from "@/lib/adminSession";

const msg = (error) => {
  const d = error?.response?.data?.detail;
  if (error?.response?.status === 401) return "Admin token rejected.";
  return Array.isArray(d) ? d.join(" ") : typeof d === "string" ? d : "Request failed.";
};

const STATUS_OPTIONS = [
  { value: "onboarding", label: "Onboarding" },
  { value: "active", label: "Active" },
  { value: "paused", label: "Paused" },
  { value: "inactive", label: "Inactive" },
];

const input = "t4t-focus min-h-11 w-full rounded-lg border bg-background px-3 text-base";

function ShopCard({ shop, token, highlighted, onChanged }) {
  const [capacity, setCapacity] = useState(
    shop.install_capacity_per_day === null || shop.install_capacity_per_day === undefined
      ? ""
      : String(shop.install_capacity_per_day)
  );
  const [email, setEmail] = useState(shop.email || "");
  const [link, setLink] = useState(shop.intake_url || "");
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    setCapacity(shop.install_capacity_per_day === null || shop.install_capacity_per_day === undefined
      ? ""
      : String(shop.install_capacity_per_day));
    setEmail(shop.email || "");
    setLink(shop.intake_url || "");
  }, [shop.install_capacity_per_day, shop.email, shop.intake_url]);

  const run = async (fn) => {
    setBusy(true);
    setNotice("");
    try {
      await fn();
      onChanged?.();
    } catch (error) {
      setNotice(msg(error));
    } finally {
      setBusy(false);
    }
  };

  const save = () => run(async () => {
    await adminUpdateShop(token, shop.id, {
      install_capacity_per_day: capacity === "" ? 0 : Number(capacity),
      email,
    });
    setNotice("Saved.");
  });

  const setStatus = (status) => run(() => adminUpdateShop(token, shop.id, { status }));

  const issue = () => run(async () => {
    const issued = await adminIssueIntakeLink(token, shop.id);
    setLink(issued.intake_url || "");
    setNotice("New link issued. The old one stopped working.");
  });

  const send = () => run(async () => {
    const sent = await adminSendWelcome(token, shop.id);
    setLink(sent.intake_url || link);
    setNotice(`Sent to ${sent.to}. Send it now, while they are still on the phone.`);
  });

  const copy = async () => {
    if (!link) return;
    if (navigator.clipboard?.writeText) await navigator.clipboard.writeText(link);
    setCopied(true);
    setNotice("Link copied. Send it however you like.");
  };

  return (
    <article
      className={`rounded-xl border p-4 ${highlighted ? "border-foreground" : ""}`}
      data-testid="admin-shop"
    >
      <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
        <h2 className="text-base font-bold" data-testid="admin-shop-name">
          {shop.name}
          <span className="ml-2 text-sm font-normal text-muted-foreground">{shop.city || ""}</span>
        </h2>
        <Link
          to={`/admin/shops/${shop.id}`}
          className="t4t-focus text-xs font-medium text-muted-foreground underline hover:text-foreground"
          data-testid="admin-shop-history-link"
        >
          History
        </Link>
        <span className="text-xs font-medium text-muted-foreground" data-testid="admin-shop-counts">
          {shop.showing} of {shop.active_offers} published price{shop.active_offers === 1 ? "" : "s"}{" "}
          showing to drivers
        </span>
      </div>

      {shop.not_showing_reason ? (
        <p className="mt-1 text-sm font-medium text-amber-700" data-testid="admin-shop-hidden">
          {shop.not_showing_reason}
        </p>
      ) : (
        <p className="mt-1 text-sm text-muted-foreground" data-testid="admin-shop-visible">
          Drivers in {shop.city || "this city"} can see this shop&apos;s prices.
        </p>
      )}

      {/* One line, and only when it is worth a person's attention: a size drivers in this city asked
          for that the shop does not list, or a price the shop changed itself this week. */}
      {(shop.demand?.sentence || (shop.self_published_7d?.length || 0) > 0) && (
        <p className="mt-1 text-sm text-muted-foreground" data-testid="admin-shop-demand">
          {[
            shop.demand?.sentence,
            (shop.self_published_7d?.length || 0) > 0
              ? `The shop changed ${shop.self_published_7d.length} price${shop.self_published_7d.length === 1 ? "" : "s"} itself this week.`
              : null,
            shop.went_live_at ? `Live since ${String(shop.went_live_at).slice(0, 10)}.` : null,
          ].filter(Boolean).join(" ")}
        </p>
      )}

      <div className="mt-3 grid gap-3 sm:grid-cols-2">
        <label className="block text-sm">
          The shop&apos;s link
          <div className="mt-1 flex flex-wrap gap-2">
            <input
              className={`${input} flex-1`}
              readOnly
              value={link}
              placeholder="No link yet"
              data-testid="admin-shop-link"
            />
            <button
              type="button"
              className="t4t-btn-secondary t4t-focus"
              onClick={copy}
              disabled={!link}
              data-testid="admin-shop-copy"
            >
              {copied ? "Copied" : "Copy"}
            </button>
            <button
              type="button"
              className="t4t-focus rounded-lg border px-3 py-2 text-sm"
              onClick={send}
              disabled={busy || !shop.email}
              title={shop.email ? `Email the link to ${shop.email}` : "Add the email the shop reads first"}
              data-testid="admin-shop-send"
            >
              Email it
            </button>
            <button
              type="button"
              className="t4t-focus rounded-lg border px-3 py-2 text-sm"
              onClick={issue}
              disabled={busy}
              data-testid="admin-shop-issue"
            >
              {link ? "New link" : "Issue link"}
            </button>
          </div>
          <span className="mt-1 block text-xs text-muted-foreground">
            No account, no password. Whoever holds this link is the shop; a new link revokes the old one.
          </span>
        </label>

        <div className="grid gap-2 sm:grid-cols-2">
          <label className="block text-sm">
            Installs per day
            <input
              className={input}
              inputMode="numeric"
              value={capacity}
              onChange={(event) => setCapacity(event.target.value)}
              data-testid="admin-shop-capacity"
            />
            <span className="mt-1 block text-xs text-muted-foreground">
              Nothing shows to drivers at zero.
            </span>
          </label>
          <label className="block text-sm">
            Status
            <select
              className={input}
              value={shop.status}
              onChange={(event) => setStatus(event.target.value)}
              disabled={busy}
              data-testid="admin-shop-status"
            >
              {STATUS_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>{option.label}</option>
              ))}
            </select>
            <span className="mt-1 block text-xs text-muted-foreground">
              Active is the launch switch. It publishes no price on its own.
            </span>
          </label>
          <label className="block text-sm sm:col-span-2">
            Email for the weekly receipt
            <div className="mt-1 flex flex-wrap gap-2">
              <input
                className={`${input} flex-1`}
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                data-testid="admin-shop-email"
              />
              <button
                type="button"
                className="t4t-btn-primary t4t-focus"
                onClick={save}
                disabled={busy}
                data-testid="admin-shop-save"
              >
                Save
              </button>
            </div>
          </label>
        </div>
      </div>

      {notice && (
        <p className="mt-2 text-sm text-muted-foreground" data-testid="admin-shop-notice">{notice}</p>
      )}
    </article>
  );
}

// The supply list. A shop signed on the call list lands here, and this is the only screen that hands
// out its link and decides whether its prices can be seen - so the route from "signed" to "live for
// drivers" happens in one place, in the order it happens in reality.
export default function AdminShopsPage() {
  const [params] = useSearchParams();
  // The token is the tab's session now, verified once by the gate before this screen loads.
  const [token] = useState(readAdminToken);
  const [shops, setShops] = useState([]);
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const focusId = params.get("shop") || "";

  const load = useCallback(async () => {
    if (!token) {
      setNotice("Enter the admin token to load the shops.");
      return;
    }
    setBusy(true);
    setNotice("");
    try {
      const data = await adminListShops(token);
      setShops(data.shops || []);
    } catch (error) {
      setNotice(msg(error));
      setShops([]);
    } finally {
      setBusy(false);
    }
  }, [token]);

  useEffect(() => {
    if (token && focusId) load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token, focusId]);

  return (
    <main className="mx-auto max-w-5xl px-4 py-8">
      <meta name="robots" content="noindex" />
      <AdminNav />
      <h1 className="text-2xl font-semibold">Shops</h1>
      <p className="mt-1 max-w-2xl text-sm text-muted-foreground">
        A shop signed on the call list appears here. Send it its link, set how many installs a day it can
        take, and switch it active when its prices are published. If a shop says its prices are live and
        no driver can see them, the reason is on this page.
      </p>

      <div className="mt-4 flex flex-col gap-2 sm:flex-row">
        <button
          type="button"
          onClick={load}
          disabled={busy}
          className="t4t-focus min-h-11 rounded-lg bg-foreground px-4 font-medium text-background disabled:opacity-50"
          data-testid="admin-shops-load"
        >
          {busy ? "Loading" : "Load shops"}
        </button>
      </div>

      {notice && (
        <p className="mt-3 text-sm font-medium text-destructive" role="alert" data-testid="admin-shops-notice">
          {notice}
        </p>
      )}

      {shops.length > 0 && (
        <p className="mt-4 text-sm text-muted-foreground" data-testid="admin-shops-count">
          {shops.length} {shops.length === 1 ? "shop" : "shops"}
        </p>
      )}

      <div className="mt-3 grid gap-3">
        {shops.map((shop) => (
          <ShopCard
            key={shop.id}
            shop={shop}
            token={token}
            highlighted={shop.id === focusId}
            onChanged={load}
          />
        ))}
      </div>
    </main>
  );
}
