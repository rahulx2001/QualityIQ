import { NavLink, useNavigate } from "react-router-dom";
import { navigateToBriefHash } from "../lib/dashboardNav";
import {
  LayoutDashboard,
  ClipboardList,
  Boxes,
  Activity,
  FileText,
  BarChart3,
  Cpu,
  Network,
  Settings,
  ChevronRight,
  ArrowUpRight,
} from "lucide-react";
import { useQualityAlerts, useLedger } from "../hooks";
import rootskewLogo from "../assets/rootskew-logo-star.svg";
import { SkewAILogo } from "./SkewAILogo";
import { IS_STATIC_DEMO } from "../lib/staticDemo";

const WORKSPACE = [
  { to: "/triage", label: "Investigations", icon: ClipboardList },
  { to: "/quality", label: "Defect Clusters", icon: Boxes },
  { to: "/health", label: "Anomaly Detection", icon: Activity },
  { to: "/kg", label: "Knowledge Graph", icon: Network },
];

const ANALYSIS = [
  { to: "/ledger", label: "Root Cause Reports", icon: FileText },
  { to: "/agents", label: "Agent Console", icon: BarChart3 },
  { to: "/ml", label: "ML Runtime", icon: Cpu },
  // AI provider / BYOK hidden in static portfolio demo (no secret paste UI).
  ...(IS_STATIC_DEMO
    ? []
    : [{ to: "/settings", label: "AI Provider", icon: Settings }]),
];

function todayIso() {
  return new Date().toISOString().slice(0, 10);
}

function SidebarLink({ to, label, icon: Icon, end, onMenuClose }) {
  return (
    <NavLink
      to={to}
      end={end}
      className={({ isActive }) =>
        `rs-nav-link${isActive ? " rs-nav-link--active" : ""}`
      }
      onClick={onMenuClose}
    >
      <span className="rs-nav-link__icon">
        <Icon size={15} strokeWidth={2} />
      </span>
      <span className="rs-nav-link__label">{label}</span>
    </NavLink>
  );
}

