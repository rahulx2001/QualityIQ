import {
  BACKTEST_METRICS,
  BACKTEST_ROWS,
  NHTSA_COHORT,
} from "./nhtsaMetrics";

/** NHTSA recall campaign search (no per-campaign deep link without campaign number). */
export function citationHref(id) {
  const s = String(id);
  if (/^\d{2}V-/i.test(s)) {
    return `https://www.nhtsa.gov/recalls?nhtsaId=${encodeURIComponent(s)}`;
  }
  if (/^\d{7,}$/.test(s)) {
    return `https://www.nhtsa.gov/vehiclecomplaints?complaintId=${encodeURIComponent(s)}`;
  }
  if (/^ODI/i.test(s)) {
    return "https://www.nhtsa.gov/nhtsa-datasets-and-apis";
  }
  return "https://www.nhtsa.gov/nhtsa-datasets-and-apis";
}

export function buildCitation(id) {
  const type = /^\d{2}V-/i.test(id) ? "recall" : "odi";
  return { id, type, href: citationHref(id) };
}

const DEFAULT_META = {
  citationsVerified: 4,
  citationsTotal: 4,
  cost: null,
  latency: null,
  cached: false,
};

export const WORKED_EXAMPLE = {
  narrative:
    "Brake-hose complaints for the Ford Explorer rose +412% above baseline on 2021-03-02 — our system alerted 73 days before NHTSA recall 21V-123.",
  evidenceRows: [
    { label: "Alert date", value: "2021-03-02", sub: "z = 4.1σ" },
    { label: "Recall date", value: "2021-05-14", link: { id: "21V-123", href: citationHref("21V-123") } },
    { label: "Lead time", value: "+73 days", highlight: true },
    { label: "Peak volume", value: "1,180 / week" },
  ],
  citations: [
    buildCitation("21V-123"),
    buildCitation("11412345"),
    buildCitation("11498002"),
    buildCitation("11498201"),
  ],
  moreCitations: 0,
  meta: { ...DEFAULT_META },
  playbook: "spike-recall",
};

const SKEWAI_ACTION_ROUTES = {
  "Open backtest table on dashboard": "/brief#qi-backtest",
  "Review miss explanations": "/brief#qi-misses",
  "Export reproducible report": "/brief#qi-backtest",
  "Open brake investigation": "/brief",
  "Compare pre/post recall volume": "/brief",
  "Run spike playbook": "/brief",
  "Open Bolt cluster": "/quality",
  "View cited ODI records": "https://www.nhtsa.gov/vehiclecomplaints",
  "Share RCA report": "/ledger",
  "Open battery cluster": "/quality",
  "Filter by fire flag": "/health",
  "View backtest row": "/brief#qi-backtest",
  "Open dashboard chart": "/brief",
  "Switch to battery scenario": "/brief",
  "Ask about one vehicle": "/brief",
  "Open cluster explorer": "/quality",
  "View ledger entry": "/ledger",
  "Export report": "/brief#qi-backtest",
};

export function actionRoute(action) {
  return SKEWAI_ACTION_ROUTES[action] || "/brief";
}

export function isRefusedQuery(query) {
  const q = query.toLowerCase();
  return (
    /will\s+.+\s+be\s+recall/i.test(q) ||
    /predict/i.test(q) ||
    /next\s+year/i.test(q) ||
    /stock\s+price/i.test(q) ||
    /should\s+i\s+buy/i.test(q) ||
    /legal\s+advice/i.test(q)
  );
}

export function buildRefusal(query) {
  return {
    refused: true,
    refusalReason:
      "I can only answer questions grounded in NHTSA complaint and recall data — not predictions or opinions.",
    narrative: `I can't answer "${query}" — it's outside the NHTSA warehouse scope.`,
    suggestions: [
      "Which vehicles had brake spikes before recall?",
      "What's our median lead time on recalls we caught?",
      "What did the backtest miss and why?",
    ],
    meta: { citationsVerified: 0, citationsTotal: 0, cost: null, latency: null, cached: false },
  };
}

