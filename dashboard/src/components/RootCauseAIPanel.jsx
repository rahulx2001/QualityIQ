import { useState, useEffect, useRef } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
    BrainCircuit,
    Send,
    ArrowUp,
    Plus,
    X,
    FileSpreadsheet,
    FileWarning,
    FileText,
    FileSearch,
    ClipboardCheck,
    Check,
    Loader2,
    ChevronDown
} from 'lucide-react';
import "./root-cause-ai-panel.css";

// Rotating placeholder prompts list
const placeholders = [
    "Investigate defect patterns...",
    "Analyze warranty complaints...",
    "Find emerging defect clusters...",
    "Generate root cause hypotheses...",
    "Explain anomaly spikes...",
    "Compare supplier failure rates...",
    "Summarize complaint trends...",
    "Generate RCA reports...",
    "Investigate Batch B-204 anomalies...",
    "Recommend corrective actions...",
    "What caused the increase in failures?",
    "Which defect cluster has the highest risk?"
];

// Rotating placeholder sub-component with calm fade/translate animations
const RotatingPlaceholder = () => {
    const [index, setIndex] = useState(0);

    useEffect(() => {
        const interval = setInterval(() => {
            setIndex((prev) => (prev + 1) % placeholders.length);
        }, 4000); // 4 seconds interval
        return () => clearInterval(interval);
    }, []);

    return (
        <div style={{ position: 'absolute', left: 0, right: 0, top: 'calc(50% - 10px)', height: '20px', overflow: 'hidden', pointerEvents: 'none' }}>
            <AnimatePresence mode="wait">
                <motion.span
                    key={index}
                    initial={{ y: 6, opacity: 0 }}
                    animate={{ y: 0, opacity: 1 }}
                    exit={{ y: -6, opacity: 0 }}
                    transition={{ duration: 0.3, ease: "easeInOut" }}
                    style={{
                        position: 'absolute',
                        left: 0,
                        top: 0,
                        color: 'var(--rcai-secondary-text)',
                        opacity: 0.5,
                        fontSize: '12.5px',
                        display: 'block'
                    }}
                >
                    {placeholders[index]}
                </motion.span>
            </AnimatePresence>
        </div>
    );
};

// Interactive actions checklist
const RecommendedActionsChecklist = ({ actions }) => {
    const [checkedItems, setCheckedItems] = useState({});

    const toggleItem = (idx) => {
        setCheckedItems(prev => ({
            ...prev,
            [idx]: !prev[idx]
        }));
    };

    return (
        <div className="rcai-checklist">
            {actions.map((action, idx) => (
                <div key={idx} className="rcai-checklist-item" onClick={() => toggleItem(idx)}>
                    <div className={`rcai-checkbox ${checkedItems[idx] ? 'checked' : ''}`}>
                        {checkedItems[idx] && <Check size={10} strokeWidth={3} />}
                    </div>
                    <span className="rcai-checklist-text" style={{ textDecoration: checkedItems[idx] ? 'line-through' : 'none', opacity: checkedItems[idx] ? 0.6 : 1 }}>
                        {action}
                    </span>
                </div>
            ))}
        </div>
    );
};

// Structured AI Response Card component
const RCAIStructuredCard = ({ data }) => {
    return (
        <div className="rcai-structured-card">
            <div className="rcai-card-section">
                <h5 className="rcai-card-section-title">Summary</h5>
                <p className="rcai-summary-text">{data.summary}</p>
            </div>

            <div className="rcai-card-section">
                <h5 className="rcai-card-section-title">Evidence Log</h5>
                <div className="rcai-evidence-grid">
                    {data.evidence.map((item, idx) => (
                        <div key={idx} className="rcai-evidence-item">
                            <span className="rcai-evidence-label">{item.label}</span>
                            <span className="rcai-evidence-value">{item.value}</span>
                        </div>
                    ))}
                </div>
            </div>

            <div className="rcai-card-section">
                <h5 className="rcai-card-section-title">Root Cause Hypothesis</h5>
                <div className="rcai-hypothesis-box">
                    <p style={{ margin: 0 }}>{data.hypothesis}</p>
                </div>
            </div>

            <div className="rcai-card-section rcai-confidence-container">
                <div className="rcai-confidence-meta">
                    <span className="rcai-confidence-label">AI Confidence Rating</span>
                    <span className="rcai-confidence-value">{data.confidence}%</span>
                </div>
                <div className="rcai-confidence-track">
                    <motion.div
                        initial={{ width: 0 }}
                        animate={{ width: `${data.confidence}%` }}
                        transition={{ duration: 1.2, ease: "easeOut" }}
                        className="rcai-confidence-fill"
                    ></motion.div>
                </div>
            </div>

            <div className="rcai-card-section">
                <h5 className="rcai-card-section-title">Recommended Actions</h5>
                <RecommendedActionsChecklist actions={data.actions} />
            </div>
        </div>
    );
};

