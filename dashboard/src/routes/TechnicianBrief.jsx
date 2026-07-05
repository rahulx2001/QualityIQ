// TechnicianBrief — the mobile-first pre-visit brief. In v2 this
// reads the same Support Agent decision plus the cluster's
// recent resolutions; in v2.1 it pulls from the Technician
// Copilot agent.

import { useParams } from "react-router-dom";
import { useState, useEffect } from "react";
import { DecisionCard } from "../components/DecisionCard";
import { LoadingState, ErrorState } from "../components/StateViews";
import { useAgentDecide, useClusters } from "../hooks";

export function TechnicianBrief() {
  const { ticketId } = useParams();
  const [decision, setDecision] = useState(null);
  const decide = useAgentDecide("support");
  const clusters = useClusters({ limit: 50 });

  useEffect(() => {
    if (!ticketId) return;
    // Synthesize a ticket body from the cluster browser for the demo.
    const c = clusters.data?.clusters?.[0];
    decide
      .mutateAsync({
        ticket_id: ticketId,
        ticket: c
          ? {
              ticket_id: ticketId,
              product_sku: c.product_sku,
              product_name: c.product_name,
              component: c.component,
              region: c.region,
              severity: c.severity,
              description: `Predicted: ${c.component} issue on ${c.product_name} in ${c.region}.`,
              age_months: 8,
              is_repeat: false,
            }
          : { ticket_id: ticketId, description: "Field tech brief." },
      })
      .then(setDecision)
      .catch(() => {});
  }, [ticketId]); // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <div className="tech-brief">
      <header className="page-head">
        <div>
          <h1 className="page-title">Pre-Visit Brief</h1>
          <p className="page-sub">
            Mobile-first · diagnosis, parts, similar past repairs,
            cost estimate, warranty status.
          </p>
        </div>
      </header>

      {decide.isPending && <LoadingState label="Asking the Support Agent…" />}
      {decide.error && (
        <ErrorState error={decide.error} onRetry={() => decide.reset()} />
      )}
      {decision && (
        <div className="tech-stack">
          <DecisionCard decision={decision} defaultExpanded={false} />
        </div>
      )}
    </div>
  );
}
