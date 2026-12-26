import { Fragment, useCallback, useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import AdminNav from "@/components/admin/AdminNav";
import { readiness } from "@/lib/shopReadiness";
import { adminIssueIntakeLink, adminIssueIntakeLinks, adminListShops, adminSendWelcome, adminUpdateShop } from "@/lib/shopsApi";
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

const STATUS_LABEL = Object.fromEntries(STATUS_OPTIONS.map((option) => [option.value, option.label]));

const input = "t4t-focus min-h-11 w-full rounded-lg border bg-background px-3 text-base";
const PAGE = 50;

// The one thing that stops this shop from being useful to a driver, in the order it actually blocks:
// a shop with prices that nobody can see is the loudest problem, then a missing link, then a missing
// capacity, then a missing address. A shop with none of those is listed under the last bucket.
const NEEDS = [
  {
    key: "not_showing",
    label: "Prices not showing",
    why: "It has prices and a driver sees none of them.",
    test: (shop) => shop.showing === 0 && (shop.active_offers || 0) > 0,
  },
  {
    key: "no_link",
    label: "No link yet",
    why: "Nobody can add or change a price until the shop has its link.",
    test: (shop) => !shop.has_intake_link && !(shop.showing > 0),
  },
  {
    key: "no_capacity",
    label: "No installs a day",
    why: "A shop with no capacity shows nothing to drivers, however many prices it has.",
    test: (shop) => !shop.install_capacity_per_day,
  },
  {
    key: "reach",
    label: "No way to reach",
    why: "No email and no phone, so neither an ask nor a receipt can reach the shop.",
    test: (shop) => !shop.email && !shop.phone,
  },
  {
    key: "live",
    label: "Live for drivers",
    why: "At least one of its prices shows in its city.",
    test: (shop) => shop.showing > 0,
  },
];

const needFor = (key) => NEEDS.find((need) => need.key === key);
const firstBlocking = (shop) => NEEDS.find((need) => need.key !== "live" && need.test(shop)) || null;

// The row's next step agrees with the shop's own page: a bucket blocker if there is one, otherwise the
// first readiness gate still failing, otherwise nothing is left to do before a driver can be served.
const nextStep = (shop) => {
  const blocking = firstBlocking(shop);
  if (blocking) return { label: blocking.label, done: false };
  const check = readiness(shop);
  if (check.ready) return { label: "Ready to receive leads", done: true };
  return { label: check.missing[0].short, done: false };
};
const isLive = (shop) => shop.showing > 0;

function SortHeader({ label, k, sort, onSort, className = "" }) {
  const active = sort.key === k;
  return (
    <th
      scope="col"
      className={`whitespace-nowrap py-2 pr-3 text-xs font-medium text-muted-foreground ${className}`}
      aria-sort={active ? (sort.dir === "asc" ? "ascending" : "descending") : "none"}
    >
      <button type="button" className="t4t-focus text-left hover:text-foreground" onClick={() => onSort(k)}
        data-testid={`admin-shops-sort-${k}`}>
        {label}
        <span aria-hidden="true">{active ? (sort.dir === "asc" ? " ↑" : " ↓") : ""}</span>
      </button>
    </th>
  );
}

// The edit surface for one shop. It is the only place that changes a shop, and it is opened from one
// row at a time so two operators cannot be editing the same shop in two places without noticing.
function ShopEditor({ shop, token, onChanged }) {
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
    <div className="grid gap-4 lg:grid-cols-3">
      {shop.not_showing_reason ? (
        <p className="text-sm font-medium text-amber-700 lg:col-span-3" data-testid="admin-shop-hidden">
          {shop.not_showing_reason}
        </p>
      ) : (
        <p className="text-sm text-muted-foreground lg:col-span-3" data-testid="admin-shop-visible">
          Drivers in {shop.city || "this city"} can see this shop&apos;s prices.
        </p>
      )}

      {/* One line, and only when it is worth a person's attention: a size drivers in this city asked
          for that the shop does not list, or a price the shop changed itself this week. */}
      {(shop.demand?.sentence || (shop.self_published_7d?.length || 0) > 0) && (
        <p className="text-sm text-muted-foreground lg:col-span-3" data-testid="admin-shop-demand">
          {[
            shop.demand?.sentence,
            (shop.self_published_7d?.length || 0) > 0
              ? `The shop changed ${shop.self_published_7d.length} price${shop.self_published_7d.length === 1 ? "" : "s"} itself this week.`
              : null,
            shop.went_live_at ? `Live since ${String(shop.went_live_at).slice(0, 10)}.` : null,
          ].filter(Boolean).join(" ")}
        </p>
      )}

      <label className="block text-sm sm:col-span-2 lg:col-span-2">
        The shop&apos;s link
        <div className="mt-1 flex flex-wrap gap-2">
          <input
            className={`${input} min-w-0 flex-1`}
            readOnly
            value={link}
            placeholder="No link yet"
            data-testid="admin-shop-link"
          />
          <button type="button" className="t4t-btn-secondary t4t-focus" onClick={copy} disabled={!link}
            data-testid="admin-shop-copy">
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
          <button type="button" className="t4t-focus rounded-lg border px-3 py-2 text-sm" onClick={issue}
            disabled={busy} data-testid="admin-shop-issue">
            {link ? "New link" : "Issue link"}
          </button>
        </div>
        <span className="mt-1 block text-xs text-muted-foreground">
          No account, no password. Whoever holds this link is the shop; a new link revokes the old one.
        </span>
      </label>

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-2">
        <label className="block text-sm">
          Installs per day
          <input
            className={input}
            inputMode="numeric"
            value={capacity}
            onChange={(event) => setCapacity(event.target.value)}
            data-testid="admin-shop-capacity"
          />
          <span className="mt-1 block text-xs text-muted-foreground">Nothing shows to drivers at zero.</span>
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
        <label className="block text-sm sm:col-span-2 lg:col-span-2">
          Email for the weekly receipt
          <div className="mt-1 flex flex-wrap gap-2">
            <input
              className={`${input} min-w-0 flex-1`}
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              data-testid="admin-shop-email"
            />
            <button type="button" className="t4t-btn-primary t4t-focus" onClick={save} disabled={busy}
              data-testid="admin-shop-save">
              Save
            </button>
          </div>
        </label>
      </div>

      {notice && (
        <p className="text-sm text-muted-foreground lg:col-span-3" data-testid="admin-shop-notice">{notice}</p>
      )}
    </div>
  );
}

