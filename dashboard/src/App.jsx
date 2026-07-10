// App — root. Sets up TanStack Query, the Router, and the AppShell.

import { QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Route, Routes, Navigate } from "react-router-dom";
import { queryClient } from "./lib/queryClient";
import { getRouterBasename } from "./lib/routerBasename";
import { AppShell } from "./components/AppShell";
import { TriageConsole } from "./routes/TriageConsole";
import { ClusterExplorer } from "./routes/ClusterExplorer";
import { ActionLedger } from "./routes/ActionLedger";
import { AgentConsole } from "./routes/AgentConsole";
import { MlStatus } from "./routes/MlStatus";
import { VisionDashboard } from "./routes/VisionDashboard";
import { ServiceHealth } from "./routes/ServiceHealth";
import { TechnicianBrief } from "./routes/TechnicianBrief";
import { KnowledgeGraph } from "./routes/KnowledgeGraph";
import { LoginPage } from "./routes/LoginPage";
import { SignupPage } from "./routes/SignupPage";
import { AIProviderSettings } from "./routes/AIProviderSettings";
import { IS_STATIC_DEMO } from "./lib/staticDemo";
import { StaticDemoBanner } from "./components/StaticDemoBanner";

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter basename={getRouterBasename()}>
        {IS_STATIC_DEMO ? <StaticDemoBanner /> : null}
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/signup" element={<SignupPage />} />
          <Route element={<AppShell />}>
            <Route path="/" element={<Navigate to="/brief" replace />} />
            <Route path="/brief" element={<VisionDashboard />} />
            <Route path="/triage" element={<TriageConsole />} />
            <Route path="/quality" element={<ClusterExplorer />} />
            <Route path="/health" element={<ServiceHealth />} />
            <Route path="/tech/:ticketId" element={<TechnicianBrief />} />
            <Route path="/tech" element={<TechnicianBrief />} />
            <Route path="/agents" element={<AgentConsole />} />
            <Route path="/ledger" element={<ActionLedger />} />
            <Route path="/kg" element={<KnowledgeGraph />} />
            <Route path="/ml" element={<MlStatus />} />
            <Route path="/suppliers" element={<Navigate to="/brief" replace />} />
            <Route path="/cost" element={<Navigate to="/brief" replace />} />
            <Route
              path="/settings"
              element={
                IS_STATIC_DEMO ? (
                  <Navigate to="/brief" replace />
                ) : (
                  <AIProviderSettings />
                )
              }
            />
            <Route path="*" element={<Navigate to="/brief" replace />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  );
}
