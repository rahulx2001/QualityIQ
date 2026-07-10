import { useState } from "react";
import { useLlmProviders, useSaveLlmProvider, useTestLlmProvider } from "../hooks";
import { LoadingState, ErrorState } from "../components/StateViews";

const PROVIDER_HINTS = {
  claude: "sk-ant-…",
  glm: "nvapi-…",
  openrouter: "sk-or-…",
};

export function AIProviderSettings() {
  const providers = useLlmProviders();
  const saveProvider = useSaveLlmProvider();
  const testProvider = useTestLlmProvider();

  const [drafts, setDrafts] = useState({});
  const [status, setStatus] = useState(null);

  if (providers.isLoading) return <LoadingState label="Loading AI providers…" />;
  if (providers.error) {
    return <ErrorState error={providers.error} onRetry={() => providers.refetch()} />;
  }

  const list = providers.data?.providers || [];

  function draftFor(id, fallback = {}) {
    return drafts[id] || fallback;
  }

  function setDraft(id, patch) {
    setDrafts((prev) => ({ ...prev, [id]: { ...draftFor(id), ...patch } }));
  }

  async function handleSave(provider) {
    const draft = draftFor(provider.id, {
      model: provider.model,
      base_url: provider.base_url || "",
    });
    setStatus(null);
    try {
      await saveProvider.mutateAsync({
        providerId: provider.id,
        model: draft.model,
        api_key: draft.api_key || undefined,
        base_url: draft.base_url || undefined,
        set_active: true,
      });
      setStatus({ tone: "good", text: `${provider.display_name} saved and set active.` });
      setDraft(provider.id, { api_key: "" });
      providers.refetch();
    } catch (err) {
      setStatus({ tone: "bad", text: err.message || "Save failed" });
    }
  }

  async function handleTest(provider) {
    const draft = draftFor(provider.id, {
      model: provider.model,
      base_url: provider.base_url || "",
    });
    setStatus(null);
    try {
      const result = await testProvider.mutateAsync({
        providerId: provider.id,
        model: draft.model,
        api_key: draft.api_key || undefined,
        base_url: draft.base_url || undefined,
      });
      setStatus({
        tone: result.ok ? "good" : "bad",
        text: result.ok
          ? `Connected — ${result.message} (${result.model})`
          : `Test failed for ${provider.display_name}`,
      });
    } catch (err) {
      setStatus({ tone: "bad", text: err.message || "Connection test failed" });
    }
  }

  return (
    <div className="ml-status rs-route-page">
      <header className="page-head rs-page-head">
        <div>
          <h1 className="page-title">AI Provider</h1>
          <p className="page-sub">
            Choose which LLM powers SkewAI and RCA narration. Keys stay on your server —
            never in the browser after save.
          </p>
        </div>
      </header>

      {status && (
        <p className={`auth-message auth-message--${status.tone === "good" ? "success" : "error"}`} role="status">
          {status.text}
        </p>
      )}

      <p className="page-sub">
        Daily budget cap: <strong>${providers.data?.daily_budget_usd?.toFixed(2)}</strong> ·
        Active: <code className="mono">{providers.data?.active_provider_id}</code>
      </p>

      <div className="connectors-grid">
        {list.map((provider) => {
          const draft = draftFor(provider.id, {
            model: provider.model || provider.default_model,
            base_url: provider.base_url || provider.default_base_url || "",
          });
          const isActive = provider.is_active;

          return (
            <article
              key={provider.id}
              className={`connector-card${isActive ? " connector-card--active" : ""}`}
            >
              <div className="connector-card__head">
                <h2>{provider.display_name}</h2>
                <span className={`status-pill ${provider.configured ? "good" : "warn"}`}>
                  {isActive ? "Active" : provider.configured ? "Ready" : "Not configured"}
                </span>
              </div>
              <p className="page-sub">{provider.description}</p>
              <p className="page-sub">
                Source: <code className="mono">{provider.source}</code>
                {provider.api_key_masked ? (
                  <> · Key: <code className="mono">{provider.api_key_masked}</code></>
                ) : null}
              </p>

              <label className="auth-field">
                <span>Model</span>
                <input
                  type="text"
                  value={draft.model || ""}
                  onChange={(e) => setDraft(provider.id, { model: e.target.value })}
                  placeholder={provider.default_model}
                />
              </label>

              {(provider.id === "glm" || provider.id === "openrouter") && (
                <label className="auth-field">
                  <span>Base URL</span>
                  <input
                    type="url"
                    value={draft.base_url || ""}
                    onChange={(e) => setDraft(provider.id, { base_url: e.target.value })}
                    placeholder={provider.default_base_url || ""}
                  />
                </label>
              )}

              <label className="auth-field">
                <span>API key {provider.api_key_masked ? "(leave blank to keep)" : ""}</span>
                <input
                  type="password"
                  autoComplete="off"
                  value={draft.api_key || ""}
                  onChange={(e) => setDraft(provider.id, { api_key: e.target.value })}
                  placeholder={PROVIDER_HINTS[provider.id] || "Paste API key"}
                />
              </label>

              <div className="auth-row" style={{ marginTop: "0.75rem" }}>
                <button
                  type="button"
                  className="btn btn--secondary btn--sm"
                  disabled={testProvider.isPending}
                  onClick={() => handleTest(provider)}
                >
                  Test connection
                </button>
                <button
                  type="button"
                  className="btn btn--primary btn--sm"
                  disabled={saveProvider.isPending}
                  onClick={() => handleSave(provider)}
                >
                  Save &amp; use
                </button>
              </div>
            </article>
          );
        })}
      </div>
    </div>
  );
}