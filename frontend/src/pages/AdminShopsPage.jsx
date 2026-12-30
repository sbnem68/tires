import { Fragment, useCallback, useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import AdminNav from "@/components/admin/AdminNav";
import { welcomeSentNotice } from "@/lib/mailNotice";
import { readiness } from "@/lib/shopReadiness";
import { adminSendReceipt } from "@/lib/deskApi";
import {
  adminIssueIntakeLink,
  adminIssueIntakeLinks,
  adminListShops,
  adminSendWelcome,
  adminStopShopNudges,
  adminUpdateShop,
} from "@/lib/shopsApi";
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

const input = "t4t-focus min-h-10 w-full rounded-lg border bg-background px-3 text-sm";
const PAGE = 25;

// The one thing that stops this shop from being useful to a driver, in the order it actually blocks.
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

const nextStep = (shop) => {
  const blocking = firstBlocking(shop);
  if (blocking) return { label: blocking.label, done: false };
  const check = readiness(shop);
  if (check.ready) return { label: "Ready to receive leads", done: true };
  return { label: check.missing[0].short, done: false };
};
const isLive = (shop) => shop.showing > 0;
const dupKey = (shop) => `${String(shop.name || "").trim().toLowerCase()}::${String(shop.city_slug || shop.city || "").trim().toLowerCase()}`;

function SortHeader({ label, k, sort, onSort, className = "" }) {
  const active = sort.key === k;
  return (
    <th
      scope="col"
      className={`whitespace-nowrap py-2 pr-3 text-xs font-medium text-muted-foreground ${className}`}
      aria-sort={active ? (sort.dir === "asc" ? "ascending" : "descending") : "none"}
    >
      <button
        type="button"
        className="t4t-focus text-left hover:text-foreground"
        onClick={() => onSort(k)}
        data-testid={`admin-shops-sort-${k}`}
      >
        {label}
        <span aria-hidden="true">{active ? (sort.dir === "asc" ? " ↑" : " ↓") : ""}</span>
      </button>
    </th>
  );
}

// The edit & communication surface for one shop. Only one row opens at a time so operators can fix
// missing phone/address/email/capacity, copy either link (/shop/... or /start), email the link, or
// send a weekly receipt without leaving the list.
function ShopEditor({ shop, token, onChanged }) {
  const [capacity, setCapacity] = useState(
    shop.install_capacity_per_day === null || shop.install_capacity_per_day === undefined
      ? ""
      : String(shop.install_capacity_per_day)
  );
  const [email, setEmail] = useState(shop.email || "");
  const [paymentEmail, setPaymentEmail] = useState(shop.payment_email || "");
  const [phone, setPhone] = useState(shop.phone || "");
  const [address, setAddress] = useState(shop.address || "");
  const [contactName, setContactName] = useState(shop.contact_name || "");
  const [sellsUsed, setSellsUsed] = useState(Boolean(shop.sells_used_tires));
  const [link, setLink] = useState(shop.intake_url || "");
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const [copied, setCopied] = useState("");

  useEffect(() => {
    setCapacity(
      shop.install_capacity_per_day === null || shop.install_capacity_per_day === undefined
        ? ""
        : String(shop.install_capacity_per_day)
    );
    setEmail(shop.email || "");
    setPaymentEmail(shop.payment_email || "");
    setPhone(shop.phone || "");
    setAddress(shop.address || "");
    setContactName(shop.contact_name || "");
    setSellsUsed(Boolean(shop.sells_used_tires));
    setLink(shop.intake_url || "");
  }, [
    shop.install_capacity_per_day,
    shop.email,
    shop.payment_email,
    shop.phone,
    shop.address,
    shop.contact_name,
    shop.sells_used_tires,
    shop.intake_url,
  ]);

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

  // Preserve exact minimal payload when only capacity + email are saved; include contact fields when edited.
  const save = () => run(async () => {
    const payload = {
      install_capacity_per_day: capacity === "" ? 0 : Number(capacity),
      email,
    };
    if (paymentEmail.trim() !== (shop.payment_email || "").trim()) payload.payment_email = paymentEmail.trim();
    if (phone.trim() !== (shop.phone || "").trim()) payload.phone = phone.trim();
    if (address.trim() !== (shop.address || "").trim()) payload.address = address.trim();
    if (contactName.trim() !== (shop.contact_name || "").trim()) payload.contact_name = contactName.trim();
    if (Boolean(sellsUsed) !== Boolean(shop.sells_used_tires)) payload.sells_used_tires = Boolean(sellsUsed);
    await adminUpdateShop(token, shop.id, payload);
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
    setNotice(welcomeSentNotice(sent));
  });

  const sendReceipt = () => run(async () => {
    if (typeof adminSendReceipt !== "function") return;
    await adminSendReceipt(token, shop.id);
    setNotice(`Weekly receipt sent to ${shop.email}.`);
  });

  const stopNudges = () => run(async () => {
    if (typeof adminStopShopNudges !== "function") return;
    await adminStopShopNudges(token, shop.id);
    setNotice("Reminders turned off for this shop.");
  });

  const copy = async (url, tag, message) => {
    if (!url) return;
    if (navigator.clipboard?.writeText) await navigator.clipboard.writeText(url);
    setCopied(tag);
    setNotice(message);
  };

  const startUrl = shop.start_url || (link ? `${link.replace(/\/+$/, "")}/start` : "");

  return (
    <div className="grid gap-4 lg:grid-cols-3">
      <div className="flex flex-wrap items-center justify-between gap-2 lg:col-span-3">
        <div>
          {shop.not_showing_reason ? (
            <p className="text-sm font-medium text-amber-700" data-testid="admin-shop-hidden">
              {shop.not_showing_reason}
            </p>
          ) : (
            <p className="text-sm text-muted-foreground" data-testid="admin-shop-visible">
              Drivers in {shop.city || "this city"} can see this shop&apos;s prices.
            </p>
          )}
          {(shop.demand?.sentence || (shop.self_published_7d?.length || 0) > 0) && (
            <p className="mt-0.5 text-xs text-muted-foreground" data-testid="admin-shop-demand">
              {[
                shop.demand?.sentence,
                (shop.self_published_7d?.length || 0) > 0
                  ? `The shop changed ${shop.self_published_7d.length} price${shop.self_published_7d.length === 1 ? "" : "s"} itself this week.`
                  : null,
                shop.went_live_at ? `Live since ${String(shop.went_live_at).slice(0, 10)}.` : null,
              ].filter(Boolean).join(" ")}
            </p>
          )}
        </div>
        <div className="flex flex-wrap items-center gap-2 text-xs">
          {shop.phone && (
            <a
              href={`tel:${String(shop.phone).replace(/[^+\d]/g, "")}`}
              className="rounded-lg border bg-background px-2.5 py-1 font-medium underline"
            >
              Call {shop.phone}
            </a>
          )}
          {shop.email && typeof adminSendReceipt === "function" && (
            <button
              type="button"
              onClick={sendReceipt}
              disabled={busy}
              className="t4t-focus rounded-lg border bg-background px-2.5 py-1 font-medium hover:border-foreground disabled:opacity-50"
            >
              Send receipt
            </button>
          )}
          {shop.nudge_opt_in !== false && typeof adminStopShopNudges === "function" && (
            <button
              type="button"
              onClick={stopNudges}
              disabled={busy}
              className="t4t-focus rounded-lg border bg-background px-2.5 py-1 text-muted-foreground hover:border-foreground hover:text-foreground disabled:opacity-50"
            >
              Stop reminders
            </button>
          )}
        </div>
      </div>

      {/* Private shop link & quick handoff controls */}
      <div className="space-y-3 lg:col-span-2">
        <label className="block text-xs font-medium text-muted-foreground">
          The shop&apos;s link
          <div className="mt-1 flex flex-wrap gap-2">
            <input
              className={`${input} min-w-0 flex-1 font-mono text-xs`}
              readOnly
              value={link}
              placeholder="No link yet"
              data-testid="admin-shop-link"
            />
            <button
              type="button"
              className="t4t-btn-secondary t4t-focus min-h-10 px-3 text-xs"
              onClick={() => copy(link, "counter", "Link copied. Send it however you like.")}
              disabled={!link}
              data-testid="admin-shop-copy"
            >
              {copied === "counter" ? "Copied" : "Copy"}
            </button>
            <button
              type="button"
              className="t4t-focus min-h-10 rounded-lg border bg-background px-3 text-xs font-medium hover:border-foreground disabled:opacity-50"
              onClick={send}
              disabled={busy || !shop.email}
              title={shop.email ? `Email the link to ${shop.email}` : "Add the email the shop reads first"}
              data-testid="admin-shop-send"
            >
              Email it
            </button>
            <button
              type="button"
              className="t4t-focus min-h-10 rounded-lg border bg-background px-3 text-xs font-medium hover:border-foreground disabled:opacity-50"
              onClick={issue}
              disabled={busy}
              data-testid="admin-shop-issue"
            >
              {link ? "New link" : "Issue link"}
            </button>
          </div>
          <div className="mt-1.5 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs font-normal text-muted-foreground">
            <span>No account, no password. A new link revokes the old one.</span>
            {startUrl && (
              <button
                type="button"
                className="font-medium text-foreground underline"
                onClick={() => copy(startUrl, "start", "Setup link (/start) copied for onboarding call.")}
              >
                {copied === "start" ? "Setup link copied" : "Copy setup link (/start)"}
              </button>
            )}
            {link && (
              <a href={link} target="_blank" rel="noreferrer" className="font-medium text-foreground underline">
                Open shop view ↗
              </a>
            )}
          </div>
        </label>

        {/* Editable contact & address lines so missing details ("No way to reach") can be fixed on the spot */}
        <div className="grid gap-2.5 sm:grid-cols-3">
          <label className="block text-xs font-medium text-muted-foreground">
            Phone
            <input
              className={`${input} mt-1`}
              type="tel"
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              placeholder="+1 905 555 0100"
              data-testid="admin-shop-phone"
            />
          </label>
          <label className="block text-xs font-medium text-muted-foreground">
            Contact person
            <input
              className={`${input} mt-1`}
              value={contactName}
              onChange={(e) => setContactName(e.target.value)}
              placeholder="Counter / owner name"
              data-testid="admin-shop-contact"
            />
          </label>
          <label className="block text-xs font-medium text-muted-foreground">
            Street address
            <input
              className={`${input} mt-1`}
              value={address}
              onChange={(e) => setAddress(e.target.value)}
              placeholder="123 Main St W"
              data-testid="admin-shop-address"
            />
          </label>
        </div>
      </div>

      {/* Launch switch, capacity & email */}
      <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-2">
        <label className="block text-xs font-medium text-muted-foreground">
          Installs per day
          <input
            className={`${input} mt-1`}
            inputMode="numeric"
            value={capacity}
            onChange={(event) => setCapacity(event.target.value)}
            data-testid="admin-shop-capacity"
          />
          <span className="mt-0.5 block text-[11px] font-normal">Nothing shows at zero.</span>
        </label>
        <label className="block text-xs font-medium text-muted-foreground">
          Status
          <select
            className={`${input} mt-1`}
            value={shop.status}
            onChange={(event) => setStatus(event.target.value)}
            disabled={busy}
            data-testid="admin-shop-status"
          >
            {STATUS_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>{option.label}</option>
            ))}
          </select>
          <span className="mt-0.5 block text-[11px] font-normal">Active is the launch switch.</span>
        </label>
        <label className="block text-xs font-medium text-muted-foreground sm:col-span-2">
          Email for the weekly receipt
          <div className="mt-1 flex flex-wrap gap-2">
            <input
              className={`${input} min-w-0 flex-1`}
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              data-testid="admin-shop-email"
            />
            <button
              type="button"
              className="t4t-btn-primary t4t-focus min-h-10 px-4 text-sm"
              onClick={save}
              disabled={busy}
              data-testid="admin-shop-save"
            >
              Save
            </button>
          </div>
        </label>
        <label className="block text-xs font-medium text-muted-foreground sm:col-span-2">
          Payment / e-transfer email <span className="font-normal">(optional)</span>
          <input
            className={`${input} mt-1`}
            type="email"
            value={paymentEmail}
            onChange={(event) => setPaymentEmail(event.target.value)}
            placeholder="billing@shop.ca (if different from receipt email)"
            data-testid="admin-shop-payment-email"
          />
        </label>
        <label className="flex cursor-pointer items-center gap-2 text-xs text-muted-foreground sm:col-span-2">
          <input
            type="checkbox"
            checked={sellsUsed}
            onChange={(e) => setSellsUsed(e.target.checked)}
            className="h-4 w-4"
            data-testid="admin-shop-used"
          />
          Shop also stocks used tires
        </label>
      </div>

      {notice && (
        <p className="text-sm font-medium text-foreground lg:col-span-3" data-testid="admin-shop-notice">{notice}</p>
      )}
    </div>
  );
}

