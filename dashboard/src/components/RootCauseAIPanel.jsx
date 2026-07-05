import { useState, useEffect, useRef } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useNavigate } from "react-router-dom";
import {
  Send,
  ArrowUp,
  X,
  ChevronDown,
  TriangleAlert,
  BarChart3,
  FileText,
  Database,
  ExternalLink,
} from "lucide-react";
import "./root-cause-ai-panel.css";
import { SkewAILogo } from "./SkewAILogo";
import {
  BACKTEST_METRICS,
  NHTSA_COHORT,
  backtestStatusLabel,
  nhtsaDataLabel,
} from "../lib/nhtsaMetrics";
import {
  WORKED_EXAMPLE,
  apiErrorToCard,
  qubotAnswerToCard,
} from "../lib/skewaiResponses";
import { endpoints } from "../lib/api";
import { SkewAIAnswerCard, SkewAIAnswerCardSkeleton } from "./SkewAIAnswerCard";
import { navigateToBriefHash } from "../lib/dashboardNav";

const PLACEHOLDERS = [
  "Which vehicles had brake spikes before recall?",
  "What's spiking in NHTSA complaints this month?",
  "Median lead time on recalls we caught?",
  "Why did Bolt battery complaints cluster early?",
  "What did the backtest miss and why?",
];

const QUICK_ACTIONS = [
  {
    label: "Spiking now",
    query: "What's spiking in NHTSA complaints this month?",
    icon: TriangleAlert,
  },
  {
    label: "Before recall",
    query: "Why did Ford Explorer brake complaints spike before recall 21V123000?",
    icon: BarChart3,
  },
  {
    label: "Backtest proof",
    query: "What's our median lead time on recalls we caught?",
    icon: FileText,
  },
];

const PLAYBOOKS = [
  {
    id: "spike",
    title: "Scan emerging spikes",
    desc: "Top (vehicle, component) pairs with z-scores and complaint counts.",
    query: "What's spiking this month across the 5-vehicle cohort?",
    stat: `${NHTSA_COHORT.anomalyDays} anomaly days`,
  },
  {
    id: "recall",
    title: "Spike → recall timeline",
    desc: "Walk complaint volume, alert date, and official recall date with citations.",
    query: "Why did brakes spike before the Explorer recall?",
    stat: `${BACKTEST_METRICS.medianLead} median lead`,
  },
  {
    id: "misses",
    title: "Honest backtest misses",
    desc: "Recalls the system missed and why — label mismatch, low volume, publicity effect.",
    query: "What did we miss in the backtest?",
    stat: BACKTEST_METRICS.missesLabel,
  },
];

const INVESTIGATION_MODES = [
  { id: "Investigate", label: "Investigate", hint: "Quick spike & cluster lookup" },
  { id: "Backtest", label: "Backtest", hint: "Recall lead-time scoreboard" },
  { id: "RCA Report", label: "RCA Report", hint: "Cited root-cause narrative" },
];

const MOAT_LINKS = [
  { key: "lead", value: BACKTEST_METRICS.medianLead, label: "median lead", hash: "#qi-backtest" },
  {
    key: "precision",
    value: BACKTEST_METRICS.precision,
    label: "catch rate",
    hash: "#qi-backtest",
  },
  {
    key: "caught",
    value: `${BACKTEST_METRICS.recallsCaught}/${BACKTEST_METRICS.vehicles}`,
    label: "recalls caught",
    hash: "#qi-backtest",
  },
];

