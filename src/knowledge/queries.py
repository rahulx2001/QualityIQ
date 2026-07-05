"""Knowledge Graph — the five product use cases.

Each function runs as one SQL query against the kg_nodes / kg_edges
tables. The graph is what makes these fast: we traverse edges rather
than recomputing joins from tickets.

Use cases (per TASK 5):
    1. same_batch_same_failure  — "is this batch a lemon?"
    2. technician_efficacy      — outcome-weighted repair ranking
    3. supplier_quality         — defect propagation per supplier
    4. warranty_fraud_rings     — clusters of suspicious claims
    5. cross_customer_prediction — "if you have X and report Y, you
                                    have Z% chance of root cause W"
"""

from __future__ import annotations

import json
import logging
from typing import Any

from src.knowledge.graph import connection
from src.knowledge.ontology import EdgeType, NodeType

logger = logging.getLogger(__name__)


# ── helpers ───────────────────────────────────────────────────────────


def _row_dicts(con, sql: str, params: list | None = None) -> list[dict[str, Any]]:
    cur = con.execute(sql, params or [])
    cols = [d[0] for d in cur.description]
    out: list[dict[str, Any]] = []
    for r in cur.fetchall():
        d = dict(zip(cols, r, strict=False))
        for k, v in list(d.items()):
            if isinstance(v, (bytes, bytearray)):
                try:
                    d[k] = v.decode()
                except Exception:
                    pass
        out.append(d)
    return out


def _ids(*parts: str) -> str:
    """Compose node ids consistently (`{NodeType}:{key}`)."""
    return ":".join(parts)


def _model(sku: str) -> str:
    return _ids(NodeType.MODEL.value, sku)


def _component(comp: str) -> str:
    return _ids(NodeType.COMPONENT.value, comp)


def _batch(batch_id: str) -> str:
    return _ids(NodeType.BATCH.value, batch_id)


def _supplier(sid: str) -> str:
    return _ids(NodeType.SUPPLIER.value, sid)


def _symptom(sid: str) -> str:
    return _ids(NodeType.SYMPTOM.value, sid)


# ── 1. Same batch, same failure inference ────────────────────────────


def same_batch_same_failure(batch_id: str, *, limit: int = 10) -> list[dict[str, Any]]:
    """Top failure modes attributable to a specific batch.

    `batch_id` is the canonical key, e.g. "BATCH-WM-X200-202401".
    """
    sql = """
        WITH batch_root_causes AS (
            SELECT DISTINCT e.src_node_id AS root_cause_id
            FROM kg_edges e
            WHERE e.edge_type = ?
              AND e.dst_node_id = ?
        ),
        batch_failures AS (
            SELECT DISTINCT e.src_node_id AS failure_mode_id
            FROM kg_edges e
            WHERE e.edge_type = ?
              AND e.dst_node_id IN (SELECT root_cause_id FROM batch_root_causes)
        ),
        batch_ticket_counts AS (
            SELECT e.dst_node_id AS failure_mode_id,
                   COUNT(DISTINCT e.ticket_id) AS batch_ticket_count
            FROM kg_edges e
            WHERE e.edge_type = ?
              AND e.dst_node_id IN (SELECT failure_mode_id FROM batch_failures)
              AND e.ticket_id IS NOT NULL
            GROUP BY e.dst_node_id
        ),
        global_ticket_counts AS (
            SELECT e.dst_node_id AS failure_mode_id,
                   COUNT(DISTINCT e.ticket_id) AS global_ticket_count
            FROM kg_edges e
            WHERE e.edge_type = ?
              AND e.ticket_id IS NOT NULL
            GROUP BY e.dst_node_id
        )
        SELECT
            n.id            AS failure_mode_id,
            n.display_name  AS failure_mode,
            COALESCE(btc.batch_ticket_count, 0) AS batch_ticket_count,
            COALESCE(gtc.global_ticket_count, 0) AS global_ticket_count,
            CASE
                WHEN COALESCE(gtc.global_ticket_count, 0) = 0 THEN NULL
                ELSE ROUND(COALESCE(btc.batch_ticket_count, 0) * 1.0
                            / gtc.global_ticket_count, 3)
            END AS batch_share
        FROM batch_failures bf
        JOIN kg_nodes n ON n.id = bf.failure_mode_id
        LEFT JOIN batch_ticket_counts btc
               ON btc.failure_mode_id = bf.failure_mode_id
        LEFT JOIN global_ticket_counts gtc
               ON gtc.failure_mode_id = bf.failure_mode_id
        ORDER BY batch_ticket_count DESC, batch_share DESC NULLS LAST
        LIMIT ?
    """
    with connection() as con:
        rows = _row_dicts(
            con,
            sql,
            [
                EdgeType.ROOT_CAUSE_TRACED_TO_BATCH.value,
                _batch(batch_id),
                EdgeType.FAILURE_CAUSED_BY.value,
                EdgeType.TICKET_INDICATES_FAILURE.value,
                EdgeType.TICKET_INDICATES_FAILURE.value,
                int(limit),
            ],
        )
    for r in rows:
        r["batch_ticket_count"] = int(r["batch_ticket_count"] or 0)
        r["global_ticket_count"] = int(r["global_ticket_count"] or 0)
    return rows


