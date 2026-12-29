import React, { act } from "react";
import { createRoot } from "react-dom/client";
import TireSizeLookup, { LOOKUP_SRC } from "./TireSizeLookup";

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
let host, root;
beforeEach(() => {
  host = document.createElement("div");
  document.body.appendChild(host);
  root = createRoot(host);
  act(() => { root.render(<TireSizeLookup />); });
});
afterEach(() => { act(() => root.unmount()); host.remove(); });
const frame = () => host.querySelector("iframe");

test("embeds the TireShopper lookup with the approved attributes", () => {
  expect(frame().getAttribute("src")).toBe(LOOKUP_SRC);
  expect(LOOKUP_SRC).toBe("https://tireshopper.com/embed/tire-size?theme=light&accent=0c60c0");
  expect(frame().getAttribute("width")).toBe("100%");
  expect(frame().getAttribute("height")).toBe("460");
  expect(frame().getAttribute("title")).toBe("Tire size lookup by TireShopper");
  expect(frame().getAttribute("loading")).toBe("lazy");
  expect(frame().style.maxWidth).toBe("420px");
});

test("the frame cannot take a driver off the wizard", () => {
  const sandbox = frame().getAttribute("sandbox").split(" ");
  expect(sandbox).not.toContain("allow-popups");
  expect(sandbox).not.toContain("allow-top-navigation");
  expect(sandbox).not.toContain("allow-top-navigation-by-user-activation");
  expect(sandbox).not.toContain("allow-downloads");
  expect(sandbox).not.toContain("allow-forms");
});

test("the sandbox grants exactly what the embed's code needs", () => {
  expect(frame().getAttribute("sandbox").split(" ").sort()).toEqual(["allow-same-origin", "allow-scripts"]);
});

test("no link of our own leaves the page, and the vendor is gone", () => {
  expect(host.querySelectorAll("a")).toHaveLength(0);
  expect(host.textContent).not.toMatch(/wheel-?size/i);
  expect(host.textContent).not.toContain("Typing it yourself always works");
});

test("the credit is small plain text, not a link, and the frame's own credit strip is covered", () => {
  const credit = host.querySelector('[data-testid="tire-size-lookup-credit"]');
  expect(credit.textContent).toBe("Powered by TireShopper.com");
  expect(credit.querySelector("a")).toBeNull();
  expect(credit.className).toContain("text-[11px]");
  expect(host.querySelector('[data-testid="tire-size-lookup-cover"]')).not.toBeNull();
});

test("blocks clicks on the results area and guides the driver to type the size in the box below", () => {
  expect(host.querySelector('[data-testid="tire-size-lookup-guide"]').textContent).toContain("type the result in the required box below");
  expect(host.querySelector('[data-testid="tire-size-lookup-handoff"]').textContent).toContain("Type it in the box below to continue");
  expect(host.querySelector('[data-testid="tire-size-lookup-handoff"]').textContent).toContain("Check it against your tire sidewall");
  expect(host.querySelector('[data-testid="tire-size-lookup-jump"]')).toBeNull();

  const shield = host.querySelector('[data-testid="tire-size-lookup-result-shield"]');
  expect(shield).not.toBeNull();
  expect(shield.style.top).toBe("268px");
  expect(shield.style.bottom).toBe("48px");

  const onJump = jest.fn();
  act(() => { root.render(<TireSizeLookup onJumpToInput={onJump} />); });
  const jump = host.querySelector('[data-testid="tire-size-lookup-jump"]');
  expect(jump).not.toBeNull();
  expect(host.querySelectorAll("a")).toHaveLength(0);
  act(() => { jump.click(); });
  expect(onJump).toHaveBeenCalledTimes(1);

  // Clicking the result shield also routes straight to the size box instead of the in-frame link.
  act(() => { host.querySelector('[data-testid="tire-size-lookup-result-shield"]').click(); });
  expect(onJump).toHaveBeenCalledTimes(2);
});
