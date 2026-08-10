"""Risk engine — brain_score gate, liquidity validation, and capital checks for Layer 8."""

from __future__ import annotations

import datetime
import time
from typing import Any

from backend_v2.core.contracts import Signal
from backend_v2.core.rejection_rules import RiskRule

from backend_v2.layer19_capital.capital_engine import CapitalEngine
from backend_v2.layer19_capital.capital_result import CapitalAllocationResult


class RiskEngine:
    """Evaluate trade risk and decide whether a signal should proceed.

    Pipeline stage: Layer 7 Signal -> Layer 8 Risk -> Approval / Block

    Checks performed (in order):
      1. Brain score >= minimum threshold (55, stricter than Layer 7's 45)
      2. Signal strength / not neutral
      3. Liquidity: spread, volume, OI, IV, gamma, bid-ask imbalance, OI change, time to expiry
      4. Capital / exposure within limits

    Layer 8 is the RISK ORCHESTRATOR. It consumes the Layer 19
    ``CapitalAllocationResult`` (via ``CapitalEngine.allocate()``) and appends
    the risk-owned fields (risk_score, spread_ok, liquidity_ok, capital_ok,
    stoploss, approval). It NEVER computes capital allocation / position sizing.

    Returns structured rejection metadata with rule identifiers.
    """

    def __init__(
        self,
        capital_engine: CapitalEngine | None = None,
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

        # Layer 19 capital engine — Layer 8 consumes the typed allocation result.
        # Layer 8 no longer owns or computes any capital/allocation math.
        self.capital_engine = capital_engine or CapitalEngine()

        # Staleness threshold
        self.max_signal_age_seconds = 30.0

    # ------------------------------------------------------------------
    # Risk score (Layer 8 owned)
    # ------------------------------------------------------------------

    def _compute_risk_score(
        self,
        approved: bool,
        spread_pct: float,
        capital_allocation_percent: float | None,
        position_size: float | None,
    ) -> float:
        """Compute a 0-100 risk score owned by Layer 8.

        Never fabricates: if required values are unavailable, returns a
        neutral/unsafe score (0.0) rather than inventing a positive value.
        """
        if not approved:
            return 0.0
        score = 100.0
        # Penalize wide spreads.
        if spread_pct > 0:
            if spread_pct > self.max_spread_pct:
                score -= 40.0
            elif spread_pct > self.max_spread_pct / 2.0:
                score -= 15.0
        # Require real allocation values to keep a high score.
        if capital_allocation_percent is None or position_size is None:
            score -= 30.0
        return round(max(0.0, min(100.0, score)), 3)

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
    # Input trace_id extraction (Signal or dict contract)
    # ------------------------------------------------------------------
    @staticmethod
    def _extract_trace_id(payload: Signal | dict[str, Any]) -> str:
        """Safely extract the inbound trace_id from either input contract.

        The canonical ``Signal`` dataclass exposes ``trace_id`` as an
        attribute; legacy mapping/dict payloads expose it via ``.get()``.
        This helper never generates a new trace_id and preserves the exact
        pipeline-integrity semantics: an absent trace_id yields "" and is
        surfaced downstream exactly as before.
        """
        if isinstance(payload, dict):
            return str(payload.get("trace_id") or payload.get("decision_trace") or "")
        return str(getattr(payload, "trace_id", None) or getattr(payload, "decision_trace", None) or "")

    # ------------------------------------------------------------------
    # Capital / exposure check (consumes Layer 19 result — never computes)
    # ------------------------------------------------------------------

    @staticmethod
    def _check_capital(
        allocation: CapitalAllocationResult,
    ) -> tuple[bool, str | None]:
        """Validate the Layer 19 allocation is SUCCESS and within exposure.

        Pure consumption of the typed ``CapitalAllocationResult``. No capital
        math here — if Layer 19 could not compute an allocation (market closed,
        no live price, no capital, etc.) the check fails with the deferred
        status reason.

        Returns (passed, reason) where reason is None if passed.
        """
        if allocation.calculation_status != "SUCCESS":
            return False, (
                allocation.reason
                or f"capital allocation not computed ({allocation.calculation_status})"
            )

        # Exposure discipline is enforced by Layer 19 (capital_deployed clamped
        # to the ceiling). Layer 8 only re-verifies the invariant read-only.
        if (
            allocation.capital_deployed is not None
            and allocation.max_exposure is not None
            and allocation.capital_deployed > allocation.max_exposure
        ):
            return (
                False,
                f"capital_deployed {allocation.capital_deployed} exceeds max_exposure {allocation.max_exposure}",
            )
        return True, None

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
          - risk_score, spread_ok, stoploss (Layer 8 owned)
          - Layer 19 allocation projection (allocated_capital, capital_deployed,
            available_capital, capital_allocation_percent, position_size,
            risk_reward_ratio, ...)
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

        # --- 5. Consume the Layer 19 typed allocation FIRST (needed for the
        # capital gate and the risk-owned projection). Pure consumption. ---
        allocation: CapitalAllocationResult = self.capital_engine.allocate(
            metadata if isinstance(metadata, dict) else {},
            trace_id=self._extract_trace_id(payload),
            market_session=str(metadata.get("market_session") or "UNKNOWN"),
            symbol=str(symbol),
            action=str(action),
        )
        allocation_dict = allocation.to_dict()

        # --- 5b. Capital / exposure check (consumes the typed result) ---
        capital_ok, capital_reason = self._check_capital(allocation)

        # --- Combine all checks ---
        approved = fresh_ok and brain_ok and signal_ok and liquidity_ok and capital_ok

        # --- 5c. Risk-owned score (Layer 8) ---
        risk_score = self._compute_risk_score(
            approved=approved,
            spread_pct=float(metadata.get("spread_pct", 0)),
            capital_allocation_percent=allocation.capital_allocation_percent,
            position_size=allocation.position_size,
        )
        spread_ok = float(metadata.get("spread_pct", 0)) <= self.max_spread_pct

        # Stoploss owner = Layer 8 (risk); pull from payload if present else None
        stoploss = None
        if isinstance(payload, dict):
            stoploss = payload.get("stoploss") or payload.get("stop_loss")
        else:
            stoploss = getattr(payload, "stoploss", None) or getattr(payload, "stop_loss", None)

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

        result: dict[str, Any] = {
            "approved": approved,
            "approval_reason": "; ".join(approval_parts) if approved else None,
            "symbol": symbol,
            "action": action,
            "freshness_ok": fresh_ok,
            "brain_score_ok": brain_ok,
            "liquidity_ok": liquidity_ok,
            "capital_ok": capital_ok,
            "spread_ok": spread_ok,
            "risk_score": risk_score,
            "stoploss": stoploss,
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
            "max_risk": None,
            "max_exposure": allocation.max_exposure,
            "latency_ms": elapsed_ms,
        }
        # Merge Layer 19 allocation projection (Layer 8 never overwrites its own risk keys).
        result.update(allocation_dict)
        return result
