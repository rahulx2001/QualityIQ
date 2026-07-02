import { Send } from "lucide-react";
import rootskewMark from "../assets/rootskew-logo-mark-light.svg";

const DEFAULT_PROMPT = "Which region has the most critical failures?";

export function VisionAICard({
  onOpenCopilot,
  className = "",
  apiOnline = true,
  messages = [],
}) {
  const bubbles =
    messages.length > 0
      ? messages
      : [
          { role: "user", text: DEFAULT_PROMPT },
          {
            role: "system",
            text: apiOnline
              ? "Connect SkewAI to your live clusters — ask about spikes, regions, and root cause evidence."
              : "API offline. SkewAI still helps you explore investigation workflows in demo mode.",
          },
        ];

  return (
    <aside className={`cc-ai-panel ${className}`.trim()}>
      <div className="cc-ai-panel__head">
        <div className="cc-ai-panel__icon">
          <img src={rootskewMark} width="28" height="28" alt="" aria-hidden="true" />
        </div>
        <div>
          <div className="cc-ai-panel__title">SkewAI</div>
          <div className="cc-ai-panel__status">
            {apiOnline ? "Active investigation" : "Demo mode"}
          </div>
        </div>
      </div>

      <div className="cc-ai-panel__chat">
        {bubbles.map((msg, i) =>
          msg.html ? (
            <div
              key={i}
              className={`cc-ai-bubble cc-ai-bubble--${msg.role}`}
              dangerouslySetInnerHTML={{ __html: msg.html }}
            />
          ) : (
            <div key={i} className={`cc-ai-bubble cc-ai-bubble--${msg.role}`}>
              {msg.text}
            </div>
          ),
        )}
      </div>

      <form
        className="cc-ai-panel__input"
        onSubmit={(e) => {
          e.preventDefault();
          onOpenCopilot?.(DEFAULT_PROMPT);
        }}
      >
        <input
          type="text"
          readOnly
          placeholder="Ask about this defect…"
          onFocus={() => onOpenCopilot?.()}
          onClick={() => onOpenCopilot?.()}
        />
        <button type="submit" aria-label="Open SkewAI">
          <Send size={14} />
        </button>
      </form>

      <div className="cc-ai-panel__foot">
        <img src={rootskewMark} width="10" height="10" alt="" aria-hidden="true" />
        Engineering intelligence · Claude
      </div>
    </aside>
  );
}