# ── 2. Technician efficacy ranking ───────────────────────────────────


def technician_efficacy(
    *, window_days: int = 365, limit: int = 50
) -> list[dict[str, Any]]:
    """Rank technicians by repair volume and outcome quality.

    Columns:
      - repair_count     total TECHNICIAN_PERFORMED edges
      - critical_repairs count of those edges on Critical tickets
      - parts_used       distinct parts those repairs consumed
      - tenure_months    (synthetic)
      - critical_share   critical_repairs / repair_count
    """
    sql = """
        WITH repairs AS (
            SELECT e.src_node_id AS technician_id,
                   e.dst_node_id AS repair_id,
                   e.ticket_id
            FROM kg_edges e
            WHERE e.edge_type = ?
        ),
        ticket_severity AS (
            SELECT n.id AS ticket_id,
                   n.attributes->>'severity' AS severity
            FROM kg_nodes n
            WHERE n.node_type = ?
        ),
        criticals AS (
            SELECT r.technician_id, COUNT(*) AS critical_count
            FROM repairs r
            JOIN ticket_severity ts ON ts.ticket_id = r.ticket_id
            WHERE ts.severity = 'Critical'
            GROUP BY r.technician_id
        ),
        parts AS (
            SELECT r.technician_id,
                   COUNT(DISTINCT pe.dst_node_id) AS parts_used
            FROM repairs r
            JOIN kg_edges pe
              ON pe.edge_type = ?
             AND pe.src_node_id = r.repair_id
             AND pe.ticket_id = r.ticket_id
            GROUP BY r.technician_id
        )
        SELECT
            tn.id                          AS technician_id,
            tn.display_name                AS name,
            tn.attributes->>'facility_id'  AS facility_id,
            tn.attributes->>'cert_level'   AS cert_level,
            CAST(tn.attributes->>'tenure_months' AS INTEGER) AS tenure_months,
            COUNT(DISTINCT r.ticket_id)    AS repair_count,
            COALESCE(c.critical_count, 0)  AS critical_repairs,
            COALESCE(p.parts_used, 0)      AS parts_used,
            CASE
                WHEN COUNT(DISTINCT r.ticket_id) = 0 THEN 0
                ELSE ROUND(
                    COALESCE(c.critical_count, 0) * 1.0
                    / COUNT(DISTINCT r.ticket_id), 3)
            END AS critical_share
        FROM repairs r
        JOIN kg_nodes tn
          ON tn.id = r.technician_id AND tn.node_type = ?
        LEFT JOIN criticals c ON c.technician_id = r.technician_id
        LEFT JOIN parts     p ON p.technician_id = r.technician_id
        GROUP BY tn.id, tn.display_name, tn.attributes,
                 c.critical_count, p.parts_used
        ORDER BY repair_count DESC, critical_share ASC
        LIMIT ?
    """
    with connection() as con:
        rows = _row_dicts(
            con,
            sql,
            [
                EdgeType.TECHNICIAN_PERFORMED.value,
                NodeType.TICKET.value,
                EdgeType.REPAIR_USED_PART.value,
                NodeType.TECHNICIAN.value,
                int(limit),
            ],
        )
    for r in rows:
        r["repair_count"] = int(r["repair_count"] or 0)
        r["critical_repairs"] = int(r["critical_repairs"] or 0)
        r["parts_used"] = int(r["parts_used"] or 0)
        r["tenure_months"] = (
            int(r["tenure_months"]) if r.get("tenure_months") is not None else None
        )
        r["critical_share"] = float(r["critical_share"] or 0)
    return rows


