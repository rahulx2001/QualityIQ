// LedgerRow — one row of the action ledger. Shows agent/workflow/
// subject, the tier badge, the rationale (expandable), and an
// override marker.

import { TierBadge } from "./TierBadge";
import { SeverityChip } from "./SeverityChip";

function timeAgo(iso) {
  if (!iso) return "—";
  const t = new Date(iso).getTime();
  const sec = Math.max(0, (Date.now() - t) / 1000);
  if (sec < 60) return `${sec.toFixed(0)}s ago`;
  if (sec < 3600) return `${(sec / 60).toFixed(0)}m ago`;
  if (sec < 86400) return `${(sec / 3600).toFixed(1)}h ago`;
  return `${(sec / 86400).toFixed(1)}d ago`;
}

export function LedgerRow({ row, highlighted = false }) {
  const sev = row.decision?.severity?.severity;
  return (
    <div
      id={`ledger-row-${row.ledger_id}`}
      className={`ledger-row rs-ledger-row${row.override ? " is-override" : ""}${highlighted ? " ledger-row--highlight" : ""}`}
    >
      <span className="rs-ledger-row__rail" aria-hidden="true" />
      <div className="ledger-line-1">
        <code className="mono">
          {row.agent_name}/{row.workflow}
        </code>
        <TierBadge tier={row.tier_at_decision} />
        <span className="subject mono">
          {row.subject_type}:{row.subject_id}
        </span>
        {typeof row.confidence === "number" && (
          <span className="conf-pill">
            conf {(row.confidence * 100).toFixed(0)}%
          </span>
        )}
        <span className="ts">{timeAgo(row.proposed_at)}</span>
        {row.override ? (
          <span className="override-tag">✗ OVERRIDDEN</span>
        ) : (
          <span className="ok-tag">✓ ok</span>
        )}
      </div>
      {row.rationale && <div className="ledger-rationale">{row.rationale}</div>}
      {row.override_reason && (
        <div className="ledger-override-reason">
          reason: <em>{row.override_reason}</em>
        </div>
      )}
      {sev && (
        <div className="ledger-sev">
          <SeverityChip severity={sev} size="sm" />
        </div>
      )}
    </div>
  );
}
