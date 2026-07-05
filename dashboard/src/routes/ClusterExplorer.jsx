// ClusterExplorer — the Quality Engineer's home. The same-batch
// alert banner + the cluster browser + an inline RCA panel when
// a cluster is selected.

import { useEffect, useMemo, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Microscope } from "lucide-react";
import { QualityAlertBanner } from "../components/QualityAlertBanner";
import { DecisionCard } from "../components/DecisionCard";
import { PlaceholderPanel } from "../components/PlaceholderPanel";
import { LoadingState, EmptyState, ErrorState } from "../components/StateViews";
import { SeverityChip } from "../components/SeverityChip";
import { KpiTile } from "../components/KpiTile";
import { useQualityAlerts, useClusters, useAgentDecide } from "../hooks";
import { isLegacyApplianceSku } from "../lib/nhtsaMetrics";
import { NHTSA_DEMO_CLUSTERS } from "../lib/nhtsaDemoData";

function todayIso() {
  return new Date().toISOString().slice(0, 10);
}

function clusterKey(c) {
  return `${c.product_sku}|${c.component}|${c.region}|${c.severity}`;
}

export function ClusterExplorer() {
  const [params] = useSearchParams();
  const [selected, setSelected] = useState(() => {
    const sku = params.get("product_sku");
    const comp = params.get("component");
    const region = params.get("region");
    return sku ? { product_sku: sku, component: comp, region: region } : null;
  });
  const autoRan = useRef(false);

  const alerts = useQualityAlerts({
    window_days: 60,
    baseline_days: 180,
    reference_date: todayIso(),
  });
  const clusters = useClusters({ limit: 50 });
  const rca = useAgentDecide("rca");

  const clusterList = useMemo(
    () => clusters.data?.clusters ?? [],
    [clusters.data?.clusters],
  );
  const legacyWarehouse = clusterList.some((c) => isLegacyApplianceSku(c.product_sku));
  const displayClusters = useMemo(
    () =>
      legacyWarehouse || clusterList.length === 0 ? NHTSA_DEMO_CLUSTERS : clusterList,
    [legacyWarehouse, clusterList],
  );

  async function onAnalyzeCluster(cluster) {
    setSelected(cluster);
    await rca.mutateAsync({ cluster });
  }

  useEffect(() => {
    if (autoRan.current || !selected || clusters.isLoading) return;
    const match = displayClusters.find(
      (c) =>
        c.product_sku === selected.product_sku &&
        (selected.component ? c.component === selected.component : true) &&
        (selected.region ? c.region === selected.region : true),
    );
    if (match && !rca.data && !rca.isPending) {
      autoRan.current = true;
      queueMicrotask(() => {
        rca.mutateAsync({ cluster: match });
      });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [clusters.isLoading, displayClusters, selected]);

  return (
    <div className="cluster-explorer rs-route-page">
      <header className="page-head rs-page-head">
        <div>
          <h1 className="page-title">Cluster Explorer</h1>
          <p className="page-sub">
            NHTSA defect clusters · same-batch spikes, RCA drill-down, investigation cases.
          </p>
        </div>
      </header>

      {legacyWarehouse && (
        <p className="qi-legacy-banner" role="status">
          Warehouse contains legacy appliance data — showing NHTSA sample clusters for demo.
        </p>
      )}

      <QualityAlertBanner
        alerts={alerts.data?.alerts || []}
        loading={alerts.isLoading}
      />

      <div className="kpi-row">
        <KpiTile
          label="Anomalies firing"
          value={alerts.data?.alerts?.length ?? "—"}
          hint="60d window, 180d baseline"
        />
        <KpiTile
          label="Clusters"
          value={displayClusters.length}
          hint="(vehicle, component, region, severity)"
        />
        <KpiTile
          label="Top spike"
          value={
            alerts.data?.alerts?.[0]
              ? `${alerts.data.alerts[0].spike_ratio}×`
              : "—"
          }
          hint={alerts.data?.alerts?.[0]?.product_sku || ""}
        />
      </div>

      <div className="explorer-grid">
        <section className="cluster-list">
          <h2>Clusters</h2>
          {clusters.isLoading && <LoadingState label="Loading clusters…" />}
          {clusters.error && (
            <ErrorState error={clusters.error} onRetry={() => clusters.refetch()} />
          )}
          {!clusters.isLoading && displayClusters.length === 0 && (
            <EmptyState label="No clusters found." />
          )}
          {displayClusters.length > 0 && (
            <table className="cluster-table">
              <thead>
                <tr>
                  <th>Product / Component</th>
                  <th>Region</th>
                  <th>Severity</th>
                  <th>Tickets</th>
                  <th>Last seen</th>
                </tr>
              </thead>
              <tbody>
                {displayClusters.map((c) => (
                  <tr
                    key={clusterKey(c)}
                    className={
                      selected &&
                      selected.product_sku === c.product_sku &&
                      selected.component === c.component &&
                      selected.region === c.region
                        ? "active"
                        : ""
                    }
                    onClick={() => onAnalyzeCluster(c)}
                  >
                    <td>
                      <code className="mono">{c.product_sku}</code>
                      <div className="muted">{c.component}</div>
                    </td>
                    <td>{c.region || "—"}</td>
                    <td><SeverityChip severity={c.severity} size="sm" /></td>
                    <td><b>{c.ticket_count}</b></td>
                    <td className="muted">{c.last_seen || "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>

        <section className="rca-panel">
          {!selected && (
            <PlaceholderPanel
              icon={Microscope}
              title="Root cause analysis"
              description="Click a cluster to see the cited root-cause narrative with evidence chain."
              variant="rca"
            />
          )}
          {selected && rca.isPending && (
            <LoadingState label="Asking the RCA Agent…" />
          )}
          {selected && rca.data && (
            <DecisionCard decision={rca.data} defaultExpanded />
          )}
          {selected && rca.error && (
            <ErrorState error={rca.error} onRetry={() => onAnalyzeCluster(selected)} />
          )}
        </section>
      </div>
    </div>
  );
}