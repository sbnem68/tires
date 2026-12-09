import { useEffect, useRef, useState } from "react";

// Approved Wheel-Size.com embed (Sam, 2026-12-08). Exact ids, uuid and options.
export const WS_SCRIPT_SRC = "//services.wheel-size.com/code/ws-widget.js";
export const WS_SELECTOR = "#ws-widget-1e474a";
export const WS_CONFIG = { uuid: "1e474a81e41347ceb320b2556ee93ba9", type: "finder-v2", width: "100%" };

/**
 * The size lookup, framed.
 *
 * The vendor widget renders its own error panel ("not authorized for this domain") in a large
 * tinted box, and leaves a tall empty space while it loads. Either one, sitting above the field
 * a driver actually needs, reads as a broken page. So the container is given a fixed resting
 * height, and any vendor error is folded away in favour of one plain line: type the size instead.
 * The attribution link stays visible either way (vendor terms).
 */
export default function WheelSizeWidget() {
  const [status, setStatus] = useState("loading");
  const created = useRef(false);

  useEffect(() => {
    let cancelled = false;
    let observer = null;
    let settle = null;

    function inspect() {
      const host = document.querySelector(WS_SELECTOR);
      if (!host) return false;
      if (/not authorized/i.test(host.textContent || "")) {
        setStatus("failed");
        return true;
      }
      if (host.childElementCount > 0 || (host.textContent || "").trim().length > 0) {
        setStatus("ready");
        return true;
      }
      return false;
    }

    function watch() {
      const host = document.querySelector(WS_SELECTOR);
      if (host) {
        observer = new MutationObserver(() => {
          if (inspect()) observer?.disconnect();
        });
        observer.observe(host, { childList: true, subtree: true, characterData: true });
      }
      // A widget that never paints should not leave a spinner running forever.
      settle = window.setTimeout(() => {
        if (!cancelled) setStatus((current) => (current === "loading" ? "failed" : current));
      }, 6000);
    }

    function create() {
      if (cancelled || created.current) return;
      try {
        if (!window.WheelSizeWidgets) throw new Error("missing");
        created.current = true;
        window.WheelSizeWidgets.create(WS_SELECTOR, WS_CONFIG);
        watch();
      } catch (e) {
        setStatus("failed");
      }
    }

    if (window.WheelSizeWidgets) {
      create();
      return () => { cancelled = true; observer?.disconnect(); window.clearTimeout(settle); };
    }
    let script = document.querySelector(`script[src="${WS_SCRIPT_SRC}"]`);
    if (!script) {
      script = document.createElement("script");
      script.src = WS_SCRIPT_SRC;
      script.async = true;
      document.body.appendChild(script);
    }
    const onError = () => !cancelled && setStatus("failed");
    script.addEventListener("load", create);
    script.addEventListener("error", onError);
    return () => {
      cancelled = true;
      observer?.disconnect();
      window.clearTimeout(settle);
      script.removeEventListener("load", create);
      script.removeEventListener("error", onError);
    };
  }, []);

  const failed = status === "failed";

  return (
    <section aria-labelledby="ws-heading" data-testid="wheel-size-widget" className="rounded-xl border border-[hsl(var(--t4t-hairline))] bg-[hsl(var(--t4t-surface-2))] p-4">
      <div className="flex items-baseline justify-between gap-3">
        <p id="ws-heading" className="text-sm font-semibold">Not sure of your size? Look it up</p>
        <span className="text-[11px] font-medium uppercase tracking-[0.08em] text-[hsl(var(--t4t-slate))]">Optional</span>
      </div>
      <div id="ws-widget-1e474a" className={failed ? "hidden" : status === "loading" ? "t4t-skeleton mt-3 h-[168px] rounded-lg" : "mt-3"} aria-busy={status === "loading"}></div>
      {/* Free-tier attribution: the link must stay visible, within reach of the widget, at 14px or
          larger and without rel="nofollow". It is a plain credit line rather than a headline so the
          page's own manual-entry path stays the obvious next step, not a link off the site. */}
      <p data-testid="wheel-size-credit" className="mt-2 text-sm text-[hsl(var(--t4t-slate))]">
        Size data by{" "}
        <a title="Wheel fitment and tire size guide and knowledge base" className="underline underline-offset-2 hover:text-foreground" href="https://www.wheel-size.com">Wheel-Size.com</a>
      </p>
      {status === "loading" && (
        <p className="sr-only" role="status">Loading the size lookup…</p>
      )}
      {failed && (
        <p role="status" data-testid="wheel-size-unavailable" className="mt-1 text-sm text-[hsl(var(--t4t-slate))]">
          The size lookup isn’t available right now. Typing your size below works just as well.
        </p>
      )}
      <p className="mt-2 text-sm text-[hsl(var(--t4t-slate))]">Then type the size below. Typing it yourself always works.</p>
    </section>
  );
}