# ── 3. Supplier quality propagation ──────────────────────────────────


def supplier_quality(supplier_id: str, *, limit: int = 25) -> list[dict[str, Any]]:
    """Defect hot-spots attributable to a supplier (via parts they supply)."""
    sql = """
        WITH supplier_parts AS (
            SELECT e.src_node_id AS part_id
            FROM kg_edges e
            WHERE e.edge_type = ? AND e.dst_node_id = ?
        ),
        supplier_repairs AS (
            SELECT DISTINCT pe.src_node_id AS repair_id,
                            re.dst_node_id AS failure_mode_id,
                            re.ticket_id
            FROM kg_edges pe
            JOIN kg_edges re
              ON re.edge_type = ?
             AND re.src_node_id = pe.src_node_id
             AND re.ticket_id  = pe.ticket_id
            WHERE pe.edge_type = ?
              AND pe.dst_node_id IN (SELECT part_id FROM supplier_parts)
        ),
        per_failure AS (
            SELECT failure_mode_id,
                   COUNT(DISTINCT ticket_id) AS supplier_ticket_count
            FROM supplier_repairs
            GROUP BY failure_mode_id
        ),
        global_failure AS (
            SELECT e.dst_node_id AS failure_mode_id,
                   COUNT(DISTINCT e.ticket_id) AS global_ticket_count
            FROM kg_edges e
            WHERE e.edge_type = ?
              AND e.ticket_id IS NOT NULL
            GROUP BY e.dst_node_id
        )
        SELECT
            n.id            AS failure_mode_id,
            n.display_name  AS failure_mode,
            pf.supplier_ticket_count,
            COALESCE(gf.global_ticket_count, 0) AS global_ticket_count,
            CASE
                WHEN COALESCE(gf.global_ticket_count, 0) = 0 THEN NULL
                ELSE ROUND(pf.supplier_ticket_count * 1.0
                            / gf.global_ticket_count, 3)
            END AS supplier_share
        FROM per_failure pf
        JOIN kg_nodes n ON n.id = pf.failure_mode_id
        LEFT JOIN global_failure gf ON gf.failure_mode_id = pf.failure_mode_id
        ORDER BY pf.supplier_ticket_count DESC
        LIMIT ?
    """
    with connection() as con:
        rows = _row_dicts(
            con,
            sql,
            [
                EdgeType.PART_FROM_SUPPLIER.value,
                _supplier(supplier_id),
                EdgeType.REPAIR_RESOLVES_FAILURE.value,
                EdgeType.REPAIR_USED_PART.value,
                EdgeType.TICKET_INDICATES_FAILURE.value,
                int(limit),
            ],
        )
    for r in rows:
        r["supplier_ticket_count"] = int(r["supplier_ticket_count"] or 0)
        r["global_ticket_count"] = int(r["global_ticket_count"] or 0)
    return rows


# ── 4. Warranty fraud rings ──────────────────────────────────────────


