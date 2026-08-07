"""Typed internal records for governance validators.

Phase 0 — stdlib-only. No runtime wire. These small dataclasses are used only
within the governance validator package to hold parsed registry data.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class RegistryDoc:
    """A parsed machine registry document."""

    name: str
    path: str
    data: Dict[str, Any]
    entries: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class Finding:
    """A single validation finding."""

    severity: str          # INFO | WARNING | ERROR | CRITICAL
    rule: str
    message: str
    registry: Optional[str] = None
    entry_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "severity": self.severity,
            "rule": self.rule,
            "message": self.message,
            "registry": self.registry,
            "entry_id": self.entry_id,
        }


@dataclass
class ValidationReport:
    """Aggregated validator output."""

    findings: List[Finding] = field(default_factory=list)

    def add(self, finding: Finding) -> None:
        self.findings.append(finding)

    def has_error(self) -> bool:
        return any(f.severity in ("ERROR", "CRITICAL") for f in self.findings)

    def error_count(self) -> int:
        return sum(1 for f in self.findings if f.severity in ("ERROR", "CRITICAL"))

    def warning_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == "WARNING")

    def info_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == "INFO")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "error_count": self.error_count(),
            "warning_count": self.warning_count(),
            "info_count": self.info_count(),
            "findings": [f.to_dict() for f in self.findings],
        }
