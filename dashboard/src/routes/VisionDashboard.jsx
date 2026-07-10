import { useCallback, useMemo, useState } from "react";
import { Link, useNavigate, useOutletContext, useSearchParams } from "react-router-dom";
import Chart from "react-apexcharts";
import {
  FileText,
  Flame,
  MessageSquare,
  TriangleAlert,
  Zap,
} from "lucide-react";
import {
  useClusters,
  useLedger,
  useMlStatus,
  useOverrideRate,
  useQualityAlerts,
  useHealth,
} from "../hooks";
import {
  BACKTEST_METRICS,
  BACKTEST_MISSES,
  BACKTEST_ROWS,
  NHTSA_COHORT,
  exportBacktestCsv,
  isNhtsaCohortData,
  nhtsaDataLabel,
} from "../lib/nhtsaMetrics";
import { navigateToBriefHash } from "../lib/dashboardNav";

const BACKTEST_SAMPLE = BACKTEST_METRICS;

const ASK_SUGGESTIONS = [
  "What's spiking this month?",
  "Median lead time on recalls we caught?",
  "What did we miss in the backtest?",
];

/** Public demo guide — what a visitor can open and try on the free dashboard. */
const EXPLORE_GUIDE = {
  intro:
    "This is an open product preview. Click any area below to tour the UI, or try a SkewAI question to see how grounded answers are structured.",
  areas: [
    {
      title: "Executive brief",
      body: "5-vehicle health, backtest catch rate, and action queue for quality leaders.",
      href: "?view=executive",
      kind: "view",
    },
    {
      title: "Defect clusters",
      body: "NHTSA-style clusters by vehicle and component — start with Bolt EV battery thermal.",
      href: "/quality?product_sku=Chevrolet%20Bolt%20EV&component=Battery%20thermal",
      kind: "route",
    },
    {
      title: "Anomaly triage",
      body: "Spike board and investigation list for early-warning volume jumps.",
      href: "/health",
      kind: "route",
    },
    {
      title: "Root cause ledger",
      body: "Agent decisions with rationale — how RCA outputs are logged for review.",
      href: "/ledger",
      kind: "route",
    },
    {
      title: "Knowledge graph",
      body: "Vehicle–component–symptom links used for cross-complaint reasoning.",
      href: "/kg",
      kind: "route",
    },
    {
      title: "Recall backtest",
      body: "Which recalls were caught early (median lead time) and which were missed.",
      href: "#qi-backtest",
      kind: "hash",
    },
  ],
  questions: [
    {
      q: "What's spiking this month?",
      sample:
        "Example shape: top component/make by volume in the recent window, with ODI IDs you can open on NHTSA.gov.",
    },
    {
      q: "Median lead time on recalls we caught?",
      sample:
        "Example shape: 56 days median alert→recall on the 3/5 caught campaigns (Bolt EV, Explorer, Civic).",
    },
    {
      q: "What did we miss in the backtest?",
      sample:
        "Example shape: Sonata engine knock (post-publicity volume) and Camry airbag (label mismatch).",
    },
    {
      q: "Which defect clusters are critical right now?",
      sample:
        "Example shape: ranked critical clusters (e.g. Bolt EV battery thermal) with ticket counts and regions.",
    },
  ],
};

const EXECUTIVE_DEMO_ACTIONS = [
  {
    title: "Bolt EV battery thermal cluster",
    body: "612 complaints clustered 56d before recall 20V701000 — fire-risk severity across 14 regions.",
    href: "/quality?product_sku=Chevrolet%20Bolt%20EV&component=Battery%20thermal",
    severity: "critical",
    owner: "Quality RCA",
    due: "This week",
  },
  {
    title: "Explorer brake hose spike",
    body: "+412% baseline on 2021-03-02 — 73d before NHTSA recall 21V123000.",
    href: "/quality?product_sku=Ford%20Explorer&component=Brake%20hose",
    severity: "high",
    owner: "Investigations",
    due: "3 days",
  },
  {
    title: "Review backtest misses",
    body: "2 recalls had no pre-announcement alert — label mismatch and post-publicity volume.",
    href: "#qi-misses",
    severity: "medium",
    owner: "ML / Eval",
    due: "Friday",
  },
];

const EXECUTIVE_VEHICLE_HEALTH = [
  {
    name: "Chevrolet Bolt EV",
    score: 42,
    status: "critical",
    component: "Battery thermal",
    leadTime: "+56d",
    recallId: "20V701000",
    flags: { fire: 12, crash: 1, injuries: 4 },
    href: "/quality?product_sku=Chevrolet%20Bolt%20EV&component=Battery%20thermal",
  },
  {
    name: "Ford Explorer",
    score: 68,
    status: "warning",
    component: "Brake hose",
    leadTime: "+73d",
    recallId: "21V123000",
    flags: { fire: 0, crash: 3, injuries: 7 },
    href: "/quality?product_sku=Ford%20Explorer&component=Brake%20hose",
  },
  {
    name: "Hyundai Sonata",
    score: 74,
    status: "warning",
    component: "Engine knock",
    leadTime: "—",
    recallId: null,
    flags: { fire: 0, crash: 1, injuries: 2 },
    href: "/health",
  },
  {
    name: "Honda Civic",
    score: 81,
    status: "stable",
    component: "Fuel pump",
    leadTime: "+44d",
    recallId: null,
    flags: { fire: 0, crash: 2, injuries: 1 },
    href: "/quality?product_sku=Honda%20Civic&component=Fuel%20pump",
  },
  {
    name: "Toyota Camry",
    score: 88,
    status: "stable",
    component: "Airbag inflator",
    leadTime: "—",
    recallId: null,
    flags: { fire: 0, crash: 0, injuries: 0 },
    href: "/health",
  },
];