def warranty_fraud_rings(*, limit: int = 25) -> list[dict[str, Any]]:
    """Top customers ranked by warranty-claim suspicion score.

    suspicion_score = 0.4*min(claims,10) + 0.2*model_count + 4*no_fault_share
    """
    sql = """
        WITH claims AS (
            SELECT e.src_node_id AS warranty_id,
                   e.dst_node_id AS ticket_id
            FROM kg_edges e
            WHERE e.edge_type = ?
        ),
        claim_root_causes AS (
            SELECT c.warranty_id, c.ticket_id, rc.dst_node_id AS root_cause_id
            FROM claims c
            JOIN kg_edges rc
              ON rc.edge_type = ? AND rc.src_node_id = c.ticket_id
        ),
        claim_customers AS (
            -- warranty -> ticket -> customer (via TICKET_FILED_BY)
            SELECT c.warranty_id, c.ticket_id, c.root_cause_id,
                   tc.dst_node_id AS customer_id
            FROM claim_root_causes c
            JOIN kg_edges tc
              ON tc.edge_type = ? AND tc.src_node_id = c.ticket_id
        ),
        customer_claims AS (
            SELECT customer_id,
                   COUNT(DISTINCT warranty_id) AS claim_count,
                   COUNT(DISTINCT root_cause_id) AS distinct_root_causes,
                   SUM(CASE WHEN root_cause_id = ? THEN 1 ELSE 0 END)
                       AS no_fault_count
            FROM claim_customers
            GROUP BY customer_id
        ),
        claim_models AS (
            -- per warranty, distinct models on its ticket, then aggregate
            -- to the customer (sum of distinct-models-per-claim)
            SELECT cc.customer_id, COUNT(*) AS model_count
            FROM (
                SELECT cc0.warranty_id, m.dst_node_id AS model_id
                FROM claim_customers cc0
                JOIN kg_edges m
                  ON m.edge_type = ? AND m.src_node_id = cc0.ticket_id
                GROUP BY cc0.warranty_id, m.dst_node_id
            ) per_claim
            JOIN claim_customers cc
              ON cc.warranty_id = per_claim.warranty_id
            GROUP BY cc.customer_id
        )
        SELECT
            cc.customer_id,
            n.display_name AS customer_name,
            cc.claim_count,
            cc.distinct_root_causes,
            COALESCE(cm.model_count, 0) AS model_count,
            cc.no_fault_count,
            CASE
                WHEN cc.claim_count = 0 THEN 0
                ELSE ROUND(cc.no_fault_count * 1.0 / cc.claim_count, 3)
            END AS no_fault_share,
            ROUND(
                (LEAST(cc.claim_count, 10) * 0.4) +
                (COALESCE(cm.model_count, 0) * 0.2) +
                (CASE WHEN cc.claim_count = 0 THEN 0
                      ELSE cc.no_fault_count * 1.0 / cc.claim_count END)
                    * 10 * 0.4,
                2
            ) AS suspicion_score
        FROM customer_claims cc
        JOIN kg_nodes n
          ON n.id = cc.customer_id AND n.node_type = ?
        LEFT JOIN claim_models cm ON cm.customer_id = cc.customer_id
        ORDER BY suspicion_score DESC, claim_count DESC
        LIMIT ?
    """
    with connection() as con:
        rows = _row_dicts(
            con,
            sql,
            [
                EdgeType.WARRANTY_FOR_TICKET.value,
                EdgeType.TICKET_CAUSED_BY.value,
                EdgeType.TICKET_FILED_BY.value,
                _ids(NodeType.ROOT_CAUSE.value, "RC-NO-ISSUE"),
                EdgeType.TICKET_ABOUT_MODEL.value,
                NodeType.CUSTOMER.value,
                int(limit),
            ],
        )
    for r in rows:
        r["claim_count"] = int(r["claim_count"] or 0)
        r["distinct_root_causes"] = int(r["distinct_root_causes"] or 0)
        r["model_count"] = int(r["model_count"] or 0)
        r["no_fault_count"] = int(r["no_fault_count"] or 0)
        r["suspicion_score"] = float(r["suspicion_score"] or 0)
        r["no_fault_share"] = float(r["no_fault_share"] or 0)
    return rows


# ── 5. Cross-customer failure prediction ─────────────────────────────


