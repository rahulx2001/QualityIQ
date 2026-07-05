// ServiceHealth — Head of Service KPIs. Repeat-visit rate,
// first-time-fix, SLA breaches, MTTR. In v2 these come from
// warehouse aggregates; in v2.1 from the Paper Twin view.

import { KpiTile } from "../components/KpiTile";
import { useClusters, useLedger, useMlStatus } from "../hooks";
import { LoadingState } from "../components/StateViews";

export function ServiceHealth() {
  const clusters = useClusters({ limit: 200 });
  const ledger = useLedger({ limit: 50 });
  const ml = useMlStatus();

  const tickets = clusters.data?.clusters || [];
  const total = tickets.reduce((a, c) => a + (c.ticket_count || 0), 0);
  const critical = tickets
    .filter((c) => c.severity === "Critical")
    .reduce((a, c) => a + (c.ticket_count || 0), 0);
  const repeats = tickets.filter((c) => c.is_repeat).length;

  return (
    <div className="service-health rs-route-page">
      <header className="page-head rs-page-head">
        <div>
          <h1 className="page-title">Service Health</h1>
          <p className="page-sub">
            Head of Service · repeat-visit rate, first-time-fix, SLA
            breaches.
          </p>
        </div>
      </header>

      <div className="kpi-row">
        <KpiTile
          label="Cluster ticket volume"
          value={total.toLocaleString()}
          hint={`across ${tickets.length} clusters`}
        />
        <KpiTile
          label="Critical share"
          value={total > 0 ? `${((critical / total) * 100).toFixed(1)}%` : "—"}
          hint={`${critical} critical`}
        />
        <KpiTile
          label="Repeat clusters"
          value={repeats}
        />
        <KpiTile
          label="Recent ledger rows"
          value={ledger.data?.rows?.length ?? "—"}
          hint="latest agent decisions (limit 50)"
        />
      </div>

      {ml.isLoading && <LoadingState label="Loading ML status…" />}
      {ml.data && (
        <div className="ml-summary">
          <h2>What the agents are using</h2>
          <ul>
            {Object.entries(ml.data).map(([k, v]) => (
              <li key={k}>
                <code className="mono">{k}</code>:{" "}
                <code className="mono">{v.active_implementation}</code>{" "}
                {v.artifact_exists ? <em>(artifact on disk)</em> : <em>(fallback)</em>}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
