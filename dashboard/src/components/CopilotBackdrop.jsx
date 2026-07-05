export function CopilotBackdrop({ open, onClose }) {
  if (!open) return null;
  return (
    <button
      type="button"
      className="rs-copilot-backdrop"
      aria-label="Close SkewAI"
      onClick={onClose}
    />
  );
}