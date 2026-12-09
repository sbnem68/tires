import {
  ADMIN_SESSION_KEY,
  clearAdminSession,
  readAdminSession,
  readAdminToken,
  saveAdminSession,
} from "@/lib/adminSession";

afterEach(() => window.sessionStorage.clear());

test("nothing saved reads as nobody signed in", () => {
  expect(readAdminSession()).toBeNull();
  expect(readAdminToken()).toBe("");
});

test("a saved session comes back whole, and the token on its own", () => {
  saveAdminSession({ token: "tok_1", name: "Ade Okoro", role: "owner", email: "atireok@gmail.com" });
  expect(readAdminSession()).toMatchObject({ token: "tok_1", name: "Ade Okoro", role: "owner" });
  expect(readAdminToken()).toBe("tok_1");
});

test("a session with no token is treated as no session", () => {
  window.sessionStorage.setItem(ADMIN_SESSION_KEY, JSON.stringify({ name: "Ade Okoro" }));
  expect(readAdminSession()).toBeNull();
});

test("corrupt storage is nobody signed in, not a crash on every screen", () => {
  window.sessionStorage.setItem(ADMIN_SESSION_KEY, "{not json");
  expect(readAdminSession()).toBeNull();
  expect(readAdminToken()).toBe("");
});

test("signing out removes the whole session, name included", () => {
  saveAdminSession({ token: "tok_1", name: "Ade Okoro", role: "owner" });
  clearAdminSession();
  expect(window.sessionStorage.getItem(ADMIN_SESSION_KEY)).toBeNull();
  expect(readAdminSession()).toBeNull();
});
