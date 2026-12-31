import React, { act } from "react";
import { createRoot } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import AdminNav from "@/components/admin/AdminNav";

const KEY = "t4t.admin.session";

let container;
let root;

const renderAs = async (session) => {
  window.sessionStorage.clear();
  if (session) window.sessionStorage.setItem(KEY, JSON.stringify(session));
  container = document.createElement("div");
  document.body.appendChild(container);
  root = createRoot(container);
  await act(async () => {
    root.render(
      <MemoryRouter>
        <AdminNav />
      </MemoryRouter>,
    );
  });
};

const labels = () =>
  [...container.querySelectorAll("a")].map((a) => a.textContent);

afterEach(async () => {
  if (root) {
    await act(async () => root.unmount());
    root = null;
  }
  if (container?.parentNode) container.parentNode.removeChild(container);
  container = null;
  window.sessionStorage.clear();
});

test("an owner sees every screen, in the order the day runs", async () => {
  await renderAs({ token: "t", name: "Owner", role: "owner" });
  expect(labels()).toEqual([
    "Today", "Pipeline", "Channels", "Requests", "Offers", "Referrals", "Shops", "Shops to call",
    "Missed demand", "Locations", "Accounts", "Email",
  ]);
});

test("an operator gets the screens they can use, not the owner's two", async () => {
  await renderAs({ token: "t", name: "Operator", role: "operator" });
  expect(labels()).toEqual([
    "Today", "Pipeline", "Channels", "Requests", "Offers", "Referrals", "Shops", "Shops to call",
    "Missed demand", "Locations",
  ]);
});
