import { Fragment, useEffect, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useHealth, useMlStatus } from "../hooks";
import { clearSession, getSession, sessionInitials } from "../lib/authSession";
import { getLoginUrl } from "../lib/routerBasename";

function useCrumbs() {
  const loc = useLocation();
  const map = {
    "/brief": ["Dashboards", "Default"],
    "/triage": ["Applications", "Investigations"],
    "/quality": ["Applications", "Defect Clusters"],
    "/health": ["Applications", "Anomaly Detection"],
    "/tech": ["Applications", "Tech Brief"],
    "/agents": ["Operator", "Agent Console"],
    "/ledger": ["Analysis", "Root Cause Reports"],
    "/ml": ["Operator", "ML Runtime"],
    "/kg": ["Analysis", "Knowledge Graph"],
    "/login": ["Account", "Sign In"],
    "/signup": ["Account", "Sign Up"],
  };
  const base = loc.pathname.replace(/\/[^/]+$/, "") || loc.pathname;
  const trail = map[loc.pathname] || map[base] || ["Dashboards", "Default"];
  if (loc.pathname.startsWith("/tech/")) {
    return ["Applications", "Tech Brief", decodeURIComponent(loc.pathname.split("/").pop())];
  }
  return trail;
}

function MlStatusDot() {
  const ml = useMlStatus();
  const data = ml.data;
  if (!data) return <span className="ml-dot ml-dot-pending" title="ML status loading" />;
  const allRules = Object.values(data).every(
    (v) =>
      v.active_implementation.includes("rules") ||
      v.active_implementation.includes("hash"),
  );
  if (allRules) return <span className="ml-dot ml-dot-rules" title="Rules fallback" />;
  return <span className="ml-dot ml-dot-live" title="ML live" />;
}

export function Topbar({ onMenuToggle, searchQuery, onSearchChange, onOpenCopilot }) {
  const crumbs = useCrumbs();
  const health = useHealth();
  const navigate = useNavigate();
  const location = useLocation();
  const apiOnline = health.data?.status === "ok";
  const [session, setSession] = useState(() => getSession());

  useEffect(() => {
    setSession(getSession());
  }, [location.pathname]);

  function goToLogin() {
    const external = getLoginUrl();
    if (external) {
      window.location.assign(external);
      return;
    }
    navigate("/login");
  }

  function openSignIn() {
    goToLogin();
  }

  function signOut() {
    clearSession();
    setSession(null);
    goToLogin();
  }

  function submitSearch() {
    const q = searchQuery?.trim();
    if (!q) return;
    if (onOpenCopilot) {
      onOpenCopilot(q);
      onSearchChange?.("");
      return;
    }
    navigate(`/brief`);
  }

  return (
    <header className="topbar">
      <div className="topbar-left">
        <nav className="topbar-breadcrumb" id="topbar-breadcrumbs" aria-label="Breadcrumb">
          {crumbs.map((crumb, idx) => (
            <Fragment key={crumb}>
              {idx === 0 ? <span className="bc-home" aria-hidden="true" /> : null}
              {idx > 0 ? <span>/</span> : null}
              <span className={idx === crumbs.length - 1 ? "bc-current" : ""}>{crumb}</span>
            </Fragment>
          ))}
        </nav>
        <strong className="topbar-title">{crumbs[crumbs.length - 1]}</strong>
      </div>

      <button
        className="menu-toggle"
        id="menuToggle"
        type="button"
        aria-label="Open navigation"
        onClick={onMenuToggle}
      >
        <span className="menu-toggle-bars" aria-hidden="true" />
      </button>

      <div className="topbar-search">
        <SearchIcon />
        <input
          type="search"
          placeholder="Ask SkewAI or search recalls…"
          aria-label="Ask SkewAI"
          value={searchQuery || ""}
          onChange={(e) => onSearchChange?.(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter") submitSearch();
          }}
        />
        <kbd className="topbar-search-kbd" aria-hidden="true">
          ↵
        </kbd>
      </div>

      <div className="topbar-actions">
        <Link to="/ml" className="topbar-link" title="ML runtime status">
          <MlStatusDot />
          <span>{apiOnline ? "API online" : "API offline"}</span>
        </Link>

        {session ? (
          <>
            <span className="topbar-user-name" title={session.email}>
              {session.name || session.email}
            </span>
            <button type="button" className="topbar-signin topbar-signin--ghost" onClick={signOut}>
              Sign out
            </button>
            <span className="topbar-avatar" title={session.email} aria-hidden="true">
              {sessionInitials(session)}
            </span>
          </>
        ) : (
          <>
            <button type="button" className="topbar-signin" onClick={openSignIn}>
              Sign In
            </button>
            <span className="topbar-avatar" title="Guest demo" aria-hidden="true">
              RS
            </span>
          </>
        )}
      </div>
    </header>
  );
}

function SearchIcon() {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <circle cx="11" cy="11" r="7" stroke="currentColor" strokeWidth="2" />
      <path d="M20 20L16 16" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
    </svg>
  );
}