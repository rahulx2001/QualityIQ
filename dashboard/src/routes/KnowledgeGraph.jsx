// KnowledgeGraph — TASK 5 surface. Five use cases in one page:
//   1. Same batch, same failure inference
//   2. Technician-repair efficacy ranking
//   3. Supplier quality propagation
//   4. Warranty fraud rings
//   5. Cross-customer failure prediction
//
// The graph is built (or rebuilt) by hitting POST /api/v1/kg/rebuild.

import { useState } from "react";
import { KpiTile } from "../components/KpiTile";
import { LoadingState, ErrorState } from "../components/StateViews";
import {
  useKgCrossCustomerPrediction,
  useKgRebuild,
  useKgSameBatchFailure,
  useKgStats,
  useKgSupplierQuality,
  useKgTechnicianEfficacy,
  useKgWarrantyFraudRings,
} from "../hooks";

const PRODUCTS = [
  "Ford Explorer",
  "Chevrolet Bolt EV",
  "Honda Civic",
  "Hyundai Sonata",
  "Toyota Camry",
];

const COMPONENTS = [
  "Brake hose",
  "Battery thermal",
  "Fuel pump",
  "Engine knock",
  "Airbag inflator",
  "Steering column",
  "Electrical system",
  "Power train",
  "Seat belts",
  "Service brakes",
  "Vehicle speed control",
  "Suspension",
  "Tires",
  "Visibility",
  "Air bags",
];

const SYMPTOMS = [
  { id: "", label: "Any symptom" },
  { id: "SYM-FIRE", label: "Fire / smoke" },
  { id: "SYM-STALL", label: "Stall at speed" },
  { id: "SYM-BRAKE", label: "Brake failure" },
  { id: "SYM-CRASH", label: "Crash involvement" },
  { id: "SYM-INJURY", label: "Injury reported" },
  { id: "SYM-NOISE", label: "Abnormal noise" },
  { id: "SYM-OVERHEAT", label: "Overheating" },
  { id: "SYM-LEAK", label: "Fluid leak" },
  { id: "SYM-PERF", label: "Performance degradation" },
];

const SUPPLIERS = [
  "OEM-FORD-01",
  "OEM-GM-01",
  "OEM-HONDA-01",
  "OEM-HYUNDAI-01",
  "OEM-TOYOTA-01",
  "TIER1-BRAKE-02",
];

