import { useCallback, useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { ChevronLeft, ChevronRight, X } from "lucide-react";

/**
 * The pictures a shop sent with its offer (Checkpoint 8).
 *
 * This is the part of an offer a driver can actually judge: a set they cannot touch, photographed by
 * the shop that would fit it. It is a strip of the shop's own pictures with one enlarged on request,
 * not a marketing gallery - no caption is invented, and nothing here claims stock, a hold or a
 * booking. A shop that has sent no pictures gets no strip rather than a placeholder that would read as
 * a missing image.
 *
 * `alt` is built from the offer, so a screen reader hears what the picture is of and which one it is.
 */
export default function OfferPhotos({ photos, alt, testId = "offer-photos", className = "" }) {
  const [failed, setFailed] = useState([]);
  const list = (photos || []).filter((photo) => photo && photo.url && !failed.includes(photo.url));
  const [openAt, setOpenAt] = useState(null);
  const closeRef = useRef(null);

  const close = useCallback(() => setOpenAt(null), []);
  const step = useCallback(
    (delta) => setOpenAt((current) => {
      if (current === null) return current;
      const next = current + delta;
      if (next < 0 || next >= list.length) return current;
      return next;
    }),
    [list.length],
  );

  useEffect(() => {
    if (openAt === null) return undefined;
    const onKey = (event) => {
      if (event.key === "Escape") close();
      if (event.key === "ArrowRight") step(1);
      if (event.key === "ArrowLeft") step(-1);
    };
    document.addEventListener("keydown", onKey);
    closeRef.current?.focus();
    return () => document.removeEventListener("keydown", onKey);
  }, [openAt, close, step]);

  if (list.length === 0) return null;

  const current = openAt === null ? null : list[openAt];

  return (
    <div className={className} data-testid={testId}>
      <ul className="flex gap-2 overflow-x-auto pb-1" data-testid={`${testId}-strip`}>
        {list.map((photo, index) => (
          <li key={photo.id || photo.url} className="shrink-0">
            <button
              type="button"
              onClick={() => setOpenAt(index)}
              className="t4t-focus block overflow-hidden rounded-lg border bg-secondary"
              aria-label={`${alt} — picture ${index + 1} of ${list.length}`}
              data-testid={`${testId}-thumb`}
            >
              <img
                src={photo.url}
                alt={`${alt} — picture ${index + 1} of ${list.length}`}
                width={photo.width || undefined}
                height={photo.height || undefined}
                loading="lazy"
                onError={() => setFailed((current) => (current.includes(photo.url) ? current : [...current, photo.url]))}
                className="h-20 w-28 object-cover sm:h-24 sm:w-32"
              />
            </button>
          </li>
        ))}
      </ul>
      {list.length > 1 && (
        <p className="mt-1 text-xs text-muted-foreground" data-testid={`${testId}-count`}>
          {list.length} pictures from the shop. Tap one to look closer.
        </p>
      )}

      {current && createPortal(
        <div
          className="fixed inset-0 z-50 flex flex-col items-center justify-center bg-black/80 p-4"
          role="dialog"
          aria-modal="true"
          aria-label={`${alt} — picture ${openAt + 1} of ${list.length}`}
          data-testid={`${testId}-viewer`}
          onClick={(event) => { if (event.target === event.currentTarget) close(); }}
        >
          <div className="relative flex max-h-full w-full max-w-3xl flex-col items-center">
            <img
              src={current.url}
              alt={`${alt} — picture ${openAt + 1} of ${list.length}`}
              className="max-h-[68vh] w-auto max-w-full rounded-lg object-contain"
            />
            <div className="mt-3 flex w-full items-center justify-between gap-3 text-sm text-white">
              <span data-testid={`${testId}-viewer-count`}>
                {openAt + 1} of {list.length}
              </span>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => step(-1)}
                  disabled={openAt === 0}
                  className="t4t-focus rounded-full bg-white/15 p-2 disabled:opacity-40"
                  aria-label="Previous picture"
                  data-testid={`${testId}-viewer-prev`}
                >
                  <ChevronLeft className="h-5 w-5" aria-hidden="true" />
                </button>
                <button
                  type="button"
                  onClick={() => step(1)}
                  disabled={openAt === list.length - 1}
                  className="t4t-focus rounded-full bg-white/15 p-2 disabled:opacity-40"
                  aria-label="Next picture"
                  data-testid={`${testId}-viewer-next`}
                >
                  <ChevronRight className="h-5 w-5" aria-hidden="true" />
                </button>
                <button
                  type="button"
                  ref={closeRef}
                  onClick={close}
                  className="t4t-focus rounded-full bg-white/15 p-2"
                  aria-label="Close pictures"
                  data-testid={`${testId}-viewer-close`}
                >
                  <X className="h-5 w-5" aria-hidden="true" />
                </button>
              </div>
            </div>
          </div>
        </div>,
        document.body,
      )}
    </div>
  );
}