// Structured responses database
const getMockResponse = (query, mode = "Investigate") => {
    const q = query.toLowerCase();

    if (mode === "Export Report") {
        return {
            summary: `RCA Investigation Report compiled and prepared for export. Target scope: "${query}"`,
            evidence: [
                { label: "Report Title", value: "RCA_Report_Batch_B204.pdf" },
                { label: "File Format", value: "PDF Document (ISO 19005)" },
                { label: "File Size", value: "4.2 MB" },
                { label: "Generated At", value: new Date().toLocaleString() }
            ],
            hypothesis: "The generated report contains complete defect telemetry, supplier Lot L-09 analysis, vibration records, and recommended actions checklist for administrative sign-off.",
            confidence: 100,
            actions: [
                "Download PDF Investigation Report",
                "Export Raw Dataset (CSV)",
                "Share Report with Supplier QA Team"
            ]
        };
    }

    if (mode === "Hypothesis") {
        return {
            summary: `Root Cause Hypothesis isolated for query: "${query}". Testing supplier motor assembly variation.`,
            evidence: [
                { label: "Primary Theory", value: "Motor shaft concentricity variance" },
                { label: "Secondary Theory", value: "Thermal adhesive micro-voids" },
                { label: "Confidence Level", value: "High (94%)" },
                { label: "Simulated Test Runs", value: "10,000 Monte Carlo runs" }
            ],
            hypothesis: "Lot L-09 motor spindles exceed run-out tolerances by 14 microns, creating high-frequency micro-vibrations that fracture the impeller housing under pressure.",
            confidence: 94,
            actions: [
                "Perform high-speed spindle concentricity testing.",
                "Review supplier QA records for Lot L-09.",
                "Simulate vibration profiles on assembly line."
            ]
        };
    }

    if (mode === "Generate RCA") {
        return {
            summary: `Structured Root Cause Analysis (RCA) generated. Incident scope matches query: "${query}".`,
            evidence: [
                { label: "Incident ID", value: "RCA-2026-03B" },
                { label: "Severity Class", value: "Critical - Level 1" },
                { label: "Containment Status", value: "Staged / In Progress" },
                { label: "Estimated Impact", value: "1,247 units flagged" }
            ],
            hypothesis: "RCA Identification: The root cause of the Batch B-204 anomalies is determined to be a combination of low thermal adhesive thickness and bearing concentricity deviation, causing overheating during high load cycles.",
            confidence: 96,
            actions: [
                "Approve and sign off RCA containment actions.",
                "Implement dual-nozzle adhesive inspection on Line 3.",
                "Schedule supplier QA audit review."
            ]
        };
    }

    if (mode === "Analyze") {
        return {
            summary: `Statistical trend analysis completed. Target query: "${query}".`,
            evidence: [
                { label: "Total Data Points", value: "10,432 service records" },
                { label: "Defect Frequency", value: "+63% over 90 days" },
                { label: "Geographic Clustered", value: "South Region (82% concentration)" },
                { label: "Early-Life Failure", value: "88% occurring < 90 days" }
            ],
            hypothesis: "Defect telemetry displays a strong correlation between early operational life and South region deployment, indicating high humidity or operating temperatures accelerate the concentricity wear.",
            confidence: 90,
            actions: [
                "Filter complaints database by regional humidity.",
                "Examine thermal logs for South region units.",
                "Compare warranty claims against North region baselines."
            ]
        };
    }

    // Default / Investigate mode response
    if (q.includes("compressor") || q.includes("failure") || q.includes("why")) {
        return {
            summary: "Compressor-related failures increased 63% over the last 90 days across multiple regions, primary peak occurring within early operational lifecycle (< 3.2 months).",
            evidence: [
                { label: "Affected Dataset Size", value: "1,247 Incidents Identified" },
                { label: "Isolated Defect Clusters", value: "47 Defect Clusters Detected" },
                { label: "Confidence Score", value: "94% Confidence Rating" },
                { label: "Primary Geography Concentration", value: "South Region (82%)" }
            ],
            hypothesis: "Supplier motor assembly variance may be contributing to abnormal vibration, leading to thermal fatigue and early-life compressor pump impeller housing cracks in supplier Lot L-09.",
            confidence: 94,
            actions: [
                "Review supplier QA records for Lot L-09 impeller components.",
                "Inspect Batch B-204 inventory on assembly line.",
                "Perform vibration testing on active field units.",
                "Issue warning bulletin to southern installation partners."
            ]
        };
    }

    if (q.includes("battery") || q.includes("overheat") || q.includes("plant")) {
        return {
            summary: "Battery module temperature anomaly spike detected on Plant B-204 production line during rapid charge-cycle testing.",
            evidence: [
                { label: "Affected Dataset Size", value: "382 Modules Flagged" },
                { label: "Isolated Defect Clusters", value: "12 Sub-assembly Runs" },
                { label: "Confidence Score", value: "88% Confidence Rating" },
                { label: "Peak Temperature Average", value: "68.4°C (+24% Anomaly)" }
            ],
            hypothesis: "Thermal adhesive dispensing thickness fell below tolerance levels on Batch B-204, leading to localized air pockets and thermal runaway under test currents.",
            confidence: 88,
            actions: [
                "Audit dispensing nozzle calibration parameters on Line 3.",
                "Recall Batch B-204 battery cells currently in transport.",
                "Upgrade controller firmware testing threshold bounds."
            ]
        };
    }

    if (q.includes("motor") || q.includes("vibration") || q.includes("supplier")) {
        return {
            summary: "High-frequency motor shaft vibration cluster detected. Pattern matches supplier Group C component specs during quality audit checks.",
            evidence: [
                { label: "Affected Dataset Size", value: "740 Motor Spindles" },
                { label: "Isolated Defect Clusters", value: "8 Active Batches" },
                { label: "Confidence Score", value: "91% Confidence Rating" },
                { label: "Primary Deviation Source", value: "Supplier Group C" }
            ],
            hypothesis: "Spindle bearing concentricity tolerances exceeded. Micro-friction wear during early run-in cycles matches the detected vibration cluster.",
            confidence: 91,
            actions: [
                "Audit Supplier Group C component dimensional metrics.",
                "Implement concentricity tolerances check on incoming inspection.",
                "Halt integration of Batch C-90 motor spindles."
            ]
        };
    }

    // Default fallback response
    return {
        summary: `Active monitoring detects no significant deviations for query: "${query}". Analysis executed in ${mode} mode.`,
        evidence: [
            { label: "Processed Tickets Count", value: "10,432 service logs" },
            { label: "Active Defect Clusters", value: "47 semantic clusters" },
            { label: "Confidence Rating", value: "85% Confidence" },
            { label: "Selected Target Area", value: "All Manufacturing Lines" }
        ],
        hypothesis: `Telemetry and warranty data show normal operating bounds. No emerging clusters match the filter terms under ${mode} parameters.`,
        confidence: 85,
        actions: [
            "Review baseline telemetric dashboards.",
            "Upload additional warranty reports to verify trends.",
            "Run follow-up query specifying Batch and supplier bounds."
        ]
    };
};

