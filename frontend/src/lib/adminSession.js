// One admin session per browser tab.
//
// The six admin screens used to each hold a token in component state, so a person pasted the same
// secret six times a day and lost it on every refresh. The token now lives in sessionStorage, which
// means: it survives navigation between the screens, and it dies when the tab closes. That last part
// is deliberate - an office machine shared between two people should not keep a bearer token for a
// week, so this is sessionStorage rather than localStorage.
//
// What is stored is the token and the name it belongs to. Nothing here is trusted: every screen still
// sends the token to the API and the API still decides. The name is only what the header prints.
const KEY = "t4t.admin.session";

function store() {
  try {
    return typeof window !== "undefined" ? window.sessionStorage : null;
  } catch {
    return null; // Safari in private mode, or a browser with storage disabled
  }
}

export function readAdminSession() {
  const s = store();
  if (!s) return null;
  try {
    const raw = s.getItem(KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    return parsed && parsed.token ? parsed : null;
  } catch {
    return null;
  }
}

export function saveAdminSession(session) {
  const s = store();
  if (!s) return;
  try {
    s.setItem(KEY, JSON.stringify(session));
  } catch {
    // A full or frozen store is not worth failing a sign-in over; the page still works this tab.
  }
}

export function clearAdminSession() {
  const s = store();
  if (!s) return;
  try {
    s.removeItem(KEY);
  } catch {
    /* nothing to do */
  }
}

// What every admin screen reads on mount. An empty string means "not signed in", which is what the
// gate prevents a screen from ever seeing.
export function readAdminToken() {
  return readAdminSession()?.token || "";
}

export const ADMIN_SESSION_KEY = KEY;
