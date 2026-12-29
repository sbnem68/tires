import { useCallback, useEffect, useState } from "react";
import {
  adminDeleteOfferPhoto,
  adminListOfferPhotos,
  adminOrderOfferPhotos,
  adminUploadOfferPhoto,
} from "@/lib/offersApi";
import PhotoViewer from "@/components/site/PhotoViewer";
import { filterValidPhotoFiles, TIRE_PHOTO_ANGLES } from "@/components/site/ShopPhotoAngles";

const msg = (error) => {
  const d = error?.response?.data?.detail;
  if (error?.response?.status === 401) return "Admin token rejected.";
  return Array.isArray(d) ? d.join(" ") : typeof d === "string" ? d : "Request failed.";
};

/**
 * Pictures for one offer, from the operator's side (Checkpoint 8).
 *
 * The shop sends us 3 to 11 pictures of the set it is offering and we attach them here; the driver
 * sees them on the offer and on the quote. Position 1 is the picture a driver sees first, so the
 * order matters and can be changed. Fewer than three is shown as a prompt, not an error: a real set
 * with two good pictures is still worth posting, but a driver deciding on pictures deserves more.
 */
export default function OfferPhotoPanel({ token, offerId }) {
  const [state, setState] = useState({ photos: [], coverage: null, loading: false });
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [caption, setCaption] = useState("");
  const [openAt, setOpenAt] = useState(null);

  const load = useCallback(async () => {
    setState((s) => ({ ...s, loading: true }));
    try {
      const data = await adminListOfferPhotos(token, offerId);
      setState({ photos: data.photos || [], coverage: data.coverage || null, loading: false });
      setNotice("");
    } catch (e) {
      setState((s) => ({ ...s, loading: false }));
      setNotice(msg(e));
    }
  }, [token, offerId]);

  useEffect(() => { if (token) load(); }, [token, load]);

  const run = async (fn) => {
    setBusy(true);
    setNotice("");
    try { await fn(); await load(); } catch (e) { setNotice(msg(e)); }
    setBusy(false);
  };

  const onFile = (event) => {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    const { accepted, rejected } = filterValidPhotoFiles([file]);
    if (rejected.length > 0) {
      setNotice("That picture is over 8 MB. Resize it before uploading.");
      return;
    }
    if (accepted[0]) {
      run(() => adminUploadOfferPhoto(token, offerId, accepted[0], caption.trim()).then(() => setCaption("")));
    }
  };
  const move = (index, delta) => {
    const ids = state.photos.map((p) => p.id);
    const target = index + delta;
    if (target < 0 || target >= ids.length) return;
    [ids[index], ids[target]] = [ids[target], ids[index]];
    run(() => adminOrderOfferPhotos(token, offerId, ids));
  };

  const closeViewer = useCallback(() => setOpenAt(null), []);
  const stepViewer = useCallback(
    (delta) => setOpenAt((current) => {
      if (current === null) return current;
      const next = current + delta;
      if (next < 0 || next >= state.photos.length) return current;
      return next;
    }),
    [state.photos.length],
  );

  const coverage = state.coverage;
  const full = coverage && coverage.remaining === 0;
  const capturedAngles = new Set(
    state.photos.map((p) => (p.caption || "").trim().toLowerCase()).filter(Boolean)
  );

  return (
    <div className="mt-3 rounded-lg border bg-secondary/40 p-3" data-testid="admin-offer-photos">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-sm font-semibold">
          Pictures{" "}
          <span className="font-normal text-muted-foreground" data-testid="admin-photo-coverage">
            {coverage
              ? `${coverage.count} of ${coverage.minimum}–${coverage.maximum}`
              : "not loaded"}
          </span>
        </p>
        <button type="button" className="t4t-btn-secondary t4t-focus min-h-9 px-3 text-sm"
          disabled={!token || state.loading} onClick={load} data-testid="admin-photos-refresh">
          {state.loading ? "Loading…" : "Refresh"}
        </button>
      </div>

      {/* Compact 4-angle review checklist so operators spot missing tread/sidewall shots in one glance */}
      <div className="mt-2 flex flex-wrap items-center gap-1.5" data-testid="admin-photo-angles">
        <span className="text-[11px] font-medium text-muted-foreground">Bay angles:</span>
        {TIRE_PHOTO_ANGLES.map((angle) => {
          const has = capturedAngles.has(angle.label.toLowerCase());
          return (
            <span
              key={angle.key}
              className={`rounded-full border px-2 py-0.5 text-[11px] font-medium ${
                has
                  ? "border-emerald-300 bg-emerald-50 text-emerald-900"
                  : "border-dashed bg-background/70 text-muted-foreground"
              }`}
            >
              {has ? `✓ ${angle.label}` : angle.label}
            </span>
          );
        })}
      </div>

      {coverage?.needs_more && (
        <p className="mt-1.5 text-sm" data-testid="admin-photos-needs-more">
          Ask the shop for at least {coverage.minimum} pictures of the set. This is what a driver
          looks at before deciding, so more is better.
        </p>
      )}

      <ul className="mt-3 flex flex-wrap gap-2">
        {state.photos.map((photo, index) => (
          <li key={photo.id} className="w-32" data-testid="admin-photo">
            <button
              type="button"
              onClick={() => setOpenAt(index)}
              className="t4t-focus relative block h-20 w-32 overflow-hidden rounded border bg-background"
              aria-label={`Inspect picture ${index + 1} full size`}
              title="Click to inspect full size (check for shop signage)"
              data-testid="admin-photo-inspect"
            >
              <img src={photo.url} alt={photo.caption || `Picture ${index + 1}`} loading="lazy"
                className="h-20 w-32 object-cover" />
              {index === 0 && (
                <span className="absolute left-1 top-1 rounded bg-black/75 px-1.5 py-0.5 text-[9px] font-semibold text-white">
                  Cover
                </span>
              )}
              {photo.caption && (
                <span
                  className="absolute bottom-0 left-0 right-0 truncate bg-background/90 px-1.5 py-0.5 text-left text-[10px] font-medium text-foreground"
                  data-testid="admin-photo-caption-badge"
                >
                  {photo.caption}
                </span>
              )}
            </button>
            <div className="mt-1 flex items-center justify-between text-sm">
              <span className="text-muted-foreground">#{index + 1}</span>
              <span className="flex gap-1">
                <button type="button" className="t4t-focus rounded px-2 py-1 disabled:opacity-40"
                  aria-label={`Move picture ${index + 1} earlier`} disabled={busy || index === 0}
                  onClick={() => move(index, -1)} data-testid="admin-photo-earlier">←</button>
                <button type="button" className="t4t-focus rounded px-2 py-1 disabled:opacity-40"
                  aria-label={`Move picture ${index + 1} later`} disabled={busy || index === state.photos.length - 1}
                  onClick={() => move(index, 1)} data-testid="admin-photo-later">→</button>
                <button type="button" className="t4t-focus rounded px-2 py-1 text-destructive disabled:opacity-40"
                  aria-label={`Remove picture ${index + 1}`} disabled={busy}
                  onClick={() => run(() => adminDeleteOfferPhoto(token, offerId, photo.id))}
                  data-testid="admin-photo-remove">✕</button>
              </span>
            </div>
          </li>
        ))}
      </ul>

      {state.photos.length === 0 && !state.loading && (
        <p className="mt-2 text-sm text-muted-foreground" data-testid="admin-photos-empty">
          No pictures yet.
        </p>
      )}

      <div className="mt-3 grid gap-2 sm:grid-cols-2">
        <div className="text-sm">
          <label className="block">
            <span className="font-semibold">Caption (optional)</span>
            <input className="t4t-focus mt-1 min-h-9 w-full rounded-lg border bg-background px-3 text-sm"
              value={caption} onChange={(e) => setCaption(e.target.value)} maxLength={200}
              placeholder="Pick an angle below or type a caption"
              data-testid="admin-photo-caption" />
          </label>
          <div className="mt-1.5 flex flex-wrap gap-1">
            {TIRE_PHOTO_ANGLES.map((angle) => {
              const selected = caption.trim().toLowerCase() === angle.label.toLowerCase();
              return (
                <button
                  key={angle.key}
                  type="button"
                  onClick={() => setCaption(selected ? "" : angle.label)}
                  className={`t4t-focus rounded-full border px-2 py-0.5 text-[11px] font-medium ${
                    selected
                      ? "border-foreground bg-foreground text-background"
                      : "bg-background text-muted-foreground hover:border-foreground hover:text-foreground"
                  }`}
                  data-testid={`admin-photo-preset-${angle.key}`}
                >
                  {angle.label}
                </button>
              );
            })}
          </div>
        </div>
        <label className="text-sm">
          <span className="font-semibold">Add a picture</span>
          <input type="file" accept="image/jpeg,image/png,image/webp"
            className="mt-1 block w-full text-sm" disabled={!token || busy || full}
            onChange={onFile} data-testid="admin-photo-file" />
        </label>
      </div>
      {full && (
        <p className="mt-2 text-sm text-muted-foreground" data-testid="admin-photos-full">
          That is the maximum of {coverage.maximum} pictures. Remove one to add another.
        </p>
      )}
      <p className="mt-2 text-xs text-muted-foreground">
        Click any thumbnail to inspect full size for shop signage before publishing. Camera metadata is stripped automatically.
      </p>
      {notice && <p className="mt-2 text-sm font-medium text-destructive" role="alert" data-testid="admin-photos-error">{notice}</p>}

      {openAt !== null && state.photos.length > 0 && (
        <PhotoViewer
          photos={state.photos}
          index={openAt}
          alt="Offer picture review"
          testId="admin-photos"
          onClose={closeViewer}
          onStep={stepViewer}
          getLabel={(photo) => photo?.caption || ""}
        />
      )}
    </div>
  );
}