const RootCauseAIPanel = ({
    isCopilotOpen,
    setIsCopilotOpen,
    chatLog,
    setChatLog,
    copilotInput,
    setCopilotInput
}) => {
    const [selectedMode, setSelectedMode] = useState("Investigate");
    const [isModeMenuOpen, setIsModeMenuOpen] = useState(false);
    const [isTyping, setIsTyping] = useState(false);
    const [uploadingState, setUploadingState] = useState({ type: null, state: "idle" });
    const chatEndRef = useRef(null);
    const modeMenuRef = useRef(null);

    // Close mode menu when clicking outside
    useEffect(() => {
        const handleClickOutside = (event) => {
            if (modeMenuRef.current && !modeMenuRef.current.contains(event.target)) {
                setIsModeMenuOpen(false);
            }
        };
        document.addEventListener("mousedown", handleClickOutside);
        return () => {
            document.removeEventListener("mousedown", handleClickOutside);
        };
    }, []);

    // Auto-scroll to bottom of expanded panel drawer
    useEffect(() => {
        if (chatEndRef.current) {
            chatEndRef.current.scrollIntoView({ behavior: "smooth" });
        }
    }, [chatLog, isTyping]);

    const handleSend = (textToSend = null) => {
        const query = (textToSend || copilotInput).trim();
        if (!query) return;

        // Add user query message
        const updatedLog = [...chatLog, { sender: "user", text: query }];
        setChatLog(updatedLog);
        setCopilotInput("");
        setIsTyping(true);

        // Simulate core computation latency
        setTimeout(() => {
            setIsTyping(false);
            const responseData = getMockResponse(query, selectedMode);
            setChatLog(prev => [
                ...prev,
                {
                    sender: "ai",
                    isCard: true,
                    cardData: responseData
                }
            ]);
        }, 1200);
    };

    const handleUploadClick = (uploadType) => {
        if (uploadingState.state === "uploading") return;

        setUploadingState({ type: uploadType, state: "uploading" });

        // Mocking files upload latency
        setTimeout(() => {
            setUploadingState({ type: uploadType, state: "success" });

            // Populating prompt box with success action trigger
            setCopilotInput(`Analysing uploaded dataset: ${uploadType.replace("-", " ").toUpperCase()}. Run full defect clustering on Batch B-204.`);

            setTimeout(() => {
                setUploadingState({ type: null, state: "idle" });
            }, 2000);
        }, 1500);
    };

    const quickActions = [
        { label: "Analyze Complaint Trends", query: "Analyze complaint trends for active batches." },
        { label: "Find Root Cause", query: "Find root cause of the compressor failure spike." },
        { label: "Generate RCA Report", query: "Generate RCA report for Batch B-204 overheating." },
        { label: "Explain Failure Pattern", query: "Explain failure pattern of motor shaft vibrations." },
        { label: "Compare Supplier Performance", query: "Compare supplier failure rates between Group C and Group B." },
        { label: "Investigate Warranty Claims", query: "Investigate warranty claims increase." }
    ];

    const investigationModes = [
        "Investigate",
        "Analyze",
        "Hypothesis",
        "Generate RCA",
        "Export Report"
    ];

    return (
        <AnimatePresence>
            {!isCopilotOpen ? (
                /* STATE 1: COLLAPSED LAUNCHER (Fixed bottom center) */
                <motion.div
                    initial={{ opacity: 0, y: 30 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: 20 }}
                    transition={{ type: "spring", stiffness: 260, damping: 25 }}
                    className="rcai-collapsed-launcher"
                    id="rcaiCollapsedLauncher"
                >
                    <div className="rcai-launcher-mode-wrapper" ref={modeMenuRef} style={{ position: 'relative' }}>
                        <button
                            className="rcai-launcher-mode-btn"
                            onClick={(e) => {
                                e.stopPropagation();
                                setIsModeMenuOpen(!isModeMenuOpen);
                            }}
                            type="button"
                        >
                            <Plus size={12} strokeWidth={3} />
                            <span>{selectedMode}</span>
                        </button>

                        {isModeMenuOpen && (
                            <div className="rcai-launcher-mode-menu">
                                {investigationModes.map(mode => (
                                    <button
                                        key={mode}
                                        className={`rcai-launcher-mode-opt ${selectedMode === mode ? 'active' : ''}`}
                                        onClick={(e) => {
                                            e.stopPropagation();
                                            setSelectedMode(mode);
                                            setIsModeMenuOpen(false);
                                        }}
                                        type="button"
                                    >
                                        {mode}
                                    </button>
                                ))}
                            </div>
                        )}
                    </div>

                    <div className="rcai-launcher-divider"></div>

                    <div className="rcai-launcher-input-area" onClick={() => setIsCopilotOpen(true)}>
                        {copilotInput === "" && <RotatingPlaceholder />}
                        <input
                            type="text"
                            className="rcai-launcher-input"
                            value={copilotInput}
                            onChange={(e) => setCopilotInput(e.target.value)}
                            onKeyDown={(e) => {
                                if (e.key === 'Enter') {
                                    setIsCopilotOpen(true);
                                }
                            }}
                        />
                    </div>

                    <button
                        className="rcai-launcher-send"
                        onClick={(e) => {
                            e.stopPropagation();
                            setIsCopilotOpen(true);
                            if (copilotInput.trim() !== "") {
                                setTimeout(() => handleSend(), 300);
                            }
                        }}
                        type="button"
                        aria-label="Launch Workspace"
                    >
                        <ArrowUp size={15} strokeWidth={2.5} />
                    </button>
                </motion.div>
            ) : (
                /* STATE 2: EXPANDED WORKSPACE PANEL DRAWER (Right aligned) */
                <motion.div
                    initial={{ opacity: 0, y: 30, scale: 0.98 }}
                    animate={{ opacity: 1, y: 0, scale: 1 }}
                    exit={{ opacity: 0, y: 30, scale: 0.98 }}
                    transition={{ duration: 0.28, ease: "easeOut" }}
                    className="rcai-expanded-panel"
                    id="rcaiExpandedPanel"
                >
                    <div className="rcai-expanded-header">
                        <div className="rcai-header-left">
                            <span className="rcai-logo">
                                <BrainCircuit size={20} strokeWidth={2} />
                            </span>
                            <div className="rcai-header-titles">
                                <h3 className="rcai-title">Root Cause AI</h3>
                                <div className="rcai-subtitle-wrapper">
                                    <span className="rcai-live-dot"></span>
                                    <span className="rcai-subtitle">Engineering Investigation Copilot</span>
                                </div>
                            </div>
                        </div>
                        <button
                            className="rcai-close-btn"
                            onClick={() => setIsCopilotOpen(false)}
                            type="button"
                            aria-label="Collapse AI Workspace"
                        >
                            <X size={14} strokeWidth={2.5} />
                        </button>
                    </div>

                    <div className="rcai-expanded-body">
                        {chatLog.map((msg, index) => (
                            <div key={index} className={`rcai-msg-wrapper ${msg.sender}`}>
                                {msg.isCard ? (
                                    <RCAIStructuredCard data={msg.cardData} />
                                ) : (
                                    <div className="rcai-msg-bubble">
                                        {msg.text}
                                    </div>
                                )}
                                <span className="rcai-msg-time">
                                    {msg.sender === "ai" ? "Intelligence Core" : "Operator"}
                                </span>
                            </div>
                        ))}

                        {isTyping && (
                            <div className="rcai-msg-wrapper ai">
                                <div className="rcai-msg-bubble" style={{ opacity: 0.5, display: 'flex', alignItems: 'center', gap: '8px' }}>
                                    <Loader2 size={14} className="animate-spin" />
                                    Analyzing quality telemetry & isolating defect clusters...
                                </div>
                            </div>
                        )}
                        <div ref={chatEndRef} />
                    </div>

                    <div className="rcai-expanded-footer">
                        <div className="rcai-chips-container">
                            {quickActions.map(action => (
                                <button
                                    key={action.label}
                                    className="rcai-chip"
                                    onClick={() => setCopilotInput(action.query)}
                                    type="button"
                                >
                                    {action.label}
                                </button>
                            ))}
                        </div>

                        <div className="rcai-textarea-wrapper">
                            <textarea
                                className="rcai-textarea"
                                placeholder="Investigate failure patterns, warranty claims, defect clusters, anomaly spikes, or root causes..."
                                value={copilotInput}
                                onChange={(e) => setCopilotInput(e.target.value)}
                                onKeyDown={(e) => {
                                    if (e.key === 'Enter' && !e.shiftKey) {
                                        e.preventDefault();
                                        handleSend();
                                    }
                                }}
                            />

                            <div className="rcai-actions-bar">                                <div className="rcai-upload-row">
                                <button
                                    className="rcai-upload-btn"
                                    onClick={() => handleUploadClick("complaint-data")}
                                    title="Upload Complaint Data"
                                    type="button"
                                >
                                    {uploadingState.type === "complaint-data" && uploadingState.state === "uploading" ? (
                                        <Loader2 size={14} className="animate-spin" style={{ color: "var(--rcai-accent)" }} />
                                    ) : uploadingState.type === "complaint-data" && uploadingState.state === "success" ? (
                                        <Check size={14} style={{ color: "var(--rcai-status-green)" }} />
                                    ) : (
                                        <FileSpreadsheet size={14} />
                                    )}
                                </button>

                                <button
                                    className="rcai-upload-btn"
                                    onClick={() => handleUploadClick("warranty-claims")}
                                    title="Upload Warranty Claims"
                                    type="button"
                                >
                                    {uploadingState.type === "warranty-claims" && uploadingState.state === "uploading" ? (
                                        <Loader2 size={14} className="animate-spin" style={{ color: "var(--rcai-accent)" }} />
                                    ) : uploadingState.type === "warranty-claims" && uploadingState.state === "success" ? (
                                        <Check size={14} style={{ color: "var(--rcai-status-green)" }} />
                                    ) : (
                                        <FileWarning size={14} />
                                    )}
                                </button>

                                <button
                                    className="rcai-upload-btn"
                                    onClick={() => handleUploadClick("service-report")}
                                    title="Upload Service Report"
                                    type="button"
                                >
                                    {uploadingState.type === "service-report" && uploadingState.state === "uploading" ? (
                                        <Loader2 size={14} className="animate-spin" style={{ color: "var(--rcai-accent)" }} />
                                    ) : uploadingState.type === "service-report" && uploadingState.state === "success" ? (
                                        <Check size={14} style={{ color: "var(--rcai-status-green)" }} />
                                    ) : (
                                        <FileText size={14} />
                                    )}
                                </button>

                                <button
                                    className="rcai-upload-btn"
                                    onClick={() => handleUploadClick("investigation-evidence")}
                                    title="Upload Investigation Evidence"
                                    type="button"
                                >
                                    {uploadingState.type === "investigation-evidence" && uploadingState.state === "uploading" ? (
                                        <Loader2 size={14} className="animate-spin" style={{ color: "var(--rcai-accent)" }} />
                                    ) : uploadingState.type === "investigation-evidence" && uploadingState.state === "success" ? (
                                        <Check size={14} style={{ color: "var(--rcai-status-green)" }} />
                                    ) : (
                                        <FileSearch size={14} />
                                    )}
                                </button>

                                <button
                                    className="rcai-upload-btn"
                                    onClick={() => handleUploadClick("quality-audit")}
                                    title="Upload Quality Audit"
                                    type="button"
                                >
                                    {uploadingState.type === "quality-audit" && uploadingState.state === "uploading" ? (
                                        <Loader2 size={14} className="animate-spin" style={{ color: "var(--rcai-accent)" }} />
                                    ) : uploadingState.type === "quality-audit" && uploadingState.state === "success" ? (
                                        <Check size={14} style={{ color: "var(--rcai-status-green)" }} />
                                    ) : (
                                        <ClipboardCheck size={14} />
                                    )}
                                </button>
                            </div>

                                <div style={{ display: "flex", gap: "6px" }}>
                                    <div className="rcai-mode-selector-wrapper" ref={modeMenuRef} style={{ position: 'relative' }}>
                                        <button
                                            className="rcai-expanded-mode-btn"
                                            onClick={(e) => {
                                                e.stopPropagation();
                                                setIsModeMenuOpen(!isModeMenuOpen);
                                            }}
                                            type="button"
                                        >
                                            <span>{selectedMode}</span>
                                            <ChevronDown size={11} />
                                        </button>

                                        {isModeMenuOpen && (
                                            <div className="rcai-expanded-mode-menu">
                                                {investigationModes.map(mode => (
                                                    <button
                                                        key={mode}
                                                        className={`rcai-expanded-mode-opt ${selectedMode === mode ? 'active' : ''}`}
                                                        onClick={(e) => {
                                                            e.stopPropagation();
                                                            setSelectedMode(mode);
                                                            setIsModeMenuOpen(false);
                                                        }}
                                                        type="button"
                                                    >
                                                        {mode}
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
                        </div>
                        <span className="rcai-footer-metadata">Quality Intelligence Engine Active</span>
                    </div>
                </motion.div>
            )}
        </AnimatePresence>
    );
};

export default RootCauseAIPanel;
