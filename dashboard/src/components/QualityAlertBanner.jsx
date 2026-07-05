// QualityAlertBanner — the demo-closer ribbon. Surfaces the top
// same-batch spike and offers one-click actions.

import { Flame, X } from "lucide-react";
import { useNavigate } from "react-router-dom";

export function QualityAlertBanner({ alerts = [], loading, onDismiss }) {
  const navigate = useNavigate();
  if (loading) {
    return (
      <div className="alert-banner alert-loading">
        <Flame className="text-amber" /> Loading alerts…
      </div>
    );
  }
  if (!alerts || alerts.length === 0) {
    return (
      <div className="alert-banner alert-quiet">
        ✓ No same-batch anomalies detected.
      </div>
    );
  }
  const top = alerts[0];
  return (
    <div className="alert-banner alert-hot rs-alert-hot">
      <div className="alert-left">
        <Flame className="text-amber" size={18} />
        <div>
          <div className="alert-title">
            Same-batch spike: {top.product_sku} / {top.component} / {top.region}
          </div>
          <div className="alert-meta">
            {top.ticket_count} tickets
            {top.spike_ratio != null && <> · <b>{top.spike_ratio}×</b> the 6-mo baseline</>}
            {top.monthly_baseline != null && <> · baseline {top.monthly_baseline}/mo</>}
          </div>
        </div>
      </div>
      <div className="alert-actions">
        <button
          className="btn btn-primary"
          onClick={() =>
            navigate(
              `/quality?product_sku=${top.product_sku}&component=${encodeURIComponent(
                top.component
              )}&region=${top.region}`
            )
          }
        >
          Open investigation
        </button>
        {onDismiss && (
          <button className="btn btn-ghost" onClick={onDismiss}>
            <X size={14} /> Dismiss
          </button>
        )}
      </div>
    </div>
  );
}
