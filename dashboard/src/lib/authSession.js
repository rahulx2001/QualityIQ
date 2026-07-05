const SESSION_KEY = "rootskew_session";

export function getSession() {
  try {
    const raw =
      sessionStorage.getItem(SESSION_KEY) || localStorage.getItem(SESSION_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function saveSession(payload) {
  const data = { ...payload, loggedInAt: Date.now() };
  sessionStorage.setItem(SESSION_KEY, JSON.stringify(data));
  localStorage.setItem(SESSION_KEY, JSON.stringify(data));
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