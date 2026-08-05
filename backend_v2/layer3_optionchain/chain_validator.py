from __future__ import annotations

from typing import Any


class ChainValidator:
    """Validate option-chain snapshots without introducing new trading logic."""

    def validate(self, snapshot: dict[str, Any]) -> dict[str, Any]:
        issues: list[str] = []
        chain = snapshot.get("chain", [])
        spot = snapshot.get("spot") or 0
        expiry = snapshot.get("expiry")

        if not chain:
            issues.append("chain_empty")
        if not spot or spot <= 0:
            issues.append("spot_invalid")
        if not expiry:
            issues.append("expiry_missing")

        if chain:
            strikes_with_ce = sum(1 for row in chain if (row.get("ce_ltp") or 0) > 0)
            strikes_with_pe = sum(1 for row in chain if (row.get("pe_ltp") or 0) > 0)
            strikes_with_oi = sum(1 for row in chain if (row.get("ce_oi") or 0) > 0 or (row.get("pe_oi") or 0) > 0)
            n = len(chain)
            if n > 0:
                if strikes_with_ce / n < 0.3:
                    issues.append(f"ce_coverage_low({strikes_with_ce}/{n})")
                if strikes_with_pe / n < 0.3:
                    issues.append(f"pe_coverage_low({strikes_with_pe}/{n})")
                if strikes_with_oi / n < 0.2:
                    issues.append(f"oi_coverage_low({strikes_with_oi}/{n})")

        if not issues:
            quality_status = "HEALTHY"
            quality_score = 100
        elif len(issues) <= 2:
            quality_status = "DEGRADED"
            quality_score = 50
        else:
            quality_status = "FAIL"
            quality_score = 0

        return {
            "valid": quality_status != "FAIL",
            "issues": issues,
            "status": quality_status,
            "score": quality_score,
            "quality": quality_status  # For backward compatibility
        }
