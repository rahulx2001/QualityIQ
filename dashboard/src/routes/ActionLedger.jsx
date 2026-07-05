// ActionLedger — the operator view. Every agent decision, the
// override rate per agent, the trust metric. This is the
// enterprise-sales weapon made visible.

import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { LedgerRow } from "../components/LedgerRow";
import { AgentPersonnelCard } from "../components/AgentPersonnelCard";
import { LoadingState, EmptyState, ErrorState } from "../components/StateViews";
import { KpiTile } from "../components/KpiTile";
import { useAgents, useLedger, useOverrideRate } from "../hooks";

export function ActionLedger() {
  const [params] = useSearchParams();
  const [agentFilter, setAgentFilter] = useState(params.get("agent_name") || "");
  const subjectType = params.get("subject_type") || "";
  const subjectId = params.get("subject_id") || "";

  const agents = useAgents();
  const ledger = useLedger({
    agent_name: agentFilter || undefined,
    limit: 50,
  });
  const supportRate = useOverrideRate("support", 30);
  const rcaRate = useOverrideRate("rca", 30);
  const qualityRate = useOverrideRate("quality", 30);

  const filteredRows = useMemo(() => {
    const rows = ledger.data?.rows || [];
    if (!subjectType && !subjectId) return rows;
    return rows.filter(
      (r) =>
        (!subjectType || r.subject_type === subjectType) &&
        (!subjectId || r.subject_id === subjectId),
    );
  }, [ledger.data?.rows, subjectType, subjectId]);

  const highlightId = useMemo(() => {
    if (!subjectType && !subjectId) return null;
    const match = (ledger.data?.rows || []).find(
      (r) =>
        (!subjectType || r.subject_type === subjectType) &&
        (!subjectId || r.subject_id === subjectId),
    );
    return match?.ledger_id || null;
  }, [ledger.data?.rows, subjectType, subjectId]);

  useEffect(() => {
    if (!highlightId) return;
    const el = document.getElementById(`ledger-row-${highlightId}`);
    el?.scrollIntoView({ behavior: "smooth", block: "center" });
  }, [highlightId, ledger.data]);

  return (
    <div className="action-ledger rs-route-page">
      <header className="page-head rs-page-head">
        <div>
          <h1 className="page-title">Action Ledger</h1>
          <p className="page-sub">
            Every agent decision, every override. The audit trail that
            wins enterprise deals.
          </p>
        </div>
      </header>

      {(subjectType || subjectId) && (
        <p className="qi-legacy-banner" role="status">
          Filtered to {subjectType || "any type"}:{subjectId || "—"}
          {filteredRows.length === 0 && ledger.data ? " — no matching row in recent history." : ""}
        </p>
      )}

      <div className="kpi-row">
        <KpiTile
          label="Support · 30d override"
          value={
            supportRate.data
              ? `${(supportRate.data.override_rate * 100).toFixed(1)}%`
              : "—"
          }
          hint={`${supportRate.data?.total_decisions ?? "—"} decisions`}
        />
        <KpiTile
          label="RCA · 30d override"
          value={
            rcaRate.data
              ? `${(rcaRate.data.override_rate * 100).toFixed(1)}%`
              : "—"
          }
          hint={`${rcaRate.data?.total_decisions ?? "—"} decisions`}
        />
        <KpiTile
          label="Quality · 30d override"
          value={
            qualityRate.data
              ? `${(qualityRate.data.override_rate * 100).toFixed(1)}%`
              : "—"
          }
          hint={`${qualityRate.data?.total_decisions ?? "—"} decisions`}
        />
      </div>

      <div className="ledger-grid">
        <section className="agents-panel">
          <h2>Agents</h2>
          {agents.isLoading && <LoadingState label="Loading agents…" />}
          {agents.error && (
            <ErrorState error={agents.error} onRetry={() => agents.refetch()} />
          )}
          {agents.data && (
            <div className="agents-list">
              {agents.data.agents.map((a) => (
                <AgentPersonnelCard
                  key={a.name}
                  agent={a}
                  expanded={true}
                />
              ))}
            </div>
          )}
        </section>

        <section className="ledger-panel">
          <div className="ledger-controls">
            <h2>Recent decisions</h2>
            <label className="filter">
              <span>Agent</span>
              <select
                value={agentFilter}
                onChange={(e) => setAgentFilter(e.target.value)}
              >
                <option value="">all</option>
                <option value="support">support</option>
                <option value="rca">rca</option>
                <option value="quality">quality</option>
              </select>
            </label>
          </div>
          {ledger.isLoading && <LoadingState label="Loading ledger…" />}
          {ledger.error && (
            <ErrorState error={ledger.error} onRetry={() => ledger.refetch()} />
          )}
          {ledger.data && filteredRows.length === 0 && (
            <EmptyState label="No decisions match this filter." />
          )}
          {ledger.data && filteredRows.length > 0 && (
            <div className="ledger-stream">
              {filteredRows.map((row) => (
                <LedgerRow
                  key={row.ledger_id}
                  row={row}
                  highlighted={row.ledger_id === highlightId}
                />
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}