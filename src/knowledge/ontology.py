"""Knowledge Graph — typed ontology.

Single source of truth for node types and edge types in the graph.
Every extractor, query, and API schema in this package references
these enums so the rest of the system stays in lock-step.

Storage note: the graph is materialised in DuckDB (data/pipeline.db)
using a generic `kg_nodes` / `kg_edges` schema. Swapping the backend
to Postgres + pgvector should be a one-file change — only
`graph.py` touches the DB.
"""

from __future__ import annotations

from enum import Enum

# ── Node types (15, per TASK 5) ───────────────────────────────────────


class NodeType(str, Enum):
    MACHINE = "Machine"  # a specific serial-numbered unit
    MODEL = "Model"  # product_sku / product_name
    COMPONENT = "Component"  # PCB, Compressor, Motor, …
    BATCH = "Batch"  # lot, derived from purchase_date
    SUPPLIER = "Supplier"  # where parts come from
    FAILURE_MODE = "FailureMode"
    SYMPTOM = "Symptom"
    ROOT_CAUSE = "RootCause"
    REPAIR = "Repair"
    PART = "Part"
    TECHNICIAN = "Technician"
    CUSTOMER = "Customer"
    TICKET = "Ticket"
    WARRANTY_CLAIM = "WarrantyClaim"
    FACILITY = "Facility"


# ── Edge types — the causal spine of the graph ────────────────────────
#   The names match the spec's key edges verbatim so the dashboard
#   can use them as-is.


class EdgeType(str, Enum):
    # ownership / membership
    MACHINE_OF_MODEL = "MACHINE_OF_MODEL"  # Machine → Model
    MACHINE_OF_BATCH = "MACHINE_OF_BATCH"  # Machine → Batch
    BATCH_OF_MODEL = "BATCH_OF_MODEL"  # Batch → Model
    BATCH_FROM_SUPPLIER = "BATCH_FROM_SUPPLIER"  # Batch → Supplier
    PART_FROM_SUPPLIER = "PART_FROM_SUPPLIER"  # Part → Supplier
    PART_FOR_COMPONENT = "PART_FOR_COMPONENT"  # Part → Component
    TECHNICIAN_AT_FACILITY = "TECHNICIAN_AT_FACILITY"  # Technician → Facility
    TICKET_FILED_BY = "TICKET_FILED_BY"  # Ticket → Customer
    TICKET_AT_FACILITY = "TICKET_AT_FACILITY"  # Ticket → Facility
    TICKET_ABOUT_MACHINE = "TICKET_ABOUT_MACHINE"  # Ticket → Machine
    TICKET_ABOUT_MODEL = "TICKET_ABOUT_MODEL"  # Ticket → Model (denormalised)
    TICKET_ABOUT_COMPONENT = "TICKET_ABOUT_COMPONENT"  # Ticket → Component
    WARRANTY_FOR_TICKET = "WARRANTY_FOR_TICKET"  # WarrantyClaim → Ticket
    WARRANTY_ABOUT_MODEL = "WARRANTY_ABOUT_MODEL"  # WarrantyClaim → Model

    # symptom → cause (the core causal chain)
    TICKET_EXHIBITS_SYMPTOM = "TICKET_EXHIBITS_SYMPTOM"  # Ticket → Symptom
    SYMPTOM_INDICATES_FAILURE = "SYMPTOM_INDICATES_FAILURE"  # Symptom → FailureMode
    TICKET_INDICATES_FAILURE = "TICKET_INDICATES_FAILURE"  # Ticket → FailureMode
    FAILURE_CAUSED_BY = "FAILURE_CAUSED_BY"  # FailureMode → RootCause
    TICKET_CAUSED_BY = "TICKET_CAUSED_BY"  # Ticket → RootCause
    ROOT_CAUSE_TRACED_TO_BATCH = "ROOT_CAUSE_TRACED_TO_BATCH"  # RootCause → Batch
    ROOT_CAUSE_TRACED_TO_SUPPLIER = (
        "ROOT_CAUSE_TRACED_TO_SUPPLIER"  # RootCause → Supplier
    )

    # repair / outcome (closes the loop — this is what makes the graph a moat)
    REPAIR_RESOLVES_FAILURE = "REPAIR_RESOLVES_FAILURE"  # Repair → FailureMode
    REPAIR_USED_PART = "REPAIR_USED_PART"  # Repair → Part
    TECHNICIAN_PERFORMED = "TECHNICIAN_PERFORMED"  # Technician → Repair
    REPAIR_OF_TICKET = "REPAIR_OF_TICKET"  # Repair → Ticket
    REPAIR_AT_FACILITY = "REPAIR_AT_FACILITY"  # Repair → Facility


# ── Some derived labels for the dashboard ─────────────────────────────


NODE_TYPE_LABELS: dict[NodeType, str] = {
    NodeType.MACHINE: "Machine",
    NodeType.MODEL: "Model",
    NodeType.COMPONENT: "Component",
    NodeType.BATCH: "Batch / Lot",
    NodeType.SUPPLIER: "Supplier",
    NodeType.FAILURE_MODE: "Failure Mode",
    NodeType.SYMPTOM: "Symptom",
    NodeType.ROOT_CAUSE: "Root Cause",
    NodeType.REPAIR: "Repair",
    NodeType.PART: "Part",
    NodeType.TECHNICIAN: "Technician",
    NodeType.CUSTOMER: "Customer",
    NodeType.TICKET: "Ticket",
    NodeType.WARRANTY_CLAIM: "Warranty Claim",
    NodeType.FACILITY: "Facility",
}
