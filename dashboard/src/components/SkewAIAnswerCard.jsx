import { Check, ExternalLink, ShieldAlert } from "lucide-react";
import { Link } from "react-router-dom";
import { actionRoute } from "../lib/skewaiResponses";

function CitationLink({ citation }) {
  return (
    <a
      href={citation.href}
      target="_blank"
      rel="noopener noreferrer"
      className="rcai-cite-link"
    >
      {citation.type === "recall" ? `recall ${citation.id}` : `ODI ${citation.id}`}
      <ExternalLink size={10} />
    </a>
  );
}

export function SkewAIAnswerCardSkeleton() {
  return (
    <div className="rcai-answer-card rcai-answer-card--skeleton" aria-hidden="true">
      <div className="rcai-skel-line rcai-skel-line--wide" />
      <div className="rcai-skel-line" />
      <div className="rcai-skel-line rcai-skel-line--short" />
      <div className="rcai-evidence-block">
        <div className="rcai-skel-label" />
        {[1, 2, 3, 4].map((i) => (
          <div key={i} className="rcai-evidence-row rcai-evidence-row--skel">
            <div className="rcai-skel-line rcai-skel-line--tiny" />
            <div className="rcai-skel-line rcai-skel-line--med" />
          </div>
        ))}
      </div>
      <div className="rcai-skel-cites">
        <div className="rcai-skel-pill" />
        <div className="rcai-skel-pill" />
        <div className="rcai-skel-pill" />
      </div>
    </div>
  );
}

export function SkewAIAnswerCard({ data, preview = false }) {
  if (data.refused) {
    return (
      <div className="rcai-answer-card rcai-answer-card--refused">
        <div className="rcai-refused-head">
          <ShieldAlert size={16} />
          <span>Out of scope</span>
        </div>
        <p className="rcai-narrative">{data.narrative}</p>
        <p className="rcai-refused-reason">{data.refusalReason}</p>
        {data.suggestions?.length > 0 && (
          <div className="rcai-refused-suggestions">
            <span>Try instead:</span>
            <ul>
              {data.suggestions.map((s) => (
                <li key={s}>{s}</li>
              ))}
            </ul>
          </div>
        )}
      </div>
    );
  }

  const meta = data.meta || {};
  const shown = meta.citationsShown ?? data.citations?.length ?? 0;
  const total = meta.citationsTotal ?? data.citations?.length ?? 0;

  return (
    <div className={`rcai-answer-card${preview ? " rcai-answer-card--preview" : ""}`}>
      {preview && <span className="rcai-preview-tag">Illustrative example · not live data</span>}

      <div className="rcai-answer-section">
        <h5 className="rcai-answer-label">Narrative</h5>
        <p className="rcai-narrative">{data.narrative}</p>
        <span className="rcai-answer-source">LLM narrates · numbers from DB</span>
      </div>

      {data.evidenceRows?.length > 0 && (
        <div className="rcai-evidence-block">
          <h5 className="rcai-answer-label">Evidence (DB computed)</h5>
          <div className="rcai-evidence-table">
            {data.evidenceRows.map((row) => (
              <div key={row.label} className="rcai-evidence-row">
                <span className="rcai-evidence-row-label">{row.label}</span>
                <span className={`rcai-evidence-row-value${row.highlight ? " rcai-evidence-row-value--hi" : ""}`}>
                  {row.link ? (
                    <a href={row.link.href} target="_blank" rel="noopener noreferrer" className="rcai-inline-link">
                      {row.link.id || row.value}
                      <ExternalLink size={10} />
                    </a>
                  ) : (
                    row.value
                  )}
                  {row.sub && <em className="rcai-evidence-sub">{row.sub}</em>}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {data.chain?.length > 0 && (
        <div className="rcai-chain-block">
          <h5 className="rcai-answer-label">Timeline chain</h5>
          <ol className="rcai-chain-list">
            {data.chain.map((item, i) => (
              <li key={i}>
                <strong>{item.step}</strong>
                <span>{item.detail}</span>
              </li>
            ))}
          </ol>
        </div>
      )}

      {data.citations?.length > 0 && (
        <div className="rcai-cites-block">
          <span className="rcai-cites-label">Cited:</span>
          <div className="rcai-cites-row">
            {data.citations.slice(0, 4).map((c) => (
              <CitationLink key={c.id} citation={c} />
            ))}
            {data.moreCitations > 0 && (
              <span className="rcai-cites-more">+{data.moreCitations} more</span>
            )}
          </div>
        </div>
      )}

      {!preview && (
        <div className="rcai-verify-line">
          <Check size={12} />
          <span>
            {shown} citation{shown !== 1 ? "s" : ""} shown
            {total > shown ? ` · ${total} in response` : ""}
            {meta.cached ? " · cached" : ""}
          </span>
        </div>
      )}

      {data.actions?.length > 0 && !preview && (
        <div className="rcai-next-actions">
          {data.actions.map((action) => {
            const href = actionRoute(action);
            if (href.startsWith("http")) {
              return (
                <a
                  key={action}
                  href={href}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="rcai-action-chip"
                >
                  {action}
                </a>
              );
            }
            return (
              <Link key={action} to={href} className="rcai-action-chip">
                {action}
              </Link>
            );
          })}
        </div>
      )}
    </div>
  );
}