export function Sidebar({ onOpenCopilot, isCopilotOpen, isActive, onMenuClose }) {
  const navigate = useNavigate();
  const alerts = useQualityAlerts({
    window_days: 60,
    baseline_days: 180,
    reference_date: todayIso(),
  });
  const ledger = useLedger({ limit: 12 });

  const investigations = [
    ...(alerts.data?.alerts || []).slice(0, 2).map((a) => ({
      id: `${a.product_sku}-${a.component}`,
      name: `${a.product_sku} / ${a.component}`,
      meta: `${a.region} · ${a.ticket_count} tickets`,
      status: "critical",
      href: `/quality?product_sku=${a.product_sku}&component=${encodeURIComponent(a.component)}&region=${a.region}`,
    })),
    ...(ledger.data?.rows || []).slice(0, 1).map((r) => ({
      id: r.ledger_id,
      name: `${r.agent_name}/${r.workflow}`,
      meta: r.subject_id || "agent decision",
      status: "active",
      href: `/ledger?subject_type=${r.subject_type}&subject_id=${r.subject_id}`,
    })),
  ].slice(0, 3);

  return (
    <aside
      className={`sidebar rs-sidebar${isActive ? " active" : ""}`}
      id="sidebar"
      aria-label="Main navigation"
    >
      <header className="rs-sidebar__brand">
        <NavLink to="/brief" className="rs-sidebar__brand-link" onClick={onMenuClose}>
          <span className="rs-sidebar__brand-mark">
            <img src={rootskewLogo} width="26" height="26" alt="" aria-hidden="true" />
          </span>
          <span className="rs-sidebar__brand-text">
            <span className="rs-sidebar__brand-name">RootSkew</span>
            <span className="rs-sidebar__brand-tag">NHTSA portfolio demo</span>
          </span>
        </NavLink>
      </header>

      <div className="rs-sidebar__rule" aria-hidden="true" />

      <div className="rs-sidebar__body">
        <nav className="rs-sidebar__primary" aria-label="Primary">
          <SidebarLink
            to="/brief"
            label="Dashboard"
            icon={LayoutDashboard}
            end
            onMenuClose={onMenuClose}
          />

          <button
            type="button"
            className={`rs-skewai-card${isCopilotOpen ? " rs-skewai-card--open" : ""}`}
            onClick={() => {
              onOpenCopilot?.();
              onMenuClose?.();
            }}
          >
            <span className="rs-skewai-card__icon">
              <SkewAILogo size={28} />
            </span>
            <span className="rs-skewai-card__copy">
              <span className="rs-skewai-card__title">SkewAI</span>
              <span className="rs-skewai-card__sub">NHTSA Investigation Copilot</span>
            </span>
            <ArrowUpRight size={14} className="rs-skewai-card__arrow" aria-hidden="true" />
          </button>
        </nav>

        <section className="rs-sidebar__section">
          <h2 className="rs-sidebar__section-title">Investigation Workspace</h2>
          <div className="rs-sidebar__section-links">
            {WORKSPACE.map((item) => (
              <SidebarLink key={item.to} {...item} onMenuClose={onMenuClose} />
            ))}
          </div>
        </section>

        <section className="rs-sidebar__section">
          <h2 className="rs-sidebar__section-title">Analysis &amp; Reporting</h2>
          <div className="rs-sidebar__section-links">
            {ANALYSIS.map((item) => (
              <SidebarLink key={item.to} {...item} onMenuClose={onMenuClose} />
            ))}
          </div>
        </section>

        <section className="rs-sidebar__recent" aria-label="Recent investigations">
          <div className="rs-sidebar__recent-head">
            <h3>Recent Investigations</h3>
            <span>{investigations.length ? "Continue where you left off" : "No open cases"}</span>
          </div>
          <div className="rs-sidebar__recent-list">
            {investigations.length === 0 ? (
              <button
                type="button"
                className="rs-recent-item"
                onClick={() => {
                  onOpenCopilot?.();
                  onMenuClose?.();
                }}
              >
                <span className={`rs-recent-item__dot rs-recent-item__dot--active`} />
                <span className="rs-recent-item__copy">
                  <strong>Start with SkewAI</strong>
                  <span>Ask about defects, regions, or spikes</span>
                </span>
                <ChevronRight size={14} aria-hidden="true" />
              </button>
            ) : (
              investigations.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  className="rs-recent-item"
                  onClick={() => {
                    navigate(item.href);
                    onMenuClose?.();
                  }}
                >
                  <span className={`rs-recent-item__dot rs-recent-item__dot--${item.status}`} />
                  <span className="rs-recent-item__copy">
                    <strong>{item.name}</strong>
                    <span>{item.meta}</span>
                  </span>
                  <ChevronRight size={14} aria-hidden="true" />
                </button>
              ))
            )}
          </div>
          <button
            type="button"
            className="rs-sidebar__recent-all"
            onClick={() => {
              navigate("/triage");
              onMenuClose?.();
            }}
          >
            View all investigations
            <ChevronRight size={13} aria-hidden="true" />
          </button>
        </section>

        <footer className="rs-sidebar__foot">
          <span className="rs-sidebar__foot-label">Quick links</span>
          <nav className="rs-sidebar__foot-links" aria-label="Sidebar shortcuts">
            <button
              type="button"
              className="rs-sidebar__foot-link"
              onClick={() => {
                navigateToBriefHash(navigate, "#qi-backtest");
                onMenuClose?.();
              }}
            >
              Backtest
            </button>
            <NavLink to="/health" className="rs-sidebar__foot-link" onClick={onMenuClose}>
              Anomalies
            </NavLink>
            <NavLink to="/ml" className="rs-sidebar__foot-link" onClick={onMenuClose}>
              ML runtime
            </NavLink>
          </nav>
        </footer>
      </div>
    </aside>
  );
}