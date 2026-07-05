// Entry point. Wires up the Foreman CSS on top of the existing
// theme so the legacy components and the new ones both render.

import "./index.css";
import "./vision-dashboard.css";
import "./foreman.css";
import "./components/root-cause-ai-panel.css";
import "./dashboard-polish.css";
import "./dashboard-polish-wave3.css";
import App from "./App";
import { createRoot } from "react-dom/client";
import { applyVisionTheme } from "./theme/theme";

applyVisionTheme();

const root = createRoot(document.getElementById("root"));
root.render(<App />);
