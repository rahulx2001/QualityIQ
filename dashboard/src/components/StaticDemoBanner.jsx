import { IS_STATIC_DEMO, STATIC_DEMO_MESSAGE } from "../lib/staticDemo";

export function StaticDemoBanner() {
  if (!IS_STATIC_DEMO) return null;
  return (
    <div
      className="static-demo-banner"
      role="status"
      style={{
        position: "sticky",
        top: 0,
        zIndex: 9999,
        padding: "8px 16px",
        textAlign: "center",
        fontSize: 13,
        fontWeight: 600,
        letterSpacing: "0.01em",
        color: "#1a1b25",
        background: "linear-gradient(90deg, #efe9ff, #e8f7ff)",
        borderBottom: "1px solid rgba(94, 76, 255, 0.25)",
      }}
    >
      {STATIC_DEMO_MESSAGE} No real accounts or API keys are stored.
    </div>
  );
}
