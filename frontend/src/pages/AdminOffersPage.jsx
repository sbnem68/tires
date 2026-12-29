import { Fragment, useCallback, useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import AdminNav from "@/components/admin/AdminNav";
import OfferPhotoPanel from "@/components/admin/OfferPhotoPanel";
import StatusPill from "@/components/admin/StatusPill";
import AttentionStrip from "@/components/admin/AttentionStrip";
import {
  adminConfirmOffer,
  adminImportCsv,
  adminListOffers,
  adminPauseOffer,
  adminPublishOffer,
} from "@/lib/offersApi";
import { formatPrice } from "@/lib/offers";
import { readAdminToken } from "@/lib/adminSession";

const msg = (error) => {
  const d = error?.response?.data?.detail;
  if (error?.response?.status === 401) return "Admin token rejected.";
  return Array.isArray(d) ? d.join(" ") : typeof d === "string" ? d : "Request failed.";
};

const statusLabel = (s) => (s === "inactive" ? "paused" : s);
const packageLabel = (p) => (p === "pair" ? "Pair" : p === "set_of_4" ? "Set of 4" : p || "");

// Columns the operator can sort by. Each one returns a comparable value for an offer.
const SORTS = {
  shop: (o) => `${o.shop} ${o.city}`.toLowerCase(),
  size: (o) => (o.tire_sizes || []).join(", "),
  package: (o) => o.package_type || "",
  brand: (o) => (o.brand || "").toLowerCase(),
  condition: (o) => o.condition || "",
  price: (o) => o.price_all_in_cents,
  status: (o) => statusLabel(o.status),
  photos: (o) => o.photos?.count ?? 0,
  changed: (o) => o.updated_at || "",
};

const matchesStatus = (o, f) => {
  if (!f) return true;
  if (f === "nophoto") return (o.photos?.count ?? 0) === 0;
  if (f === "stale") return o.status === "active" && o.is_fresh === false;
  return o.status === f;
};

const matchesQuery = (o, q) => {
  const needle = q.trim().toLowerCase();
  if (!needle) return true;
  return [o.shop, o.city, o.brand, o.package_type, packageLabel(o.package_type), (o.tire_sizes || []).join(" "), o.condition]
    .join(" ").toLowerCase().includes(needle);
};

// The counts the operator checks first. "No photo yet" is the one that costs a driver's trust.
export const summarise = (offers) => ({
  live: offers.filter((o) => o.status === "active").length,
  draft: offers.filter((o) => o.status === "draft").length,
  paused: offers.filter((o) => o.status === "inactive").length,
  noPhoto: offers.filter((o) => (o.photos?.count ?? 0) === 0).length,
});

// Admin offers: compact, action-ready catalogue. Quick Publish / Confirm / Pause live right on each row,
// grouped view stops repeating the shop name on every row, and photos/diagnostics open under one row at a time.
export default function AdminOffersPage() {
  const [token] = useState(readAdminToken);
  const [csv, setCsv] = useState("");
  const [report, setReport] = useState(null);
  const [offers, setOffers] = useState([]);
  const [loaded, setLoaded] = useState(false);
  const [filter, setFilter] = useState("");
  const [shopFilter, setShopFilter] = useState("");
  const [query, setQuery] = useState("");
  const [grouped, setGrouped] = useState(true);
  const [shopOrder, setShopOrder] = useState("attention");
  const [collapsed, setCollapsed] = useState(() => new Set());
  const [sort, setSort] = useState({ key: "changed", dir: "desc" });
  const [open, setOpen] = useState(null);
  const [importOpen, setImportOpen] = useState(false);
  const [notice, setNotice] = useState("");
  const [statusNotice, setStatusNotice] = useState("");
  const [busyId, setBusyId] = useState("");

  const run = async (fn, id = "") => {
    setNotice("");
    setStatusNotice("");
    setBusyId(id);
    try {
      await fn();
    } catch (e) {
      setNotice(msg(e));
    } finally {
      setBusyId("");
    }
  };

  // Always the full catalogue: the summary counts must not change when a filter does.
  const loadOffers = useCallback(async () => {
    try {
      setOffers(await adminListOffers(token));
      setNotice("");
    } catch (e) {
      setNotice(msg(e));
    }
    setLoaded(true);
  }, [token]);

  useEffect(() => {
    if (token) loadOffers();
    else setLoaded(true);
  }, [token, loadOffers]);

  const onFile = async (event) => {
    const file = event.target.files?.[0];
    setReport(null);
    setCsv(file ? await file.text() : "");
  };

  const submit = (confirm) => run(async () => {
    setReport(await adminImportCsv(token, csv, confirm));
    if (confirm) await loadOffers();
  });

  const act = (fn, id, successMessage = "") => run(async () => {
    await fn(token, id);
    await loadOffers();
    if (successMessage) setStatusNotice(successMessage);
  }, id);

  const counts = useMemo(() => summarise(offers), [offers]);
  const staleCount = useMemo(
    () => offers.filter((o) => o.status === "active" && o.is_fresh === false).length,
    [offers]
  );
  // The actionable subset, separate from the summary totals: the three things a person should do
  // today, in one strip, instead of a stale button sitting alone next to the heading.
  const attentionItems = [
    {
      key: "stale",
      value: staleCount,
      label: staleCount === 1 ? "active price needs its weekly confirm" : "active prices need their weekly confirm",
      tone: "attention",
      onSelect: () => setFilter((current) => (current === "stale" ? "" : "stale")),
      selected: filter === "stale",
      testId: "admin-count-stale",
    },
    {
      key: "nophoto",
      value: counts.noPhoto,
      label: counts.noPhoto === 1 ? "offer has no photo" : "offers have no photo",
      tone: "danger",
      onSelect: () => setFilter((current) => (current === "nophoto" ? "" : "nophoto")),
      selected: filter === "nophoto",
      testId: "admin-attention-nophoto",
    },
    {
      key: "draft",
      value: counts.draft,
      label: counts.draft === 1 ? "draft price to publish" : "draft prices to publish",
      tone: "attention",
      onSelect: () => setFilter((current) => (current === "draft" ? "" : "draft")),
      selected: filter === "draft",
      testId: "admin-attention-draft",
    },
  ];
  const shops = useMemo(() => [...new Set(offers.map((o) => o.shop))].sort(), [offers]);
  const shopCounts = useMemo(() => {
    const m = {};
    offers.forEach((o) => { m[o.shop] = (m[o.shop] || 0) + 1; });
    return m;
  }, [offers]);

  const rows = useMemo(() => {
    const key = SORTS[sort.key];
    const list = offers.filter(
      (o) => matchesStatus(o, filter) && (!shopFilter || o.shop === shopFilter) && matchesQuery(o, query)
    );
    const sign = sort.dir === "asc" ? 1 : -1;
    return [...list].sort((a, b) => (key(a) < key(b) ? -sign : key(a) > key(b) ? sign : 0));
  }, [offers, filter, shopFilter, query, sort]);

  // One block per shop, in the order the operator picked.
  const groups = useMemo(() => {
    const byShop = new Map();
    rows.forEach((o) => {
      if (!byShop.has(o.shop)) byShop.set(o.shop, []);
      byShop.get(o.shop).push(o);
    });
    const list = [...byShop.entries()].map(([shop, shown]) => {
      const all = offers.filter((o) => o.shop === shop);
      const stale = all.filter((o) => o.status === "active" && o.is_fresh === false).length;
      return {
        shop,
        shopId: shown[0]?.shop_id || "",
        city: shown[0]?.city,
        shown,
        summary: summarise(all),
        stale,
        total: all.length,
      };
    });
    const attention = (g) => g.summary.draft + g.summary.noPhoto + g.stale;
    const order = {
      name: (a, b) => a.shop.localeCompare(b.shop),
      attention: (a, b) => attention(b) - attention(a) || a.shop.localeCompare(b.shop),
      offers: (a, b) => b.total - a.total || a.shop.localeCompare(b.shop),
    }[shopOrder];
    return list.sort(order);
  }, [rows, offers, shopOrder]);

  const toggleShop = (shop) =>
    setCollapsed((c) => {
      const n = new Set(c);
      if (n.has(shop)) n.delete(shop);
      else n.add(shop);
      return n;
    });

  const filtering = Boolean(filter || shopFilter || query);
  const clearFilters = () => { setFilter(""); setShopFilter(""); setQuery(""); };

  const sortBy = (k) =>
    setSort((s) => (s.key === k ? { key: k, dir: s.dir === "asc" ? "desc" : "asc" } : { key: k, dir: "asc" }));

  const heading = (k, label, extra = "") => (
    <th
      scope="col"
      className={`py-2 pr-3 font-semibold ${extra}`}
      aria-sort={sort.key === k ? (sort.dir === "asc" ? "ascending" : "descending") : "none"}
    >
      <button type="button" className="t4t-focus text-left" onClick={() => sortBy(k)} data-testid={`admin-sort-${k}`}>
        {label}{sort.key === k ? (sort.dir === "asc" ? " ▲" : " ▼") : ""}
      </button>
    </th>
  );

  const input = "t4t-focus min-h-10 rounded-lg border bg-background px-3 text-sm";

  const stat = (label, value, testid, key) => (
    <button
      type="button"
      className={`t4t-focus rounded-xl border px-3 py-2 text-left transition-colors ${
        filter === key ? "border-foreground bg-secondary" : "bg-card hover:bg-secondary/50"
      }`}
      aria-pressed={filter === key}
      onClick={() => setFilter(filter === key ? "" : key)}
      data-testid={testid}
    >
      <p className={`t4t-price text-xl font-bold ${value === 0 ? "text-muted-foreground" : ""}`}>{value}</p>
      <p className="text-xs text-muted-foreground">{label}</p>
    </button>
  );

  const badge = (text, tone = "") => (
    <span className={`rounded-full border px-2 py-0.5 text-[11px] font-medium ${tone || "text-muted-foreground"}`}>{text}</span>
  );

  return (
    <main className="mx-auto max-w-6xl px-4 py-6" data-testid="admin-offers">
      <meta name="robots" content="noindex" />
      <AdminNav />
      <div className="flex flex-wrap items-end justify-between gap-2">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Offers admin</h1>
          <p className="mt-0.5 text-sm text-muted-foreground">
            Publish drafts, confirm verbal price checks, or pause sold sets. CSV imports stay draft until published.
          </p>
        </div>
      </div>

      <AttentionStrip
        title="Needs attention"
        items={attentionItems}
        testId="admin-offers-attention-strip"
      />

      {notice && <p className="mt-3 text-sm font-medium text-destructive" role="alert">{notice}</p>}
      {statusNotice && (
        <p
          className="mt-3 rounded-lg border border-emerald-300 bg-emerald-50 px-3 py-2 text-sm font-medium text-emerald-900"
          role="status"
          data-testid="admin-offers-status"
        >
          {statusNotice}
        </p>
      )}

      <div className="mt-4 grid grid-cols-2 gap-2 sm:grid-cols-4" data-testid="admin-offer-summary">
        {stat("Live", counts.live, "admin-count-live", "active")}
        {stat("Draft", counts.draft, "admin-count-draft", "draft")}
        {stat("Paused", counts.paused, "admin-count-paused", "inactive")}
        {stat("No photo yet", counts.noPhoto, "admin-count-nophoto", "nophoto")}
      </div>

      <details
        className="mt-3 rounded-xl border bg-card px-4 py-3"
        open={importOpen}
        onToggle={(e) => setImportOpen(e.currentTarget.open)}
        data-testid="admin-import-panel"
      >
        <summary className="t4t-focus cursor-pointer text-sm font-bold">Import offers from a CSV</summary>
        <input type="file" accept=".csv,text/csv" onChange={onFile} className="mt-3 block w-full text-sm" data-testid="admin-csv-file" />
        <div className="mt-3 flex flex-col gap-2 sm:flex-row">
          <button
            type="button"
            className="t4t-btn-secondary t4t-focus"
            disabled={!csv || !token}
            onClick={() => submit(false)}
            data-testid="admin-preview"
          >
            Check rows (saves nothing)
          </button>
          <button
            type="button"
            className="t4t-btn-primary t4t-focus"
            disabled={!report || report.confirmed || report.valid_count === 0}
            onClick={() => submit(true)}
            data-testid="admin-save-drafts"
          >
            Save {report ? report.valid_count : 0} valid rows as drafts
          </button>
        </div>
        {report && (
          <div className="mt-4" data-testid="admin-report">
            <p className="text-sm font-semibold" data-testid="admin-report-summary">
              {report.valid_count} valid, {report.invalid_count} invalid
              {report.confirmed ? `, ${report.created_drafts} saved as drafts (none published)` : " (nothing saved yet)"}
            </p>
            <div className="mt-2 overflow-x-auto">
              <table className="w-full min-w-[640px] text-left text-sm">
                <thead>
                  <tr className="border-b">
                    {["Row", "Shop", "Size", "Package", "Status", "Error", "Saved as draft"].map((h) => (
                      <th key={h} className="py-1 pr-3">{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {report.rows.map((r) => (
                    <tr key={r.row} className={`border-b align-top ${r.valid ? "" : "bg-red-50"}`} data-testid="admin-report-row">
                      <td className="py-1 pr-3">{r.row}</td>
                      <td className="pr-3">{r.shop_name || r.shop_slug || "—"}</td>
                      <td className="pr-3">{r.tire_size || "—"}</td>
                      <td className="pr-3">{r.package_type || "—"}</td>
                      <td className="pr-3 font-semibold">{r.status}</td>
                      <td className="pr-3">{r.errors.join(" ") || "—"}</td>
                      <td className="pr-3">{r.saved_as_draft ? "Yes" : "No"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </details>

      <section className="mt-4" aria-label="Offers">
        <div className="flex flex-col gap-2 lg:flex-row lg:items-center">
          <input
            type="search"
            className={`${input} lg:w-72`}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search shop, city, brand or size"
            aria-label="Search offers"
            data-testid="admin-search"
          />
          <select
            className={input}
            value={shopFilter}
            onChange={(e) => setShopFilter(e.target.value)}
            aria-label="Filter by shop"
            data-testid="admin-shop-filter"
          >
            <option value="">All shops ({shops.length})</option>
            {shops.map((s) => <option key={s} value={s}>{s} ({shopCounts[s]})</option>)}
          </select>
          <div className="flex gap-2">
            <div className="inline-flex overflow-hidden rounded-lg border" role="group" aria-label="Layout">
              <button
                type="button"
                className={`t4t-focus min-h-10 px-3 text-xs font-medium sm:text-sm ${grouped ? "bg-foreground text-background" : ""}`}
                aria-pressed={grouped}
                onClick={() => setGrouped(true)}
                data-testid="admin-view-grouped"
              >
                By shop
              </button>
              <button
                type="button"
                className={`t4t-focus min-h-10 px-3 text-xs font-medium sm:text-sm ${!grouped ? "bg-foreground text-background" : ""}`}
                aria-pressed={!grouped}
                onClick={() => setGrouped(false)}
                data-testid="admin-view-flat"
              >
                All offers
              </button>
            </div>
            <button
              type="button"
              className="t4t-focus min-h-10 rounded-lg border px-3 text-xs font-medium hover:border-foreground sm:text-sm"
              disabled={!token}
              onClick={loadOffers}
              data-testid="admin-refresh"
            >
              Refresh
            </button>
          </div>
        </div>

        <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-2 text-xs sm:text-sm">
          {grouped && (
            <>
              <label className="flex items-center gap-2">
                <span className="text-muted-foreground">Order shops by</span>
                <select
                  className="t4t-focus min-h-8 rounded-lg border bg-background px-2 text-xs sm:text-sm"
                  value={shopOrder}
                  onChange={(e) => setShopOrder(e.target.value)}
                  data-testid="admin-shop-order"
                >
                  <option value="attention">Needs attention first</option>
                  <option value="name">Name A to Z</option>
                  <option value="offers">Most offers</option>
                </select>
              </label>
              <button type="button" className="t4t-focus underline" onClick={() => setCollapsed(new Set())} data-testid="admin-expand-all">
                Expand all
              </button>
              <button
                type="button"
                className="t4t-focus underline"
                onClick={() => setCollapsed(new Set(groups.map((g) => g.shop)))}
                data-testid="admin-collapse-all"
              >
                Collapse all
              </button>
            </>
          )}
          {filtering && (
            <button type="button" className="t4t-focus font-medium underline" onClick={clearFilters} data-testid="admin-clear-filters">
              Clear filters
            </button>
          )}
          <p className="text-muted-foreground sm:ml-auto" data-testid="admin-offer-count">
            {rows.length} of {offers.length} offers
          </p>
          <p className="sr-only" aria-live="polite">{groups.length} shops shown</p>
        </div>

        {loaded && offers.length === 0 && !notice && (
          <p className="mt-4 text-sm text-muted-foreground" data-testid="admin-offers-empty">
            No offers yet. Import a CSV to create drafts.
          </p>
        )}

        {offers.length > 0 && (
          <div className="mt-3 overflow-x-auto rounded-xl border bg-card">
            <table className="w-full min-w-[600px] text-left text-xs sm:text-sm" data-testid="admin-offer-table">
              <thead className="border-b bg-secondary/40 text-xs">
                <tr>
                  {heading("shop", grouped ? "Offer" : "Shop", "pl-3")}
                  {heading("size", "Size")}
                  {heading("package", "Package", "hidden md:table-cell")}
                  {heading("brand", "Brand", "hidden md:table-cell")}
                  {heading("condition", "Cond.", "hidden lg:table-cell")}
                  {heading("price", "All-in")}
                  {heading("status", "Status")}
                  {heading("photos", "Photos", "hidden sm:table-cell")}
                  {heading("changed", "Changed", "hidden lg:table-cell")}
                  <th scope="col" className="py-2 pr-3 text-right font-semibold">Quick</th>
                </tr>
              </thead>
              <tbody>
                {(grouped ? groups : [{ shop: null, shown: rows }]).map((g) => (
                  <Fragment key={g.shop ?? "all"}>
                    {g.shop !== null && (
                      <tr className="border-b bg-secondary/60" data-testid="admin-shop-group">
                        <td colSpan={10} className="px-3 py-2">
                          <div className="flex flex-wrap items-center gap-2">
                            <button
                              type="button"
                              className="t4t-focus flex items-center gap-2 text-left font-bold"
                              aria-expanded={!collapsed.has(g.shop)}
                              onClick={() => toggleShop(g.shop)}
                              data-testid="admin-shop-toggle"
                            >
                              <span aria-hidden="true">{collapsed.has(g.shop) ? "▶" : "▼"}</span>
                              {g.shop}
                            </button>
                            <span className="text-xs text-muted-foreground">{g.city}</span>
                            {badge(`${g.summary.live} live`, g.summary.live ? "text-emerald-700" : "")}
                            {g.summary.draft > 0 && badge(`${g.summary.draft} draft`, "text-amber-700")}
                            {g.stale > 0 && badge(`${g.stale} unconfirmed`, "border-amber-300 bg-amber-50 text-amber-900")}
                            {g.summary.paused > 0 && badge(`${g.summary.paused} paused`)}
                            {g.summary.noPhoto > 0 && badge(`${g.summary.noPhoto} no photo`, "text-destructive")}
                            <span className="flex items-center gap-3 text-xs text-muted-foreground sm:ml-auto">
                              <span>
                                {g.shown.length === g.total ? `${g.total} offers` : `${g.shown.length} of ${g.total} shown`}
                              </span>
                              {g.shopId && (
                                <Link to={`/admin/shops?shop=${g.shopId}`} className="font-medium text-foreground underline">
                                  Open shop
                                </Link>
                              )}
                            </span>
                          </div>
                        </td>
                      </tr>
                    )}
                    {!(g.shop !== null && collapsed.has(g.shop)) && g.shown.map((o) => {
                      const isOpen = open === o.id;
                      const photoCount = o.photos?.count ?? 0;
                      const needsConfirm = o.status === "active" && o.is_fresh === false;
                      const offerLabel = `${o.brand} ${(o.tire_sizes || []).join(", ")}`.trim();
                      return (
                        <Fragment key={o.id}>
                          <tr
                            className={`border-b align-middle ${
                              isOpen
                                ? "bg-secondary/30"
                                : o.status === "draft"
                                  ? "bg-amber-50/35 hover:bg-amber-50/60"
                                  : "hover:bg-muted/20"
                            }`}
                            data-testid="admin-offer"
                          >
                            <td className="py-1.5 pl-3 pr-3">
                              <button
                                type="button"
                                className="t4t-focus text-left font-semibold hover:underline"
                                aria-expanded={isOpen}
                                onClick={() => setOpen(isOpen ? null : o.id)}
                                data-testid="admin-offer-toggle"
                              >
                                {grouped ? `${o.brand} · ${packageLabel(o.package_type)}` : o.shop}
                              </button>
                              {!grouped && <span className="block text-[11px] text-muted-foreground">{o.city}</span>}
                            </td>
                            <td className="py-1.5 pr-3 font-medium tabular-nums">{o.tire_sizes.join(", ")}</td>
                            <td className="hidden py-1.5 pr-3 md:table-cell">{packageLabel(o.package_type)}</td>
                            <td className="hidden py-1.5 pr-3 md:table-cell">{o.brand}</td>
                            <td className="hidden py-1.5 pr-3 lg:table-cell">{o.condition}</td>
                            <td className="t4t-price py-1.5 pr-3 font-semibold">{formatPrice(o.price_all_in_cents)}</td>
                            <td className="py-1.5 pr-3" data-testid="admin-offer-status">
                              <div className="flex flex-wrap items-center gap-1.5">
                                <StatusPill status={o.status} label={statusLabel(o.status)} />
                                {needsConfirm && (
                                  <StatusPill status="stale" label="stale" testId="admin-offer-stale-pill" />
                                )}
                                {photoCount === 0 && (
                                  <span className="inline-flex rounded bg-destructive/10 px-1.5 py-0.5 text-[10px] font-semibold text-destructive sm:hidden">
                                    no photo
                                  </span>
                                )}
                              </div>
                            </td>
                            <td className={`hidden py-1.5 pr-3 sm:table-cell ${photoCount === 0 ? "font-semibold text-destructive" : ""}`}>
                              {photoCount === 0 ? "None" : photoCount}
                            </td>
                            <td className="hidden py-1.5 pr-3 text-muted-foreground lg:table-cell">{o.updated_at || "—"}</td>
                            <td className="whitespace-nowrap py-1.5 pr-3 text-right">
                              <div className="inline-flex items-center gap-1.5">
                                {needsConfirm && typeof adminConfirmOffer === "function" && (
                                  <button
                                    type="button"
                                    disabled={busyId === o.id}
                                    onClick={() => act(adminConfirmOffer, o.id, `Confirmed ${offerLabel} for this week.`)}
                                    className="t4t-focus rounded-md border border-emerald-400/60 bg-emerald-50 px-2 py-0.5 text-[11px] font-semibold text-emerald-900 disabled:opacity-50"
                                  >
                                    Confirm
                                  </button>
                                )}
                                {o.status !== "active" ? (
                                  <button
                                    type="button"
                                    disabled={busyId === o.id}
                                    onClick={() => act(adminPublishOffer, o.id, `Published ${offerLabel}.`)}
                                    className="t4t-focus rounded-md border px-2 py-0.5 text-[11px] font-medium hover:border-foreground disabled:opacity-50"
                                  >
                                    Publish
                                  </button>
                                ) : (
                                  <button
                                    type="button"
                                    disabled={busyId === o.id}
                                    onClick={() => act(adminPauseOffer, o.id, `Paused ${offerLabel}.`)}
                                    className="t4t-focus rounded-md border px-2 py-0.5 text-[11px] text-muted-foreground hover:border-foreground hover:text-foreground disabled:opacity-50"
                                  >
                                    Pause
                                  </button>
                                )}
                              </div>
                            </td>
                          </tr>
                          {isOpen && (
                            <tr className="border-b bg-secondary/30" data-testid="admin-offer-detail">
                              <td colSpan={10} className="px-3 py-3">
                                <p className="text-sm text-muted-foreground">
                                  {o.shop} · {o.city} — {packageLabel(o.package_type)} {o.tire_sizes.join(", ")} {o.brand}{" "}
                                  {formatPrice(o.price_all_in_cents)}, {o.condition}, {o.brand_tier} · valid until {o.valid_until}
                                </p>
                                {o.why_not_public.length > 0 ? (
                                  <p className="mt-1 text-sm" data-testid="admin-why-not-public">
                                    Not public: {o.why_not_public.join(" ")}
                                  </p>
                                ) : (
                                  <p className="mt-1 text-sm text-emerald-700">Visible to drivers.</p>
                                )}
                                <OfferPhotoPanel token={token} offerId={o.id} />
                                <div className="mt-2 flex flex-wrap gap-2">
                                  {o.status !== "active" && (
                                    <button
                                      type="button"
                                      className="t4t-btn-primary t4t-focus min-h-10 px-4"
                                      onClick={() => act(adminPublishOffer, o.id, `Published ${offerLabel}.`)}
                                      data-testid="admin-publish"
                                    >
                                      Publish
                                    </button>
                                  )}
                                  {o.status === "active" && typeof adminConfirmOffer === "function" && (
                                    <button
                                      type="button"
                                      className="t4t-btn-primary t4t-focus min-h-10 px-4"
                                      onClick={() => act(adminConfirmOffer, o.id, `Confirmed ${offerLabel} for this week.`)}
                                      data-testid="admin-confirm"
                                    >
                                      Confirm for this week
                                    </button>
                                  )}
                                  {o.status === "active" && (
                                    <button
                                      type="button"
                                      className="t4t-btn-secondary t4t-focus min-h-10 px-4"
                                      onClick={() => act(adminPauseOffer, o.id, `Paused ${offerLabel}.`)}
                                      data-testid="admin-pause"
                                    >
                                      Pause
                                    </button>
                                  )}
                                </div>
                              </td>
                            </tr>
                          )}
                        </Fragment>
                      );
                    })}
                  </Fragment>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </main>
  );
}