const RotatingPlaceholder = () => {
  const [index, setIndex] = useState(0);

  useEffect(() => {
    const interval = setInterval(() => {
      setIndex((prev) => (prev + 1) % PLACEHOLDERS.length);
    }, 4000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="rcai-placeholder-track">
      <AnimatePresence mode="wait">
        <motion.span
          key={index}
          initial={{ y: 6, opacity: 0 }}
          animate={{ y: 0, opacity: 1 }}
          exit={{ y: -6, opacity: 0 }}
          transition={{ duration: 0.3, ease: "easeInOut" }}
          className="rcai-placeholder-text"
        >
          {PLACEHOLDERS[index]}
        </motion.span>
      </AnimatePresence>
    </div>
  );
};

function EmptyWorkspace({ onRun, onTryExample, onMoatClick }) {
  return (
    <div className="rcai-empty">
      <div className="rcai-empty-hero">
        <div className="rcai-empty-glow" aria-hidden="true" />
        <span className="rcai-empty-icon">
          <SkewAILogo size={44} />
        </span>
        <h4>Ask NHTSA complaint data anything</h4>
        <p>
          Sample replay over NHTSA complaint scenarios, recall dates, and the backtest
          scoreboard — citations link to public ODI and recall pages.
        </p>
        <span className="rcai-brand-bridge">SkewAI · assistant for RootSkew</span>
      </div>

      <div className="rcai-moat-strip">
        {MOAT_LINKS.map((tile) => (
          <button
            key={tile.key}
            type="button"
            className="rcai-moat-tile"
            onClick={() => onMoatClick(tile.hash)}
          >
            <strong>{tile.value}</strong>
            <span>{tile.label}</span>
          </button>
        ))}
      </div>

      <div className="rcai-example-block">
        <div className="rcai-example-head">
          <span className="rcai-playbooks-label">See a worked example</span>
          <button type="button" className="rcai-example-run" onClick={onTryExample}>
            Run this query →
          </button>
        </div>
        <SkewAIAnswerCard data={WORKED_EXAMPLE} preview />
      </div>

      <div className="rcai-playbooks">
        <span className="rcai-playbooks-label">Investigation playbooks</span>
        {PLAYBOOKS.map((pb) => (
          <button
            key={pb.id}
            type="button"
            className="rcai-playbook-card"
            onClick={() => onRun(pb.query)}
          >
            <div className="rcai-playbook-top">
              <strong>{pb.title}</strong>
              <span className="rcai-playbook-stat">{pb.stat}</span>
            </div>
            <p>{pb.desc}</p>
          </button>
        ))}
      </div>
    </div>
  );
}

const RootCauseAIPanel = ({
  isCopilotOpen,
  setIsCopilotOpen,
  chatLog,
  setChatLog,
  copilotInput,
  setCopilotInput,
  autoRunQuery,
  onAutoRunConsumed,
}) => {
  const [selectedMode, setSelectedMode] = useState("Investigate");
  const [isModeMenuOpen, setIsModeMenuOpen] = useState(false);
  const [isTyping, setIsTyping] = useState(false);
  const [lastPlanId, setLastPlanId] = useState(null);
  const chatEndRef = useRef(null);
  const modeMenuRef = useRef(null);
  const navigate = useNavigate();

  const activeMode = INVESTIGATION_MODES.find((m) => m.label === selectedMode);

  useEffect(() => {
    if (!isCopilotOpen) return;
    function onKeyDown(e) {
      if (e.key === "Escape") setIsCopilotOpen(false);
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [isCopilotOpen, setIsCopilotOpen]);

  useEffect(() => {
    const handleClickOutside = (event) => {
      if (modeMenuRef.current && !modeMenuRef.current.contains(event.target)) {
        setIsModeMenuOpen(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [chatLog, isTyping]);

  const handleSend = async (textToSend = null) => {
    const query = (textToSend || copilotInput).trim();
    if (!query) return;

    setChatLog((prev) => [...prev, { sender: "user", text: query }]);
    setCopilotInput("");
    setIsTyping(true);

    // Real grounded call: the server owns routing, refusal, and citation verification.
    // No client-side refusal mock (audit GAP 40) — the UI never second-guesses policy.
    const refine =
      lastPlanId &&
      /^(now|only|just|filter|same|break|group|limit|last\s+\d+|past\s+\d+|make\s+it|show\s+the\s+same)\b/i.test(
        query,
      );

    try {
      const ans = refine
        ? await endpoints.askFollowup(lastPlanId, query)
        : await endpoints.ask(query);
      if (ans?.plan_id) setLastPlanId(ans.plan_id);
      setChatLog((prev) => [
        ...prev,
        { sender: "ai", isCard: true, cardData: qubotAnswerToCard(ans) },
      ]);
    } catch (err) {
      setChatLog((prev) => [
        ...prev,
        { sender: "ai", isCard: true, cardData: apiErrorToCard(err) },
      ]);
    } finally {
      setIsTyping(false);
    }
  };

  useEffect(() => {
    if (!isCopilotOpen || !autoRunQuery?.trim()) return;
    const q = autoRunQuery.trim();
    onAutoRunConsumed?.();
    handleSend(q);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [autoRunQuery, isCopilotOpen]);

  return (
    <AnimatePresence>
      {!isCopilotOpen ? (
        <motion.div
          initial={{ opacity: 0, y: 30 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: 20 }}
          transition={{ type: "spring", stiffness: 260, damping: 25 }}
          className="rcai-collapsed-launcher"
          id="rcaiCollapsedLauncher"
        >
          <button
            type="button"
            className="rcai-launcher-brand"
            onClick={() => setIsCopilotOpen(true)}
            aria-label="Open SkewAI"
          >
            <SkewAILogo size={22} />
          </button>

          <div className="rcai-launcher-divider" />

          <div
            className="rcai-launcher-input-area"
            onClick={() => setIsCopilotOpen(true)}
            role="presentation"
          >
            {copilotInput === "" && <RotatingPlaceholder />}
            <input
              type="text"
              className="rcai-launcher-input"
              value={copilotInput}
              onChange={(e) => setCopilotInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter") {
                  setIsCopilotOpen(true);
                  if (copilotInput.trim()) setTimeout(() => handleSend(), 300);
                }
              }}
              aria-label="Ask SkewAI"
            />
          </div>

          <button
            className="rcai-launcher-send"
            onClick={(e) => {
              e.stopPropagation();
              setIsCopilotOpen(true);
              if (copilotInput.trim()) setTimeout(() => handleSend(), 300);
            }}
            type="button"
            aria-label="Open SkewAI workspace"
          >
            <ArrowUp size={15} strokeWidth={2.5} />
          </button>
        </motion.div>
      ) : (
        <motion.div
          initial={{ opacity: 0, x: 24, scale: 0.98 }}
          animate={{ opacity: 1, x: 0, scale: 1 }}
          exit={{ opacity: 0, x: 24, scale: 0.98 }}
          transition={{ duration: 0.28, ease: "easeOut" }}
          className="rcai-expanded-panel"
          id="rcaiExpandedPanel"
        >
          <div className="rcai-expanded-header">
            <div className="rcai-header-left">
              <span className="rcai-logo">
                <SkewAILogo size={36} />
              </span>
              <div className="rcai-header-titles">
                <h3 className="rcai-title">SkewAI</h3>
                <div className="rcai-subtitle-wrapper">
                  <span className="rcai-live-dot" />
                  <span className="rcai-subtitle">NHTSA Investigation Copilot · RootSkew</span>
                </div>
              </div>
            </div>
            <button
              className="rcai-close-btn"
              onClick={() => setIsCopilotOpen(false)}
              type="button"
              aria-label="Close SkewAI"
            >
              <X size={14} strokeWidth={2.5} />
            </button>
          </div>

          <div className="rcai-data-bar">
            <Database size={12} />
            <span>{nhtsaDataLabel({ sample: true })}</span>
            <span className="rcai-data-dot" />
            <span>{backtestStatusLabel()}</span>
          </div>

          <div className="rcai-expanded-body">
            {chatLog.length === 0 && !isTyping && (
              <EmptyWorkspace
                onRun={(q) => handleSend(q)}
                onMoatClick={(hash) => navigateToBriefHash(navigate, hash)}
                onTryExample={() =>
                  handleSend("Why did Ford Explorer brake complaints spike before recall 21V123000?")
                }
              />
            )}

            {chatLog.map((msg, index) => (
              <div key={index} className={`rcai-msg-wrapper ${msg.sender} rs-chat-msg`}>
                <div className="rcai-msg-row">
                  {msg.sender === "ai" && (
                    <span className="rcai-msg-avatar" aria-hidden="true">
                      <SkewAILogo size={18} />
                    </span>
                  )}
                  <div className="rcai-msg-content">
                    {msg.isCard ? (
                      <SkewAIAnswerCard data={msg.cardData} />
                    ) : (
                      <div className="rcai-msg-bubble">{msg.text}</div>
                    )}
                    <span className="rcai-msg-time">
                      {msg.sender === "ai" ? "SkewAI · cited" : "You"}
                    </span>
                  </div>
                  {msg.sender === "user" && (
                    <span className="rcai-msg-avatar rcai-msg-avatar--user" aria-hidden="true">
                      U
                    </span>
                  )}
                </div>
              </div>
            ))}

            {isTyping && (
              <div className="rcai-msg-wrapper ai rs-chat-msg">
                <div className="rcai-msg-row">
                  <span className="rcai-msg-avatar" aria-hidden="true">
                    <SkewAILogo size={18} />
                  </span>
                  <div className="rcai-msg-content">
                    <SkewAIAnswerCardSkeleton />
                    <span className="rcai-msg-time">Building sample answer…</span>
                  </div>
                </div>
              </div>
            )}
            <div ref={chatEndRef} />
          </div>

          <div className="rcai-expanded-footer">
            <div className="rcai-chips-container">
              {QUICK_ACTIONS.map((action) => {
                const Icon = action.icon;
                return (
                  <button
                    key={action.label}
                    type="button"
                    className="rcai-chip"
                    onClick={() => handleSend(action.query)}
                  >
                    <Icon size={11} />
                    {action.label}
                  </button>
                );
              })}
            </div>

            <div className="rcai-composer">
              <textarea
                className="rcai-textarea"
                placeholder="Ask about spikes, recalls, lead times, or root cause evidence…"
                value={copilotInput}
                onChange={(e) => setCopilotInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.shiftKey) {
                    e.preventDefault();
                    handleSend();
                  }
                }}
                rows={2}
              />

              <div className="rcai-actions-bar">
                <div className="rcai-mode-selector-wrapper" ref={modeMenuRef}>
                  <button
                    className="rcai-expanded-mode-btn"
                    onClick={(e) => {
                      e.stopPropagation();
                      setIsModeMenuOpen(!isModeMenuOpen);
                    }}
                    type="button"
                    title={activeMode?.hint}
                  >
                    <span>{selectedMode}</span>
                    <ChevronDown size={11} />
                  </button>
                  {activeMode && (
                    <span className="rcai-mode-hint">{activeMode.hint}</span>
                  )}

                  {isModeMenuOpen && (
                    <div className="rcai-expanded-mode-menu">
                      {INVESTIGATION_MODES.map((mode) => (
                        <button
                          key={mode.id}
                          type="button"
                          className={`rcai-expanded-mode-opt ${selectedMode === mode.label ? "active" : ""}`}
                          onClick={(e) => {
                            e.stopPropagation();
                            setSelectedMode(mode.label);
                            setIsModeMenuOpen(false);
                          }}
                        >
                          <span>{mode.label}</span>
                          <em>{mode.hint}</em>
                        </button>
                      ))}
                    </div>
                  )}
                </div>

                <button
                  className="rcai-send-btn"
                  onClick={() => handleSend()}
                  disabled={!copilotInput.trim() || isTyping}
                  type="button"
                >
                  <span>Run</span>
                  <Send size={11} />
                </button>
              </div>
            </div>

            <div className="rcai-footer-row">
              <span className="rcai-footer-metadata">Sample replay · DB numbers from eval · citations to NHTSA</span>
              <a
                href="https://www.nhtsa.gov/nhtsa-datasets-and-apis"
                target="_blank"
                rel="noopener noreferrer"
                className="rcai-footer-link"
              >
                NHTSA data
                <ExternalLink size={10} />
              </a>
            </div>
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  );
};

export default RootCauseAIPanel;