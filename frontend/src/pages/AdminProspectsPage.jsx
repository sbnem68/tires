import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import AdminNav from "@/components/admin/AdminNav";
import OutreachSuppressionPanel from "@/components/admin/OutreachSuppressionPanel";
import { acceptedByProvider, declineSentNotice, welcomeSentNotice } from "@/lib/mailNotice";
import {
  adminApproveShopApplication,
  adminConvertProspect,
  adminDeclineShopApplication,
  adminGetProspectPitchKit,
  adminImportProspects,
  adminListProspects,
  adminListShopApplications,
  adminSendProspectPitch,
  adminUpdateProspect,
} from "@/lib/prospectsApi";
import { readAdminToken } from "@/lib/adminSession";
import { adminSendWelcome } from "@/lib/shopsApi";

const msg = (error) => {
  const detail = error?.response?.data?.detail;
  if (error?.response?.status === 401) return "Admin token rejected.";
  return Array.isArray(detail) ? detail.join(" ") : typeof detail === "string" ? detail : "Request failed.";
};

// One label the operator can act on, never a fake score. The order is the call order.
const PRIORITY = {
  demand_needs_shops: { label: "Drivers waiting, no shops yet", tone: "border-destructive/40 bg-destructive/5" },
  in_progress: { label: "Shops and drivers", tone: "border-amber-500/40 bg-amber-500/5" },
  shops_need_calls: { label: "Shops to call", tone: "border-sky-500/40 bg-sky-500/5" },
  ready: { label: "Shop signed", tone: "border-emerald-500/40 bg-emerald-500/5" },
  not_started: { label: "Not started", tone: "border-muted" },
};

const STATUSES = ["", "not_contacted", "contacted", "interested", "declined", "converted"];
const STATUS_LABEL = {
  not_contacted: "Not called",
  contacted: "Called",
  interested: "Interested",
  declined: "Declined",
  converted: "Signed",
};

const input = "t4t-focus min-h-10 w-full rounded-lg border bg-background px-3 text-sm";
const PAGE = 25;

