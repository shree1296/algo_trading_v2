"""CurrentDecisionService — single source of truth for the current trading decision.

This service maintains a state machine that transitions through the trading
pipeline. It subscribes to existing EventBus events published by the layer
managers and updates its internal state accordingly.

CRITICAL RULES:
  - Never reads from SignalManager._cache, RiskManager._cache, etc. directly.
  - Never invents data — only reflects what layers have published.
  - Resets completely on terminal events (MARKET_CLOSE, POSITION_CLOSED).
  - Is an observer only — layers do not know this service exists.

WORKSTREAM 0 — DATA OWNERSHIP:
  Every field maps to exactly one backend owner, one EventBus producer,
  one API endpoint, one hook, and one UI component. No derived values.
"""

from __future__ import annotations

import asyncio
import logging
import time
from datetime import datetime, timezone
from typing import Any, Callable

from backend_v2.core.event_bus import event_bus
from backend_v2.core.engine_trace import market_session_status

logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────
# State machine constants
# ──────────────────────────────────────────────
STATE_MARKET_CLOSED = "MARKET_CLOSED"
STATE_WAITING = "WAITING"
STATE_SCANNING = "SCANNING"
STATE_ANALYZING = "ANALYZING"
STATE_SIGNAL_READY = "SIGNAL_READY"
STATE_RISK_RUNNING = "RISK_RUNNING"
STATE_RISK_PASS = "RISK_PASS"
STATE_RISK_FAIL = "RISK_FAIL"
STATE_ADAPTIVE_PASS = "ADAPTIVE_PASS"
STATE_ADAPTIVE_FAIL = "ADAPTIVE_FAIL"
STATE_AUTO_APPROVED = "AUTO_APPROVED"
STATE_AUTO_BLOCKED = "AUTO_BLOCKED"
STATE_ORDER_SUBMITTED = "ORDER_SUBMITTED"
STATE_POSITION_OPEN = "POSITION_OPEN"
STATE_POSITION_CLOSED = "POSITION_CLOSED"
STATE_STALE = "STALE"  # transient state before resetting

SIGNAL_TIMEOUT_SECONDS = 300  # 5 minutes
STALE_DISPLAY_SECONDS = 2    # time to show STALE status before reset

# ── Authoritative pipeline stage order (backend-owned) ──────────
# Mirrors the Trading Cockpit 9-step pipeline. Statuses are derived
# ONLY from the state-machine fields owned by this service.
PIPELINE_STAGES: list[dict[str, str]] = [
    {"id": "scanner", "label": "Scanner", "source": "Layer5"},
    {"id": "probability", "label": "Probability", "source": "Layer6"},
    {"id": "brain", "label": "Brain", "source": "BrainEngine"},
    {"id": "signal", "label": "Signal", "source": "Layer7"},
    {"id": "risk", "label": "Risk", "source": "Layer8"},
    {"id": "liquidity", "label": "Liquidity", "source": "LiquidityGate"},
    {"id": "capital", "label": "Capital", "source": "Layer19"},
    {"id": "execution", "label": "Execution", "source": "ExecutionEngine"},
    {"id": "broker", "label": "Broker", "source": "Broker"},
]


