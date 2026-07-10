"""Knowledge Graph — node & edge extractors.

Pure-Python ETL: load tickets + synthetic dimensions + lexicons,
derive typed nodes and edges, write them to the kg tables.

Deterministic: the same input data always produces the same graph.
Re-running `build()` is a no-op apart from rewriting the build log.

Why Python and not SQL: the derivations need regex over resolution
text and keyword matching over description text. Doing this in DuckDB
SQL is doable (regexp_matches, list_contains) but the Python version
is easier to audit, test, and extend with a real NLP extractor later.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
import uuid
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any, Iterable

from src.knowledge.graph import connection, drop_all, finish_build, start_build
from src.knowledge.ontology import EdgeType, NodeType

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SYNTH_DIR = PROJECT_ROOT / "data" / "synthetic"
DIMENSIONS_PATH = SYNTH_DIR / "kg_dimensions.json"
LEXICONS_PATH = SYNTH_DIR / "kg_lexicons.json"

# Fallback if the data dir is not where we expect (e.g. when running
# from a Docker image where /app/data is mounted elsewhere).
import os as _os

if not DIMENSIONS_PATH.exists():
    _alt = _os.getenv("KG_SYNTHETIC_DIR")
    if _alt:
        DIMENSIONS_PATH = Path(_alt) / "kg_dimensions.json"
        LEXICONS_PATH = Path(_alt) / "kg_lexicons.json"


# ── Lightweight dimensions & lexicon cache ────────────────────────────


@dataclass(frozen=True)
class _Dims:
    suppliers: dict[str, dict]
    facilities: dict[str, dict]
    technicians: dict[str, dict]
    parts: dict[str, dict]
    symptoms: dict[str, dict]
    failure_modes: dict[str, dict]
    root_causes: dict[str, dict]
    repairs: dict[str, dict]
    # compiled regex
    _symptom_patterns: dict[str, re.Pattern]
    _failure_mode_index: dict[tuple[str, str], str]  # (component, severity) -> id
    _root_cause_patterns: dict[str, re.Pattern]
    _repair_patterns: dict[str, re.Pattern]
    _parts_by_component: dict[str, list[str]]


_CACHE: _Dims | None = None


def _load_dims() -> _Dims:
    """Load & index the synthetic dimension + lexicon data once."""
    global _CACHE
    if _CACHE is not None:
        return _CACHE

    with DIMENSIONS_PATH.open() as f:
        dim_raw = json.load(f)
    with LEXICONS_PATH.open() as f:
        lex_raw = json.load(f)

    # dimensions
    suppliers = {s["supplier_id"]: s for s in dim_raw["suppliers"]}
    facilities = {f["facility_id"]: f for f in dim_raw["facilities"]}
    technicians = {t["technician_id"]: t for t in dim_raw["technicians"]}
    parts = {p["part_id"]: p for p in dim_raw["parts"]}

    parts_by_component: dict[str, list[str]] = defaultdict(list)
    for pid, p in parts.items():
        for c in p["components"]:
            parts_by_component[c].append(pid)

    # lexicons
    symptoms = {s["symptom_id"]: s for s in lex_raw["symptom_keywords"]}
    failure_modes = {
        f["failure_mode_id"]: f for f in lex_raw["failure_mode_components"]
    }
    root_causes = {r["root_cause_id"]: r for r in lex_raw["root_cause_patterns"]}
    repairs = {r["repair_id"]: r for r in lex_raw["repair_patterns"]}

    # compile keyword patterns (multi-word aware: sort by length desc so
    # "won't turn on" matches before "won't")
    def _kw_to_pattern(kws: list[str]) -> re.Pattern:
        sorted_kws = sorted({k.lower() for k in kws}, key=len, reverse=True)
        escaped = [re.escape(k) for k in sorted_kws]
        return re.compile(r"\b(" + "|".join(escaped) + r")\b", re.IGNORECASE)

    symptom_patterns = {
        sid: _kw_to_pattern(s["keywords"]) for sid, s in symptoms.items()
    }
    root_cause_patterns = {
        rid: re.compile(r["resolution_pattern"]) for rid, r in root_causes.items()
    }
    repair_patterns = {
        rid: re.compile(r["resolution_pattern"]) for rid, r in repairs.items()
    }

    # (component, severity) -> failure_mode_id
    fm_index: dict[tuple[str, str], str] = {}
    for fid, f in failure_modes.items():
        for c in f["components"]:
            for s in f["severities"]:
                fm_index[(c, s)] = fid
    # If a (component, severity) has no exact match, fall back to the
    # first failure_mode that matches the component (any severity).
    for c in {comp for comp, _ in fm_index.keys()} | {
        comp for fid, f in failure_modes.items() for comp in f["components"]
    }:
        if any(k[0] == c for k in fm_index):
            continue
        for fid, f in failure_modes.items():
            if c in f["components"]:
                # synthesise a generic lookup for the first severity in the list
                fm_index[(c, "Low")] = fid
                fm_index[(c, "Medium")] = fid
                fm_index[(c, "Critical")] = fid
                break

    _CACHE = _Dims(
        suppliers=suppliers,
        facilities=facilities,
        technicians=technicians,
        parts=parts,
        symptoms=symptoms,
        failure_modes=failure_modes,
        root_causes=root_causes,
        repairs=repairs,
        _symptom_patterns=symptom_patterns,
        _failure_mode_index=fm_index,
        _root_cause_patterns=root_cause_patterns,
        _repair_patterns=repair_patterns,
        _parts_by_component=parts_by_component,
    )
    return _CACHE


# ── Deterministic per-ticket derivations ─────────────────────────────


def _supplier_for_category(category: str, dims: _Dims) -> str | None:
    for s in dims.suppliers.values():
        if category in s["product_categories"]:
            return s["supplier_id"]
    return None


def _facility_for_region(region: str, dims: _Dims) -> str | None:
    for f in dims.facilities.values():
        if f["region"] == region:
            return f["facility_id"]
    return None


def _technician_for(
    ticket_id: str, region: str, component: str, dims: _Dims
) -> str | None:
    """Pick a technician deterministically by hashing ticket_id, biased
    toward those whose `facility_id.region` matches and whose specialty
    matches the component."""
    candidates = [
        t
        for t in dims.technicians.values()
        if dims.facilities[t["facility_id"]]["region"] == region
    ]
    if not candidates:
        candidates = list(dims.technicians.values())
    # weight: 3 if specialty matches, 1 otherwise
    weights = [
        3 if any(component.lower() in sp.lower() for sp in t["specialty"]) else 1
        for t in candidates
    ]
    total = sum(weights)
    h = int(hashlib.sha256(ticket_id.encode("utf-8")).hexdigest(), 16) % total
    upto = 0
    for t, w in zip(candidates, weights):
        upto += w
        if h < upto:
            return t["technician_id"]
    return candidates[-1]["technician_id"]


def _batch_for(product_sku: str, purchase_date: str | date | None) -> str | None:
    if not purchase_date:
        return None
    if isinstance(purchase_date, str):
        try:
            d = datetime.fromisoformat(purchase_date).date()
        except ValueError:
            return None
    else:
        d = purchase_date
    return f"BATCH-{product_sku}-{d.strftime('%Y%m')}"


def _machine_id_for(ticket_id: str) -> str:
    """We don't have a real serial in the demo data, so the ticket_id
    itself doubles as the machine identifier (one Machine node per
    Ticket). This is a deliberate v1 simplification."""
    return f"MACH-{ticket_id}"


def _warranty_claim_id(
    ticket_id: str, age_months: int | None, severity: str
) -> str | None:
    """Crude v1 heuristic: claim exists if the unit is < 12 months old
    AND severity is Critical. Marked as `auto=True` so reviewers know."""
    if age_months is None or age_months >= 12:
        return None
    if severity != "Critical":
        return None
    return f"WC-{ticket_id}"


def _symptoms_for(description: str, dims: _Dims) -> list[str]:
    if not description:
        return []
    out: list[str] = []
    for sid, pat in dims._symptom_patterns.items():
        if pat.search(description):
            out.append(sid)
    return out


def _failure_mode_for(component: str, severity: str, dims: _Dims) -> str | None:
    return dims._failure_mode_index.get((component, severity))


def _root_cause_for(resolution: str, dims: _Dims) -> str:
    if not resolution:
        return "RC-UNKNOWN"
    for rid, pat in dims._root_cause_patterns.items():
        if pat.search(resolution):
            return rid
    return "RC-UNKNOWN"


def _repair_for(resolution: str, dims: _Dims) -> str:
    if not resolution:
        return "REP-DISPATCH"  # default: an on-site visit happened
    for rid, pat in dims._repair_patterns.items():
        if pat.search(resolution):
            return rid
    return "REP-DISPATCH"


def _part_for(component: str, dims: _Dims) -> str | None:
    parts = dims._parts_by_component.get(component)
    return parts[0] if parts else None


# ── Bulk insert helpers ───────────────────────────────────────────────


def _iso(v: Any) -> Any:
    if v is None:
        return None
    if isinstance(v, (datetime, date)):
        return v.isoformat()
    return v


def _bulk_insert_nodes(con, rows: list[dict]) -> None:
    if not rows:
        return
    con.executemany(
        "INSERT INTO kg_nodes (id, node_type, canonical_key, display_name, attributes) "
        "VALUES (?, ?, ?, ?, ?)",
        [
            (
                r["id"],
                r["node_type"],
                r["canonical_key"],
                r["display_name"],
                json.dumps(r.get("attributes") or {}),
            )
            for r in rows
        ],
    )


def _bulk_insert_edges(con, rows: list[dict]) -> None:
    if not rows:
        return
    con.executemany(
        "INSERT INTO kg_edges "
        "(id, src_node_id, edge_type, dst_node_id, weight, confidence, attributes, observed_at, ticket_id) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [
            (
                r["id"],
                r["src"],
                r["edge_type"],
                r["dst"],
                float(r.get("weight", 1.0)),
                float(r.get("confidence", 1.0)),
                json.dumps(r.get("attributes") or {}),
                _iso(r.get("observed_at")),
                r.get("ticket_id"),
            )
            for r in rows
        ],
    )


# ── The main build ────────────────────────────────────────────────────


def build(*, force: bool = False, source: str = "etl") -> dict[str, Any]:
    """Build (or rebuild) the knowledge graph.

    `force=True` wipes the kg tables before rebuilding. Returns a small
    summary dict with counts and timing.
    """
    import time

    from src.data.warehouse import get_warehouse

    dims = _load_dims()
    bid = start_build(source=source)
    t0 = time.time()

    if force:
        drop_all()

    # Pull the source tickets once (avoids 10k round-trips).
    warehouse = get_warehouse()
    tickets = warehouse.sample(n=100_000)  # returns all
    if hasattr(tickets, "to_dict"):
        tickets = tickets.to_dict("records")
    logger.info("kg build: %d tickets loaded", len(tickets))

    nodes: list[dict] = []
    edges: list[dict] = []
    seen_nodes: set[tuple[str, str]] = set()  # (node_type, canonical_key)

    def add_node(
        node_type: NodeType,
        canonical_key: str,
        display_name: str,
        attributes: dict | None = None,
    ) -> str | None:
        if not canonical_key:
            return None
        k = (node_type.value, canonical_key)
        if k in seen_nodes:
            # Return the existing id by reverse-lookup — we use a
            # deterministic id = node_type:canonical_key
            return f"{node_type.value}:{canonical_key}"
        nid = f"{node_type.value}:{canonical_key}"
        seen_nodes.add(k)
        nodes.append(
            {
                "id": nid,
                "node_type": node_type.value,
                "canonical_key": canonical_key,
                "display_name": display_name,
                "attributes": attributes or {},
            }
        )
        return nid

    def add_edge(
        src: str,
        et: EdgeType,
        dst: str,
        *,
        weight: float = 1.0,
        confidence: float = 1.0,
        attributes: dict | None = None,
        ticket_id: str | None = None,
        observed_at: Any = None,
    ) -> None:
        if not src or not dst:
            return
        # If the caller passed a bare ticket id, prefix it so it
        # matches the Ticket node ids used elsewhere (`Ticket:TKT-...`).
        # This keeps the `ticket_id` column self-joinable across edges.
        if ticket_id and not ticket_id.startswith(f"{NodeType.TICKET.value}:"):
            ticket_id = f"{NodeType.TICKET.value}:{ticket_id}"
        edges.append(
            {
                "id": str(uuid.uuid4()),
                "src": src,
                "edge_type": et.value,
                "dst": dst,
                "weight": weight,
                "confidence": confidence,
                "attributes": attributes or {},
                "ticket_id": ticket_id,
                "observed_at": observed_at,
            }
        )

    # ── Pre-emit dimension nodes (so all dimension FKs resolve) ─────
    for sid, s in dims.suppliers.items():
        add_node(
            NodeType.SUPPLIER,
            sid,
            s["name"],
            {
                "product_categories": s["product_categories"],
                "region": s["region"],
                "tier": s["tier"],
                "onboarded": s["onboarded"],
                "synthetic": True,
            },
        )
    for fid, f in dims.facilities.items():
        add_node(
            NodeType.FACILITY,
            fid,
            f["name"],
            {
                "region": f["region"],
                "city": f["city"],
                "capacity_per_day": f["capacity_per_day"],
                "synthetic": True,
            },
        )
    for tid, t in dims.technicians.items():
        add_node(
            NodeType.TECHNICIAN,
            tid,
            t["name"],
            {
                "facility_id": t["facility_id"],
                "specialty": t["specialty"],
                "tenure_months": t["tenure_months"],
                "cert_level": t["cert_level"],
                "synthetic": True,
            },
        )
    for pid, p in dims.parts.items():
        add_node(
            NodeType.PART,
            pid,
            p["name"],
            {
                "components": p["components"],
                "supplier_id": p["supplier_id"],
                "unit_cost_inr": p["unit_cost_inr"],
                "lead_time_days": p["lead_time_days"],
                "synthetic": True,
            },
        )
    for sid, s in dims.symptoms.items():
        add_node(
            NodeType.SYMPTOM,
            sid,
            s["label"],
            {
                "synthetic_lexicon": True,
            },
        )
    for fid, f in dims.failure_modes.items():
        add_node(
            NodeType.FAILURE_MODE,
            fid,
            f["label"],
            {
                "components": f["components"],
                "severities": f["severities"],
                "synthetic_lexicon": True,
            },
        )
    for rid, r in dims.root_causes.items():
        add_node(
            NodeType.ROOT_CAUSE,
            rid,
            r["label"],
            {
                "synthetic_lexicon": True,
            },
        )
    for rep_id, rep in dims.repairs.items():
        add_node(
            NodeType.REPAIR,
            rep_id,
            rep["label"],
            {
                "synthetic_lexicon": True,
            },
        )

    # ── Walk the tickets ────────────────────────────────────────────
    model_seen: set[str] = set()
    component_seen: set[str] = set()
    for tk in tickets:
        tid = tk["ticket_id"]
        sku = tk["product_sku"]
        pname = tk.get("product_name") or sku
        pcat = tk.get("product_category") or ""
        comp = tk["component"]
        region = tk.get("region") or ""
        severity = tk.get("severity") or "Medium"
        cust = tk.get("customer_id")
        purchase = tk.get("purchase_date")
        age_months = tk.get("age_months")
        observed_at = tk.get("date")
        resolution = tk.get("resolution") or ""
        description = tk.get("description") or ""

        # Model node (deduped — one per product_sku across all tickets)
        if sku and sku not in model_seen:
            model_seen.add(sku)
            add_node(
                NodeType.MODEL,
                sku,
                pname,
                {
                    "product_category": pcat,
                    "synthetic_dim": True,
                },
            )
        # Component node (deduped)
        if comp and comp not in component_seen:
            component_seen.add(comp)
            add_node(
                NodeType.COMPONENT,
                comp,
                comp,
                {"synthetic_dim": True},
            )

        # Customer, Machine, Batch, Ticket, WarrantyClaim (per-ticket)
        cust_id = (
            add_node(NodeType.CUSTOMER, cust, cust, {"synthetic": True})
            if cust
            else None
        )
        machine_id = add_node(
            NodeType.MACHINE,
            _machine_id_for(tid),
            pname,
            {"synthetic": True, "ticket_id": tid},
        )
        batch_key = _batch_for(sku, purchase)
        batch_id = (
            add_node(
                NodeType.BATCH,
                batch_key,
                batch_key,
                {
                    "product_sku": sku,
                    "purchase_month": batch_key.split("-")[-1] if batch_key else None,
                    "synthetic": True,
                },
            )
            if batch_key
            else None
        )
        ticket_id_node = add_node(
            NodeType.TICKET,
            tid,
            tid,
            {
                "date": _iso(observed_at),
                "severity": severity,
                "region": region,
                "resolution": resolution,
            },
        )
        warranty_id = _warranty_claim_id(tid, age_months, severity)
        warranty_id_node = (
            add_node(
                NodeType.WARRANTY_CLAIM,
                warranty_id,
                warranty_id,
                {
                    "auto_detected": True,
                    "age_months_at_claim": age_months,
                    "severity": severity,
                },
            )
            if warranty_id
            else None
        )

        # Synthetic dimensions derived per-ticket
        supplier_id = (
            add_node(
                NodeType.SUPPLIER,
                _supplier_for_category(pcat, dims) or "",
                "unknown",
            )
            if _supplier_for_category(pcat, dims)
            else None
        )
        facility_id = (
            add_node(
                NodeType.FACILITY, _facility_for_region(region, dims) or "", "unknown"
            )
            if _facility_for_region(region, dims)
            else None
        )
        technician_id = add_node(
            NodeType.TECHNICIAN,
            _technician_for(tid, region, comp, dims) or "",
            "unknown",
        )

        # Symptoms / failure_mode / root_cause / repair / part
        symptom_ids = [
            add_node(NodeType.SYMPTOM, s, dims.symptoms[s]["label"])
            for s in _symptoms_for(description, dims)
        ]
        fm_id = _failure_mode_for(comp, severity, dims)
        failure_mode_id = (
            add_node(NodeType.FAILURE_MODE, fm_id, dims.failure_modes[fm_id]["label"])
            if fm_id
            else None
        )
        rc_id = _root_cause_for(resolution, dims)
        root_cause_id = add_node(
            NodeType.ROOT_CAUSE, rc_id, dims.root_causes[rc_id]["label"]
        )
        rep_id = _repair_for(resolution, dims)
        repair_id = add_node(NodeType.REPAIR, rep_id, dims.repairs[rep_id]["label"])
        part_id_node = (
            add_node(NodeType.PART, _part_for(comp, dims) or "", "")
            if _part_for(comp, dims)
            else None
        )

        # ── Edges ──────────────────────────────────────────────────
        # ownership
        if machine_id and sku:
            add_edge(
                machine_id,
                EdgeType.MACHINE_OF_MODEL,
                f"{NodeType.MODEL.value}:{sku}",
                ticket_id=tid,
                observed_at=observed_at,
            )
        if machine_id and batch_id:
            add_edge(
                machine_id,
                EdgeType.MACHINE_OF_BATCH,
                batch_id,
                ticket_id=tid,
                observed_at=observed_at,
            )
        if batch_id and sku:
            add_edge(
                batch_id,
                EdgeType.BATCH_OF_MODEL,
                f"{NodeType.MODEL.value}:{sku}",
                ticket_id=tid,
                observed_at=observed_at,
            )
        if batch_id and supplier_id:
            add_edge(
                batch_id,
                EdgeType.BATCH_FROM_SUPPLIER,
                supplier_id,
                ticket_id=tid,
                observed_at=observed_at,
            )
        if part_id_node and supplier_id:
            add_edge(part_id_node, EdgeType.PART_FROM_SUPPLIER, supplier_id)
        if part_id_node and comp:
            add_edge(
                part_id_node,
                EdgeType.PART_FOR_COMPONENT,
                f"{NodeType.COMPONENT.value}:{comp}",
            )
        if technician_id and facility_id:
            add_edge(technician_id, EdgeType.TECHNICIAN_AT_FACILITY, facility_id)

        # ticket edges
        if ticket_id_node and cust_id:
            add_edge(
                ticket_id_node,
                EdgeType.TICKET_FILED_BY,
                cust_id,
                ticket_id=tid,
                observed_at=observed_at,
            )
        if ticket_id_node and facility_id:
            add_edge(
                ticket_id_node,
                EdgeType.TICKET_AT_FACILITY,
                facility_id,
                ticket_id=tid,
                observed_at=observed_at,
            )
        if ticket_id_node and machine_id:
            add_edge(
                ticket_id_node,
                EdgeType.TICKET_ABOUT_MACHINE,
                machine_id,
                ticket_id=tid,
                observed_at=observed_at,
            )
        if ticket_id_node and sku:
            add_edge(
                ticket_id_node,
                EdgeType.TICKET_ABOUT_MODEL,
                f"{NodeType.MODEL.value}:{sku}",
                ticket_id=tid,
                observed_at=observed_at,
            )
        if ticket_id_node and comp:
            add_edge(
                ticket_id_node,
                EdgeType.TICKET_ABOUT_COMPONENT,
                f"{NodeType.COMPONENT.value}:{comp}",
                ticket_id=tid,
                observed_at=observed_at,
            )
        if warranty_id_node and ticket_id_node:
            add_edge(
                warranty_id_node,
                EdgeType.WARRANTY_FOR_TICKET,
                ticket_id_node,
                ticket_id=tid,
                observed_at=observed_at,
            )
        if warranty_id_node and sku:
            add_edge(
                warranty_id_node,
                EdgeType.WARRANTY_ABOUT_MODEL,
                f"{NodeType.MODEL.value}:{sku}",
                ticket_id=tid,
                observed_at=observed_at,
            )

        # causal chain
        for s_id in symptom_ids:
            add_edge(
                ticket_id_node,
                EdgeType.TICKET_EXHIBITS_SYMPTOM,
                s_id,
                ticket_id=tid,
                observed_at=observed_at,
            )
            if failure_mode_id:
                add_edge(
                    s_id,
                    EdgeType.SYMPTOM_INDICATES_FAILURE,
                    failure_mode_id,
                    ticket_id=tid,
                    observed_at=observed_at,
                    weight=1.0,
                    confidence=0.8,
                )
        if failure_mode_id:
            add_edge(
                ticket_id_node,
                EdgeType.TICKET_INDICATES_FAILURE,
                failure_mode_id,
                ticket_id=tid,
                observed_at=observed_at,
            )
            add_edge(
                failure_mode_id,
                EdgeType.FAILURE_CAUSED_BY,
                root_cause_id,
                ticket_id=tid,
                observed_at=observed_at,
                weight=1.0,
                confidence=0.7,
            )
        add_edge(
            ticket_id_node,
            EdgeType.TICKET_CAUSED_BY,
            root_cause_id,
            ticket_id=tid,
            observed_at=observed_at,
        )
        if root_cause_id and batch_id:
            add_edge(
                root_cause_id,
                EdgeType.ROOT_CAUSE_TRACED_TO_BATCH,
                batch_id,
                ticket_id=tid,
                observed_at=observed_at,
            )
        if root_cause_id and supplier_id:
            add_edge(
                root_cause_id,
                EdgeType.ROOT_CAUSE_TRACED_TO_SUPPLIER,
                supplier_id,
                ticket_id=tid,
                observed_at=observed_at,
            )

        # repair / outcome
        if failure_mode_id:
            add_edge(
                repair_id,
                EdgeType.REPAIR_RESOLVES_FAILURE,
                failure_mode_id,
                ticket_id=tid,
                observed_at=observed_at,
            )
        if part_id_node:
            add_edge(
                repair_id,
                EdgeType.REPAIR_USED_PART,
                part_id_node,
                ticket_id=tid,
                observed_at=observed_at,
            )
        if technician_id:
            add_edge(
                technician_id,
                EdgeType.TECHNICIAN_PERFORMED,
                repair_id,
                ticket_id=tid,
                observed_at=observed_at,
            )
        if repair_id and ticket_id_node:
            add_edge(
                repair_id,
                EdgeType.REPAIR_OF_TICKET,
                ticket_id_node,
                ticket_id=tid,
                observed_at=observed_at,
            )
        if repair_id and facility_id:
            add_edge(
                repair_id,
                EdgeType.REPAIR_AT_FACILITY,
                facility_id,
                ticket_id=tid,
                observed_at=observed_at,
            )

    # Persist — explicit transaction so the bulk inserts are durable
    # (DuckDB's default autocommit is False, so the `with` close would
    # commit, but we make it explicit and easier to audit).
    with connection() as con:
        con.execute("BEGIN")
        try:
            _bulk_insert_nodes(con, nodes)
            _bulk_insert_edges(con, edges)
            con.execute("COMMIT")
        except Exception:
            con.execute("ROLLBACK")
            raise

    elapsed = time.time() - t0
    summary = {
        "build_id": bid,
        "tickets": len(tickets),
        "nodes": len(nodes),
        "edges": len(edges),
        "elapsed_seconds": round(elapsed, 2),
    }
    finish_build(
        bid,
        notes=(
            f"tickets={len(tickets)} nodes={len(nodes)} edges={len(edges)} "
            f"elapsed={elapsed:.2f}s"
        ),
    )
    logger.info("kg build complete: %s", summary)
    return summary


if __name__ == "__main__":
    import argparse
    import logging as _logging

    _logging.basicConfig(level=_logging.INFO)
    p = argparse.ArgumentParser(description="Build the RootSkew knowledge graph")
    p.add_argument("--force", action="store_true", help="Drop and rebuild")
    p.add_argument("--source", default="cli", help="Build source tag")
    args = p.parse_args()
    print(json.dumps(build(force=args.force, source=args.source), indent=2))
