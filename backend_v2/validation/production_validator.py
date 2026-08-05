"""Production Validation Harness — orchestrates all validators.

Generates:
  - VALIDATION_RUNTIME_REPORT.md
  - VALIDATION_API_REPORT.md
  - VALIDATION_EVENTBUS_REPORT.md
  - VALIDATION_OWNERSHIP_REPORT.md
  - VALIDATION_TRACE_REPORT.md
  - VALIDATION_SUMMARY.md

Constraints:
  - Does NOT modify production logic.
  - Does NOT modify services.
  - Does NOT change EventBus.
  - Observes only.

This module supports two modes:
  - LIVE:   When ProductionValidator is instantiated with a RuntimeContext
            containing live references to the running application (ServiceRegistry,
            DependencyContainer, EventBus, FastAPI app). All validators inspect
            the real runtime state.
  - OFFLINE: When run as __main__ (python -m backend_v2.validation.production_validator)
            or when no RuntimeContext is provided. In this mode, validators
            report clearly that they are operating in OFFLINE mode and skip
            runtime-dependent checks. They never claim production failures.
"""

from __future__ import annotations

import json
import logging
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .validation_models import (
    ValidationReport,
    ValidationStatus,
    RuntimeContext,
    EventBusValidationStatus,
)

# Import validators (will be configured with RuntimeContext in __init__)
from .runtime_validator import RuntimeValidator
from .event_validator import EventBusValidator
from .api_validator import ApiValidator
from .ownership_validator import OwnershipValidator
from .trace_validator import TraceValidator

logger = logging.getLogger(__name__)

# Reports directory
REPORTS_DIR = Path(__file__).resolve().parent.parent / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


