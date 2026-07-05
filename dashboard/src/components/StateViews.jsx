// Tiny primitives shared across the dashboard. Lean — we deliberately
// do not pull in a full UI library; the design system is the
// existing theme.css.

import { Loader2, Inbox, AlertCircle, RefreshCw } from "lucide-react";

export function LoadingState({ label = "Loading…", hint, inline = false }) {
  return (
    <div
      className={`state-view state-view--loading${inline ? " state-view--inline" : ""}`}
      role="status"
      aria-live="polite"
      aria-busy="true"
    >
      <div className="state-view__icon" aria-hidden="true">
        <Loader2 className="spin" size={22} />
      </div>
      <div className="state-view__body">
        <p className="state-view__title">{label}</p>
        {hint && <p className="state-view__desc">{hint}</p>}
      </div>
    </div>
  );
}

export function EmptyState({ label = "Nothing here yet.", hint, inline = false }) {
  return (
    <div
      className={`state-view state-view--empty${inline ? " state-view--inline" : ""}`}
      role="status"
    >
      <div className="state-view__icon" aria-hidden="true">
        <Inbox size={22} />
      </div>
      <div className="state-view__body">
        <p className="state-view__title">{label}</p>
        {hint && <p className="state-view__desc">{hint}</p>}
      </div>
    </div>
  );
}

export function ErrorState({
  error,
  onRetry,
  label,
  title,
  hint,
  body,
  inline = false,
}) {
  const heading = title || label || "Something went wrong";
  const message = String(body || error?.message || error || "");

  return (
    <div
      className={`state-view state-view--error${inline ? " state-view--inline" : ""}`}
      role="alert"
    >
      <div className="state-view__icon" aria-hidden="true">
        <AlertCircle size={22} />
      </div>
      <div className="state-view__body">
        <p className="state-view__title">{heading}</p>
        {hint && <p className="state-view__desc">{hint}</p>}
        {message ? (
          <pre className="state-view__error-detail">{message}</pre>
        ) : !hint ? (
          <p className="state-view__desc">Try again or check your connection.</p>
        ) : null}
        {onRetry && (
          <button type="button" className="btn btn-ghost" onClick={onRetry}>
            <RefreshCw size={14} aria-hidden="true" />
            Retry
          </button>
        )}
      </div>
    </div>
  );
}