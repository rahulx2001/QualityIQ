// DecisionCard — renders an agent's decision with the payload,
// citations, and a one-click override button. This is the
// component that delivers the architecture's "click-to-verify"
// anti-hallucination contract.

import { useState } from "react";
import { Link } from "react-router-dom";
import { TierBadge } from "./TierBadge";
import { SeverityChip } from "./SeverityChip";
import { EvidenceChain } from "./EvidenceChain";
import { useAgentOverride } from "../hooks";

export function DecisionCard({ decision, defaultExpanded = false, onClose, onOverride }) {
  const override = useAgentOverride(decision.agent_name);
  const [showOverride, setShowOverride] = useState(false);
  const [reason, setReason] = useState("");

  if (!decision) return null;

  const sev = decision.payload?.severity?.severity;
  const symptoms = decision.payload?.symptoms?.symptoms;
  const reply = decision.payload?.draft_reply;
  const narrative = decision.payload?.narrative;
  const recommended = decision.payload?.recommended_fix;
  const topAlerts = decision.payload?.alerts;

  async function submitOverride() {
    if (!reason.trim()) return;
    await override.mutateAsync({ ledgerId: decision.ledger_id, reason });
    setShowOverride(false);
    setReason("");
    onOverride?.();
  }

  return (
    <div className="decision-card rs-decision-card">
      <header className="decision-card-header">
        <div className="decision-card-id">
          <code className="mono">ledger:{decision.ledger_id.slice(0, 8)}…</code>
          <TierBadge tier={decision.tier_at_decision} />
          {typeof decision.confidence === "number" && (
            <span className="conf-pill">conf {(decision.confidence * 100).toFixed(0)}%</span>
          )}
        </div>
        <div className="decision-card-meta">
          <span>{decision.agent_name}</span>
          <span className="dot">·</span>
          <span>{decision.workflow}</span>
          <span className="dot">·</span>
          <span className="mono">{decision.subject_type}:{decision.subject_id}</span>
        </div>
      </header>

      <div className="decision-card-body">
        {sev && (
          <div className="kv">
            <span className="k">Severity</span>
            <SeverityChip severity={sev} />
            <span className="v">score {decision.payload.severity.score}</span>
          </div>
        )}

        {symptoms && symptoms.length > 0 && (
          <div className="kv">
            <span className="k">Symptoms</span>
            <div className="chips">
              {symptoms.map((s) => (
                <span key={s} className="chip">{s}</span>
              ))}
            </div>
          </div>
        )}

        {reply && (
          <div className="reply-block">
            <label className="k">AI reply draft</label>
            <textarea
              className="reply-textarea"
              defaultValue={reply}
              rows={4}
              readOnly
            />
          </div>
        )}

        {narrative && (
          <div className="narrative">
            <label className="k">Narrative</label>
            <p>{narrative}</p>
            {recommended && (
              <p className="rec-fix">
                <strong>Recommended fix:</strong> {recommended}
              </p>
            )}
          </div>
        )}

        {Array.isArray(topAlerts) && topAlerts.length > 0 && (
          <div className="alerts-list">
            <label className="k">Top alerts</label>
            {topAlerts.slice(0, 5).map((a, i) => (
              <div key={i} className="alert-row">
                <code className="mono">{a.product_sku}/{a.component}/{a.region}</code>
                <span>·</span>
                <span>{a.ticket_count} tickets</span>
                {a.spike_ratio != null && <span>· <b>{a.spike_ratio}×</b> spike</span>}
                {a.ml_reason && <span className="ml-reason">{a.ml_reason}</span>}
              </div>
            ))}
          </div>
        )}

        <EvidenceChain citations={decision.citations} />

        {decision.rationale && (
          <details className="rationale" open={defaultExpanded}>
            <summary>Rationale</summary>
            <p>{decision.rationale}</p>
          </details>
        )}
      </div>

      <footer className="decision-card-footer">
        {onClose && (
          <button className="btn btn-primary" onClick={onClose}>
            ✓ Approve &amp; Close
          </button>
        )}
        <button
          className="btn btn-ghost"
          onClick={() => setShowOverride((s) => !s)}
        >
          ✎ Override
        </button>
        <Link
          className="btn btn-link mono"
          to={`/ledger?subject_type=${encodeURIComponent(decision.subject_type)}&subject_id=${encodeURIComponent(decision.subject_id)}`}
        >
          view in ledger →
        </Link>
      </footer>

      {showOverride && (
        <div className="override-form">
          <label>Override reason (required)</label>
          <input
            className="override-input"
            placeholder="e.g. severity feels too low; needs engineering review"
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            autoFocus
          />
          <div className="override-actions">
            <button className="btn btn-ghost" onClick={() => setShowOverride(false)}>
              Cancel
            </button>
            <button
              className="btn btn-danger"
              disabled={!reason.trim() || override.isPending}
              onClick={submitOverride}
            >
              {override.isPending ? "Recording…" : "Record override"}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
