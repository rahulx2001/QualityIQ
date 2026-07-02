// ExecutiveBrief — the exec surface. The "3 things to act on this
// week" view + the omnibox (rendered globally by the AppShell).
// In v2 it pulls from the latest ledger decisions; in v1.1 it
// runs the Executive Agent.

import { useMemo } from "react";
import { KpiTile } from "../components/KpiTile";
import { SeverityChip } from "../components/SeverityChip";
import { LedgerRow } from "../components/LedgerRow";
import { LoadingState, ErrorState } from "../components/StateViews";
import { useLedger, useQualityAlerts, useClusters } from "../hooks";

function todayIso() {
  return new Date().toISOString().slice(0, 10);
}

export function ExecutiveBrief() {
  const ledger = useLedger({ limit: 50 });
  const alerts = useQualityAlerts({
    window_days: 60,
    baseline_days: 180,
    reference_date: todayIso(),
  });
  const clusters = useClusters({ limit: 20 });

  const top3 = useMemo(() => {
    const acts = [];
    // First: top same-batch alert
    if (alerts.data?.alerts?.[0]) {
      const a = alerts.data.alerts[0];
      acts.push({
        kind: "quality_alert",
        title: `Same-batch spike: ${a.product_sku} / ${a.component} / ${a.region}`,
        body: `${a.ticket_count} tickets, ${a.spike_ratio}× the 12-mo baseline. ${a.ml_reason || ""}`,
        href: `/quality?product_sku=${a.product_sku}&component=${encodeURIComponent(a.component)}&region=${a.region}`,
      });
    }
    // Second + third: highest-confidence recent decisions
    const decs = (ledger.data?.rows || [])
      .filter((r) => r.rationale)
      .slice(0, 4);
    decs.slice(0, 2).forEach((d) => {
      acts.push({
        kind: "agent_decision",
        title: `${d.agent_name}/${d.workflow}`,
        body: d.rationale,
        href: `/ledger?subject_type=${d.subject_type}&subject_id=${d.subject_id}`,
      });
    });
    return acts.slice(0, 3);
  }, [alerts.data, ledger.data]);

  return (
    <div className="exec-brief rs-route-page">
      <header className="page-head rs-page-head">
        <div>
          <h1 className="page-title">Executive Brief</h1>
          <p className="page-sub">
            3 things to act on this week, drawn from the live Failure
            Graph.
          </p>
        </div>
      </header>

      <div className="kpi-row">
        <KpiTile
          label="Critical clusters"
          value={clusters.data?.clusters?.filter((c) => c.severity === "Critical").length ?? "—"}
        />
        <KpiTile
          label="Open anomalies"
          value={alerts.data?.alerts?.length ?? "—"}
        />
        <KpiTile
          label="Recent decisions"
          value={ledger.data?.rows?.length ?? "—"}
        />
      </div>

      <section className="three-things">
        <h2>3 things to act on this week</h2>
        {ledger.isLoading || alerts.isLoading ? (
          <LoadingState label="Synthesizing the brief…" />
        ) : top3.length === 0 ? (
          <p className="muted">Nothing pressing. Ask the Copilot anything.</p>
        ) : (
          <ol className="three-list">
            {top3.map((t, i) => (
              <li key={i} className="three-item">
                <span className="three-num">{i + 1}</span>
                <div className="three-body">
                  <a className="three-title" href={`#${t.href}`}>
                    {t.title}
                  </a>
                  <p>{t.body}</p>
                </div>
              </li>
            ))}
          </ol>
        )}
      </section>

      <section className="recent">
        <h2>Latest ledger activity</h2>
        {ledger.isLoading && <LoadingState />}
        {ledger.error && <ErrorState error={ledger.error} onRetry={() => ledger.refetch()} />}
        {ledger.data && (
          <div className="ledger-stream">
            {ledger.data.rows.slice(0, 6).map((row) => (
              <LedgerRow key={row.ledger_id} row={row} />
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
