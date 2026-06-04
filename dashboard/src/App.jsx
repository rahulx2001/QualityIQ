import { useState, useEffect } from "react";
import Chart from "react-apexcharts";
import Sidebar from "./components/Sidebar";
import Topbar from "./components/Topbar";
import Globe from "./components/Globe";
import { SmokeyBackground, LoginForm } from "./components/ui/login-form";
import claudeAvatar from "./assets/claude_avatar.png";
import RootCauseAIPanel from "./components/RootCauseAIPanel";

// ── Mock Data Definitions ───────────────────────────────────

const initialTickets = [
  {
    id: "T-2041",
    product: "SparkClean D200",
    component: "Drain Pump",
    severity: "Critical",
    desc: "Water leak during drain cycle causing shutoff.",
    date: "2026-05-23",
    status: "Open",
  },
  {
    id: "T-2042",
    product: "TechPhone P900",
    component: "Battery",
    severity: "High",
    desc: "Battery overheating during fast charging (>45C).",
    date: "2026-05-22",
    status: "In Progress",
  },
  {
    id: "T-2043",
    product: "AquaWash X200",
    component: "Motor",
    severity: "Medium",
    desc: "Motor stops spinning mid-cycle with E3 error code.",
    date: "2026-05-22",
    status: "Open",
  },
  {
    id: "T-2044",
    product: "FrostKing F400",
    component: "Compressor",
    severity: "High",
    desc: "Loud rattling noise when compressor active.",
    date: "2026-05-21",
    status: "Resolved",
  },
  {
    id: "T-2045",
    product: "CoolBreeze C700",
    component: "Fan Assembly",
    severity: "Medium",
    desc: "Vibration rattles window frame on high settings.",
    date: "2026-05-20",
    status: "Resolved",
  },
  {
    id: "T-2046",
    product: "SparkClean D200",
    component: "Water Inlet",
    severity: "Critical",
    desc: "Failed pressure valve triggers E1 flood alert.",
    date: "2026-05-20",
    status: "In Progress",
  },
  {
    id: "T-2047",
    product: "TechPhone P900",
    component: "Display",
    severity: "Low",
    desc: "Slight screen flicker at 10% brightness.",
    date: "2026-05-19",
    status: "Resolved",
  },
];

const initialClusterPoints = [
  {
    id: 1,
    cx: 35,
    cy: 45,
    type: "critical",
    title: "Drain pump concentration",
    tickets: 828,
    product: "SparkClean D200",
    severity: "Critical",
    keywords: ["drain", "leak", "water", "pump"],
    summary:
      "Drain pump and water inlet failures cause early shutoffs in dishwasher units.",
    sample: '"Water overflowed onto floor during drain, display went blank."',
  },
  {
    id: 2,
    cx: 65,
    cy: 30,
    type: "warning",
    title: "Battery charging heat",
    tickets: 530,
    product: "TechPhone P900",
    severity: "High",
    keywords: ["battery", "heat", "charge", "hot"],
    summary:
      "Complaints of batteries expanding and phones becoming too hot to touch while charging.",
    sample:
      '"Back glass cracked open from swollen battery after charging overnight."',
  },
  {
    id: 3,
    cx: 50,
    cy: 75,
    type: "normal",
    title: "Motor stall failures",
    tickets: 667,
    product: "AquaWash X200",
    severity: "Medium",
    keywords: ["motor", "drum", "smoke", "spin"],
    summary:
      "Stalled cycles combined with occasional smoke smell pointing to belt friction issues.",
    sample:
      '"Stood near washer, smelled burning rubber, drum stopped spinning."',
  },
  {
    id: 4,
    cx: 20,
    cy: 60,
    type: "warning",
    title: "Vibration noise spikes",
    tickets: 443,
    product: "FrostKing F400",
    severity: "High",
    keywords: ["noise", "loud", "rattle", "clank"],
    summary:
      "Refrigerator cabinets vibrating against walls due to compressor grommet deterioration.",
    sample:
      '"Sounds like a helicopter is landing in my kitchen every time it cools."',
  },
  {
    id: 5,
    cx: 80,
    cy: 55,
    type: "normal",
    title: "Fan balance imbalance",
    tickets: 231,
    product: "CoolBreeze C700",
    severity: "Medium",
    keywords: ["fan", "shake", "housing", "loosen"],
    summary:
      "Loose clip screws causing fan blades to brush against plastic protective grill.",
    sample: '"Plastic rattling sound when setting fan speed to high."',
  },
];

const initialKanbanColumns = {
  todo: {
    title: "To Do",
    cards: [
      {
        id: "k1",
        title: "Safety Audit",
        desc: "Audit dishwasher supplier assembly line.",
      },
      {
        id: "k2",
        title: "Thermal Validation",
        desc: "Conduct charging thermal scans on P900 batteries.",
      },
    ],
  },
  progress: {
    title: "In Progress",
    cards: [
      {
        id: "k3",
        title: "Firmware Patch",
        desc: "Verify motor control cycles for AquaWash X200.",
      },
    ],
  },
  done: {
    title: "Done",
    cards: [
      {
        id: "k4",
        title: "Release Bulletin",
        desc: "Release compressor repair instructions to field dealers.",
      },
    ],
  },
};

const initialEvents = [
  { date: 5, text: "XGBoost retraining run" },
  { date: 12, text: "DBSCAN cluster update" },
  { date: 18, text: "Monthly data ingest job" },
  { date: 26, text: "Supplier audit deadline" },
];

const visionStats = [
  {
    label: "Today's Money",
    value: "$53,000",
    change: "+55%",
    trend: "up",
    icon: "fas fa-wallet",
  },
  {
    label: "New Clients",
    value: "+3,462",
    change: "-2%",
    trend: "down",
    icon: "fas fa-file-lines",
  },
  {
    label: "Today's Users",
    value: "2,300",
    change: "+3%",
    trend: "up",
    icon: "fas fa-globe",
  },
  {
    label: "Sales",
    value: "$103,430",
    change: "+5%",
    trend: "up",
    icon: "fas fa-cart-shopping",
  },
];

const countryRows = [
  {
    flag: "us",
    country: "United State",
    sales: "2500",
    value: "$230,900",
    bounce: "29.9%",
  },
  {
    flag: "de",
    country: "Germany",
    sales: "3.900",
    value: "$440,000",
    bounce: "40.22%",
  },
  {
    flag: "gb",
    country: "Great Britain",
    sales: "1.400",
    value: "$190,700",
    bounce: "23.44%",
  },
  {
    flag: "br",
    country: "Brasil",
    sales: "562",
    value: "$143,960",
    bounce: "32.14%",
  },
];

const activeUserStats = [
  { label: "Users", value: "32,984", icon: "fas fa-wallet", progress: 60 },
  { label: "Clicks", value: "2,42M", icon: "fas fa-rocket", progress: 58 },
  {
    label: "Sales",
    value: "2,400$",
    icon: "fas fa-cart-shopping",
    progress: 62,
  },
  { label: "Items", value: "320", icon: "fas fa-wrench", progress: 60 },
];

// ── Chart Configurations ────────────────────────────────────

const ticketVolumeChartConfig = {
  options: {
    chart: {
      toolbar: { show: false },
      sparkline: { enabled: false },
    },
    tooltip: { theme: "dark" },
    plotOptions: {
      bar: {
        borderRadius: 10,
        columnWidth: "55%",
      },
    },
    xaxis: {
      categories: [
        "Apr",
        "May",
        "Jun",
        "Jul",
        "Aug",
        "Sep",
        "Oct",
        "Nov",
        "Dec",
      ],
      labels: { style: { colors: "#a0aec0", fontSize: "10px" } },
      axisBorder: { show: false },
      axisTicks: { show: false },
    },
    yaxis: {
      min: 0,
      max: 500,
      tickAmount: 5,
      forceNiceScale: false,
      labels: {
        formatter: (value) => Math.round(value).toString(),
        style: { colors: "#a0aec0", fontSize: "10px" },
      },
    },
    grid: {
      borderColor: "rgba(255,255,255,0.06)",
      strokeDashArray: 4,
    },
    dataLabels: { enabled: false },
  },
};