def cross_customer_prediction(
    product_sku: str,
    component: str,
    *,
    symptom_id: str | None = None,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Top (failure_mode → root_cause) chains seen for (model, component).

    Optionally filter to tickets that also exhibit `symptom_id`.
    """
    sql = """
        WITH model_tickets AS (
            SELECT DISTINCT e.src_node_id AS ticket_id
            FROM kg_edges e
            WHERE e.edge_type = ? AND e.dst_node_id = ?
        ),
        comp_tickets AS (
            SELECT DISTINCT e.src_node_id AS ticket_id
            FROM kg_edges e
            WHERE e.edge_type = ? AND e.dst_node_id = ?
        ),
        base_tickets AS (
            SELECT ticket_id FROM model_tickets
            INTERSECT
            SELECT ticket_id FROM comp_tickets
        ),
        symptom_set AS (
            SELECT DISTINCT src_node_id AS ticket_id
            FROM kg_edges
            WHERE edge_type = ? AND dst_node_id = ?
        ),
        symptom_filtered AS (
            SELECT ticket_id FROM base_tickets
            WHERE NOT ? OR ticket_id IN (SELECT ticket_id FROM symptom_set)
        ),
        failure_counts AS (
            SELECT e.dst_node_id AS failure_mode_id,
                   COUNT(DISTINCT e.ticket_id) AS ticket_count
            FROM kg_edges e
            WHERE e.edge_type = ?
              AND e.ticket_id IN (SELECT ticket_id FROM symptom_filtered)
            GROUP BY e.dst_node_id
        ),
        failure_cause AS (
            SELECT DISTINCT e.src_node_id AS failure_mode_id,
                            e.dst_node_id AS root_cause_id
            FROM kg_edges e
            WHERE e.edge_type = ?
              AND e.src_node_id IN (SELECT failure_mode_id FROM failure_counts)
        ),
        cause_counts AS (
            SELECT e.dst_node_id AS root_cause_id,
                   COUNT(DISTINCT e.ticket_id) AS ticket_count
            FROM kg_edges e
            JOIN failure_cause fc ON fc.root_cause_id = e.dst_node_id
            WHERE e.edge_type = ?
              AND e.ticket_id IN (SELECT ticket_id FROM symptom_filtered)
            GROUP BY e.dst_node_id
        )
        SELECT
            fn.id           AS failure_mode_id,
            fn.display_name AS failure_mode,
            fc.ticket_count AS failure_ticket_count,
            cn.id           AS root_cause_id,
            cn.display_name AS root_cause,
            cc.ticket_count AS cause_ticket_count
        FROM failure_counts fc
        JOIN kg_nodes fn ON fn.id = fc.failure_mode_id
        LEFT JOIN failure_cause fcm ON fcm.failure_mode_id = fc.failure_mode_id
        LEFT JOIN cause_counts cc ON cc.root_cause_id = fcm.root_cause_id
        LEFT JOIN kg_nodes cn ON cn.id = cc.root_cause_id
        ORDER BY fc.ticket_count DESC, cc.ticket_count DESC NULLS LAST
        LIMIT ?
    """
    has_symptom = symptom_id is not None
    sym_param = _symptom(symptom_id) if has_symptom else ""
    with connection() as con:
        rows = _row_dicts(
            con,
            sql,
            [
                EdgeType.TICKET_ABOUT_MODEL.value,
                _model(product_sku),
                EdgeType.TICKET_ABOUT_COMPONENT.value,
                _component(component),
                EdgeType.TICKET_EXHIBITS_SYMPTOM.value,
                sym_param,
                has_symptom,
                EdgeType.TICKET_INDICATES_FAILURE.value,
                EdgeType.FAILURE_CAUSED_BY.value,
                EdgeType.TICKET_CAUSED_BY.value,
                int(limit),
            ],
        )
    for r in rows:
        r["failure_ticket_count"] = int(r["failure_ticket_count"] or 0)
        r["cause_ticket_count"] = int(r["cause_ticket_count"] or 0)
    return rows
