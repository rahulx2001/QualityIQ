// SeverityChip — colored chip for Low/Medium/Critical.

const TONE = {
  Low: "sev-low",
  Medium: "sev-medium",
  High: "sev-high",
  Critical: "sev-critical",
};

export function SeverityChip({ severity, size = "md" }) {
  const s = severity || "Low";
  return (
    <span className={`sev-chip ${TONE[s] || ""} size-${size}`}>{s}</span>
  );
}
