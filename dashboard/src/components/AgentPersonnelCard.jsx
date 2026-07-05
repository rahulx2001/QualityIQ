// AgentPersonnelCard — the architecture's "first-class employee
// with a personnel file." Renders an agent's mission, scope, and
// current tier. One card per agent on the Agent Console.

import { Bot } from "lucide-react";
import { TierBadge } from "./TierBadge";
import { useOverrideRate } from "../hooks";

export function AgentPersonnelCard({ agent, expanded = false }) {
  const rate = useOverrideRate(agent.name, 30);
  const overrideRate = rate.data?.override_rate ?? null;
  const decisions = rate.data?.total_decisions ?? 0;

  return (
    <div className="personnel-card rs-personnel-card">
      <div className="personnel-head">
        <div className="personnel-name">
          <span className="personnel-icon" aria-hidden="true">
            <Bot size={16} strokeWidth={2} />
          </span>
          <strong>{agent.name}</strong>
        </div>
        <TierBadge tier={agent.current_tier} />
      </div>

      <p className="personnel-mission">{agent.mission}</p>

      {expanded && (
        <>
          <p className="personnel-scope">{agent.scope}</p>
          <div className="personnel-kpis">
            <span className="kpi-mini">
              <span className="kpi-mini-label">30d override rate</span>
              <span className="kpi-mini-value">
                {overrideRate == null ? "—" : `${(overrideRate * 100).toFixed(1)}%`}
              </span>
            </span>
            <span className="kpi-mini">
              <span className="kpi-mini-label">decisions</span>
              <span className="kpi-mini-value">{decisions}</span>
            </span>
          </div>
          {agent.promote_to && (
            <p className="promote-hint">
              Eligible to promote to <code>{agent.promote_to}</code> when override
              rate falls below threshold.
            </p>
          )}
        </>
      )}
    </div>
  );
}