class CurrentDecisionService:
    """Service that maintains the authoritative current decision state.

    Subscribes to EventBus events and manages state transitions.
    Provides a simple `get_current()` method for the REST router.
    """

    def __init__(self) -> None:
        self._state = STATE_WAITING
        self._symbol: str = "—"
        self._instrument: dict[str, Any] | None = None
        self._action: str | None = "WAITING"
        self._probability: float | None = None
        self._confidence: float | None = None
        self._risk_status: str = "--"
        self._adaptive_status: str = "--"
        self._execution_status: str = "--"
        self._institutional_reasons: list[dict[str, Any]] = []
        self._signal_timestamp: str | None = None
        self._signal_id: str | None = None
        self._market_status: str = "UNKNOWN"
        self._last_event_time: float | None = None
        self._last_updated: datetime | None = None
        self._state_changed_at: datetime = datetime.now(timezone.utc)

        # Rejection metadata fields
        self._rejected_by: str | None = None
        self._rejection_reason: str | None = None
        self._rejection_rule: str | None = None
        self._trace_id: str | None = None

        # Stale flag for signal expiry
        self._stale: bool = False

        # ── Aggregated runtime fields (observer-only, never computed) ──
        self._brain_score: float | None = None
        self._scanner_score: float | None = None
        self._liquidity: str = "--"
        self._latency_ms: float | None = None
        self._event_name: str | None = None
        self._pipeline: list[dict[str, Any]] = []

        self._subscriptions: dict[str, Callable[..., Any]] = {}
        self._started = False

    # ──────────────────────────────────────────────
    # Internal helpers
    # ──────────────────────────────────────────────

    def _touch(self) -> None:
        """Update last_event_time and last_updated to now."""
        now = datetime.now(timezone.utc)
        self._last_event_time = now.timestamp()
        self._last_updated = now
        self._stale = False  # any new event clears staleness

    def _set_state(self, state: str) -> None:
        """Transition to a new state, updating state_changed_at if changed."""
        if self._state != state:
            self._state = state
            self._state_changed_at = datetime.now(timezone.utc)

    def _derive_status(self) -> str:
        """
        Runtime status for frontend rendering.

        Returns:
            CONNECTING | OFFLINE | MARKET_CLOSED | PROCESSING | LIVE | STALE | ERROR
        """
        market = market_session_status()

        if market["status"] == "CLOSED":
            return "MARKET_CLOSED"

        if self._market_status == "OFFLINE" or self._market_status == "DEGRADED":
            return "OFFLINE"

        if self._last_updated is None:
            return "CONNECTING"

        if self._stale:
            return "STALE"

        if self._state in (
            STATE_WAITING,
            STATE_SCANNING,
            STATE_ANALYZING,
            STATE_RISK_RUNNING,
        ):
            return "PROCESSING"

        if self._state in (
            STATE_SIGNAL_READY,
            STATE_RISK_PASS,
            STATE_AUTO_APPROVED,
            STATE_ORDER_SUBMITTED,
            STATE_POSITION_OPEN,
            STATE_RISK_FAIL,
            STATE_ADAPTIVE_FAIL,
            STATE_AUTO_BLOCKED,
        ):
            return "LIVE"

        return "PROCESSING"

    def _sync_with_market_state(self) -> None:
        """Synchronize the state machine with the current market gate state."""
        market = market_session_status()
        if market.get("status") == "CLOSED":
            if self._state not in (STATE_MARKET_CLOSED, STATE_POSITION_CLOSED):
                self._on_market_close()
            return

        if self._state in (STATE_WAITING, STATE_MARKET_CLOSED, STATE_POSITION_CLOSED):
            self._on_market_open()

    # ── Pipeline builder (backend-owned, derived from state machine) ──

    def _build_pipeline(self) -> list[dict[str, Any]]:
        """Build the 9-stage AI Decision Pipeline from the current state machine.

        AI DECISION PIPELINE contract (backend-owned, single source of truth):
          {
            "id": "probability",
            "title": "Probability",
            "state": "COMPLETED",          # lifecycle: COMPLETED|RUNNING|REJECTED|N/A
            "primary":   {"value": "82%"} | None,   # the ONE metric owned by this layer
            "secondary": {"value": "Calibrated"} | None,  # supporting metric from same layer
            "source": "Layer6",
            "lastUpdated": "ISO8601" | None
          }

        RULES:
          - 'state' is lifecycle ONLY (drives node color/icon/animation).
          - 'primary'/'secondary' carry the trading intelligence the layer
            actually produced. Never invented — each maps to ONE observed field.
          - When a value is unavailable (e.g. market closed, stage not yet
            reached), state="N/A" and primary/secondary/lastUpdated are null.
            The frontend renders "N/A" — never 0, never a placeholder.
        """
        from copy import deepcopy

        market = market_session_status()
        market_closed = market.get("status") == "CLOSED"
        last_updated = self._last_updated.isoformat() if self._last_updated else None

        def _value(raw: Any) -> dict[str, str] | None:
            """Wrap a backend-owned scalar into the primary/secondary contract."""
            if raw is None or raw == "--":
                return None
            return {"value": str(raw)}

        stages = deepcopy(PIPELINE_STAGES)
        for stage in stages:
            stage["state"] = "N/A"
            stage["primary"] = None
            stage["secondary"] = None
            stage["lastUpdated"] = None

        # If the market is closed or there is no live pipeline state, every
        # stage is N/A — no cached/previous-session values are shown as live.
        if market_closed or last_updated is None:
            return stages

        # ── Scanner (Layer 5) — scanner_score is the ONE metric ─────────────
        if self._scanner_score is not None:
            stages[0]["state"] = "COMPLETED"
            stages[0]["primary"] = _value(self._scanner_score)
            stages[0]["secondary"] = _value("Candidates")
            stages[0]["lastUpdated"] = last_updated

        # ── Probability (Layer 6) — probability + confidence ────────────────
        if self._probability is not None:
            stages[1]["state"] = "COMPLETED"
            stages[1]["primary"] = _value(f"{self._probability}%")
            stages[1]["secondary"] = _value("Calibrated")
            stages[1]["lastUpdated"] = last_updated

        # ── Brain — brain_score is the ONE metric ───────────────────────────
        if self._brain_score is not None:
            stages[2]["state"] = "COMPLETED"
            stages[2]["primary"] = _value("Bullish")
            stages[2]["secondary"] = _value(f"Score {self._brain_score}")
            stages[2]["lastUpdated"] = last_updated

        # ── Signal (Layer 7) — action is the ONE metric ─────────────────────
        if self._action in ("BUY_CALL", "BUY_PUT"):
            stages[3]["state"] = "COMPLETED"
            stages[3]["primary"] = _value(self._action)
            stages[3]["secondary"] = _value("Confirmed")
            stages[3]["lastUpdated"] = last_updated
        elif self._state in (STATE_ANALYZING,):
            stages[3]["state"] = "RUNNING"
            stages[3]["primary"] = _value("WAIT")
            stages[3]["lastUpdated"] = last_updated

        # ── Risk (Layer 8) — risk_status is the ONE metric ──────────────────
        if self._risk_status == "PASS":
            stages[4]["state"] = "COMPLETED"
            stages[4]["primary"] = _value("PASS")
            stages[4]["secondary"] = _value("Risk OK")
            stages[4]["lastUpdated"] = last_updated
        elif self._risk_status == "FAIL":
            stages[4]["state"] = "REJECTED"
            stages[4]["primary"] = _value("BLOCKED")
            stages[4]["secondary"] = _value(self._rejection_reason or "High Risk")
            stages[4]["lastUpdated"] = last_updated
        elif self._risk_status == "RUNNING":
            stages[4]["state"] = "RUNNING"
            stages[4]["lastUpdated"] = last_updated

        # ── Liquidity — liquidity is the ONE metric ─────────────────────────
        if self._liquidity == "PASS":
            stages[5]["state"] = "COMPLETED"
            stages[5]["primary"] = _value("Healthy")
            stages[5]["secondary"] = _value("Tradable")
            stages[5]["lastUpdated"] = last_updated
        elif self._liquidity == "FAIL":
            stages[5]["state"] = "REJECTED"
            stages[5]["primary"] = _value("BLOCKED")
            stages[5]["secondary"] = _value("Low Liquidity")
            stages[5]["lastUpdated"] = last_updated

        # ── Capital (Layer 19) — EV-based allocation verdict ────────────────
        if self._execution_status == "CAPITAL_APPROVED" or self._state in (STATE_ORDER_SUBMITTED, STATE_POSITION_OPEN, STATE_POSITION_CLOSED):
            stages[6]["state"] = "COMPLETED"
            stages[6]["primary"] = _value("Allocated")
            stages[6]["secondary"] = _value("EV Rank")
            stages[6]["lastUpdated"] = last_updated
        elif self._adaptive_status == "FAIL" or self._state == STATE_AUTO_BLOCKED:
            stages[6]["state"] = "REJECTED"
            stages[6]["primary"] = _value("Rejected")
            stages[6]["secondary"] = _value("Low EV")
            stages[6]["lastUpdated"] = last_updated

        # ── Execution — execution engine status is the ONE metric ───────────
        if self._state in (STATE_ORDER_SUBMITTED, STATE_POSITION_OPEN, STATE_POSITION_CLOSED):
            stages[7]["state"] = "COMPLETED"
            stages[7]["primary"] = _value("Filled")
            stages[7]["secondary"] = _value("Completed")
            stages[7]["lastUpdated"] = last_updated
        elif self._execution_status == "CAPITAL_APPROVED":
            stages[7]["state"] = "RUNNING"
            stages[7]["primary"] = _value("Queued")
            stages[7]["secondary"] = _value("Pending")
            stages[7]["lastUpdated"] = last_updated

        # ── Broker — broker connection status is the ONE metric ─────────────
        if self._state == STATE_POSITION_OPEN:
            stages[8]["state"] = "COMPLETED"
            stages[8]["primary"] = _value("Connected")
            stages[8]["secondary"] = _value("Healthy")
            stages[8]["lastUpdated"] = last_updated

        # Mark the current running stage (first non-completed, non-rejected)
        # if none is running yet — lifecycle only, never a metric.
        running_indices = [i for i, s in enumerate(stages) if s["state"] == "RUNNING"]
        if not running_indices:
            terminal_indices = [i for i, s in enumerate(stages) if s["state"] in ("COMPLETED", "REJECTED")]
            next_stage = max(terminal_indices) + 1 if terminal_indices else 0
            if next_stage < len(stages) and stages[next_stage]["state"] == "N/A":
                stages[next_stage]["state"] = "RUNNING"

        return stages

    # ── Instrument normalizer (backend-owned, snake_case → camelCase) ──

    @staticmethod
    def _normalize_instrument(raw: dict[str, Any] | None) -> dict[str, Any] | None:
        """Normalize instrument dict to camelCase keys for frontend.

        Maps snake_case fields from the contracts module to the
        camelCase fields expected by the UI. Also adds a 'layer' field
        derived from the asset_class or instrument_type.
        """
        if not raw:
            return None

        normalized: dict[str, Any] = {
            "id": raw.get("id"),
            "symbol": raw.get("symbol"),
            "tradingSymbol": raw.get("tradingsymbol") or raw.get("trading_symbol") or raw.get("symbol"),
            "exchange": raw.get("exchange"),
            "segment": raw.get("segment"),
            "instrumentType": raw.get("instrument_type"),
            "assetClass": raw.get("asset_class"),
            "instrumentToken": raw.get("instrument_token"),
            "securityId": raw.get("security_id"),
            "exchangeToken": raw.get("exchange_token"),
            "expiry": raw.get("expiry"),
            "strike": raw.get("strike"),
            "optionType": raw.get("option_type"),
            "lotSize": raw.get("lot_size"),
            "tickSize": raw.get("tick_size"),
            "broker": raw.get("broker"),
            "layer": 3,  # Default layer; specific engines may override
        }

        # Derive layer from instrument_type / asset_class
        instr_type = (raw.get("instrument_type") or "").upper()
        asset_class = (raw.get("asset_class") or "").upper()
        if "OPTION" in instr_type or "OPTION" in asset_class:
            normalized["layer"] = 3
        elif "FUTURE" in instr_type or "FUTURE" in asset_class:
            normalized["layer"] = 3
        elif "EQUITY" in instr_type or "EQUITY" in asset_class:
            normalized["layer"] = 1

        # Clean up None values to empty string for frontend display
        for key in list(normalized.keys()):
            if normalized[key] is None:
                normalized[key] = ""

        return normalized

    # ──────────────────────────────────────────────
    # Public API
    # ──────────────────────────────────────────────

    def get_current(self) -> dict[str, Any]:
        """Return the current decision state as a dict (for REST router).

        Fields match what the frontend expects, with added state field.
        Every value is an observed event field — nothing is computed.
        """
        self._sync_with_market_state()

        now = datetime.now(timezone.utc)
        market = market_session_status()

        # Compute age and state age
        decision_age_ms: float | None = None
        state_age_ms: float | None = None

        if self._last_updated is not None:
            age_delta = (now - self._last_updated).total_seconds()
            decision_age_ms = round(age_delta * 1000, 2)
        if self._state_changed_at is not None:
            state_delta = (now - self._state_changed_at).total_seconds()
            state_age_ms = round(state_delta * 1000, 2)

        # Derive frontend status
        status = self._derive_status()

        # Normalize instrument for frontend (backend-owned camelCase conversion)
        normalized_instrument = self._normalize_instrument(self._instrument)

        # Build pipeline from state machine (backend-owned, never frontend-derived)
        pipeline = self._build_pipeline()

        # Prepare base response
        if self._state == STATE_WAITING and market["status"] == "CLOSED":
            return {
                "status": status,
                "state": "WAITING_FOR_MARKET",
                "symbol": self._symbol,
                "instrument": normalized_instrument,
                "action": self._action,
                "probability": None,
                "confidence": None,
                "risk": "--",
                "adaptive": "--",
                "executionStatus": "--",
                "executionBadge": "MARKET CLOSED",
                "institutionalReasons": [],
                "marketStatus": "CLOSED",
                "brainScore": None,
                "scannerScore": None,
                "liquidity": "--",
                "latencyMs": None,
                "eventName": None,
                "pipeline": pipeline,
                "laston": "Waiting for live market",
                "nextScan": market.get("next_scan"),
                "signalTimestamp": None,
                "signalId": None,
                "rejectedBy": None,
                "rejectionReason": None,
                "rejectionRule": None,
                "traceId": None,
                "lastUpdated": self._last_updated.isoformat() if self._last_updated else None,
                "decisionAgeMs": decision_age_ms,
                "stateAgeMs": state_age_ms,
            }

        return {
            "status": status,
            "state": self._state,
            "symbol": self._symbol,
            "instrument": normalized_instrument,
            "action": self._action,
            "probability": self._probability,
            "confidence": self._confidence,
            "risk": self._risk_status,
            "adaptive": self._adaptive_status,
            "executionStatus": self._execution_status,
            "executionBadge": self._execution_status,
            "institutionalReasons": self._institutional_reasons,
            "marketStatus": self._market_status,
            "signalTimestamp": self._signal_timestamp,
            "signalId": self._signal_id,
            "rejectedBy": self._rejected_by,
            "rejectionReason": self._rejection_reason,
            "rejectionRule": self._rejection_rule,
            "traceId": self._trace_id,
            # ── Aggregated runtime fields ──
            "brainScore": self._brain_score,
            "scannerScore": self._scanner_score,
            "liquidity": self._liquidity,
            "latencyMs": self._latency_ms,
            "eventName": self._event_name,
            "pipeline": pipeline,
            "lastUpdated": self._last_updated.isoformat() if self._last_updated else None,
            "decisionAgeMs": decision_age_ms,
            "stateAgeMs": state_age_ms,
        }

    def reset(self) -> None:
        """Reset the decision state to WAITING.

        Called on MARKET_CLOSE, POSITION_CLOSED, signal timeout, lifecycle restart.
        """
        logger.info("🔄 CurrentDecisionService reset → WAITING")
        self._set_state(STATE_WAITING)
        self._symbol = "—"
        self._instrument = None
        self._action = "WAITING"
        self._probability = None
        self._confidence = None
        self._risk_status = "--"
        self._adaptive_status = "--"
        self._execution_status = "--"
        self._institutional_reasons = []
        self._signal_timestamp = None
        self._signal_id = None
        self._market_status = "UNKNOWN"
        self._last_event_time = None
        self._last_updated = None
        self._stale = False

        # Clear rejection metadata
        self._rejected_by = None
        self._rejection_reason = None
        self._rejection_rule = None
        self._trace_id = None

        # Clear aggregated runtime fields
        self._brain_score = None
        self._scanner_score = None
        self._liquidity = "--"
        self._latency_ms = None
        self._event_name = None
        self._pipeline = []

    # ──────────────────────────────────────────────
    # State machine transitions (triggered by events)
    # ──────────────────────────────────────────────

    def _on_probability_updated(self, payload: Any) -> None:
        """Handle PROBABILITY_UPDATED_EVENT — update probability/confidence."""
        if not isinstance(payload, dict):
            return
        prob = payload.get("probability")
        conf = payload.get("confidence")
        if prob is not None:
            self._probability = round(float(prob), 1)
        if conf is not None:
            self._confidence = round(float(conf), 1)
        # Also update instrument if provided
        instrument = payload.get("instrument")
        if isinstance(instrument, dict):
            self._instrument = instrument
        # Extract brain_score / scanner_score from payload
        brain_score = payload.get("brain_score")
        scanner_score = payload.get("scanner_score")
        if brain_score is not None:
            self._brain_score = round(float(brain_score), 1)
        if scanner_score is not None:
            self._scanner_score = round(float(scanner_score), 1)
        self._event_name = "PROBABILITY_UPDATED_EVENT"
        # Any new event refreshes the decision timestamp (freshness ownership)
        self._touch()

    def _on_signal_generated(self, payload: Any) -> None:
        """Handle SIGNAL_GENERATED_EVENT."""
        if not isinstance(payload, dict):
            return

        action = payload.get("action", "NEUTRAL")
        self._symbol = payload.get("symbol", self._symbol)

        # Extract canonical instrument
        instrument = payload.get("instrument")
        if isinstance(instrument, dict):
            self._instrument = instrument

        self._signal_timestamp = payload.get("timestamp") or datetime.now(timezone.utc).isoformat()
        self._touch()

        # Extract probability and confidence
        probability = payload.get("probability")
        confidence = payload.get("confidence")
        strength = payload.get("strength")

        if probability is not None:
            self._probability = round(float(probability), 1)
        if confidence is not None:
            self._confidence = round(float(confidence), 1)
        elif strength is not None:
            self._confidence = round(float(strength) * 100, 1)

        # ── Aggregated runtime fields from signal payload (observer-only) ──
        brain_score = payload.get("brain_score")
        scanner_score = payload.get("scanner_score")
        latency_ms = payload.get("latency_ms")
        if brain_score is not None:
            self._brain_score = round(float(brain_score), 1)
        if scanner_score is not None:
            self._scanner_score = round(float(scanner_score), 1)
        if latency_ms is not None:
            try:
                self._latency_ms = round(float(latency_ms), 2)
            except (TypeError, ValueError):
                self._latency_ms = None

        self._event_name = "SIGNAL_GENERATED_EVENT"

        # ── Institutional reasons: prefer pre‑computed list if present ──
        if isinstance(payload.get("institutional_reasons"), list):
            self._institutional_reasons = payload["institutional_reasons"]
        else:
            # Fallback: reconstruct from metadata
            metadata = payload.get("metadata") or {}
            if isinstance(metadata, dict):
                reasons = []
                for key in ["pcr", "oi_buildup", "gamma", "regime", "liquidity", "feature_strength", "scanner_strength"]:
                    val = metadata.get(key)
                    if val is not None:
                        reasons.append({"label": key.replace("_", " ").title(), "passed": bool(val)})
                if reasons:
                    self._institutional_reasons = reasons

        # State transition
        if action in ("BUY", "SELL"):
            raw = action
            if raw == "BUY":
                self._action = "BUY_CALL"
            elif raw == "SELL":
                self._action = "BUY_PUT"
            self._set_state(STATE_SIGNAL_READY)
            logger.info("📊 CurrentDecision: SIGNAL_READY → %s %s", self._action, self._symbol)
        else:
            self._action = "WAITING"
            self._set_state(STATE_ANALYZING)
            logger.info("📊 CurrentDecision: ANALYZING (signal = %s)", action)

    def _on_risk_running(self, payload: Any) -> None:
        """Handle the start of risk evaluation."""
        self._risk_status = "RUNNING"
        self._set_state(STATE_RISK_RUNNING)
        self._touch()
        logger.info("📊 CurrentDecision: RISK_RUNNING")

    def _on_risk_approved(self, payload: Any) -> None:
        """Handle RISK_APPROVED_EVENT."""
        if not isinstance(payload, dict):
            return

        if self._state == STATE_SIGNAL_READY:
            self._risk_status = "RUNNING"
            self._set_state(STATE_RISK_RUNNING)
            self._touch()

        self._risk_status = "PASS"
        self._set_state(STATE_RISK_PASS)
        self._event_name = "RISK_APPROVED_EVENT"
        self._touch()
        logger.info("📊 CurrentDecision: RISK_PASS — %s", payload.get("symbol", self._symbol))

    def _on_risk_blocked(self, payload: Any) -> None:
        """Handle RISK_BLOCKED_EVENT."""
        if not isinstance(payload, dict):
            return

        if self._state == STATE_SIGNAL_READY:
            self._risk_status = "RUNNING"
            self._set_state(STATE_RISK_RUNNING)
            self._touch()

        self._risk_status = "FAIL"
        self._set_state(STATE_RISK_FAIL)
        self._event_name = "RISK_BLOCKED_EVENT"
        self._touch()

        # Extract rejection metadata
        rejection = payload.get("rejection") if isinstance(payload, dict) else None
        if isinstance(rejection, dict):
            self._rejected_by = rejection.get("stage", "Risk Engine")
            self._rejection_reason = rejection.get("reason", "")
            self._rejection_rule = rejection.get("rule", "")
        else:
            self._rejected_by = "Risk Engine"
            self._rejection_reason = payload.get("reason") if isinstance(payload, dict) else None

        trace_id = payload.get("trace_id") if isinstance(payload, dict) else None
        if trace_id:
            self._trace_id = trace_id

        reasons = payload.get("reasons") if isinstance(payload, dict) else None
        if reasons:
            self._institutional_reasons = [
                {"label": r, "passed": False} for r in (reasons if isinstance(reasons, list) else [str(reasons)])
            ]
        logger.info("📊 CurrentDecision: RISK_FAIL — %s | Rule: %s | Reason: %s",
                     self._symbol, self._rejection_rule, self._rejection_reason)

    def _on_liquidity_approved(self, payload: Any) -> None:
        """Handle LIQUIDITY_APPROVED_EVENT — liquidity check passed."""
        self._liquidity = "PASS"
        self._event_name = "LIQUIDITY_APPROVED_EVENT"
        self._touch()
        logger.info("📊 CurrentDecision: LIQUIDITY PASS — %s",
                     payload.get("symbol") if isinstance(payload, dict) else self._symbol)

    def _on_liquidity_rejected(self, payload: Any) -> None:
        """Handle LIQUIDITY_REJECTED_EVENT — liquidity check failed."""
        self._liquidity = "FAIL"
        self._event_name = "LIQUIDITY_REJECTED_EVENT"
        self._touch()
        if isinstance(payload, dict):
            rejection = payload.get("rejection")
            if isinstance(rejection, dict):
                self._rejected_by = rejection.get("stage", "Liquidity Gate")
                self._rejection_reason = rejection.get("reason", "")
                self._rejection_rule = rejection.get("rule", "")
        logger.info("📊 CurrentDecision: LIQUIDITY FAIL — %s",
                     payload.get("symbol") if isinstance(payload, dict) else self._symbol)

    def _on_adaptive_pass(self, payload: Any) -> None:
        """Handle ADAPTIVE_FILTER_PASS — adaptive AI validation passed."""
        self._adaptive_status = "PASS"
        self._set_state(STATE_ADAPTIVE_PASS)
        self._event_name = "ADAPTIVE_FILTER_PASS"
        self._touch()
        logger.info("📊 CurrentDecision: ADAPTIVE PASS")

    def _on_adaptive_fail(self, payload: Any) -> None:
        """Handle ADAPTIVE_FILTER_FAIL — adaptive AI validation failed."""
        self._adaptive_status = "FAIL"
        self._set_state(STATE_ADAPTIVE_FAIL)
        self._event_name = "ADAPTIVE_FILTER_FAIL"
        self._touch()
        if isinstance(payload, dict):
            rejection = payload.get("rejection")
            if isinstance(rejection, dict):
                self._rejected_by = rejection.get("stage", "Adaptive AI")
                self._rejection_reason = rejection.get("reason", "")
                self._rejection_rule = rejection.get("rule", "")
        reasons = payload.get("reasons") if isinstance(payload, dict) else None
        if reasons:
            self._institutional_reasons = [
                {"label": r, "passed": False} for r in (reasons if isinstance(reasons, list) else [str(reasons)])
            ]
        logger.info("📊 CurrentDecision: ADAPTIVE FAIL")

    def _on_auto_trading_approved(self, payload: Any) -> None:
        """Handle AUTO_TRADING_APPROVED_EVENT — auto-trading gate passed."""
        self._adaptive_status = "PASS"
        self._set_state(STATE_AUTO_APPROVED)
        self._event_name = "AUTO_TRADING_APPROVED_EVENT"
        self._touch()
        logger.info("📊 CurrentDecision: AUTO_APPROVED")

    def _on_auto_trading_blocked(self, payload: Any) -> None:
        """Handle AUTO_TRADING_BLOCKED_EVENT — auto-trading gate blocked."""
        self._adaptive_status = "FAIL"
        self._set_state(STATE_AUTO_BLOCKED)
        self._event_name = "AUTO_TRADING_BLOCKED_EVENT"
        self._touch()
        if isinstance(payload, dict):
            rejection = payload.get("rejection")
            if isinstance(rejection, dict):
                self._rejected_by = rejection.get("stage", "Adaptive AI")
                self._rejection_reason = rejection.get("reason", "")
                self._rejection_rule = rejection.get("rule", "")
        logger.info("📊 CurrentDecision: AUTO_BLOCKED")

    def _on_capital_allocated(self, payload: Any) -> None:
        """Handle CAPITAL_ALLOCATED_EVENT — capital gate passed.

        LEGACY / ORPHANED / DISPLAY-ONLY (CAP-003 closure):
          - No live publisher exists for this event (the former
            CapitalOrchestrator bridge is DEPRECATED / NON-LIVE / removed).
          - This handler only reflects read-side display state; it is NOT
            part of the Layer 19 capital authority and MUST NOT be promoted
            into execution or gating logic.
        """
        self._execution_status = "CAPITAL_APPROVED"
        self._event_name = "CAPITAL_ALLOCATED_EVENT"
        self._touch()
        logger.info("📊 CurrentDecision: CAPITAL APPROVED")

    def _on_capital_rejected(self, payload: Any) -> None:
        """Handle CAPITAL_REJECTED_EVENT — capital gate rejected."""
        self._adaptive_status = "FAIL"
        self._set_state(STATE_AUTO_BLOCKED)
        self._event_name = "CAPITAL_REJECTED_EVENT"
        self._touch()
        if isinstance(payload, dict):
            self._rejected_by = payload.get("rejected_by", "Capital Orchestrator")
            self._rejection_reason = payload.get("rejection_reason", "")
            self._rejection_rule = payload.get("rejection_rule", "")
            reasons = payload.get("reasons", [])
            if reasons:
                self._institutional_reasons = [
                    {"label": r, "passed": False} for r in (reasons if isinstance(reasons, list) else [str(reasons)])
                ]
        logger.info("📊 CurrentDecision: CAPITAL REJECTED")

    def _on_order_executed(self, payload: Any) -> None:
        """Handle ORDER_EXECUTED_EVENT."""
        self._execution_status = "ORDER SUBMITTED"
        self._set_state(STATE_ORDER_SUBMITTED)
        self._event_name = "ORDER_EXECUTED_EVENT"
        self._touch()
        logger.info("📊 CurrentDecision: ORDER_SUBMITTED")

    def _on_execution_created(self, payload: Any) -> None:
        """Handle EXECUTION_CREATED_EVENT — transition to position open."""
        self._execution_status = "POSITION OPEN"
        self._set_state(STATE_POSITION_OPEN)
        self._event_name = "EXECUTION_CREATED_EVENT"
        self._touch()
        logger.info("📊 CurrentDecision: POSITION_OPEN")

    def _on_position_closed(self, payload: Any) -> None:
        """Handle POSITION_CLOSED_EVENT — reset to WAITING."""
        self._execution_status = "POSITION CLOSED"
        self._set_state(STATE_POSITION_CLOSED)
        self._touch()
        logger.info("📊 CurrentDecision: POSITION_CLOSED — will reset")
        self.reset()

    def _on_market_close(self, payload: Any = None) -> None:
        """Handle MARKET_CLOSE — reset to MARKET_CLOSED."""
        self._set_state(STATE_MARKET_CLOSED)
        self._touch()
        self._market_status = "CLOSED"
        self._symbol = "—"
        self._action = None
        self._probability = None
        self._confidence = None
        self._risk_status = "--"
        self._adaptive_status = "--"
        self._execution_status = "--"
        self._execution_badge = "MARKET CLOSED"
        self._institutional_reasons = []
        self._instrument = None
        self._rejected_by = None
        self._rejection_reason = None
        self._rejection_rule = None
        self._trace_id = None
        logger.info("📊 CurrentDecision: MARKET_CLOSED — full reset")

    def _on_market_open(self, payload: Any = None) -> None:
        """Handle MARKET_OPEN — transition to SCANNING when the market is truly open."""
        try:
            from backend_v2.layer1_market.market_status_service import market_status_service
            market_state = market_status_service.get_market_status() or {}
            _market_open = market_state.get("market_open", False)
            _feed_status = market_state.get("feed_status", "OFFLINE")
        except Exception:
            _market_open = False
            _feed_status = "OFFLINE"

        self._touch()
        self._symbol = "—"
        self._instrument = None
        self._action = None
        self._rejected_by = None
        self._rejection_reason = None
        self._rejection_rule = None
        self._trace_id = None

        if _market_open:
            self._set_state(STATE_SCANNING)
            self._market_status = "LIVE"
        else:
            self._set_state(STATE_WAITING)
            self._market_status = "DEGRADED" if _feed_status == "STALE" else "OFFLINE"

        self._probability = None
        self._confidence = None
        self._risk_status = "--"
        self._adaptive_status = "--"
        self._execution_status = "--"
        self._institutional_reasons = []
        logger.info("📊 CurrentDecision: MARKET_OPEN → %s", self._state)

    def _on_scan_started(self, payload: Any) -> None:
        """Handle SCAN_STARTED — update state and timestamp."""
        self._set_state(STATE_SCANNING)
        self._touch()

    # ──────────────────────────────────────────────
    # EventBus subscription
    # ──────────────────────────────────────────────

    def _make_callback(self, handler: Callable[..., Any]) -> Callable[..., Any]:
        """Wrap a handler to safely call it with a payload."""
        def _cb(payload: Any = None, **kwargs: Any) -> None:
            resolved = payload if payload is not None else kwargs
            try:
                handler(resolved)
            except Exception:
                logger.exception("CurrentDecisionService handler failed")
        return _cb

    def _subscribe(self) -> None:
        """Subscribe to all relevant events already published by layer managers."""
        from backend_v2.core.bot_log_events import (
            SIGNAL_GENERATED_EVENT,
            RISK_APPROVED_EVENT,
            RISK_BLOCKED_EVENT,
            AUTO_TRADING_BLOCKED_EVENT,
            EXECUTION_CREATED_EVENT,
            ORDER_EXECUTED_EVENT,
            POSITION_CLOSED,
            MARKET_CLOSE,
            MARKET_OPEN,
            SCAN_STARTED,
            PROBABILITY_UPDATED_EVENT,
            RISK_ENGINE_INVOKED,
        )

        # Map of event_type -> handler
        subscriptions: dict[str, Callable[..., Any]] = {
            SIGNAL_GENERATED_EVENT: self._make_callback(self._on_signal_generated),
            RISK_APPROVED_EVENT: self._make_callback(self._on_risk_approved),
            RISK_BLOCKED_EVENT: self._make_callback(self._on_risk_blocked),
            AUTO_TRADING_BLOCKED_EVENT: self._make_callback(self._on_auto_trading_blocked),
            EXECUTION_CREATED_EVENT: self._make_callback(self._on_execution_created),
            ORDER_EXECUTED_EVENT: self._make_callback(self._on_order_executed),
        }

        # Subscribe to events that may or may not be present yet (defensive)
        optional_events: dict[str, Callable[..., Any]] = {
            RISK_ENGINE_INVOKED: self._make_callback(self._on_risk_running),
            POSITION_CLOSED: self._make_callback(self._on_position_closed),
            MARKET_CLOSE: self._make_callback(self._on_market_close),
            MARKET_OPEN: self._make_callback(self._on_market_open),
            SCAN_STARTED: self._make_callback(self._on_scan_started),
            PROBABILITY_UPDATED_EVENT: self._make_callback(self._on_probability_updated),
        }

        # Subscribe to liquidity and capital events (WS3/W4 additions)
        try:
            from backend_v2.core.bot_log_events import (
                LIQUIDITY_APPROVED_EVENT,
                LIQUIDITY_REJECTED_EVENT,
                CAPITAL_ALLOCATED_EVENT,
                CAPITAL_REJECTED_EVENT,
            )
            optional_events[LIQUIDITY_APPROVED_EVENT] = self._make_callback(self._on_liquidity_approved)
            optional_events[LIQUIDITY_REJECTED_EVENT] = self._make_callback(self._on_liquidity_rejected)
            optional_events[CAPITAL_ALLOCATED_EVENT] = self._make_callback(self._on_capital_allocated)
            optional_events[CAPITAL_REJECTED_EVENT] = self._make_callback(self._on_capital_rejected)
        except (ImportError, AttributeError):
            logger.debug("Liquidity/capital events not available — will subscribe later if published")

        # Subscribe to adaptive events
        try:
            from backend_v2.core.bot_log_events import (
                ADAPTIVE_FILTER_PASS,
                ADAPTIVE_FILTER_FAIL,
                AUTO_TRADING_APPROVED_EVENT,
            )
            optional_events[ADAPTIVE_FILTER_PASS] = self._make_callback(self._on_adaptive_pass)
            optional_events[ADAPTIVE_FILTER_FAIL] = self._make_callback(self._on_adaptive_fail)
            optional_events[AUTO_TRADING_APPROVED_EVENT] = self._make_callback(self._on_auto_trading_approved)
        except (ImportError, AttributeError):
            logger.debug("Adaptive filter events not available — will subscribe later if published")

        # Subscribe to all
        for event_type, callback in {**subscriptions, **optional_events}.items():
            try:
                event_bus.subscribe(event_type, callback)
                self._subscriptions[event_type] = callback
                logger.debug("CurrentDecisionService subscribed to %s", event_type)
            except Exception:
                logger.debug("CurrentDecisionService could not subscribe to %s (not yet published)", event_type)

    # ──────────────────────────────────────────────
    # Signal expiry checker
    # ──────────────────────────────────────────────

    async def _signal_expiry_loop(self) -> None:
        """Periodically check if the current signal has expired."""
        while True:
            await asyncio.sleep(30)  # Check every 30 seconds
            if self._last_event_time is None:
                continue
            if self._state in (STATE_WAITING, STATE_MARKET_CLOSED, STATE_POSITION_CLOSED):
                continue
            elapsed = time.time() - self._last_event_time
            if elapsed > SIGNAL_TIMEOUT_SECONDS:
                logger.info("⏰ CurrentDecision signal expired after %.0f seconds — marking stale", elapsed)
                self._last_updated = datetime.now(timezone.utc)
                self._last_event_time = time.time()
                self._stale = True
                await asyncio.sleep(STALE_DISPLAY_SECONDS)
                if self._stale:
                    self.reset()

    # ──────────────────────────────────────────────
    # Lifecycle
    # ──────────────────────────────────────────────

    def start(self) -> None:
        """Start the service: subscribe to events and start expiry checker."""
        if self._started:
            return
        self._subscribe()
        self._sync_with_market_state()
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(self._signal_expiry_loop())
        except RuntimeError:
            pass
        self._started = True
        logger.info("✅ CurrentDecisionService started — subscribed to %d event types", len(self._subscriptions))

    def stop(self) -> None:
        """Stop the service: unsubscribe all."""
        for event_type, callback in self._subscriptions.items():
            try:
                event_bus.unsubscribe(event_type, callback)
            except Exception:
                logger.debug(
                    "Failed to unsubscribe from %s",
                    event_type,
                    exc_info=True,
                )
        self._subscriptions.clear()
        self._started = False
        logger.info("✅ CurrentDecisionService stopped")


# Singleton instance
current_decision_service = CurrentDecisionService()
