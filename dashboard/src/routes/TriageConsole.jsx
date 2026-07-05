// TriageConsole — NHTSA complaint triage inbox.

import { useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { MousePointerClick, Sparkles } from "lucide-react";
import { DecisionCard } from "../components/DecisionCard";
import { PlaceholderPanel } from "../components/PlaceholderPanel";
import { LoadingState, EmptyState, ErrorState } from "../components/StateViews";
import { TierBadge } from "../components/TierBadge";
import { SeverityChip } from "../components/SeverityChip";
import { useClusters, useAgentDecide, useCloseTicket } from "../hooks";
import { isLegacyApplianceSku, isNhtsaCohortData } from "../lib/nhtsaMetrics";
import { buildNhtsaDemoTickets } from "../lib/nhtsaDemoData";

function pickLiveTickets(clusters) {
  return clusters.slice(0, 8).map((c, i) => ({
    id: `ODI-${(11458000 + i).toString()}`,
    severity: c.severity || "Medium",
    product_name: c.product_name || c.product_sku,
    component: c.component,
    region: c.region || "—",
    age: `${(i + 1) * 3}m ago`,
    cluster: c,
  }));
}

export function TriageConsole() {
  const [params] = useSearchParams();
  const presetTicket = params.get("ticket_id");
  const [dismissed, setDismissed] = useState([]);
  const [decisionsByTicket, setDecisionsByTicket] = useState({});

  const clusters = useClusters({ limit: 20 });
  const decide = useAgentDecide("support");
  const closeTicket = useCloseTicket();

  const clusterList = useMemo(
    () => clusters.data?.clusters ?? [],
    [clusters.data?.clusters],
  );
  const legacyWarehouse = clusterList.some((c) => isLegacyApplianceSku(c.product_sku));
  const useDemoInbox = !clusterList.length || legacyWarehouse || !isNhtsaCohortData(clusterList);

  const allTickets = useMemo(() => {
    if (useDemoInbox) return buildNhtsaDemoTickets();
    return pickLiveTickets(clusterList);
  }, [useDemoInbox, clusterList]);

  const sampleTickets = allTickets.filter((t) => !dismissed.includes(t.id));

  const presetSelected = useMemo(() => {
    if (presetTicket && allTickets.some((t) => t.id === presetTicket)) return presetTicket;
    return null;
  }, [presetTicket, allTickets]);
  const [selectedOverride, setSelectedOverride] = useState(null);
  const selected = selectedOverride ?? presetSelected;

  async function onDecide(ticket) {
    const decision = await decide.mutateAsync({
      ticket_id: ticket.id,
      ticket: {
        ticket_id: ticket.id,
        product_sku: ticket.cluster.product_sku,
        product_name: ticket.product_name,
        component: ticket.component,
        region: ticket.region,
        severity: ticket.severity,
        description: `Customer reports ${ticket.component.toLowerCase()} issue on ${ticket.product_name} in ${ticket.region}.`,
        age_months: 6,
        is_repeat: false,
      },
    });
    setDecisionsByTicket((m) => ({ ...m, [ticket.id]: decision }));
  }

  async function onApprove(ticket) {
    const decision = decisionsByTicket[ticket.id];
    if (!decision) return;
    await closeTicket.mutateAsync({
      ticketId: ticket.id,
      ledgerId: decision.ledger_id,
      outcome: { outcome_kind: "ticket.closed" },
    });
    setDismissed((d) => [...d, ticket.id]);
    setSelectedOverride(null);
  }

  function onOverrideComplete(ticket) {
    setDismissed((d) => [...d, ticket.id]);
    setSelectedOverride(null);
  }

  const selectedTicket = sampleTickets.find((t) => t.id === selected);
  const decision = selectedTicket ? decisionsByTicket[selectedTicket.id] : null;

  return (
    <div className="triage-console rs-route-page">
      <header className="page-head rs-page-head">
        <div>
          <h1 className="page-title">Triage Console</h1>
          <p className="page-sub">
            NHTSA complaint triage · every case is investigated, cited, and audit-logged.
          </p>
        </div>
        <TierBadge tier="autonomous" />
      </header>

      {useDemoInbox && (
        <p className="qi-legacy-banner" role="status">
          {legacyWarehouse
            ? "Legacy appliance warehouse detected — showing NHTSA sample inbox."
            : "Sample NHTSA inbox — connect vehicle warehouse for live complaints."}
        </p>
      )}

      {presetTicket && !allTickets.some((t) => t.id === presetTicket) && (
        <p className="qi-legacy-banner" role="status">
          No complaint found for ID <code>{presetTicket}</code>. Try an ODI ID from the sample inbox.
        </p>
      )}

      <div className="triage-grid">
        <aside className="inbox">
          <div className="inbox-head">
            <h2>Inbox</h2>
            <span className="rs-count-badge">{sampleTickets.length} tickets</span>
          </div>
          {clusters.isLoading && <LoadingState label="Loading inbox…" />}
          {clusters.error && (
            <ErrorState error={clusters.error} onRetry={() => clusters.refetch()} />
          )}
          {!clusters.isLoading && sampleTickets.length === 0 && (
            <EmptyState label="No tickets in the inbox." />
          )}
          <ul className="ticket-list">
            {sampleTickets.map((t) => (
              <li
                key={t.id}
                className={`ticket-row rs-ticket-row ticket-row--${String(t.severity || "medium").toLowerCase()} ${selected === t.id ? "active" : ""}`}
                onClick={() => setSelectedOverride(t.id)}
              >
                <SeverityChip severity={t.severity} size="sm" />
                <div className="ticket-row-main">
                  <code className="mono">{t.id}</code>
                  <span className="ticket-row-sub">
                    {t.product_name} / {t.component}
                  </span>
                </div>
                <span className="ticket-row-meta">
                  {t.region} · {t.age}
                </span>
              </li>
            ))}
          </ul>
        </aside>

        <section className="ticket-panel">
          {!selectedTicket && (
            <PlaceholderPanel
              icon={MousePointerClick}
              title="Select a ticket"
              description="The AI panel appears here. Every action is written to the Action Ledger."
              variant="triage"
            />
          )}

          {selectedTicket && !decision && !decide.error && (
            <div className="run-prompt rs-run-prompt">
              <div className="rs-run-prompt__badge">
                <Sparkles size={14} aria-hidden="true" />
                Ready for triage
              </div>
              <h2>
                <code className="mono">{selectedTicket.id}</code>
              </h2>
              <p className="muted">
                {selectedTicket.product_name} / {selectedTicket.component} / {selectedTicket.region} · severity {selectedTicket.severity}
              </p>
              <button
                className="btn btn-primary rs-cta-pulse"
                onClick={() => onDecide(selectedTicket)}
                disabled={decide.isPending}
              >
                {decide.isPending ? "Asking the Support Agent…" : "Run AI triage"}
              </button>
            </div>
          )}

          {decide.error && selectedTicket && (
            <ErrorState error={decide.error} onRetry={() => onDecide(selectedTicket)} />
          )}

          {selectedTicket && decision && (
            <DecisionCard
              decision={decision}
              defaultExpanded
              onClose={() => onApprove(selectedTicket)}
              onOverride={() => onOverrideComplete(selectedTicket)}
            />
          )}
        </section>
      </div>
    </div>
  );
}