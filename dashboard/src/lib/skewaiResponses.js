import {
  BACKTEST_METRICS,
  BACKTEST_ROWS,
  NHTSA_COHORT,
} from "./nhtsaMetrics";

/** v3 recall campaign format: 2-digit year + V/E/S/T/C + 6 digits (e.g. 21V123000). */
const RECALL_ID_RE = /^\d{2}[VESTC]\d{6}$/i;

/** NHTSA recall campaign search (no per-campaign deep link without campaign number). */
export function citationHref(id) {
  const s = String(id);
  if (RECALL_ID_RE.test(s)) {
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
  const type = RECALL_ID_RE.test(id) ? "recall" : "odi";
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
    "Brake-hose complaints for the Ford Explorer rose +412% above baseline on 2021-03-02 — our system alerted 73 days before NHTSA recall 21V123000.",
  evidenceRows: [
    { label: "Alert date", value: "2021-03-02", sub: "z = 4.1σ" },
    { label: "Recall date", value: "2021-05-14", link: { id: "21V123000", href: citationHref("21V123000") } },
    { label: "Lead time", value: "+73 days", highlight: true },
    { label: "Peak volume", value: "1,180 / week" },
  ],
  citations: [
    buildCitation("21V123000"),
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

// NOTE: client-side refusal detection was REMOVED (audit GAP 40). Refusals are now decided
// exclusively by the server policy (POST /api/ask) so the UI can never disagree with it.

const REASON_LABELS = {
  pii: "That would expose personal information from complaint records.",
  future_prediction: "I report what the data shows — I don't predict future recalls.",
  subjective: "That's a subjective/opinion question, not answerable from NHTSA data.",
  out_of_domain: "That's outside the NHTSA complaint and recall warehouse.",
  missing_entity: "I need a bit more detail (e.g. a specific model) to answer that.",
  no_data: "I don't have data to answer that as asked.",
  citation_unverified:
    "I couldn't ground the answer to specific records, so I won't guess.",
};

function reasonLabel(code) {
  return (
    REASON_LABELS[code] ||
    "I can only answer questions grounded in NHTSA complaint and recall data."
  );
}

/** Build up to 4 Plan-derived evidence rows (the audit trail the server returns). */
function planEvidenceRows(ans) {
  const plan = ans.plan || {};
  const rows = [];
  if (plan.route_id) {
    rows.push({
      label: "Route",
      value: `${plan.route_kind || ""} · ${plan.route_id}`.replace(/^ · /, ""),
    });
  }
  if (plan.depth) {
    rows.push({
      label: "Depth",
      value: plan.depth === "fast" ? "fast · no LLM" : "deep · LLM narrates",
    });
  }
  rows.push({
    label: "LLM calls",
    value: String(plan.llm_calls ?? 0),
    highlight: (plan.llm_calls ?? 0) === 0,
  });
  if (ans.data_as_of) rows.push({ label: "Data as of", value: String(ans.data_as_of) });
  return rows.slice(0, 4);
}

/** Map a server QubotAnswer (from POST /api/ask) onto the answer-card shape. */
export function qubotAnswerToCard(ans) {
  if (!ans || typeof ans !== "object") {
    return {
      refused: true,
      narrative: "No response from the analytics API.",
      refusalReason: "The server returned an empty or malformed response.",
      suggestions: [],
      meta: { citationsVerified: 0, citationsTotal: 0, cost: null, latency: null, cached: false },
    };
  }

  if (ans.refused) {
    return {
      refused: true,
      narrative: ans.answer || "This question is out of scope.",
      refusalReason: reasonLabel(ans.reason_code),
      suggestions: ans.suggestions || [],
      meta: {
        citationsVerified: 0,
        citationsTotal: 0,
        cost: ans.cost_usd ?? null,
        latency: ans.latency_ms ?? null,
        cached: !!ans.cache_hit,
      },
    };
  }

  const citations = (ans.citations || []).map((c) => ({
    id: String(c.id),
    type: c.kind === "recall" ? "recall" : "odi",
    href: citationHref(c.id),
  }));

  const plan = ans.plan || {};
  return {
    narrative: ans.answer || "",
    evidenceRows: planEvidenceRows(ans),
    citations,
    moreCitations: Math.max(0, citations.length - 4),
    chain: (plan.steps || []).map((s) => ({
      step: s.retriever,
      detail:
        `${s.row_count} rows · ${s.elapsed_ms}ms` +
        (s.on_empty_action && s.on_empty_action !== "none"
          ? ` · ${s.on_empty_action}`
          : ""),
    })),
    meta: {
      citationsShown: citations.length,
      citationsVerified: citations.length,
      citationsTotal: citations.length,
      cost: ans.cost_usd ?? null,
      latency: ans.latency_ms ?? null,
      cached: !!ans.cache_hit,
    },
    dataAsOf: ans.data_as_of,
    reportPath: ans.report_path || null,
  };
}

/** Map an ApiError (or network failure) onto a refused-style card with a helpful reason. */
export function apiErrorToCard(err) {
  const status = err?.status;
  let reason = "The request could not be completed.";
  if (status === 401 || status === 403) {
    reason = "API key missing or invalid — set VITE_API_KEY for the dashboard.";
  } else if (status === 429) {
    reason = "Rate limit exceeded — wait a moment and try again.";
  } else if (typeof status === "number" && status >= 500) {
    reason =
      typeof err?.detail === "string"
        ? err.detail
        : "The server hit an error (check the LLM API key / budget).";
  } else if (typeof err?.detail === "string") {
    reason = err.detail;
  } else if (err?.message) {
    reason = err.message;
  }
  return {
    refused: true,
    narrative: "I couldn't reach the analytics API.",
    refusalReason: reason,
    suggestions: [
      "Confirm the API is running",
      "Verify your API key",
      "Try again in a moment",
    ],
    meta: { citationsVerified: 0, citationsTotal: 0, cost: null, latency: null, cached: false },
  };
}

/** @deprecated Omnibox uses POST /api/ask — kept for static demo cards only. */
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
        "Chevrolet Bolt EV battery thermal cluster — 612 complaints, 12 fire flags — clustered 56 days before campaign 20V701000.",
      evidenceRows: [
        { label: "Cluster size", value: "612 complaints" },
        { label: "Fire flags", value: "12" },
        { label: "Regions", value: "14" },
        { label: "Lead time", value: "+56 days", highlight: true },
      ],
      citations: [buildCitation("20V701000"), buildCitation("11458231"), buildCitation("11458902"), buildCitation("11460117")],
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
        "Bolt EV battery thermal complaints spiked nationally — 12 fire-flagged ODI records in the lead window, 56 days before 20V701000.",
      evidenceRows: [
        { label: "Alert date", value: "2020-09-18", sub: "z = 3.8σ" },
        { label: "Recall date", value: "2020-11-13", link: { id: "20V701000", href: citationHref("20V701000") } },
        { label: "Lead time", value: "+56 days", highlight: true },
        { label: "Fire reports", value: "12" },
      ],
      citations: [buildCitation("20V701000"), buildCitation("11458231"), buildCitation("11458902")],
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
      citations: [buildCitation("21V123000"), buildCitation("20V701000"), buildCitation("21V456000")],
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