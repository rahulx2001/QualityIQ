/** Canonical NHTSA cohort + backtest metrics — single source for dashboard & SkewAI */

export const NHTSA_COHORT = {
  vehicles: 5,
  complaintsIngested: 10432,
  anomalyDays: 23,
};

/** Known legacy appliance SKUs from the v1 warehouse seed. */
const LEGACY_APPLIANCE_PREFIXES = [
  "WM-",
  "REF-",
  "AC-",
  "TV-",
  "DW-",
  "MW-",
  "PH-",
];

export const NHTSA_VEHICLE_NAMES = [
  "Ford Explorer",
  "Chevrolet Bolt EV",
  "Honda Civic",
  "Hyundai Sonata",
  "Toyota Camry",
];

export function isLegacyApplianceSku(sku) {
  if (!sku) return false;
  const s = String(sku).toUpperCase();
  return LEGACY_APPLIANCE_PREFIXES.some((p) => s.startsWith(p));
}

/** True when cluster list looks like the NHTSA vehicle cohort (not appliance seed). */
export function isNhtsaCohortData(clusters = []) {
  if (!clusters.length) return false;
  const legacy = clusters.filter((c) => isLegacyApplianceSku(c.product_sku)).length;
  return legacy < clusters.length * 0.5;
}

export function nhtsaDataLabel(opts = {}) {
  const { sample = true, complaints, vehicles } = opts;
  const v = vehicles ?? NHTSA_COHORT.vehicles;
  const c = complaints ?? NHTSA_COHORT.complaintsIngested;
  const prefix = sample ? "Sample cohort" : "Live cohort";
  return `${prefix} · NHTSA ODI · ${v} vehicles · ${Number(c).toLocaleString()} complaints`;
}

export function backtestStatusLabel() {
  return `Recall backtest loaded · ${NHTSA_COHORT.vehicles} vehicles`;
}

export const BACKTEST_METRICS = {
  medianLead: "56d",
  medianLeadDays: 56,
  precision: "3/5",
  precisionCaught: 3,
  precisionTotal: 5,
  recallsCaught: 3,
  recallsMissed: 2,
  vehicles: 5,
  falseAlarmRate: "22%",
  missesLabel: "2 recalls missed",
  sampleTag: "Backtest numbers from sample eval (reproducible engine pending)",
};

export const BACKTEST_ROWS = [
  {
    recallId: "21V123000",
    vehicle: "Ford Explorer",
    component: "Brake hose",
    alertDate: "2021-03-02",
    recallDate: "2021-05-14",
    leadTime: "+73d",
    status: "caught",
  },
  {
    recallId: "20V701000",
    vehicle: "Chevrolet Bolt EV",
    component: "Battery thermal",
    alertDate: "2020-09-18",
    recallDate: "2020-11-13",
    leadTime: "+56d",
    status: "caught",
  },
  {
    recallId: "21V456000",
    vehicle: "Honda Civic",
    component: "Fuel pump",
    alertDate: "2021-04-10",
    recallDate: "2021-05-24",
    leadTime: "+44d",
    status: "caught",
  },
  {
    recallId: "22V-089",
    vehicle: "Hyundai Sonata",
    component: "Engine knock",
    alertDate: "—",
    recallDate: "2022-03-08",
    leadTime: "—",
    status: "missed",
  },
  {
    recallId: "21V332000",
    vehicle: "Toyota Camry",
    component: "Airbag inflator",
    alertDate: "—",
    recallDate: "2021-08-20",
    leadTime: "—",
    status: "missed",
  },
];

export const BACKTEST_MISSES = [
  {
    recallId: "22V-089",
    vehicle: "Hyundai Sonata",
    reason:
      "Complaints clustered only after recall publicity — volume too low pre-announcement.",
  },
  {
    recallId: "21V332000",
    vehicle: "Toyota Camry",
    reason:
      "Component label mismatch — complaints filed under SEAT BELTS, recall filed under AIR BAG.",
  },
];

/** CSV export for the backtest scoreboard. */
export function exportBacktestCsv(rows = BACKTEST_ROWS) {
  const header = [
    "recall_id",
    "vehicle",
    "component",
    "alert_date",
    "recall_date",
    "lead_time",
    "status",
  ];
  const lines = rows.map((r) =>
    [
      r.recallId,
      r.vehicle,
      r.component,
      r.alertDate,
      r.recallDate,
      r.leadTime,
      r.status,
    ]
      .map((v) => `"${String(v).replace(/"/g, '""')}"`)
      .join(","),
  );
  const csv = [header.join(","), ...lines].join("\n");
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `nhtsa-backtest-${new Date().toISOString().slice(0, 10)}.csv`;
  a.click();
  URL.revokeObjectURL(url);
}