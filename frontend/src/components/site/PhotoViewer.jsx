import { useEffect, useRef } from "react";
import { createPortal } from "react-dom";
import { ChevronLeft, ChevronRight, X } from "lucide-react";

/**
 * One picture enlarged, with the rest of its set a step away.
 *
 * Lifted out of `OfferPhotos` so the offer photographs and the landing page's example sets share one
 * viewer instead of two that would drift apart. It is a plain overlay: the caller owns which picture
 * is open and how stepping works, because only the caller knows what the list means.
 *
 * Every test id is prefixed with the caller's `testId`, so a screen can say which viewer opened.
 */
export default function PhotoViewer({ photos, index, alt, testId, onClose, onStep, getLabel }) {
  const closeRef = useRef(null);

  useEffect(() => {
    const onKey = (event) => {
      if (event.key === "Escape") onClose();
      if (event.key === "ArrowRight") onStep(1);
      if (event.key === "ArrowLeft") onStep(-1);
    };
    document.addEventListener("keydown", onKey);
    closeRef.current?.focus();
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose, onStep]);

  const current = photos[index];
  if (!current) return null;
  const label = typeof getLabel === "function" ? getLabel(current) : "";

  return createPortal(
    <div
      className="fixed inset-0 z-50 flex flex-col items-center justify-center bg-black/80 p-4"
      role="dialog"
      aria-modal="true"
      aria-label={`${alt} — picture ${index + 1} of ${photos.length}`}
      data-testid={`${testId}-viewer`}
      onClick={(event) => { if (event.target === event.currentTarget) onClose(); }}
    >
      <div className="relative flex max-h-full w-full max-w-3xl flex-col items-center">
        <img
          src={current.url || current.src}
          alt={`${alt} — picture ${index + 1} of ${photos.length}`}
          className="max-h-[68vh] w-auto max-w-full rounded-lg object-contain"
        />
        <div className="mt-3 flex w-full items-center justify-between gap-3 text-sm text-white">
          <div className="flex flex-wrap items-center gap-2">
            <span data-testid={`${testId}-viewer-count`}>
              {index + 1} of {photos.length}
            </span>
            {label && (
              <span
                className="rounded-full bg-white/15 px-2.5 py-0.5 text-xs font-medium text-white"
                data-testid={`${testId}-viewer-label`}
              >
                {label}
              </span>
            )}
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => onStep(-1)}
              disabled={index === 0}
              className="t4t-focus rounded-full bg-white/15 p-2 disabled:opacity-40"
              aria-label="Previous picture"
              data-testid={`${testId}-viewer-prev`}
            >
              <ChevronLeft className="h-5 w-5" aria-hidden="true" />
            </button>
            <button
              type="button"
              onClick={() => onStep(1)}
              disabled={index === photos.length - 1}
              className="t4t-focus rounded-full bg-white/15 p-2 disabled:opacity-40"
              aria-label="Next picture"
              data-testid={`${testId}-viewer-next`}
            >
              <ChevronRight className="h-5 w-5" aria-hidden="true" />
            </button>
            <button
              type="button"
              ref={closeRef}
              onClick={onClose}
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
  );
}