class ProductionValidator:
    """Orchestrates all validators and generates reports.

    Usage:
        # OFFLINE mode (standalone)
        pv = ProductionValidator()
        report = pv.run_all()

        # LIVE mode (from within running application)
        from backend_v2.validation.validation_models import RuntimeContext
        ctx = RuntimeContext(
            mode="LIVE",
            lifecycle_manager=app.state.lifecycle_manager,
            service_registry=service_registry,
            dependency_container=dependency_container,
            event_bus=event_bus,
            fastapi_app=app,
        )
        pv = ProductionValidator(runtime_context=ctx)
        report = pv.run_all()
    """

    def __init__(self, runtime_context: RuntimeContext | None = None) -> None:
        self._runtime_context = runtime_context
        self._runtime_validator = RuntimeValidator(runtime_context=runtime_context)
        self._event_validator = EventBusValidator(runtime_context=runtime_context)
        self._api_validator = ApiValidator(runtime_context=runtime_context)
        self._ownership_validator = OwnershipValidator(runtime_context=runtime_context)
        self._trace_validator = TraceValidator(runtime_context=runtime_context)

    def run_all(self) -> ValidationReport:
        """Run all validators and generate reports.

        Returns:
            ValidationReport with all results.
        """
        mode = "LIVE" if self._runtime_context and self._runtime_context.is_live else "OFFLINE"
        logger.info("=" * 70)
        logger.info("  Production Validation Harness — %s MODE", mode)
        logger.info("=" * 70)

        if mode == "OFFLINE":
            logger.info("")
            logger.info("  ⚠  OFFLINE MODE — No running application detected.")
            logger.info("  ⚠  Running static analysis only.")
            logger.info("  ⚠  To validate live runtime, start the application and")
            logger.info("  ⚠  use the /api/v1/debug/production-validation endpoint.")
            logger.info("")

        report = ValidationReport(
            runtime_context=self._runtime_context,
        )

        # Run Runtime Validator
        logger.info("")
        logger.info("─" * 50)
        logger.info("  Layer Runtime Validation")
        logger.info("─" * 50)
        report.runtime_results = self._runtime_validator.validate_all()

        # Run EventBus Validator
        logger.info("")
        logger.info("─" * 50)
        logger.info("  EventBus Validation")
        logger.info("─" * 50)
        report.eventbus_results = self._event_validator.validate_all()

        # Run API Validator
        logger.info("")
        logger.info("─" * 50)
        logger.info("  API Validation")
        logger.info("─" * 50)
        report.api_results = self._api_validator.validate_all()

        # Run Ownership Validator
        logger.info("")
        logger.info("─" * 50)
        logger.info("  Ownership Validation")
        logger.info("─" * 50)
        report.ownership_results = self._ownership_validator.validate_all()

        # Run Trace Validator
        logger.info("")
        logger.info("─" * 50)
        logger.info("  Trace Validation")
        logger.info("─" * 50)
        report.trace_results = self._trace_validator.validate_all()

        # Build summary
        report.summary = self._build_summary(report, mode)

        # Compute production readiness score (0-100) and verdict
        report.readiness_score, report.readiness_verdict = self._compute_readiness(report.summary)

        # Generate reports
        self._generate_reports(report, mode)

        return report

    def _build_summary(self, report: ValidationReport, mode: str) -> dict[str, Any]:
        """Build a summary from all validation results."""
        runtime_pass = sum(1 for r in report.runtime_results if r.status == ValidationStatus.PASS)
        runtime_fail = sum(1 for r in report.runtime_results if r.status == ValidationStatus.FAIL)
        runtime_warn = sum(1 for r in report.runtime_results if r.status == ValidationStatus.WARNING)
        runtime_missing = sum(1 for r in report.runtime_results if r.status == ValidationStatus.MISSING)

        eventbus_pass = sum(1 for r in report.eventbus_results if r.status == EventBusValidationStatus.PASS)
        eventbus_fail = sum(1 for r in report.eventbus_results if r.status == EventBusValidationStatus.FAIL)
        eventbus_orphan = sum(1 for r in report.eventbus_results if r.status == EventBusValidationStatus.ORPHAN_EVENT)
        eventbus_missing_sub = sum(1 for r in report.eventbus_results if r.status == EventBusValidationStatus.MISSING_SUBSCRIBER)
        eventbus_missing_pub = sum(1 for r in report.eventbus_results if r.status == EventBusValidationStatus.MISSING_PUBLISHER)
        eventbus_dup = sum(1 for r in report.eventbus_results if r.status == EventBusValidationStatus.DUPLICATE_SUBSCRIBER)

        api_pass = sum(1 for r in report.api_results if r.status == ValidationStatus.PASS)
        api_fail = sum(1 for r in report.api_results if r.status == ValidationStatus.FAIL)
        api_warn = sum(1 for r in report.api_results if r.status == ValidationStatus.WARNING)

        own_pass = sum(1 for r in report.ownership_results if r.status == ValidationStatus.PASS)
        own_fail = sum(1 for r in report.ownership_results if r.status == ValidationStatus.FAIL)

        trace_pass = sum(1 for r in report.trace_results if r.status == ValidationStatus.PASS)
        trace_fail = sum(1 for r in report.trace_results if r.status == ValidationStatus.FAIL)
        trace_warn = sum(1 for r in report.trace_results if r.status == ValidationStatus.WARNING)
        trace_missing = sum(1 for r in report.trace_results if r.status == ValidationStatus.MISSING)

        readiness_score, readiness_verdict = self._compute_readiness({
            "runtime": {
                "pass": runtime_pass,
                "total": len(report.runtime_results),
            },
            "eventbus": {
                "pass": eventbus_pass,
                "total": len(report.eventbus_results),
            },
            "api": {
                "pass": api_pass,
                "total": len(report.api_results),
            },
            "ownership": {
                "pass": own_pass,
                "total": len(report.ownership_results),
            },
            "trace": {
                "pass": trace_pass,
                "total": len(report.trace_results),
            },
        })

        return {
            "mode": mode,
            "timestamp": report.timestamp,
            "readiness_score": readiness_score,
            "readiness_verdict": readiness_verdict,
            "runtime": {
                "total": len(report.runtime_results),
                "pass": runtime_pass,
                "fail": runtime_fail,
                "warning": runtime_warn,
                "missing": runtime_missing,
            },
            "eventbus": {
                "total": len(report.eventbus_results),
                "pass": eventbus_pass,
                "fail": eventbus_fail,
                "orphan": eventbus_orphan,
                "missing_subscriber": eventbus_missing_sub,
                "missing_publisher": eventbus_missing_pub,
                "duplicate_subscriber": eventbus_dup,
            },
            "api": {
                "total": len(report.api_results),
                "pass": api_pass,
                "fail": api_fail,
                "warning": api_warn,
            },
            "ownership": {
                "total": len(report.ownership_results),
                "pass": own_pass,
                "fail": own_fail,
            },
            "trace": {
                "total": len(report.trace_results),
                "pass": trace_pass,
                "fail": trace_fail,
                "warning": trace_warn,
                "missing": trace_missing,
            },
        }

    def _compute_readiness(self, summary: dict[str, Any]) -> tuple[float, str]:
        """Compute a 0-100 production readiness score from the summary.

        Weighted scoring:
          - Layer Runtime : 30%
          - EventBus      : 25%
          - API           : 20%
          - Ownership     : 15%
          - Trace         : 10%

        Verdict:
          - >= 95.0 : READY FOR LIVE MARKET
          - >= 80.0 : CONDITIONAL PASS - REVIEW WARNINGS
          - else    : NOT READY - REVIEW REQUIRED
        """
        def _ratio(pass_count: Any, total: Any) -> float:
            try:
                total_i = int(total)
                pass_i = int(pass_count or 0)
            except (TypeError, ValueError):
                return 0.0
            return (pass_i / total_i * 100.0) if total_i else 0.0

        weights = {
            "runtime": 0.30,
            "eventbus": 0.25,
            "api": 0.20,
            "ownership": 0.15,
            "trace": 0.10,
        }
        score = 0.0
        for key, weight in weights.items():
            chunk = summary.get(key, {})
            if not isinstance(chunk, dict):
                chunk = {}
            score += weight * _ratio(chunk.get("pass"), chunk.get("total"))

        score = round(score, 2)
        if score >= 95.0:
            verdict = "READY FOR LIVE MARKET"
        elif score >= 80.0:
            verdict = "CONDITIONAL PASS - REVIEW WARNINGS"
        else:
            verdict = "NOT READY - REVIEW REQUIRED"
        return score, verdict

    def _generate_reports(self, report: ValidationReport, mode: str) -> None:
        """Generate all validation report files."""
        self._generate_runtime_report(report, mode)
        self._generate_eventbus_report(report, mode)
        self._generate_api_report(report, mode)
        self._generate_ownership_report(report, mode)
        self._generate_trace_report(report, mode)
        self._generate_summary_report(report, mode)
        logger.info("")
        logger.info("  Reports generated in: %s", REPORTS_DIR)
        logger.info("")

    def _generate_runtime_report(self, report: ValidationReport, mode: str) -> None:
        """Generate VALIDATION_RUNTIME_REPORT.md."""
        sections = []
        sections.append(f"# VALIDATION RUNTIME REPORT")
        sections.append(f"**Mode:** {mode}")
        sections.append(f"**Timestamp:** {report.timestamp}")
        sections.append("")
        sections.append("## Layer Runtime Validation Results")
        sections.append("")
        sections.append("| Layer | Service | Initialized | Running | Status | Errors |")
        sections.append("|-------|---------|-------------|---------|--------|--------|")
        for r in report.runtime_results:
            sections.append(
                f"| {r.layer_number} {r.layer_name} | "
                f"{r.service_owner or '—'} | "
                f"{'✅' if r.initialized else '❌' if r.initialized is False else '—'} | "
                f"{'✅' if r.running else '❌' if r.running is False else '—'} | "
                f"{r.status.value} | "
                f"{'; '.join(r.errors[:3]) if r.errors else '—'} |"
            )
        sections.append("")
        sections.append("### Summary")
        s = report.summary["runtime"]
        sections.append(f"- **Total:** {s['total']}")
        sections.append(f"- **PASS:** {s['pass']}")
        sections.append(f"- **FAIL:** {s['fail']}")
        sections.append(f"- **WARNING:** {s['warning']}")
        sections.append(f"- **MISSING:** {s['missing']}")

        sections.append("")
        sections.append("## Trace Validation Results")
        sections.append("")
        sections.append("| Check | Status | Errors |")
        sections.append("|-------|--------|--------|")
        for r in report.trace_results:
            check = getattr(r, "check", "?")
            status = getattr(getattr(r, "status", None), "value", "?")
            errors = getattr(r, "errors", []) or []
            sections.append(
                f"| {check} | {status} | {'; '.join(errors[:3]) if errors else '—'} |"
            )
        sections.append("")
        sections.append("### Trace Summary")
        t = report.summary.get("trace", {})
        sections.append(f"- **Total:** {t.get('total', 0)}")
        sections.append(f"- **PASS:** {t.get('pass', 0)}")
        sections.append(f"- **FAIL:** {t.get('fail', 0)}")
        sections.append(f"- **WARNING:** {t.get('warning', 0)}")
        sections.append(f"- **MISSING:** {t.get('missing', 0)}")

        content = "\n".join(sections)
        filepath = REPORTS_DIR / "VALIDATION_RUNTIME_REPORT.md"
        filepath.write_text(content, encoding="utf-8")

    def _generate_eventbus_report(self, report: ValidationReport, mode: str) -> None:
        """Generate VALIDATION_EVENTBUS_REPORT.md."""
        sections = []
        sections.append(f"# VALIDATION EVENTBUS REPORT")
        sections.append(f"**Mode:** {mode}")
        sections.append(f"**Timestamp:** {report.timestamp}")
        sections.append("")
        sections.append("## EventBus Validation Results")
        sections.append("")
        sections.append("| Event | Publisher | Subscribers | Status | Errors |")
        sections.append("|-------|-----------|-------------|--------|--------|")
        for r in report.eventbus_results:
            sections.append(
                f"| {r.event_type} | "
                f"{r.publisher_layer or '—'} | "
                f"{r.subscriber_count} | "
                f"{r.status.value} | "
                f"{'; '.join(r.errors[:3]) if r.errors else '—'} |"
            )
        sections.append("")
        sections.append("### Summary")
        s = report.summary["eventbus"]
        sections.append(f"- **Total:** {s['total']}")
        sections.append(f"- **PASS:** {s['pass']}")
        sections.append(f"- **FAIL:** {s['fail']}")
        sections.append(f"- **ORPHAN:** {s['orphan']}")
        sections.append(f"- **MISSING SUBSCRIBER:** {s['missing_subscriber']}")
        sections.append(f"- **MISSING PUBLISHER:** {s['missing_publisher']}")
        sections.append(f"- **DUPLICATE SUBSCRIBER:** {s['duplicate_subscriber']}")

        content = "\n".join(sections)
        filepath = REPORTS_DIR / "VALIDATION_EVENTBUS_REPORT.md"
        filepath.write_text(content, encoding="utf-8")

    def _generate_api_report(self, report: ValidationReport, mode: str) -> None:
        """Generate VALIDATION_API_REPORT.md."""
        sections = []
        sections.append(f"# VALIDATION API REPORT")
        sections.append(f"**Mode:** {mode}")
        sections.append(f"**Timestamp:** {report.timestamp}")
        sections.append("")
        sections.append("## API Validation Results")
        sections.append("")
        sections.append("| Endpoint | Method | Backend Owner | Status | Latency | Errors |")
        sections.append("|----------|--------|---------------|--------|---------|--------|")
        for r in report.api_results:
            sections.append(
                f"| {r.endpoint} | "
                f"{r.method} | "
                f"{r.backend_owner or '—'} | "
                f"{r.status.value} | "
                f"{f'{r.latency_ms:.1f}ms' if r.latency_ms is not None else '—'} | "
                f"{'; '.join(r.errors[:3]) if r.errors else '—'} |"
            )
        sections.append("")
        sections.append("### Summary")
        s = report.summary["api"]
        sections.append(f"- **Total:** {s['total']}")
        sections.append(f"- **PASS:** {s['pass']}")
        sections.append(f"- **FAIL:** {s['fail']}")
        sections.append(f"- **WARNING:** {s['warning']}")

        content = "\n".join(sections)
        filepath = REPORTS_DIR / "VALIDATION_API_REPORT.md"
        filepath.write_text(content, encoding="utf-8")

    def _generate_ownership_report(self, report: ValidationReport, mode: str) -> None:
        """Generate VALIDATION_OWNERSHIP_REPORT.md."""
        sections = []
        sections.append(f"# VALIDATION OWNERSHIP REPORT")
        sections.append(f"**Mode:** {mode}")
        sections.append(f"**Timestamp:** {report.timestamp}")
        sections.append("")
        sections.append("## Ownership Validation Results")
        sections.append("")
        sections.append("| Widget | Field | API | Service | Event | Layer | Chain | Status |")
        sections.append("|--------|-------|-----|---------|-------|-------|-------|--------|")
        for r in report.ownership_results:
            sections.append(
                f"| {r.widget} | "
                f"{r.field} | "
                f"{r.api_endpoint or '—'} | "
                f"{r.backend_service or '—'} | "
                f"{r.eventbus_event or '—'} | "
                f"{r.producer_layer or '—'} | "
                f"{'✅' if r.chain_complete else '❌'} | "
                f"{r.status.value} |"
            )
        sections.append("")
        sections.append("### Summary")
        s = report.summary["ownership"]
        sections.append(f"- **Total:** {s['total']}")
        sections.append(f"- **PASS:** {s['pass']}")
        sections.append(f"- **FAIL:** {s['fail']}")

        content = "\n".join(sections)
        filepath = REPORTS_DIR / "VALIDATION_OWNERSHIP_REPORT.md"
        filepath.write_text(content, encoding="utf-8")

    def _generate_trace_report(self, report: ValidationReport, mode: str) -> None:
        """Generate VALIDATION_TRACE_REPORT.md."""
        sections = []
        sections.append("# VALIDATION TRACE REPORT")
        sections.append(f"**Mode:** {mode}")
        sections.append(f"**Timestamp:** {report.timestamp}")
        sections.append("")
        sections.append("## Trace Validation Results")
        sections.append("")
        sections.append("| Check | Status | Details | Errors |")
        sections.append("|-------|--------|---------|--------|")
        for r in report.trace_results:
            check = getattr(r, "check", "?")
            status = getattr(getattr(r, "status", None), "value", "?")
            details = getattr(r, "details", None)
            errors = getattr(r, "errors", []) or []
            details_str = "--"
            if details:
                try:
                    details_str = json.dumps(details, indent=0)[:200]
                except Exception:
                    details_str = str(details)[:200]
            sections.append(
                f"| {check} | {status} | {details_str} | "
                f"{'; '.join(errors[:3]) if errors else '--'} |"
            )
        sections.append("")
        sections.append("### Summary")
        t = report.summary.get("trace", {})
        sections.append(f"- **Total:** {t.get('total', 0)}")
        sections.append(f"- **PASS:** {t.get('pass', 0)}")
        sections.append(f"- **FAIL:** {t.get('fail', 0)}")
        sections.append(f"- **WARNING:** {t.get('warning', 0)}")
        sections.append(f"- **MISSING:** {t.get('missing', 0)}")

        content = "\n".join(sections)
        filepath = REPORTS_DIR / "VALIDATION_TRACE_REPORT.md"
        filepath.write_text(content, encoding="utf-8")

    def _generate_summary_report(self, report: ValidationReport, mode: str) -> None:
        """Generate VALIDATION_SUMMARY.md — readiness overview across all validators."""
        sections = []
        sections.append("# VALIDATION SUMMARY")
        sections.append(f"**Mode:** {mode}")
        sections.append(f"**Timestamp:** {report.timestamp}")
        sections.append("")
        score = report.readiness_score
        verdict = report.readiness_verdict
        sections.append("## Production Readiness")
        sections.append("")
        score_line = f"- **Readiness Score:** {score:.2f} / 100" if score is not None else "- **Readiness Score:** --"
        verdict_line = f"- **Verdict:** {verdict}" if verdict else "- **Verdict:** --"
        sections.append(score_line)
        sections.append(verdict_line)
        sections.append("")

        s = report.summary
        sections.append("## Breakdown")
        sections.append("")
        sections.append("| Area | Total | PASS | FAIL | WARN | MISSING | PASS Rate | Weight |")
        sections.append("|------|-------|------|------|------|---------|-----------|--------|")
        weights = {"runtime": "30%", "eventbus": "25%", "api": "20%", "ownership": "15%", "trace": "10%"}
        for key, weight in weights.items():
            area = s.get(key, {})
            if not isinstance(area, dict):
                area = {}
            total = area.get("total", 0)
            pass_n = area.get("pass", 0)
            fail_n = area.get("fail", 0)
            warn_n = area.get("warning", 0)
            missing_n = area.get("missing", 0)
            rate = (pass_n / total * 100.0) if total else 0.0
            sections.append(
                f"| {key.title()} | {total} | {pass_n} | {fail_n} | {warn_n} | {missing_n} | {rate:.1f}% | {weight} |"
            )

        sections.append("")
        sections.append("## Reports Generated")
        sections.append("")
        sections.append("- `backend_v2/reports/VALIDATION_RUNTIME_REPORT.md`")
        sections.append("- `backend_v2/reports/VALIDATION_EVENTBUS_REPORT.md`")
        sections.append("- `backend_v2/reports/VALIDATION_API_REPORT.md`")
        sections.append("- `backend_v2/reports/VALIDATION_OWNERSHIP_REPORT.md`")
        sections.append("- `backend_v2/reports/VALIDATION_TRACE_REPORT.md`")
        sections.append("- `backend_v2/reports/VALIDATION_SUMMARY.md`")

        content = "\n".join(sections)
        filepath = REPORTS_DIR / "VALIDATION_SUMMARY.md"
        filepath.write_text(content, encoding="utf-8")

    @property
    def mode(self) -> str:
        """Return the runtime mode: 'LIVE' or 'OFFLINE'."""
        if self._runtime_context and self._runtime_context.is_live:
            return "LIVE"
        return "OFFLINE"


