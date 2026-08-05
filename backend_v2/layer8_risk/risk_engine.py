"""Risk engine — brain_score gate, liquidity validation, and capital checks for Layer 8."""

from __future__ import annotations

import time
import datetime
from typing import Any

from backend_v2.core.contracts import Signal
from backend_v2.core.rejection_rules import RiskRule

from .capital_manager import CapitalManager


class RiskEngine:
    """Evaluate trade risk and decide whether a signal should proceed.

    Pipeline stage: Layer 7 Signal -> Layer 8 Risk -> Approval / Block

    Checks performed (in order):
      1. Brain score >= minimum threshold (55, stricter than Layer 7's 45)
      2. Signal strength / not neutral
      3. Liquidity: spread, volume, OI, IV, gamma, bid-ask imbalance, OI change, time to expiry
      4. Capital / exposure within limits

    Returns structured rejection metadata with rule identifiers.
    """

    def __init__(
        self,
        capital_manager: CapitalManager | None = None,
    ) -> None:
        # Brain Score gate (stricter than Layer 7) — Layer 8 acts as a safety net
        self.min_brain_score = 55.0

        # Liquidity thresholds
        self.max_spread_pct = 2.0
        self.min_volume = 1000
        self.min_oi = 500
        self.max_slippage_pct = 0.5

        # New checks
        self.min_iv = 10.0   # IV below 10% is too low (no premium)
        self.max_iv = 80.0   # IV above 80% is too high (expensive)
        self.max_gamma = 100_000.0  # Gamma exposure limit
        self.max_bid_ask_imbalance = 0.5  # > 0.5 means one side dominates
        self.min_oi_change = -20.0  # OI change less than -20% is a red flag
        self.max_oi_change = 200.0  # OI change more than +200% is suspicious
        self.min_days_to_expiry = 1.0
        self.max_days_to_expiry = 90.0

        # Capital / exposure defaults (overridden by CapitalManager)
        self.capital_manager = capital_manager or CapitalManager()

        # Staleness threshold
        self.max_signal_age_seconds = 30.0

    # ------------------------------------------------------------------
    # Brain Score gate
    # ------------------------------------------------------------------

    def _check_brain_score(
        self, payload: Signal | dict[str, Any]
    ) -> tuple[bool, str | None]:
        """Check brain_score >= min_brain_score threshold.

        Returns (passed, reason) where reason is None if passed.
        """
        if isinstance(payload, dict):
            brain_score = float(payload.get("brain_score") or 0.0)
            # Fall back to metadata
            if brain_score == 0.0:
                meta = payload.get("metadata") or {}
                brain_score = float(meta.get("brain_score") or 0.0)
        else:
            brain_score = float(getattr(payload, "brain_score", 0.0) or 0.0)
            if brain_score == 0.0:
                meta = getattr(payload, "metadata", None) or {}
                brain_score = float(meta.get("brain_score", 0.0) or 0.0)

        if brain_score == 0.0:
            # No brain_score available in payload — skip the gate
            # (not a failure; some legacy flows may not have it)
            return True, None

        if brain_score < self.min_brain_score:
            return (
                False,
                f"brain_score {brain_score:.1f} below {self.min_brain_score:.0f} minimum",
            )
        return True, None

    # ------------------------------------------------------------------
    # Staleness check
    # ------------------------------------------------------------------

    def _check_staleness(
        self, payload: Signal | dict[str, Any]
    ) -> tuple[bool, str | None]:
        """Reject if signal timestamp is older than max_signal_age_seconds.

        Returns (passed, reason) where reason is None if passed.
        """
        ts = None
        if isinstance(payload, dict):
            ts = payload.get("timestamp")
        else:
            ts = getattr(payload, "timestamp", None)

        if ts is None:
            # No timestamp — can't validate, skip (not a failure)
            return True, None

        # Support both ISO string and numeric (Unix timestamp) formats
        now = time.time()
        if isinstance(ts, (int, float)):
            signal_time = float(ts)
        elif isinstance(ts, str):
            try:
                dt = datetime.datetime.fromisoformat(ts)
                signal_time = dt.timestamp()
            except (ValueError, TypeError):
                return True, None
        elif isinstance(ts, datetime.datetime):
            signal_time = ts.timestamp()
        else:
            return True, None

        age = now - signal_time
        if age > self.max_signal_age_seconds:
            return (
                False,
                f"signal age {age:.1f}s exceeds {self.max_signal_age_seconds:.0f}s limit",
            )
        return True, None

    # ------------------------------------------------------------------
    # Liquidity and market condition checks
    # ------------------------------------------------------------------

    def _check_liquidity(
        self, metadata: dict[str, Any]
    ) -> list[tuple[str, str]]:
        """Check spread, volume, OI, IV, gamma, bid-ask imbalance, OI change, time to expiry.

        Returns list of (rule, reason) tuples for each failed check.
        """
        results: list[tuple[str, str]] = []

        spread_pct = float(metadata.get("spread_pct") or 0.0)
        volume = float(metadata.get("volume") or 0.0)
        oi = float(metadata.get("oi") or 0.0)
        slippage = float(metadata.get("slippage") or 0.0)
        iv = float(metadata.get("iv") or metadata.get("implied_volatility") or 0.0)
        gamma = float(metadata.get("gamma") or 0.0)
        bid_ask_imbalance = float(metadata.get("bid_ask_imbalance") or 0.0)
        oi_change_pct = float(metadata.get("oi_change_pct") or 0.0)
        days_to_expiry = float(metadata.get("days_to_expiry") or 0.0)

        # Spread
        if spread_pct > self.max_spread_pct:
            results.append(
                (
                    RiskRule.LIQUIDITY_SPREAD,
                    f"spread {spread_pct:.1f}% exceeds {self.max_spread_pct}% max",
                )
            )

        # Volume
        if volume > 0 and volume < self.min_volume:
            results.append(
                (
                    RiskRule.LIQUIDITY_VOLUME,
                    f"volume {volume:.0f} below {self.min_volume} min",
                )
            )

        # OI
        if oi > 0 and oi < self.min_oi:
            results.append(
                (
                    RiskRule.LIQUIDITY_OI,
                    f"OI {oi:.0f} below {self.min_oi} min",
                )
            )

        # Slippage
        if slippage > self.max_slippage_pct:
            results.append(
                (
                    RiskRule.LIQUIDITY_SLIPPAGE,
                    f"slippage {slippage:.1f}% exceeds {self.max_slippage_pct}% max",
                )
            )

        # IV
        if iv > 0:
            if iv < self.min_iv:
                results.append(
                    (
                        RiskRule.LIQUIDITY_IV_LOW,
                        f"IV {iv:.1f}% below {self.min_iv:.0f}% minimum",
                    )
                )
            elif iv > self.max_iv:
                results.append(
                    (
                        RiskRule.LIQUIDITY_IV_HIGH,
                        f"IV {iv:.1f}% exceeds {self.max_iv:.0f}% maximum",
                    )
                )

        # Gamma exposure
        if gamma > self.max_gamma:
            results.append(
                (
                    RiskRule.LIQUIDITY_GAMMA,
                    f"gamma {gamma:.0f} exceeds {self.max_gamma:.0f} limit",
                )
            )

        # Bid-ask imbalance (absolute value > threshold)
        if abs(bid_ask_imbalance) > self.max_bid_ask_imbalance:
            results.append(
                (
                    RiskRule.LIQUIDITY_BID_ASK_IMBALANCE,
                    f"bid-ask imbalance {bid_ask_imbalance:.2f} exceeds {self.max_bid_ask_imbalance:.2f} limit",
                )
            )

        # OI change percentage (negative or too high)
        if oi_change_pct < self.min_oi_change:
            results.append(
                (
                    RiskRule.LIQUIDITY_OI_CHANGE,
                    f"OI change {oi_change_pct:.1f}% below {self.min_oi_change:.0f}% minimum",
                )
            )
        elif oi_change_pct > self.max_oi_change:
            results.append(
                (
                    RiskRule.LIQUIDITY_OI_CHANGE,
                    f"OI change {oi_change_pct:.1f}% exceeds {self.max_oi_change:.0f}% maximum",
                )
            )

        # Days to expiry
        if days_to_expiry > 0:
            if days_to_expiry < self.min_days_to_expiry:
                results.append(
                    (
                        RiskRule.LIQUIDITY_EXPIRY_TOO_CLOSE,
                        f"days to expiry {days_to_expiry:.1f} < {self.min_days_to_expiry:.1f} minimum",
                    )
                )
            elif days_to_expiry > self.max_days_to_expiry:
                results.append(
                    (
                        RiskRule.LIQUIDITY_EXPIRY_TOO_FAR,
                        f"days to expiry {days_to_expiry:.1f} > {self.max_days_to_expiry:.1f} maximum",
                    )
                )

        return results

    # ------------------------------------------------------------------
    # Capital / exposure check
    # ------------------------------------------------------------------

    def _check_capital(
        self, payload: Signal | dict[str, Any]
    ) -> tuple[bool, str | None]:
        """Validate capital / exposure within limits via CapitalManager.

        Uses estimated margin from payload metadata (or a default) and
        checks against all CapitalManager limits (daily loss, max positions,
        available capital, exposure cap).

        Returns (passed, reason) where reason is None if passed.
        """
        estimated_margin = 0.0
        estimated_exposure = 0.0
        if isinstance(payload, dict):
            estimated_margin = float(payload.get("estimated_margin") or 0.0)
            estimated_exposure = float(payload.get("estimated_exposure") or 0.0)
            # Fall back to metadata
            if estimated_margin == 0.0:
                meta = payload.get("metadata") or {}
                estimated_margin = float(meta.get("estimated_margin") or 0.0)
                estimated_exposure = float(meta.get("estimated_exposure") or 0.0)

        # If no estimate in payload, use risk-per-trade % of max_capital
        if estimated_margin <= 0:
            estimated_margin = self.capital_manager.max_capital * self.capital_manager.risk_per_trade_pct

        return self.capital_manager.can_allocate(estimated_margin, estimated_exposure)

    # ------------------------------------------------------------------
    # Main evaluate entry-point
    # ------------------------------------------------------------------

    def evaluate(self, payload: Signal | dict[str, Any]) -> dict[str, Any]:
        """Evaluate all risk checks and return structured decision.

        Pipeline: Signal -> Risk -> Approval / Block

        Returns a dict with keys:
          - approved (bool)
          - symbol, action
          - brain_score_ok, liquidity_ok, capital_ok
          - liquidity_checks (dict of raw values)
          - reasons (list of human-readable strings)
          - rejected_rules (list of RiskRule constants)
          - max_risk, max_exposure (float)
          - latency_ms (float)
        """
        _t0 = time.perf_counter()

        if isinstance(payload, dict):
            symbol = payload.get("symbol", "UNKNOWN")
            action = payload.get("action", "BUY")
            metadata = payload.get("metadata", {})
            if not isinstance(metadata, dict):
                metadata = {}
        else:
            symbol = payload.symbol
            action = payload.action
            metadata = getattr(payload, "metadata", {}) or {}

        # --- 0. Validate action is BUY or SELL ---
        valid_actions = {"BUY", "SELL"}
        action_upper = str(action or "").upper()
        action_valid = action_upper in valid_actions

        # --- 1. Check signal freshness ---
        fresh_ok, stale_reason = self._check_staleness(payload)

        # --- 2. Brain Score gate ---
        brain_ok, brain_reason = self._check_brain_score(payload)

        # --- 3. Check signal is meaningful ---
        strength = None
        if isinstance(payload, dict):
            strength = payload.get("strength")
        else:
            strength = getattr(payload, "strength", None)

        is_neutral = str(action or "").upper() in {"NEUTRAL", "HOLD"}
        strength_ok = True if strength is None else float(strength) > 0.0
        signal_ok = bool(symbol and action) and action_valid and (not is_neutral) and strength_ok

        # --- 4. Check liquidity and market conditions ---
        liquidity_checks = self._check_liquidity(metadata)
        liquidity_ok = len(liquidity_checks) == 0

        # --- 5. Check capital / exposure ---
        capital_ok, capital_reason = self._check_capital(payload)

        # --- Combine all checks ---
        approved = fresh_ok and brain_ok and signal_ok and liquidity_ok and capital_ok

        reasons: list[str] = []
        rejected_rules: list[str] = []

        # Build approval reason when all checks pass — useful for dashboard display
        approval_parts: list[str] = []

        if not action_valid:
            rule = RiskRule.INVALID_ACTION
            rejected_rules.append(rule)
            reasons.append(f"invalid action '{action}' — only BUY/SELL allowed")
        else:
            approval_parts.append("Action OK")

        if not fresh_ok:
            rule = RiskRule.STALE_SIGNAL
            rejected_rules.append(rule)
            reasons.append(stale_reason or "signal too old")
        else:
            approval_parts.append("Freshness OK")

        if not brain_ok:
            rule = RiskRule.BRAIN_SCORE_TOO_LOW
            rejected_rules.append(rule)
            reasons.append(brain_reason or "brain_score too low")
        else:
            approval_parts.append("Brain Score OK")

        if not signal_ok:
            rule = RiskRule.NEUTRAL_SIGNAL
            rejected_rules.append(rule)
            reasons.append("signal neutral or zero strength")
        else:
            approval_parts.append("Signal OK")

        if not liquidity_ok:
            for rule, reason in liquidity_checks:
                rejected_rules.append(rule)
                reasons.append(reason)
        else:
            approval_parts.append("Liquidity OK")

        if not capital_ok:
            rule = RiskRule.CAPITAL_ALLOCATION
            rejected_rules.append(rule)
            reasons.append(capital_reason or "capital limit exceeded")
        else:
            approval_parts.append("Capital OK")

        elapsed_ms = round((time.perf_counter() - _t0) * 1000.0, 3)

        return {
            "approved": approved,
            "approval_reason": "; ".join(approval_parts) if approved else None,
            "symbol": symbol,
            "action": action,
            "freshness_ok": fresh_ok,
            "brain_score_ok": brain_ok,
            "liquidity_ok": liquidity_ok,
            "capital_ok": capital_ok,
            "liquidity_checks": {
                "spread_pct": float(metadata.get("spread_pct", 0)),
                "volume": float(metadata.get("volume", 0)),
                "oi": float(metadata.get("oi", 0)),
                "slippage": float(metadata.get("slippage", 0)),
                "iv": float(metadata.get("iv", 0)),
                "gamma": float(metadata.get("gamma", 0)),
                "bid_ask_imbalance": float(metadata.get("bid_ask_imbalance", 0)),
                "oi_change_pct": float(metadata.get("oi_change_pct", 0)),
                "days_to_expiry": float(metadata.get("days_to_expiry", 0)),
            },
            "reasons": reasons,
            "rejected_rules": rejected_rules,
            "max_risk": self.capital_manager.max_capital * 0.02,
            "max_exposure": self.capital_manager.max_capital,
            "latency_ms": elapsed_ms,
        }