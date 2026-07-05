import { ExternalLink, FileSearch, Link2 } from "lucide-react";
import { Link } from "react-router-dom";

// EvidenceChain — renders the click-to-verify citation list for an
// agent decision. Each citation is a link to the source ticket,
// cluster, or ledger row.

function citationHref(c) {
  if (!c?.ref) return null;
  const ref = String(c.ref);
  if (ref.startsWith("ledger:") || ref.startsWith("cluster:") || ref.startsWith("ticket:")) {
    const id = ref.split(":").slice(1).join(":");
    const type = ref.split(":")[0];
    return `/ledger?subject_type=${encodeURIComponent(type)}&subject_id=${encodeURIComponent(id)}`;
  }
  if (/^\d{7,}$/.test(ref)) {
    return `https://www.nhtsa.gov/vehiclecomplaints?complaintId=${encodeURIComponent(ref)}`;
  }
  return null;
}

export function EvidenceChain({ citations = [] }) {
  if (!citations || citations.length === 0) {
    return (
      <div className="evidence rs-evidence">
        <label className="k">
          <FileSearch size={13} aria-hidden="true" />
          Evidence
        </label>
        <p className="muted rs-evidence-empty">No citations attached to this decision.</p>
      </div>
    );
  }
  return (
    <div className="evidence rs-evidence">
      <label className="k">
        <Link2 size={13} aria-hidden="true" />
        Evidence (click to verify)
      </label>
      <ul className="evidence-list">
        {citations.map((c, i) => {
          const href = citationHref(c);
          const external = href?.startsWith("http");
          return (
            <li key={i} className="evidence-item rs-evidence-item">
              <span className="evidence-type">{c.type || "ref"}</span>
              <div className="rs-evidence-item__main">
                {href ? (
                  external ? (
                    <a className="evidence-link mono" href={href} target="_blank" rel="noopener noreferrer">
                      {c.ref}
                      <ExternalLink size={11} aria-hidden="true" />
                    </a>
                  ) : (
                    <Link className="evidence-link mono" to={href}>
                      {c.ref}
                    </Link>
                  )
                ) : (
                  <span className="evidence-link mono">{c.ref}</span>
                )}
                {c.label && <span className="evidence-label">{c.label}</span>}
                {c.match && (
                  <span className="evidence-match">
                    “{String(c.match).slice(0, 80)}…”
                  </span>
                )}
              </div>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