// Shop onboarding: inbound /for-shops requests sit first, CSV import is tucked cleanly into a collapsible
// drawer, the 38-city priority table stays compact & scrollable with 1-click city filtering, and the
// call list paginates 25 rows at a time instead of stretching 200+ rows down the screen.
export default function AdminProspectsPage() {
  const [params] = useSearchParams();
  const [token] = useState(readAdminToken);
  const [csv, setCsv] = useState("");
  const [fileName, setFileName] = useState("");
  const [report, setReport] = useState(null);
  const [cities, setCities] = useState([]);
  const [prospects, setProspects] = useState([]);
  const [applications, setApplications] = useState([]);
  const [city, setCity] = useState(() => params.get("city") || "");
  const [status, setStatus] = useState("");
  const [search, setSearch] = useState("");
  const [serverSearch, setServerSearch] = useState("");
  const [offset, setOffset] = useState(0);
  const [total, setTotal] = useState(null);
  const requestId = useRef(0);
  useEffect(() => {
    const timer = setTimeout(() => { setOffset(0); setServerSearch(search.trim()); }, 250);
    return () => clearTimeout(timer);
  }, [search]);
  const [limit, setLimit] = useState(PAGE);
  const [showEmpty, setShowEmpty] = useState(false);
  const [notice, setNotice] = useState("");
  const [approvedShopId, setApprovedShopId] = useState("");
  const [convertedShop, setConvertedShop] = useState(null);
  const [signDetailsFor, setSignDetailsFor] = useState(null);
  const [signDraft, setSignDraft] = useState({ counter_contact_name: "", email: "", installs_per_day: "" });
  const [sendLinkBusy, setSendLinkBusy] = useState(false);
  const [sendLinkNotice, setSendLinkNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [pitchKit, setPitchKit] = useState(null);
  const [pitchBusy, setPitchBusy] = useState(false);
  const [pitchNotice, setPitchNotice] = useState("");

  const copyText = async (label, value) => {
    try {
      await navigator.clipboard.writeText(value);
      setPitchNotice(`Copied ${label}.`);
    } catch {
      setPitchNotice(`Could not copy ${label} automatically — select and copy it below.`);
    }
  };

  const openPitch = async (row) => {
    if (typeof adminGetProspectPitchKit !== "function") return;
    setPitchBusy(true);
    setPitchNotice("");
    try {
      const data = await adminGetProspectPitchKit(token, row.id, 30);
      setPitchKit(data);
    } catch (error) {
      setNotice(msg(error));
    } finally {
      setPitchBusy(false);
    }
  };

  const sendPitch = async (prospectId) => {
    if (typeof adminSendProspectPitch !== "function") return;
    setPitchBusy(true);
    setPitchNotice("");
    try {
      const res = await adminSendProspectPitch(token, prospectId, 30);
      setPitchNotice(
        res.status === "sent"
          ? `Sent teaser email to ${res.to}.`
          : res.status === "suppressed"
            ? "This address is on the do-not-contact list. No pitch was sent."
            : res.status === "held"
            ? `Saved email for ${res.to} (SMTP not configured yet).`
            : `Email delivery status: ${res.status}.`
      );
      await load();
    } catch (error) {
      setPitchNotice(msg(error));
    } finally {
      setPitchBusy(false);
    }
  };

  const load = useCallback(async () => {
    if (!token) return;
    const id = ++requestId.current;
    setBusy(true);
    setNotice("");
    try {
      const [data, appData] = await Promise.all([
        adminListProspects(token, { city, status, search: serverSearch, offset }),
        typeof adminListShopApplications === "function"
          ? adminListShopApplications(token).catch(() => ({ applications: [] }))
          : Promise.resolve({ applications: [] }),
      ]);
      if (id !== requestId.current) return;
      setCities(data.cities || []);
      setProspects(data.prospects || []);
      setTotal(data.total ?? (data.prospects || []).length);
      setApplications(appData.applications || []);
    } catch (error) {
      if (id !== requestId.current) return;
      setNotice(msg(error));
      setCities([]);
      setProspects([]);
    } finally {
      if (id === requestId.current) setBusy(false);
    }
  }, [token, city, status, serverSearch, offset]);

  useEffect(() => {
    if (token) load();
    return () => { requestId.current += 1; };
  }, [load, token]);

  useEffect(() => setLimit(PAGE), [city, status, search]);

  const approveApp = async (app) => {
    if (typeof adminApproveShopApplication !== "function") return;
    setBusy(true);
    setNotice("");
    try {
      const res = await adminApproveShopApplication(token, app.id, {});
      await load();
      setApprovedShopId(res.shop?.id || "");
      const mail = res.welcome_email || {};
      const accepted = mail.ok && acceptedByProvider(mail.transport);
      if (mail.status === "queued") {
        setNotice(`Approved ${res.shop?.name}. The onboarding email is queued; delivery is not confirmed. Automatic retries require the outbox scheduler. Share the link securely if the shop needs it now.`);
      } else {
        setNotice(accepted
          ? `Approved ${res.shop?.name}. The mail provider accepted the onboarding email; delivery to the inbox is not confirmed.`
          : `Approved ${res.shop?.name}, but the onboarding email was not accepted by a mail provider. Open Shops to check the address and resend the link.`);
      }
    } catch (error) {
      setNotice(msg(error));
    } finally {
      setBusy(false);
    }
  };

  const declineApp = async (app) => {
    if (typeof adminDeclineShopApplication !== "function") return;
    setBusy(true);
    setNotice("");
    try {
      const res = await adminDeclineShopApplication(token, app.id, {});
      await load();
      // The decline is what the operator decided; the email is a separate fact. Say both, so nobody
      // assumes the shop has been told when the note is only queued or did not send at all.
      const mail = res?.declined_email;
      setNotice(mail
        ? `Declined ${app.business_name}. ${declineSentNotice(mail, app.email)}`
        : `Declined ${app.business_name}.`);
    } catch (error) {
      setNotice(msg(error));
    } finally {
      setBusy(false);
    }
  };

  const onFile = async (event) => {
    const file = event.target.files?.[0];
    setReport(null);
    setFileName(file ? file.name : "");
    setCsv(file ? await file.text() : "");
  };

  const submit = async (confirm) => {
    if (!token) {
      setNotice("Enter the admin token first.");
      return;
    }
    setBusy(true);
    setNotice("");
    try {
      const data = await adminImportProspects(token, csv, confirm);
      setReport(data);
      if (confirm) await load();
    } catch (error) {
      setNotice(msg(error));
    } finally {
      setBusy(false);
    }
  };

  const rows = showEmpty ? cities : cities.filter((row) => row.prospects > 0 || row.drivers_waiting > 0);

  // The server has already searched every prospect, including the parts this page never renders in
  // full. Filtering again here silently hid real matches - a term the server found in a note or a
  // phone number with a trailing space came back as "no prospects" while the count said otherwise.
  const filteredProspects = prospects;

  const visibleProspects = filteredProspects.slice(0, limit);
  const remainingProspects = filteredProspects.length - visibleProspects.length;

  const record = async (row, contact_status) => {
    setBusy(true);
    setNotice("");
    try {
      await adminUpdateProspect(token, row.id, { contact_status });
      await load();
    } catch (error) {
      setNotice(msg(error));
    } finally {
      setBusy(false);
    }
  };

  const signShop = async (row, body = null) => {
    setBusy(true);
    setNotice("");
    setSendLinkNotice("");
    try {
      const res = body
        ? await adminConvertProspect(token, row.id, body)
        : await adminConvertProspect(token, row.id);
      setConvertedShop(res?.shop || null);
      setSignDetailsFor(null);
      await load();
    } catch (error) {
      setNotice(msg(error));
    } finally {
      setBusy(false);
    }
  };

  const openSignDetails = (row) => {
    setSignDetailsFor(row);
    setSignDraft({
      counter_contact_name: "",
      email: row.email || "",
      installs_per_day: "",
    });
  };

  const sendConvertedWelcome = async () => {
    if (!convertedShop?.id || typeof adminSendWelcome !== "function") return;
    setSendLinkBusy(true);
    setSendLinkNotice("");
    try {
      const sent = await adminSendWelcome(token, convertedShop.id);
      setConvertedShop((current) =>
        current ? { ...current, intake_url: sent?.intake_url || current.intake_url, sent_to: sent?.to } : current
      );
      setSendLinkNotice(welcomeSentNotice(sent, convertedShop.email));
    } catch (error) {
      setSendLinkNotice(msg(error));
    } finally {
      setSendLinkBusy(false);
    }
  };

  const copyConvertedLink = async (url) => {
    if (!url) return;
    try {
      await navigator.clipboard.writeText(url);
      setSendLinkNotice("Copied onboarding link.");
    } catch {
      setSendLinkNotice("Could not copy automatically — select and copy the link above.");
    }
  };

  return (
    <main className="mx-auto max-w-6xl px-4 py-6" data-testid="admin-prospects">
      <meta name="robots" content="noindex" />
      <AdminNav />
      <h1 className="text-2xl font-bold tracking-tight">Shop and seller onboarding</h1>
      <p className="mt-0.5 max-w-3xl text-sm text-muted-foreground">
        Review inbound shop requests, call cities where drivers are waiting first, and mark shops signed to hand them their link.
      </p>

      <OutreachSuppressionPanel token={token} />

      {notice && (
        <p className="mt-3 rounded-lg border bg-muted/40 px-3 py-2 text-sm font-medium text-destructive" role="alert" data-testid="admin-prospects-error">
          {notice}
        </p>
      )}

      {notice?.startsWith("Approved ") && approvedShopId && (
        <Link className="mt-2 inline-block text-sm font-medium underline" to={`/admin/shops?shop=${approvedShopId}`}>
          Open the approved shop to check or resend its link
        </Link>
      )}

      {convertedShop && (
        <div
          className="mt-3 rounded-2xl border border-emerald-500/40 bg-emerald-500/5 p-4"
          role="status"
          data-testid="admin-prospect-converted-banner"
        >
          <div className="flex flex-wrap items-start justify-between gap-2">
            <div>
              <p className="text-sm font-bold text-foreground">
                {convertedShop.name} is signed — send the link now while you are on the call
              </p>
              <p className="mt-0.5 text-xs text-muted-foreground">
                Their onboarding link is ready immediately. Sending now uses this exact same URL.
              </p>
            </div>
            <button
              type="button"
              onClick={() => {
                setConvertedShop(null);
                setSendLinkNotice("");
              }}
              className="t4t-focus rounded-lg border px-2.5 py-1 text-xs font-medium"
              data-testid="admin-prospect-converted-dismiss"
            >
              Dismiss
            </button>
          </div>
          {(convertedShop.start_url || convertedShop.intake_url) && (
            <p
              className="mt-2 break-all rounded-lg border bg-background px-3 py-1.5 font-mono text-xs"
              data-testid="admin-prospect-converted-url"
            >
              {convertedShop.start_url || convertedShop.intake_url}
            </p>
          )}
          <div className="mt-3 flex flex-wrap items-center gap-2">
            {convertedShop.email && typeof adminSendWelcome === "function" ? (
              <button
                type="button"
                className="t4t-btn-primary t4t-focus min-h-9 px-3 text-xs"
                disabled={sendLinkBusy}
                onClick={sendConvertedWelcome}
                data-testid="admin-prospect-send-link-now"
              >
                {sendLinkBusy ? "Sending…" : convertedShop.sent_to ? "Resend link" : "Send the link now"}
              </button>
            ) : (
              <span className="text-xs font-medium text-amber-800" data-testid="admin-prospect-no-email-note">
                No email on file yet — add one on the shop page to email it, or copy the link below.
              </span>
            )}
            {(convertedShop.start_url || convertedShop.intake_url) && (
              <button
                type="button"
                className="t4t-btn-secondary t4t-focus min-h-9 px-3 text-xs"
                onClick={() => copyConvertedLink(convertedShop.start_url || convertedShop.intake_url)}
                data-testid="admin-prospect-copy-link"
              >
                Copy link
              </button>
            )}
            <Link
              className="t4t-focus inline-flex min-h-9 items-center rounded-lg border bg-background px-3 text-xs font-medium hover:border-foreground"
              to={`/admin/shops?shop=${convertedShop.id}`}
              data-testid="admin-prospect-converted-open-shop"
            >
              Open shop
            </Link>
          </div>
          {sendLinkNotice && (
            <p className="mt-2 text-xs font-medium text-foreground" role="status" data-testid="admin-prospect-send-link-notice">
              {sendLinkNotice}
            </p>
          )}
        </div>
      )}

      {applications.length > 0 && (
        <section className="mt-4 rounded-2xl border bg-card p-4" data-testid="admin-shop-applications">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="font-bold">
              Inbound shop onboarding requests ({applications.filter((a) => a.status === "pending").length} pending)
            </h2>
            <span className="rounded-full bg-[hsl(var(--t4t-wash-1))] px-2.5 py-0.5 text-xs font-semibold text-[hsl(var(--t4t-cta))]">
              Any city · 1-tap approve
            </span>
          </div>
          <p className="mt-1 text-xs text-muted-foreground">
            Shops that requested an onboarding link from <code>/for-shops</code> — approving a new city automatically creates a hidden planned market so they can start right away.
          </p>
          <div className="mt-3 grid gap-2.5">
            {applications.map((app) => (
              <article key={app.id} className="rounded-xl border p-3 text-sm" data-testid={`admin-shop-app-${app.id}`}>
                <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                  <div className="min-w-0">
                    <p className="font-semibold">
                      {app.business_name}{" "}
                      <span className="font-normal text-muted-foreground">
                        &middot; {[app.city_name, app.region].filter(Boolean).join(", ")}
                        {!app.city_id ? " (new area)" : ""}
                      </span>
                    </p>
                    <p className="mt-0.5 flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-muted-foreground">
                      {app.contact_name && <span>{app.contact_name}</span>}
                      {app.email && (
                        <a href={`mailto:${app.email}`} className="break-all underline underline-offset-2">
                          {app.email}
                        </a>
                      )}
                      {app.phone && (
                        <a href={`tel:${app.phone.replace(/[^+\d]/g, "")}`} className="whitespace-nowrap font-medium text-foreground underline underline-offset-2">
                          {app.phone}
                        </a>
                      )}
                      {app.install_capacity_per_day != null && <span>&middot; {app.install_capacity_per_day}/day</span>}
                      {app.sells_used_tires && <span>&middot; sells used</span>}
                    </p>
                    {app.sample_inventory && (
                      <p className="mt-1.5 rounded-lg bg-muted/50 px-2.5 py-1 text-xs text-foreground">
                        On hand: {app.sample_inventory}
                      </p>
                    )}
                  </div>
                  <div className="grid grid-cols-2 gap-2 sm:flex sm:shrink-0 sm:items-center">
                    {app.status === "pending" ? (
                      <>
                        <button
                          type="button"
                          disabled={busy}
                          onClick={() => approveApp(app)}
                          className="t4t-btn-primary t4t-focus min-h-[40px] px-3 text-xs"
                          data-testid={`admin-shop-app-approve-${app.id}`}
                        >
                          Approve &amp; email link
                        </button>
                        <button
                          type="button"
                          disabled={busy}
                          onClick={() => declineApp(app)}
                          className="t4t-focus min-h-[40px] rounded-xl border px-3 text-xs font-medium text-muted-foreground"
                          data-testid={`admin-shop-app-decline-${app.id}`}
                        >
                          Decline
                        </button>
                      </>
                    ) : (
                      <span className="col-span-2 inline-flex min-h-[30px] items-center justify-center rounded-full border px-3 py-0.5 text-xs font-semibold capitalize text-muted-foreground">
                        {app.status}
                      </span>
                    )}
                  </div>
                </div>
              </article>
            ))}
          </div>
        </section>
      )}

      {/* CSV Import tucked in a clean collapsible so daily callers jump straight to cities & call list */}
      <details className="mt-4 rounded-xl border bg-card px-4 py-3" data-testid="admin-prospects-import">
        <summary className="t4t-focus cursor-pointer text-sm font-bold">1. Import a shop or seller list (CSV)</summary>
        <p className="mt-2 text-xs text-muted-foreground">
          A shop or seller name and city are enough. Unknown cities are rejected with the reason, and existing rows for that city are skipped.
        </p>
        <input
          type="file"
          accept=".csv,text/csv"
          onChange={onFile}
          className="mt-2 block w-full text-sm"
          data-testid="admin-prospects-file"
        />
        {fileName && <p className="mt-1 text-xs text-muted-foreground">{fileName}</p>}
        <div className="mt-3 flex flex-col gap-2 sm:flex-row">
          <button
            type="button"
            className="t4t-btn-secondary t4t-focus"
            disabled={!csv || !token || busy}
            onClick={() => submit(false)}
            data-testid="admin-prospects-preview"
          >
            Check rows (saves nothing)
          </button>
          <button
            type="button"
            className="t4t-btn-primary t4t-focus"
            disabled={!report || report.confirmed || busy || report.valid_count === 0}
            onClick={() => submit(true)}
            data-testid="admin-prospects-save"
          >
            Add {report ? report.valid_count : 0} to the call list
          </button>
        </div>

        {report && (
          <div className="mt-4" data-testid="admin-prospects-report">
            <p className="text-sm">
              <span className="font-semibold">{report.valid_count}</span> ready,{" "}
              <span className="font-semibold">{report.duplicate_count}</span> already on the list,{" "}
              <span className="font-semibold">{report.invalid_count}</span> rejected.
              {report.confirmed && ` Added ${report.created}.`}
            </p>
            <div className="mt-2 max-h-64 overflow-auto rounded-lg border">
              <table className="w-full text-left text-sm">
                <thead className="sticky top-0 bg-muted/60 text-xs uppercase tracking-wide text-muted-foreground">
                  <tr>
                    <th className="p-2">Row</th>
                    <th className="p-2">Shop or seller</th>
                    <th className="p-2">City</th>
                    <th className="p-2">Phone</th>
                    <th className="p-2">Result</th>
                  </tr>
                </thead>
                <tbody>
                  {report.rows
                    .filter((row) => row.errors.length || row.duplicate)
                    .concat(report.rows.filter((row) => !row.errors.length && !row.duplicate).slice(0, 5))
                    .map((row) => (
                      <tr key={row.row} className="border-t" data-testid="admin-prospects-row">
                        <td className="p-2 text-muted-foreground">{row.row}</td>
                        <td className="p-2 font-medium">{row.business_name || "—"}</td>
                        <td className="p-2">{row.city || "—"}</td>
                        <td className="p-2 whitespace-nowrap">{row.phone || "—"}</td>
                        <td className="p-2">
                          {row.errors.length ? (
                            <span className="text-destructive">{row.errors.join(" ")}</span>
                          ) : row.duplicate ? (
                            <span className="text-muted-foreground">Already on the list</span>
                          ) : (
                            <span className="text-emerald-700">Ready</span>
                          )}
                        </td>
                      </tr>
                    ))}
                </tbody>
              </table>
            </div>
            {report.rows.length > 5 && (
              <p className="mt-1 text-xs text-muted-foreground">
                Showing every rejected row and the first five ready rows, not all {report.rows.length}.
              </p>
            )}
          </div>
        )}
      </details>

      {/* Compact capped-height Onboarding Order table — click any city to filter the call list below */}
      <section className="mt-5" data-testid="admin-prospects-order">
        <div className="flex flex-wrap items-end justify-between gap-2">
          <div>
            <h2 className="text-base font-bold">2. Onboarding order ({rows.length} {rows.length === 1 ? "city" : "cities"})</h2>
            <p className="text-xs text-muted-foreground">
              Click any city to focus the call list below. Cities with waiting drivers sort to the top.
            </p>
          </div>
          <label className="flex items-center gap-2 text-xs sm:text-sm">
            <input
              type="checkbox"
              checked={showEmpty}
              onChange={(event) => setShowEmpty(event.target.checked)}
              data-testid="admin-prospects-show-empty"
            />
            Show cities with nothing yet
          </label>
        </div>

        <div className="mt-2 max-h-64 overflow-auto rounded-xl border bg-card">
          <table className="w-full text-left text-xs sm:text-sm">
            <thead className="sticky top-0 z-10 bg-secondary text-[11px] uppercase tracking-wide text-muted-foreground">
              <tr>
                <th className="px-3 py-2">City</th>
                <th className="px-2 py-2">Status</th>
                <th className="px-2 py-2">Shops</th>
                <th className="px-2 py-2">Called</th>
                <th className="px-2 py-2">Interested</th>
                <th className="px-2 py-2">Signed</th>
                <th className="px-2 py-2">Drivers waiting</th>
                <th className="px-3 py-2">Next</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => {
                const priority = PRIORITY[row.priority] || PRIORITY.not_started;
                const activeCity = city === row.city_slug;
                return (
                  <tr
                    key={row.city_slug}
                    className={`border-t ${activeCity ? "bg-secondary/60" : "hover:bg-muted/20"}`}
                    data-testid="admin-prospects-city"
                  >
                    <td className="px-3 py-1.5 font-medium">
                      <button
                        type="button"
                        onClick={() => { setOffset(0); setCity(activeCity ? "" : row.city_slug); }}
                        className="t4t-focus text-left underline decoration-muted-foreground/40 hover:decoration-foreground"
                      >
                        {row.city}
                      </button>
                    </td>
                    <td className="px-2 py-1.5 text-muted-foreground">{row.city_status}</td>
                    <td className="px-2 py-1.5 tabular-nums">{row.prospects}</td>
                    <td className="px-2 py-1.5 tabular-nums">{row.contacted}</td>
                    <td className="px-2 py-1.5 tabular-nums">{row.interested}</td>
                    <td className="px-2 py-1.5 tabular-nums">{row.converted}</td>
                    <td className="px-2 py-1.5 font-semibold tabular-nums">{row.drivers_waiting}</td>
                    <td className="px-3 py-1.5">
                      <span className={`inline-block rounded-md border px-2 py-0.5 text-[11px] font-medium ${priority.tone}`}>
                        {priority.label}
                      </span>
                    </td>
                  </tr>
                );
              })}
              {rows.length === 0 && (
                <tr>
                  <td className="p-3 text-sm text-muted-foreground" colSpan={8}>
                    Nothing imported yet. Import a shop list above, or tick the box to see every city.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>

      {/* Paginated Call List (25/page + live search) */}
      <section className="mt-5" data-testid="admin-prospects-list">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h2 className="text-base font-bold">
            3. The call list ({total ?? filteredProspects.length} matching)
          </h2>
          {(city || status || search) && (
            <button
              type="button"
              onClick={() => { setOffset(0); setCity(""); setStatus(""); setSearch(""); }}
              className="t4t-focus text-xs font-medium underline"
            >
              Clear filters
            </button>
          )}
        </div>
        <div className="mt-2 grid gap-2 sm:grid-cols-3">
          <input
            type="search"
            className={input}
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search shop, phone or notes"
            aria-label="Search prospects"
          />
          <select
            className={input}
            value={city}
            onChange={(event) => { setOffset(0); setCity(event.target.value); }}
            data-testid="admin-prospects-city-filter"
          >
            <option value="">All cities</option>
            {cities.map((row) => (
              <option key={row.city_slug} value={row.city_slug}>
                {row.city}
              </option>
            ))}
          </select>
          <select
            className={input}
            value={status}
            onChange={(event) => { setOffset(0); setStatus(event.target.value); }}
            data-testid="admin-prospects-status-filter"
          >
            {STATUSES.map((value) => (
              <option key={value || "all"} value={value}>
                {value ? STATUS_LABEL[value] : "Any status"}
              </option>
            ))}
          </select>
        </div>

        <div className="mt-2.5 overflow-x-auto rounded-xl border bg-card">
          <table className="w-full text-left text-xs sm:text-sm">
            <thead className="bg-secondary/50 text-[11px] uppercase tracking-wide text-muted-foreground">
              <tr>
                <th className="px-3 py-2">Shop or seller</th>
                <th className="px-2 py-2">City</th>
                <th className="px-2 py-2">Phone</th>
                <th className="px-2 py-2">Website / Facebook</th>
                <th className="px-2 py-2">Status</th>
                <th className="px-2 py-2">Notes</th>
                <th className="px-3 py-2">Action</th>
              </tr>
            </thead>
            <tbody>
              {visibleProspects.map((row) => (
                <tr key={row.id} className="border-t hover:bg-muted/20" data-testid="admin-prospect">
                  <td className="px-3 py-1.5 font-medium">
                    <div className="flex flex-wrap items-center gap-1.5">
                      {row.business_name}
                      {row.social_source && (
                        <span
                          className="rounded-md border px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-muted-foreground"
                          data-testid="admin-prospect-social"
                        >
                          {row.social_source}
                        </span>
                      )}
                    </div>
                    {row.address && <div className="mt-0.5 text-xs font-normal text-muted-foreground">{row.address}</div>}
                  </td>
                  <td className="px-2 py-1.5">{row.city}</td>
                  <td className="px-2 py-1.5 whitespace-nowrap">
                    {row.phone ? <a className="underline" href={`tel:${row.phone.replace(/[^\d+]/g, "")}`}>{row.phone}</a> : "—"}
                    {row.email && (
                      <div className="mt-0.5 text-xs">
                        <a className="underline" href={`mailto:${row.email}`}>{row.email}</a>
                      </div>
                    )}
                  </td>
                  <td className="px-2 py-1.5 max-w-[14rem] truncate">
                    {row.website ? (
                      <a className="underline" href={row.website} target="_blank" rel="noreferrer">
                        {row.website.replace(/^https?:\/\//, "").replace(/\/$/, "")}
                      </a>
                    ) : (
                      "—"
                    )}
                  </td>
                  <td className="px-2 py-1.5">
                    {row.converted_shop_id ? (
                      <span className="font-medium text-emerald-700">Signed</span>
                    ) : (
                      <select
                        className="t4t-focus min-h-8 rounded-md border bg-background px-1.5 text-xs sm:text-sm"
                        value={row.contact_status}
                        disabled={busy}
                        onChange={(event) => record(row, event.target.value)}
                        aria-label={`Call status for ${row.business_name}`}
                        data-testid="admin-prospect-status"
                      >
                        <option value="not_contacted">Not called</option>
                        <option value="contacted">Called</option>
                        <option value="interested">Interested</option>
                        <option value="declined">Declined</option>
                      </select>
                    )}
                  </td>
                  <td className="px-2 py-1.5 text-xs text-muted-foreground">{row.notes || "—"}</td>
                  <td className="px-3 py-1.5">
                    <div className="flex flex-wrap items-center gap-1.5">
                      {!row.converted_shop_id && (
                        <button
                          type="button"
                          className="t4t-focus min-h-8 whitespace-nowrap rounded-lg border px-2 text-xs font-medium hover:border-foreground"
                          disabled={pitchBusy}
                          onClick={() => openPitch(row)}
                          data-testid={`admin-prospect-pitch-${row.id}`}
                        >
                          Pitch
                        </button>
                      )}
                      {row.converted_shop_id ? (
                        <Link
                          className="text-xs font-medium underline"
                          to={`/admin/shops?shop=${row.converted_shop_id}`}
                          data-testid="admin-prospect-open-shop"
                        >
                          Send its link
                        </Link>
                      ) : (
                        <>
                          <button
                            type="button"
                            className="t4t-btn-secondary t4t-focus min-h-8 whitespace-nowrap px-2.5 text-xs"
                            disabled={busy}
                            onClick={() => openSignDetails(row)}
                            data-testid="admin-prospect-sign"
                          >
                            Sign with call details
                          </button>
                        </>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
              {filteredProspects.length === 0 && (
                <tr>
                  <td className="p-3 text-sm text-muted-foreground" colSpan={7}>
                    {token ? "No prospects for this filter." : "Enter the admin token to load the call list."}
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        {signDetailsFor && (
          <form
            className="mt-4 rounded-2xl border border-[hsl(var(--t4t-cta))]/40 bg-[hsl(var(--t4t-wash-1))]/40 p-4"
            data-testid="admin-prospect-sign-form"
            onSubmit={(event) => {
              event.preventDefault();
              signShop(signDetailsFor, {
                ...(signDraft.counter_contact_name.trim()
                  ? { counter_contact_name: signDraft.counter_contact_name.trim() }
                  : {}),
                ...(signDraft.email.trim() ? { email: signDraft.email.trim() } : {}),
                installs_per_day: signDraft.installs_per_day === "" ? 0 : Number(signDraft.installs_per_day),
              });
            }}
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-sm font-bold">
                Sign {signDetailsFor.business_name} after the call
              </h3>
              <button
                type="button"
                onClick={() => setSignDetailsFor(null)}
                className="t4t-focus rounded-lg border bg-card px-2.5 py-1 text-xs"
              >
                Cancel
              </button>
            </div>
            <p className="mt-2 text-xs text-muted-foreground">
              These details move with the shop, so you can send the onboarding link and know who to
              call for weekly price checks. Leave a field blank only when it is not available yet.
            </p>
            <div className="mt-3 grid gap-3 sm:grid-cols-3">
              <label className="block text-xs font-semibold">
                Counter contact
                <input
                  type="text"
                  value={signDraft.counter_contact_name}
                  onChange={(e) => setSignDraft((c) => ({ ...c, counter_contact_name: e.target.value }))}
                  placeholder="Who confirms weekly prices?"
                  className={`${input} mt-1`}
                  data-testid="admin-prospect-sign-contact"
                />
              </label>
              <label className="block text-xs font-semibold">
                Email for private onboarding link
                <input
                  type="email"
                  value={signDraft.email}
                  onChange={(e) => setSignDraft((c) => ({ ...c, email: e.target.value }))}
                  placeholder="counter@shop.ca"
                  className={`${input} mt-1`}
                  data-testid="admin-prospect-sign-email"
                />
              </label>
              <label className="block text-xs font-semibold">
                Install slots / day
                <input
                  type="number"
                  min={0}
                  max={50}
                  value={signDraft.installs_per_day}
                  onChange={(e) => setSignDraft((c) => ({ ...c, installs_per_day: e.target.value }))}
                  className={`${input} mt-1`}
                  data-testid="admin-prospect-sign-capacity"
                />
              </label>
            </div>
            <div className="mt-3 flex items-center gap-2">
              <button
                type="submit"
                disabled={busy}
                className="t4t-btn-primary t4t-focus min-h-10 px-4 text-xs font-semibold"
                data-testid="admin-prospect-sign-submit"
              >
                Sign &amp; mint onboarding link
              </button>
            </div>
          </form>
        )}

        {pitchKit && (
          <div className="mt-4 rounded-2xl border bg-card p-4 shadow-sm" data-testid="admin-prospect-pitch-panel">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div>
                <h3 className="text-base font-bold">
                  Pitch kit: {pitchKit.prospect?.business_name}
                </h3>
                <p className="text-xs text-muted-foreground">{pitchKit.terms_summary}</p>
              </div>
              <button
                type="button"
                onClick={() => setPitchKit(null)}
                className="t4t-focus rounded-lg border px-2.5 py-1 text-xs font-medium"
              >
                Close
              </button>
            </div>
            {pitchNotice && (
              <p className="mt-2 rounded-lg bg-muted/50 px-3 py-1.5 text-xs font-medium" role="status">
                {pitchNotice}
              </p>
            )}
            <div className="mt-3 flex flex-wrap gap-2 text-xs">
              <span className="rounded-full bg-[hsl(var(--t4t-wash-1))] px-2.5 py-1 font-semibold text-[hsl(var(--t4t-cta))]">
                {pitchKit.demand_snapshot?.total_unpriced_requests || 0} unpriced local requests ({pitchKit.demand_snapshot?.days || 30}d)
              </span>
              <span className="rounded-full border px-2.5 py-1 font-medium">
                {pitchKit.demand_snapshot?.opted_in_drivers || 0} opted-in local email drivers
              </span>
              {pitchKit.demand_snapshot?.sample_vehicles?.length > 0 && (
                <span className="rounded-full border px-2.5 py-1 font-medium">
                  Cars: {pitchKit.demand_snapshot.sample_vehicles.join(", ")}
                </span>
              )}
            </div>
            <div className="mt-3 grid gap-3 md:grid-cols-2">
              <div className="rounded-xl border bg-background p-3">
                <div className="flex items-center justify-between gap-2">
                  <p className="text-xs font-bold uppercase tracking-wide text-muted-foreground">20-sec call opener</p>
                  <button
                    type="button"
                    className="t4t-focus text-xs font-semibold underline"
                    onClick={() => copyText("call script", pitchKit.scripts.call_script)}
                  >
                    Copy
                  </button>
                </div>
                <p className="mt-1.5 whitespace-pre-line text-xs leading-relaxed">{pitchKit.scripts.call_script}</p>
              </div>
              <div className="rounded-xl border bg-background p-3">
                <div className="flex items-center justify-between gap-2">
                  <p className="text-xs font-bold uppercase tracking-wide text-muted-foreground">Reply-with-1-photo email</p>
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      className="t4t-focus text-xs font-semibold underline"
                      onClick={() =>
                        copyText(
                          "email",
                          `Subject: ${pitchKit.scripts.email_subject}\n\n${pitchKit.scripts.email_body}`
                        )
                      }
                    >
                      Copy
                    </button>
                    {pitchKit.prospect?.email && (
                      <button
                        type="button"
                        disabled={pitchBusy}
                        onClick={() => sendPitch(pitchKit.prospect.id)}
                        className="t4t-btn-primary t4t-focus min-h-[28px] px-2.5 text-xs"
                        data-testid="admin-prospect-send-pitch"
                      >
                        Send email
                      </button>
                    )}
                  </div>
                </div>
                <p className="mt-1 text-xs font-semibold">{pitchKit.scripts.email_subject}</p>
                <p className="mt-1 whitespace-pre-line text-xs leading-relaxed text-muted-foreground">
                  {pitchKit.scripts.email_body}
                </p>
              </div>
              <div className="rounded-xl border bg-background p-3">
                <div className="flex items-center justify-between gap-2">
                  <p className="text-xs font-bold uppercase tracking-wide text-muted-foreground">Dead-stock rescue angle</p>
                  <button
                    type="button"
                    className="t4t-focus text-xs font-semibold underline"
                    onClick={() => copyText("dead-stock angle", pitchKit.scripts.dead_stock_angle)}
                  >
                    Copy
                  </button>
                </div>
                <p className="mt-1.5 text-xs leading-relaxed">{pitchKit.scripts.dead_stock_angle}</p>
              </div>
              <div className="rounded-xl border bg-background p-3">
                <div className="flex items-center justify-between gap-2">
                  <p className="text-xs font-bold uppercase tracking-wide text-muted-foreground">Facebook / text DM</p>
                  <button
                    type="button"
                    className="t4t-focus text-xs font-semibold underline"
                    onClick={() => copyText("DM script", pitchKit.scripts.dm_script)}
                  >
                    Copy
                  </button>
                </div>
                <p className="mt-1.5 text-xs leading-relaxed">{pitchKit.scripts.dm_script}</p>
              </div>
            </div>
          </div>
        )}

        {(offset > 0 || offset + prospects.length < (total || 0)) && (
          <div className="mt-3 flex gap-2 text-sm" aria-label="Call list pages">
            <button type="button" className="t4t-focus underline" disabled={busy || offset === 0}
              onClick={() => { setLimit(PAGE); setOffset(Math.max(0, offset - 200)); }}>Previous 200</button>
            <span>Showing {offset + 1}–{offset + prospects.length} of {total}</span>
            <button type="button" className="t4t-focus underline" disabled={busy || offset + prospects.length >= total}
              onClick={() => { setLimit(PAGE); setOffset(offset + 200); }}>Next 200</button>
          </div>
        )}
        {remainingProspects > 0 && (
          <div className="mt-3 flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => setLimit((cur) => cur + PAGE)}
              className="t4t-focus min-h-10 rounded-lg border px-4 text-sm font-medium hover:border-foreground"
            >
              Show {Math.min(PAGE, remainingProspects)} more · {remainingProspects} left
            </button>
            <button
              type="button"
              onClick={() => setLimit(filteredProspects.length)}
              className="t4t-focus min-h-10 rounded-lg px-3 text-xs text-muted-foreground underline hover:text-foreground"
            >
              Show all ({filteredProspects.length})
            </button>
          </div>
        )}
      </section>
    </main>
  );
}
