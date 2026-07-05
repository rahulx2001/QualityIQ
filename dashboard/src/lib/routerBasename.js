/**
 * Detect router basename when the SPA is served from /dashboard/
 * on the marketing site (Vercel, static hosting, local server).
 */
export function getRouterBasename() {
  const { pathname } = window.location;
  const marker = "/dashboard";
  const idx = pathname.indexOf(marker);
  if (idx === -1) return "";
  return pathname.slice(0, idx + marker.length);
}

/** True when the SPA is embedded under the marketing site (/dashboard/…). */
export function isEmbeddedDashboard() {
  return getRouterBasename().endsWith("/dashboard");
}

/** Marketing-site login page (sibling of /dashboard/). */
export function getLoginUrl() {
  if (isEmbeddedDashboard()) return "/login.html";
  return null;
}

export function getSignupUrl() {
  if (isEmbeddedDashboard()) return "/signup.html";
  return null;
}