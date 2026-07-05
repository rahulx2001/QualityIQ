"""Agent mesh — the 8 named agents of the Industrial Intelligence OS.

This package implements the agents one by one. Every agent shares the
graph as memory, the ledger as audit, and the autonomy tier framework
for trust calibration. Per the architecture (Task 4), the priority
order is:

    1. Support       (closes Month-1 demo)
    2. RCA           (the demo-closer)
    3. Quality       (same-batch alert)
    4. Technician Copilot (Month 2)
    5. Warranty      (Month 2)
    6-8. Inventory, Scheduler, Executive (post Month 3)
"""

from src.agents.base import (
    ADVISORY,
    APPROVE_FIRST,
    AUTONOMOUS,
    TIERS,
    Agent,
    AgentContext,
    Decision,
    PersonnelFile,
    decide_and_emit,
    record_outcome_for,
)


# Concrete agents — imported lazily so the package is import-cheap.
def support_agent():
    from src.agents.support import SupportAgent

    return SupportAgent()


def rca_agent():
    from src.agents.rca import RCAAgent

    return RCAAgent()


def quality_agent():
    from src.agents.quality import QualityAgent

    return QualityAgent()


def all_agents() -> list[Agent]:
    return [support_agent(), rca_agent(), quality_agent()]


REGISTRY: dict[str, PersonnelFile] = {
    "support": support_agent().personnel,
    "rca": rca_agent().personnel,
    "quality": quality_agent().personnel,
}


__all__ = [
    "ADVISORY",
    "APPROVE_FIRST",
    "AUTONOMOUS",
    "TIERS",
    "Agent",
    "AgentContext",
    "Decision",
    "PersonnelFile",
    "decide_and_emit",
    "record_outcome_for",
    "REGISTRY",
    "support_agent",
    "rca_agent",
    "quality_agent",
    "all_agents",
]
