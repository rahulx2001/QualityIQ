"""Severity scorer factory + impls.

Public:
    get_severity_scorer() -> SeverityScorer
"""

from src.ml_runtime.severity.rule_based import RuleBasedSeverityScorer

__all__ = ["RuleBasedSeverityScorer"]
