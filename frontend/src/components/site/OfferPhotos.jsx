import { useCallback, useState } from "react";
import PhotoViewer from "@/components/site/PhotoViewer";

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
 * The enlarged picture is `PhotoViewer`, shared with the landing page's example sets.
 */
export default function OfferPhotos({ photos, alt, testId = "offer-photos", className = "" }) {
  const [failed, setFailed] = useState([]);
  const list = (photos || []).filter((photo) => photo && photo.url && !failed.includes(photo.url));
  const [openAt, setOpenAt] = useState(null);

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

  if (list.length === 0) return null;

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

      {openAt !== null && (
        <PhotoViewer
          photos={list}
          index={openAt}
          alt={alt}
          testId={testId}
          onClose={close}
          onStep={step}
        />
      )}
    </div>
  );
}