// The supply list. A shop signed on the call list lands here, and this is the only screen that hands
// out its link and decides whether its prices can be seen - so the route from "signed" to "live for
// drivers" happens in one place, in the order it happens in reality.
//
// At 347 shops one card each is a page nobody can read, so the list is one line per shop, the four
// things that block a shop are the filters, and only the row being worked is open. Everything the old
// card could do is still here; it is one press away instead of repeated down the page.
export default function AdminShopsPage() {
  const [params] = useSearchParams();
  // The token is the tab's session now, verified once by the gate before this screen loads.
  const [token] = useState(readAdminToken);
  const [shops, setShops] = useState([]);
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [loaded, setLoaded] = useState(false);
  const [openId, setOpenId] = useState("");
  const [query, setQuery] = useState("");
  const [city, setCity] = useState("");
  const [status, setStatus] = useState("");
  const [need, setNeed] = useState("");
  const [limit, setLimit] = useState(PAGE);
  const [sort, setSort] = useState({ key: "name", dir: "asc" });
  const [bulk, setBulk] = useState(null);
  const [bulkBusy, setBulkBusy] = useState(false);
  const [bulkNotice, setBulkNotice] = useState("");
  const [bulkCopied, setBulkCopied] = useState(false);
  const focusId = params.get("shop") || "";

  const load = useCallback(async () => {
    if (!token) {
      setNotice("Sign in again to load the shops.");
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
      setLoaded(true);
    }
  }, [token]);

  useEffect(() => {
    if (token) load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  useEffect(() => {
    if (focusId && shops.some((shop) => shop.id === focusId)) setOpenId(focusId);
  }, [focusId, shops]);

  useEffect(() => setLimit(PAGE), [query, city, status, need, sort.key, sort.dir]);

  const cityOptions = useMemo(() => {
    const seen = new Map();
    shops.forEach((shop) => {
      if (shop.city_slug) seen.set(shop.city_slug, shop.city || shop.city_slug);
    });
    return [...seen.entries()].sort((a, b) => String(a[1]).localeCompare(String(b[1])));
  }, [shops]);

  const buckets = useMemo(
    () => NEEDS.map((item) => ({ ...item, count: shops.filter(item.test).length })),
    [shops]
  );

  const rows = useMemo(() => {
    const q = query.trim().toLowerCase();
    const filtered = shops.filter((shop) => {
      if (city && shop.city_slug !== city) return false;
      if (status && shop.status !== status) return false;
      if (need) {
        const item = needFor(need);
        if (item && !item.test(shop)) return false;
      }
      if (q && !`${shop.name || ""} ${shop.city || ""}`.toLowerCase().includes(q)) return false;
      return true;
    });
    const dir = sort.dir === "asc" ? 1 : -1;
    const value = (shop) => {
      switch (sort.key) {
        case "city": return String(shop.city || "");
        case "status": return String(shop.status || "");
        case "capacity": return shop.install_capacity_per_day || 0;
        case "showing": return shop.showing || 0;
        default: return String(shop.name || "");
      }
    };
    return filtered.sort((a, b) => {
      const av = value(a);
      const bv = value(b);
      if (typeof av === "number" && typeof bv === "number") return (av - bv) * dir;
      return String(av).localeCompare(String(bv)) * dir;
    });
  }, [shops, city, status, need, query, sort]);

  const sortBy = (key) => setSort((current) => (
    current.key === key ? { key, dir: current.dir === "asc" ? "desc" : "asc" } : { key, dir: "asc" }
  ));

  const clearFilters = () => {
    setQuery("");
    setCity("");
    setStatus("");
    setNeed("");
  };

  // The link is the first thing 342 shops are missing, and a call each was the only way to give them one.
  // Preview is a read; issuing is the one write on this screen that touches more than one shop, so it
  // takes two presses and never rotates a link that already exists.
  const withoutLink = useMemo(() => shops.filter((shop) => !shop.has_intake_link).length, [shops]);

  const previewLinks = async () => {
    setBulkBusy(true);
    setBulkNotice("");
    setBulkCopied(false);
    try {
      setBulk(await adminIssueIntakeLinks(token, { confirm: false }));
    } catch (error) {
      setBulkNotice(msg(error));
    } finally {
      setBulkBusy(false);
    }
  };

  const issueLinks = async () => {
    setBulkBusy(true);
    setBulkNotice("");
    try {
      const data = await adminIssueIntakeLinks(token, { confirm: true });
      setBulk(data);
      setBulkNotice(data.message);
      await load();
    } catch (error) {
      setBulkNotice(msg(error));
    } finally {
      setBulkBusy(false);
    }
  };

  const copyLinks = async () => {
    const lines = (bulk?.shops || []).filter((shop) => shop.intake_url)
      .map((shop) => `${shop.shop_name} - ${shop.intake_url}`);
    if (!lines.length) return;
    if (navigator.clipboard?.writeText) await navigator.clipboard.writeText(lines.join("\n"));
    setBulkCopied(true);
  };

  const filtering = Boolean(query || city || status || need);
  const visible = rows.slice(0, limit);
  const remaining = rows.length - visible.length;

  return (
    <main className="mx-auto max-w-6xl px-4 py-8">
      <meta name="robots" content="noindex" />
      <AdminNav />
      <h1 className="text-2xl font-semibold">Shops</h1>
      <p className="mt-1 max-w-3xl text-sm text-muted-foreground">
        Every signed shop, one line each. Filter to the reason a shop cannot earn yet, open the row to send
        its link or set its capacity, and open the shop to see its history.
      </p>

      {/* The buckets are both a count and the fastest filter: press one to see exactly those shops. */}
      <div className="mt-4 grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-5" data-testid="admin-shops-buckets">
        {buckets.map((bucket) => {
          const selected = need === bucket.key;
          return (
            <button
              key={bucket.key}
              type="button"
              onClick={() => setNeed(selected ? "" : bucket.key)}
              aria-pressed={selected}
              title={bucket.why}
              className={`t4t-focus rounded-lg border px-3 py-2 text-left ${selected ? "border-foreground bg-secondary" : "hover:bg-secondary/50"}`}
              data-testid={`admin-shops-bucket-${bucket.key}`}
            >
              <span className="block text-xl font-semibold tabular-nums">{bucket.count}</span>
              <span className="block text-xs font-medium">{bucket.label}</span>
            </button>
          );
        })}
      </div>

      {withoutLink > 0 && (
        <div className="mt-3 rounded-lg border px-3 py-3" data-testid="admin-shops-bulk-links">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="max-w-3xl text-sm">
              <span className="font-medium">{withoutLink}</span>{" "}
              shop{withoutLink === 1 ? "" : "s"} on this list {withoutLink === 1 ? "has" : "have"} no link yet.
              Issuing gives each one its own page and never replaces a link a shop already holds.
              One pass covers shops still onboarding, which is where the backlog is.
            </p>
            <button type="button" className="t4t-btn-secondary t4t-focus" onClick={previewLinks} disabled={bulkBusy}
              data-testid="admin-shops-issue-links">
              {bulkBusy ? "Checking..." : "Issue links"}
            </button>
          </div>
          {bulk && !bulk.confirmed && (
            <div className="mt-3 text-sm" data-testid="admin-shops-issue-preview">
              <p>{bulk.message}</p>
              {bulk.eligible > 0 && (
                <div className="mt-2 flex flex-wrap gap-2">
                  <button type="button" className="t4t-btn-primary t4t-focus" onClick={issueLinks} disabled={bulkBusy}
                    data-testid="admin-shops-issue-links-confirm">
                    Issue {bulk.eligible} link{bulk.eligible === 1 ? "" : "s"}
                  </button>
                  <button type="button" className="t4t-btn-secondary t4t-focus" onClick={() => setBulk(null)}
                    data-testid="admin-shops-issue-links-cancel">
                    Cancel
                  </button>
                </div>
              )}
            </div>
          )}
          {bulk?.confirmed && bulk.issued > 0 && (
            <div className="mt-2 flex flex-wrap items-center gap-2 text-sm" data-testid="admin-shops-issue-done">
              <button type="button" className="t4t-btn-secondary t4t-focus" onClick={copyLinks}
                data-testid="admin-shops-copy-links">
                {bulkCopied ? "Copied" : `Copy ${bulk.issued} link${bulk.issued === 1 ? "" : "s"}`}
              </button>
              <span className="text-muted-foreground">One line per shop, ready for the call list.</span>
            </div>
          )}
          {bulkNotice && (
            <p className="mt-2 text-sm" data-testid="admin-shops-issue-notice">{bulkNotice}</p>
          )}
        </div>
      )}

      <div className="mt-4 grid gap-2 sm:grid-cols-2 lg:grid-cols-[1fr_12rem_10rem_auto]">
        <label className="block text-sm">
          <span className="sr-only">Search shops by name or city</span>
          <input
            className={input}
            type="search"
            placeholder="Search a shop or a city"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            data-testid="admin-shops-filter-search"
          />
        </label>
        <label className="block text-sm">
          <span className="sr-only">City</span>
          <select className={input} value={city} onChange={(event) => setCity(event.target.value)}
            data-testid="admin-shops-filter-city">
            <option value="">All cities</option>
            {cityOptions.map(([slug, name]) => (
              <option key={slug} value={slug}>{name}</option>
            ))}
          </select>
        </label>
        <label className="block text-sm">
          <span className="sr-only">Status</span>
          <select className={input} value={status} onChange={(event) => setStatus(event.target.value)}
            data-testid="admin-shops-filter-status">
            <option value="">Any status</option>
            {STATUS_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>{option.label}</option>
            ))}
          </select>
        </label>
        <button type="button" onClick={load} disabled={busy}
          className="t4t-focus min-h-11 rounded-lg border px-4 text-sm font-medium disabled:opacity-50"
          data-testid="admin-shops-load">
          {busy ? "Loading" : "Refresh"}
        </button>
      </div>

      <div className="mt-3 flex flex-wrap items-baseline justify-between gap-2">
        <p className="text-sm text-muted-foreground" data-testid="admin-shops-count">
          {filtering ? `${rows.length} of ${shops.length} shops` : `${shops.length} ${shops.length === 1 ? "shop" : "shops"}`}
          {need && needFor(need) ? ` · ${needFor(need).label}` : ""}
          {remaining > 0 ? ` · showing ${visible.length}` : ""}
        </p>
        {filtering && (
          <button type="button" className="t4t-focus text-sm font-medium underline" onClick={clearFilters}
            data-testid="admin-shops-clear">
            Clear filters
          </button>
        )}
      </div>

      {notice && (
        <p className="mt-3 text-sm font-medium text-destructive" role="alert" data-testid="admin-shops-notice">
          {notice}
        </p>
      )}

      {loaded && shops.length === 0 && !notice && (
        <p className="mt-6 text-sm text-muted-foreground" data-testid="admin-shops-empty">
          No shop has signed yet. Shops appear here after they are signed on the call list.
        </p>
      )}

      {shops.length > 0 && (
        <div className="mt-3 overflow-x-auto">
          <table className="w-full min-w-[46rem] border-collapse text-left text-sm" data-testid="admin-shops-table">
            <thead className="border-b">
              <tr>
                <SortHeader label="Shop" k="name" sort={sort} onSort={sortBy} />
                <SortHeader label="City" k="city" sort={sort} onSort={sortBy} />
                <SortHeader label="Status" k="status" sort={sort} onSort={sortBy} />
                <SortHeader label="Installs/day" k="capacity" sort={sort} onSort={sortBy} />
                <SortHeader label="Drivers see" k="showing" sort={sort} onSort={sortBy} />
                <th scope="col" className="py-2 pr-3 text-xs font-medium text-muted-foreground">Next step</th>
                <th scope="col" className="py-2 text-right text-xs font-medium text-muted-foreground">
                  <span className="sr-only">Actions</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {visible.map((shop) => {
                const step = nextStep(shop);
                const open = openId === shop.id;
                return (
                  <Fragment key={shop.id}>
                    <tr
                      className={`border-b align-middle ${shop.id === focusId ? "bg-secondary/60" : ""} ${open ? "bg-secondary/30" : ""}`}
                      data-testid="admin-shop"
                    >
                      <td className="py-2 pr-3">
                        <span className="font-semibold" data-testid="admin-shop-name">{shop.name}</span>
                        {shop.demand?.sentence && (
                          <span className="ml-2 text-xs text-amber-700" title={shop.demand.sentence}>asked-for size</span>
                        )}
                      </td>
                      <td className="py-2 pr-3 text-muted-foreground">{shop.city || "—"}</td>
                      <td className="py-2 pr-3">{STATUS_LABEL[shop.status] || shop.status}</td>
                      <td className="py-2 pr-3 tabular-nums">
                        {shop.install_capacity_per_day ? shop.install_capacity_per_day : <span className="text-amber-700">none</span>}
                      </td>
                      <td className="py-2 pr-3 tabular-nums" data-testid="admin-shop-counts">
                        {isLive(shop)
                          ? <span className="text-emerald-700">{shop.showing} of {shop.active_offers}</span>
                          : <span>{shop.showing} of {shop.active_offers}</span>}
                      </td>
                      <td className="py-2 pr-3">
                        <span
                          className={`text-xs font-medium ${step.done ? "text-emerald-700" : "text-amber-700"}`}
                          data-testid="admin-shop-need"
                        >
                          {step.label}
                        </span>
                      </td>
                      <td className="whitespace-nowrap py-2 text-right">
                        <button type="button" onClick={() => setOpenId(open ? "" : shop.id)}
                          aria-expanded={open} className="t4t-focus rounded-lg border px-3 py-1.5 text-sm font-medium"
                          data-testid="admin-shop-edit">
                          {open ? "Close" : "Open"}
                        </button>
                        <Link to={`/admin/shops/${shop.id}`} className="t4t-focus ml-2 text-xs font-medium text-muted-foreground underline hover:text-foreground"
                          data-testid="admin-shop-open">
                          History
                        </Link>
                      </td>
                    </tr>
                    {open && (
                      <tr className="border-b bg-secondary/20">
                        <td colSpan={7} className="px-1 py-4">
                          <ShopEditor shop={shop} token={token} onChanged={load} />
                        </td>
                      </tr>
                    )}
                  </Fragment>
                );
              })}
            </tbody>
          </table>
        </div>
      )}

      {remaining > 0 && (
        <button type="button" onClick={() => setLimit((current) => current + PAGE)}
          className="t4t-focus mt-4 min-h-11 rounded-lg border px-4 text-sm font-medium"
          data-testid="admin-shops-more">
          Show {Math.min(PAGE, remaining)} more · {remaining} left
        </button>
      )}

      {loaded && shops.length > 0 && rows.length === 0 && (
        <div className="mt-6 rounded-xl border p-4">
          <p className="text-sm text-muted-foreground" data-testid="admin-shops-nomatch">
            No shop matches these filters.
          </p>
          <button type="button" className="t4t-focus mt-2 text-sm font-medium underline" onClick={clearFilters}
            data-testid="admin-shops-nomatch-clear">
            Clear filters
          </button>
        </div>
      )}
    </main>
  );
}
