// KpiTile — a single number with a label, a delta, and a tiny
// trend indicator. Used on the Service Health, Exec, and Cluster
// Explorer pages.

import { ArrowDown, ArrowUp, Minus } from "lucide-react";

export function KpiTile({ label, value, change, trend, icon, hint }) {
  const TrendIcon = trend === "up" ? ArrowUp : trend === "down" ? ArrowDown : Minus;
  const tone = trend === "up" ? "good" : trend === "down" ? "bad" : "neutral";
  return (
    <div className="kpi-tile rs-kpi-tile">
      <div className="rs-kpi-tile__accent" aria-hidden="true" />
      <div className="kpi-head">
        <span className="kpi-label">{label}</span>
        {icon && <span className="kpi-icon">{icon}</span>}
      </div>
      <div className="kpi-value rs-tabular">{value}</div>
      {change != null && (
        <div className={`kpi-delta ${tone}`}>
          <TrendIcon size={12} />
          <span>{change}</span>
        </div>
      )}
      {hint && <div className="kpi-hint">{hint}</div>}
    </div>
  );
}
