// MlStatus — the operator view of what's running. Shows the
// active implementation on each ML seam and where the artifact
// lives. The "what changed" view for when a model is swapped in.

import { useMlStatus } from "../hooks";
import { LoadingState, ErrorState } from "../components/StateViews";

function StatusPill({ exists, impl }) {
  const tone = exists ? "good" : impl.includes("rules") || impl.includes("hash") ? "neutral" : "warn";
  const label = exists ? "ML live" : impl.includes("rules") || impl.includes("hash") ? "rules" : "missing";
  return <span className={`status-pill ${tone}`}>{label}</span>;
}

export function MlStatus() {
  const ml = useMlStatus();

  return (
    <div className="ml-status rs-route-page">
      <header className="page-head rs-page-head">
        <div>
          <h1 className="page-title">ML Runtime</h1>
          <p className="page-sub">
            Which implementation is currently running on each seam.
            Drop a model in <code>models/</code> and the factory picks
            it up automatically.
          </p>
        </div>
      </header>

      {ml.isLoading && <LoadingState label="Loading ML status…" />}
      {ml.error && <ErrorState error={ml.error} onRetry={() => ml.refetch()} />}
      {ml.data && (
        <table className="ml-table">
          <thead>
            <tr>
              <th>Seam</th>
              <th>Active implementation</th>
              <th>Status</th>
              <th>Artifact path</th>
              <th>Env override</th>
            </tr>
          </thead>
          <tbody>
            {Object.entries(ml.data).map(([kind, info]) => (
              <tr key={kind}>
                <td><b>{kind}</b></td>
                <td><code className="mono">{info.active_implementation}</code></td>
                <td>
                  <StatusPill
                    exists={info.artifact_exists}
                    impl={info.active_implementation}
                  />
                </td>
                <td><code className="mono">{info.artifact_path}</code></td>
                <td><code className="mono">{info.env_override}</code></td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