export function KnowledgeGraph() {
  const stats = useKgStats();
  const rebuild = useKgRebuild();

  // Use-case state
  const [batchId, setBatchId] = useState("BATCH-EXPLORER-BRAKE-2021");
  const [supplierId, setSupplierId] = useState("OEM-FORD-01");
  const [predictSku, setPredictSku] = useState("Ford Explorer");
  const [predictComp, setPredictComp] = useState("Brake hose");
  const [predictSym, setPredictSym] = useState("");

  const sameBatch = useKgSameBatchFailure(batchId, { limit: 8 });
  const tech = useKgTechnicianEfficacy({ limit: 25 });
  const supplier = useKgSupplierQuality(supplierId, { limit: 8 });
  const warranty = useKgWarrantyFraudRings({ limit: 15 });
  const prediction = useKgCrossCustomerPrediction(
    predictSku,
    predictComp,
    predictSym || null,
    { limit: 8 },
  );

  const totalNodes =
    stats.data?.node_counts?.reduce((acc, x) => acc + (x.count || 0), 0) || 0;
  const totalEdges =
    stats.data?.edge_counts?.reduce((acc, x) => acc + (x.count || 0), 0) || 0;

  return (
    <div className="kg-page rs-route-page">
      <header className="page-head rs-page-head">
        <div>
          <h1 className="page-title">Knowledge Graph</h1>
          <p className="page-sub">
            NHTSA complaint graph · vehicle–component–symptom edges from ODI records and recall
            campaigns. Graph rebuild still reads the v1 warehouse until NHTSA ingestion ships.
          </p>
        </div>
        <button
          className="btn btn-primary"
          onClick={() => rebuild.mutate(true)}
          disabled={rebuild.isPending || import.meta.env.VITE_STATIC_DEMO === "1"}
          title={
            import.meta.env.VITE_STATIC_DEMO === "1"
              ? "Disabled in static portfolio demo"
              : "Drop and rebuild the graph from the current ticket CSV"
          }
        >
          {import.meta.env.VITE_STATIC_DEMO === "1"
            ? "Rebuild (demo disabled)"
            : rebuild.isPending
              ? "Rebuilding…"
              : "Rebuild graph"}
        </button>
      </header>

      <p className="qi-legacy-banner" role="status">
        UI filters use the 5-vehicle NHTSA cohort. Underlying graph data may still reflect the
        legacy appliance warehouse until ingestion is migrated.
      </p>

      {rebuild.isSuccess && (
        <div className="banner banner-ok">
          Graph rebuilt in {rebuild.data?.elapsed_seconds}s —{" "}
          {rebuild.data?.nodes?.toLocaleString()} nodes,{" "}
          {rebuild.data?.edges?.toLocaleString()} edges from{" "}
          {rebuild.data?.tickets?.toLocaleString()} tickets.
        </div>
      )}
      {rebuild.isError && (
        <ErrorState
          title="Rebuild failed"
          body={String(rebuild.error?.message || rebuild.error)}
        />
      )}

      <div className="kpi-row">
        <KpiTile
          label="Nodes"
          value={stats.data ? totalNodes.toLocaleString() : "—"}
        />
        <KpiTile
          label="Edges"
          value={stats.data ? totalEdges.toLocaleString() : "—"}
        />
        <KpiTile
          label="Node types"
          value={stats.data?.node_counts?.length ?? "—"}
        />
        <KpiTile
          label="Last build"
          value={
            stats.data?.last_build?.finished_at
              ? new Date(stats.data.last_build.finished_at).toLocaleString()
              : "—"
          }
        />
      </div>

      {stats.data && (
        <section className="kg-section rs-kg-card">
          <h2>
            <span className="rs-kg-num">◎</span>
            Graph composition
          </h2>
          <div className="kg-grid-2">
            <NodeTypesTable rows={stats.data.node_counts} />
            <TopEdgesTable rows={stats.data.edge_counts} />
          </div>
        </section>
      )}

      <section className="kg-section rs-kg-card">
        <h2>
          <span className="rs-kg-num">1</span>
          Same batch, same failure
        </h2>
        <p className="muted">
          For a given batch/lot, what failure modes concentrate there? A
          high <code>batch_share</code> means the batch is a lemon.
        </p>
        <div className="kg-form">
          <label>
            <span>Batch id</span>
            <input
              type="text"
              value={batchId}
              onChange={(e) => setBatchId(e.target.value)}
              placeholder="BATCH-WM-X200-202401"
            />
          </label>
        </div>
        {sameBatch.isLoading && <LoadingState label="Traversing batch…" />}
        {sameBatch.isError && (
          <ErrorState
            title="Same-batch query failed"
            body={String(sameBatch.error?.message || sameBatch.error)}
          />
        )}
        {sameBatch.data && (
          <BatchFailureTable rows={sameBatch.data} />
        )}
      </section>

      <section className="kg-section rs-kg-card">
        <h2>
          <span className="rs-kg-num">2</span>
          Technician efficacy ranking
        </h2>
        <p className="muted">
          Who is fixing what, and at what outcome quality? Higher{" "}
          <code>critical_share</code> = more of a tech's tickets are
          Critical (worse load).
        </p>
        {tech.isLoading && <LoadingState label="Loading technicians…" />}
        {tech.isError && (
          <ErrorState
            title="Technician query failed"
            body={String(tech.error?.message || tech.error)}
          />
        )}
        {tech.data && <TechnicianTable rows={tech.data} />}
      </section>

      <section className="kg-section rs-kg-card">
        <h2>
          <span className="rs-kg-num">3</span>
          Supplier quality propagation
        </h2>
        <p className="muted">
          For each supplier, where are their defects landing? High{" "}
          <code>supplier_share</code> on a failure mode means the supplier
          is concentrated there.
        </p>
        <div className="kg-form">
          <label>
            <span>Supplier</span>
            <select
              value={supplierId}
              onChange={(e) => setSupplierId(e.target.value)}
            >
              {SUPPLIERS.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </label>
        </div>
        {supplier.isLoading && (
          <LoadingState label="Tracing supplier parts…" />
        )}
        {supplier.isError && (
          <ErrorState
            title="Supplier query failed"
            body={String(supplier.error?.message || supplier.error)}
          />
        )}
        {supplier.data && <SupplierTable rows={supplier.data} />}
      </section>

      <section className="kg-section rs-kg-card">
        <h2>
          <span className="rs-kg-num">4</span>
          Warranty fraud rings
        </h2>
        <p className="muted">
          Customers ranked by claim suspicion. A high{" "}
          <code>suspicion_score</code> + many models + many no-fault
          outcomes = investigate.
        </p>
        {warranty.isLoading && (
          <LoadingState label="Scoring claims…" />
        )}
        {warranty.isError && (
          <ErrorState
            title="Warranty query failed"
            body={String(warranty.error?.message || warranty.error)}
          />
        )}
        {warranty.data && warranty.data.length > 0 ? (
          <WarrantyTable rows={warranty.data} />
        ) : (
          warranty.data && (
            <p className="muted">
              No warranty claims on file yet. Claims are auto-created for
              tickets with Critical severity on units less than 12 months
              old.
            </p>
          )
        )}
      </section>

      <section className="kg-section rs-kg-card">
        <h2>
          <span className="rs-kg-num">5</span>
          Cross-customer failure prediction
        </h2>
        <p className="muted">
          For a (model, component) — and optionally a symptom — what root
          causes has the graph seen? This is the headline query: "if your
          customer reports X, here's what we usually find."
        </p>
        <div className="kg-form">
          <label>
            <span>Model</span>
            <select
              value={predictSku}
              onChange={(e) => setPredictSku(e.target.value)}
            >
              {PRODUCTS.map((p) => (
                <option key={p} value={p}>
                  {p}
                </option>
              ))}
            </select>
          </label>
          <label>
            <span>Component</span>
            <select
              value={predictComp}
              onChange={(e) => setPredictComp(e.target.value)}
            >
              {COMPONENTS.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </label>
          <label>
            <span>Symptom</span>
            <select
              value={predictSym}
              onChange={(e) => setPredictSym(e.target.value)}
            >
              {SYMPTOMS.map((s) => (
                <option key={s.id || "any"} value={s.id}>
                  {s.label}
                </option>
              ))}
            </select>
          </label>
        </div>
        {prediction.isLoading && (
          <LoadingState label="Predicting failure chains…" />
        )}
        {prediction.isError && (
          <ErrorState
            title="Prediction failed"
            body={String(prediction.error?.message || prediction.error)}
          />
        )}
        {prediction.data && (
          <PredictionTable rows={prediction.data} />
        )}
      </section>
    </div>
  );
}

// ── Tiny table components, all in the foreman.css class names ──────

function NodeTypesTable({ rows }) {
  if (!rows || rows.length === 0) return <p className="muted">No nodes.</p>;
  return (
    <table className="data-table compact">
      <thead>
        <tr>
          <th>Node type</th>
          <th className="num">Count</th>
        </tr>
      </thead>
      <tbody>
        {rows.map((r) => (
          <tr key={r.node_type}>
            <td>
              <code>{r.node_type}</code>
            </td>
            <td className="num">{r.count.toLocaleString()}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function TopEdgesTable({ rows }) {
  if (!rows || rows.length === 0) return <p className="muted">No edges.</p>;
  return (
    <table className="data-table compact">
      <thead>
        <tr>
          <th>Edge type</th>
          <th className="num">Count</th>
        </tr>
      </thead>
      <tbody>
        {rows.slice(0, 15).map((r) => (
          <tr key={r.edge_type}>
            <td>
              <code>{r.edge_type}</code>
            </td>
            <td className="num">{r.count.toLocaleString()}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function BatchFailureTable({ rows }) {
  if (!rows || rows.length === 0)
    return <p className="muted">No failure modes found for this batch.</p>;
  return (
    <table className="data-table">
      <thead>
        <tr>
          <th>Failure mode</th>
          <th className="num">Batch tickets</th>
          <th className="num">Global tickets</th>
          <th className="num">Batch share</th>
        </tr>
      </thead>
      <tbody>
        {rows.map((r) => (
          <tr key={r.failure_mode_id}>
            <td>{r.failure_mode}</td>
            <td className="num">{r.batch_ticket_count}</td>
            <td className="num">{r.global_ticket_count}</td>
            <td className="num">
              {r.batch_share == null ? "—" : `${(r.batch_share * 100).toFixed(1)}%`}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function TechnicianTable({ rows }) {
  return (
    <table className="data-table">
      <thead>
        <tr>
          <th>Technician</th>
          <th>Facility</th>
          <th>Cert</th>
          <th className="num">Tenure (mo)</th>
          <th className="num">Repairs</th>
          <th className="num">Critical</th>
          <th className="num">Critical share</th>
          <th className="num">Parts used</th>
        </tr>
      </thead>
      <tbody>
        {rows.map((r) => (
          <tr key={r.technician_id}>
            <td>
              <div className="cell-strong">{r.name}</div>
              <div className="cell-sub">{r.technician_id}</div>
            </td>
            <td>{r.facility_id}</td>
            <td>{r.cert_level}</td>
            <td className="num">{r.tenure_months ?? "—"}</td>
            <td className="num">{r.repair_count}</td>
            <td className="num">{r.critical_repairs}</td>
            <td className="num">{(r.critical_share * 100).toFixed(1)}%</td>
            <td className="num">{r.parts_used}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function SupplierTable({ rows }) {
  if (!rows || rows.length === 0)
    return (
      <p className="muted">
        No failures traced to this supplier. (The supplier may not supply
        parts to any failed component on file.)
      </p>
    );
  return (
    <table className="data-table">
      <thead>
        <tr>
          <th>Failure mode</th>
          <th className="num">Supplier tickets</th>
          <th className="num">Global tickets</th>
          <th className="num">Supplier share</th>
        </tr>
      </thead>
      <tbody>
        {rows.map((r) => (
          <tr key={r.failure_mode_id}>
            <td>{r.failure_mode}</td>
            <td className="num">{r.supplier_ticket_count}</td>
            <td className="num">{r.global_ticket_count}</td>
            <td className="num">
              {r.supplier_share == null
                ? "—"
                : `${(r.supplier_share * 100).toFixed(1)}%`}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function WarrantyTable({ rows }) {
  return (
    <table className="data-table">
      <thead>
        <tr>
          <th>Customer</th>
          <th className="num">Claims</th>
          <th className="num">Models</th>
          <th className="num">No-fault</th>
          <th className="num">No-fault share</th>
          <th className="num">Suspicion</th>
        </tr>
      </thead>
      <tbody>
        {rows.map((r) => (
          <tr key={r.customer_id}>
            <td>
              <div className="cell-strong">{r.customer_name || r.customer_id}</div>
              <div className="cell-sub">{r.customer_id}</div>
            </td>
            <td className="num">{r.claim_count}</td>
            <td className="num">{r.model_count}</td>
            <td className="num">{r.no_fault_count}</td>
            <td className="num">{(r.no_fault_share * 100).toFixed(1)}%</td>
            <td className="num">
              <span
                className={
                  r.suspicion_score >= 4
                    ? "sev-chip sev-critical size-sm"
                    : r.suspicion_score >= 2
                    ? "sev-chip sev-medium size-sm"
                    : "sev-chip sev-low size-sm"
                }
              >
                {r.suspicion_score.toFixed(2)}
              </span>
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function PredictionTable({ rows }) {
  if (!rows || rows.length === 0)
    return (
      <p className="muted">
        No chains found. The graph has no tickets for this (model,
        component) yet, or none that exhibit the chosen symptom.
      </p>
    );
  return (
    <table className="data-table">
      <thead>
        <tr>
          <th>Failure mode</th>
          <th className="num">Tickets (FM)</th>
          <th>→</th>
          <th>Root cause</th>
          <th className="num">Tickets (RC)</th>
        </tr>
      </thead>
      <tbody>
        {rows.map((r, i) => (
          <tr key={`${r.failure_mode_id}-${r.root_cause_id || "x"}-${i}`}>
            <td>
              <div className="cell-strong">{r.failure_mode}</div>
              <div className="cell-sub">{r.failure_mode_id}</div>
            </td>
            <td className="num">{r.failure_ticket_count}</td>
            <td className="arrow">→</td>
            <td>
              <div className="cell-strong">{r.root_cause || "—"}</div>
              <div className="cell-sub">{r.root_cause_id}</div>
            </td>
            <td className="num">{r.cause_ticket_count}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
