// AgentConsole — the operator view of the agent ecosystem. Each
// agent's personnel file + a focused decisions log. Mirrors
// `/ledger` but with the agent cards at full width.

import { AgentPersonnelCard } from "../components/AgentPersonnelCard";
import { LedgerRow } from "../components/LedgerRow";
import { LoadingState, ErrorState } from "../components/StateViews";
import { useAgents, useLedger } from "../hooks";

export function AgentConsole() {
  const agents = useAgents();
  const ledger = useLedger({ limit: 30 });

  return (
    <div className="agent-console rs-route-page">
      <header className="page-head rs-page-head">
        <div>
          <h1 className="page-title">Agent Console</h1>
          <p className="page-sub">
            The 8 named agents of the Industrial Intelligence OS. Each
            is a first-class employee with a personnel file, a tier,
            and a performance review.
          </p>
        </div>
      </header>

      <div className="agent-console-grid">
        <section>
          <h2>Personnel files</h2>
          {agents.isLoading && <LoadingState />}
          {agents.error && (
            <ErrorState error={agents.error} onRetry={() => agents.refetch()} />
          )}
          {agents.data && (
            <div className="agents-list">
              {agents.data.agents.map((a) => (
                <AgentPersonnelCard key={a.name} agent={a} expanded={true} />
              ))}
            </div>
          )}
        </section>

        <section>
          <h2>Most recent decisions</h2>
          {ledger.isLoading && <LoadingState />}
          {ledger.error && (
            <ErrorState error={ledger.error} onRetry={() => ledger.refetch()} />
          )}
          {ledger.data && (
            <div className="ledger-stream">
              {ledger.data.rows.map((row) => (
                <LedgerRow key={row.ledger_id} row={row} />
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
