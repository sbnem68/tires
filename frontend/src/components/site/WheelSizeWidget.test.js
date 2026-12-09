import React, { act } from "react";
import { createRoot } from "react-dom/client";
import WheelSizeWidget, { WS_SELECTOR, WS_SCRIPT_SRC } from "./WheelSizeWidget";

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
let host, root;

function mount() {
  host = document.createElement("div");
  document.body.appendChild(host);
  root = createRoot(host);
  act(() => { root.render(<WheelSizeWidget />); });
}
afterEach(() => {
  act(() => root.unmount());
  host.remove();
  delete window.WheelSizeWidgets;
  document.querySelectorAll("script").forEach((s) => s.remove());
});
const scripts = () => document.querySelectorAll(`script[src="${WS_SCRIPT_SRC}"]`);

test("renders the exact embed markup", () => {
  mount();
  const link = host.querySelector("h3 a");
  expect(link.textContent).toBe("Wheel-Size.com");
  expect(link.getAttribute("href")).toBe("https://www.wheel-size.com");
  expect(link.getAttribute("title")).toBe("Wheel fitment and tire size guide and knowledge base");
  expect(host.querySelector("#ws-widget-1e474a")).not.toBeNull();
  expect(WS_SELECTOR).toBe("#ws-widget-1e474a");
});

test("injects the vendor script once and creates the widget with the approved config", () => {
  mount();
  expect(scripts()).toHaveLength(1);
  const create = jest.fn();
  window.WheelSizeWidgets = { create };
  act(() => { scripts()[0].dispatchEvent(new Event("load")); });
  expect(create).toHaveBeenCalledTimes(1);
  expect(create).toHaveBeenCalledWith("#ws-widget-1e474a", { uuid: "1e474a81e41347ceb320b2556ee93ba9", type: "finder-v2", width: "100%" });
  act(() => root.unmount());
  root = createRoot(host);
  act(() => { root.render(<WheelSizeWidget />); });
  expect(scripts()).toHaveLength(1);
});

test("shows a note when the script fails to load", () => {
  mount();
  expect(host.querySelector('[data-testid="wheel-size-unavailable"]')).toBeNull();
  act(() => { scripts()[0].dispatchEvent(new Event("error")); });
  expect(host.querySelector('[data-testid="wheel-size-unavailable"]')).not.toBeNull();
});
