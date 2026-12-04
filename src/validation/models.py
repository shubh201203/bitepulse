"""Data models for BitePulse Data Quality & Integrity Validation Framework."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List


class CheckStatus(str, Enum):
    PASS = "PASS"
    WARN = "WARN"
    FAIL = "FAIL"


class CheckSeverity(str, Enum):
    HARD = "HARD"
    WARNING = "WARNING"


class CheckCategory(str, Enum):
    STRUCTURAL = "structural"
    TEMPORAL = "temporal"
    FINANCIAL = "financial"
    PRODUCT_ANALYTICS = "product_analytics"


@dataclass
class CheckResult:
    """Individual data quality rule execution outcome."""
    check_id: str
    check_name: str
    category: str
    table: str
    status: str
    severity: str
    records_checked: int = 0
    failure_count: int = 0
    details: List[str] = field(default_factory=list)
    runtime_seconds: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "check_id": self.check_id,
            "check_name": self.check_name,
            "category": self.category,
            "table": self.table,
            "status": self.status,
            "severity": self.severity,
            "records_checked": self.records_checked,
            "failure_count": self.failure_count,
            "details": self.details[:10],
            "runtime_seconds": round(self.runtime_seconds, 4),
        }


@dataclass
class QualityReport:
    """Consolidated report across all executed data quality checks."""
    layer: str
    timestamp: str
    data_dir: str
    total_checks: int
    passed_checks: int
    warning_checks: int
    failed_checks: int
    duration_seconds: float
    checks: List[CheckResult] = field(default_factory=list)
    metrics: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "layer": self.layer,
            "timestamp": self.timestamp,
            "data_dir": self.data_dir,
            "summary": {
                "total_checks": self.total_checks,
                "passed_checks": self.passed_checks,
                "warning_checks": self.warning_checks,
                "failed_checks": self.failed_checks,
                "duration_seconds": round(self.duration_seconds, 2),
                "success": self.failed_checks == 0,
            },
            "metrics": self.metrics,
            "checks": [c.to_dict() for c in self.checks],
        }
