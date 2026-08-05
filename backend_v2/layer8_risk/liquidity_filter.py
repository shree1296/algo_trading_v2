"""Liquidity Filter (Layer 8.5) — standalone execution liquidity validation.

Subscribes directly to RISK_APPROVED_EVENT (NOT via a manager).
Publishes LIQUIDITY_APPROVED_EVENT or LIQUIDITY_REJECTED_EVENT.

Pipeline: Risk Engine (Layer 8) → LiquidityFilter (Layer 8.5) → CapitalOrchestrator (Layer 19) → AutoTradingGate → Broker

CRITICAL RULES:
  - No order should pass to broker if Liquidity fails.
  - No Capital Allocation should occur before Liquidity approval.
  - Liquidity Filter is the FINAL trading gate before execution.
"""

from __future__ import annotations

import time
from typing import Any

from backend_v2.core.event_bus import event_bus
from backend_v2.core.bot_log_events import (
    LIQUIDITY_CHECKED_EVENT,
    LIQUIDITY_APPROVED_EVENT,
    LIQUIDITY_REJECTED_EVENT,
    RISK_APPROVED_EVENT,
)
from backend_v2.core.rejection_rules import RiskRule

import logging
logger = logging.getLogger(__name__)


class LiquidityFilter:
    """Evaluates execution liquidity on risk-approved signals.

    This is the FINAL trading gate. If liquidity fails, no capital
    allocation or broker execution can proceed.

    Checks performed (in order):
      1. Bid-Ask Spread % — wider than threshold means illiquid
      2. Volume — below minimum means no trading interest
      3. Open Interest — below minimum means no market depth
      4. Slippage % — projected execution cost too high
      5. Implied Volatility — too low (no premium) or too high (expensive)
      6. Gamma Exposure — extreme gamma risk
      7. Bid-Ask Imbalance — one-sided market
      8. OI Change % — abnormal OI movement
      9. Days to Expiry — too close (theta decay) or too far (no urgency)
    """

    def __init__(self) -> None:
        # Liquidity thresholds
        self.max_spread_pct = 2.0
        self.min_volume = 1000
        self.min_oi = 500
        self.max_slippage_pct = 0.5
        self.min_iv = 10.0
        self.max_iv = 80.0
        self.max_gamma = 100_000.0
        self.max_bid_ask_imbalance = 0.5
        self.min_oi_change = -20.0
        self.max_oi_change = 200.0
        self.min_days_to_expiry = 1.0
        self.max_days_to_expiry = 90.0

        self._checks_passed_count = 0
        self._checks_failed_count = 0
        self._initialized = False

    # ------------------------------------------------------------------
    # Initialization — subscribe directly to RISK_APPROVED_EVENT
    # ------------------------------------------------------------------

    def initialize(self) -> None:
        """Subscribe directly to RISK_APPROVED_EVENT."""
        if self._initialized:
            return
        event_bus.subscribe(RISK_APPROVED_EVENT, self._on_risk_approved)
        self._initialized = True
        logger.info("LiquidityFilter initialized — subscribed to RISK_APPROVED_EVENT")

    # ------------------------------------------------------------------
    # Event handler
    # ------------------------------------------------------------------

    def _on_risk_approved(self, payload: Any) -> None:
        """Handle RISK_APPROVED_EVENT — perform liquidity checks."""
        _t0 = time.perf_counter()

        if not isinstance(payload, dict):
            logger.warning("LiquidityFilter received non-dict payload")
            return

        symbol = payload.get("symbol", "UNKNOWN")
        action = payload.get("action", "BUY")
        trace_id = payload.get("trace_id")
        metadata = payload.get("metadata") or {}

        # Extract liquidity-relevant fields from metadata or payload
        spread_pct = float(metadata.get("spread_pct") or payload.get("spread_pct") or 0.0)
        volume = int(metadata.get("volume") or payload.get("volume") or 0)
        oi = int(metadata.get("oi") or payload.get("oi") or 0)
        slippage_pct = float(metadata.get("slippage") or metadata.get("slippage_pct") or payload.get("slippage") or 0.0)
        iv = float(metadata.get("iv") or metadata.get("implied_volatility") or payload.get("iv") or 0.0)
        gamma = float(metadata.get("gamma") or payload.get("gamma") or 0.0)
        bid_ask_imbalance = float(metadata.get("bid_ask_imbalance") or payload.get("bid_ask_imbalance") or 0.0)
        oi_change_pct = float(metadata.get("oi_change_pct") or payload.get("oi_change_pct") or 0.0)
        days_to_expiry = float(metadata.get("days_to_expiry") or payload.get("days_to_expiry") or 0.0)

        # Build checks dict
        checks = {
            "spread_pct": spread_pct,
            "volume": volume,
            "oi": oi,
            "slippage_pct": slippage_pct,
            "iv": iv,
            "gamma": gamma,
            "bid_ask_imbalance": bid_ask_imbalance,
            "oi_change_pct": oi_change_pct,
            "days_to_expiry": days_to_expiry,
        }

        # Perform checks
        failed_checks = self._check_liquidity(checks)
        liquidity_passed = len(failed_checks) == 0

        elapsed_ms = round((time.perf_counter() - _t0) * 1000.0, 3)

        # Common event metadata
        common = {
            "trace_id": trace_id,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S.", time.gmtime()) + f"{time.time() % 1:.3f}".split(".")[1] + "Z",
            "symbol": symbol,
            "action": action,
            "correlation_id": payload.get("correlation_id"),
            "pipeline_stage": "LiquidityFilter",
            "latency_ms": elapsed_ms,
        }

        # Publish LIQUIDITY_CHECKED_EVENT for observability
        checked_payload = {
            **common,
            "checks": checks,
            "passed": liquidity_passed,
            "reasons": [r for _, r in failed_checks],
            "rejected_rules": [r for r, _ in failed_checks],
        }
        event_bus.publish_threadsafe(LIQUIDITY_CHECKED_EVENT, checked_payload)

        if liquidity_passed:
            self._checks_passed_count += 1
            # Forward all upstream intelligence context
            approved_payload = {
                **common,
                "probability": payload.get("probability"),
                "confidence": payload.get("confidence"),
                "brain_score": payload.get("brain_score"),
                "scanner_score": payload.get("scanner_score"),
                "instrument": payload.get("instrument"),
                "liquidity_checks": checks,
                "approval_reason": "Liquidity OK",
                "upstream_latencies": {
                    "signal_latency_ms": payload.get("signal_latency_ms") or payload.get("latency_ms"),
                    "risk_latency_ms": payload.get("risk_latency_ms"),
                    "liquidity_latency_ms": elapsed_ms,
                },
                "metadata": metadata,
            }
            # Forward all upstream fields not in common
            for key in ("instrument", "scanner", "scanner_score", "strategy", "pattern", "regime",
                        "probability", "confidence", "brain_score", "intelligence",
                        "specialist_model", "scoring_models", "candidate_id",
                        "approval_reason", "reasons", "rejected_rules"):
                if key in payload and key not in approved_payload:
                    approved_payload[key] = payload[key]
            event_bus.publish_threadsafe(LIQUIDITY_APPROVED_EVENT, approved_payload)
            logger.info("LiquidityFilter APPROVED for %s (spread=%.1f%%, vol=%d, OI=%d)",
                        symbol, spread_pct, volume, oi)
        else:
            self._checks_failed_count += 1
            rejected_payload = {
                **common,
                "liquidity_checks": checks,
                "rejected_by": "LiquidityFilter",
                "rejection": {
                    "stage": "LiquidityFilter",
                    "rule": ";".join(r for r, _ in failed_checks),
                    "reason": "; ".join(r for _, r in failed_checks),
                },
                "reasons": [r for _, r in failed_checks],
                "rejected_rules": [r for r, _ in failed_checks],
            }
            event_bus.publish_threadsafe(LIQUIDITY_REJECTED_EVENT, rejected_payload)
            logger.warning("LiquidityFilter REJECTED for %s: %s", symbol, "; ".join(r for _, r in failed_checks))

    # ------------------------------------------------------------------
    # Liquidity checks
    # ------------------------------------------------------------------

    def _check_liquidity(self, checks: dict[str, Any]) -> list[tuple[str, str]]:
        """Run all liquidity checks against the provided data.

        Returns list of (rule, reason) tuples for each failed check.
        """
        results: list[tuple[str, str]] = []

        spread_pct = checks.get("spread_pct", 0.0)
        volume = checks.get("volume", 0)
        oi = checks.get("oi", 0)
        slippage_pct = checks.get("slippage_pct", 0.0)
        iv = checks.get("iv", 0.0)
        gamma = checks.get("gamma", 0.0)
        bid_ask_imbalance = checks.get("bid_ask_imbalance", 0.0)
        oi_change_pct = checks.get("oi_change_pct", 0.0)
        days_to_expiry = checks.get("days_to_expiry", 0.0)

        # 1. Spread
        if spread_pct > self.max_spread_pct:
            results.append((
                RiskRule.LIQUIDITY_SPREAD,
                f"spread {spread_pct:.1f}% exceeds {self.max_spread_pct}% max",
            ))

        # 2. Volume
        if volume > 0 and volume < self.min_volume:
            results.append((
                RiskRule.LIQUIDITY_VOLUME,
                f"volume {volume:.0f} below {self.min_volume} min",
            ))

        # 3. OI
        if oi > 0 and oi < self.min_oi:
            results.append((
                RiskRule.LIQUIDITY_OI,
                f"OI {oi:.0f} below {self.min_oi} min",
            ))

        # 4. Slippage
        if slippage_pct > self.max_slippage_pct:
            results.append((
                RiskRule.LIQUIDITY_SLIPPAGE,
                f"slippage {slippage_pct:.1f}% exceeds {self.max_slippage_pct}% max",
            ))

        # 5. IV
        if iv > 0:
            if iv < self.min_iv:
                results.append((
                    RiskRule.LIQUIDITY_IV_LOW,
                    f"IV {iv:.1f}% below {self.min_iv:.0f}% minimum",
                ))
            elif iv > self.max_iv:
                results.append((
                    RiskRule.LIQUIDITY_IV_HIGH,
                    f"IV {iv:.1f}% exceeds {self.max_iv:.0f}% maximum",
                ))

        # 6. Gamma exposure
        if gamma > self.max_gamma:
            results.append((
                RiskRule.LIQUIDITY_GAMMA,
                f"gamma {gamma:.0f} exceeds {self.max_gamma:.0f} limit",
            ))

        # 7. Bid-ask imbalance
        if abs(bid_ask_imbalance) > self.max_bid_ask_imbalance:
            results.append((
                RiskRule.LIQUIDITY_BID_ASK_IMBALANCE,
                f"bid-ask imbalance {bid_ask_imbalance:.2f} exceeds {self.max_bid_ask_imbalance:.2f} limit",
            ))

        # 8. OI change percentage
        if oi_change_pct < self.min_oi_change:
            results.append((
                RiskRule.LIQUIDITY_OI_CHANGE,
                f"OI change {oi_change_pct:.1f}% below {self.min_oi_change:.0f}% minimum",
            ))
        elif oi_change_pct > self.max_oi_change:
            results.append((
                RiskRule.LIQUIDITY_OI_CHANGE,
                f"OI change {oi_change_pct:.1f}% exceeds {self.max_oi_change:.0f}% maximum",
            ))

        # 9. Days to expiry
        if days_to_expiry > 0:
            if days_to_expiry < self.min_days_to_expiry:
                results.append((
                    RiskRule.LIQUIDITY_EXPIRY_TOO_CLOSE,
                    f"days to expiry {days_to_expiry:.1f} < {self.min_days_to_expiry:.1f} minimum",
                ))
            elif days_to_expiry > self.max_days_to_expiry:
                results.append((
                    RiskRule.LIQUIDITY_EXPIRY_TOO_FAR,
                    f"days to expiry {days_to_expiry:.1f} > {self.max_days_to_expiry:.1f} maximum",
                ))

        return results

    # ------------------------------------------------------------------
    # Health / Status
    # ------------------------------------------------------------------

    def get_status(self) -> dict[str, Any]:
        """Return current filter status."""
        return {
            "service": "LiquidityFilter",
            "initialized": self._initialized,
            "checks_passed": self._checks_passed_count,
            "checks_failed": self._checks_failed_count,
            "max_spread_pct": self.max_spread_pct,
            "min_volume": self.min_volume,
            "min_oi": self.min_oi,
        }