const SCENARIOS = [
  {
    id: "brake",
    label: "Brake hose",
    cluster: "Ford Explorer · POWER TRAIN / BRAKES",
    volume7: [380, 420, 510, 620, 1180, 920, 840],
    triggers7: [0, 0, 0, 1, 3, 1, 0],
    volume30: [320, 340, 380, 420, 510, 680, 720, 1180, 890, 1020],
    triggers30: [0, 0, 0, 0, 0, 1, 1, 3, 1, 0],
    volume90: [280, 300, 320, 340, 380, 420, 510, 680, 720, 1180, 890, 1020, 950, 880],
    triggers90: [0, 0, 0, 0, 0, 0, 0, 1, 1, 3, 1, 0, 0, 0],
    labels7: ["W1", "W2", "W3", "W4", "W5", "W6", "W7"],
    labels30: ["Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
    labels90: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec", "Jan", "Feb"],
    spikeIndex: 4,
    insight:
      "Brake-related complaints for the Ford Explorer rose +412% above baseline on 2021-03-02 — 73 days before NHTSA recall 21V123000.",
    nhtsaFlags: { fire: 0, crash: 3, injuries: 7 },
    anomaly: {
      title: "Brake hose rupture spike",
      vehicle: "Ford Explorer · POWER TRAIN / BRAKES",
      body: "Complaint volume exceeded baseline on 2021-03-02 — flagged before the official NHTSA recall window.",
      vsBaseline: "+412%",
      leadTime: "+73d",
      sigma: "4.1σ",
      href: "/health",
    },
  },
  {
    id: "battery",
    label: "Battery fire",
    cluster: "Chevrolet Bolt EV · ELECTRICAL SYSTEM / BATTERY",
    volume7: [210, 240, 280, 320, 890, 760, 640],
    triggers7: [0, 0, 0, 1, 3, 2, 1],
    volume30: [180, 200, 220, 240, 280, 320, 410, 890, 720, 680],
    triggers30: [0, 0, 0, 0, 0, 0, 1, 3, 2, 1],
    volume90: [150, 170, 180, 200, 220, 240, 280, 320, 410, 890, 720, 680, 610, 590],
    triggers90: [0, 0, 0, 0, 0, 0, 0, 0, 1, 3, 2, 1, 0, 0],
    labels7: ["W1", "W2", "W3", "W4", "W5", "W6", "W7"],
    labels30: ["Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
    labels90: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec", "Jan", "Feb"],
    spikeIndex: 4,
    insight:
      "Battery thermal complaints for the Chevrolet Bolt EV clustered 56 days before the official fire-risk recall campaign 20V701000.",
    nhtsaFlags: { fire: 12, crash: 1, injuries: 4 },
    anomaly: {
      title: "Battery thermal runaway cluster",
      vehicle: "Chevrolet Bolt EV · ELECTRICAL SYSTEM / BATTERY",
      body: "Fire-risk complaints spiked across multiple regions — same-batch pattern detected by z-score.",
      vsBaseline: "+318%",
      leadTime: "+56d",
      sigma: "3.8σ",
      href: "/quality",
    },
  },
  {
    id: "fuel",
    label: "Fuel pump",
    cluster: "Honda Civic · FUEL SYSTEM / DELIVERY",
    volume7: [190, 210, 230, 260, 540, 480, 420],
    triggers7: [0, 0, 0, 1, 2, 1, 0],
    volume30: [160, 180, 190, 210, 230, 260, 310, 540, 490, 450],
    triggers30: [0, 0, 0, 0, 0, 0, 1, 2, 1, 0],
    volume90: [140, 150, 160, 180, 190, 210, 230, 260, 310, 540, 490, 450, 400, 380],
    triggers90: [0, 0, 0, 0, 0, 0, 0, 0, 1, 2, 1, 0, 0, 0],
    labels7: ["W1", "W2", "W3", "W4", "W5", "W6", "W7"],
    labels30: ["Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
    labels90: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec", "Jan", "Feb"],
    spikeIndex: 4,
    insight:
      "Fuel pump failure complaints accelerated in Q2 — semantic cluster linked to stall-at-speed reports in the Midwest.",
    nhtsaFlags: { fire: 0, crash: 2, injuries: 1 },
    anomaly: {
      title: "Fuel pump failure surge",
      vehicle: "Honda Civic · FUEL SYSTEM / DELIVERY",
      body: "Stall-at-speed complaints exceeded rolling baseline — severity triage flagged High across 3 regions.",
      vsBaseline: "+245%",
      leadTime: "+44d",
      sigma: "3.2σ",
      href: "/triage",
    },
  },
];

const DEMO_CLUSTERS = [
  {
    id: "01",
    name: "Battery thermal — fire risk",
    model: "Chevrolet Bolt EV",
    tickets: 612,
    region: "National",
    severity: "Critical",
    href: "/quality",
  },
  {
    id: "02",
    name: "Brake hose rupture",
    model: "Ford Explorer",
    tickets: 247,
    region: "Northeast",
    severity: "Critical",
    href: "/quality",
  },
  {
    id: "03",
    name: "Fuel pump failure",
    model: "Honda Civic",
    tickets: 154,
    region: "Midwest",
    severity: "High",
    href: "/triage",
  },
];

const chartBase = {
  chart: { toolbar: { show: false }, background: "transparent", sparkline: { enabled: false } },
  tooltip: { theme: "dark" },
  grid: { borderColor: "rgba(255,255,255,0.06)", strokeDashArray: 4 },
  dataLabels: { enabled: false },
};

function todayIso() {
  return new Date().toISOString().slice(0, 10);
}

function formatLastSync({ apiOnline, liveNhtsa, legacyConnected }) {
  const now = new Date();
  const date = now.toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
  if (!apiOnline) return `Last refreshed: ${date} · offline`;
  if (liveNhtsa) return `Last refreshed: ${date} · live NHTSA warehouse`;
  if (legacyConnected) return `Last refreshed: ${date} · legacy seed (not NHTSA)`;
  return `Last refreshed: ${date} · sample replay`;
}

function mlChipLabel(kind, info) {
  const short = {
    anomaly: "Anomaly",
    severity: "Severity",
    clustering: "Clustering",
    embeddings: "Embeddings",
  };
  const name = short[kind] || kind;
  const live = info.artifact_exists;
  const impl = (info.active_implementation || "").split(".").pop() || "rules";
  return { name, live, impl };
}

function severityPill(severity) {
  const s = (severity || "").toLowerCase();
  if (s === "critical") return "qi-pill qi-pill--critical";
  if (s === "high" || s === "warning") return "qi-pill qi-pill--warning";
  return "qi-pill qi-pill--medium";
}

function sparkOptions(color) {
  return {
    chart: { sparkline: { enabled: true }, animations: { enabled: false } },
    stroke: { curve: "smooth", width: 2, colors: [color] },
    fill: { type: "gradient", gradient: { opacityFrom: 0.35, opacityTo: 0 } },
    tooltip: { enabled: false },
  };
}

function sliceByRange(scenario, rangeDays) {
  if (rangeDays <= 7) {
    return {
      data: scenario.volume7,
      triggers: scenario.triggers7,
      labels: scenario.labels7,
      spikeIndex: Math.min(scenario.spikeIndex, scenario.volume7.length - 1),
    };
  }
  if (rangeDays <= 30) {
    return {
      data: scenario.volume30,
      triggers: scenario.triggers30,
      labels: scenario.labels30,
      spikeIndex: Math.min(scenario.spikeIndex, scenario.volume30.length - 1),
    };
  }
  return {
    data: scenario.volume90,
    triggers: scenario.triggers90,
    labels: scenario.labels90,
    spikeIndex: Math.min(scenario.spikeIndex, scenario.volume90.length - 1),
  };
}

function ExecActionLink({ act, onHash }) {
  if (act.href.startsWith("#")) {
    return (
      <button type="button" className="qi-exec-title qi-exec-title--btn" onClick={() => onHash(act.href)}>
        {act.title}
      </button>
    );
  }
  return (
    <Link to={act.href} className="qi-exec-title">
      {act.title}
    </Link>
  );
}

export function VisionDashboard() {
  const { onOpenCopilot } = useOutletContext() || {};
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const [scenarioId, setScenarioId] = useState(SCENARIOS[0].id);
  const [rangeDays, setRangeDays] = useState(30);
  const viewMode = searchParams.get("view") === "executive" ? "executive" : "operational";

  const health = useHealth();
  const ml = useMlStatus();
  const clusters = useClusters({ limit: 100 });
  const alerts = useQualityAlerts({
    window_days: 60,
    baseline_days: 180,
    reference_date: todayIso(),
  });
  const ledger = useLedger({ limit: 80 });
  const supportOverride = useOverrideRate("support", 30);
  const rcaOverride = useOverrideRate("rca", 30);

  const apiOnline = health.data?.status === "ok";
  const clusterList = useMemo(
    () => clusters.data?.clusters ?? [],
    [clusters.data?.clusters],
  );
  const alertList = useMemo(
    () => alerts.data?.alerts ?? [],
    [alerts.data?.alerts],
  );
  const ledgerRows = useMemo(
    () => ledger.data?.rows ?? [],
    [ledger.data?.rows],
  );
  const hasWarehouseClusters = apiOnline && clusterList.length > 0;
  const hasLiveNhtsa = hasWarehouseClusters && isNhtsaCohortData(clusterList);
  const legacyWarehouseConnected = hasWarehouseClusters && !hasLiveNhtsa;
  const usingSample = !hasLiveNhtsa;
  const kpiLoading = clusters.isLoading || alerts.isLoading;
  const apiErrors = [health.error, clusters.error, alerts.error, ledger.error, ml.error].filter(Boolean);

  const goBriefHash = useCallback(
    (hash) => {
      setSearchParams({});
      navigateToBriefHash(navigate, hash);
    },
    [navigate, setSearchParams],
  );

  const scenario = SCENARIOS.find((s) => s.id === scenarioId) || SCENARIOS[0];
  const cohortLabel = nhtsaDataLabel({
    sample: usingSample,
    complaints: hasLiveNhtsa
      ? clusterList.reduce((a, c) => a + (c.ticket_count || 0), 0)
      : NHTSA_COHORT.complaintsIngested,
    vehicles: hasLiveNhtsa ? new Set(clusterList.map((c) => c.product_sku)).size : NHTSA_COHORT.vehicles,
  });

  const backtest = useMemo(() => ({ ...BACKTEST_SAMPLE, source: "sample" }), []);

  const metrics = useMemo(() => {
    if (hasLiveNhtsa) {
      const totalTickets = clusterList.reduce((a, c) => a + (c.ticket_count || 0), 0);
      const criticalClusters = clusterList.filter((c) => c.severity === "Critical");
      const critTickets = criticalClusters.reduce((a, c) => a + (c.ticket_count || 0), 0);
      const defectRate = totalTickets ? Math.round((critTickets / totalTickets) * 1000) / 10 : 0;
      const spikeCount = alertList.filter((a) => (a.ticket_count || 0) > 30).length;

      return {
        complaintsIngested: totalTickets,
        defectRate,
        anomalies: alertList.length,
        anomalySpikes: spikeCount || alertList.length,
        criticalComplaints: critTickets,
        recallsCaught: backtest.recallsCaught,
        falseAlarmRate: backtest.falseAlarmRate,
        spark: {
          complaints: clusterList.slice(0, 6).map((c) => c.ticket_count || 0),
          anomaly: alertList.slice(0, 5).map((a) => a.ticket_count || 1),
          critical: [critTickets * 0.85, critTickets * 0.92, critTickets * 0.97, critTickets],
          falseAlarm: [26, 25, 24, 23, 22],
        },
      };
    }

    return {
      complaintsIngested: NHTSA_COHORT.complaintsIngested,
      defectRate: 0.8,
      anomalies: NHTSA_COHORT.anomalyDays,
      anomalySpikes: 3,
      criticalComplaints: 1247,
      recallsCaught: backtest.recallsCaught,
      falseAlarmRate: backtest.falseAlarmRate,
      spark: {
        complaints: [8200, 8800, 9200, 9600, 10000, NHTSA_COHORT.complaintsIngested],
        anomaly: [18, 19, 20, 21, 22, NHTSA_COHORT.anomalyDays],
        critical: [980, 1050, 1100, 1150, 1200, 1247],
        falseAlarm: [26, 25, 24, 23, 22, 22],
      },
    };
  }, [clusterList, alertList, hasLiveNhtsa, backtest.recallsCaught, backtest.falseAlarmRate]);

  const activeAnomaly = useMemo(() => {
    if (alertList[0] && hasLiveNhtsa) {
      const a = alertList[0];
      const pct =
        a.spike_ratio != null
          ? Math.round((a.spike_ratio - 1) * 100)
          : a.monthly_baseline
            ? Math.round(
                ((a.ticket_count - a.monthly_baseline) / a.monthly_baseline) * 100,
              )
            : null;
      return {
        title: `${a.component || a.product_sku} spike`,
        vehicle: `${a.product_sku || "—"} · ${a.component || "—"}`,
        body: `${a.ticket_count} NHTSA complaints — volume exceeded rolling baseline.`,
        vsBaseline: pct != null ? `+${pct}%` : "Spike",
        leadTime: "—",
        sigma: a.spike_ratio != null ? `${Number(a.spike_ratio).toFixed(1)}× baseline` : "—",
        nhtsaFlags: null,
        href: `/quality?product_sku=${a.product_sku}&component=${encodeURIComponent(a.component || "")}&region=${a.region}`,
      };
    }
    return { ...scenario.anomaly, vehicle: scenario.cluster, nhtsaFlags: scenario.nhtsaFlags };
  }, [alertList, hasLiveNhtsa, scenario]);

  const volumeChart = useMemo(() => sliceByRange(scenario, rangeDays), [scenario, rangeDays]);

  const defectClusters = useMemo(() => {
    if (hasLiveNhtsa) {
      return clusterList
        .slice()
        .sort((a, b) => (b.ticket_count || 0) - (a.ticket_count || 0))
        .slice(0, 5)
        .map((c, i) => ({
          id: String(i + 1).padStart(2, "0"),
          name: c.component || c.product_sku || "Unknown defect",
          model: c.product_sku || "—",
          tickets: c.ticket_count || 0,
          region: c.region || "—",
          severity: c.severity || "Medium",
          href: `/quality?product_sku=${c.product_sku}&component=${encodeURIComponent(c.component || "")}&region=${c.region || ""}`,
        }));
    }
    return DEMO_CLUSTERS;
  }, [clusterList, hasLiveNhtsa]);

  const insight = useMemo(() => {
    if (alertList[0] && hasLiveNhtsa) {
      const a = alertList[0];
      return `Spike detected for ${a.product_sku} / ${a.component} — ${a.ticket_count} complaints vs baseline. Backtest median early warning: ${backtest.medianLead}.`;
    }
    return scenario.insight;
  }, [alertList, hasLiveNhtsa, scenario, backtest.medianLead]);

  const recentActivity = useMemo(() => {
    const items = [];
    if (alertList[0]) {
      const a = alertList[0];
      items.push({
        kind: "spike",
        title: `${a.product_sku} / ${a.component}`,
        meta: `${a.ticket_count} complaints · ${a.region || "—"}`,
        href: `/quality?product_sku=${a.product_sku}&component=${encodeURIComponent(a.component || "")}&region=${a.region || ""}`,
      });
    }
    const rcaRow = ledgerRows.find(
      (r) =>
        r.agent_name === "rca" ||
        /rca|analysis|root.?cause/i.test(r.workflow || "") ||
        /rca|analysis/i.test(r.rationale || ""),
    );
    if (rcaRow) {
      items.push({
        kind: "rca",
        title: `${rcaRow.agent_name}/${rcaRow.workflow}`,
        meta: (rcaRow.rationale || "").slice(0, 72) + (rcaRow.rationale?.length > 72 ? "…" : ""),
        href: `/ledger?subject_type=${rcaRow.subject_type}&subject_id=${rcaRow.subject_id}`,
      });
    }
    items.push({
      kind: "backtest",
      title: "Recall backtest scoreboard",
      meta: `${backtest.recallsCaught}/${backtest.vehicles} recalls caught · ${backtest.medianLead} median lead`,
      href: "#qi-backtest",
    });
    return items.slice(0, 3);
  }, [alertList, ledgerRows, backtest]);

  const rcaPreview = useMemo(() => {
    const row = ledgerRows.find(
      (r) =>
        r.agent_name === "rca" ||
        /rca|cluster|quality/i.test(r.workflow || ""),
    );
    if (row?.rationale) {
      return {
        text: row.rationale,
        agent: `${row.agent_name}/${row.workflow}`,
        href: `/ledger?subject_type=${row.subject_type}&subject_id=${row.subject_id}`,
        sample: false,
      };
    }
    return {
      text: "Battery thermal complaints for the Chevrolet Bolt EV clustered 56 days before the official fire-risk recall 20V701000. Semantic cluster linked 612 complaints across 14 regions — cited to ODI records 11458231, 11458902, 11460117.",
      agent: "rca/cluster_analysis",
      href: "/quality",
      sample: true,
    };
  }, [ledgerRows]);

  const executiveActions = useMemo(() => {
    const acts = [];
    if (alertList[0]) {
      const a = alertList[0];
      acts.push({
        title: `Spike: ${a.product_sku} / ${a.component}`,
        body: `${a.ticket_count} complaints${a.spike_ratio ? `, ${a.spike_ratio}× baseline` : ""}. Investigate before recall escalation.`,
        href: `/quality?product_sku=${a.product_sku}&component=${encodeURIComponent(a.component || "")}&region=${a.region || ""}`,
        severity: "high",
        owner: "Investigations",
        due: "This week",
      });
    }
    ledgerRows
      .filter((r) => r.rationale)
      .slice(0, 2)
      .forEach((d) => {
        acts.push({
          title: `${d.agent_name}/${d.workflow}`,
          body: d.rationale,
          href: `/ledger?subject_type=${d.subject_type}&subject_id=${d.subject_id}`,
          severity: "medium",
          owner: "Agent ops",
          due: "Review",
        });
      });

    const seen = new Set(acts.map((a) => a.title));
    for (const demo of EXECUTIVE_DEMO_ACTIONS) {
      if (acts.length >= 3) break;
      if (!seen.has(demo.title)) {
        acts.push(demo);
        seen.add(demo.title);
      }
    }
    return acts.slice(0, 3);
  }, [alertList, ledgerRows]);

  const vehicleHealthSorted = useMemo(
    () => [...EXECUTIVE_VEHICLE_HEALTH].sort((a, b) => a.score - b.score),
    [],
  );

  const executiveSummary = useMemo(() => {
    const critical = vehicleHealthSorted.filter((v) => v.status === "critical").length;
    const warning = vehicleHealthSorted.filter((v) => v.status === "warning").length;
    const top = vehicleHealthSorted[0];
    const sampleNote = usingSample ? " Sample eval replay." : "";
    return `${critical} critical · ${warning} warning in the 5-vehicle cohort — ${top.name} needs attention (${top.component}). Backtest caught ${backtest.recallsCaught}/${backtest.vehicles} recalls with ${backtest.medianLead} median lead.${sampleNote}`;
  }, [vehicleHealthSorted, usingSample, backtest]);

  const execTrust = useMemo(() => {
    const rates = [supportOverride.data, rcaOverride.data].filter(Boolean);
    const avgOverride =
      rates.length > 0
        ? rates.reduce((s, r) => s + r.override_rate, 0) / rates.length
        : null;
    const decisions = rates.reduce((s, r) => s + (r.total_decisions || 0), 0);
    return {
      overridePct: avgOverride != null ? `${(avgOverride * 100).toFixed(1)}%` : "—",
      decisions: decisions || "—",
      ledgerHref: "/ledger",
    };
  }, [supportOverride.data, rcaOverride.data]);

  const execRecallTimeline = useMemo(
    () => BACKTEST_ROWS.filter((r) => r.status === "caught").slice(0, 2),
    [],
  );

  const execKpis = useMemo(
    () => [
      {
        key: "recalls",
        label: "Recalls caught early",
        value: `${backtest.recallsCaught}/${backtest.vehicles}`,
        sub: "Backtest catch rate (sample)",
        delta: "Goal 4/5",
        deltaTone: "neutral",
        accent: "blue",
        color: "#0075ff",
        spark: [2, 2, 2, 3, 3],
        action: () => goBriefHash("#qi-backtest"),
        ask: "What's our recall catch rate in the backtest?",
      },
      {
        key: "lead",
        label: "Median lead time",
        value: backtest.medianLead,
        sub: "Sample eval · alert → recall",
        delta: "vs ~90d benchmark",
        deltaTone: "good",
        accent: "green",
        color: "#01b574",
        spark: [72, 68, 64, 60, 56],
        action: () => onOpenCopilot?.("What's our median lead time on recalls we caught?", { autoRun: true }),
        ask: "What's our median lead time on recalls we caught?",
      },
      {
        key: "defect",
        label: "Defect rate",
        value: `${metrics.defectRate}%`,
        sub: "Critical share of volume",
        delta: metrics.defectRate > 1 ? "+0.2% MoM" : "Stable",
        deltaTone: metrics.defectRate > 1 ? "bad" : "good",
        accent: "orange",
        color: "#ffb547",
        spark: metrics.spark.critical,
        action: () => navigate("/quality"),
        ask: "Which defect clusters are critical right now?",
      },
      {
        key: "falseAlarm",
        label: "False-alarm rate",
        value: backtest.falseAlarmRate,
        sub: "Alerts with no recall match",
        delta: "Target <20%",
        deltaTone: "neutral",
        accent: "purple",
        color: "#7551ff",
        spark: metrics.spark.falseAlarm,
        action: () => goBriefHash("#qi-misses"),
        ask: "What did we miss in the backtest?",
      },
    ],
    [backtest, metrics, navigate, onOpenCopilot, goBriefHash],
  );

  const mlChips = useMemo(() => {
    if (!ml.data) return [];
    return Object.entries(ml.data)
      .slice(0, 4)
      .map(([kind, info]) => mlChipLabel(kind, info));
  }, [ml.data]);

  const kpiCards = [
    {
      key: "recalls",
      label: "Recalls caught early",
      value: `${metrics.recallsCaught}/${backtest.vehicles}`,
      sub: "Recall backtest (sample)",
      accent: "blue",
      spark: [1, 2, 2, 3, 3],
      color: "#0075ff",
    },
    {
      key: "complaints",
      label: "Complaints ingested",
      value: metrics.complaintsIngested.toLocaleString(),
      sub: usingSample ? "NHTSA sample" : "Live warehouse",
      accent: "green",
      spark: metrics.spark.complaints,
      color: "#01b574",
    },
    {
      key: "anomaly",
      label: "Anomaly days",
      value: String(metrics.anomalies),
      sub: `${metrics.anomalySpikes} volume spikes`,
      accent: "red",
      spark: metrics.spark.anomaly,
      color: "#e31a1a",
    },
    {
      key: "critical",
      label: "Critical complaints",
      value: metrics.criticalComplaints.toLocaleString(),
      sub: `${metrics.defectRate}% of volume`,
      accent: "orange",
      spark: metrics.spark.critical,
      color: "#ffb547",
    },
    {
      key: "falseAlarm",
      label: "False-alarm rate",
      value: metrics.falseAlarmRate,
      sub: "Sample eval · no recall match",
      accent: "purple",
      spark: metrics.spark.falseAlarm,
      color: "#7551ff",
    },
  ];

  const triggerSeries = volumeChart.triggers.map((t, i) =>
    t > 0 ? Math.round((volumeChart.data[i] || 0) * 0.15 * t) : 0,
  );

  function setView(mode) {
    if (mode === "executive") {
      setSearchParams({ view: "executive" });
    } else {
      setSearchParams({});
    }
  }

  function submitAsk(query) {
    const q = query.trim() || insight;
    onOpenCopilot?.(q, { autoRun: true });
  }

  return (
    <section className="page-section vision-default qi-dashboard rs-route-page">
      <div
        className={`qi-pipeline-bar${
          hasLiveNhtsa
            ? " qi-pipeline-bar--live"
            : legacyWarehouseConnected
              ? " qi-pipeline-bar--legacy"
              : " qi-pipeline-bar--sample"
        }`}
      >
        <span className={`qi-pipeline-dot${hasLiveNhtsa ? " qi-pipeline-dot--live" : ""}`} />
        <span className="qi-pipeline-status">
          {hasLiveNhtsa
            ? "Live NHTSA pipeline"
            : legacyWarehouseConnected
              ? "Legacy appliance seed connected"
              : "Sample NHTSA replay"}
        </span>
        <span className="qi-pipeline-source">{cohortLabel}</span>
        <span className="qi-pipeline-sync">
          {formatLastSync({ apiOnline, liveNhtsa: hasLiveNhtsa, legacyConnected: legacyWarehouseConnected })}
        </span>
        {mlChips.length > 0 && (
          <div className="qi-ml-chips">
            {mlChips.map((chip) => (
              <span
                key={chip.name}
                className={`qi-ml-chip${chip.live ? " qi-ml-chip--live" : " qi-ml-chip--rules"}`}
              >
                {chip.name}: {chip.impl}
              </span>
            ))}
          </div>
        )}
        <span className="qi-pipeline-meta">
          {apiOnline
            ? legacyWarehouseConnected
              ? "API :8787 · warehouse is v1 appliance data — dashboard shows NHTSA sample"
              : "API connected · :8787"
            : "Start API on :8787 when NHTSA warehouse is ready"}
        </span>
      </div>

      {legacyWarehouseConnected && (
        <p className="qi-legacy-banner" role="status">
          Connected warehouse contains legacy appliance tickets (WM-X200, etc.). NHTSA cohort and
          backtest remain sample replay until the vehicle warehouse ships.
        </p>
      )}

      {apiErrors.length > 0 && (
        <p className="qi-api-error-banner" role="alert">
          Some API requests failed — showing sample replay where needed. Start the backend on
          :8787 or check your network connection.
        </p>
      )}

      <section className="qi-explore" aria-labelledby="qi-explore-title">
        <header className="qi-explore__head">
          <div>
            <p className="qi-explore__eyebrow">Open product preview</p>
            <h2 id="qi-explore-title" className="qi-explore__title">
              What you can explore here
            </h2>
            <p className="qi-explore__intro">{EXPLORE_GUIDE.intro}</p>
          </div>
          <p className="qi-explore__status" role="status">
            {apiOnline
              ? "API online — SkewAI can answer with live evidence when the warehouse is ready."
              : "Offline / sample mode — UI + sample answers below; connect the API for live /api/ask."}
          </p>
        </header>

        <div className="qi-explore__grid">
          <div className="qi-explore__col">
            <h3 className="qi-explore__col-title">Tour the product</h3>
            <ul className="qi-explore__areas">
              {EXPLORE_GUIDE.areas.map((area) => (
                <li key={area.title}>
                  {area.kind === "route" ? (
                    <Link to={area.href} className="qi-explore__card">
                      <strong>{area.title}</strong>
                      <span>{area.body}</span>
                    </Link>
                  ) : area.kind === "view" ? (
                    <button
                      type="button"
                      className="qi-explore__card"
                      onClick={() => setView("executive")}
                    >
                      <strong>{area.title}</strong>
                      <span>{area.body}</span>
                    </button>
                  ) : (
                    <button
                      type="button"
                      className="qi-explore__card"
                      onClick={() => goBriefHash(area.href)}
                    >
                      <strong>{area.title}</strong>
                      <span>{area.body}</span>
                    </button>
                  )}
                </li>
              ))}
            </ul>
          </div>

          <div className="qi-explore__col">
            <h3 className="qi-explore__col-title">Questions SkewAI is built to answer</h3>
            <ul className="qi-explore__questions">
              {EXPLORE_GUIDE.questions.map((item) => (
                <li key={item.q} className="qi-explore__qa">
                  <button
                    type="button"
                    className="qi-explore__q"
                    onClick={() => submitAsk(item.q)}
                  >
                    Ask: {item.q}
                  </button>
                  <p className="qi-explore__a">
                    <span className="qi-explore__a-label">How answers look</span>
                    {item.sample}
                  </p>
                </li>
              ))}
            </ul>
            <div className="qi-explore__chips" aria-label="Quick ask chips">
              {ASK_SUGGESTIONS.map((s) => (
                <button
                  key={s}
                  type="button"
                  className="qi-explore__chip"
                  onClick={() => submitAsk(s)}
                >
                  {s}
                </button>
              ))}
            </div>
          </div>
        </div>
      </section>

      <div className="qi-view-tabs rs-view-tabs" role="tablist" aria-label="Dashboard view">
        <button
          type="button"
          role="tab"
          aria-selected={viewMode === "operational"}
          className={viewMode === "operational" ? "active" : ""}
          onClick={() => setView("operational")}
        >
          Operational
          <span className="rs-tab-hint">Clusters &amp; backtest</span>
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={viewMode === "executive"}
          className={viewMode === "executive" ? "active" : ""}
          onClick={() => setView("executive")}
        >
          Executive
          <span className="rs-tab-hint">Health &amp; actions</span>
        </button>
      </div>

      {viewMode === "executive" ? (
        <div className="qi-executive-view">
          <p className="qi-exec-summary" role="status">
            {executiveSummary}
          </p>

          <div className="qi-kpi-row qi-kpi-row--exec">
            {execKpis.map((kpi) => (
              <article
                key={kpi.key}
                className={`qi-kpi qi-kpi--${kpi.accent} qi-kpi--clickable`}
              >
                <button
                  type="button"
                  className="qi-kpi__hit"
                  onClick={kpi.action}
                  aria-label={`${kpi.label}: ${kpi.value}. Open details.`}
                >
                  <div className="qi-kpi__spark">
                    <Chart
                      options={sparkOptions(kpi.color)}
                      series={[{ data: kpi.spark }]}
                      type="area"
                      height={36}
                      width={120}
                    />
                  </div>
                  <span className="qi-kpi__label">{kpi.label}</span>
                  <div className="qi-kpi__value-row">
                    <strong>{kpi.value}</strong>
                    <span className={`qi-kpi__delta qi-kpi__delta--${kpi.deltaTone}`}>
                      {kpi.delta}
                    </span>
                  </div>
                  <span className="qi-kpi__sub">{kpi.sub}</span>
                </button>
              </article>
            ))}
          </div>

          <div className="qi-exec-trust">
            <div className="qi-exec-trust__item">
              <span className="qi-exec-trust__label">30d override rate</span>
              <strong>{execTrust.overridePct}</strong>
            </div>
            <div className="qi-exec-trust__item">
              <span className="qi-exec-trust__label">Agent decisions</span>
              <strong>{execTrust.decisions}</strong>
            </div>
            <div className="qi-exec-trust__item">
              <span className="qi-exec-trust__label">Eval mode</span>
              <strong>{usingSample ? "Sample replay" : "Live warehouse"}</strong>
            </div>
            <Link to={execTrust.ledgerHref} className="qi-exec-trust__link">
              View audit ledger →
            </Link>
          </div>

          <div className="qi-exec-grid">
            <section className="panel qi-exec-actions">
              <h2 className="panel-title">3 things to act on this week</h2>
              <ol className="qi-exec-list">
                {executiveActions.map((act, i) => (
                  <li key={act.title} className={`qi-exec-list__item qi-exec-list__item--${act.severity || "medium"}`}>
                    <span className="qi-exec-num">{i + 1}</span>
                    <div className="qi-exec-list__body">
                      <div className="qi-exec-list__meta">
                        <ExecActionLink act={act} onHash={goBriefHash} />
                        <span className="qi-exec-list__due">{act.due}</span>
                      </div>
                      <p>{act.body}</p>
                      <span className="qi-exec-list__owner">{act.owner}</span>
                    </div>
                  </li>
                ))}
              </ol>
            </section>

            <section className="panel qi-vehicle-health">
              <h2 className="panel-title">Vehicle line health</h2>
              <span className="panel-subtitle">Sorted by risk · 5-vehicle NHTSA cohort · sample eval</span>
              <ul className="qi-health-bars">
                {vehicleHealthSorted.map((v, idx) => (
                  <li key={v.name}>
                    <Link to={v.href} className="qi-health-row">
                      <div className="qi-health-label">
                        <span className="qi-health-rank">#{idx + 1}</span>
                        <span className="qi-health-name">
                          {v.name}
                          <small>{v.component}</small>
                        </span>
                        <span className={severityPill(v.status === "critical" ? "Critical" : v.status === "warning" ? "High" : "Medium")}>
                          {v.status}
                        </span>
                      </div>
                      <div className="qi-health-track">
                        <div
                          className={`qi-health-fill qi-health-fill--${v.status}`}
                          style={{ width: `${v.score}%` }}
                        />
                      </div>
                      <div className="qi-health-flags">
                        {v.recallId && <span className="qi-health-recall">{v.recallId}</span>}
                        {v.leadTime !== "—" && <span className="qi-health-lead">{v.leadTime} lead</span>}
                        {v.flags.fire > 0 && (
                          <span className="qi-health-flag">
                            <Flame size={11} aria-hidden="true" />
                            {v.flags.fire}
                          </span>
                        )}
                        {v.flags.crash > 0 && (
                          <span className="qi-health-flag">
                            <Zap size={11} aria-hidden="true" />
                            {v.flags.crash}
                          </span>
                        )}
                        {v.flags.injuries > 0 && (
                          <span className="qi-health-flag qi-health-flag--injury">
                            {v.flags.injuries} inj.
                          </span>
                        )}
                      </div>
                    </Link>
                  </li>
                ))}
              </ul>
            </section>
          </div>

          <section className="panel qi-exec-timeline" aria-label="Recall lead-time timeline">
            <h2 className="panel-title">Recall lead-time proof</h2>
            <span className="panel-subtitle">Caught early · sample backtest</span>
            <ul className="qi-exec-timeline__list">
              {execRecallTimeline.map((row) => (
                <li key={row.recallId}>
                  <span className="qi-exec-timeline__id">{row.recallId}</span>
                  <span className="qi-exec-timeline__vehicle">{row.vehicle}</span>
                  <span className="qi-exec-timeline__dates">
                    Alert {row.alertDate} → Recall {row.recallDate}
                  </span>
                  <strong className="qi-exec-timeline__lead">{row.leadTime}</strong>
                </li>
              ))}
            </ul>
            <button
              type="button"
              className="qi-exec-timeline__more"
              onClick={() => goBriefHash("#qi-backtest")}
            >
              Full backtest table →
            </button>
          </section>

          <section className="qi-exec-ask panel">
            <div className="qi-exec-ask__copy">
              <h2 className="panel-title">Executive questions</h2>
              <p className="panel-subtitle">SkewAI answers with cited NHTSA evidence — grounded via POST /api/ask.</p>
            </div>
            <div className="qi-exec-ask__actions">
              {ASK_SUGGESTIONS.map((s) => (
                <button key={s} type="button" className="qi-exec-ask__chip" onClick={() => submitAsk(s)}>
                  {s}
                </button>
              ))}
              <button
                type="button"
                className="qi-btn qi-btn--primary"
                onClick={() => onOpenCopilot?.(executiveSummary, { autoRun: false })}
              >
                <MessageSquare size={14} aria-hidden="true" />
                Ask SkewAI
              </button>
            </div>
          </section>
        </div>
      ) : (
        <>
          <div className="qi-moat-hero">
            <article className="panel qi-value-card">
              <span className="qi-value-eyebrow">RootSkew</span>
              <h1>Reads real NHTSA complaints and flags defects before the recall.</h1>
              <p>
                Anomaly detection, semantic clustering, and severity triage on government complaint
                data — with a reproducible backtest against official recall dates.
              </p>
              <div className="qi-value-moat-inline">
                <div>
                  <strong>{backtest.medianLead}</strong>
                  <span>median early warning</span>
                </div>
                <div>
                  <strong>{backtest.precision}</strong>
                  <span>catch rate</span>
                </div>
                <div>
                  <strong>
                    {backtest.recallsCaught}/{backtest.vehicles}
                  </strong>
                  <span>recalls caught</span>
                </div>
              </div>
              <div className="qi-value-actions">
                <a href="#qi-backtest" className="qi-btn qi-btn--primary">
                  View backtest table →
                </a>
                <a href="#qi-misses" className="qi-btn qi-btn--ghost">
                  How we missed 2 recalls →
                </a>
              </div>
              <span className="qi-sample-tag">{BACKTEST_SAMPLE.sampleTag}</span>
            </article>

            <article className="panel qi-anomaly-card qi-anomaly-card--hero">
              <div className="qi-anomaly-card__head">
                <TriangleAlert size={18} />
                <span>Active anomaly</span>
              </div>
              <p className="qi-anomaly-vehicle">{activeAnomaly.vehicle}</p>
              <h3>{activeAnomaly.title}</h3>
              <p>{activeAnomaly.body}</p>
              {activeAnomaly.nhtsaFlags && (
                <div className="qi-nhtsa-flags">
                  <span>
                    <Flame size={12} /> {activeAnomaly.nhtsaFlags.fire} fire
                  </span>
                  <span>
                    <Zap size={12} /> {activeAnomaly.nhtsaFlags.crash} crash
                  </span>
                  <span>{activeAnomaly.nhtsaFlags.injuries} injuries</span>
                </div>
              )}
              <div className="qi-anomaly-stats">
                <div>
                  <strong>{activeAnomaly.vsBaseline}</strong>
                  <span>vs baseline</span>
                </div>
                <div>
                  <strong>{activeAnomaly.leadTime}</strong>
                  <span>lead time</span>
                </div>
                <div>
                  <strong>{activeAnomaly.sigma}</strong>
                  <span>signal</span>
                </div>
              </div>
              <Link to={activeAnomaly.href} className="qi-anomaly-link">
                Open investigation →
              </Link>
            </article>
          </div>

          <div className={`qi-kpi-row${kpiLoading ? " qi-kpi-row--loading" : ""}`}>
            {kpiCards.map((kpi) => (
              <article className={`qi-kpi qi-kpi--${kpi.accent}`} key={kpi.key}>
                <div className="qi-kpi__spark">
                  <Chart
                    options={sparkOptions(kpi.color)}
                    series={[{ data: kpi.spark }]}
                    type="area"
                    height={36}
                    width={120}
                  />
                </div>
                <span className="qi-kpi__label">{kpi.label}</span>
                <div className="qi-kpi__value-row">
                  <strong>{kpi.value}</strong>
                </div>
                <span className="qi-kpi__sub">{kpi.sub}</span>
              </article>
            ))}
          </div>

          <div className="panel qi-backtest-panel rs-anchor-section" id="qi-backtest">
            <div className="qi-backtest-head">
              <div>
                <h2 className="panel-title">Backtest scoreboard</h2>
                <span className="panel-subtitle">
                  Time-travel replay vs official NHTSA recall dates
                </span>
              </div>
              <div className="qi-backtest-actions">
                <Link to="/ledger" className="qi-btn qi-btn--ghost">
                  Full report
                </Link>
                <button
                  type="button"
                  className="qi-btn qi-btn--ghost"
                  onClick={() => exportBacktestCsv(BACKTEST_ROWS)}
                >
                  Export CSV
                </button>
              </div>
            </div>
            <div className="qi-backtest-table-wrap">
              <table className="qi-backtest-table">
                <thead>
                  <tr>
                    <th>Recall ID</th>
                    <th>Vehicle</th>
                    <th>Component</th>
                    <th>Alert date</th>
                    <th>Recall date</th>
                    <th>Lead time</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {BACKTEST_ROWS.map((row) => (
                    <tr key={row.recallId} className={row.status === "missed" ? "qi-row--missed" : ""}>
                      <td>
                        <code>{row.recallId}</code>
                      </td>
                      <td>{row.vehicle}</td>
                      <td>{row.component}</td>
                      <td>{row.alertDate}</td>
                      <td>{row.recallDate}</td>
                      <td>
                        <strong>{row.leadTime}</strong>
                      </td>
                      <td>
                        <span
                          className={
                            row.status === "caught"
                              ? "qi-pill qi-pill--medium"
                              : "qi-pill qi-pill--critical"
                          }
                        >
                          {row.status === "caught" ? "Caught" : "Missed"}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="qi-misses" id="qi-misses">
              <h3>What we missed</h3>
              <ul>
                {BACKTEST_MISSES.map((m) => (
                  <li key={m.recallId}>
                    <strong>
                      {m.recallId} · {m.vehicle}
                    </strong>
                    <span>{m.reason}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>

          <div className="qi-chart-row">
            <div className="panel qi-volume-card">
              <div className="qi-volume-head">
                <div>
                  <h2 className="panel-title">Complaint volume &amp; anomaly triggers</h2>
                  <span className="panel-subtitle">
                    Illustrative replay · sample scenario · z-score spikes
                  </span>
                </div>
                <div className="qi-range-tabs">
                  {[7, 30, 90].map((d) => (
                    <button
                      key={d}
                      type="button"
                      className={rangeDays === d ? "active" : ""}
                      onClick={() => setRangeDays(d)}
                    >
                      {d}d
                    </button>
                  ))}
                </div>
              </div>

              <div className="qi-scenario-bar">
                <span className="qi-scenario-label">Investigate scenario</span>
                <span className="qi-scenario-context">{scenario.cluster}</span>
                <div className="qi-scenario-tabs">
                  {SCENARIOS.map((s) => (
                    <button
                      key={s.id}
                      type="button"
                      className={scenarioId === s.id ? "active" : ""}
                      onClick={() => setScenarioId(s.id)}
                    >
                      {s.label}
                    </button>
                  ))}
                </div>
              </div>

              <div className="qi-volume-chart">
                <Chart
                  options={{
                    ...chartBase,
                    colors: ["#0075ff", "#e31a1a"],
                    stroke: { curve: "smooth", width: [3, 2], dashArray: [0, 0] },
                    fill: {
                      type: ["gradient", "solid"],
                      gradient: { opacityFrom: 0.4, opacityTo: 0.05 },
                      opacity: [0.4, 1],
                    },
                    markers: {
                      size: volumeChart.data.map((_, i) =>
                        i === volumeChart.spikeIndex ? 6 : 0,
                      ),
                      colors: volumeChart.data.map((_, i) =>
                        i === volumeChart.spikeIndex ? "#e31a1a" : "#0075ff",
                      ),
                      strokeWidth: 0,
                    },
                    annotations: {
                      xaxis: [
                        {
                          x: volumeChart.labels[volumeChart.spikeIndex],
                          borderColor: "#e31a1a",
                          strokeDashArray: 4,
                          label: {
                            text: `${volumeChart.labels[volumeChart.spikeIndex]} · ${activeAnomaly.sigma}`,
                            style: { color: "#fff", background: "#e31a1a", fontSize: "10px" },
                          },
                        },
                      ],
                    },
                    xaxis: {
                      categories: volumeChart.labels,
                      labels: { style: { colors: "#a0aec0", fontSize: "11px" } },
                    },
                    yaxis: {
                      labels: {
                        style: { colors: "#a0aec0", fontSize: "11px" },
                        formatter: (v) =>
                          v >= 1000 ? `${(v / 1000).toFixed(1)}k` : String(Math.round(v)),
                      },
                    },
                    legend: { show: true, labels: { colors: "#a0aec0" } },
                  }}
                  series={[
                    { name: "Volume", type: "area", data: volumeChart.data },
                    { name: "Triggers", type: "line", data: triggerSeries },
                  ]}
                  height={300}
                />
              </div>
            </div>
          </div>

          <div className="panel qi-clusters-card">
            <div className="qi-clusters-head">
              <h2 className="panel-title">Top defect clusters</h2>
              <span className="qi-pill qi-pill--medium">{defectClusters.length} active</span>
            </div>
            <div className="qi-clusters-table">
              <div className="qi-clusters-table__head">
                <span>Defect cluster</span>
                <span>Tickets</span>
                <span>Region</span>
                <span>Severity</span>
              </div>
              {defectClusters.map((row) => (
                <Link to={row.href} className="qi-clusters-table__row" key={row.id}>
                  <span className="qi-cluster-name">
                    <em>{row.id}</em>
                    <span>
                      <strong>{row.name}</strong>
                      {row.model && <small>{row.model}</small>}
                    </span>
                  </span>
                  <span>{row.tickets.toLocaleString()}</span>
                  <span>{row.region}</span>
                  <span className={severityPill(row.severity)}>{row.severity}</span>
                </Link>
              ))}
            </div>
          </div>

          <section className="panel qi-bottom-zone" aria-label="Intelligence feed">
            <header className="qi-bottom-zone__head">
              <h2 className="qi-section-title">Intelligence feed</h2>
              <button
                type="button"
                className="qi-bottom-zone__ask"
                onClick={() => onOpenCopilot?.(insight, { autoRun: false })}
              >
                <MessageSquare size={14} aria-hidden="true" />
                Ask SkewAI
              </button>
            </header>

            <div className="qi-activity-strip" role="list">
              {recentActivity.map((item) => {
                const pill = (
                  <>
                    <span className={`qi-activity-pill__kind qi-activity-pill__kind--${item.kind}`}>
                      {item.kind}
                    </span>
                    <span className="qi-activity-pill__body">
                      <strong>{item.title}</strong>
                      <span>{item.meta}</span>
                    </span>
                  </>
                );
                if (item.href.startsWith("#")) {
                  return (
                    <a
                      href={item.href}
                      role="listitem"
                      className="qi-activity-pill"
                      key={item.kind + item.title}
                      onClick={(e) => {
                        e.preventDefault();
                        document.querySelector(item.href)?.scrollIntoView({ behavior: "smooth" });
                      }}
                    >
                      {pill}
                    </a>
                  );
                }
                return (
                  <Link
                    to={item.href}
                    role="listitem"
                    className="qi-activity-pill"
                    key={item.kind + item.title}
                  >
                    {pill}
                  </Link>
                );
              })}
            </div>

            <div className="qi-bottom-zone__insight">
              <span className="qi-insight-tag">Insight</span>
              <p>{insight}</p>
            </div>

            <article className="qi-bottom-zone__rca">
              <div className="qi-rca-head">
                <FileText size={15} aria-hidden="true" />
                <h3 className="qi-bottom-zone__rca-title">Latest RCA</h3>
                <span className="qi-rca-agent">{rcaPreview.agent}</span>
                {rcaPreview.sample && <span className="qi-sample-tag">Sample</span>}
              </div>
              <p className="qi-rca-text qi-rca-text--clamp">{rcaPreview.text}</p>
              <Link to={rcaPreview.href} className="qi-anomaly-link">
                Full report →
              </Link>
            </article>
          </section>

          <footer className="vision-footer vision-footer--slim">
            <p>RootSkew · NHTSA complaint intelligence · flagged before recall</p>
            <nav aria-label="Dashboard footer">
              <Link to="/health">Anomaly detection</Link>
              <button type="button" className="vision-footer-link" onClick={() => goBriefHash("#qi-backtest")}>
                Backtest scoreboard
              </button>
              <Link to="/ml">ML runtime</Link>
            </nav>
          </footer>
        </>
      )}
    </section>
  );
}