import { useEffect, useState } from "react";
import { Outlet, useLocation } from "react-router-dom";
import { Sidebar } from "./Sidebar";
import { Topbar } from "./Topbar";
import { ErrorBoundary } from "./ErrorBoundary";
import { CopilotBackdrop } from "./CopilotBackdrop";
import RootCauseAIPanel from "./RootCauseAIPanel";

export function AppShell() {
  const [sidebarActive, setSidebarActive] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [isCopilotOpen, setIsCopilotOpen] = useState(false);
  const [chatLog, setChatLog] = useState([]);
  const [copilotInput, setCopilotInput] = useState("");
  const [autoRunQuery, setAutoRunQuery] = useState(null);
  const location = useLocation();

  useEffect(() => {
    window.scrollTo({ top: 0, behavior: "smooth" });
  }, [location.pathname]);

  const isVisionHome = location.pathname === "/brief" || location.pathname === "/";

  function openCopilot(prompt, { autoRun = false } = {}) {
    setIsCopilotOpen(true);
    if (prompt) {
      setCopilotInput(prompt);
      if (autoRun) setAutoRunQuery(prompt);
    }
  }

  return (
    <div className="shell">
      <Sidebar
        isActive={sidebarActive}
        isCopilotOpen={isCopilotOpen}
        onOpenCopilot={(prompt) => openCopilot(prompt)}
        onMenuClose={() => setSidebarActive(false)}
      />

      <main className="main">
        <Topbar
          onMenuToggle={() => setSidebarActive((prev) => !prev)}
          searchQuery={searchQuery}
          onSearchChange={setSearchQuery}
          onOpenCopilot={(prompt) => openCopilot(prompt, { autoRun: true })}
        />

        <ErrorBoundary>
          {isVisionHome ? (
            <Outlet
              context={{
                onOpenCopilot: (prompt, opts) => openCopilot(prompt, opts),
              }}
            />
          ) : (
            <div className="foreman-page app-outlet">
              <Outlet />
            </div>
          )}
        </ErrorBoundary>
      </main>

      <CopilotBackdrop open={isCopilotOpen} onClose={() => setIsCopilotOpen(false)} />

      <RootCauseAIPanel
        isCopilotOpen={isCopilotOpen}
        setIsCopilotOpen={setIsCopilotOpen}
        chatLog={chatLog}
        setChatLog={setChatLog}
        copilotInput={copilotInput}
        setCopilotInput={setCopilotInput}
        autoRunQuery={autoRunQuery}
        onAutoRunConsumed={() => setAutoRunQuery(null)}
      />
    </div>
  );
}