// The supply directory: compact 25-row pages, blocker buckets, duplicate detection, and 1-row editing.
export default function AdminShopsPage() {
  const [params] = useSearchParams();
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
  const [onlyDuplicates, setOnlyDuplicates] = useState(false);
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

  useEffect(() => setLimit(PAGE), [query, city, status, need, onlyDuplicates, sort.key, sort.dir]);

  const cityOptions = useMemo(() => {
    const seen = new Map();
    shops.forEach((shop) => {
      if (shop.city_slug) seen.set(shop.city_slug, shop.city || shop.city_slug);
    });
    return [...seen.entries()].sort((a, b) => String(a[1]).localeCompare(String(b[1])));
  }, [shops]);

  const duplicateKeys = useMemo(() => {
    const counts = new Map();
    shops.forEach((shop) => {
      const k = dupKey(shop);
      counts.set(k, (counts.get(k) || 0) + 1);
    });
    const dups = new Set();
    counts.forEach((c, k) => { if (c > 1) dups.add(k); });
    return dups;
  }, [shops]);

  const duplicateRowCount = useMemo(
    () => shops.filter((shop) => duplicateKeys.has(dupKey(shop))).length,
    [shops, duplicateKeys]
  );

  const buckets = useMemo(
    () => NEEDS.map((item) => ({ ...item, count: shops.filter(item.test).length })),
    [shops]
  );

  const rows = useMemo(() => {
    const q = query.trim().toLowerCase();
    const filtered = shops.filter((shop) => {
      if (city && shop.city_slug !== city) return false;
      if (status && shop.status !== status) return false;
      if (onlyDuplicates && !duplicateKeys.has(dupKey(shop))) return false;
      if (need) {
        const item = needFor(need);
        if (item && !item.test(shop)) return false;
      }
      if (q && !`${shop.name || ""} ${shop.city || ""} ${shop.phone || ""} ${shop.email || ""}`.toLowerCase().includes(q)) return false;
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
  }, [shops, city, status, need, onlyDuplicates, duplicateKeys, query, sort]);

  const sortBy = (key) => setSort((current) => (
    current.key === key ? { key, dir: current.dir === "asc" ? "desc" : "asc" } : { key, dir: "asc" }
  ));

  const clearFilters = () => {
    setQuery("");
    setCity("");
    setStatus("");
    setNeed("");
    setOnlyDuplicates(false);
  };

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

  const filtering = Boolean(query || city || status || need || onlyDuplicates);
  // A deep link from the call list must expose the selected shop even past the first page.
  const focusedRow = focusId ? rows.find((row) => String(row.id) === focusId) : null;
  const firstPage = rows.slice(0, limit);
  const visible = focusedRow && !firstPage.includes(focusedRow) ? [focusedRow, ...firstPage] : firstPage;
  const remaining = rows.length - visible.length;

  return (
    <main className="mx-auto max-w-6xl px-4 py-6">
      <meta name="robots" content="noindex" />
      <AdminNav />
      <div className="flex flex-wrap items-end justify-between gap-2">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Shops</h1>
          <p className="mt-0.5 max-w-3xl text-sm text-muted-foreground">
            Filter to the reason a shop cannot earn yet, open one row to edit details or email its link, and open History for its full trail.
          </p>
        </div>
        {duplicateRowCount > 0 && (
          <button
            type="button"
            onClick={() => setOnlyDuplicates((cur) => !cur)}
            className={`t4t-focus rounded-full border px-3 py-1 text-xs font-semibold ${
              onlyDuplicates
                ? "border-amber-600 bg-amber-600 text-white"
                : "border-amber-300 bg-amber-50 text-amber-900"
            }`}
            data-testid="admin-shops-duplicates-filter"
          >
            {duplicateRowCount} possible duplicate rows
          </button>
        )}
      </div>

      {/* Blocker buckets */}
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
              className={`t4t-focus rounded-xl border px-3 py-2 text-left transition-colors ${
                selected ? "border-foreground bg-secondary" : "bg-card hover:bg-secondary/50"
              }`}
              data-testid={`admin-shops-bucket-${bucket.key}`}
            >
              <span className="block text-xl font-semibold tabular-nums">{bucket.count}</span>
              <span className="block text-xs font-medium">{bucket.label}</span>
            </button>
          );
        })}
      </div>

      {withoutLink > 0 && (
        <div className="mt-3 rounded-xl border bg-card px-3.5 py-2.5" data-testid="admin-shops-bulk-links">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="max-w-3xl text-xs sm:text-sm">
              <span className="font-semibold">{withoutLink}</span>{" "}
              shop{withoutLink === 1 ? "" : "s"} on this list {withoutLink === 1 ? "has" : "have"} no link yet.
              Issuing gives each one its own page and never replaces an existing link.
            </p>
            <button
              type="button"
              className="t4t-btn-secondary t4t-focus min-h-9 px-3 text-xs sm:text-sm"
              onClick={previewLinks}
              disabled={bulkBusy}
              data-testid="admin-shops-issue-links"
            >
              {bulkBusy ? "Checking..." : "Issue links"}
            </button>
          </div>
          {bulk && !bulk.confirmed && (
            <div className="mt-2.5 border-t pt-2.5 text-sm" data-testid="admin-shops-issue-preview">
              <p>{bulk.message}</p>
              {bulk.eligible > 0 && (
                <div className="mt-2 flex flex-wrap gap-2">
                  <button
                    type="button"
                    className="t4t-btn-primary t4t-focus min-h-9 px-3 text-xs"
                    onClick={issueLinks}
                    disabled={bulkBusy}
                    data-testid="admin-shops-issue-links-confirm"
                  >
                    Issue {bulk.eligible} link{bulk.eligible === 1 ? "" : "s"}
                  </button>
                  <button
                    type="button"
                    className="t4t-btn-secondary t4t-focus min-h-9 px-3 text-xs"
                    onClick={() => setBulk(null)}
                    data-testid="admin-shops-issue-links-cancel"
                  >
                    Cancel
                  </button>
                </div>
              )}
            </div>
          )}
          {bulk?.confirmed && bulk.issued > 0 && (
            <div className="mt-2 flex flex-wrap items-center gap-2 text-sm" data-testid="admin-shops-issue-done">
              <button
                type="button"
                className="t4t-btn-secondary t4t-focus min-h-9 px-3 text-xs"
                onClick={copyLinks}
                data-testid="admin-shops-copy-links"
              >
                {bulkCopied ? "Copied" : `Copy ${bulk.issued} link${bulk.issued === 1 ? "" : "s"}`}
              </button>
              <span className="text-xs text-muted-foreground">One line per shop, ready for the call list.</span>
            </div>
          )}
          {bulkNotice && (
            <p className="mt-2 text-xs font-medium" data-testid="admin-shops-issue-notice">{bulkNotice}</p>
          )}
        </div>
      )}

      <div className="mt-3 grid gap-2 sm:grid-cols-2 lg:grid-cols-[1fr_11rem_9.5rem_auto]">
        <label className="block text-sm">
          <span className="sr-only">Search shops by name or city</span>
          <input
            className={input}
            type="search"
            placeholder="Search a shop, city, phone or email"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            data-testid="admin-shops-filter-search"
          />
        </label>
        <label className="block text-sm">
          <span className="sr-only">City</span>
          <select
            className={input}
            value={city}
            onChange={(event) => setCity(event.target.value)}
            data-testid="admin-shops-filter-city"
          >
            <option value="">All cities</option>
            {cityOptions.map(([slug, name]) => (
              <option key={slug} value={slug}>{name}</option>
            ))}
          </select>
        </label>
        <label className="block text-sm">
          <span className="sr-only">Status</span>
          <select
            className={input}
            value={status}
            onChange={(event) => setStatus(event.target.value)}
            data-testid="admin-shops-filter-status"
          >
            <option value="">Any status</option>
            {STATUS_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>{option.label}</option>
            ))}
          </select>
        </label>
        <button
          type="button"
          onClick={load}
          disabled={busy}
          className="t4t-focus min-h-10 rounded-lg border px-4 text-sm font-medium hover:border-foreground disabled:opacity-50"
          data-testid="admin-shops-load"
        >
          {busy ? "Loading" : "Refresh"}
        </button>
      </div>

      <div className="mt-2.5 flex flex-wrap items-baseline justify-between gap-2">
        <p className="text-xs text-muted-foreground sm:text-sm" data-testid="admin-shops-count">
          {filtering ? `${rows.length} of ${shops.length} shops` : `${shops.length} ${shops.length === 1 ? "shop" : "shops"}`}
          {need && needFor(need) ? ` · ${needFor(need).label}` : ""}
          {onlyDuplicates ? " · Possible duplicates" : ""}
          {remaining > 0 ? ` · showing ${visible.length}` : ""}
        </p>
        {filtering && (
          <button
            type="button"
            className="t4t-focus text-xs font-medium underline sm:text-sm"
            onClick={clearFilters}
            data-testid="admin-shops-clear"
          >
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
        <div className="mt-2.5 overflow-x-auto rounded-xl border bg-card">
          <table className="w-full min-w-[46rem] border-collapse text-left text-xs sm:text-sm" data-testid="admin-shops-table">
            <thead className="border-b bg-secondary/40">
              <tr>
                <SortHeader label="Shop" k="name" sort={sort} onSort={sortBy} className="pl-3" />
                <SortHeader label="City" k="city" sort={sort} onSort={sortBy} />
                <SortHeader label="Status" k="status" sort={sort} onSort={sortBy} />
                <SortHeader label="Installs/day" k="capacity" sort={sort} onSort={sortBy} />
                <SortHeader label="Drivers see" k="showing" sort={sort} onSort={sortBy} />
                <th scope="col" className="py-2 pr-3 text-xs font-medium text-muted-foreground">Next step</th>
                <th scope="col" className="py-2 pr-3 text-right text-xs font-medium text-muted-foreground">
                  <span className="sr-only">Actions</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {visible.map((shop) => {
                const step = nextStep(shop);
                const open = openId === shop.id;
                const isDup = duplicateKeys.has(dupKey(shop));
                return (
                  <Fragment key={shop.id}>
                    <tr
                      className={`border-b align-middle ${shop.id === focusId ? "bg-secondary/60" : ""} ${open ? "bg-secondary/30" : "hover:bg-muted/20"}`}
                      data-testid="admin-shop"
                    >
                      <td className="py-1.5 pl-3 pr-3">
                        <span className="font-semibold" data-testid="admin-shop-name">{shop.name}</span>
                        {shop.demand?.sentence && (
                          <span className="ml-2 rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-semibold text-amber-900" title={shop.demand.sentence}>
                            asked-for size
                          </span>
                        )}
                        {isDup && (
                          <span className="ml-1.5 rounded border border-amber-300 px-1.5 py-0.5 text-[10px] text-amber-800">
                            dup
                          </span>
                        )}
                      </td>
                      <td className="py-1.5 pr-3 text-muted-foreground">{shop.city || "—"}</td>
                      <td className="py-1.5 pr-3">{STATUS_LABEL[shop.status] || shop.status}</td>
                      <td className="py-1.5 pr-3 tabular-nums">
                        {shop.install_capacity_per_day ? shop.install_capacity_per_day : <span className="text-amber-700">none</span>}
                      </td>
                      <td className="py-1.5 pr-3 tabular-nums" data-testid="admin-shop-counts">
                        {isLive(shop)
                          ? <span className="font-medium text-emerald-700">{shop.showing} of {shop.active_offers}</span>
                          : <span>{shop.showing} of {shop.active_offers}</span>}
                      </td>
                      <td className="py-1.5 pr-3">
                        <span
                          className={`text-xs font-medium ${step.done ? "text-emerald-700" : "text-amber-700"}`}
                          data-testid="admin-shop-need"
                        >
                          {step.label}
                        </span>
                      </td>
                      <td className="whitespace-nowrap py-1.5 pr-3 text-right">
                        <button
                          type="button"
                          onClick={() => setOpenId(open ? "" : shop.id)}
                          aria-expanded={open}
                          className="t4t-focus rounded-lg border px-2.5 py-1 text-xs font-medium hover:border-foreground"
                          data-testid="admin-shop-edit"
                        >
                          {open ? "Close" : "Open"}
                        </button>
                        <Link
                          to={`/admin/shops/${shop.id}`}
                          className="t4t-focus ml-2 text-xs font-medium text-muted-foreground underline hover:text-foreground"
                          data-testid="admin-shop-open"
                        >
                          History
                        </Link>
                      </td>
                    </tr>
                    {open && (
                      <tr className="border-b bg-secondary/20">
                        <td colSpan={7} className="px-3 py-4">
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
        <div className="mt-3 flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => setLimit((current) => current + PAGE)}
            className="t4t-focus min-h-10 rounded-lg border px-4 text-sm font-medium hover:border-foreground"
            data-testid="admin-shops-more"
          >
            Show {Math.min(PAGE, remaining)} more · {remaining} left
          </button>
          <button
            type="button"
            onClick={() => setLimit(rows.length)}
            className="t4t-focus min-h-10 rounded-lg px-3 text-xs font-medium text-muted-foreground underline hover:text-foreground"
          >
            Show all ({rows.length})
          </button>
        </div>
      )}

      {loaded && shops.length > 0 && rows.length === 0 && (
        <div className="mt-4 rounded-xl border p-4">
          <p className="text-sm text-muted-foreground" data-testid="admin-shops-nomatch">
            No shop matches these filters.
          </p>
          <button
            type="button"
            className="t4t-focus mt-2 text-sm font-medium underline"
            onClick={clearFilters}
            data-testid="admin-shops-nomatch-clear"
          >
            Clear filters
          </button>
        </div>
      )}
    </main>
  );
}
