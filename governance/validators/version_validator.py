"""Version validator — lineage validity + registry dependency version ranges.

Phase 0 — stdlib-only. Validates per-entry version lineage when present and the
registry-level ``dependencies`` declared in each machine registry's metadata
header (``version_range`` must be satisfied by the dependency registry's current
version).
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from .models import Finding, RegistryDoc, ValidationReport

_SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")
_ISO_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_RANGE_OK = re.compile(r"^(>=|<=|>|<|==)?\s*(\d+(?:\.\d+)?(?:\.\d+)?)$")


def _parse_version(v: str) -> tuple:
    return tuple(int(x) for x in v.split("."))


def _cmp(a: tuple, b: tuple) -> int:
    return (a > b) - (a < b)


def _version_in_range(version: str, version_range: str) -> bool:
    """Return True if ``version`` satisfies a space/comma-separated range."""
    if not version_range or version_range.strip() in ("*", ""):
        return True
    for clause in version_range.replace(",", " ").split():
        m = _RANGE_OK.match(clause)
        if not m:
            continue
        op, ver = m.group(1), m.group(2)
        if op is None:
            op = "=="
        cur = _parse_version(version)
        target = _parse_version(ver)
        c = _cmp(cur, target)
        if op == ">=" and c < 0:
            return False
        if op == "<=" and c > 0:
            return False
        if op == ">" and c <= 0:
            return False
        if op == "<" and c >= 0:
            return False
        if op == "==" and c != 0:
            return False
    return True


def _validate_lineage(entry: Dict[str, Any], doc: RegistryDoc,
                      report: ValidationReport) -> None:
    eid = entry.get("id")
    lineage = entry.get("version_lineage")
    if lineage is None:
        if any(k in entry for k in ("version", "event_version", "contract_version")):
            report.add(Finding(
                severity="WARNING",
                rule="VERSION_LINEAGE",
                message=f"Entry {eid} carries a version but has no version_lineage",
                registry=doc.name,
                entry_id=eid,
            ))
        return
    if not isinstance(lineage, list) or not lineage:
        report.add(Finding(
            severity="ERROR",
            rule="VERSION_LINEAGE",
            message=f"version_lineage must be a non-empty list for entry {eid}",
            registry=doc.name,
            entry_id=eid,
        ))
        return
    prev: Optional[str] = None
    active_count = 0
    for item in lineage:
        v = item.get("version")
        if not v or not _SEMVER_RE.match(str(v)):
            report.add(Finding(
                severity="ERROR",
                rule="VERSION_LINEAGE",
                message=f"Invalid semver version '{v}' for entry {eid}",
                registry=doc.name,
                entry_id=eid,
            ))
            continue
        effective_from = item.get("effective_from")
        if effective_from and not _ISO_RE.match(str(effective_from)):
            report.add(Finding(
                severity="ERROR",
                rule="VERSION_LINEAGE",
                message=f"Invalid effective_from '{effective_from}' for {eid}",
                registry=doc.name,
                entry_id=eid,
            ))
        if item.get("effective_until") is None:
            active_count += 1
        previous_version = item.get("previous_version")
        if previous_version is not None and previous_version != prev:
            report.add(Finding(
                severity="ERROR",
                rule="VERSION_LINEAGE",
                message=f"previous_version '{previous_version}' != '{prev}' for {eid}",
                registry=doc.name,
                entry_id=eid,
            ))
        prev = v
    if active_count != 1:
        report.add(Finding(
            severity="WARNING",
            rule="VERSION_LINEAGE",
            message=f"Entry {eid} has {active_count} active versions (expected exactly 1)",
            registry=doc.name,
            entry_id=eid,
        ))


def validate_version(docs: List[RegistryDoc], report: ValidationReport) -> None:
    """Validate entry lineages and registry dependency version ranges."""
    # Per-entry lineage checks.
    for doc in docs:
        for entry in doc.entries:
            if isinstance(entry, dict):
                _validate_lineage(entry, doc, report)

    # Registry-level dependency range checks.
    versions: Dict[str, Any] = {}
    for doc in docs:
        if isinstance(doc.data, dict):
            versions[doc.data.get("registry")] = doc.data.get("version")

    range_failed = False
    for doc in docs:
        data = doc.data if isinstance(doc.data, dict) else {}
        for dep in data.get("dependencies", []) or []:
            reg = dep.get("registry")
            rng = dep.get("version_range")
            if reg is None:
                continue
            cur = versions.get(reg)
            if cur is None:
                range_failed = True
                report.add(Finding(
                    severity="ERROR",
                    rule="VERSION_DEPENDENCY",
                    message=f"{doc.name} depends on unknown registry '{reg}'",
                    registry=doc.name,
                ))
                continue
            if rng and not _version_in_range(str(cur), str(rng)):
                range_failed = True
                report.add(Finding(
                    severity="ERROR",
                    rule="VERSION_DEPENDENCY",
                    message=f"{doc.name} requires {reg} {rng} but current version is {cur}",
                    registry=doc.name,
                ))

    if not report.has_error():
        report.add(Finding(
            severity="INFO",
            rule="VERSION_LINEAGE",
            message="Version lineages and dependency version ranges valid",
        ))