const severityTrendChartConfig = {
  options: {
    chart: {
      toolbar: { show: false },
    },
    colors: ["#0075ff", "#2cd9ff"],
    stroke: { curve: "smooth", width: 2 },
    tooltip: { theme: "dark" },
    xaxis: {
      categories: [
        "Jan",
        "Feb",
        "Mar",
        "Apr",
        "May",
        "Jun",
        "Jul",
        "Aug",
        "Sep",
        "Oct",
        "Nov",
        "Dec",
      ],
      labels: { style: { colors: "#a0aec0", fontSize: "10px" } },
      axisBorder: { show: false },
      axisTicks: { show: false },
    },
    yaxis: {
      labels: { style: { colors: "#a0aec0", fontSize: "10px" } },
    },
    grid: {
      borderColor: "rgba(255,255,255,0.06)",
      strokeDashArray: 4,
    },
    fill: {
      type: "gradient",
      gradient: {
        shadeIntensity: 1,
        opacityFrom: 0.55,
        opacityTo: 0.02,
        stops: [50, 100],
      },
    },
    legend: {
      labels: { colors: "#fff" },
    },
  },
};

// ── Main App Component ──────────────────────────────────────

function App() {
  // Navigation & Roles
  const [currentSection, setCurrentSection] = useState("overview");
  const [userRole, setUserRole] = useState(
    () => localStorage.getItem("user-role") || "admin",
  );
  const [sidebarActive, setSidebarActive] = useState(false);
  const [isSettingsOpen, setIsSettingsOpen] = useState(false);
  const [lockedFeature, setLockedFeature] = useState(null);

  // AI Copilot state
  const [isCopilotOpen, setIsCopilotOpen] = useState(false);
  const [chatLog, setChatLog] = useState([
    {
      sender: "ai",
      text: "Hi! I'm your quality intelligence copilot. Ask me about products, anomalies, regions, or severity trends.",
    },
  ]);
  const [copilotInput, setCopilotInput] = useState("");

  // Page Specific States
  const [clusterPoints] = useState(initialClusterPoints);
  const [activeClusterPoint, setActiveClusterPoint] = useState(
    initialClusterPoints[0],
  );

  // DataTables state
  const [tickets] = useState(initialTickets);
  const [searchQuery, setSearchQuery] = useState("");
  const [sortColumn, setSortColumn] = useState("id");
  const [sortAsc, setSortAsc] = useState(true);
  const [tablePage, setTablePage] = useState(1);

  // Kanban state
  const [kanban, setKanban] = useState(initialKanbanColumns);

  // Wizard state
  const [wizardStep, setWizardStep] = useState(1);
  const [wizardForm, setWizardForm] = useState({
    name: "",
    email: "",
    role: "Admin",
    bio: "",
  });

  // Calendar state
  const [events, setEvents] = useState(initialEvents);
  const [newEventInput, setNewEventInput] = useState("");
  const [selectedCalDay, setSelectedCalDay] = useState(null);

  // Predictor Form state
  const [predictText, setPredictText] = useState(
    "Motor stopped working and the machine smells like smoke. Please fix urgently.",
  );
  const [predictProduct, setPredictProduct] = useState("Washing Machine");
  const [predictAge, setPredictAge] = useState(5);
  const [predictResult, setPredictResult] = useState({
    severity: "Critical",
    confidence: 91,
    features: [
      "Safety mention detected",
      "Urgency language present",
      "Early-life failure signal",
    ],
  });

  // Ingest data state
  const [uploadedFile, setUploadedFile] = useState(null);

  useEffect(() => {
    document.body.className = `role-${userRole}`;
    localStorage.setItem("user-role", userRole);
  }, [userRole]);

  const toggleRole = () => {
    setUserRole((prev) => (prev === "admin" ? "user" : "admin"));
  };

  const handleNavigate = (section) => {
    // Intercept and lock features for public demo sandbox
    const lockedFeaturesMap = {
      "signin-basic": "SSO & Authentication",
      "account-settings": "System Settings",
      "user-reports": "Knowledge Base",
      "datatables": "Raw Datasets Explorer",
      "connect": "Data Connectors",
      "wizard": "Warranty Claims Management",
      "crm": "Trend Analysis & Advanced CRM Reporting",
      "notifications": "Real-time Notification Rules"
    };

    if (lockedFeaturesMap[section]) {
      setLockedFeature(lockedFeaturesMap[section]);
      return;
    }

    setCurrentSection(section);
    setSidebarActive(false);
  };

  // ── AI Copilot Handlers ──────────────────────────────────────

  const handleCopilotSend = (textToSend = null) => {
    const query = (textToSend || copilotInput).trim();
    if (!query) return;

    // Add user message
    const newLog = [...chatLog, { sender: "user", text: query }];
    setChatLog(newLog);
    setCopilotInput("");

    // Generate response
    setTimeout(() => {
      let reply =
        "I'm checking the logs. Could you specify which product or component you are troubleshooting?";
      const q = query.toLowerCase();
      if (q.includes("anomaly") || q.includes("critical")) {
        reply =
          "The strongest anomaly is 'Dishwasher critical concentration' for SparkClean D200: 828 tickets with 78.4% critical rate in the South region.";
      } else if (q.includes("south")) {
        reply =
          "The South region shows high activity with 828 dishwasher tickets. Drain pumps are the main point of concern.";
      } else if (q.includes("ac") || q.includes("refrigerator")) {
        reply =
          "Air Conditioners (CoolBreeze) have 1,231 tickets (25% critical rate, low risk), while Refrigerators (FrostKing) have 1,227 tickets (33.6% critical, compressor noise concerns).";
      } else if (q.includes("predict") || q.includes("model")) {
        reply =
          "I use an XGBoost classifier for severity scoring and DBSCAN on 384-dimensional MiniLM embeddings for text clustering.";
      }
      setChatLog((prev) => [...prev, { sender: "ai", text: reply }]);
    }, 600);
  };

  // ── Predictor Logic ──────────────────────────────────────────

  const handlePredictScore = () => {
    const text = predictText.toLowerCase();
    let confidence = 75;
    let severity = "Medium";
    let features = ["Standard feedback", "Normal operational noise"];

    if (
      text.includes("smoke") ||
      text.includes("fire") ||
      text.includes("safety") ||
      text.includes("urgently") ||
      text.includes("shock")
    ) {
      severity = "Critical";
      confidence = 91;
      features = [
        "Safety mention detected",
        "Urgency language present",
        "Early-life failure signal",
      ];
    } else if (
      text.includes("stop") ||
      text.includes("fail") ||
      text.includes("leak") ||
      text.includes("broken")
    ) {
      severity = "High";
      confidence = 82;
      features = ["Functional component stop", "Negative sentiment detected"];
    }

    setPredictResult({ severity, confidence, features });
  };

  // ── Kanban Actions ───────────────────────────────────────────

  const moveKanbanCard = (cardId, fromCol, toCol) => {
    const sourceCol = kanban[fromCol];
    const targetCol = kanban[toCol];
    const cardToMove = sourceCol.cards.find((c) => c.id === cardId);

    if (!cardToMove) return;

    const updatedSourceCards = sourceCol.cards.filter((c) => c.id !== cardId);
    const updatedTargetCards = [...targetCol.cards, cardToMove];

    setKanban({
      ...kanban,
      [fromCol]: { ...sourceCol, cards: updatedSourceCards },
      [toCol]: { ...targetCol, cards: updatedTargetCards },
    });
  };

  // ── Calendar Actions ─────────────────────────────────────────

  const addCalendarEvent = () => {
    if (!newEventInput.trim() || !selectedCalDay) return;
    const newEv = { date: selectedCalDay, text: newEventInput.trim() };
    setEvents([...events, newEv]);
    setNewEventInput("");
    setSelectedCalDay(null);
  };

  // ── DataTables Filtering & Sorting ───────────────────────────

  const handleSort = (colName) => {
    if (sortColumn === colName) {
      setSortAsc(!sortAsc);
    } else {
      setSortColumn(colName);
      setSortAsc(true);
    }
  };

  const filteredTickets = tickets.filter(
    (t) =>
      t.product.toLowerCase().includes(searchQuery.toLowerCase()) ||
      t.component.toLowerCase().includes(searchQuery.toLowerCase()) ||
      t.desc.toLowerCase().includes(searchQuery.toLowerCase()) ||
      t.id.toLowerCase().includes(searchQuery.toLowerCase()),
  );

  const sortedTickets = [...filteredTickets].sort((a, b) => {
    const aVal = a[sortColumn].toString().toLowerCase();
    const bVal = b[sortColumn].toString().toLowerCase();
    if (aVal < bVal) return sortAsc ? -1 : 1;
    if (aVal > bVal) return sortAsc ? 1 : -1;
    return 0;
  });

  const itemsPerPage = 5;
  const totalPages = Math.ceil(sortedTickets.length / itemsPerPage);
  const paginatedTickets = sortedTickets.slice(
    (tablePage - 1) * itemsPerPage,
    tablePage * itemsPerPage,
  );

  if (currentSection === "signin-basic") {
    return (
      <main
        className="relative w-screen h-screen"
        style={{
          position: "fixed",
          inset: 0,
          width: "100vw",
          height: "100vh",
          zIndex: 999999,
          backgroundColor: "#090d2e",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          overflow: "hidden",
        }}
      >
        <SmokeyBackground className="absolute inset-0" color="#0075ff" />
        <button
          type="button"
          className="back-btn-glass"
          onClick={() => handleNavigate("overview")}
        >
          <i className="fas fa-arrow-left"></i>
          Back to Dashboard
        </button>
        <div
          style={{
            position: "relative",
            zIndex: 10,
            display: "flex",
            justifyContent: "center",
            alignItems: "center",
            width: "100%",
            height: "100%",
            padding: "16px",
          }}
        >
          <LoginForm
            onLoginSuccess={() => {
              setUserRole("admin");
              handleNavigate("crm");
            }}
          />
        </div>
      </main>
    );
  }

  return (
    <div className="shell">
      <Sidebar
        currentSection={currentSection}
        onNavigate={handleNavigate}
        userRole={userRole}
        onOpenCopilot={() => setIsCopilotOpen(true)}
        isCopilotOpen={isCopilotOpen}
        isActive={sidebarActive}
      />

      <main className="main">
        <Topbar
          currentSection={currentSection}
          userRole={userRole}
          onToggleRole={toggleRole}
          onNavigate={handleNavigate}
          onMenuToggle={() => setSidebarActive((prev) => !prev)}
          searchQuery={searchQuery}
          onSearchChange={(value) => {
            setSearchQuery(value);
            setTablePage(1);
            if (currentSection !== "datatables" && value.trim() !== "") {
              handleNavigate("datatables");
            }
          }}
        />

        {/* ═══════════════════════════════════════════════════
                     DEFAULT OVERVIEW DASHBOARD
                     ═══════════════════════════════════════════════════ */}
        {currentSection === "overview" && (
          <section className="page-section vision-default">
            <div className="vision-globe" aria-hidden="true">
              <Globe />
            </div>

            <div className="vision-hero-grid">
              <div className="vision-hero-copy">
                <h1 className="vision-page-title">General Statistics</h1>

                <div className="vision-stats-grid">
                  {visionStats.map((stat) => (
                    <article
                      className="metric-card vision-stat-card"
                      key={stat.label}
                    >
                      <div>
                        <span className="metric-label">{stat.label}</span>
                        <div className="metric-value-row">
                          <strong className="metric-value">{stat.value}</strong>
                          <span className={`metric-change ${stat.trend}`}>
                            {stat.change}
                          </span>
                        </div>
                      </div>
                      <div className="metric-icon">
                        <i className={stat.icon}></i>
                      </div>
                    </article>
                  ))}
                </div>
              </div>
            </div>

            <div className="vision-country-row">
              <div className="panel vision-country-card">
                <h2 className="panel-title">Sales by Country</h2>
                <div className="country-list">
                  {countryRows.map((row) => (
                    <div className="country-row" key={row.country}>
                      <span
                        className={`country-flag ${row.flag}`}
                        aria-hidden="true"
                      ></span>
                      <div className="country-cell country-name">
                        <span>Country:</span>
                        <strong>{row.country}</strong>
                      </div>
                      <div className="country-cell">
                        <span>Sales:</span>
                        <strong>{row.sales}</strong>
                      </div>
                      <div className="country-cell">
                        <span>Value:</span>
                        <strong>{row.value}</strong>
                      </div>
                      <div className="country-cell">
                        <span>Bounce:</span>
                        <strong>{row.bounce}</strong>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>

            <div className="vision-charts-grid">
              <div className="panel vision-active-users">
                <div className="active-chart-box">
                  <Chart
                    options={{
                      ...ticketVolumeChartConfig.options,
                      colors: ["#ffffff"],
                      xaxis: {
                        ...ticketVolumeChartConfig.options.xaxis,
                        categories: ["", "", "", "", "", "", "", "", ""],
                      },
                      yaxis: {
                        min: 0,
                        max: 500,
                        tickAmount: 5,
                        labels: {
                          style: { colors: "#ffffff", fontSize: "12px" },
                        },
                      },
                      grid: {
                        show: true,
                        borderColor: "rgba(255,255,255,0.06)",
                        strokeDashArray: 4,
                      },
                      plotOptions: {
                        bar: {
                          borderRadius: 10,
                          columnWidth: "12%",
                        },
                      },
                    }}
                    series={[
                      {
                        name: "Users",
                        data: [320, 240, 100, 295, 485, 340, 265, 120, 415],
                      },
                    ]}
                    type="bar"
                    height="100%"
                  />
                </div>

                <div className="active-users-copy">
                  <h2 className="panel-title">Active Users</h2>
                  <span className="panel-subtitle">
                    <strong>(+23)</strong> than last week
                  </span>
                </div>

                <div className="active-metrics">
                  {activeUserStats.map((item) => (
                    <div className="active-metric" key={item.label}>
                      <div className="active-metric-label">
                        <span className="active-metric-icon">
                          <i className={item.icon}></i>
                        </span>
                        <span>{item.label}</span>
                      </div>
                      <strong>{item.value}</strong>
                      <div className="active-progress">
                        <span style={{ width: `${item.progress}%` }}></span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              <div className="panel vision-sales-overview">
                <h2 className="panel-title">Sales Overview</h2>
                <span className="panel-subtitle">
                  <strong>+5% more</strong> in 2021
                </span>
                <div className="line-chart-container">
                  <Chart
                    options={{
                      ...severityTrendChartConfig.options,
                      xaxis: {
                        ...severityTrendChartConfig.options.xaxis,
                        categories: [
                          "Jan",
                          "Feb",
                          "Mar",
                          "Apr",
                          "May",
                          "Jun",
                          "Jul",
                          "Aug",
                          "Sep",
                          "Oct",
                          "Nov",
                          "Dec",
                        ],
                      },
                      yaxis: {
                        min: 100,
                        max: 600,
                        tickAmount: 5,
                        labels: {
                          style: { colors: "#a0aec0", fontSize: "11px" },
                        },
                      },
                      legend: { show: false },
                      dataLabels: { enabled: false },
                      colors: ["#0075ff", "#2cd9ff"],
                    }}
                    series={[
                      {
                        name: "Revenue",
                        data: [
                          200, 235, 300, 350, 370, 420, 550, 350, 400, 500, 340,
                          555,
                        ],
                      },
                      {
                        name: "Orders",
                        data: [
                          500, 250, 300, 220, 500, 250, 300, 230, 300, 350, 250,
                          400,
                        ],
                      },
                    ]}
                    type="area"
                    height="100%"
                  />
                </div>
              </div>
            </div>

            <footer className="vision-footer">
              <p>
                © 2026, engineered with ✦ by{" "}
                <a href="https://rahulkumarsingh-portfolio.vercel.app/" target="_blank" rel="noreferrer" style={{ fontWeight: 600, color: '#fff' }}>
                  Rahul Kumar Singh
                </a>{" "}
                for QualityIQ.
              </p>
              <nav aria-label="Vision UI footer links">
                <a href="https://rahulkumarsingh-portfolio.vercel.app/" target="_blank" rel="noreferrer">
                  Portfolio
                </a>
                <a href="https://github.com/rahulkumarsinghj/ai_rca_platform" target="_blank" rel="noreferrer">
                  GitHub
                </a>
                <a href="https://www.linkedin.com/in/rahulx2001" target="_blank" rel="noreferrer">
                  LinkedIn
                </a>
                <a href="mailto:rahulsinghx2001@gmail.com">
                  Contact
                </a>
              </nav>
            </footer>
          </section>
        )}

        {/* ═══════════════════════════════════════════════════
                     CRM DASHBOARD
                     ═══════════════════════════════════════════════════ */}
        {currentSection === "crm" && (
          <section className="page-section">
            <div className="crm-stats-grid" style={{ marginBottom: "20px" }}>
              <article className="metric-card">
                <div>
                  <span className="metric-label">Deals Closed</span>
                  <div className="metric-value-row">
                    <strong className="metric-value">142</strong>
                    <span className="metric-change up">+18%</span>
                  </div>
                </div>
                <div className="metric-icon">
                  <i className="fas fa-handshake"></i>
                </div>
              </article>
              <article className="metric-card">
                <div>
                  <span className="metric-label">Active Contacts</span>
                  <div className="metric-value-row">
                    <strong className="metric-value">1,242</strong>
                    <span className="metric-change up">+8%</span>
                  </div>
                </div>
                <div className="metric-icon" style={{ background: "#7551ff" }}>
                  <i className="fas fa-users"></i>
                </div>
              </article>
              <article className="metric-card">
                <div>
                  <span className="metric-label">Today's Revenue</span>
                  <div className="metric-value-row">
                    <strong className="metric-value">$124,500</strong>
                    <span className="metric-change up">+12%</span>
                  </div>
                </div>
                <div className="metric-icon green">
                  <i className="fas fa-dollar-sign"></i>
                </div>
              </article>
              <article className="metric-card">
                <div>
                  <span className="metric-label">Pending Invoices</span>
                  <div className="metric-value-row">
                    <strong className="metric-value">28</strong>
                    <span className="metric-change down">-4%</span>
                  </div>
                </div>
                <div className="metric-icon" style={{ background: "#ffb547" }}>
                  <i className="fas fa-file-invoice-dollar"></i>
                </div>
              </article>
            </div>

            <div className="crm-grid-2x2">
              {/* Target Progress Panel */}
              <div className="panel">
                <h3 className="panel-title">Sales Pipeline Target</h3>
                <span className="panel-subtitle">
                  Current quarter objective
                </span>
                <div
                  className="risk-score"
                  style={{
                    width: "160px",
                    height: "160px",
                    margin: "30px auto",
                  }}
                >
                  <svg viewBox="0 0 120 120">
                    <circle
                      cx="60"
                      cy="60"
                      r="48"
                      className="score-track"
                    ></circle>
                    <circle
                      cx="60"
                      cy="60"
                      r="48"
                      className="score-ring"
                      style={{
                        strokeDashoffset: 301 - (301 * 88) / 100,
                        stroke: "var(--vui-blue)",
                      }}
                    ></circle>
                  </svg>
                  <div>
                    <strong className="risk-score-value">88%</strong>
                    <span className="risk-score-label">Completed</span>
                  </div>
                </div>
                <p
                  style={{
                    textAlign: "center",
                    fontSize: "13px",
                    color: "var(--vui-text-secondary)",
                  }}
                >
                  We have achieved <strong>$880,000</strong> out of our
                  $1,000,000 goal.
                </p>
              </div>

              {/* Customer Review Panel */}
              <div className="panel">
                <div className="panel-header">
                  <div>
                    <h3 className="panel-title">Customer Review</h3>
                    <span className="panel-subtitle">
                      Latest aggregate sentiment
                    </span>
                  </div>
                  <span
                    className="alert-pill green"
                    style={{
                      background: "rgba(1,181,116,0.18)",
                      color: "#6ee7b7",
                    }}
                  >
                    Excellent
                  </span>
                </div>
                <div style={{ margin: "20px 0" }}>
                  <div
                    style={{
                      color: "var(--vui-orange)",
                      fontSize: "16px",
                      marginBottom: "10px",
                    }}
                  >
                    <i className="fas fa-star"></i>
                    <i className="fas fa-star"></i>
                    <i className="fas fa-star"></i>
                    <i className="fas fa-star"></i>
                    <i className="fas fa-star-half-stroke"></i>
                  </div>
                  <p
                    style={{
                      fontStyle: "italic",
                      fontSize: "13px",
                      lineHeight: "1.6",
                      color: "#e2e8f0",
                    }}
                  >
                    "Vision UI Pro provides an absolute masterclass in dashboard
                    aesthetics. Our customer feedback has shifted dramatically
                    positive since rolling it out."
                  </p>
                  <span
                    style={{
                      display: "block",
                      marginTop: "10px",
                      fontSize: "11px",
                      color: "var(--vui-text-muted)",
                    }}
                  >
                    - Product Review Board
                  </span>
                </div>
              </div>

              {/* Recent Deals */}
              <div className="panel" style={{ gridColumn: "span 2" }}>
                <h3 className="panel-title">Recent Deals & Contacts</h3>
                <span className="panel-subtitle">
                  Real-time CRM activity feed
                </span>
                <div className="deals-list" style={{ marginTop: "20px" }}>
                  <div className="deal-item">
                    <div className="deal-info">
                      <div className="deal-avatar">JD</div>
                      <div>
                        <strong className="deal-name">John Doe</strong>
                        <div className="deal-email">johndoe@email.com</div>
                      </div>
                    </div>
                    <strong className="deal-amount">+$14,200</strong>
                  </div>
                  <div className="deal-item">
                    <div className="deal-info">
                      <div
                        className="deal-avatar"
                        style={{ background: "#7551ff" }}
                      >
                        SC
                      </div>
                      <div>
                        <strong className="deal-name">Sarah Connor</strong>
                        <div className="deal-email">sconnor@cyberdyne.com</div>
                      </div>
                    </div>
                    <strong className="deal-amount">+$8,500</strong>
                  </div>
                  <div className="deal-item">
                    <div className="deal-info">
                      <div
                        className="deal-avatar"
                        style={{ background: "#01b574" }}
                      >
                        BW
                      </div>
                      <div>
                        <strong className="deal-name">Bruce Wayne</strong>
                        <div className="deal-email">bruce@waynecorp.com</div>
                      </div>
                    </div>
                    <strong className="deal-amount">+$95,000</strong>
                  </div>
                </div>
              </div>
            </div>
          </section>
        )}

        {/* ═══════════════════════════════════════════════════
                     ANOMALY ALERTS
                     ═══════════════════════════════════════════════════ */}
        {currentSection === "alerts" && (
          <section className="page-section">
            <div className="panel">
              <div className="panel-header">
                <div>
                  <h2 className="panel-title">Alert Queue</h2>
                  <span className="panel-subtitle">
                    Real-time anomalous product logs flagged for evaluation
                  </span>
                </div>
              </div>
              <div className="alert-list">
                <article className="alert-row critical">
                  <div className="alert-row-main">
                    <span className="alert-pill danger">P0</span>
                    <h3 className="alert-row-title">
                      Dishwasher critical concentration
                    </h3>
                    <p className="alert-row-desc">
                      SparkClean D200 has a 78.4% critical rate across 828
                      tickets.
                    </p>
                  </div>
                  <div className="alert-meta">
                    <span>Owner</span>
                    <strong>Supplier Quality</strong>
                  </div>
                  <div className="alert-meta">
                    <span>ETA</span>
                    <strong>24h</strong>
                  </div>
                  <button className="btn-primary" type="button">
                    <i className="fas fa-play"></i>
                    <span>Open</span>
                  </button>
                </article>
                <article className="alert-row warning">
                  <div className="alert-row-main">
                    <span className="alert-pill warn">P1</span>
                    <h3 className="alert-row-title">Smartphone battery heat</h3>
                    <p className="alert-row-desc">
                      TechPhone P900 battery cluster contains 530 complaints and
                      40.1% critical mix.
                    </p>
                  </div>
                  <div className="alert-meta">
                    <span>Owner</span>
                    <strong>Device QA</strong>
                  </div>
                  <div className="alert-meta">
                    <span>ETA</span>
                    <strong>48h</strong>
                  </div>
                  <button className="btn-primary" type="button">
                    <i className="fas fa-play"></i>
                    <span>Open</span>
                  </button>
                </article>
                <article className="alert-row">
                  <div className="alert-row-main">
                    <span className="alert-pill">P2</span>
                    <h3 className="alert-row-title">
                      South and East service pressure
                    </h3>
                    <p className="alert-row-desc">
                      South and East combine for 4,443 tickets, above the region
                      baseline.
                    </p>
                  </div>
                  <div className="alert-meta">
                    <span>Owner</span>
                    <strong>Service Ops</strong>
                  </div>
                  <div className="alert-meta">
                    <span>ETA</span>
                    <strong>72h</strong>
                  </div>
                  <button className="btn-primary" type="button">
                    <i className="fas fa-play"></i>
                    <span>Open</span>
                  </button>
                </article>
              </div>
            </div>
          </section>
        )}

        {/* ═══════════════════════════════════════════════════
                     ISSUE CLUSTERS (t-SNE Embeddings Map)
                     ═══════════════════════════════════════════════════ */}
        {currentSection === "clusters" && (
          <section className="page-section">
            <div className="cluster-grid">
              <div className="panel">
                <div className="panel-header">
                  <div>
                    <h2 className="panel-title">
                      DBSCAN Embeddings Projection
                    </h2>
                    <span className="panel-subtitle">
                      384D complaints project into 2D via t-SNE
                    </span>
                  </div>
                </div>
                <div className="cluster-map">
                  {clusterPoints.map((p) => (
                    <div
                      key={p.id}
                      className={`tsne-point ${p.type} ${activeClusterPoint.id === p.id ? "active" : ""}`}
                      style={{ left: `${p.cx}%`, top: `${p.cy}%` }}
                      onClick={() => setActiveClusterPoint(p)}
                    />
                  ))}
                </div>
              </div>

              <div className="panel">
                <div className="panel-header">
                  <div>
                    <h2 className="panel-title">{activeClusterPoint.title}</h2>
                    <span className="panel-subtitle">
                      {activeClusterPoint.tickets} tickets |{" "}
                      {activeClusterPoint.product}
                    </span>
                  </div>
                  <span
                    className={`alert-pill ${activeClusterPoint.severity === "Critical" ? "danger" : "warn"}`}
                  >
                    {activeClusterPoint.severity}
                  </span>
                </div>
                <div className="keyword-chips">
                  {activeClusterPoint.keywords.map((kw, i) => (
                    <span key={i} className="keyword-chip">
                      {kw}
                    </span>
                  ))}
                </div>
                <p
                  style={{
                    fontSize: "13px",
                    lineHeight: "1.6",
                    color: "var(--vui-text-secondary)",
                  }}
                >
                  {activeClusterPoint.summary}
                </p>
                <div className="sample-quote">{activeClusterPoint.sample}</div>
              </div>
            </div>
          </section>
        )}

        {/* ═══════════════════════════════════════════════════
                     SEVERITY PREDICTOR
                     ═══════════════════════════════════════════════════ */}
        {currentSection === "predictor" && (
          <section className="page-section">
            <div className="predictor-grid">
              <div className="panel">
                <h3 className="panel-title">Score Complaint</h3>
                <span
                  className="panel-subtitle"
                  style={{ marginBottom: "16px", display: "block" }}
                >
                  Run model testing against incoming complaint texts
                </span>

                <div className="form-group">
                  <label>Complaint text</label>
                  <textarea
                    className="form-input"
                    rows="6"
                    value={predictText}
                    onChange={(e) => setPredictText(e.target.value)}
                  />
                </div>
                <div className="form-row">
                  <div className="form-group">
                    <label>Product category</label>
                    <select
                      className="form-input"
                      value={predictProduct}
                      onChange={(e) => setPredictProduct(e.target.value)}
                    >
                      <option>Washing Machine</option>
                      <option>Dishwasher</option>
                      <option>Smartphone</option>
                      <option>Refrigerator</option>
                      <option>Air Conditioner</option>
                    </select>
                  </div>
                  <div className="form-group">
                    <label>Age (Months)</label>
                    <input
                      className="form-input"
                      type="number"
                      value={predictAge}
                      onChange={(e) => setPredictAge(parseInt(e.target.value))}
                    />
                  </div>
                </div>
                <button
                  className="btn-primary"
                  style={{
                    width: "100%",
                    justifyContent: "center",
                    marginTop: "10px",
                  }}
                  onClick={handlePredictScore}
                >
                  <i className="fas fa-gauge-high"></i> Score Ticket
                </button>
              </div>

              <div className="panel prediction-panel">
                <span
                  className={`alert-pill ${predictResult.severity === "Critical" ? "danger" : "warn"}`}
                  style={{ marginBottom: "10px" }}
                >
                  {predictResult.severity}
                </span>
                <strong
                  style={{ fontSize: "40px", fontWeight: "800", color: "#fff" }}
                >
                  {predictResult.confidence}%
                </strong>
                <span
                  style={{
                    fontSize: "11px",
                    color: "var(--vui-text-secondary)",
                    textTransform: "uppercase",
                    fontWeight: "700",
                  }}
                >
                  Confidence Rating
                </span>
                <div className="prediction-bar-track">
                  <div
                    className="prediction-bar-fill"
                    style={{
                      width: `${predictResult.confidence}%`,
                      background:
                        predictResult.severity === "Critical"
                          ? "var(--vui-red)"
                          : "var(--vui-orange)",
                    }}
                  ></div>
                </div>
                <div style={{ alignSelf: "stretch", textAlign: "left" }}>
                  <strong
                    style={{
                      fontSize: "12px",
                      color: "#fff",
                      display: "block",
                      marginBottom: "8px",
                    }}
                  >
                    Active Feature Weights
                  </strong>
                  <div className="action-list">
                    {predictResult.features.map((feat, i) => (
                      <span key={i} className="action-item">
                        <i className="fas fa-check-circle"></i> {feat}
                      </span>
                    ))}
                  </div>
                </div>
              </div>

              <div className="panel">
                <h3 className="panel-title">Model Weights</h3>
                <span className="panel-subtitle">
                  XGBoost Feature Contribution values
                </span>
                <div className="driver-list" style={{ marginTop: "20px" }}>
                  <div className="driver-row">
                    <div className="driver-info">
                      <span className="driver-name">has_safety_mention</span>
                      <span className="driver-val">0.24</span>
                    </div>
                    <div className="driver-bar-track">
                      <div
                        className="driver-bar-fill"
                        style={{ width: "96%" }}
                      ></div>
                    </div>
                  </div>
                  <div className="driver-row">
                    <div className="driver-info">
                      <span className="driver-name">urgency_word_count</span>
                      <span className="driver-val">0.18</span>
                    </div>
                    <div className="driver-bar-track">
                      <div
                        className="driver-bar-fill"
                        style={{ width: "72%" }}
                      ></div>
                    </div>
                  </div>
                  <div className="driver-row">
                    <div className="driver-info">
                      <span className="driver-name">days_since_purchase</span>
                      <span className="driver-val">0.15</span>
                    </div>
                    <div className="driver-bar-track">
                      <div
                        className="driver-bar-fill"
                        style={{ width: "60%" }}
                      ></div>
                    </div>
                  </div>
                  <div className="driver-row">
                    <div className="driver-info">
                      <span className="driver-name">negative_word_count</span>
                      <span className="driver-val">0.13</span>
                    </div>
                    <div className="driver-bar-track">
                      <div
                        className="driver-bar-fill"
                        style={{ width: "52%" }}
                      ></div>
                    </div>
                  </div>
                  <div className="driver-row">
                    <div className="driver-info">
                      <span className="driver-name">component_encoded</span>
                      <span className="driver-val">0.11</span>
                    </div>
                    <div className="driver-bar-track">
                      <div
                        className="driver-bar-fill"
                        style={{ width: "44%" }}
                      ></div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </section>
        )}

        {/* ═══════════════════════════════════════════════════
                     ROOT CAUSE ANALYSIS (RCA)
                     ═══════════════════════════════════════════════════ */}
        {currentSection === "rca" && (
          <section className="page-section">
            <div className="cluster-grid">
              <div className="panel">
                <div className="panel-header">
                  <div>
                    <h2 className="panel-title">Active Hypothesis</h2>
                    <span className="panel-subtitle">
                      Cluster C06 | SparkClean D200
                    </span>
                  </div>
                  <span className="alert-pill danger">High Confidence</span>
                </div>
                <p
                  style={{
                    fontSize: "13px",
                    lineHeight: "1.6",
                    color: "var(--vui-text-secondary)",
                    marginBottom: "16px",
                  }}
                >
                  The critical dishwasher pattern is concentrated around drain
                  pump and water inlet failures. The likely cause is a supplier
                  lot or installation-partner process defect affecting early
                  field units.
                </p>
                <strong
                  style={{
                    fontSize: "12px",
                    color: "#fff",
                    display: "block",
                    marginBottom: "10px",
                  }}
                >
                  Investigation Checklist
                </strong>
                <div className="action-list">
                  <span className="action-item">
                    <i className="fas fa-circle-notch"></i> Join tickets with
                    production batch and service part ID.
                  </span>
                  <span className="action-item">
                    <i className="fas fa-circle-notch"></i> Compare city-level
                    install partner rates.
                  </span>
                  <span className="action-item">
                    <i className="fas fa-circle-notch"></i> Pull returned units
                    under six months old.
                  </span>
                </div>
              </div>

              <div className="panel">
                <div className="panel-header">
                  <div>
                    <h2 className="panel-title">Evidence Summary</h2>
                    <span className="panel-subtitle">
                      Sanitized aggregate metrics
                    </span>
                  </div>
                </div>
                <div className="focus-stats">
                  <div className="focus-stat">
                    <span className="focus-stat-label">Product</span>
                    <strong className="focus-stat-value">
                      SparkClean D200
                    </strong>
                  </div>
                  <div className="focus-stat">
                    <span className="focus-stat-label">Component</span>
                    <strong className="focus-stat-value">Drain Pump</strong>
                  </div>
                  <div className="focus-stat">
                    <span className="focus-stat-label">Critical</span>
                    <strong className="focus-stat-value">78.4%</strong>
                  </div>
                </div>
                <div className="action-list" style={{ marginTop: "10px" }}>
                  <span className="action-item">
                    <i className="fas fa-check-circle"></i> No customer IDs or
                    raw ticket text exposed.
                  </span>
                  <span className="action-item">
                    <i className="fas fa-check-circle"></i> Region-level
                    aggregation only.
                  </span>
                  <span className="action-item">
                    <i className="fas fa-check-circle"></i> Detailed RCA actions
                    remain access-controlled.
                  </span>
                </div>
              </div>
            </div>
          </section>
        )}

        {/* ═══════════════════════════════════════════════════
                     DATA CONNECT (Ingestion)
                     ═══════════════════════════════════════════════════ */}
        {currentSection === "connect" && (
          <section className="page-section">
            <div className="panel" style={{ marginBottom: "20px" }}>
              <h2 className="panel-title">Upload Dataset</h2>
              <span
                className="panel-subtitle"
                style={{ marginBottom: "20px", display: "block" }}
              >
                Drag and drop CSV files containing raw quality complaints
              </span>
              <div
                className="dropzone-box"
                onClick={() => document.getElementById("fileInput").click()}
              >
                <input
                  type="file"
                  id="fileInput"
                  style={{ display: "none" }}
                  onChange={(e) => setUploadedFile(e.target.files[0])}
                />
                <div className="dropzone-icon">
                  <i className="fas fa-cloud-arrow-up"></i>
                </div>
                <strong style={{ color: "#fff", fontSize: "14px" }}>
                  {uploadedFile ? uploadedFile.name : "Drop your CSV here"}
                </strong>
                <span
                  style={{
                    fontSize: "11px",
                    color: "var(--vui-text-secondary)",
                    marginTop: "4px",
                  }}
                >
                  {uploadedFile
                    ? `${(uploadedFile.size / 1024).toFixed(1)} KB`
                    : "or click to browse local files"}
                </span>
                <small
                  style={{
                    display: "block",
                    marginTop: "10px",
                    color: "var(--vui-text-muted)",
                    fontSize: "10px",
                  }}
                >
                  Supports .csv up to 50MB. Required columns: ticket_id,
                  description, severity, component, product_category
                </small>
              </div>
            </div>

            <div className="panel">
              <h2 className="panel-title">Connect Source</h2>
              <span
                className="panel-subtitle"
                style={{ marginBottom: "20px", display: "block" }}
              >
                Directly ingest from databases and SaaS providers
              </span>
              <div className="connectors-grid">
                <div className="connector-card">
                  <div className="connector-logo">
                    <i className="fas fa-database"></i>
                  </div>
                  <strong style={{ color: "#fff", fontSize: "12px" }}>
                    PostgreSQL
                  </strong>
                </div>
                <div className="connector-card">
                  <div className="connector-logo" style={{ color: "#00c5ea" }}>
                    <i className="fas fa-snowflake"></i>
                  </div>
                  <strong style={{ color: "#fff", fontSize: "12px" }}>
                    Snowflake
                  </strong>
                </div>
                <div className="connector-card">
                  <div className="connector-logo" style={{ color: "#ffb547" }}>
                    <i className="fas fa-server"></i>
                  </div>
                  <strong style={{ color: "#fff", fontSize: "12px" }}>
                    AWS S3
                  </strong>
                </div>
                <div className="connector-card">
                  <div className="connector-logo" style={{ color: "#7551ff" }}>
                    <i className="fas fa-plug"></i>
                  </div>
                  <strong style={{ color: "#fff", fontSize: "12px" }}>
                    Jira API
                  </strong>
                </div>
              </div>
            </div>
          </section>
        )}

        {/* ═══════════════════════════════════════════════════
                     KANBAN VIEW (Applications)
                     ═══════════════════════════════════════════════════ */}
        {currentSection === "kanban" && (
          <section className="page-section">
            <div className="panel">
              <h2 className="panel-title" style={{ marginBottom: "20px" }}>
                RCA Action Board
              </h2>
              <div className="kanban-grid">
                {Object.keys(kanban).map((colKey) => {
                  const col = kanban[colKey];
                  return (
                    <div key={colKey} className="kanban-col">
                      <div className="kanban-col-header">
                        <span>{col.title}</span>
                        <span className="alert-pill" style={{ margin: 0 }}>
                          {col.cards.length}
                        </span>
                      </div>
                      <div className="kanban-cards">
                        {col.cards.map((c) => (
                          <div key={c.id} className="kanban-card">
                            <h4 className="kanban-card-title">{c.title}</h4>
                            <p className="kanban-card-desc">{c.desc}</p>
                            <div
                              style={{
                                display: "flex",
                                gap: "8px",
                                marginTop: "10px",
                                justifyContent: "flex-end",
                              }}
                            >
                              {colKey !== "todo" && (
                                <button
                                  type="button"
                                  style={{
                                    fontSize: "10px",
                                    color: "var(--vui-text-muted)",
                                    cursor: "pointer",
                                  }}
                                  onClick={() =>
                                    moveKanbanCard(
                                      c.id,
                                      colKey,
                                      colKey === "progress"
                                        ? "todo"
                                        : "progress",
                                    )
                                  }
                                >
                                  ← Move
                                </button>
                              )}
                              {colKey !== "done" && (
                                <button
                                  type="button"
                                  style={{
                                    fontSize: "10px",
                                    color: "var(--vui-blue)",
                                    cursor: "pointer",
                                  }}
                                  onClick={() =>
                                    moveKanbanCard(
                                      c.id,
                                      colKey,
                                      colKey === "todo" ? "progress" : "done",
                                    )
                                  }
                                >
                                  Move →
                                </button>
                              )}
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          </section>
        )}

        {/* ═══════════════════════════════════════════════════
                     WIZARD FORM
                     ═══════════════════════════════════════════════════ */}
        {currentSection === "wizard" && (
          <section className="page-section">
            <div
              className="panel"
              style={{ maxWidth: "600px", margin: "0 auto" }}
            >
              <h2
                className="panel-title"
                style={{ textAlign: "center", marginBottom: "20px" }}
              >
                Setup Action Plan
              </h2>
              <div className="wizard-steps">
                <div
                  className={`wizard-step ${wizardStep >= 1 ? "active" : ""}`}
                >
                  <div className="wizard-step-num">1</div>
                  <span>Profile</span>
                </div>
                <div
                  className={`wizard-step ${wizardStep >= 2 ? "active" : ""}`}
                >
                  <div className="wizard-step-num">2</div>
                  <span>Options</span>
                </div>
                <div
                  className={`wizard-step ${wizardStep >= 3 ? "active" : ""}`}
                >
                  <div className="wizard-step-num">3</div>
                  <span>Verify</span>
                </div>
              </div>

              {wizardStep === 1 && (
                <div>
                  <div className="form-group">
                    <label>Owner Name</label>
                    <input
                      className="form-input"
                      type="text"
                      placeholder="Enter name"
                      value={wizardForm.name}
                      onChange={(e) =>
                        setWizardForm({ ...wizardForm, name: e.target.value })
                      }
                    />
                  </div>
                  <div className="form-group">
                    <label>Notification Email</label>
                    <input
                      className="form-input"
                      type="email"
                      placeholder="Enter email"
                      value={wizardForm.email}
                      onChange={(e) =>
                        setWizardForm({ ...wizardForm, email: e.target.value })
                      }
                    />
                  </div>
                </div>
              )}

              {wizardStep === 2 && (
                <div>
                  <div className="form-group">
                    <label>Escalation Role</label>
                    <select
                      className="form-input"
                      value={wizardForm.role}
                      onChange={(e) =>
                        setWizardForm({ ...wizardForm, role: e.target.value })
                      }
                    >
                      <option>Admin</option>
                      <option>QA Lead</option>
                      <option>Supplier Representative</option>
                    </select>
                  </div>
                  <div className="form-group">
                    <label>Task Summary</label>
                    <textarea
                      className="form-input"
                      rows="4"
                      placeholder="Describe task scope"
                      value={wizardForm.bio}
                      onChange={(e) =>
                        setWizardForm({ ...wizardForm, bio: e.target.value })
                      }
                    />
                  </div>
                </div>
              )}

              {wizardStep === 3 && (
                <div style={{ fontSize: "13px", lineHeight: "1.8" }}>
                  <p
                    style={{
                      color: "var(--vui-text-secondary)",
                      marginBottom: "8px",
                    }}
                  >
                    Please check details before submission:
                  </p>
                  <div
                    style={{
                      padding: "16px",
                      background: "rgba(255,255,255,0.02)",
                      borderRadius: "10px",
                      border: "1px solid var(--vui-border)",
                    }}
                  >
                    <div>
                      <strong>Name:</strong>{" "}
                      {wizardForm.name || "Not specified"}
                    </div>
                    <div>
                      <strong>Email:</strong>{" "}
                      {wizardForm.email || "Not specified"}
                    </div>
                    <div>
                      <strong>Role:</strong> {wizardForm.role}
                    </div>
                    <div>
                      <strong>Bio:</strong> {wizardForm.bio || "Not specified"}
                    </div>
                  </div>
                </div>
              )}

              <div className="wizard-actions">
                <button
                  className="btn-primary"
                  style={{
                    background: "rgba(255,255,255,0.08)",
                    color: "#fff",
                  }}
                  disabled={wizardStep === 1}
                  onClick={() => setWizardStep((prev) => prev - 1)}
                >
                  Back
                </button>
                {wizardStep < 3 ? (
                  <button
                    className="btn-primary"
                    onClick={() => setWizardStep((prev) => prev + 1)}
                  >
                    Next
                  </button>
                ) : (
                  <button
                    className="btn-primary"
                    onClick={() => {
                      alert("Form Submitted!");
                      setWizardStep(1);
                      setWizardForm({
                        name: "",
                        email: "",
                        role: "Admin",
                        bio: "",
                      });
                    }}
                  >
                    Submit
                  </button>
                )}
              </div>
            </div>
          </section>
        )}

        {/* ═══════════════════════════════════════════════════
                     DATATABLES
                     ═══════════════════════════════════════════════════ */}
        {currentSection === "datatables" && (
          <section className="page-section">
            <div className="panel">
              <div className="panel-header" style={{ marginBottom: "16px" }}>
                <div>
                  <h2 className="panel-title">QA Tickets Log</h2>
                  <span className="panel-subtitle">
                    List of individual system alerts and complaints
                  </span>
                </div>
                <div
                  className="topbar-search"
                  style={{ margin: 0, width: "220px" }}
                >
                  <i className="fas fa-search"></i>
                  <input
                    type="search"
                    placeholder="Search tickets..."
                    value={searchQuery}
                    onChange={(e) => {
                      setSearchQuery(e.target.value);
                      setTablePage(1);
                    }}
                  />
                </div>
              </div>
              <div className="table-responsive">
                <table className="datatable">
                  <thead>
                    <tr>
                      <th
                        style={{ cursor: "pointer" }}
                        onClick={() => handleSort("id")}
                      >
                        ID {sortColumn === "id" ? (sortAsc ? "▲" : "▼") : ""}
                      </th>
                      <th
                        style={{ cursor: "pointer" }}
                        onClick={() => handleSort("product")}
                      >
                        Product{" "}
                        {sortColumn === "product" ? (sortAsc ? "▲" : "▼") : ""}
                      </th>
                      <th
                        style={{ cursor: "pointer" }}
                        onClick={() => handleSort("component")}
                      >
                        Component{" "}
                        {sortColumn === "component"
                          ? sortAsc
                            ? "▲"
                            : "▼"
                          : ""}
                      </th>
                      <th
                        style={{ cursor: "pointer" }}
                        onClick={() => handleSort("severity")}
                      >
                        Severity{" "}
                        {sortColumn === "severity" ? (sortAsc ? "▲" : "▼") : ""}
                      </th>
                      <th>Description</th>
                      <th
                        style={{ cursor: "pointer" }}
                        onClick={() => handleSort("date")}
                      >
                        Ingestion Date{" "}
                        {sortColumn === "date" ? (sortAsc ? "▲" : "▼") : ""}
                      </th>
                      <th
                        style={{ cursor: "pointer" }}
                        onClick={() => handleSort("status")}
                      >
                        Status{" "}
                        {sortColumn === "status" ? (sortAsc ? "▲" : "▼") : ""}
                      </th>
                    </tr>
                  </thead>
                  <tbody>
                    {paginatedTickets.map((t) => (
                      <tr key={t.id}>
                        <td
                          style={{
                            fontWeight: "700",
                            color: "var(--vui-blue)",
                          }}
                        >
                          {t.id}
                        </td>
                        <td>{t.product}</td>
                        <td>{t.component}</td>
                        <td>
                          <span
                            className={`alert-pill ${t.severity === "Critical" ? "danger" : t.severity === "High" ? "warn" : ""}`}
                            style={{ margin: 0 }}
                          >
                            {t.severity}
                          </span>
                        </td>
                        <td
                          style={{
                            color: "var(--vui-text-secondary)",
                            maxWidth: "250px",
                            overflow: "hidden",
                            textOverflow: "ellipsis",
                            whiteSpace: "nowrap",
                          }}
                        >
                          {t.desc}
                        </td>
                        <td>{t.date}</td>
                        <td>
                          <span
                            className="alert-pill"
                            style={{
                              background:
                                t.status === "Resolved"
                                  ? "rgba(1,181,116,0.18)"
                                  : "rgba(255,255,255,0.06)",
                              color:
                                t.status === "Resolved" ? "#6ee7b7" : "#fff",
                              margin: 0,
                            }}
                          >
                            {t.status}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="pagination-row">
                <span>
                  Showing {(tablePage - 1) * itemsPerPage + 1} to{" "}
                  {Math.min(tablePage * itemsPerPage, sortedTickets.length)} of{" "}
                  {sortedTickets.length} tickets
                </span>
                <div style={{ display: "flex", gap: "8px" }}>
                  <button
                    className="btn-primary"
                    style={{ height: "30px", padding: "0 12px" }}
                    disabled={tablePage === 1}
                    onClick={() => setTablePage((p) => p - 1)}
                  >
                    Prev
                  </button>
                  <button
                    className="btn-primary"
                    style={{ height: "30px", padding: "0 12px" }}
                    disabled={tablePage === totalPages || totalPages === 0}
                    onClick={() => setTablePage((p) => p + 1)}
                  >
                    Next
                  </button>
                </div>
              </div>
            </div>
          </section>
        )}

        {/* ═══════════════════════════════════════════════════
                     CALENDAR
                     ═══════════════════════════════════════════════════ */}
        {currentSection === "calendar" && (
          <section className="page-section">
            <div className="panel">
              <div className="panel-header">
                <div>
                  <h2 className="panel-title">Scheduler Run Logs</h2>
                  <span className="panel-subtitle">
                    Select a day to log a new manual analysis event
                  </span>
                </div>
              </div>
              <div className="calendar-grid">
                {/* Header */}
                {["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"].map((d) => (
                  <div key={d} className="calendar-header-day">
                    {d}
                  </div>
                ))}
                {/* Empty offset days */}
                {Array.from({ length: 5 }).map((_, i) => (
                  <div
                    key={`offset-${i}`}
                    className="calendar-day-box"
                    style={{ opacity: 0.2 }}
                  />
                ))}
                {/* Days 1 to 30 */}
                {Array.from({ length: 30 }).map((_, i) => {
                  const dayNum = i + 1;
                  const dayEvents = events.filter((e) => e.date === dayNum);
                  const isSelected = selectedCalDay === dayNum;
                  return (
                    <div
                      key={dayNum}
                      className="calendar-day-box"
                      style={{
                        background: isSelected ? "rgba(0,117,255,0.06)" : "",
                        cursor: "pointer",
                      }}
                      onClick={() => setSelectedCalDay(dayNum)}
                    >
                      <span className="calendar-day-num">{dayNum}</span>
                      {dayEvents.map((e, idx) => (
                        <div
                          key={idx}
                          className="calendar-event"
                          title={e.text}
                        >
                          {e.text}
                        </div>
                      ))}
                    </div>
                  );
                })}
              </div>

              {selectedCalDay && (
                <div
                  style={{
                    marginTop: "20px",
                    padding: "16px",
                    background: "rgba(255,255,255,0.02)",
                    borderRadius: "12px",
                    border: "1px solid var(--vui-border)",
                  }}
                >
                  <strong
                    style={{
                      display: "block",
                      marginBottom: "8px",
                      color: "#fff",
                    }}
                  >
                    Add Event for Day {selectedCalDay}
                  </strong>
                  <div style={{ display: "flex", gap: "10px" }}>
                    <input
                      className="form-input"
                      type="text"
                      placeholder="Event title (e.g. Model validation)"
                      value={newEventInput}
                      onChange={(e) => setNewEventInput(e.target.value)}
                      style={{ flex: 1 }}
                    />
                    <button className="btn-primary" onClick={addCalendarEvent}>
                      Add Event
                    </button>
                    <button
                      className="btn-primary"
                      style={{
                        background: "rgba(255,255,255,0.08)",
                        color: "#fff",
                      }}
                      onClick={() => setSelectedCalDay(null)}
                    >
                      Cancel
                    </button>
                  </div>
                </div>
              )}
            </div>
          </section>
        )}

        {/* ═══════════════════════════════════════════════════
                     MOCK / OTHER STATIC PAGES (Billing, Pricing, Auth)
                     ═══════════════════════════════════════════════════ */}
        {[
          "profile",
          "profile-projects",
          "new-user",
          "user-reports",
          "account-settings",
          "billing",
          "invoice",
          "projects-general",
          "timeline",
          "new-project",
          "pricing",
          "rtl",
          "widgets",
          "charts",
          "notifications",
          "signin-cover",
          "signin-illustration",
          "signup-basic",
          "signup-cover",
          "signup-illustration",
          "reset-password",
        ].includes(currentSection) && (
          <section className="page-section">
            <div
              className="panel"
              style={{ textAlign: "center", padding: "40px" }}
            >
              <div
                className="metric-icon"
                style={{
                  margin: "0 auto 16px",
                  width: "50px",
                  height: "50px",
                  fontSize: "20px",
                }}
              >
                <i className="fas fa-lock"></i>
              </div>
              <h2 className="panel-title">
                {currentSection.replace("-", " ").toUpperCase()}
              </h2>
              <p
                style={{
                  color: "var(--vui-text-secondary)",
                  marginTop: "8px",
                  fontSize: "13px",
                }}
              >
                This page mock is successfully integrated into the routing logic
                under the Admin role permissions.
              </p>
              <button
                className="btn-primary"
                style={{ marginTop: "20px" }}
                onClick={() => handleNavigate("crm")}
              >
                Return to CRM Dashboard
              </button>
            </div>
          </section>
        )}
      </main>

      {/* ═══════════════════════════════════════════════════
                 ROOT CAUSE AI PANEL DRAWER & FAB
                 ═══════════════════════════════════════════════════ */}
      <RootCauseAIPanel
        isCopilotOpen={isCopilotOpen}
        setIsCopilotOpen={setIsCopilotOpen}
        chatLog={chatLog}
        setChatLog={setChatLog}
        copilotInput={copilotInput}
        setCopilotInput={setCopilotInput}
      />


      {/* ═══════════════════════════════════════════════════
                 SYSTEM CONFIGURATOR / SETTINGS DRAWER
                 ═══════════════════════════════════════════════════ */}
      <div
        className={`copilot-widget ${isSettingsOpen ? "active" : ""}`}
        id="settingsWidget"
        style={{ zIndex: 1001 }}
      >
        <div className="copilot-header">
          <div className="copilot-brand">
            <div
              className="copilot-icon"
              style={{ background: "var(--vui-blue)" }}
            >
              <i className="fas fa-gear"></i>
            </div>
            <div>
              <strong>System Settings</strong>
              <span>QualityIQ Customizer</span>
            </div>
          </div>
          <button
            className="copilot-close"
            type="button"
            aria-label="Close"
            onClick={() => setIsSettingsOpen(false)}
          >
            <i className="fas fa-xmark"></i>
          </button>
        </div>

        <div
          style={{
            padding: "20px",
            display: "flex",
            flexDirection: "column",
            gap: "24px",
            flex: 1,
            overflowY: "auto",
          }}
        >
          {/* Role Toggling */}
          <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
            <span
              style={{
                fontSize: "11px",
                fontWeight: "700",
                color: "var(--vui-text-muted)",
                textTransform: "uppercase",
                letterSpacing: "0.05em",
              }}
            >
              Active Session Role
            </span>
            <div style={{ display: "flex", gap: "10px" }}>
              <button
                type="button"
                className="btn-primary"
                style={{
                  flex: 1,
                  justifyContent: "center",
                  background:
                    userRole === "admin"
                      ? "var(--vui-blue)"
                      : "rgba(255,255,255,0.06)",
                }}
                onClick={() => setUserRole("admin")}
              >
                Admin View
              </button>
              <button
                type="button"
                className="btn-primary"
                style={{
                  flex: 1,
                  justifyContent: "center",
                  background:
                    userRole === "user"
                      ? "var(--vui-blue)"
                      : "rgba(255,255,255,0.06)",
                }}
                onClick={() => setUserRole("user")}
              >
                User View
              </button>
            </div>
          </div>

          {/* Theme Customizer */}
          <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
            <span
              style={{
                fontSize: "11px",
                fontWeight: "700",
                color: "var(--vui-text-muted)",
                textTransform: "uppercase",
                letterSpacing: "0.05em",
              }}
            >
              Theme Style
            </span>
            <div style={{ display: "flex", gap: "10px" }}>
              <button
                type="button"
                className="btn-primary"
                style={{
                  flex: 1,
                  justifyContent: "center",
                  background: "var(--vui-blue)",
                }}
                onClick={() => alert("Nebula Space theme is active!")}
              >
                Nebula Space
              </button>
            </div>
          </div>

          {/* Clear Chat Logs */}
          <div
            style={{
              display: "flex",
              flexDirection: "column",
              gap: "8px",
              marginTop: "auto",
            }}
          >
            <button
              type="button"
              className="btn-primary"
              style={{
                justifyContent: "center",
                background: "rgba(227,26,26,0.15)",
                color: "#fca5a5",
                border: "1px solid rgba(227,26,26,0.3)",
              }}
              onClick={() => {
                setChatLog([
                  {
                    sender: "ai",
                    text: "Hi! I'm your quality intelligence copilot. Ask me about products, anomalies, regions, or severity trends.",
                  },
                ]);
                alert("AI Copilot chat history cleared!");
              }}
            >
              <i className="fas fa-trash-can"></i> Clear Chat History
            </button>
          </div>
        </div>
      </div>

      {/* ── Premium Feature Lock Modal ── */}
      {lockedFeature && (
        <div className="demo-lock-overlay" onClick={() => setLockedFeature(null)}>
          <div className="demo-lock-modal" onClick={(e) => e.stopPropagation()}>
            <div className="demo-lock-icon">
              <svg viewBox="0 0 24 24" width="28" height="28" fill="none" xmlns="http://www.w3.org/2000/svg" style={{ display: "block" }}>
                <rect x="3" y="11" width="18" height="11" rx="2" ry="2" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round"/>
                <path d="M7 11V7a5 5 0 0 1 10 0v4" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round"/>
              </svg>
            </div>
            <h3 className="demo-lock-title">Premium Sandbox Feature</h3>
            <p className="demo-lock-text">
              The <strong>{lockedFeature}</strong> module is locked in this public interactive preview. 
              Custom data ingestion pipelines, SSO integrations, and raw database explorers are reserved for full enterprise deployments.
            </p>
            <div className="demo-lock-actions">
              <button 
                className="demo-lock-btn primary" 
                onClick={() => {
                  setLockedFeature(null);
                  window.parent.postMessage({ type: 'open_demo_request' }, '*');
                }}
              >
                Request Platform Access
              </button>
              <button className="demo-lock-btn secondary" onClick={() => setLockedFeature(null)}>
                Keep Exploring Sandbox
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
