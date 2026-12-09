import { useEffect, useRef, useState } from "react";

// Approved Wheel-Size.com embed (Sam, 2026-12-08). Exact ids, uuid and options.
export const WS_SCRIPT_SRC = "//services.wheel-size.com/code/ws-widget.js";
export const WS_SELECTOR = "#ws-widget-1e474a";
export const WS_CONFIG = { uuid: "1e474a81e41347ceb320b2556ee93ba9", type: "finder-v2", width: "100%" };

export default function WheelSizeWidget() {
  const [failed, setFailed] = useState(false);
  const created = useRef(false);

  useEffect(() => {
    let cancelled = false;
    function create() {
      if (cancelled || created.current) return;
      try {
        if (!window.WheelSizeWidgets) throw new Error("missing");
        created.current = true;
        window.WheelSizeWidgets.create(WS_SELECTOR, WS_CONFIG);
      } catch (e) {
        setFailed(true);
      }
    }
    if (window.WheelSizeWidgets) {
      create();
      return () => { cancelled = true; };
    }
    let script = document.querySelector(`script[src="${WS_SCRIPT_SRC}"]`);
    if (!script) {
      script = document.createElement("script");
      script.src = WS_SCRIPT_SRC;
      script.async = true;
      document.body.appendChild(script);
    }
    const onError = () => !cancelled && setFailed(true);
    script.addEventListener("load", create);
    script.addEventListener("error", onError);
    return () => {
      cancelled = true;
      script.removeEventListener("load", create);
      script.removeEventListener("error", onError);
    };
  }, []);

  return (
    <section aria-labelledby="ws-heading" data-testid="wheel-size-widget" className="rounded-xl border p-4">
      <p id="ws-heading" className="mb-2 text-sm font-semibold">Not sure of your size? Look it up</p>
      <div id="ws-widget-1e474a"></div>
      {/* Free-tier attribution: the link must stay visible, within reach of the widget, at 14px or
          larger and without rel="nofollow". It is a plain credit line rather than a headline so the
          page's own manual-entry path stays the obvious next step, not a link off the site. */}
      <p data-testid="wheel-size-credit" className="mt-2 text-sm">
        Size data by{" "}
        <a title="Wheel fitment and tire size guide and knowledge base" href="https://www.wheel-size.com">Wheel-Size.com</a>
      </p>
      {failed && (
        <p role="status" data-testid="wheel-size-unavailable" className="mt-2 text-sm text-muted-foreground">
          The size lookup could not load. You can still type your tire size below.
        </p>
      )}
      <p className="mt-2 text-sm text-muted-foreground">Then type the size below. Typing it yourself always works.</p>
    </section>
  );
}