export function getSkewaiResponse(query, mode = "Investigate") {
  const q = query.toLowerCase();

  if (mode === "Backtest" || q.includes("backtest") || q.includes("lead time") || q.includes("missed")) {
    return {
      narrative: `Time-travel backtest across ${BACKTEST_METRICS.vehicles} vehicles: ${BACKTEST_METRICS.recallsCaught}/${BACKTEST_METRICS.vehicles} recalls caught early, ${BACKTEST_METRICS.medianLead} median lead, ${BACKTEST_METRICS.precision} catch rate.`,
      evidenceRows: [
        { label: "Recalls caught", value: `${BACKTEST_METRICS.recallsCaught} / ${BACKTEST_METRICS.vehicles}` },
        { label: "Median lead", value: BACKTEST_METRICS.medianLead, highlight: true },
        { label: "Catch rate", value: BACKTEST_METRICS.precision },
        { label: "False-alarm rate", value: BACKTEST_METRICS.falseAlarmRate },
      ],
      citations: BACKTEST_ROWS.map((r) => buildCitation(r.recallId)),
      chain: BACKTEST_ROWS.filter((r) => r.status === "caught").map((r) => ({
        step: r.vehicle,
        detail: `Alert ${r.alertDate} → Recall ${r.recallDate} (${r.leadTime})`,
      })),
      meta: { ...DEFAULT_META, citationsVerified: 5, citationsTotal: 5 },
      actions: [
        "Open backtest table on dashboard",
        "Review miss explanations",
        "Export reproducible report",
      ],
    };
  }

  if (mode === "RCA Report" || q.includes("rca") || q.includes("root cause")) {
    return {
      narrative:
        "Chevrolet Bolt EV battery thermal cluster — 612 complaints, 12 fire flags — clustered 56 days before campaign 20V-701.",
      evidenceRows: [
        { label: "Cluster size", value: "612 complaints" },
        { label: "Fire flags", value: "12" },
        { label: "Regions", value: "14" },
        { label: "Lead time", value: "+56 days", highlight: true },
      ],
      citations: [buildCitation("20V-701"), buildCitation("11458231"), buildCitation("11458902"), buildCitation("11460117")],
      meta: { ...DEFAULT_META },
      actions: ["Open Bolt cluster", "View cited ODI records", "Share RCA report"],
    };
  }

  if (q.includes("brake") || q.includes("explorer") || q.includes("21v") || q.includes("before recall")) {
    return { ...WORKED_EXAMPLE, actions: ["Open brake investigation", "Compare pre/post recall volume", "Run spike playbook"] };
  }

  if (q.includes("bolt") || q.includes("battery") || q.includes("fire")) {
    return {
      narrative:
        "Bolt EV battery thermal complaints spiked nationally — 12 fire-flagged ODI records in the lead window, 56 days before 20V-701.",
      evidenceRows: [
        { label: "Alert date", value: "2020-09-18", sub: "z = 3.8σ" },
        { label: "Recall date", value: "2020-11-13", link: { id: "20V-701", href: citationHref("20V-701") } },
        { label: "Lead time", value: "+56 days", highlight: true },
        { label: "Fire reports", value: "12" },
      ],
      citations: [buildCitation("20V-701"), buildCitation("11458231"), buildCitation("11458902")],
      meta: { ...DEFAULT_META, citationsVerified: 3, citationsTotal: 3 },
      actions: ["Open battery cluster", "Filter by fire flag", "View backtest row"],
    };
  }

  if (q.includes("spik") || q.includes("month") || q.includes("trend")) {
    return {
      narrative: `Top spikes this month: Explorer brakes (+412%), Bolt battery (+318%), Civic fuel pump (+245%) across the ${NHTSA_COHORT.vehicles}-vehicle cohort.`,
      evidenceRows: [
        { label: "Anomaly days", value: String(NHTSA_COHORT.anomalyDays) },
        { label: "Complaints", value: NHTSA_COHORT.complaintsIngested.toLocaleString() },
        { label: "Critical share", value: "1,247" },
        { label: "Cohort", value: `${NHTSA_COHORT.vehicles} vehicles` },
      ],
      citations: [buildCitation("21V-123"), buildCitation("20V-701"), buildCitation("21V-456")],
      meta: { ...DEFAULT_META, citationsVerified: 3, citationsTotal: 3 },
      actions: ["Open dashboard chart", "Switch to battery scenario", "Ask about one vehicle"],
    };
  }

  return {
    narrative: `No critical spike matched for "${query}" in the ${NHTSA_COHORT.vehicles}-vehicle NHTSA cohort.`,
    evidenceRows: [
      { label: "Complaints searched", value: NHTSA_COHORT.complaintsIngested.toLocaleString() },
      { label: "Active clusters", value: "3 critical" },
      { label: "Backtest catch rate", value: `${BACKTEST_METRICS.recallsCaught}/${BACKTEST_METRICS.vehicles}` },
      { label: "Mode", value: mode },
    ],
    citations: [buildCitation("NHTSA-ODI")],
    meta: { ...DEFAULT_META, citationsVerified: 1, citationsTotal: 1 },
    actions: ["Try 'What's spiking this month?'", "Ask about a recall ID", "Open backtest table"],
  };
}