# ── CLI entry point ─────────────────────────────────────────────────

def main() -> None:
    """Run the Production Validation Harness in OFFLINE mode.

    This is the entry point for `python -m backend_v2.validation.production_validator`.
    In OFFLINE mode, only static analysis is performed. No runtime checks are done.
    """
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    print("")
    print("=" * 70)
    print("  Production Validation Harness")
    print("  MODE: OFFLINE (standalone)")
    print("=" * 70)
    print("")
    print("  ⚠  This is OFFLINE mode. Static analysis only.")
    print("  ⚠  No running application detected.")
    print("  ⚠  Results will show MISSING for all runtime-dependent checks.")
    print("")
    print("  To validate the live runtime, start the application and use:")
    print("    GET /api/v1/debug/production-validation")
    print("")

    validator = ProductionValidator()
    report = validator.run_all()

    # Pretty print summary
    print("")
    print("=" * 70)
    print("  VALIDATION SUMMARY")
    print("=" * 70)
    s = report.summary
    print(f"  Mode: {s['mode']}")
    if report.readiness_score is not None:
        print("")
        print(f"  READINESS SCORE : {report.readiness_score:.2f} / 100")
        print(f"  VERDICT         : {report.readiness_verdict}")
        print("")
    print(f"  Runtime:  {s['runtime']['pass']}/{s['runtime']['total']} PASS, "
          f"{s['runtime']['fail']} FAIL, {s['runtime']['warning']} WARN, "
          f"{s['runtime']['missing']} MISSING")
    print(f"  EventBus: {s['eventbus']['pass']}/{s['eventbus']['total']} PASS, "
          f"{s['eventbus']['fail']} FAIL, {s['eventbus']['orphan']} ORPHAN, "
          f"{s['eventbus']['missing_subscriber']} MISSING SUB, "
          f"{s['eventbus']['missing_publisher']} MISSING PUB")
    print(f"  API:      {s['api']['pass']}/{s['api']['total']} PASS, "
          f"{s['api']['fail']} FAIL, {s['api']['warning']} WARN")
    print(f"  Ownership: {s['ownership']['pass']}/{s['ownership']['total']} PASS, "
          f"{s['ownership']['fail']} FAIL")
    print(f"  Trace:     {s['trace']['pass']}/{s['trace']['total']} PASS, "
          f"{s['trace']['fail']} FAIL, {s['trace']['warning']} WARN, "
          f"{s['trace']['missing']} MISSING")
    print("")
    print(f"  Reports: {REPORTS_DIR}")
    print("")


if __name__ == "__main__":
    main()
