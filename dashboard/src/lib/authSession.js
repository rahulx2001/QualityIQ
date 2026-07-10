const SESSION_KEY = "rootskew_session";

/** Session is tab-scoped only (sessionStorage). Never persist passwords. */
export function getSession() {
  try {
    const raw = sessionStorage.getItem(SESSION_KEY);
    if (raw) return JSON.parse(raw);
    // Migrate legacy localStorage session once, then clear it.
    const legacy = localStorage.getItem(SESSION_KEY);
    if (legacy) {
      localStorage.removeItem(SESSION_KEY);
      sessionStorage.setItem(SESSION_KEY, legacy);
      return JSON.parse(legacy);
    }
    return null;
  } catch {
    return null;
  }
}

export function saveSession(payload) {
  const { password: _pw, ...safe } = payload || {};
  const data = { ...safe, loggedInAt: Date.now(), demo: true };
  sessionStorage.setItem(SESSION_KEY, JSON.stringify(data));
  localStorage.removeItem(SESSION_KEY);
  return data;
}

export function clearSession() {
  sessionStorage.removeItem(SESSION_KEY);
  localStorage.removeItem(SESSION_KEY);
}

export function sessionInitials(session) {
  if (!session) return "RS";
  const name = session.name || session.email || "";
  const parts = name.trim().split(/\s+/);
  if (parts.length >= 2) {
    return (parts[0][0] + parts[1][0]).toUpperCase();
  }
  return (name.slice(0, 2) || "RS").toUpperCase();
}
